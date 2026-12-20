"""Wave10 DRM offline license — UNSUPPORTED honest path (S-DRM-01)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from ..db import DATA_DIR
from ..models import Track
from .library import resolve_track_file
from .partner import PartnerError, get_or_create_config, provider_supports_offline

DRM_ROOT = DATA_DIR / "drm"
DRM_ROOT.mkdir(parents=True, exist_ok=True)


class DrmError(Exception):
    def __init__(self, code: str, message: str, status: int = 403):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _license_path(workspace_id: int, track_id: int) -> Path:
    d = DRM_ROOT / f"ws{workspace_id}"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"track_{track_id}.json"


def _read_license(workspace_id: int, track_id: int) -> dict | None:
    p = _license_path(workspace_id, track_id)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_license(workspace_id: int, track_id: int, payload: dict) -> None:
    p = _license_path(workspace_id, track_id)
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def status(db: Session, track_id: int) -> dict:
    t = db.get(Track, track_id)
    if not t:
        raise DrmError("DRM_NOT_FOUND", "曲目不存在", 404)
    if not (t.source or "").startswith("partner:"):
        raise DrmError("DRM_UNSUPPORTED", "非 partner 曲目不走 DRM 离线路径", 400)
    cfg = get_or_create_config(db, t.workspace_id)
    if not provider_supports_offline(cfg.provider_id or ""):
        return {
            "track_id": track_id,
            "supported": False,
            "state": "unsupported",
            "code": "DRM_UNSUPPORTED",
            "expires_at": "",
        }
    lic = _read_license(t.workspace_id, track_id)
    if not lic:
        return {
            "track_id": track_id,
            "supported": True,
            "state": "none",
            "code": "",
            "expires_at": "",
        }
    exp = lic.get("expires_at") or ""
    try:
        expired = datetime.fromisoformat(exp) < datetime.utcnow()
    except ValueError:
        expired = True
    if expired or lic.get("revoked"):
        return {
            "track_id": track_id,
            "supported": True,
            "state": "expired",
            "code": "DRM_EXPIRED",
            "expires_at": exp,
        }
    return {
        "track_id": track_id,
        "supported": True,
        "state": "cached",
        "code": "",
        "expires_at": exp,
    }


def download(db: Session, track_id: int, *, force_deny: bool = False) -> dict:
    t = db.get(Track, track_id)
    if not t:
        raise DrmError("DRM_NOT_FOUND", "曲目不存在", 404)
    if not (t.source or "").startswith("partner:"):
        raise DrmError("DRM_UNSUPPORTED", "非 partner 曲目不走 DRM 离线路径", 400)
    cfg = get_or_create_config(db, t.workspace_id)
    if not provider_supports_offline(cfg.provider_id or ""):
        raise DrmError("DRM_UNSUPPORTED", "当前 provider 无离线 DRM 能力", 501)
    if force_deny or (t.partner_track_id or "").lower().endswith("-deny"):
        raise DrmError("DRM_DENIED", "授权被拒绝", 403)
    path = resolve_track_file(t, db)
    if not path or not path.is_file():
        raise DrmError("DRM_DENIED", "无可缓存媒体", 403)
    ttl_h = int(os.environ.get("XF_PARTNER_DRM_TTL_HOURS", "24") or "24")
    expires = datetime.utcnow() + timedelta(hours=max(1, ttl_h))
    # copy bytes into drm cache folder (controlled copy — not crack)
    cache_dir = DRM_ROOT / f"ws{t.workspace_id}" / "media"
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / f"track_{t.id}{path.suffix}"
    dest.write_bytes(path.read_bytes())
    payload = {
        "track_id": t.id,
        "expires_at": expires.isoformat(),
        "media": str(dest.relative_to(DATA_DIR)).replace("\\", "/"),
        "revoked": False,
    }
    _write_license(t.workspace_id, t.id, payload)
    return {
        "ok": True,
        "track_id": t.id,
        "state": "cached",
        "expires_at": payload["expires_at"],
    }


def assert_playable(db: Session, track_id: int) -> None:
    """Call before offline partner play when DRM path is used."""
    st = status(db, track_id)
    if st.get("code") == "DRM_UNSUPPORTED" and not st.get("supported"):
        return  # fall back to normal IDB/self cache — not DRM gate
    if st.get("state") == "expired":
        raise DrmError("DRM_EXPIRED", "离线授权已过期", 403)
    if st.get("supported") and st.get("state") == "none":
        raise DrmError("DRM_DENIED", "尚未下载离线授权", 403)
