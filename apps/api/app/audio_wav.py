"""Minimal WAV writer for export packs."""

from __future__ import annotations

import math
import struct
import wave
from io import BytesIO


def make_tone_wav(
    seconds: float = 1.0,
    freq: float = 440.0,
    rate: int = 22050,
    amp: float = 0.2,
) -> bytes:
    nframes = int(seconds * rate)
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(nframes):
            sample = int(amp * 32767 * math.sin(2 * math.pi * freq * (i / rate)))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(frames)
    return buf.getvalue()


STEM_FREQ = {
    "drums": 110.0,
    "bass": 55.0,
    "vocals": 330.0,
    "other": 220.0,
    "master": 164.0,
}


def stem_wav(name: str, seconds: float = 1.5) -> bytes:
    return make_tone_wav(seconds=seconds, freq=STEM_FREQ.get(name, 200.0))
