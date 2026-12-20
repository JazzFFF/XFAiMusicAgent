"""Load apps/api/.env into os.environ (no python-dotenv dependency)."""

from __future__ import annotations

import os
from pathlib import Path

_API_ROOT = Path(__file__).resolve().parents[1]
_ENV_PATH = _API_ROOT / ".env"


def load_api_env(*, override: bool = False) -> Path | None:
    """Parse KEY=VALUE lines. Does not print values. Returns path if loaded."""
    if not _ENV_PATH.is_file():
        return None
    for raw in _ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if not key:
            continue
        if override or key not in os.environ:
            os.environ[key] = val
    return _ENV_PATH
