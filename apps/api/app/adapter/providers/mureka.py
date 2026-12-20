"""Mureka MusicProvider — CAP-GEN (Spike G1).

Docs: https://platform.mureka.ai/docs/en/quickstart.html
Endpoints: POST /v1/song/generate · /v1/instrumental/generate · query poll · download URL.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any
from urllib import error, request


DEFAULT_BASE = "https://api.mureka.ai"
POLL_INTERVAL_SEC = 5
POLL_TIMEOUT_SEC = 600


class MurekaError(Exception):
    def __init__(self, code: str, message: str, request_id: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.request_id = request_id


def resolve_api_key(config: dict[str, Any] | None = None) -> str:
    cfg = config or {}
    return str(
        cfg.get("mureka_api_key")
        or cfg.get("api_key")
        or os.environ.get("MUREKA_API_KEY")
        or ""
    ).strip()


def resolve_base_url(config: dict[str, Any] | None = None) -> str:
    cfg = config or {}
    return str(
        cfg.get("mureka_base_url")
        or cfg.get("music_endpoint")
        or (
            cfg.get("endpoint")
            if "mureka" in str(cfg.get("endpoint") or "").lower()
            else ""
        )
        or os.environ.get("MUREKA_BASE_URL")
        or DEFAULT_BASE
    ).rstrip("/")


def is_mureka_music_config(config: dict[str, Any] | None = None) -> bool:
    cfg = config or {}
    provider = str(cfg.get("music_provider") or cfg.get("provider") or "").lower()
    if provider == "mureka":
        return True
    ep = str(cfg.get("endpoint") or cfg.get("base_url") or "").lower()
    if "mureka" in ep:
        return True
    if resolve_api_key(cfg) and not (cfg.get("endpoint") or cfg.get("base_url")):
        # Key-only / env-backed music runtime
        return bool(os.environ.get("MUREKA_API_KEY") or cfg.get("mureka_api_key") or cfg.get("api_key"))
    return bool(os.environ.get("MUREKA_API_KEY")) and provider in ("", "mureka", "auto")


def _headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _http_json(
    method: str,
    url: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, headers=_headers(api_key), method=method)
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        trace = None
        msg = body[:300]
        try:
            parsed = json.loads(body)
            trace = parsed.get("trace_id")
            err = parsed.get("error") or {}
            if isinstance(err, dict):
                msg = str(err.get("message") or msg)
            elif isinstance(parsed.get("message"), str):
                msg = parsed["message"]
        except json.JSONDecodeError:
            pass
        if e.code in (401, 403):
            raise MurekaError("GEN_AUTH_FAILED", f"HTTP {e.code}: {msg}", trace) from e
        raise MurekaError("PROVIDER_HTTP_ERROR", f"HTTP {e.code}: {msg}", trace) from e
    except TimeoutError as e:
        raise MurekaError("GEN_TIMEOUT", "HTTP timeout") from e
    except error.URLError as e:
        raise MurekaError("PROVIDER_UNREACHABLE", str(e.reason)[:200]) from e


def _download(url: str, timeout: float = 120.0) -> bytes:
    req = request.Request(url, method="GET")
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except error.HTTPError as e:
        raise MurekaError("PROVIDER_DOWNLOAD_FAILED", f"download HTTP {e.code}") from e
    except (error.URLError, TimeoutError) as e:
        raise MurekaError("PROVIDER_DOWNLOAD_FAILED", str(e)[:200]) from e


def probe(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Auth-oriented probe without starting a billable generation when possible."""
    api_key = resolve_api_key(config)
    if not api_key:
        return {
            "ok": False,
            "code": "RT_NOT_CONFIGURED",
            "message": "未配置 Mureka API Key（config 或 MUREKA_API_KEY）",
        }
    base = resolve_base_url(config)
    started = time.perf_counter()
    # Invalid task id: 404/400 with valid auth vs 401/403
    url = f"{base}/v1/song/query/__xfai_probe__"
    try:
        _http_json("GET", url, api_key, timeout=12.0)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {"ok": True, "latency_ms": max(latency_ms, 1)}
    except MurekaError as e:
        latency_ms = int((time.perf_counter() - started) * 1000)
        if e.code == "GEN_AUTH_FAILED":
            return {
                "ok": False,
                "latency_ms": latency_ms,
                "code": "RT_PROBE_FAILED",
                "message": e.message,
            }
        # 404/400/etc. after auth → key accepted
        if e.code == "PROVIDER_HTTP_ERROR":
            return {"ok": True, "latency_ms": max(latency_ms, 1)}
        return {
            "ok": False,
            "latency_ms": latency_ms,
            "code": "RT_PROBE_FAILED",
            "message": e.message,
        }


def _poll(base: str, api_key: str, query_path: str, task_id: str) -> dict[str, Any]:
    deadline = time.time() + POLL_TIMEOUT_SEC
    terminal = {"succeeded", "failed", "timeouted", "cancelled"}
    url = f"{base}{query_path}/{task_id}"
    last: dict[str, Any] = {}
    while True:
        last = _http_json("GET", url, api_key, timeout=30.0)
        status = str(last.get("status") or "")
        if status in terminal:
            if status != "succeeded":
                reason = str(last.get("failed_reason") or status)
                raise MurekaError(
                    "GEN_TIMEOUT" if status == "timeouted" else "PROVIDER_FAILED",
                    reason,
                    str(last.get("trace_id") or task_id),
                )
            return last
        if time.time() > deadline:
            raise MurekaError(
                "GEN_TIMEOUT",
                f"poll exceeded {POLL_TIMEOUT_SEC}s (last={status})",
                str(last.get("trace_id") or task_id),
            )
        time.sleep(POLL_INTERVAL_SEC)


def _pick_audio(choice: dict[str, Any]) -> tuple[bytes, str, int]:
    """Prefer wav, then flac, then mp3/url."""
    duration_ms = int(choice.get("duration") or 0)
    for fmt, key in (("wav", "wav_url"), ("flac", "flac_url"), ("mp3", "url")):
        url = choice.get(key)
        if url:
            return _download(str(url)), fmt, duration_ms
    raise MurekaError("PROVIDER_NO_AUDIO", "choices 无音频 URL")


def generate(payload: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    """MusicProvider.generate → artifacts (bytes in-memory). Never stub."""
    api_key = resolve_api_key(config)
    if not api_key:
        raise MurekaError("GEN_NOT_CONFIGURED", "未配置 Mureka API Key")

    base = resolve_base_url(config)
    lyrics = str(payload.get("lyrics") or "").strip()
    brief = str(payload.get("brief") or payload.get("prompt") or payload.get("text") or "").strip()
    model = str(payload.get("model") or (config or {}).get("model") or "auto")
    instrumental = bool(payload.get("instrumental"))

    if lyrics and not instrumental:
        path_gen = "/v1/song/generate"
        path_query = "/v1/song/query"
        body: dict[str, Any] = {"lyrics": lyrics[:3000], "model": model, "n": 1}
        if brief:
            body["prompt"] = brief[:1024]
    else:
        path_gen = "/v1/instrumental/generate"
        path_query = "/v1/instrumental/query"
        if not brief and not lyrics:
            raise MurekaError("GEN_INVALID_INPUT", "brief/prompt 不能为空")
        body = {"model": model, "n": 1, "prompt": (brief or lyrics)[:1024]}

    task = _http_json("POST", f"{base}{path_gen}", api_key, body, timeout=60.0)
    task_id = str(task.get("id") or "")
    if not task_id:
        raise MurekaError("PROVIDER_HTTP_ERROR", "响应缺少 task id", task.get("trace_id"))

    result = _poll(base, api_key, path_query, task_id)
    choices = result.get("choices") or []
    if not choices:
        raise MurekaError("PROVIDER_NO_AUDIO", "无 choices", task_id)

    data, fmt, duration_ms = _pick_audio(choices[0])
    if not data:
        raise MurekaError("PROVIDER_NO_AUDIO", "空音频字节", task_id)

    return {
        "ok": True,
        "source": "mureka",
        "provider_request_id": task_id,
        "trace_id": result.get("trace_id") or task.get("trace_id"),
        "artifacts": [
            {
                "role": "master",
                "bytes": data,
                "format": fmt,
                "duration_ms": duration_ms,
            }
        ],
        "raw_meta": {
            "model": result.get("model") or model,
            "status": result.get("status"),
            "choice_index": choices[0].get("index", 0),
        },
    }
