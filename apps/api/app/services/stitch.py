"""Wave15 STITCH — ffmpeg concat of WAV segments (no fake loop success)."""

from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

from .transcode import ffmpeg_available, ffmpeg_path


class StitchError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def wav_duration_ms_file(path: Path) -> int:
    try:
        with wave.open(str(path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 1
            return int(frames * 1000 / rate)
    except Exception:
        return 0


def stitch_wavs(
    segment_paths: list[Path],
    *,
    out_path: Path,
    acrossfade_ms: int = 0,
) -> int:
    """Concatenate WAV files → out_path. Returns duration_ms. Raises StitchError."""
    if not segment_paths:
        raise StitchError("STITCH_UNAVAILABLE", "无分段可拼接")
    for p in segment_paths:
        if not p.is_file() or p.stat().st_size < 44:
            raise StitchError("STITCH_UNAVAILABLE", f"分段无效: {p.name}")
    if not ffmpeg_available():
        raise StitchError("STITCH_UNAVAILABLE", "未找到 ffmpeg")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    ff = ffmpeg_path() or "ffmpeg"

    with tempfile.TemporaryDirectory(prefix="xf_stitch_") as td:
        lst = Path(td) / "list.txt"
        lines = []
        for p in segment_paths:
            # ffmpeg concat demuxer needs escaped path
            esc = str(p.resolve()).replace("\\", "/").replace("'", "'\\''")
            lines.append(f"file '{esc}'")
        lst.write_text("\n".join(lines), encoding="utf-8")

        if acrossfade_ms > 0 and len(segment_paths) >= 2:
            # filter acrossfade chain is complex; default path = concat demuxer
            pass

        cmd = [
            ff,
            "-hide_banner",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-c",
            "copy",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=120, check=False)
        if proc.returncode != 0 or not out_path.is_file():
            # retry with re-encode (sample rate mismatch)
            cmd2 = [
                ff,
                "-hide_banner",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-ar",
                "32000",
                "-ac",
                "1",
                str(out_path),
            ]
            proc2 = subprocess.run(cmd2, capture_output=True, timeout=180, check=False)
            if proc2.returncode != 0 or not out_path.is_file():
                err = (proc2.stderr or proc.stderr or b"").decode("utf-8", errors="replace")[:300]
                raise StitchError("STITCH_UNAVAILABLE", f"ffmpeg 拼接失败: {err}")

    dur = wav_duration_ms_file(out_path)
    if dur <= 0 or out_path.stat().st_size < 44:
        raise StitchError("STITCH_UNAVAILABLE", "拼接产物不可播")
    return dur


def assert_duration_ok(actual_ms: int, goal_sec: int, *, tolerance_sec: int = 15) -> None:
    goal_ms = int(goal_sec) * 1000
    min_ms = max(0, goal_ms - tolerance_sec * 1000)
    if actual_ms < min_ms:
        raise StitchError(
            "STITCH_DURATION_SHORT",
            f"成片 {actual_ms}ms < 目标下限 {min_ms}ms（goal={goal_sec}s±{tolerance_sec}s）",
        )
