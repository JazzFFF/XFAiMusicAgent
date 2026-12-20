"""Wave8 partner API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership, require_project_lock
from ..models import Project, User
from ..services import partner as svc
from ..services import library as lib

router = APIRouter(tags=["partner"])


def _http(exc: svc.PartnerError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.message})


class PartnerConfigPut(BaseModel):
    provider_id: str = "sandbox.demo"
    endpoint: str = ""
    api_key: str = ""
    lib_search: bool = True
    lyric_search: bool = True


class PreviewIn(BaseModel):
    partner_track_id: str


class FromPartnerIn(BaseModel):
    partner_track_id: str
    title: str = ""
    artist: str = ""
    duration_ms: int = 0


class LyricImportIn(BaseModel):
    project_id: int
    partner_lyric_id: str = ""
    title: str = ""
    sections: list[dict] = Field(default_factory=list)
    snippet: str = ""


@router.get("/workspaces/{workspace_id}/partner/config")
def get_config(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    row = svc.get_or_create_config(db, workspace_id)
    return svc.config_to_dict(row)


@router.put("/workspaces/{workspace_id}/partner/config")
def put_config(
    workspace_id: int,
    body: PartnerConfigPut,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "PARTNER_FORBIDDEN", "message": "Viewer 不可配置 partner"},
        )
    row = svc.put_config(
        db,
        workspace_id,
        provider_id=body.provider_id,
        endpoint=body.endpoint,
        api_key=body.api_key,
        lib_search=body.lib_search,
        lyric_search=body.lyric_search,
    )
    return svc.config_to_dict(row)


@router.post("/workspaces/{workspace_id}/partner/probe")
def probe(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "PARTNER_FORBIDDEN", "message": "Viewer 不可测通"},
        )
    try:
        return svc.probe(db, workspace_id)
    except svc.PartnerError as e:
        raise _http(e) from e


@router.get("/workspaces/{workspace_id}/partner/capabilities")
def capabilities(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    return svc.capabilities(db, workspace_id)


@router.get("/library/partner/search")
def partner_search(
    workspace_id: int = Query(...),
    q: str = "",
    page: int = 1,
    limit: int = 20,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    try:
        return svc.search_tracks(db, workspace_id, q, page=page, limit=limit)
    except svc.PartnerError as e:
        raise _http(e) from e


@router.post("/library/partner/preview")
def partner_preview(
    body: PreviewIn,
    workspace_id: int = Query(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    try:
        return svc.preview(db, workspace_id, body.partner_track_id)
    except svc.PartnerError as e:
        raise _http(e) from e


@router.get("/library/partner/preview-stream")
def partner_preview_stream(
    workspace_id: int = Query(...),
    partner_track_id: str = "",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    try:
        svc.require_lib(db, workspace_id)
        if (partner_track_id or "").endswith("-2") or "deny" in (partner_track_id or "").lower():
            raise svc.PartnerError("PARTNER_PREVIEW_DENIED", "无试听权", 403)
        data = svc._minimal_wav_bytes()
        return Response(content=data, media_type="audio/wav")
    except svc.PartnerError as e:
        raise _http(e) from e


@router.post("/library/from-partner")
def from_partner(
    body: FromPartnerIn,
    workspace_id: int = Query(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "PARTNER_FORBIDDEN", "message": "Viewer 不可入库"},
        )
    try:
        t = svc.from_partner(
            db,
            workspace_id=workspace_id,
            partner_track_id=body.partner_track_id,
            title=body.title,
            artist=body.artist,
            duration_ms=body.duration_ms,
        )
    except svc.PartnerError as e:
        raise _http(e) from e
    return lib.track_to_dict(t)


@router.get("/lyrics/partner/search")
def lyric_partner_search(
    workspace_id: int = Query(...),
    q: str = "",
    page: int = 1,
    limit: int = 20,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    try:
        return svc.search_lyrics(db, workspace_id, q, page=page, limit=limit)
    except svc.PartnerError as e:
        raise _http(e) from e


@router.post("/lyrics/partner/import-draft")
def lyric_import_draft(
    body: LyricImportIn,
    workspace_id: int = Query(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    try:
        svc.require_lyric(db, workspace_id)
    except svc.PartnerError as e:
        raise _http(e) from e
    p = db.get(Project, body.project_id)
    if not p or p.workspace_id != workspace_id:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_project_lock(p.id, user, db)
    sections = body.sections or svc.lyric_full_text(None, body.snippet)
    # Draft only: return payload; do NOT overwrite LyricsDoc (adopt stays TR-LYRIC)
    return {
        "ok": True,
        "draft": True,
        "project_id": p.id,
        "partner_lyric_id": body.partner_lyric_id,
        "title": body.title,
        "sections": sections,
        "message": "已导入为草稿 · 不覆盖已采纳歌词",
    }
