"""System probes — Wave10 codecs (shared ffmpeg)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..deps import current_user
from ..models import User
from ..services.transcode import codecs_status

router = APIRouter(tags=["system"])


@router.get("/system/codecs")
def get_codecs(user: User = Depends(current_user)):
    _ = user
    return codecs_status()
