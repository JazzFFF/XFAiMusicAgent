"""App version authority for GET /about (Wave11 RELEASE-OPS)."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

# Semver-ish product version — single source for about
VERSION = "0.4.0-w13"


def build_id() -> str:
    env = (os.environ.get("XF_BUILD_ID") or "").strip()
    if env:
        return env
    # Prefer short git hash if .git present
    root = Path(__file__).resolve().parents[3]
    git_head = root / ".git" / "HEAD"
    try:
        if git_head.is_file():
            ref = git_head.read_text(encoding="utf-8").strip()
            if ref.startswith("ref:"):
                ref_path = root / ".git" / ref.split(" ", 1)[1].strip()
                if ref_path.is_file():
                    return ref_path.read_text(encoding="utf-8").strip()[:7]
            return ref[:7]
    except OSError:
        pass
    return date.today().isoformat()


def about_payload() -> dict:
    return {
        "name": "XFAiMusicAgent",
        "version": VERSION,
        "build": build_id(),
        "commercial_notice": "生成内容商用前请确认授权。具体条款以正式法务文案为准。",
        "repro_notice": "同参数快照可回放生成；不保证比特级相同音频。",
    }
