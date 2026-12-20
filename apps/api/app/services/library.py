"""Library tracks service (CAP-LIB)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from ..db import DATA_DIR
from ..models import AudioAsset, Track
from .assets import checksum_bytes, resolve_asset_file
from .license import assert_ack_rights, assert_source_allowed

LIBRARY_ROOT = DATA_DIR / "library"
LIBRARY_ROOT.mkdir(parents=True, exist_ok=True)


def track_to_dict(t: Track) -> dict:
    fmt = ""
    if t.media_path:
        fmt = Path(t.media_path).suffix.lstrip(".").lower()
    return {
        "id": t.id,
        "workspace_id": t.workspace_id,
        "title": t.title,
        "artist": t.artist or "",
        "duration_ms": t.duration_ms or 0,
        "source": t.source,
        "format": fmt,
        "asset_id": t.asset_id,
        "partner_track_id": getattr(t, "partner_track_id", "") or "",
        "checksum": t.checksum or "",
        "ready": bool(t.ready),
        "lyrics_project_id": t.lyrics_project_id,
        "stream_path": f"/library/tracks/{t.id}/stream" if t.ready else "",
        "created_at": t.created_at.isoformat() if t.created_at else "",
    }


def resolve_track_file(track: Track, db: Session) -> Path | None:
    if track.media_path:
        p = Path(track.media_path)
        if not p.is_absolute():
            p = DATA_DIR / p
        if p.is_file():
            return p
    if track.asset_id:
        asset = db.get(AudioAsset, track.asset_id)
        if asset and asset.ready:
            return resolve_asset_file(asset)
    return None


def list_tracks(
    db: Session,
    *,
    workspace_id: int,
    q: str = "",
    source: str = "",
    page: int = 1,
    limit: int = 50,
) -> tuple[list[Track], int]:
    limit = max(1, min(int(limit or 50), 100))
    page = max(1, int(page or 1))
    query = db.query(Track).filter(Track.workspace_id == workspace_id)
    if source:
        query = query.filter(Track.source == source)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter((Track.title.like(like)) | (Track.artist.like(like)))
    total = query.count()
    rows = (
        query.order_by(Track.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return rows, total


def from_asset(
    db: Session,
    *,
    workspace_id: int,
    asset_id: int,
    title: str | None = None,
    artist: str = "",
) -> Track:
    assert_source_allowed("generated")
    asset = db.get(AudioAsset, asset_id)
    if not asset or not asset.ready:
        raise ValueError("AUDIO_NOT_READY")
    path = resolve_asset_file(asset)
    if not path or not path.is_file():
        raise ValueError("AUDIO_NOT_READY")

    # idempotent: same asset already in library
    existing = (
        db.query(Track)
        .filter(
            Track.workspace_id == workspace_id,
            Track.asset_id == asset_id,
            Track.source == "generated",
        )
        .first()
    )
    if existing:
        return existing

    name = (title or "").strip() or f"生成曲目 #{asset_id}"
    t = Track(
        workspace_id=workspace_id,
        title=name,
        artist=artist or "本机生成",
        duration_ms=asset.duration_ms or 0,
        source="generated",
        media_path="",
        asset_id=asset.id,
        checksum=asset.checksum or "",
        ready=True,
        lyrics_project_id=asset.project_id,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def import_bytes(
    db: Session,
    *,
    workspace_id: int,
    data: bytes,
    filename: str,
    title: str = "",
    artist: str = "",
    ack_rights: bool = False,
) -> Track:
    assert_ack_rights(ack_rights)
    assert_source_allowed("imported")
    if not data:
        raise ValueError("EMPTY_FILE")
    ext = Path(filename).suffix.lstrip(".").lower() or "bin"
    if ext not in ("wav", "mp3", "flac", "ogg", "m4a"):
        raise ValueError("UNSUPPORTED_FORMAT")

    chk = checksum_bytes(data)
    t = Track(
        workspace_id=workspace_id,
        title=(title or Path(filename).stem or "导入曲目").strip(),
        artist=artist or "导入",
        duration_ms=0,
        source="imported",
        media_path="",
        asset_id=None,
        checksum=chk,
        ready=False,
    )
    db.add(t)
    db.flush()
    folder = LIBRARY_ROOT / f"ws{workspace_id}"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"track_{t.id}.{ext}"
    dest.write_bytes(data)
    t.media_path = str(dest.relative_to(DATA_DIR)).replace("\\", "/")
    t.ready = True
    db.commit()
    db.refresh(t)
    return t


def delete_track(db: Session, track: Track) -> None:
    path = None
    if track.media_path and track.source == "imported":
        path = Path(track.media_path)
        if not path.is_absolute():
            path = DATA_DIR / path
    db.delete(track)
    db.commit()
    if path and path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
