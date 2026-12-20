"""Wave15 CreatePipeline state machine — lyric → audio → stitch → ingest."""

from __future__ import annotations

import json
import math
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from ..adapter import run_capability
from ..adapter.providers import mureka as mureka_provider
from ..adapter.providers import musicgen_local as musicgen_provider
from ..db import DATA_DIR, SessionLocal
from ..models import CreatePipeline, FormDoc, LyricsDoc, Project, RuntimeConfig
from . import create_studio as studio
from . import library as lib
from .assets import upsert_asset_bytes
from .stitch import StitchError, assert_duration_ok, stitch_wavs

PIPE_ROOT = DATA_DIR / "pipelines"
PIPE_ROOT.mkdir(parents=True, exist_ok=True)

SEG_MAX_SEC = float(os.environ.get("CREATE_SEG_MAX_SEC") or 30)
TOLERANCE_SEC = int(os.environ.get("CREATE_STITCH_TOLERANCE_SEC") or 15)


def _utcnow() -> datetime:
    return datetime.utcnow()


def _steps_default() -> list[dict]:
    return [
        {"name": "lyric", "status": "pending", "detail": ""},
        {"name": "audio_segments", "status": "pending", "detail": ""},
        {"name": "stitch", "status": "pending", "detail": ""},
        {"name": "vocal", "status": "pending", "detail": ""},
        {"name": "ingest", "status": "pending", "detail": ""},
    ]


def pipeline_to_dict(row: CreatePipeline) -> dict:
    steps = []
    try:
        steps = json.loads(row.steps_json or "[]")
    except json.JSONDecodeError:
        steps = []
    seg_ids = []
    try:
        seg_ids = json.loads(row.segment_asset_ids_json or "[]")
    except json.JSONDecodeError:
        seg_ids = []
    extra: dict = {}
    try:
        extra = json.loads(row.input_json or "{}")
    except json.JSONDecodeError:
        extra = {}
    constraints = extra.get("constraints") if isinstance(extra.get("constraints"), dict) else {}
    snap_id = None
    if isinstance(constraints, dict):
        snap_id = constraints.get("constraint_snapshot_id")
    return {
        "pipeline_id": row.id,
        "workspace_id": row.workspace_id,
        "project_id": row.project_id,
        "status": row.status,
        "progress": row.progress,
        "brief": row.brief,
        "goal_duration_sec": row.goal_duration_sec,
        "want_lyrics": row.want_lyrics,
        "steps": steps,
        "segment_asset_ids": seg_ids,
        "master_asset_id": row.master_asset_id,
        "vocal_asset_id": extra.get("vocal_asset_id"),
        "lyrics_doc_id": row.lyrics_doc_id,
        "track_id": row.track_id,
        "output_duration_ms": row.output_duration_ms,
        "error_code": row.error_code or None,
        "error_message": row.error_message or None,
        "input_echo": {
            "want_vocals": bool(extra.get("want_vocals")),
            "constraint_snapshot_id": snap_id,
            "goal_duration_sec": row.goal_duration_sec,
            "has_constraints": bool(constraints),
            "duration_mode": str(extra.get("duration_mode") or "auto"),
            "duration_enforce": bool(extra.get("duration_enforce")),
        },
    }


def _estimate_plan_sec(db: Session, project: Project, extra: dict) -> int:
    """Planning hint for segment count — not a success gate unless duration_enforce."""
    mode = str(extra.get("duration_mode") or "auto")
    if mode == "explicit" and extra.get("goal_duration_sec"):
        return max(8, min(int(extra["goal_duration_sec"]), 900))
    # Form-based estimate
    form = db.query(FormDoc).filter(FormDoc.project_id == project.id).first()
    if form:
        try:
            sections = json.loads(form.content_json or "[]")
        except json.JSONDecodeError:
            sections = []
        bars = 0
        for s in sections:
            if isinstance(s, dict):
                bars += int(s.get("bars") or 0)
        bpm = int(extra.get("bpm") or project.bpm or 120)
        if bars > 0:
            # assume 4/4: seconds ≈ bars * 4 beats * 60 / bpm
            est = int(bars * 4 * 60 / max(bpm, 40))
            return max(8, min(est, 900))
    # Soft default plan (~90s) when auto and no form — success uses natural stitch length
    return max(8, min(int(extra.get("plan_duration_sec") or 90), 900))


def create_pipeline(
    db: Session,
    *,
    workspace_id: int,
    project_id: int,
    brief: str,
    goal_duration_sec: int | None = None,
    want_lyrics: bool = True,
    skip_lyrics_if_unavailable: bool = True,
    input_extra: dict | None = None,
) -> CreatePipeline:
    brief = (brief or "").strip()
    if not brief:
        raise ValueError("PIPE_BRIEF_EMPTY")
    p = db.get(Project, project_id)
    if not p or p.workspace_id != workspace_id:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    extra = dict(input_extra or {})
    mode = str(extra.get("duration_mode") or "auto").strip().lower()
    if mode not in ("auto", "explicit"):
        mode = "auto"
    extra["duration_mode"] = mode
    # Only enforce ±tolerance when user explicitly set a target
    enforce = mode == "explicit" or bool(extra.get("duration_enforce"))
    extra["duration_enforce"] = enforce
    if goal_duration_sec is not None:
        extra["goal_duration_sec"] = int(goal_duration_sec)
    if enforce and extra.get("goal_duration_sec") is None and goal_duration_sec is None:
        raise ValueError("DURATION_TARGET_REQUIRED")
    plan_sec = _estimate_plan_sec(
        db,
        p,
        {
            **extra,
            "goal_duration_sec": goal_duration_sec
            if goal_duration_sec is not None
            else extra.get("goal_duration_sec"),
        },
    )
    if enforce:
        goal = max(8, min(int(goal_duration_sec or extra.get("goal_duration_sec") or plan_sec), 900))
    else:
        goal = plan_sec  # planning only
    row = CreatePipeline(
        workspace_id=workspace_id,
        project_id=project_id,
        status="queued",
        progress=0,
        brief=brief,
        goal_duration_sec=goal,
        want_lyrics=bool(want_lyrics),
        skip_lyrics_if_unavailable=bool(skip_lyrics_if_unavailable),
        steps_json=json.dumps(_steps_default(), ensure_ascii=False),
        input_json=json.dumps(extra, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def cancel_pipeline(db: Session, pipeline_id: int) -> CreatePipeline:
    row = db.get(CreatePipeline, pipeline_id)
    if not row:
        raise ValueError("PIPE_NOT_FOUND")
    if row.status in ("succeeded", "failed", "cancelled"):
        return row
    row.status = "cancelled"
    row.error_code = "PIPE_CANCELLED"
    row.error_message = "用户取消"
    row.updated_at = _utcnow()
    db.commit()
    db.refresh(row)
    return row


def _set_step(db: Session, row: CreatePipeline, name: str, status: str, detail: str = "") -> None:
    steps = json.loads(row.steps_json or "[]")
    found = False
    for s in steps:
        if s.get("name") == name:
            s["status"] = status
            s["detail"] = detail
            found = True
            break
    if not found:
        steps.append({"name": name, "status": status, "detail": detail})
    row.steps_json = json.dumps(steps, ensure_ascii=False)
    row.updated_at = _utcnow()
    db.commit()


def _patch_input(db: Session, row: CreatePipeline, patch: dict) -> None:
    try:
        extra = json.loads(row.input_json or "{}")
    except json.JSONDecodeError:
        extra = {}
    extra.update(patch)
    row.input_json = json.dumps(extra, ensure_ascii=False)
    db.commit()


def _fail(db: Session, row: CreatePipeline, code: str, message: str) -> None:
    row.status = "failed"
    row.progress = 100
    row.error_code = code
    row.error_message = message
    row.updated_at = _utcnow()
    db.commit()


def _runtime_cfg(db: Session, project: Project, runtime: str) -> dict:
    rt = (
        db.query(RuntimeConfig)
        .filter(RuntimeConfig.workspace_id == project.workspace_id, RuntimeConfig.runtime == runtime)
        .first()
    )
    if not rt:
        return {}
    try:
        return json.loads(rt.config_json or "{}")
    except json.JSONDecodeError:
        return {}


def _pick_text_runtime(db: Session, project: Project) -> tuple[str, dict]:
    for name in ("nvidia.nim", "cloud", "local"):
        cfg = _runtime_cfg(db, project, name)
        # Prefer any configured endpoint/key
        if cfg.get("api_key") or cfg.get("endpoint") or cfg.get("base_url"):
            return name, cfg
    return "cloud", _runtime_cfg(db, project, "cloud")


def _pick_audio_runtime(db: Session, project: Project) -> tuple[str, dict]:
    for name in ("local", "cloud", "mureka.s2"):
        cfg = _runtime_cfg(db, project, name)
        if musicgen_provider.is_musicgen_local_config(cfg) or name == "local":
            probe = musicgen_provider.probe(cfg if cfg else None)
            if probe.get("ok"):
                return "local", cfg
    # fall through — will fail on generate
    return "local", _runtime_cfg(db, project, "local")


def run_pipeline(pipeline_id: int) -> None:
    db = SessionLocal()
    try:
        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        if row.status in ("succeeded", "failed"):
            return
        row.status = "running"
        row.progress = 5
        row.updated_at = _utcnow()
        db.commit()

        project = db.get(Project, row.project_id)
        if not project:
            _fail(db, row, "PIPE_PROJECT_NOT_FOUND", "工程不存在")
            return

        extra = {}
        try:
            extra = json.loads(row.input_json or "{}")
        except json.JSONDecodeError:
            extra = {}

        want_vocals = bool(extra.get("want_vocals"))
        # Early gate: don't burn GPU if vocals requested but unavailable
        if want_vocals:
            probe_v = studio.vocal_probe(db, row.workspace_id)
            if not probe_v.get("available"):
                _set_step(db, row, "vocal", "failed", "VOCAL_UNAVAILABLE")
                _fail(
                    db,
                    row,
                    "PIPE_VOCAL_BLOCKED",
                    "已勾选 AI 人声，但当前无人声运行时",
                )
                return

        # —— lyric ——
        _set_step(db, row, "lyric", "running")
        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        lyrics_sections = None
        if row.want_lyrics:
            rt, cfg = _pick_text_runtime(db, project)
            result = run_capability(
                "lyrics.generate",
                {"brief": row.brief, "key": project.key, "bpm": project.bpm, **{k: extra[k] for k in ("constraints",) if k in extra}},
                runtime=rt,
                model_id=str(cfg.get("model_id") or ""),
                config=cfg,
            )
            if not result.get("ok"):
                code = str(result.get("code") or "LYRICS_RUNTIME_UNAVAILABLE")
                if row.skip_lyrics_if_unavailable:
                    _set_step(db, row, "lyric", "skipped", code)
                else:
                    _set_step(db, row, "lyric", "failed", code)
                    _fail(db, row, "LYRICS_RUNTIME_UNAVAILABLE", str(result.get("message") or code))
                    return
            else:
                lyrics_sections = result.get("lyrics") or []
                doc = db.query(LyricsDoc).filter(LyricsDoc.project_id == project.id).first()
                if not doc:
                    doc = LyricsDoc(project_id=project.id, content_json="[]")
                    db.add(doc)
                    db.flush()
                doc.content_json = json.dumps(lyrics_sections, ensure_ascii=False)
                db.commit()
                row = db.get(CreatePipeline, pipeline_id)
                assert row
                row.lyrics_doc_id = doc.id
                db.commit()
                _set_step(db, row, "lyric", "done", f"{len(lyrics_sections)} sections")
        else:
            _set_step(db, row, "lyric", "skipped", "want_lyrics=false")

        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        row.progress = 25
        db.commit()

        # —— audio segments ——
        _set_step(db, row, "audio_segments", "running")
        rt_a, cfg_a = _pick_audio_runtime(db, project)
        probe = musicgen_provider.probe(cfg_a if cfg_a else None)
        if not probe.get("ok"):
            _set_step(db, row, "audio_segments", "failed", str(probe.get("code")))
            _fail(
                db,
                row,
                "PIPE_UNHEALTHY",
                str(probe.get("message") or "MusicGen local 未就绪"),
            )
            return

        seg_max = min(SEG_MAX_SEC, float(probe.get("max_duration_sec") or SEG_MAX_SEC))
        n = max(1, int(math.ceil(row.goal_duration_sec / seg_max)))
        # Cap segments for wall-clock safety in tests via env
        max_n = int(os.environ.get("CREATE_MAX_SEGMENTS") or 20)
        n = min(n, max_n)

        pipe_dir = PIPE_ROOT / str(row.id)
        pipe_dir.mkdir(parents=True, exist_ok=True)
        segment_paths: list[Path] = []
        constraints = extra.get("constraints") or {}
        constraint_prefix = ""
        if constraints:
            constraint_prefix = f"[constraints:{json.dumps(constraints, ensure_ascii=False)[:200]}] "
        key = str(extra.get("key") or project.key or "")
        bpm = int(extra.get("bpm") or project.bpm or 120)
        groove = str(extra.get("groove") or "")

        for i in range(n):
            row = db.get(CreatePipeline, pipeline_id)
            if not row or row.status == "cancelled":
                return
            prompt = (
                f"{constraint_prefix}{row.brief} · part {i + 1}/{n} · key {key} · {bpm} BPM"
                + (f" · groove {groove}" if groove else "")
            )
            try:
                gen = musicgen_provider.generate(
                    {
                        "brief": prompt,
                        "duration_sec": min(seg_max, row.goal_duration_sec),
                        "instrumental": True,
                    },
                    cfg_a,
                )
            except musicgen_provider.MusicGenLocalError as e:
                _set_step(db, row, "audio_segments", "failed", e.code)
                _fail(db, row, "AUDIO_SEGMENT_FAILED", e.message)
                return
            arts = gen.get("artifacts") or []
            if not arts or not arts[0].get("bytes"):
                _set_step(db, row, "audio_segments", "failed", "no bytes")
                _fail(db, row, "AUDIO_SEGMENT_FAILED", "分段无音频")
                return
            data = arts[0]["bytes"]
            if len(data) < 44:
                _fail(db, row, "AUDIO_SEGMENT_FAILED", "分段过短不可验")
                return
            seg_path = pipe_dir / f"seg_{i:02d}.wav"
            seg_path.write_bytes(data)
            segment_paths.append(seg_path)
            row.progress = 25 + int(50 * (i + 1) / n)
            row.segment_paths_json = json.dumps([str(p) for p in segment_paths], ensure_ascii=False)
            db.commit()

        _set_step(db, row, "audio_segments", "done", f"{len(segment_paths)} segs")

        # —— stitch ——
        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        _set_step(db, row, "stitch", "running")
        out_path = pipe_dir / "master.wav"
        try:
            dur_ms = stitch_wavs(segment_paths, out_path=out_path)
            # Enforce ±tolerance only when user explicitly set a duration target
            if bool(extra.get("duration_enforce")):
                assert_duration_ok(dur_ms, row.goal_duration_sec, tolerance_sec=TOLERANCE_SEC)
            elif dur_ms < 1000:
                raise StitchError("STITCH_UNAVAILABLE", "成片过短不可播")
        except StitchError as e:
            _set_step(db, row, "stitch", "failed", e.code)
            _fail(db, row, e.code, e.message)
            return

        row.output_duration_ms = dur_ms
        _set_step(db, row, "stitch", "done", f"{dur_ms}ms")
        row.progress = 80
        db.commit()

        # —— vocal (Wave17) ——
        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        vocal_asset_id = None
        if want_vocals:
            _set_step(db, row, "vocal", "running")
            lyrics_text = ""
            if lyrics_sections:
                lyrics_text = "\n".join(
                    str(s.get("text") or "") for s in lyrics_sections if isinstance(s, dict)
                )
            if not lyrics_text.strip():
                doc = db.query(LyricsDoc).filter(LyricsDoc.project_id == project.id).first()
                if doc:
                    try:
                        secs = json.loads(doc.content_json or "[]")
                        lyrics_text = "\n".join(
                            str(s.get("text") or "") for s in secs if isinstance(s, dict)
                        )
                    except json.JSONDecodeError:
                        lyrics_text = ""
            if not lyrics_text.strip():
                lyrics_text = row.brief
            cfg_v = _runtime_cfg(db, project, "mureka.s2") or _runtime_cfg(db, project, "cloud")
            try:
                gen_v = mureka_provider.generate(
                    {
                        "brief": row.brief,
                        "lyrics": lyrics_text,
                        "instrumental": False,
                    },
                    cfg_v,
                )
                art = (gen_v.get("artifacts") or [None])[0]
                if not art or not art.get("bytes") or len(art["bytes"]) < 64:
                    raise mureka_provider.MurekaError("VOCAL_LIVE_FAILED", "人声产物不可验")
                v_asset = upsert_asset_bytes(
                    db,
                    project_id=project.id,
                    variant_id=project.current_variant_id,
                    role="vocals",
                    data=art["bytes"],
                    fmt=str(art.get("format") or "mp3"),
                    duration_ms=art.get("duration_ms"),
                )
                vocal_asset_id = v_asset.id
                row = db.get(CreatePipeline, pipeline_id)
                assert row
                _patch_input(db, row, {"vocal_asset_id": vocal_asset_id})
                _set_step(db, row, "vocal", "done", f"asset={vocal_asset_id}")
            except mureka_provider.MurekaError as e:
                _set_step(db, row, "vocal", "failed", e.code)
                code = "VOCAL_LIVE_FAILED" if e.code != "GEN_NOT_CONFIGURED" else "PIPE_VOCAL_BLOCKED"
                _fail(db, row, code, e.message)
                return
        else:
            _set_step(db, row, "vocal", "skipped", "want_vocals=false")

        # —— ingest ——
        row = db.get(CreatePipeline, pipeline_id)
        if not row or row.status == "cancelled":
            return
        _set_step(db, row, "ingest", "running")
        master_bytes = out_path.read_bytes()
        asset = upsert_asset_bytes(
            db,
            project_id=project.id,
            variant_id=project.current_variant_id,
            role="master",
            data=master_bytes,
            fmt="wav",
            duration_ms=dur_ms,
        )
        try:
            track = lib.from_asset(
                db,
                workspace_id=row.workspace_id,
                asset_id=asset.id,
                title=project.name or row.brief[:40],
                artist="完整创作",
            )
            track_id = track.id
        except Exception as e:  # noqa: BLE001
            _set_step(db, row, "ingest", "failed", str(e)[:80])
            _fail(db, row, "PIPE_INGEST_FAILED", str(e)[:200])
            return

        row = db.get(CreatePipeline, pipeline_id)
        assert row
        row.master_asset_id = asset.id
        row.track_id = track_id
        row.status = "succeeded"
        row.progress = 100
        row.error_code = ""
        row.error_message = ""
        _set_step(db, row, "ingest", "done", f"asset={asset.id}")
        db.commit()
    finally:
        db.close()
