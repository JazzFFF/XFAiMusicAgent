#!/usr/bin/env python3
"""Wave11 release-ops contract: about · checklist file · smoke wrapper."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:18082"
ROOT = Path(__file__).resolve().parents[3]
CHECKLIST = ROOT / "all_docs" / "ops" / "2026-09-10-Wave11-release-checklist.md"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def req(method: str, path: str, token: str = ""):
    h: dict[str, str] = {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{API}{path}", headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main() -> int:
    st, body = req("GET", "/health")
    check("health", st == 200, str(st))

    st, body = req("GET", "/about")
    about = json.loads(body) if st == 200 else {}
    check("about version", st == 200 and bool(about.get("version")), str(about)[:120])
    check("about build", st == 200 and "build" in about and bool(str(about.get("build") or "")), str(about.get("build")))

    check("checklist exists", CHECKLIST.is_file(), str(CHECKLIST))
    if CHECKLIST.is_file():
        text = CHECKLIST.read_text(encoding="utf-8")
        check("checklist has ports", "3082" in text and "18082" in text, "ports")
        check("checklist has smoke", "smoke" in text.lower(), "smoke cmd")

    # nested smoke against 18082
    env = {"API_BASE": API}
    import os

    full_env = {**os.environ, **env}
    proc = subprocess.run(
        [sys.executable, str(ROOT / "apps" / "api" / "scripts" / "smoke.py")],
        cwd=str(ROOT / "apps" / "api"),
        env=full_env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    check("smoke exit 0", proc.returncode == 0, (proc.stdout or "")[-200:] + (proc.stderr or "")[-120:])

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
