#!/usr/bin/env python3
"""Wave14 player Seek/Shuffle source + media bridge contract (static)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "apps" / "web" / "src"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def main() -> int:
    eng = (WEB / "audio" / "PlayerEngine.ts").read_text(encoding="utf-8")
    mini = (WEB / "layout" / "MiniPlayer.tsx").read_text(encoding="utf-8")
    now = (WEB / "pages" / "NowPlayingPage.tsx").read_text(encoding="utf-8")
    media = (WEB / "desktop" / "mediaBridge.ts").read_text(encoding="utf-8")

    check("PlayerEngine setShuffle", "setShuffle" in eng and "getShuffle" in eng)
    check("PlayerEngine canSeek", "canSeek" in eng and "seek(" in eng)
    check("PlayerEngine next respects shuffle", "this.shuffle" in eng and "next(" in eng)
    check("MiniPlayer mode-shuffle", 'data-testid="mode-shuffle"' in mini)
    check("MiniPlayer seek disabled when !canSeek", "disabled={!canSeek}" in mini)
    check("NowPlaying mode-shuffle", 'data-testid="mode-shuffle"' in now)
    check("MediaSession seekto", 'seekto' in media and "setPositionState" in media)
    check("MediaSession metadata artist", "artist" in media.lower() or "artwork" in media)

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
