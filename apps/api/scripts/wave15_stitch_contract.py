#!/usr/bin/env python3
"""Wave15 stitch contract — real ffmpeg concat of synthetic WAVs."""

from __future__ import annotations

import struct
import sys
import tempfile
import wave
from pathlib import Path

# Allow importing app services
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.stitch import StitchError, assert_duration_ok, stitch_wavs  # noqa: E402
from app.services.transcode import ffmpeg_available  # noqa: E402

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def make_wav(path: Path, seconds: float = 1.0, rate: int = 22050) -> None:
    import math

    n = int(rate * seconds)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            v = int(8000 * math.sin(2 * math.pi * 220 * (i / rate)))
            frames += struct.pack("<h", v)
        wf.writeframes(frames)


def main() -> int:
    check("ffmpeg available", ffmpeg_available(), "")
    if not ffmpeg_available():
        print("SUMMARY 0 — SKIP no ffmpeg")
        return 1

    with tempfile.TemporaryDirectory(prefix="w15_stitch_") as td:
        td_path = Path(td)
        a = td_path / "a.wav"
        b = td_path / "b.wav"
        out = td_path / "out.wav"
        make_wav(a, 1.0)
        make_wav(b, 1.0)
        try:
            dur = stitch_wavs([a, b], out_path=out)
            check("stitch duration ~2s", 1500 <= dur <= 2500, str(dur))
            check("out file playable size", out.stat().st_size > 1000, str(out.stat().st_size))
        except StitchError as e:
            check("stitch ok", False, f"{e.code} {e.message}")

        try:
            assert_duration_ok(2000, goal_sec=240, tolerance_sec=15)
            check("SHORT raised", False, "should raise")
        except StitchError as e:
            check("STITCH_DURATION_SHORT", e.code == "STITCH_DURATION_SHORT", e.code)

        try:
            assert_duration_ok(2000, goal_sec=2, tolerance_sec=1)
            check("duration ok within tol", True, "")
        except StitchError as e:
            check("duration ok within tol", False, e.code)

    failed = [n for n, ok, _ in results if not ok]
    print("SUMMARY", f"{len(results) - len(failed)}/{len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
