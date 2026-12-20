"""Spike S2 — Mureka Key → file. Exit 2 if GEN_NOT_CONFIGURED."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Allow running as `python scripts/spike_mureka_s2.py` from apps/api
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.env_loader import load_api_env  # noqa: E402
from app.adapter.providers import mureka  # noqa: E402

load_api_env()


def main() -> int:
    key = mureka.resolve_api_key({})
    if not key:
        print("GEN_NOT_CONFIGURED: set MUREKA_API_KEY (do not paste full key into chat)")
        return 2

    brief = os.environ.get("MUREKA_SPIKE_BRIEF", "ambient electronic, soft pads, 80 BPM")
    out_dir = Path(os.environ.get("MUREKA_SPIKE_OUT", str(ROOT / "data" / "spike_mureka")))
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"base={mureka.resolve_base_url({})}")
    print(f"brief={brief[:80]}")
    try:
        result = mureka.generate({"brief": brief, "instrumental": True}, {})
    except mureka.MurekaError as e:
        print(f"FAIL code={e.code} message={e.message} request_id={e.request_id}")
        return 1

    art = (result.get("artifacts") or [None])[0]
    if not art or not art.get("bytes"):
        print("FAIL PROVIDER_NO_AUDIO")
        return 1

    fmt = art.get("format") or "bin"
    path = out_dir / f"spike_master.{fmt}"
    path.write_bytes(art["bytes"])
    print(f"OK path={path}")
    print(f"bytes={len(art['bytes'])} duration_ms={art.get('duration_ms')} task={result.get('provider_request_id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
