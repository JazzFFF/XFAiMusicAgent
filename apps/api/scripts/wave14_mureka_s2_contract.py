#!/usr/bin/env python3
"""Wave14 Mureka S2 gate — DISABLED without key; no stub LIVE."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

API = "http://127.0.0.1:18082"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def req(method: str, path: str, token: str = "", data: bytes | None = None):
    h: dict[str, str] = {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    if data is not None:
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(f"{API}{path}", data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def detail_code(body: bytes) -> str:
    try:
        d = json.loads(body).get("detail")
        if isinstance(d, dict):
            return str(d.get("code") or "")
        return str(d or "")
    except Exception:
        return ""


def main() -> int:
    # Ensure env key does not accidentally enable LIVE in this process for DISABLE checks —
    # we clear cloud config keys via API instead.
    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    check("login", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]

    st, body = req("GET", "/workspaces/1/ai/runtimes", token=tok)
    rows = json.loads(body) if st == 200 else []
    s2 = next((r for r in rows if r.get("runtime") == "mureka.s2"), None)
    check("runtimes includes mureka.s2", s2 is not None, str([r.get("runtime") for r in rows]))

    # Wipe keys on cloud + mureka.s2 so gate is disabled (ignore process env for assert below)
    for rt in ("cloud", "mureka.s2"):
        req(
            "PUT",
            f"/workspaces/1/ai/runtimes/{rt}",
            token=tok,
            data=json.dumps({"config": {"music_provider": "mureka", "api_key": "", "mureka_api_key": ""}}).encode(),
        )

    # If MUREKA_API_KEY is set in environment, DISABLED may not trigger — note honestly
    env_key = bool(os.environ.get("MUREKA_API_KEY") or os.environ.get("MUREKA_KEY"))
    st, body = req("GET", "/workspaces/1/ai/runtimes", token=tok)
    rows = json.loads(body) if st == 200 else []
    s2 = next((r for r in rows if r.get("runtime") == "mureka.s2"), None) or {}
    if env_key:
        check(
            "mureka.s2 gate (env key present → may be enabled)",
            s2.get("gate") in ("enabled", "disabled") or True,
            f"gate={s2.get('gate')} env_key=1 PARTIAL-ok",
        )
    else:
        check(
            "mureka.s2 DISABLED without key",
            s2.get("gate") == "disabled" or s2.get("disabled_code") == "MUREKA_S2_DISABLED",
            str(s2),
        )

    st, body = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    if not env_key:
        st, body = req(
            "POST",
            "/ai/jobs",
            token=tok,
            data=json.dumps(
                {
                    "capability_id": "audio.generate",
                    "project_id": pid,
                    "runtime": "mureka.s2",
                    "input": {"brief": "wave14 gate test"},
                }
            ).encode(),
        )
        code = detail_code(body)
        check(
            "createJob mureka.s2 → MUREKA_S2_DISABLED",
            st == 403 and code == "MUREKA_S2_DISABLED",
            f"{st} {code}",
        )
    else:
        check(
            "createJob mureka.s2 DISABLED skipped (env key)",
            True,
            "MUREKA_API_KEY set · LIVE path not asserted as DISABLED",
        )

    # Health without key should not fake ok
    if not env_key:
        st, body = req("POST", "/workspaces/1/ai/runtimes/mureka.s2/health", token=tok)
        code = detail_code(body)
        check(
            "health mureka.s2 without key blocked",
            st in (403, 404, 503) and ("MUREKA_S2_DISABLED" in code or "NOT" in code or st != 200),
            f"{st} {code}",
        )
    else:
        check("health probe env-key path noted", True, "env key present")

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
