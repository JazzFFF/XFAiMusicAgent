"""Shared job execution — used by API BackgroundTasks and Worker process."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy.orm import Session

from ..adapter import run_capability
from ..adapter.providers import mureka as mureka_provider
from ..adapter.providers import musicgen_local as musicgen_provider
from ..db import SessionLocal
from ..models import Job, Project, RuntimeConfig
from .assets import asset_to_dict, upsert_asset_bytes
from .regen import regenerate as regen_writeback

AUDIO_CAPS = {"audio.generate", "audio.regenerate"}


def _fail_job(db: Session, job: Job, code: str, message: str, extra: dict | None = None) -> None:
    job.status = "failed"
    job.progress = 100
    job.error_code = code
    body = {"ok": False, "code": code, "message": message}
    if extra:
        body.update(extra)
    job.result_json = json.dumps(body, ensure_ascii=False)
    db.commit()


def run_job(job_id: int, *, already_running: bool = False) -> None:
    """Execute one job to terminal state. Safe to call from API or Worker."""
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job or job.status == "cancelled":
            return
        if job.status in ("succeeded", "failed"):
            return
        if not already_running:
            if job.status != "queued" and job.status != "running":
                return
            job.status = "running"
            job.progress = 20
            db.commit()

        job = db.get(Job, job_id)
        if not job or job.status == "cancelled":
            return
        payload = json.loads(job.input_json or "{}")
        cfg: dict = {}
        if job.project_id:
            p = db.get(Project, job.project_id)
            if p:
                rt = (
                    db.query(RuntimeConfig)
                    .filter(
                        RuntimeConfig.workspace_id == p.workspace_id,
                        RuntimeConfig.runtime == job.runtime,
                    )
                    .first()
                )
                if rt:
                    cfg = json.loads(rt.config_json or "{}")

        job.progress = max(job.progress or 0, 40)
        db.commit()

        if job.capability_id in AUDIO_CAPS:
            if job.capability_id == "audio.regenerate":
                try:
                    job.progress = 50
                    db.commit()
                    safe_result = regen_writeback(
                        db,
                        project_id=job.project_id,
                        payload=payload,
                        config=cfg,
                        runtime=job.runtime,
                    )
                except (mureka_provider.MurekaError, musicgen_provider.MusicGenLocalError) as e:
                    _fail_job(
                        db,
                        job,
                        e.code
                        if e.code.startswith(("GEN_", "PROVIDER_", "REGEN_"))
                        else f"REGEN_{e.code}",
                        e.message,
                        {"provider_request_id": getattr(e, "request_id", "")},
                    )
                    return
                if not any(a.get("ready") for a in (safe_result.get("assets") or [])):
                    _fail_job(db, job, "AUDIO_NOT_READY", "重生后资产未 ready")
                    return
                job.progress = 100
                job.status = "succeeded"
                job.error_code = ""
                job.result_json = json.dumps(safe_result, ensure_ascii=False)
                job.snapshot_json = json.dumps(
                    {
                        "capability_id": job.capability_id,
                        "runtime": job.runtime,
                        "model_id": job.model_id,
                        "input": payload,
                        "seed": payload.get("seed", "auto"),
                        "source": safe_result.get("source") or "provider",
                        "provider_request_id": safe_result.get("provider_request_id"),
                        "asset_ids": [a["id"] for a in safe_result.get("assets") or []],
                        "variant_id": safe_result.get("variant_id"),
                        "new_variant_id": safe_result.get("new_variant_id"),
                        "save_as_new_variant": safe_result.get("save_as_new_variant"),
                        "created_at": datetime.utcnow().isoformat(),
                        "bit_exact": False,
                        "notice": "不保证比特级相同音频，为参数/风格级再生成",
                    },
                    ensure_ascii=False,
                )
                db.commit()
                return

            result = run_capability(
                job.capability_id,
                payload,
                job.runtime,
                job.model_id or job.runtime,
                cfg,
            )

            job = db.get(Job, job_id)
            if not job or job.status == "cancelled":
                return

            if not result.get("ok"):
                _fail_job(
                    db,
                    job,
                    str(result.get("code") or "PROVIDER_FAILED"),
                    str(result.get("message") or "生成失败"),
                    {
                        "provider_request_id": result.get("provider_request_id"),
                        "source": result.get("source"),
                    },
                )
                return
            if result.get("source") == "stub":
                _fail_job(db, job, "GEN_STUB_FORBIDDEN", "禁止 stub 冒充音频成功")
                return
            artifacts = result.get("artifacts") or []
            if not artifacts or not job.project_id:
                _fail_job(db, job, "PROVIDER_NO_AUDIO", "无 artifacts 或未绑定工程")
                return

            job.progress = 70
            db.commit()

            stored = []
            for art in artifacts:
                role = str(art.get("role") or "master")
                data = art.get("bytes")
                if not data:
                    continue
                row = upsert_asset_bytes(
                    db,
                    project_id=job.project_id,
                    variant_id=payload.get("variant_id"),
                    role=role,
                    data=data,
                    fmt=str(art.get("format") or "wav"),
                    duration_ms=art.get("duration_ms"),
                )
                stored.append(asset_to_dict(row))

            if not stored or not any(a.get("ready") for a in stored):
                _fail_job(db, job, "AUDIO_NOT_READY", "落盘后资产未 ready")
                return

            safe_result = {
                "ok": True,
                "runtime": result.get("runtime"),
                "model_id": result.get("model_id"),
                "source": result.get("source"),
                "provider_request_id": result.get("provider_request_id"),
                "trace_id": result.get("trace_id"),
                "assets": stored,
                "raw_meta": result.get("raw_meta"),
            }
            job.progress = 100
            job.status = "succeeded"
            job.error_code = ""
            job.result_json = json.dumps(safe_result, ensure_ascii=False)
            job.snapshot_json = json.dumps(
                {
                    "capability_id": job.capability_id,
                    "runtime": job.runtime,
                    "model_id": job.model_id,
                    "input": payload,
                    "seed": payload.get("seed", "auto"),
                    "source": result.get("source") or "provider",
                    "provider_request_id": result.get("provider_request_id"),
                    "asset_ids": [a["id"] for a in stored],
                    "created_at": datetime.utcnow().isoformat(),
                    "bit_exact": False,
                    "notice": "不保证比特级相同音频，为参数/风格级再生成",
                },
                ensure_ascii=False,
            )
            db.commit()
            return

        result = run_capability(
            job.capability_id,
            payload,
            job.runtime,
            job.model_id or job.runtime,
            cfg,
        )

        job = db.get(Job, job_id)
        if not job or job.status == "cancelled":
            return

        if not result.get("ok"):
            _fail_job(
                db,
                job,
                str(result.get("code") or "PROVIDER_FAILED"),
                str(result.get("message") or "任务失败"),
                {"source": result.get("source")},
            )
            return

        job.progress = 100
        job.status = "succeeded"
        job.error_code = ""
        job.result_json = json.dumps(result, ensure_ascii=False)
        job.snapshot_json = json.dumps(
            {
                "capability_id": job.capability_id,
                "runtime": job.runtime,
                "model_id": job.model_id,
                "input": payload,
                "seed": payload.get("seed", "auto"),
                "source": result.get("source", "stub"),
                "created_at": datetime.utcnow().isoformat(),
                "bit_exact": False,
                "notice": "文本类 capability 再生成不保证字面相同",
            },
            ensure_ascii=False,
        )
        db.commit()
    except Exception as e:  # noqa: BLE001
        job = db.get(Job, job_id)
        if job and job.status not in ("cancelled",):
            _fail_job(db, job, "JOB_INTERNAL", str(e)[:200])
    finally:
        db.close()
