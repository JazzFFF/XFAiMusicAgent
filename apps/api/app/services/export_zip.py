"""Honest DAW export: real AudioAsset files only; optional true MP3 via ffmpeg."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO

from sqlalchemy.orm import Session

from ..models import AudioAsset, LyricsDoc, Project
from .assets import resolve_asset_file
from .transcode import TranscodeError, bytes_to_flac, ffmpeg_available, wav_bytes_to_mp3


ROLE_FILES = {
    "master": "master.wav",
    "drums": "stem_drums.wav",
    "bass": "stem_bass.wav",
    "vocals": "stem_vocals.wav",
    "other": "stem_other.wav",
}


def _want_mp3(export_format: str) -> bool:
    fmt = (export_format or "wav_mp3").lower()
    return fmt in ("wav_mp3", "mp3")


def _want_wav(export_format: str) -> bool:
    fmt = (export_format or "wav_mp3").lower()
    return fmt in ("wav_mp3", "wav", "wav_flac", "")


def _want_flac(export_format: str) -> bool:
    fmt = (export_format or "wav_mp3").lower()
    return fmt in ("flac", "wav_flac")


def build_manifest(
    db: Session,
    project: Project,
    *,
    export_format: str = "wav_mp3",
    export_bitrate: str = "192k",
) -> list[dict]:
    lyrics = db.query(LyricsDoc).filter(LyricsDoc.project_id == project.id).first()
    sections = json.loads(lyrics.content_json) if lyrics else []
    assets = (
        db.query(AudioAsset)
        .filter(AudioAsset.project_id == project.id)
        .order_by(AudioAsset.role.asc())
        .all()
    )
    by_role = {a.role: a for a in assets}

    manifest: list[dict] = [
        {"file": "project_meta.json", "status": "ready"},
        {
            "file": "lyrics.json",
            "status": "ready" if sections else "missing",
            "note": None if sections else "歌词缺失",
        },
        {
            "file": "lyrics.lrc",
            "status": "ready" if sections else "missing",
        },
    ]
    for role, fname in ROLE_FILES.items():
        if not _want_wav(export_format) and role != "master":
            # mp3-only still lists stems as wav when present; keep honest
            pass
        asset = by_role.get(role)
        path = resolve_asset_file(asset) if asset and asset.ready else None
        include_wav = _want_wav(export_format) or role != "master"
        if include_wav:
            if path and path.is_file():
                out_name = fname
                if asset and asset.format and asset.format != "wav":
                    out_name = fname.rsplit(".", 1)[0] + f".{asset.format}"
                manifest.append(
                    {
                        "file": out_name,
                        "status": "ready",
                        "checksum": asset.checksum if asset else "",
                        "role": role,
                    }
                )
            else:
                manifest.append(
                    {
                        "file": fname,
                        "status": "missing",
                        "note": "AUDIO_NOT_READY" if asset else "无资产",
                        "role": role,
                    }
                )

    if _want_mp3(export_format):
        master = by_role.get("master")
        path = resolve_asset_file(master) if master and master.ready else None
        if not path or not path.is_file():
            manifest.append(
                {
                    "file": "master.mp3",
                    "status": "missing",
                    "note": "AUDIO_NOT_READY",
                    "role": "master",
                }
            )
        elif not ffmpeg_available():
            manifest.append(
                {
                    "file": "master.mp3",
                    "status": "missing",
                    "note": "EXPORT_MP3_UNAVAILABLE · 未安装 ffmpeg",
                    "role": "master",
                }
            )
        else:
            try:
                wav_bytes_to_mp3(path.read_bytes(), bitrate=export_bitrate or "192k")
                manifest.append(
                    {
                        "file": "master.mp3",
                        "status": "ready",
                        "note": f"ffmpeg libmp3lame · {export_bitrate or '192k'}",
                        "role": "master",
                    }
                )
            except TranscodeError as e:
                manifest.append(
                    {
                        "file": "master.mp3",
                        "status": "missing",
                        "note": f"{e.code} · {e.message}",
                        "role": "master",
                    }
                )
    elif _want_flac(export_format):
        # skip mp3 row when flac-only; still document below
        pass
    else:
        manifest.append(
            {
                "file": "master.mp3",
                "status": "missing",
                "note": "设置未要求 MP3（export_format≠mp3/wav_mp3）",
            }
        )

    if _want_flac(export_format):
        master = by_role.get("master")
        path = resolve_asset_file(master) if master and master.ready else None
        if not path or not path.is_file():
            manifest.append(
                {
                    "file": "master.flac",
                    "status": "missing",
                    "note": "AUDIO_NOT_READY",
                    "role": "master",
                }
            )
        elif not ffmpeg_available():
            manifest.append(
                {
                    "file": "master.flac",
                    "status": "missing",
                    "note": "EXPORT_FLAC_UNAVAILABLE · 未安装 ffmpeg",
                    "role": "master",
                }
            )
        else:
            try:
                bytes_to_flac(path.read_bytes())
                manifest.append(
                    {
                        "file": "master.flac",
                        "status": "ready",
                        "note": "ffmpeg flac",
                        "role": "master",
                    }
                )
            except TranscodeError as e:
                manifest.append(
                    {
                        "file": "master.flac",
                        "status": "missing",
                        "note": f"{e.code} · {e.message}",
                        "role": "master",
                    }
                )

    return manifest


def build_export_zip(
    db: Session,
    project: Project,
    *,
    export_format: str = "wav_mp3",
    export_bitrate: str = "192k",
) -> tuple[BytesIO, list[dict]]:
    lyrics = db.query(LyricsDoc).filter(LyricsDoc.project_id == project.id).first()
    sections = json.loads(lyrics.content_json) if lyrics else []
    assets = (
        db.query(AudioAsset)
        .filter(AudioAsset.project_id == project.id)
        .order_by(AudioAsset.role.asc())
        .all()
    )
    by_role = {a.role: a for a in assets}
    manifest = build_manifest(
        db, project, export_format=export_format, export_bitrate=export_bitrate
    )

    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        meta = {
            "bpm": project.bpm,
            "key": project.key,
            "style": project.style,
            "name": project.name,
            "export_format": export_format,
            "export_bitrate": export_bitrate,
            "sections_timecode": [
                {"section": s.get("section"), "start_sec": i * 8} for i, s in enumerate(sections)
            ],
        }
        zf.writestr("project_meta.json", json.dumps(meta, ensure_ascii=False, indent=2))
        zf.writestr("lyrics.json", json.dumps(sections, ensure_ascii=False, indent=2))
        if sections:
            zf.writestr(
                "lyrics.lrc",
                "\n".join(f"[{i:02d}:00.00]{s.get('text', '')}" for i, s in enumerate(sections)),
            )

        for role, fname in ROLE_FILES.items():
            include_wav = _want_wav(export_format) or (
                role != "master" and not _want_flac(export_format) and not _want_mp3(export_format)
            )
            if export_format in ("mp3", "flac") and role == "master":
                include_wav = False
            if not include_wav:
                continue
            asset = by_role.get(role)
            path = resolve_asset_file(asset) if asset and asset.ready else None
            if path and path.is_file():
                out_name = fname
                if asset and asset.format and asset.format != "wav":
                    out_name = fname.rsplit(".", 1)[0] + f".{asset.format}"
                zf.writestr(out_name, path.read_bytes())

        mp3_entry = next((m for m in manifest if m["file"] == "master.mp3"), None)
        if mp3_entry and mp3_entry.get("status") == "ready":
            master = by_role.get("master")
            path = resolve_asset_file(master) if master and master.ready else None
            if path and path.is_file():
                try:
                    zf.writestr(
                        "master.mp3",
                        wav_bytes_to_mp3(path.read_bytes(), bitrate=export_bitrate or "192k"),
                    )
                except TranscodeError:
                    pass

        flac_entry = next((m for m in manifest if m["file"] == "master.flac"), None)
        if flac_entry and flac_entry.get("status") == "ready":
            master = by_role.get("master")
            path = resolve_asset_file(master) if master and master.ready else None
            if path and path.is_file():
                try:
                    zf.writestr("master.flac", bytes_to_flac(path.read_bytes()))
                except TranscodeError:
                    pass

        zf.writestr(
            "README.txt",
            "XFAiMusicAgent DAW pack\n"
            "- Only real AudioAsset bytes are included\n"
            "- missing entries listed in manifest.json\n"
            "- MP3/FLAC via ffmpeg when available; never fake extension\n",
        )
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

    buf.seek(0)
    return buf, manifest
