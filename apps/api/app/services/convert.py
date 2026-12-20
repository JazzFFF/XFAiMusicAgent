"""Wave10 CONVERT service — wav↔mp3 only; originals kept."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from ..db import DATA_DIR
from ..models import AudioAsset, Track
from .assets import checksum_bytes, resolve_asset_file
from .library import LIBRARY_ROOT, resolve_track_file, track_to_dict
from .transcode import TranscodeError, convert_bytes, looks_like_flac, looks_like_mp3, looks_like_wav


def _ext_of(path: Path | None, data: bytes) -> str:
    if path and path.suffix:
        return path.suffix.lstrip(".").lower()
    if looks_like_wav(data):
        return "wav"
    if looks_like_mp3(data):
        return "mp3"
    if looks_like_flac(data):
        return "flac"
    return "bin"


def convert_track(
    db: Session,
    *,
    workspace_id: int,
    track_id: int,
    target_format: str,
) -> dict:
    target = (target_format or "").strip().lower()
    if target not in ("mp3", "wav", "flac"):
        raise TranscodeError("CONVERT_FORMAT", "仅支持 target_format=mp3|wav|flac")
    t = db.get(Track, track_id)
    if not t or t.workspace_id != workspace_id:
        raise TranscodeError("CONVERT_NOT_FOUND", "曲目不存在")
    path = resolve_track_file(t, db)
    if not path or not path.is_file():
        raise TranscodeError("CONVERT_FAILED", "源媒体不可读")
    data = path.read_bytes()
    src_ext = _ext_of(path, data)
    if src_ext == target:
        raise TranscodeError("CONVERT_NOOP", f"已是 {target}，无需转换")
    out = convert_bytes(data, target_format=target)
    chk = checksum_bytes(out)
    folder = LIBRARY_ROOT / f"ws{workspace_id}"
    folder.mkdir(parents=True, exist_ok=True)
    nt = Track(
        workspace_id=workspace_id,
        title=f"{t.title} ({target})",
        artist=t.artist or "",
        duration_ms=t.duration_ms or 0,
        source=t.source if t.source.startswith("partner:") else "imported",
        media_path="",
        asset_id=None,
        partner_track_id=getattr(t, "partner_track_id", "") or "",
        checksum=chk,
        ready=False,
        lyrics_project_id=t.lyrics_project_id,
    )
    db.add(nt)
    db.flush()
    dest = folder / f"track_{nt.id}.{target}"
    dest.write_bytes(out)
    nt.media_path = str(dest.relative_to(DATA_DIR)).replace("\\", "/")
    nt.ready = True
    db.commit()
    db.refresh(nt)
    return {
        "track_id": nt.id,
        "format": target,
        "bytes": len(out),
        "source_track_id": t.id,
        "track": track_to_dict(nt),
    }


def convert_asset(
    db: Session,
    *,
    workspace_id: int,
    asset_id: int,
    target_format: str,
) -> dict:
    """Convert project audio asset → new track in workspace library (keep original asset)."""
    target = (target_format or "").strip().lower()
    if target not in ("mp3", "wav", "flac"):
        raise TranscodeError("CONVERT_FORMAT", "仅支持 target_format=mp3|wav|flac")
    asset = db.get(AudioAsset, asset_id)
    if not asset or not asset.ready:
        raise TranscodeError("CONVERT_NOT_FOUND", "资产不存在或未就绪")
    # membership of project workspace checked by router
    path = resolve_asset_file(asset)
    if not path or not path.is_file():
        raise TranscodeError("CONVERT_FAILED", "源资产不可读")
    data = path.read_bytes()
    fmt = (asset.format or _ext_of(path, data)).lower()
    if fmt == target:
        raise TranscodeError("CONVERT_NOOP", f"已是 {target}，无需转换")
    out = convert_bytes(data, target_format=target)
    chk = checksum_bytes(out)
    folder = LIBRARY_ROOT / f"ws{workspace_id}"
    folder.mkdir(parents=True, exist_ok=True)
    nt = Track(
        workspace_id=workspace_id,
        title=f"资产#{asset_id} ({target})",
        artist="转换",
        duration_ms=asset.duration_ms or 0,
        source="imported",
        media_path="",
        asset_id=None,
        checksum=chk,
        ready=False,
        lyrics_project_id=asset.project_id,
    )
    db.add(nt)
    db.flush()
    dest = folder / f"track_{nt.id}.{target}"
    dest.write_bytes(out)
    nt.media_path = str(dest.relative_to(DATA_DIR)).replace("\\", "/")
    nt.ready = True
    db.commit()
    db.refresh(nt)
    return {
        "track_id": nt.id,
        "asset_id": asset_id,
        "format": target,
        "bytes": len(out),
        "track": track_to_dict(nt),
    }
