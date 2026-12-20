"""AudioAsset list + stream."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership
from ..models import AudioAsset, Project, User
from ..services.assets import asset_to_dict, resolve_asset_file

router = APIRouter(tags=["assets"])


@router.get("/projects/{project_id}/assets")
def list_assets(
    project_id: int,
    variant_id: int | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    q = db.query(AudioAsset).filter(AudioAsset.project_id == project_id)
    if variant_id is not None:
        q = q.filter(AudioAsset.variant_id == variant_id)
    rows = q.order_by(AudioAsset.role.asc(), AudioAsset.id.asc()).all()
    return [asset_to_dict(a) for a in rows]


@router.get("/projects/{project_id}/assets/{asset_id}/stream")
def stream_asset(
    project_id: int,
    asset_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    asset = db.get(AudioAsset, asset_id)
    if not asset or asset.project_id != project_id:
        raise HTTPException(status_code=404, detail="资产不存在")
    if not asset.ready:
        raise HTTPException(
            status_code=409,
            detail={"code": "AUDIO_NOT_READY", "message": "音频未就绪"},
        )
    path = resolve_asset_file(asset)
    if not path:
        raise HTTPException(
            status_code=404,
            detail={"code": "AUDIO_MISSING_FILE", "message": "文件缺失"},
        )
    media = "audio/wav" if asset.format == "wav" else "application/octet-stream"
    return FileResponse(path, media_type=media, filename=path.name)
