"""Wave12 playlists API (CAP-PLAYLIST · CAP-PLAYLIST-SHARE)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership
from ..models import Playlist, PlaylistItem, Track, User
from ..services import playlists as pl
from ..services.library import track_to_dict

router = APIRouter(tags=["playlists"])


class PlaylistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    visibility: str | None = None  # default private
    collab_mode: str | None = None


class PlaylistPatch(BaseModel):
    name: str | None = None
    visibility: str | None = None
    collab_mode: str | None = None


class ItemAdd(BaseModel):
    track_id: int
    position: int | None = None


class ReorderBody(BaseModel):
    item_ids: list[int]


class PlayBody(BaseModel):
    mode: str = "replace"  # replace|insert_next


def _code(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _load(db: Session, workspace_id: int, playlist_id: int, user: User) -> Playlist:
    p = db.get(Playlist, playlist_id)
    if not p or p.workspace_id != workspace_id:
        raise _code(404, "PLAYLIST_NOT_FOUND", "歌单不存在")
    if not pl.can_see(p, user):
        raise _code(403, "PLAYLIST_FORBIDDEN", "无权访问该歌单")
    return p


def _require_write(db: Session, workspace_id: int, p: Playlist, user: User) -> None:
    m = require_membership(workspace_id, user, db, "viewer")
    if not pl.can_write(p, m, user):
        raise _code(403, "PLAYLIST_FORBIDDEN", "无权编辑歌单")


@router.get("/workspaces/{workspace_id}/playlists")
def list_playlists(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    rows = pl.list_visible(db, workspace_id, user)
    return [
        pl.playlist_to_dict(p, item_count=pl.count_items(db, p.id)) for p in rows
    ]


@router.post("/workspaces/{workspace_id}/playlists")
def create_playlist(
    workspace_id: int,
    body: PlaylistCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    vis = body.visibility or "private"
    if vis not in ("private", "workspace"):
        raise _code(400, "PLAYLIST_INVALID", "visibility 非法")
    collab = body.collab_mode or "owner_edit"
    if collab not in ("owner_edit", "editors_edit"):
        raise _code(400, "PLAYLIST_INVALID", "collab_mode 非法")
    p = Playlist(
        workspace_id=workspace_id,
        owner_user_id=user.id,
        name=body.name.strip(),
        visibility=vis,
        collab_mode=collab,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return pl.playlist_to_dict(p, item_count=0)


@router.get("/workspaces/{workspace_id}/playlists/{playlist_id}")
def get_playlist(
    workspace_id: int,
    playlist_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    return pl.playlist_to_dict(p, item_count=pl.count_items(db, p.id))


@router.patch("/workspaces/{workspace_id}/playlists/{playlist_id}")
def patch_playlist(
    workspace_id: int,
    playlist_id: int,
    body: PlaylistPatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    _require_write(db, workspace_id, p, user)
    if body.name is not None:
        p.name = body.name.strip()
    if body.visibility is not None:
        if body.visibility not in ("private", "workspace"):
            raise _code(400, "PLAYLIST_INVALID", "visibility 非法")
        p.visibility = body.visibility
    if body.collab_mode is not None:
        if body.collab_mode not in ("owner_edit", "editors_edit"):
            raise _code(400, "PLAYLIST_INVALID", "collab_mode 非法")
        p.collab_mode = body.collab_mode
    db.commit()
    db.refresh(p)
    return pl.playlist_to_dict(p, item_count=pl.count_items(db, p.id))


@router.delete("/workspaces/{workspace_id}/playlists/{playlist_id}")
def delete_playlist(
    workspace_id: int,
    playlist_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    _require_write(db, workspace_id, p, user)
    db.query(PlaylistItem).filter(PlaylistItem.playlist_id == p.id).delete()
    db.delete(p)
    db.commit()
    return {"ok": True}


@router.get("/workspaces/{workspace_id}/playlists/{playlist_id}/items")
def list_items(
    workspace_id: int,
    playlist_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    return [pl.item_to_dict(it, tr) for it, tr in pl.get_items(db, p.id)]


@router.post("/workspaces/{workspace_id}/playlists/{playlist_id}/items")
def add_item(
    workspace_id: int,
    playlist_id: int,
    body: ItemAdd,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    _require_write(db, workspace_id, p, user)
    t = db.get(Track, body.track_id)
    if not t or t.workspace_id != workspace_id:
        raise _code(400, "TRACK_NOT_IN_WS", "曲目不在本工作区")
    pos = body.position if body.position is not None else pl.next_position(db, p.id)
    it = PlaylistItem(playlist_id=p.id, track_id=t.id, position=pos)
    db.add(it)
    db.commit()
    db.refresh(it)
    return pl.item_to_dict(it, t)


@router.patch("/workspaces/{workspace_id}/playlists/{playlist_id}/items/reorder")
def reorder_items(
    workspace_id: int,
    playlist_id: int,
    body: ReorderBody,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    _require_write(db, workspace_id, p, user)
    try:
        pl.reindex(db, p.id, body.item_ids)
    except ValueError:
        raise _code(400, "PLAYLIST_INVALID", "重排列表与现有项不一致") from None
    db.commit()
    return [pl.item_to_dict(it, tr) for it, tr in pl.get_items(db, p.id)]


@router.delete("/workspaces/{workspace_id}/playlists/{playlist_id}/items/{item_id}")
def delete_item(
    workspace_id: int,
    playlist_id: int,
    item_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    _require_write(db, workspace_id, p, user)
    it = db.get(PlaylistItem, item_id)
    if not it or it.playlist_id != p.id:
        raise _code(404, "PLAYLIST_NOT_FOUND", "歌单项不存在")
    db.delete(it)
    db.commit()
    return {"ok": True}


@router.post("/workspaces/{workspace_id}/playlists/{playlist_id}/play")
def play_playlist(
    workspace_id: int,
    playlist_id: int,
    body: PlayBody,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    p = _load(db, workspace_id, playlist_id, user)
    pairs = pl.get_items(db, p.id)
    tracks = [track_to_dict(tr) for _, tr in pairs if tr and tr.ready]
    if not tracks:
        raise _code(400, "PLAYLIST_EMPTY", "歌单无可播放曲目")
    mode = body.mode if body.mode in ("replace", "insert_next") else "replace"
    return {"mode": mode, "queue": tracks, "started": True, "count": len(tracks)}
