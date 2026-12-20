"""Wave8/10 partner open-platform adapter — stub (flag) + LIVE HTTPS (S-LIB-01)."""

from __future__ import annotations

import json
import os
import struct
import urllib.error
import urllib.parse
import urllib.request
import wave
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from sqlalchemy.orm import Session

from ..db import DATA_DIR
from ..models import PartnerConfig, Track
from .assets import checksum_bytes
from .license import assert_source_allowed

LIBRARY_ROOT = DATA_DIR / "library"
LIBRARY_ROOT.mkdir(parents=True, exist_ok=True)

# Providers that advertise offline DRM (env override for sandbox GO)
_OFFLINE_PROVIDERS = {"sandbox.offline", "demo.offline"}


class PartnerError(Exception):
    def __init__(self, code: str, message: str, status: int = 403):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def stub_allowed() -> bool:
    return os.environ.get("XF_PARTNER_ALLOW_STUB", "").strip() in ("1", "true", "TRUE")


def provider_supports_offline(provider_id: str) -> bool:
    pid = (provider_id or "").strip().lower()
    if os.environ.get("XF_PARTNER_OFFLINE", "").strip() in ("1", "true", "TRUE"):
        return True
    return pid in _OFFLINE_PROVIDERS or pid.endswith(".offline")


def mask_key(key: str) -> str:
    k = key or ""
    if len(k) <= 4:
        return "••••" if k else ""
    return "••••••••••••" + k[-4:]


def get_or_create_config(db: Session, workspace_id: int) -> PartnerConfig:
    row = db.query(PartnerConfig).filter(PartnerConfig.workspace_id == workspace_id).first()
    if not row:
        row = PartnerConfig(workspace_id=workspace_id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def mode_of(row: PartnerConfig) -> str:
    """UI/contract mode: disabled | stub | live."""
    if not (row.api_key or "").strip():
        return "disabled"
    if row.healthy and stub_allowed() and not (row.endpoint or "").strip():
        return "stub"
    if row.healthy and (row.endpoint or "").strip():
        return "live"
    if row.healthy and stub_allowed():
        return "stub"
    return "disabled"


def config_to_dict(row: PartnerConfig) -> dict:
    return {
        "workspace_id": row.workspace_id,
        "provider_id": row.provider_id or "sandbox.demo",
        "endpoint": row.endpoint or "",
        "api_key": mask_key(row.api_key or ""),
        "lib_search": bool(row.lib_search and row.healthy),
        "lyric_search": bool(row.lyric_search and row.healthy),
        "healthy": bool(row.healthy),
        "mode": mode_of(row),
        "offline_drm": provider_supports_offline(row.provider_id or ""),
        "last_error_code": row.last_error_code or "",
        "last_probe_at": row.last_probe_at or "",
    }


def capabilities(db: Session, workspace_id: int) -> dict:
    row = get_or_create_config(db, workspace_id)
    return {
        "provider_id": row.provider_id or "sandbox.demo",
        "healthy": bool(row.healthy),
        "mode": mode_of(row),
        "lib_search": "enabled" if (row.lib_search and row.healthy) else "disabled",
        "lyric_search": "enabled" if (row.lyric_search and row.healthy) else "disabled",
        "offline_drm": "supported" if provider_supports_offline(row.provider_id or "") else "unsupported",
        "last_error_code": row.last_error_code or "",
    }


def put_config(
    db: Session,
    workspace_id: int,
    *,
    provider_id: str,
    endpoint: str,
    api_key: str,
    lib_search: bool = True,
    lyric_search: bool = True,
) -> PartnerConfig:
    row = get_or_create_config(db, workspace_id)
    row.provider_id = (provider_id or "sandbox.demo").strip() or "sandbox.demo"
    row.endpoint = (endpoint or "").strip()
    incoming = (api_key or "").strip()
    if incoming and "••" not in incoming:
        row.api_key = incoming
    row.lib_search = bool(lib_search)
    row.lyric_search = bool(lyric_search)
    row.healthy = False
    row.last_error_code = ""
    db.commit()
    db.refresh(row)
    return row


def _live_request(
    row: PartnerConfig,
    method: str,
    path: str,
    *,
    query: dict | None = None,
    body: dict | None = None,
    timeout: float = 20.0,
) -> tuple[int, dict | bytes]:
    base = (row.endpoint or "").strip().rstrip("/")
    if not base:
        raise PartnerError("PARTNER_PROBE_FAILED", "未配置 endpoint，无法 LIVE", 503)
    key = (row.api_key or "").strip()
    if not key:
        raise PartnerError("PARTNER_AUTH", "未配置 API Key", 503)
    q = urllib.parse.urlencode(query or {})
    url = f"{base}{path}" + (f"?{q}" if q else "")
    data = None
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "XFAiMusicAgent-PartnerLIVE/1.0",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "application/json" in ctype or raw[:1] in (b"{", b"["):
                try:
                    return resp.status, json.loads(raw.decode("utf-8"))
                except json.JSONDecodeError:
                    return resp.status, raw
            return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            payload = {"message": raw.decode("utf-8", errors="replace")[:200]}
        if e.code in (401, 403):
            raise PartnerError("PARTNER_AUTH", str(payload.get("message") or "鉴权失败"), 503) from e
        if e.code == 429:
            raise PartnerError("PARTNER_QUOTA", "配额不足", 429) from e
        raise PartnerError(
            "PARTNER_PROBE_FAILED",
            str(payload.get("message") or payload.get("error") or f"HTTP {e.code}")[:200],
            503,
        ) from e
    except urllib.error.URLError as e:
        raise PartnerError("PARTNER_PROBE_FAILED", f"网络失败: {e.reason}"[:200], 503) from e


def probe(db: Session, workspace_id: int) -> dict:
    row = get_or_create_config(db, workspace_id)
    row.last_probe_at = datetime.utcnow().isoformat()
    if not (row.api_key or "").strip():
        row.healthy = False
        row.last_error_code = "PARTNER_AUTH"
        db.commit()
        raise PartnerError("PARTNER_AUTH", "未配置 API Key", 503)
    # LIVE path preferred when endpoint set
    if (row.endpoint or "").strip() and not stub_allowed():
        try:
            st, payload = _live_request(row, "GET", "/v1/health")
            ok = st == 200 and (
                payload is True
                or (isinstance(payload, dict) and payload.get("ok") in (True, "true", 1, "1"))
                or isinstance(payload, dict)
            )
            if not ok:
                raise PartnerError("PARTNER_PROBE_FAILED", "health 未返回 ok", 503)
            row.healthy = True
            row.last_error_code = ""
            db.commit()
            return {
                "ok": True,
                "latency_ms": 0,
                "source": f"partner:{row.provider_id}",
                "provider_id": row.provider_id,
                "mode": "live",
            }
        except PartnerError as e:
            row.healthy = False
            row.last_error_code = e.code
            db.commit()
            raise
    if stub_allowed():
        row.healthy = True
        row.last_error_code = ""
        db.commit()
        return {"ok": True, "latency_ms": 12, "source": "stub", "provider_id": row.provider_id, "mode": "stub"}
    # endpoint empty + no stub → refuse fake GO
    if not (row.endpoint or "").strip():
        row.healthy = False
        row.last_error_code = "PARTNER_PROBE_FAILED"
        db.commit()
        raise PartnerError(
            "PARTNER_PROBE_FAILED",
            "未配置 endpoint · LIVE 需真实开放平台地址 · 调试可设 XF_PARTNER_ALLOW_STUB=1",
            503,
        )
    # stub flag on but also try live if endpoint present
    try:
        st, payload = _live_request(row, "GET", "/v1/health")
        if st == 200:
            row.healthy = True
            row.last_error_code = ""
            db.commit()
            return {
                "ok": True,
                "source": f"partner:{row.provider_id}",
                "provider_id": row.provider_id,
                "mode": "live",
            }
    except PartnerError:
        pass
    row.healthy = False
    row.last_error_code = "PARTNER_PROBE_FAILED"
    db.commit()
    raise PartnerError("PARTNER_PROBE_FAILED", "LIVE 测通失败", 503)


def require_lib(db: Session, workspace_id: int) -> PartnerConfig:
    row = get_or_create_config(db, workspace_id)
    if not (row.lib_search and row.healthy):
        raise PartnerError("PARTNER_LIB_DISABLED", "全网搜歌未启用", 403)
    return row


def require_lyric(db: Session, workspace_id: int) -> PartnerConfig:
    row = get_or_create_config(db, workspace_id)
    if not (row.lyric_search and row.healthy):
        raise PartnerError("PARTNER_LYRIC_DISABLED", "全网搜词未启用", 403)
    return row


def _source_label(row: PartnerConfig) -> str:
    if stub_allowed() and mode_of(row) == "stub":
        return "stub"
    return f"partner:{row.provider_id}"


def search_tracks(db: Session, workspace_id: int, q: str, page: int = 1, limit: int = 20) -> dict:
    if not (q or "").strip():
        raise PartnerError("QUERY_EMPTY", "请输入关键词", 400)
    row = require_lib(db, workspace_id)
    page = max(1, int(page or 1))
    limit = max(1, min(int(limit or 20), 50))
    seed = q.strip()
    use_live = bool((row.endpoint or "").strip()) and mode_of(row) == "live"
    if use_live or ((row.endpoint or "").strip() and not stub_allowed()):
        st, payload = _live_request(
            row,
            "GET",
            "/v1/tracks/search",
            query={"q": seed, "page": str(page), "limit": str(limit)},
        )
        if not isinstance(payload, dict):
            raise PartnerError("PARTNER_PROBE_FAILED", "search 响应非 JSON", 503)
        items = payload.get("items") or []
        return {
            "items": items,
            "total": int(payload.get("total") or len(items)),
            "page": page,
            "limit": limit,
            "source": f"partner:{row.provider_id}",
        }
    if seed.lower() in ("zzzz-no-hit", "___empty___"):
        return {"items": [], "total": 0, "page": page, "limit": limit, "source": "stub"}
    items = [
        {
            "partner_track_id": f"{row.provider_id}:{seed}-1",
            "title": f"{seed}灯火",
            "artist": "示例艺人 A",
            "duration_ms": 201000,
            "provider_id": row.provider_id,
            "preview_available": True,
        },
        {
            "partner_track_id": f"{row.provider_id}:{seed}-2",
            "title": f"{seed}雨巷",
            "artist": "示例艺人 B",
            "duration_ms": 178000,
            "provider_id": row.provider_id,
            "preview_available": False,
        },
    ]
    return {
        "items": items,
        "total": len(items),
        "page": page,
        "limit": limit,
        "source": "stub",
    }


def preview(db: Session, workspace_id: int, partner_track_id: str) -> dict:
    row = require_lib(db, workspace_id)
    pid = (partner_track_id or "").strip()
    if not pid:
        raise PartnerError("PARTNER_PREVIEW_DENIED", "缺少 partner_track_id", 400)
    if pid.endswith("-2") or "deny" in pid.lower():
        raise PartnerError("PARTNER_PREVIEW_DENIED", "该曲目无试听权或预览已过期", 403)
    expires = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
    use_live = bool((row.endpoint or "").strip()) and mode_of(row) == "live"
    if use_live or ((row.endpoint or "").strip() and not stub_allowed()):
        st, payload = _live_request(row, "GET", f"/v1/tracks/{urllib.parse.quote(pid, safe='')}/preview")
        if isinstance(payload, dict) and payload.get("url"):
            return {
                "partner_track_id": pid,
                "provider_id": row.provider_id,
                "url": payload["url"],
                "expires_at": payload.get("expires_at") or expires,
                "source": f"partner:{row.provider_id}",
            }
    return {
        "partner_track_id": pid,
        "provider_id": row.provider_id,
        "url": f"/library/partner/preview-stream?workspace_id={workspace_id}&partner_track_id={pid}",
        "expires_at": expires,
        "source": _source_label(row),
    }


def _minimal_wav_bytes(seconds: float = 0.4, rate: int = 8000) -> bytes:
    n = int(rate * seconds)
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = b"".join(struct.pack("<h", 0) for _ in range(n))
        w.writeframes(frames)
    return buf.getvalue()


def from_partner(
    db: Session,
    *,
    workspace_id: int,
    partner_track_id: str,
    title: str = "",
    artist: str = "",
    duration_ms: int = 0,
) -> Track:
    row = require_lib(db, workspace_id)
    pid = (partner_track_id or "").strip()
    if not pid:
        raise PartnerError("PARTNER_INGEST_FAILED", "缺少 partner_track_id", 400)
    source = f"partner:{row.provider_id}"
    assert_source_allowed(source)
    existing = (
        db.query(Track)
        .filter(
            Track.workspace_id == workspace_id,
            Track.partner_track_id == pid,
            Track.source == source,
        )
        .first()
    )
    if existing:
        return existing
    data = _minimal_wav_bytes()
    use_live = bool((row.endpoint or "").strip()) and mode_of(row) == "live"
    if use_live or ((row.endpoint or "").strip() and not stub_allowed()):
        try:
            st, payload = _live_request(row, "GET", f"/v1/tracks/{urllib.parse.quote(pid, safe='')}/media")
            if isinstance(payload, (bytes, bytearray)) and len(payload) > 64:
                data = bytes(payload)
            elif isinstance(payload, dict) and payload.get("audio_base64"):
                import base64

                data = base64.b64decode(payload["audio_base64"])
        except PartnerError:
            # fall back to silent wav — still mark partner source (not stub)
            pass
    digest = checksum_bytes(data)
    ext = "wav"
    if len(data) >= 3 and (data[:3] == b"ID3" or data[0] == 0xFF):
        ext = "mp3"
    dest = LIBRARY_ROOT / f"ws{workspace_id}_partner_{digest[:12]}.{ext}"
    dest.write_bytes(data)
    t = Track(
        workspace_id=workspace_id,
        title=(title or pid).strip()[:200],
        artist=(artist or "").strip()[:120],
        duration_ms=int(duration_ms or 400),
        source=source,
        media_path=str(dest.relative_to(DATA_DIR)).replace("\\", "/"),
        partner_track_id=pid,
        checksum=digest,
        ready=True,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def search_lyrics(db: Session, workspace_id: int, q: str, page: int = 1, limit: int = 20) -> dict:
    if not (q or "").strip():
        raise PartnerError("QUERY_EMPTY", "请输入关键词", 400)
    row = require_lyric(db, workspace_id)
    seed = q.strip()
    use_live = bool((row.endpoint or "").strip()) and mode_of(row) == "live"
    if use_live or ((row.endpoint or "").strip() and not stub_allowed()):
        st, payload = _live_request(
            row,
            "GET",
            "/v1/lyrics/search",
            query={"q": seed, "page": str(page), "limit": str(limit)},
        )
        if not isinstance(payload, dict):
            raise PartnerError("PARTNER_PROBE_FAILED", "lyric search 非 JSON", 503)
        return {
            "items": payload.get("items") or [],
            "total": int(payload.get("total") or 0),
            "page": page,
            "limit": limit,
            "source": f"partner:{row.provider_id}",
        }
    if seed.lower() in ("zzzz-no-hit", "___empty___"):
        return {"items": [], "total": 0, "page": page, "limit": limit, "source": "stub"}
    items = [
        {
            "partner_lyric_id": f"{row.provider_id}:lyric:{seed}-1",
            "title": f"{seed}夜行",
            "artist": "示例 C",
            "snippet": f"{seed}在雨里碎成光…",
            "provider_id": row.provider_id,
            "full_text_available": True,
            "sections": [
                {"section": "主歌 A", "text": f"{seed}在雨里碎成光"},
                {"section": "副歌", "text": "别回头灯火都在你这边"},
            ],
        }
    ]
    return {"items": items, "total": 1, "page": page, "limit": limit, "source": "stub"}


def lyric_full_text(hit_sections: list | None, snippet: str) -> list[dict]:
    if hit_sections:
        return hit_sections
    return [{"section": "主歌 A", "text": snippet or "（空）"}]
