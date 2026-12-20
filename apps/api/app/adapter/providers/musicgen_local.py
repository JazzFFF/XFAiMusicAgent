"""MusicGen local HTTP provider — CAP-GEN-10 / F1.

Contract (local server):
  GET  {base}/health → {ok, latency_ms?}
  POST {base}/v1/generate → {ok, artifacts:[{role,format,bytes_b64|url,duration_ms}], ...}
"""

from __future__ import annotations

import base64
import json
import os
import time
from typing import Any
from urllib import error, request


class MusicGenLocalError(Exception):
    def __init__(self, code: str, message: str, request_id: str = ""):
        self.code = code
        self.message = message
        self.request_id = request_id
        super().__init__(message)


def resolve_base(config: dict[str, Any] | None = None) -> str:
    cfg = config or {}
    return str(
        cfg.get("musicgen_base_url")
        or cfg.get("endpoint")
        or cfg.get("base_url")
        or os.environ.get("MUSICGEN_LOCAL_URL")
        or "http://127.0.0.1:8090"
    ).rstrip("/")


def is_musicgen_local_config(config: dict[str, Any] | None = None) -> bool:
    cfg = config or {}
    provider = str(cfg.get("music_provider") or "").lower()
    if provider in ("musicgen", "musicgen_local", "local_musicgen"):
        return True
    ep = str(cfg.get("endpoint") or cfg.get("base_url") or cfg.get("musicgen_base_url") or "").lower()
    if "8090" in ep or "musicgen" in ep:
        return True
    return bool(os.environ.get("MUSICGEN_LOCAL_URL"))


def _http_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 120.0,
) -> dict[str, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = request.Request(url, data=data, headers=headers, method=method)
    with request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def probe(config: dict[str, Any] | None = None) -> dict[str, Any]:
    base = resolve_base(config)
    started = time.perf_counter()
    try:
        raw = _http_json("GET", f"{base}/health", timeout=8.0)
        latency_ms = int((time.perf_counter() - started) * 1000)
        if not raw.get("ok"):
            return {
                "ok": False,
                "latency_ms": latency_ms,
                "code": str(raw.get("code") or "RT_PROBE_FAILED"),
                "message": str(raw.get("message") or "MusicGen local 未就绪"),
            }
        return {"ok": True, "latency_ms": max(latency_ms, 1), "source": "musicgen_local"}
    except error.HTTPError as e:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "ok": False,
            "latency_ms": latency_ms,
            "code": "RT_PROBE_FAILED",
            "message": f"HTTP {e.code}",
        }
    except (error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "ok": False,
            "latency_ms": latency_ms,
            "code": "RT_PROBE_FAILED",
            "message": str(e)[:200] or "MusicGen local 不可达",
        }


def generate(payload: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Never stub-succeed. Returns artifacts with in-memory bytes."""
    base = resolve_base(config)
    brief = str(payload.get("brief") or payload.get("lyrics") or payload.get("text") or "").strip()
    if not brief:
        raise MusicGenLocalError("GEN_INVALID_INPUT", "brief 不能为空")
    body = {
        "prompt": brief,
        "duration_sec": float(payload.get("duration_sec") or 8),
        "instrumental": bool(payload.get("instrumental", True)),
        "seed": payload.get("seed"),
    }
    try:
        raw = _http_json("POST", f"{base}/v1/generate", body, timeout=600.0)
    except error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            detail = {}
        raise MusicGenLocalError(
            str(detail.get("code") or "PROVIDER_FAILED"),
            str(detail.get("message") or f"HTTP {e.code}"),
            str(detail.get("request_id") or ""),
        ) from e
    except (error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
        raise MusicGenLocalError("GEN_NOT_CONFIGURED", f"MusicGen local 不可达: {e}") from e

    if not raw.get("ok"):
        raise MusicGenLocalError(
            str(raw.get("code") or "PROVIDER_FAILED"),
            str(raw.get("message") or "生成失败"),
            str(raw.get("request_id") or ""),
        )

    artifacts_out: list[dict[str, Any]] = []
    for art in raw.get("artifacts") or []:
        data = art.get("bytes")
        if isinstance(data, str):
            data = base64.b64decode(data)
        b64 = art.get("bytes_b64")
        if data is None and b64:
            data = base64.b64decode(b64)
        if not data and art.get("url"):
            with request.urlopen(str(art["url"]), timeout=60) as resp:
                data = resp.read()
        if not data:
            continue
        artifacts_out.append(
            {
                "role": art.get("role") or "master",
                "format": art.get("format") or "wav",
                "bytes": data,
                "duration_ms": art.get("duration_ms"),
            }
        )
    if not artifacts_out:
        raise MusicGenLocalError("PROVIDER_NO_AUDIO", "无 artifacts")

    source = str(raw.get("source") or "musicgen_local")
    return {
        "ok": True,
        "source": source,
        "provider_request_id": raw.get("request_id") or raw.get("provider_request_id") or "",
        "artifacts": artifacts_out,
        "raw_meta": {"fixture": source.endswith("fixture"), "server": base},
    }
