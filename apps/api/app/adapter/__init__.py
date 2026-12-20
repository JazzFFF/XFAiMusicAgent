"""Model adapter: cloud / local / nvidia.nim / nvidia.local + Mureka / MusicGen local."""

from __future__ import annotations

import json
from typing import Any
from urllib import error, request

from .providers import mureka as mureka_provider
from .providers import musicgen_local as musicgen_provider


def _http_json(
    url: str,
    payload: dict[str, Any],
    api_key: str = "",
    timeout: float = 8.0,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = request.Request(url, data=data, headers=headers, method="POST")
    with request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _stub_result(capability_id: str, payload: dict[str, Any], runtime: str, model_id: str) -> dict[str, Any]:
    """Text/lexicon stubs — lyrics PRODUCT forbids fake success (S-LYRIC-01)."""
    import os

    result: dict[str, Any] = {
        "ok": True,
        "runtime": runtime,
        "model_id": model_id,
        "source": "stub",
    }
    if capability_id.startswith("lyrics"):
        if os.environ.get("XF_LYRICS_ALLOW_STUB", "").strip() in ("1", "true", "TRUE"):
            brief = str(payload.get("brief", "") or payload.get("instruction", ""))
            result["lyrics"] = [
                {
                    "section": "Verse",
                    "text": f"霓虹在玻璃上碎成雨\n主题：{brief[:24] or '夜城'}",
                },
                {"section": "Chorus", "text": "跑出城墙 别回头望\n灯光都替我鼓掌"},
            ]
            return result
        return {
            "ok": False,
            "code": "LYRICS_RUNTIME_DISABLED",
            "message": "未配置可用 LLM 运行时（禁止范文假成功）· 可手改后采纳，或配置 nvidia.nim 后重试",
            "runtime": runtime,
            "model_id": model_id,
            "source": "disabled",
        }
    if capability_id.startswith(("form", "harmony", "melody")):
        if os.environ.get("XF_THEORY_ALLOW_STUB", "").strip() in ("1", "true", "TRUE"):
            if capability_id.startswith("form"):
                result["form"] = "Intro 8 · Verse 16 · Pre 8 · Chorus 16 · Outro 8"
                result["sections"] = [
                    {"label": "Intro", "bars": 8},
                    {"label": "Verse", "bars": 16},
                    {"label": "Pre", "bars": 8},
                    {"label": "Chorus", "bars": 16},
                    {"label": "Outro", "bars": 8},
                ]
            elif capability_id.startswith("harmony"):
                result["harmony"] = "Am – F – C – G"
                result["chords"] = [
                    {"symbol": "Am", "start_bar": 0, "duration_bars": 2},
                    {"symbol": "F", "start_bar": 2, "duration_bars": 2},
                    {"symbol": "C", "start_bar": 4, "duration_bars": 2},
                    {"symbol": "G", "start_bar": 6, "duration_bars": 2},
                ]
            else:
                result["melody"] = "notes"
                result["notes"] = [
                    {"pitch": "A4", "start_tick": 0, "duration": 480},
                    {"pitch": "C5", "start_tick": 480, "duration": 480},
                    {"pitch": "E5", "start_tick": 960, "duration": 960},
                ]
            return result
        return {
            "ok": False,
            "code": "THEORY_RUNTIME_DISABLED",
            "message": "未配置可用 LLM 运行时（禁止范文假成功）· 可手改结构化后采纳，或配置 nvidia.nim 后重试",
            "runtime": runtime,
            "model_id": model_id,
            "source": "disabled",
        }
    if capability_id == "lexicon.expand":
        if os.environ.get("XF_LEXICON_ALLOW_STUB", "").strip() in ("1", "true", "TRUE"):
            seed = str(payload.get("seed", "光") or "光")
            result["terms"] = [f"{seed}芒", f"{seed}亮", f"近韵-{seed}"]
            return result
        return {
            "ok": False,
            "code": "LEXICON_RUNTIME_DISABLED",
            "message": "未配置可用 LLM 运行时（禁止范文假成功）· 可手建词条后使用，或配置 nvidia.nim 后重试",
            "runtime": runtime,
            "model_id": model_id,
            "source": "disabled",
        }
    result["ok"] = False
    result["code"] = "GEN_STUB_FORBIDDEN"
    result["message"] = "音频能力禁止 stub 成功"
    return result


def _try_openai_compatible(
    capability_id: str,
    payload: dict[str, Any],
    runtime: str,
    model_id: str,
    config: dict[str, Any],
) -> dict[str, Any] | None:
    endpoint = str(config.get("endpoint") or config.get("base_url") or "").rstrip("/")
    if not endpoint or "mureka" in endpoint.lower() or "8090" in endpoint or "musicgen" in endpoint.lower():
        return None
    api_key = str(config.get("api_key") or "")
    model = model_id or str(config.get("model") or "default")
    url = endpoint if endpoint.endswith("/chat/completions") else f"{endpoint}/chat/completions"
    prompt = (
        f"capability={capability_id}; input={json.dumps(payload, ensure_ascii=False)[:800]}; "
        "Reply with concise Chinese creative text."
    )
    try:
        raw = _http_json(
            url,
            {
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a music production assistant."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.7,
            },
            api_key=api_key,
        )
        text = (
            raw.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not text:
            return None
        if capability_id.startswith("lyrics"):
            return {
                "ok": True,
                "runtime": runtime,
                "model_id": model,
                "source": "http",
                "lyrics": [
                    {"section": "Verse", "text": text[:200]},
                    {"section": "Chorus", "text": text[200:400] or text[:120]},
                ],
            }
        if capability_id == "lexicon.expand":
            terms = [t.strip() for t in text.replace("、", ",").split(",") if t.strip()][:8]
            return {
                "ok": True,
                "runtime": runtime,
                "model_id": model,
                "source": "http",
                "terms": terms or [str(payload.get("seed", "光"))],
            }
        if capability_id.startswith("form"):
            return {
                "ok": True,
                "runtime": runtime,
                "model_id": model,
                "source": "http",
                "form": text[:200],
                "sections": [
                    {"label": "Intro", "bars": 8},
                    {"label": "Verse", "bars": 16},
                    {"label": "Chorus", "bars": 16},
                    {"label": "Outro", "bars": 8},
                ],
            }
        if capability_id.startswith("harmony"):
            return {
                "ok": True,
                "runtime": runtime,
                "model_id": model,
                "source": "http",
                "harmony": text[:120],
                "chords": [
                    {"symbol": "Am", "start_bar": 0, "duration_bars": 2},
                    {"symbol": "F", "start_bar": 2, "duration_bars": 2},
                    {"symbol": "C", "start_bar": 4, "duration_bars": 2},
                    {"symbol": "G", "start_bar": 6, "duration_bars": 2},
                ],
            }
        if capability_id.startswith("melody"):
            return {
                "ok": True,
                "runtime": runtime,
                "model_id": model,
                "source": "http",
                "melody": text[:200],
                "notes": [
                    {"pitch": "C4", "start_tick": 0, "duration": 480},
                    {"pitch": "E4", "start_tick": 480, "duration": 480},
                    {"pitch": "G4", "start_tick": 960, "duration": 960},
                ],
            }
        return {
            "ok": True,
            "runtime": runtime,
            "model_id": model,
            "source": "http",
            "text": text[:500],
        }
    except (error.URLError, error.HTTPError, TimeoutError, json.JSONDecodeError, KeyError):
        return None


def _audio_provider_for(runtime: str, cfg: dict[str, Any]) -> str:
    """Return 'mureka' | 'musicgen_local' | ''."""
    provider = str(cfg.get("music_provider") or "").lower()
    if provider in ("musicgen", "musicgen_local", "local_musicgen"):
        return "musicgen_local"
    if provider == "mureka":
        return "mureka"
    if runtime in ("local", "nvidia.local"):
        return "musicgen_local"
    if runtime in ("cloud", "mureka.s2"):
        return "mureka" if mureka_provider.resolve_api_key(cfg) or provider in ("", "auto", "mureka") else ""
    if mureka_provider.resolve_api_key(cfg):
        return "mureka"
    return ""

def probe_runtime(runtime: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Real health probe. Never hardcode healthy=True."""
    import time

    cfg = config or {}
    endpoint = str(cfg.get("endpoint") or cfg.get("base_url") or "").rstrip("/")
    music_provider = str(cfg.get("music_provider") or "").lower()

    which = _audio_provider_for(runtime, cfg)
    if which == "musicgen_local" or music_provider in ("musicgen", "musicgen_local"):
        return musicgen_provider.probe(cfg)
    if music_provider == "mureka" or "mureka" in endpoint.lower() or (
        not endpoint and mureka_provider.resolve_api_key(cfg)
    ):
        return mureka_provider.probe(cfg)

    api_key = str(cfg.get("api_key") or "")
    model = str(cfg.get("model") or "default")

    if not endpoint:
        if runtime in ("local", "nvidia.local"):
            return musicgen_provider.probe(cfg)
        if mureka_provider.resolve_api_key(cfg):
            return mureka_provider.probe(cfg)
        return {
            "ok": False,
            "code": "RT_NOT_CONFIGURED",
            "message": "未配置 endpoint / base_url，且无 Mureka Key",
        }

    # MusicGen health is GET /health — not chat completions
    if "8090" in endpoint or "musicgen" in endpoint.lower():
        return musicgen_provider.probe(cfg)

    url = endpoint if endpoint.endswith("/chat/completions") else f"{endpoint}/chat/completions"
    started = time.perf_counter()
    try:
        _http_json(
            url,
            {
                "model": model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 1,
                "temperature": 0,
            },
            api_key=api_key,
            timeout=12.0,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {"ok": True, "latency_ms": max(latency_ms, 1)}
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
            "message": str(e)[:200] or "probe failed",
        }


def run_capability(
    capability_id: str,
    payload: dict[str, Any],
    runtime: str,
    model_id: str,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = dict(config or {})
    if model_id and not cfg.get("model"):
        cfg["model"] = model_id

    if capability_id in ("audio.generate", "audio.regenerate"):
        which = _audio_provider_for(runtime, cfg)
        if which == "musicgen_local":
            try:
                out = musicgen_provider.generate(payload, cfg)
                out["runtime"] = runtime
                out["model_id"] = model_id or cfg.get("model") or "musicgen-local"
                return out
            except musicgen_provider.MusicGenLocalError as e:
                return {
                    "ok": False,
                    "code": e.code,
                    "message": e.message,
                    "provider_request_id": e.request_id,
                    "runtime": runtime,
                    "model_id": model_id,
                    "source": "musicgen_local",
                }
        try:
            out = mureka_provider.generate(payload, cfg)
            out["runtime"] = runtime
            out["model_id"] = model_id or cfg.get("model") or "mureka"
            return out
        except mureka_provider.MurekaError as e:
            return {
                "ok": False,
                "code": e.code,
                "message": e.message,
                "provider_request_id": e.request_id,
                "runtime": runtime,
                "model_id": model_id,
                "source": "mureka",
            }

    if capability_id.startswith(("lyrics", "form", "harmony", "lexicon", "melody")) or runtime.startswith(
        "nvidia"
    ):
        hit = _try_openai_compatible(capability_id, payload, runtime, model_id, cfg)
        if hit:
            return hit
    return _stub_result(capability_id, payload, runtime, model_id)


def mask_config(config: dict[str, Any]) -> dict[str, Any]:
    """Return config safe for API responses (api_key masked)."""
    out = dict(config)
    for key in ("api_key", "mureka_api_key"):
        val = str(out.get(key) or "")
        if val:
            if len(val) <= 8:
                out[key] = "••••"
            else:
                out[key] = f"{val[:4]}••••{val[-4:]}"
    return out


def audio_configured(runtime: str, config: dict[str, Any] | None = None) -> tuple[bool, str]:
    """Whether audio.generate may start. Returns (ok, message)."""
    cfg = config or {}
    which = _audio_provider_for(runtime, cfg)
    if which == "musicgen_local":
        return True, "musicgen_local"
    if mureka_provider.resolve_api_key(cfg):
        return True, "mureka"
    return False, "未配置 Mureka Key 或 MusicGen local endpoint"
