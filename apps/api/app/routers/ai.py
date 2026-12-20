import json
import os

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..adapter import audio_configured, mask_config, probe_runtime
from ..adapter.providers import mureka as mureka_provider
from ..capabilities import CAPABILITIES, contains_sensitive
from ..db import get_db
from ..deps import current_user, require_membership, require_project_lock
from ..models import Job, Project, RuntimeConfig, User
from ..services.job_runner import run_job

router = APIRouter(tags=["ai"])

VALID_RUNTIMES = {"cloud", "local", "nvidia.nim", "nvidia.local", "mureka.s2"}
AUDIO_CAPS = {"audio.generate", "audio.regenerate"}


def _mureka_cfg_for_workspace(db: Session, workspace_id: int, runtime: str) -> tuple[RuntimeConfig | None, dict]:
    """Resolve config for mureka.s2 — prefer dedicated row, else fall back to cloud."""
    row = (
        db.query(RuntimeConfig)
        .filter(RuntimeConfig.workspace_id == workspace_id, RuntimeConfig.runtime == runtime)
        .first()
    )
    if row:
        return row, json.loads(row.config_json or "{}")
    if runtime == "mureka.s2":
        cloud = (
            db.query(RuntimeConfig)
            .filter(RuntimeConfig.workspace_id == workspace_id, RuntimeConfig.runtime == "cloud")
            .first()
        )
        if cloud:
            return cloud, json.loads(cloud.config_json or "{}")
    return None, {}


def job_executor_mode() -> str:
    """api = BackgroundTasks in-process; worker = enqueue only for external worker."""
    return (os.environ.get("JOB_EXECUTOR") or "api").strip().lower()


class JobIn(BaseModel):
    capability_id: str
    project_id: int | None = None
    workspace_id: int | None = None
    runtime: str = "cloud"
    model_id: str = ""
    input: dict = Field(default_factory=dict)


class RuntimePut(BaseModel):
    config: dict = Field(default_factory=dict)


@router.get("/ai/capabilities")
def list_capabilities(user: User = Depends(current_user)):
    _ = user
    return CAPABILITIES


@router.get("/workspaces/{workspace_id}/ai/runtimes")
def list_runtimes(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    rows = db.query(RuntimeConfig).filter(RuntimeConfig.workspace_id == workspace_id).all()
    out = []
    seen = set()
    for r in rows:
        cfg = json.loads(r.config_json or "{}")
        seen.add(r.runtime)
        item = {
            "runtime": r.runtime,
            "healthy": r.healthy,
            "last_latency_ms": r.last_latency_ms,
            "config": mask_config(cfg),
        }
        if r.runtime == "mureka.s2":
            key_ok = bool(mureka_provider.resolve_api_key(cfg))
            item["gate"] = "enabled" if key_ok else "disabled"
            item["disabled_code"] = None if key_ok else "MUREKA_S2_DISABLED"
        out.append(item)
    if "mureka.s2" not in seen:
        cloud = next((r for r in rows if r.runtime == "cloud"), None)
        cfg = json.loads(cloud.config_json or "{}") if cloud else {}
        key_ok = bool(mureka_provider.resolve_api_key(cfg))
        out.append(
            {
                "runtime": "mureka.s2",
                "healthy": bool(cloud and cloud.healthy and key_ok),
                "last_latency_ms": (cloud.last_latency_ms if cloud else 0) or 0,
                "config": mask_config(cfg) if key_ok else {},
                "gate": "enabled" if key_ok else "disabled",
                "disabled_code": None if key_ok else "MUREKA_S2_DISABLED",
            }
        )
    return out


@router.put("/workspaces/{workspace_id}/ai/runtimes/{runtime}")
def put_runtime(
    workspace_id: int,
    runtime: str,
    body: RuntimePut,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if runtime not in VALID_RUNTIMES:
        raise HTTPException(status_code=400, detail="未知运行时")
    require_membership(workspace_id, user, db, "editor")
    # Default music binding for cloud / mureka.s2
    if runtime in ("cloud", "mureka.s2") and not body.config.get("music_provider"):
        cfg = dict(body.config)
        cfg["music_provider"] = "mureka"
        body = RuntimePut(config=cfg)
    row = (
        db.query(RuntimeConfig)
        .filter(RuntimeConfig.workspace_id == workspace_id, RuntimeConfig.runtime == runtime)
        .first()
    )
    if not row:
        row = RuntimeConfig(workspace_id=workspace_id, runtime=runtime, healthy=False)
        db.add(row)
    else:
        prev = json.loads(row.config_json or "{}")
        merged = dict(body.config)
        for key_field in ("api_key", "mureka_api_key"):
            incoming_key = str(merged.get(key_field) or "")
            if (not incoming_key or "••" in incoming_key) and prev.get(key_field):
                merged[key_field] = prev[key_field]
        body = RuntimePut(config=merged)
    row.config_json = json.dumps(body.config, ensure_ascii=False)
    row.healthy = False
    row.last_latency_ms = 0
    db.commit()
    return {"ok": True}


@router.post("/workspaces/{workspace_id}/ai/runtimes/{runtime}/health")
def health_runtime(
    workspace_id: int,
    runtime: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if runtime not in VALID_RUNTIMES:
        raise HTTPException(status_code=400, detail="未知运行时")
    require_membership(workspace_id, user, db, "editor")
    row, cfg = _mureka_cfg_for_workspace(db, workspace_id, runtime)
    if runtime == "mureka.s2" and not mureka_provider.resolve_api_key(cfg):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "MUREKA_S2_DISABLED",
                "message": "未配置 Mureka Key，S2 未开通",
                "ok": False,
            },
        )
    if not row:
        raise HTTPException(status_code=404, detail="请先保存配置")
    result = probe_runtime("cloud" if runtime == "mureka.s2" else runtime, cfg)
    if result.get("ok"):
        # Persist health on dedicated row when probing mureka.s2 via cloud fallback
        target = (
            db.query(RuntimeConfig)
            .filter(RuntimeConfig.workspace_id == workspace_id, RuntimeConfig.runtime == runtime)
            .first()
        )
        if not target and runtime == "mureka.s2":
            target = RuntimeConfig(workspace_id=workspace_id, runtime=runtime, healthy=False)
            db.add(target)
            target.config_json = json.dumps(cfg, ensure_ascii=False)
        if target:
            target.healthy = True
            target.last_latency_ms = int(result.get("latency_ms") or 0)
            db.commit()
            return {"ok": True, "latency_ms": target.last_latency_ms}
        row.healthy = True
        row.last_latency_ms = int(result.get("latency_ms") or 0)
        db.commit()
        return {"ok": True, "latency_ms": row.last_latency_ms}
    if row and row.runtime == runtime:
        row.healthy = False
        row.last_latency_ms = int(result.get("latency_ms") or 0)
        db.commit()
    code = result.get("code") or "RT_PROBE_FAILED"
    raise HTTPException(
        status_code=503,
        detail={
            "code": code,
            "message": result.get("message") or "测通失败",
            "latency_ms": int(result.get("latency_ms") or 0),
            "ok": False,
        },
    )


@router.post("/ai/jobs")
def create_job(
    body: JobIn,
    background: BackgroundTasks,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if body.capability_id not in {c["id"] for c in CAPABILITIES}:
        raise HTTPException(status_code=400, detail="未知 capability_id")
    if body.runtime not in VALID_RUNTIMES:
        raise HTTPException(status_code=400, detail="未知运行时")
    brief = str(body.input.get("brief", "") or body.input.get("text", ""))
    if contains_sensitive(brief):
        raise HTTPException(status_code=400, detail="内容命中敏感词，已拦截")
    if body.capability_id in ("lyrics.generate",) and not brief.strip():
        raise HTTPException(
            status_code=400,
            detail={"code": "BRIEF_EMPTY", "message": "brief 不能为空"},
        )
    if body.capability_id == "lyrics.rewrite":
        instr = str(body.input.get("instruction") or "").strip()
        if not instr:
            raise HTTPException(
                status_code=400,
                detail={"code": "BRIEF_EMPTY", "message": "改写指令不能为空"},
            )
    if body.capability_id == "lexicon.expand":
        seed = str(body.input.get("seed") or "").strip()
        if not seed:
            raise HTTPException(
                status_code=400,
                detail={"code": "SEED_EMPTY", "message": "seed 不能为空"},
            )

    workspace_id = None
    cfg: dict = {}
    if body.project_id is not None:
        p = db.get(Project, body.project_id)
        if not p:
            raise HTTPException(status_code=404, detail="工程不存在")
        m = require_membership(p.workspace_id, user, db, "editor")
        workspace_id = p.workspace_id
        if m.role == "viewer":
            raise HTTPException(status_code=403, detail="权限不足")
        require_project_lock(p.id, user, db)
        rt, cfg = _mureka_cfg_for_workspace(db, workspace_id, body.runtime)
        if body.runtime == "mureka.s2":
            if not mureka_provider.resolve_api_key(cfg):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "code": "MUREKA_S2_DISABLED",
                        "message": "未配置 Mureka Key，S2 未开通（禁止 stub 成功）",
                    },
                )
            # Ensure music_provider for adapter path
            if not cfg.get("music_provider"):
                cfg = dict(cfg)
                cfg["music_provider"] = "mureka"
        if not rt or not rt.healthy:
            # mureka.s2 may use cloud healthy row
            if body.runtime == "mureka.s2" and rt and rt.runtime == "cloud" and rt.healthy:
                pass
            else:
                raise HTTPException(
                    status_code=503,
                    detail={
                        "code": "RT_UNHEALTHY",
                        "message": "运行时未配置或未测通，请先在「模型」页保存并测通",
                    },
                )
    elif body.capability_id == "lexicon.expand":
        ws = body.workspace_id or int(body.input.get("workspace_id") or 0) or 1
        m = require_membership(ws, user, db, "editor")
        if m.role == "viewer":
            raise HTTPException(
                status_code=403,
                detail={"code": "LEXICON_FORBIDDEN", "message": "Viewer 不可扩写词库"},
            )
        workspace_id = ws

    if body.capability_id in AUDIO_CAPS:
        if not body.project_id:
            raise HTTPException(
                status_code=400,
                detail={"code": "GEN_INVALID_INPUT", "message": "音频生成必须绑定工程"},
            )
        if not brief.strip() and not str(body.input.get("lyrics") or "").strip():
            raise HTTPException(
                status_code=400,
                detail={"code": "GEN_INVALID_INPUT", "message": "brief 或 lyrics 不能为空"},
            )
        ok_cfg, cfg_msg = audio_configured(body.runtime, cfg)
        if not ok_cfg:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "GEN_NOT_CONFIGURED",
                    "message": cfg_msg
                    or "未配置 Mureka Key 或 MusicGen local（模型页 / MUREKA_API_KEY / MUSICGEN_LOCAL_URL）",
                },
            )

    job = Job(
        project_id=body.project_id,
        capability_id=body.capability_id,
        runtime=body.runtime,
        model_id=body.model_id or body.runtime,
        status="queued",
        progress=0,
        input_json=json.dumps(body.input, ensure_ascii=False),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    mode = job_executor_mode()
    if mode != "worker":
        background.add_task(run_job, job.id)
    return {
        "job_id": job.id,
        "status": job.status,
        "executor": "worker" if mode == "worker" else "api",
    }


@router.get("/ai/jobs/{job_id}")
def get_job(
    job_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    _ = user
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {
        "id": job.id,
        "capability_id": job.capability_id,
        "runtime": job.runtime,
        "model_id": job.model_id,
        "status": job.status,
        "progress": job.progress,
        "error_code": job.error_code,
        "claimed_by": getattr(job, "claimed_by", "") or "",
        "result": json.loads(job.result_json or "{}"),
        "snapshot": json.loads(job.snapshot_json or "{}"),
    }


@router.post("/ai/jobs/{job_id}/cancel")
def cancel_job(
    job_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    _ = user
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.status in ("succeeded", "failed"):
        raise HTTPException(status_code=409, detail="任务已结束")
    job.status = "cancelled"
    job.error_code = "cancelled"
    db.commit()
    return {"ok": True}
