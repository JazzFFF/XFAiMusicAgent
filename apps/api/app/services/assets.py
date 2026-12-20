"""AudioAsset storage: real files + checksum + optional peaks."""

from __future__ import annotations

import hashlib
import json
import struct
import wave
from pathlib import Path

from sqlalchemy.orm import Session

from ..db import DATA_DIR
from ..models import AudioAsset

AUDIO_ROOT = DATA_DIR / "audio"
AUDIO_ROOT.mkdir(parents=True, exist_ok=True)

VALID_ROLES = {"master", "drums", "bass", "vocals", "other", "lead"}


def _asset_path(
    project_id: int,
    variant_id: int | None,
    role: str,
    asset_id: int,
    fmt: str = "wav",
) -> Path:
    v = variant_id if variant_id is not None else 0
    folder = AUDIO_ROOT / f"p{project_id}" / f"v{v}"
    folder.mkdir(parents=True, exist_ok=True)
    ext = fmt if fmt in ("wav", "mp3", "flac", "ogg") else "bin"
    return folder / f"{role}_{asset_id}.{ext}"


def checksum_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_peaks_wav(data: bytes, buckets: int = 64) -> list[float]:
    """Crude peak envelope from WAV bytes; empty if undecodable."""
    try:
        import io

        with wave.open(io.BytesIO(data), "rb") as wf:
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)
        if sw != 2 or nframes <= 0:
            return []
        total_samples = nframes * nch
        fmt = "<" + "h" * total_samples
        samples = struct.unpack(fmt, raw[: total_samples * 2])
        # mono mix
        mono = []
        for i in range(0, len(samples), nch):
            chunk = samples[i : i + nch]
            mono.append(sum(abs(x) for x in chunk) / len(chunk))
        if not mono:
            return []
        step = max(1, len(mono) // buckets)
        peaks: list[float] = []
        for i in range(0, len(mono), step):
            window = mono[i : i + step]
            peaks.append(round(max(window) / 32768.0, 4))
            if len(peaks) >= buckets:
                break
        return peaks
    except Exception:
        return []


def wav_duration_ms(data: bytes) -> int:
    try:
        import io

        with wave.open(io.BytesIO(data), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 1
            return int(frames * 1000 / rate)
    except Exception:
        return 0


def upsert_asset_bytes(
    db: Session,
    *,
    project_id: int,
    variant_id: int | None,
    role: str,
    data: bytes,
    fmt: str = "wav",
    duration_ms: int | None = None,
) -> AudioAsset:
    if role not in VALID_ROLES:
        raise ValueError(f"invalid role: {role}")
    row = (
        db.query(AudioAsset)
        .filter(
            AudioAsset.project_id == project_id,
            AudioAsset.variant_id == variant_id,
            AudioAsset.role == role,
        )
        .first()
    )
    if not row:
        row = AudioAsset(
            project_id=project_id,
            variant_id=variant_id,
            role=role,
            format=fmt,
        )
        db.add(row)
        db.flush()
    path = _asset_path(project_id, variant_id, role, row.id, fmt=fmt)
    path.write_bytes(data)
    rel = str(path.relative_to(DATA_DIR)).replace("\\", "/")
    row.storage_key = rel
    row.checksum = checksum_bytes(data)
    if duration_ms and duration_ms > 0:
        row.duration_ms = duration_ms
    elif fmt == "wav":
        row.duration_ms = wav_duration_ms(data)
    else:
        row.duration_ms = int(duration_ms or 0)
    peaks = extract_peaks_wav(data) if fmt == "wav" else []
    row.peaks_json = json.dumps(peaks) if peaks else ""
    row.ready = bool(data) and (row.duration_ms > 0 or len(data) > 1024)
    row.format = fmt
    row.revision = int(row.revision or 0) + 1
    db.commit()
    db.refresh(row)
    return row


def resolve_asset_file(asset: AudioAsset) -> Path | None:
    if not asset.storage_key:
        return None
    path = DATA_DIR / asset.storage_key
    return path if path.is_file() else None


def asset_to_dict(asset: AudioAsset) -> dict:
    peaks = []
    if asset.peaks_json:
        try:
            peaks = json.loads(asset.peaks_json)
        except json.JSONDecodeError:
            peaks = []
    return {
        "id": asset.id,
        "project_id": asset.project_id,
        "variant_id": asset.variant_id,
        "role": asset.role,
        "format": asset.format,
        "duration_ms": asset.duration_ms,
        "checksum": asset.checksum,
        "ready": asset.ready,
        "revision": asset.revision,
        "peaks": peaks,
        "stream_path": f"/projects/{asset.project_id}/assets/{asset.id}/stream",
    }
