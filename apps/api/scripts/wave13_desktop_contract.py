#!/usr/bin/env python3
"""Wave13 desktop contract: about/version · health · prefs layer markers."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:18082"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def req(method: str, path: str, token: str = "", data: bytes | None = None):
    h = {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    if data is not None:
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(f"{API}{path}", data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return 0, str(e).encode()


def main() -> int:
    st, body = req("GET", "/health")
    check("GET /health", st == 200, body[:80].decode("utf-8", "replace"))

    st, body = req("GET", "/about")
    about_ok = False
    ver = ""
    try:
        d = json.loads(body)
        ver = str(d.get("version") or "")
        about_ok = st == 200 and "w13" in ver
    except Exception:
        about_ok = False
    check("GET /about version w13", about_ok, ver)

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    tok = ""
    try:
        tok = json.loads(body).get("access_token") or ""
    except Exception:
        tok = ""
    check("login demo", st == 200 and bool(tok), f"status={st}")

    st, body = req("GET", "/me/preferences", token=tok)
    check("GET /me/preferences", st == 200, body[:80].decode("utf-8", "replace"))

    desktop = ROOT.parent / "desktop" / "src-tauri" / "src" / "lib.rs"
    check(
        "apps/desktop lib.rs exists",
        desktop.is_file(),
        str(desktop),
    )
    if desktop.is_file():
        text = desktop.read_text(encoding="utf-8")
        check("shell has desktop_get_status", "desktop_get_status" in text)
        check("shell has tray / close_to_tray", "close_to_tray" in text and "TrayIcon" in text)
        check("shell has media emit", "desktop_media_event" in text)

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
