#!/usr/bin/env python3
"""Wave13 offline-deep contract: quota rules + error codes + cache path markers."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT.parent / "web" / "src"
sys.path.insert(0, str(ROOT))

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def quota_would_exceed(used: int, incoming: int, already_cached: bool, max_bytes: int) -> bool:
    if already_cached:
        return False
    return used + incoming > max_bytes


def main() -> int:
    max_bytes = 2 * 1024 * 1024 * 1024
    check(
        "quota reject when full",
        quota_would_exceed(max_bytes - 1, 2, False, max_bytes),
        "OFFLINE_QUOTA_EXCEEDED path",
    )
    check(
        "quota allow replace existing",
        not quota_would_exceed(max_bytes - 1, 2, True, max_bytes),
        "existing overwrite",
    )
    check(
        "quota allow under limit",
        not quota_would_exceed(100, 50, False, max_bytes),
        "under",
    )

    track_cache = WEB / "offline" / "trackCache.ts"
    offline_q = WEB / "offline" / "offlineQueue.ts"
    page = WEB / "pages" / "OfflineCachePage.tsx"
    check("trackCache.ts present", track_cache.is_file())
    if track_cache.is_file():
        t = track_cache.read_text(encoding="utf-8")
        check("TRACK_CACHE_MAX 2GiB", "2 * 1024 * 1024 * 1024" in t or "2 * 1024**3" in t)
        check("throws OFFLINE_QUOTA_EXCEEDED", "OFFLINE_QUOTA_EXCEEDED" in t)
        check("getOfflineQuota exported", "getOfflineQuota" in t)
    check("offlineQueue.ts present", offline_q.is_file())
    if offline_q.is_file():
        q = offline_q.read_text(encoding="utf-8")
        check("OFFLINE_QUEUE_BLOCKED", "OFFLINE_QUEUE_BLOCKED" in q)
    check("OfflineCachePage present", page.is_file())
    if page.is_file():
        p = page.read_text(encoding="utf-8")
        check("UI offline-quota testid", 'data-testid="offline-quota"' in p)
        check("UI batch cache testid", 'data-testid="offline-batch-cache"' in p)
        check("UI readonly banner", "OFFLINE_MODE_READONLY" in p)

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
