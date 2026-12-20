"""Library / listen-line API (CAP-LIB · CAP-LEGAL)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership
from ..models import User
from ..services import library as lib
from ..services.license import LicenseError
from ..services import drm as drm_svc

router = APIRouter(tags=["library"])


class FromAssetBody(BaseModel):
    asset_id: int
    title: str | None = None
    artist: str = ""


def _http_license(exc: LicenseError) -> HTTPException:
    return HTTPException(status_code=403, detail={"code": exc.code, "message": exc.message})


def _http_drm(exc: drm_svc.DrmError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.message})


@router.get("/library/tracks")
def list_tracks(
    workspace_id: int = Query(...),
    q: str = "",
    source: str = "",
    page: int = 1,
    limit: int = 50,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    rows, total = lib.list_tracks(
        db, workspace_id=workspace_id, q=q, source=source, page=page, limit=limit
    )
    return {
        "items": [lib.track_to_dict(t) for t in rows],
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/library/tracks/{track_id}")
def get_track(
    track_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..models import Track

    t = db.get(Track, track_id)
    if not t:
        raise HTTPException(status_code=404, detail="曲目不存在")
    require_membership(t.workspace_id, user, db, "viewer")
    return lib.track_to_dict(t)


@router.post("/library/from-asset")
def from_asset(
    body: FromAssetBody,
    workspace_id: int = Query(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    try:
        t = lib.from_asset(
            db,
            workspace_id=workspace_id,
            asset_id=body.asset_id,
            title=body.title,
            artist=body.artist,
        )
    except LicenseError as e:
        raise _http_license(e) from e
    except ValueError as e:
        code = str(e)
        raise HTTPException(status_code=400, detail={"code": code, "message": code}) from e
    return lib.track_to_dict(t)


@router.post("/library/import")
async def import_track(
    workspace_id: int = Query(...),
    ack_rights: str = Form("false"),
    title: str = Form(""),
    artist: str = Form(""),
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    data = await file.read()
    ack = str(ack_rights).lower() in ("1", "true", "yes", "on")
    try:
        t = lib.import_bytes(
            db,
            workspace_id=workspace_id,
            data=data,
            filename=file.filename or "upload.bin",
            title=title,
            artist=artist,
            ack_rights=ack,
        )
    except LicenseError as e:
        raise _http_license(e) from e
    except ValueError as e:
        code = str(e)
        raise HTTPException(status_code=400, detail={"code": code, "message": code}) from e
    return lib.track_to_dict(t)


@router.get("/library/tracks/{track_id}/stream")
def stream_track(
    track_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..models import Track

    t = db.get(Track, track_id)
    if not t:
        raise HTTPException(status_code=404, detail="曲目不存在")
    require_membership(t.workspace_id, user, db, "viewer")
    if not t.ready:
        raise HTTPException(
            status_code=409, detail={"code": "AUDIO_NOT_READY", "message": "曲目未就绪"}
        )
    path = lib.resolve_track_file(t, db)
    if not path or not path.is_file():
        raise HTTPException(
            status_code=409, detail={"code": "AUDIO_NOT_READY", "message": "媒体文件缺失"}
        )
    media = "audio/wav"
    suf = path.suffix.lower()
    if suf == ".mp3":
        media = "audio/mpeg"
    elif suf == ".ogg":
        media = "audio/ogg"
    elif suf == ".flac":
        media = "audio/flac"
    elif suf == ".m4a":
        media = "audio/mp4"
    return FileResponse(path, media_type=media, filename=path.name)


@router.delete("/library/tracks/{track_id}")
def delete_track(
    track_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..models import Track

    t = db.get(Track, track_id)
    if not t:
        raise HTTPException(status_code=404, detail="曲目不存在")
    require_membership(t.workspace_id, user, db, "editor")
    lib.delete_track(db, t)
    return {"ok": True}


@router.get("/library/tracks/{track_id}/drm")
def drm_status(
    track_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..models import Track

    t = db.get(Track, track_id)
    if not t:
        raise HTTPException(status_code=404, detail="曲目不存在")
    require_membership(t.workspace_id, user, db, "viewer")
    try:
        return drm_svc.status(db, track_id)
    except drm_svc.DrmError as e:
        raise _http_drm(e) from e


@router.post("/library/tracks/{track_id}/drm/download")
def drm_download(
    track_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..models import Track

    t = db.get(Track, track_id)
    if not t:
        raise HTTPException(status_code=404, detail="曲目不存在")
    m = require_membership(t.workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "DRM_FORBIDDEN", "message": "Viewer 不可下载 DRM 离线"},
        )
    try:
        return drm_svc.download(db, track_id)
    except drm_svc.DrmError as e:
        raise _http_drm(e) from e
