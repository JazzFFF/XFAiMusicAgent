#!/usr/bin/env python3
"""Local MusicGen HTTP wrapper (F1).

Endpoints:
  GET  /health
  POST /v1/generate  JSON {prompt, duration_sec?, instrumental?, seed?}

Modes:
  - Real: set MUSICGEN_MODEL (default facebook/musicgen-small) + torch/transformers
  - Fixture (pipeline only, NOT CAP-GEN-10 PRODUCT): XF_MUSICGEN_FIXTURE=1

Run:
  cd apps/api
  set XF_MUSICGEN_FIXTURE=1
  python scripts/musicgen_local_server.py
  # listens 127.0.0.1:8090
"""

from __future__ import annotations

import base64
import json
import math
import os
import struct
import time
import uuid
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from urllib.parse import urlparse


HOST = os.environ.get("MUSICGEN_HOST", "127.0.0.1")
PORT = int(os.environ.get("MUSICGEN_PORT", "8090"))
FIXTURE = os.environ.get("XF_MUSICGEN_FIXTURE", "").strip() in ("1", "true", "yes")
MODEL_ID = os.environ.get("MUSICGEN_MODEL", "facebook/musicgen-small")

_MODEL = None
_PROCESSOR = None
_LOAD_ERROR = ""


def _make_fixture_wav(seconds: float = 3.0, rate: int = 32000) -> bytes:
    """Procedural multi-tone WAV for adapter E2E — labeled fixture, not MusicGen."""
    n = int(seconds * rate)
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            t = i / rate
            # chord-ish stack — not a sine stub claim as product music
            s = (
                0.22 * math.sin(2 * math.pi * 196 * t)
                + 0.18 * math.sin(2 * math.pi * 247 * t)
                + 0.12 * math.sin(2 * math.pi * 294 * t)
                + 0.05 * math.sin(2 * math.pi * 2.5 * t)  # slow amp wobble carrier
            )
            sample = int(max(-1, min(1, s)) * 32767)
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(frames)
    return buf.getvalue()


def _try_load_model() -> bool:
    global _MODEL, _PROCESSOR, _LOAD_ERROR
    if FIXTURE:
        return True
    if _MODEL is not None:
        return True
    try:
        import torch
        from transformers import AutoProcessor, MusicgenForConditionalGeneration

        _PROCESSOR = AutoProcessor.from_pretrained(MODEL_ID)
        _MODEL = MusicgenForConditionalGeneration.from_pretrained(MODEL_ID)
        _MODEL.eval()
        if torch.cuda.is_available():
            _MODEL = _MODEL.to("cuda")
        return True
    except Exception as e:  # noqa: BLE001
        _LOAD_ERROR = str(e)[:300]
        _MODEL = None
        _PROCESSOR = None
        return False


def _generate_real(prompt: str, duration_sec: float) -> tuple[bytes, int]:
    import torch
    import numpy as np

    assert _MODEL is not None and _PROCESSOR is not None
    inputs = _PROCESSOR(text=[prompt], padding=True, return_tensors="pt")
    device = next(_MODEL.parameters()).device
    inputs = {k: v.to(device) for k, v in inputs.items()}
    # ~50 tokens ≈ 1s at 32k for musicgen; clamp
    max_new = max(64, min(1500, int(duration_sec * 50)))
    with torch.no_grad():
        audio_values = _MODEL.generate(**inputs, max_new_tokens=max_new)
    arr = audio_values[0, 0].cpu().numpy()
    sampling_rate = getattr(_MODEL.config, "audio_encoder", None)
    rate = 32000
    if sampling_rate is not None and hasattr(_MODEL.config.audio_encoder, "sampling_rate"):
        rate = int(_MODEL.config.audio_encoder.sampling_rate)
    pcm = (np.clip(arr, -1, 1) * 32767).astype(np.int16)
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())
    duration_ms = int(len(pcm) / rate * 1000)
    return buf.getvalue(), duration_ms


def health_body() -> dict:
    if FIXTURE:
        return {"ok": True, "mode": "fixture", "message": "XF_MUSICGEN_FIXTURE=1（非 PRODUCT 成片）"}
    if _try_load_model():
        return {"ok": True, "mode": "musicgen", "model": MODEL_ID}
    return {
        "ok": False,
        "code": "GEN_MODEL_UNAVAILABLE",
        "message": _LOAD_ERROR or "未安装 torch/transformers 或模型加载失败；可设 XF_MUSICGEN_FIXTURE=1 仅测链路",
    }


def generate_body(payload: dict) -> dict:
    prompt = str(payload.get("prompt") or "").strip()
    if not prompt:
        return {"ok": False, "code": "GEN_INVALID_INPUT", "message": "prompt 为空"}
    duration = float(payload.get("duration_sec") or 8)
    duration = max(2.0, min(30.0, duration))
    rid = str(uuid.uuid4())

    if FIXTURE:
        wav = _make_fixture_wav(seconds=min(duration, 4.0))
        return {
            "ok": True,
            "source": "musicgen_local_fixture",
            "request_id": rid,
            "artifacts": [
                {
                    "role": "master",
                    "format": "wav",
                    "bytes_b64": base64.b64encode(wav).decode("ascii"),
                    "duration_ms": int(min(duration, 4.0) * 1000),
                }
            ],
        }

    if not _try_load_model():
        return {
            "ok": False,
            "code": "GEN_MODEL_UNAVAILABLE",
            "message": _LOAD_ERROR or "模型不可用",
            "request_id": rid,
        }
    try:
        wav, duration_ms = _generate_real(prompt, duration)
    except Exception as e:  # noqa: BLE001
        return {
            "ok": False,
            "code": "PROVIDER_FAILED",
            "message": str(e)[:200],
            "request_id": rid,
        }
    return {
        "ok": True,
        "source": "musicgen_local",
        "request_id": rid,
        "artifacts": [
            {
                "role": "master",
                "format": "wav",
                "bytes_b64": base64.b64encode(wav).decode("ascii"),
                "duration_ms": duration_ms,
            }
        ],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        print(f"[musicgen-local] {self.address_string()} {fmt % args}")

    def _send(self, code: int, body: dict) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/health", "/"):
            h = health_body()
            self._send(200 if h.get("ok") else 503, h)
            return
        self._send(404, {"ok": False, "code": "NOT_FOUND", "message": path})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/v1/generate":
            self._send(404, {"ok": False, "code": "NOT_FOUND", "message": path})
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send(400, {"ok": False, "code": "GEN_INVALID_INPUT", "message": "JSON 无效"})
            return
        started = time.perf_counter()
        out = generate_body(payload if isinstance(payload, dict) else {})
        out["latency_ms"] = int((time.perf_counter() - started) * 1000)
        self._send(200 if out.get("ok") else 503, out)


def main() -> None:
    if FIXTURE:
        print(f"MusicGen local FIXTURE mode on http://{HOST}:{PORT}")
    else:
        print(f"MusicGen local attempting model={MODEL_ID} on http://{HOST}:{PORT}")
        _try_load_model()
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
