"""Honest audio transcode via system ffmpeg — CAP-EXPORT-08 / Wave10 CONVERT."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


class TranscodeError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def ffmpeg_path() -> str | None:
    return shutil.which("ffmpeg")


def ffmpeg_available() -> bool:
    return ffmpeg_path() is not None


def _probe_encoder(name: str) -> bool:
    if not ffmpeg_available():
        return False
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            timeout=15,
            check=False,
        )
        text = (proc.stdout or b"").decode("utf-8", errors="replace")
        return name in text
    except (OSError, subprocess.TimeoutExpired):
        return False


def _probe_decoder(name: str) -> bool:
    if not ffmpeg_available():
        return False
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-decoders"],
            capture_output=True,
            timeout=15,
            check=False,
        )
        text = (proc.stdout or b"").decode("utf-8", errors="replace")
        return name in text
    except (OSError, subprocess.TimeoutExpired):
        return False


def codecs_status() -> dict:
    """Shared probe for EXPORT-MP3/FLAC and CONVERT (Wave10 + Wave14)."""
    path = ffmpeg_path()
    ff = bool(path)
    return {
        "ffmpeg": ff,
        "path": path or "",
        "mp3_encode": ff and _probe_encoder("libmp3lame"),
        "mp3_decode": ff and (_probe_decoder("mp3") or _probe_decoder("mp3float")),
        "flac_encode": ff and _probe_encoder("flac"),
        "flac_decode": ff and _probe_decoder("flac"),
        "bitrates_mp3": ["192k", "320k"],
    }


def looks_like_mp3(data: bytes) -> bool:
    if len(data) < 64 or data[:3] == b"RIFF":
        return False
    return data[:3] == b"ID3" or data[0] == 0xFF


def looks_like_wav(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"


def looks_like_flac(data: bytes) -> bool:
    return len(data) >= 4 and data[:4] == b"fLaC"


def wav_bytes_to_mp3(wav_bytes: bytes, *, bitrate: str = "192k") -> bytes:
    """Convert WAV (or any ffmpeg-readable) bytes to real MPEG MP3. Never rename WAV."""
    br = (bitrate or "192k").strip().lower()
    if br not in ("192k", "320k", "128k", "256k"):
        br = "192k"
    if not ffmpeg_available():
        raise TranscodeError("EXPORT_MP3_UNAVAILABLE", "本机未找到 ffmpeg，无法产出真 MP3")
    status = codecs_status()
    if not status["mp3_encode"]:
        raise TranscodeError("EXPORT_MP3_UNAVAILABLE", "ffmpeg 无 libmp3lame，无法编码 MP3")
    if not wav_bytes:
        raise TranscodeError("EXPORT_MP3_FAILED", "空音频字节")
    with tempfile.TemporaryDirectory(prefix="xf_mp3_") as td:
        src = Path(td) / "in.bin"
        dst = Path(td) / "out.mp3"
        src.write_bytes(wav_bytes)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(src),
                    "-codec:a",
                    "libmp3lame",
                    "-b:a",
                    br,
                    str(dst),
                ],
                capture_output=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise TranscodeError("EXPORT_MP3_FAILED", str(e)[:200]) from e
        if proc.returncode != 0 or not dst.is_file():
            err = (proc.stderr or b"").decode("utf-8", errors="replace")[:200]
            raise TranscodeError("EXPORT_MP3_FAILED", err or "ffmpeg 转码失败")
        data = dst.read_bytes()
        if not looks_like_mp3(data):
            raise TranscodeError("EXPORT_MP3_FAILED", "MP3 文件头校验失败")
        return data


def bytes_to_flac(data: bytes) -> bytes:
    """Encode to real flac. Honest EXPORT_FLAC_* / CONVERT_* via callers."""
    if not ffmpeg_available():
        raise TranscodeError("EXPORT_FLAC_UNAVAILABLE", "本机未找到 ffmpeg，无法产出 flac")
    status = codecs_status()
    if not status["flac_encode"]:
        raise TranscodeError("EXPORT_FLAC_UNAVAILABLE", "ffmpeg 无 flac 编码器")
    if not data:
        raise TranscodeError("EXPORT_FLAC_FAILED", "空音频字节")
    with tempfile.TemporaryDirectory(prefix="xf_flac_") as td:
        src = Path(td) / "in.bin"
        dst = Path(td) / "out.flac"
        src.write_bytes(data)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(src),
                    "-codec:a",
                    "flac",
                    str(dst),
                ],
                capture_output=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise TranscodeError("EXPORT_FLAC_FAILED", str(e)[:200]) from e
        if proc.returncode != 0 or not dst.is_file():
            err = (proc.stderr or b"").decode("utf-8", errors="replace")[:200]
            raise TranscodeError("EXPORT_FLAC_FAILED", err or "ffmpeg flac 失败")
        out = dst.read_bytes()
        if not looks_like_flac(out):
            raise TranscodeError("EXPORT_FLAC_FAILED", "flac 文件头校验失败")
        return out


def flac_bytes_to_wav(flac_bytes: bytes) -> bytes:
    if not ffmpeg_available():
        raise TranscodeError("CONVERT_UNAVAILABLE", "本机未找到 ffmpeg，无法转换")
    status = codecs_status()
    if not status["flac_decode"]:
        raise TranscodeError("CONVERT_UNAVAILABLE", "ffmpeg 无法解码 flac")
    if not flac_bytes:
        raise TranscodeError("CONVERT_FAILED", "空音频字节")
    with tempfile.TemporaryDirectory(prefix="xf_flacwav_") as td:
        src = Path(td) / "in.flac"
        dst = Path(td) / "out.wav"
        src.write_bytes(flac_bytes)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(src),
                    "-acodec",
                    "pcm_s16le",
                    str(dst),
                ],
                capture_output=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise TranscodeError("CONVERT_FAILED", str(e)[:200]) from e
        if proc.returncode != 0 or not dst.is_file():
            err = (proc.stderr or b"").decode("utf-8", errors="replace")[:200]
            raise TranscodeError("CONVERT_FAILED", err or "ffmpeg 转换失败")
        data = dst.read_bytes()
        if not looks_like_wav(data):
            raise TranscodeError("CONVERT_FAILED", "WAV 文件头校验失败")
        return data


def mp3_bytes_to_wav(mp3_bytes: bytes) -> bytes:
    """Decode MP3 to PCM WAV. Honest failure codes for CONVERT."""
    if not ffmpeg_available():
        raise TranscodeError("CONVERT_UNAVAILABLE", "本机未找到 ffmpeg，无法转换")
    status = codecs_status()
    if not status["mp3_decode"]:
        raise TranscodeError("CONVERT_UNAVAILABLE", "ffmpeg 无法解码 MP3")
    if not mp3_bytes:
        raise TranscodeError("CONVERT_FAILED", "空音频字节")
    with tempfile.TemporaryDirectory(prefix="xf_wav_") as td:
        src = Path(td) / "in.mp3"
        dst = Path(td) / "out.wav"
        src.write_bytes(mp3_bytes)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(src),
                    "-acodec",
                    "pcm_s16le",
                    str(dst),
                ],
                capture_output=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise TranscodeError("CONVERT_FAILED", str(e)[:200]) from e
        if proc.returncode != 0 or not dst.is_file():
            err = (proc.stderr or b"").decode("utf-8", errors="replace")[:200]
            raise TranscodeError("CONVERT_FAILED", err or "ffmpeg 转换失败")
        data = dst.read_bytes()
        if not looks_like_wav(data):
            raise TranscodeError("CONVERT_FAILED", "WAV 文件头校验失败")
        return data


def convert_bytes(data: bytes, *, target_format: str, bitrate: str = "192k") -> bytes:
    """wav↔mp3↔flac."""
    target = (target_format or "").strip().lower()
    if target not in ("mp3", "wav", "flac"):
        raise TranscodeError("CONVERT_FORMAT", "仅支持 target_format=mp3|wav|flac")

    def _map_export(e: TranscodeError) -> TranscodeError:
        code = e.code
        if code.startswith("EXPORT_MP3"):
            code = code.replace("EXPORT_MP3", "CONVERT")
        elif code.startswith("EXPORT_FLAC"):
            code = code.replace("EXPORT_FLAC", "CONVERT").replace("CONVERT_UNAVAILABLE", "CONVERT_UNAVAILABLE")
            if "UNAVAILABLE" in e.code:
                code = "CONVERT_UNAVAILABLE"
            elif "FAILED" in e.code:
                code = "CONVERT_FAILED"
        elif code.startswith("EXPORT_"):
            code = code.replace("EXPORT_", "CONVERT_")
        return TranscodeError(code, e.message)

    if target == "mp3":
        try:
            return wav_bytes_to_mp3(data, bitrate=bitrate)
        except TranscodeError as e:
            raise _map_export(e) from e
    if target == "flac":
        try:
            return bytes_to_flac(data)
        except TranscodeError as e:
            raise _map_export(e) from e
    # wav
    if looks_like_wav(data):
        return data
    if looks_like_flac(data):
        return flac_bytes_to_wav(data)
    return mp3_bytes_to_wav(data)
