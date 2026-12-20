#!/usr/bin/env python3
"""Wave12 skin / preferences contract."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

API = "http://127.0.0.1:18082"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:160])


def req(method: str, path: str, token: str = "", data: bytes | None = None):
    h: dict[str, str] = {}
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


def main() -> int:
    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    check("login", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]

    st, body = req("GET", "/me/preferences", token=tok)
    pref = json.loads(body) if st == 200 else {}
    check("get preferences", st == 200 and "listen_theme" in pref, str(pref))

    st, body = req(
        "PATCH",
        "/me/preferences",
        token=tok,
        data=json.dumps({"listen_theme": "listen-glow"}).encode(),
    )
    check(
        "patch listen-glow",
        st == 200 and json.loads(body).get("listen_theme") == "listen-glow",
        body[:80].decode("utf-8", "replace"),
    )

    st, body = req("GET", "/me/preferences", token=tok)
    check(
        "persist listen-glow",
        st == 200 and json.loads(body).get("listen_theme") == "listen-glow",
        body[:80].decode("utf-8", "replace"),
    )

    st, body = req(
        "PATCH",
        "/me/preferences",
        token=tok,
        data=json.dumps({"listen_theme": "studio-dark"}).encode(),
    )
    check(
        "patch studio-dark",
        st == 200 and json.loads(body).get("listen_theme") == "studio-dark",
        str(st),
    )

    st, body = req(
        "PATCH",
        "/me/preferences",
        token=tok,
        data=json.dumps({"listen_theme": "kugou-fake"}).encode(),
    )
    check("reject invalid theme", st == 400, str(st))

    st, body = req("GET", "/about")
    about = json.loads(body) if st == 200 else {}
    check("about version w12", "w12" in str(about.get("version", "")), str(about.get("version")))

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
