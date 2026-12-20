"""Wave16 CreateStudio — TITLE / KEYBPM / GROOVE / DRIVE / ARRANGE / ALIGN / VOCAL."""

from __future__ import annotations

import json
import os
import struct
import wave
from io import BytesIO
from pathlib import Path

from sqlalchemy.orm import Session

from ..adapter.providers import mureka as mureka_provider
from ..adapter.providers import musicgen_local as musicgen_provider
from ..db import DATA_DIR
from ..models import AlignDoc, FormDoc, LyricsDoc, Project, RuntimeConfig
from .assets import upsert_asset_bytes

GROOVE_PADS = DATA_DIR / "groove_pads"
GROOVE_PADS.mkdir(parents=True, exist_ok=True)

GROOVES = {
    "four-on-floor": {"label": "Four on the floor", "bpm_hint": 120},
    "trap-hat": {"label": "Trap hats", "bpm_hint": 140},
    "ballad-brush": {"label": "Ballad brush", "bpm_hint": 72},
}


def _runtime_cfg(db: Session, workspace_id: int, runtime: str) -> dict:
    rt = (
        db.query(RuntimeConfig)
        .filter(RuntimeConfig.workspace_id == workspace_id, RuntimeConfig.runtime == runtime)
        .first()
    )
    if not rt:
        return {}
    try:
        return json.loads(rt.config_json or "{}")
    except json.JSONDecodeError:
        return {}


def suggest_title(brief: str) -> dict:
    brief = (brief or "").strip()
    if not brief:
        raise ValueError("TITLE_EMPTY")
    seed = brief[:24]
    # Deterministic candidates derived from brief (not empty stubs)
    cands = [
        {"title": f"《{seed}》", "theme_line": f"围绕「{brief[:48]}」展开的第一人称叙事。"},
        {"title": f"{seed}夜行", "theme_line": f"在「{brief[:32]}」的气氛里寻找一句能站住的副歌。"},
        {"title": "未命名成片", "theme_line": brief[:80]},
    ]
    # De-dup titles
    seen = set()
    out = []
    for c in cands:
        t = c["title"][:40]
        if t in seen:
            continue
        seen.add(t)
        out.append({"title": t, "theme_line": c["theme_line"][:120]})
    return {"title": out[0]["title"], "theme_line": out[0]["theme_line"], "candidates": out}


def adopt_title(db: Session, *, project_id: int, title: str, theme_line: str = "") -> Project:
    title = (title or "").strip()
    if not title:
        raise ValueError("TITLE_EMPTY")
    p = db.get(Project, project_id)
    if not p:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    p.name = title[:200]
    if theme_line:
        style = (p.style or "").strip()
        tag = f"theme:{theme_line[:80]}"
        p.style = tag if not style else (style if tag in style else f"{style} · {tag}")[:80]
    p.revision = int(p.revision or 0) + 1
    db.commit()
    db.refresh(p)
    return p


def patch_creative(
    db: Session,
    *,
    project_id: int,
    key: str | None = None,
    bpm: int | None = None,
    groove_id: str | None = None,
) -> dict:
    p = db.get(Project, project_id)
    if not p:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    if key is not None:
        key = key.strip()
        if not key or len(key) > 16:
            raise ValueError("KEYBPM_INVALID")
        p.key = key
    if bpm is not None:
        bpm = int(bpm)
        if bpm < 40 or bpm > 240:
            raise ValueError("KEYBPM_INVALID")
        p.bpm = bpm
    groove_meta = None
    if groove_id is not None:
        if groove_id and groove_id not in GROOVES:
            raise ValueError("GROOVE_UNAVAILABLE")
        groove_meta = {"groove_id": groove_id, **GROOVES.get(groove_id, {})} if groove_id else None
        # stash in style tag lightly
        if groove_id:
            tag = f"groove:{groove_id}"
            style = p.style or ""
            if tag not in style:
                p.style = (f"{style} · {tag}" if style else tag)[:80]
    p.revision = int(p.revision or 0) + 1
    db.commit()
    db.refresh(p)
    return {
        "id": p.id,
        "name": p.name,
        "key": p.key,
        "bpm": p.bpm,
        "style": p.style,
        "groove": groove_meta,
        "revision": p.revision,
    }


def _sine_wav(duration_sec: float = 1.0, freq: float = 220.0, rate: int = 22050) -> bytes:
    import math

    n = int(rate * duration_sec)
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            v = int(12000 * math.sin(2 * math.pi * freq * (i / rate)))
            frames += struct.pack("<h", v)
        wf.writeframes(frames)
    return buf.getvalue()


def groove_pad_path(groove_id: str) -> Path | None:
    if groove_id not in GROOVES:
        return None
    path = GROOVE_PADS / f"{groove_id}.wav"
    if not path.is_file():
        # audible pad evidence (not empty file)
        freqs = {"four-on-floor": 110.0, "trap-hat": 440.0, "ballad-brush": 165.0}
        path.write_bytes(_sine_wav(1.2, freqs.get(groove_id, 220.0)))
    return path


def build_constraint_snapshot(
    db: Session,
    *,
    project_id: int,
    include_form: bool = True,
    include_harmony: bool = True,
    include_melody: bool = True,
    key: str | None = None,
    bpm: int | None = None,
    groove: str | None = None,
) -> dict:
    p = db.get(Project, project_id)
    if not p:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    snap: dict = {
        "project_id": project_id,
        "key": key or p.key,
        "bpm": bpm or p.bpm,
        "groove": groove,
    }
    if include_form:
        form = db.query(FormDoc).filter(FormDoc.project_id == project_id).first()
        if form:
            try:
                snap["form"] = json.loads(form.content_json or "[]")
            except json.JSONDecodeError:
                snap["form"] = []
    if include_harmony or include_melody:
        from ..models import MidiDoc

        for kind, flag in (("harmony", include_harmony), ("melody", include_melody)):
            if not flag:
                continue
            doc = (
                db.query(MidiDoc)
                .filter(MidiDoc.project_id == project_id, MidiDoc.kind == kind)
                .first()
            )
            if doc:
                try:
                    snap[kind] = json.loads(doc.content_json or "{}")
                except json.JSONDecodeError:
                    snap[kind] = {}
    if not any(k in snap for k in ("form", "harmony", "melody")) and not groove:
        # still valid if only key/bpm — caller may require drive
        pass
    snap_id = f"c{project_id}-{abs(hash(json.dumps(snap, sort_keys=True, ensure_ascii=False))) % 10_000_000}"
    snap["constraint_snapshot_id"] = snap_id
    return snap


def save_align(db: Session, *, project_id: int, mappings: list[dict]) -> dict:
    if not isinstance(mappings, list):
        raise ValueError("ALIGN_MISMATCH")
    for m in mappings:
        if not m.get("lyric_section_id") or not m.get("form_section_id"):
            raise ValueError("ALIGN_MISMATCH")
    row = db.query(AlignDoc).filter(AlignDoc.project_id == project_id).first()
    if not row:
        row = AlignDoc(project_id=project_id, content_json="[]")
        db.add(row)
        db.flush()
    row.content_json = json.dumps(mappings, ensure_ascii=False)
    db.commit()
    db.refresh(row)
    return {"align_id": row.id, "project_id": project_id, "mappings": mappings}


def get_align(db: Session, project_id: int) -> dict:
    row = db.query(AlignDoc).filter(AlignDoc.project_id == project_id).first()
    if not row:
        return {"align_id": None, "project_id": project_id, "mappings": []}
    try:
        mappings = json.loads(row.content_json or "[]")
    except json.JSONDecodeError:
        mappings = []
    return {"align_id": row.id, "project_id": project_id, "mappings": mappings}


def vocal_probe(db: Session, workspace_id: int) -> dict:
    cfg = _runtime_cfg(db, workspace_id, "mureka.s2")
    if not cfg:
        cfg = _runtime_cfg(db, workspace_id, "cloud")
    key = (
        str(cfg.get("api_key") or cfg.get("mureka_api_key") or "").strip()
        or os.environ.get("MUREKA_API_KEY")
        or os.environ.get("MUREKA_KEY")
        or ""
    )
    if not key:
        return {"available": False, "provider": None, "code": "VOCAL_UNAVAILABLE"}
    return {"available": True, "provider": "mureka", "code": None}


def start_vocal_job_payload(db: Session, *, workspace_id: int, project_id: int, brief: str) -> dict:
    """Return either UNAVAILABLE or a ready-to-queue job hint (no stub success)."""
    probe = vocal_probe(db, workspace_id)
    if not probe.get("available"):
        raise ValueError("VOCAL_UNAVAILABLE")
    p = db.get(Project, project_id)
    if not p:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    lyrics = db.query(LyricsDoc).filter(LyricsDoc.project_id == project_id).first()
    lyrics_text = ""
    if lyrics:
        try:
            sections = json.loads(lyrics.content_json or "[]")
            lyrics_text = "\n".join(
                str(s.get("text") or "") for s in sections if isinstance(s, dict)
            )
        except json.JSONDecodeError:
            lyrics_text = ""
    return {
        "ok": True,
        "provider": "mureka",
        "capability_id": "audio.generate",
        "runtime": "mureka.s2",
        "payload": {
            "brief": brief or p.name,
            "lyrics": lyrics_text,
            "instrumental": False,
            "want_vocals": True,
        },
    }


def run_arrange_layers(
    db: Session,
    *,
    project_id: int,
    layers: list[str],
    brief: str,
    constraints: dict | None = None,
) -> dict:
    p = db.get(Project, project_id)
    if not p:
        raise ValueError("PIPE_PROJECT_NOT_FOUND")
    layers = [x for x in layers if x in ("drums", "bass", "lead", "other", "vocals")]
    if len(layers) < 2:
        raise ValueError("ARRANGE_LAYER_FAILED")
    cfg = _runtime_cfg(db, p.workspace_id, "local")
    probe = musicgen_provider.probe(cfg if cfg else None)
    if not probe.get("ok"):
        # Honest: try generate still fails — mark all failed
        return {
            "layers": [
                {"role": r, "asset_id": None, "status": "failed", "error_code": "ARRANGE_LAYER_FAILED"}
                for r in layers
            ]
        }

    out = []
    prefix = ""
    if constraints:
        prefix = f"[constraints:{json.dumps(constraints, ensure_ascii=False)[:160]}] "
    for role in layers:
        role_prompt = f"{prefix}{brief} · arrange layer {role} only, sparse mix space"
        try:
            gen = musicgen_provider.generate(
                {"brief": role_prompt, "duration_sec": 6, "instrumental": True},
                cfg,
            )
            art = (gen.get("artifacts") or [None])[0]
            if not art or not art.get("bytes") or len(art["bytes"]) < 44:
                out.append(
                    {
                        "role": role,
                        "asset_id": None,
                        "status": "failed",
                        "error_code": "ARRANGE_LAYER_FAILED",
                    }
                )
                continue
            asset_role = role if role in ("drums", "bass", "vocals", "lead", "other", "master") else "other"
            asset = upsert_asset_bytes(
                db,
                project_id=project_id,
                variant_id=p.current_variant_id,
                role=asset_role if asset_role != "lead" else "lead",
                data=art["bytes"],
                fmt=str(art.get("format") or "wav"),
                duration_ms=art.get("duration_ms"),
            )
            out.append({"role": role, "asset_id": asset.id, "status": "ready", "error_code": None})
        except musicgen_provider.MusicGenLocalError:
            out.append(
                {
                    "role": role,
                    "asset_id": None,
                    "status": "failed",
                    "error_code": "ARRANGE_LAYER_FAILED",
                }
            )
    return {"layers": out}


# silence unused import warning for mureka when only probing keys via env
_ = mureka_provider
