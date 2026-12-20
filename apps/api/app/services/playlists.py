"""Wave12 playlists service (CAP-PLAYLIST / SHARE)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Membership, Playlist, PlaylistItem, Track, User
from .library import track_to_dict


def playlist_to_dict(p: Playlist, *, item_count: int | None = None) -> dict:
    d = {
        "id": p.id,
        "workspace_id": p.workspace_id,
        "owner_user_id": p.owner_user_id,
        "name": p.name,
        "visibility": p.visibility,
        "collab_mode": p.collab_mode,
        "created_at": p.created_at.isoformat() if p.created_at else "",
        "updated_at": p.updated_at.isoformat() if p.updated_at else "",
    }
    if item_count is not None:
        d["item_count"] = item_count
    return d


def item_to_dict(it: PlaylistItem, track: Track | None) -> dict:
    return {
        "id": it.id,
        "playlist_id": it.playlist_id,
        "track_id": it.track_id,
        "position": it.position,
        "track": track_to_dict(track) if track else None,
    }


def can_see(p: Playlist, user: User) -> bool:
    if p.owner_user_id == user.id:
        return True
    return p.visibility == "workspace"


def can_write(p: Playlist, membership: Membership, user: User) -> bool:
    if membership.role == "viewer":
        return False
    if p.owner_user_id == user.id:
        return True
    if p.collab_mode == "editors_edit" and membership.role in ("editor", "owner"):
        return True
    return False


def count_items(db: Session, playlist_id: int) -> int:
    return db.query(PlaylistItem).filter(PlaylistItem.playlist_id == playlist_id).count()


def list_visible(db: Session, workspace_id: int, user: User) -> list[Playlist]:
    rows = (
        db.query(Playlist)
        .filter(Playlist.workspace_id == workspace_id)
        .order_by(Playlist.updated_at.desc())
        .all()
    )
    return [p for p in rows if can_see(p, user)]


def get_items(db: Session, playlist_id: int) -> list[tuple[PlaylistItem, Track | None]]:
    items = (
        db.query(PlaylistItem)
        .filter(PlaylistItem.playlist_id == playlist_id)
        .order_by(PlaylistItem.position.asc(), PlaylistItem.id.asc())
        .all()
    )
    out: list[tuple[PlaylistItem, Track | None]] = []
    for it in items:
        out.append((it, db.get(Track, it.track_id)))
    return out


def next_position(db: Session, playlist_id: int) -> int:
    last = (
        db.query(PlaylistItem)
        .filter(PlaylistItem.playlist_id == playlist_id)
        .order_by(PlaylistItem.position.desc())
        .first()
    )
    return (last.position + 1) if last else 0


def reindex(db: Session, playlist_id: int, item_ids: list[int]) -> None:
    existing = {
        it.id: it
        for it in db.query(PlaylistItem).filter(PlaylistItem.playlist_id == playlist_id).all()
    }
    if set(item_ids) != set(existing.keys()):
        raise ValueError("REORDER_MISMATCH")
    # temp shift to avoid unique constraint clashes
    for i, iid in enumerate(item_ids):
        existing[iid].position = 10_000 + i
    db.flush()
    for i, iid in enumerate(item_ids):
        existing[iid].position = i
