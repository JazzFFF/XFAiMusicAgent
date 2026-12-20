"""Wave10 CONVERT routes — wav↔mp3."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership
from ..models import AudioAsset, Project, User
from ..services import convert as conv
from ..services.transcode import TranscodeError

router = APIRouter(tags=["convert"])


class ConvertIn(BaseModel):
    source_type: str = Field(pattern="^(track|asset)$")
    source_id: int
    target_format: str = Field(pattern="^(mp3|wav|flac)$")


def _http(exc: TranscodeError) -> HTTPException:
    status = 503 if "UNAVAILABLE" in exc.code else 400
    if exc.code == "CONVERT_NOT_FOUND":
        status = 404
    return HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message})


@router.post("/workspaces/{workspace_id}/convert")
def convert(
    workspace_id: int,
    body: ConvertIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "CONVERT_FORBIDDEN", "message": "Viewer 不可转换"},
        )
    try:
        if body.source_type == "track":
            return conv.convert_track(
                db,
                workspace_id=workspace_id,
                track_id=body.source_id,
                target_format=body.target_format,
            )
        asset = db.get(AudioAsset, body.source_id)
        if not asset:
            raise TranscodeError("CONVERT_NOT_FOUND", "资产不存在")
        p = db.get(Project, asset.project_id)
        if not p or p.workspace_id != workspace_id:
            raise TranscodeError("CONVERT_NOT_FOUND", "资产不属于本工作区")
        return conv.convert_asset(
            db,
            workspace_id=workspace_id,
            asset_id=body.source_id,
            target_format=body.target_format,
        )
    except TranscodeError as e:
        raise _http(e) from e
