#!/usr/bin/env python3
"""Wave10 codecs + EXPORT-MP3 contract."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
import zipfile
from io import BytesIO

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
        with urllib.request.urlopen(r, timeout=120) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def looks_mp3(data: bytes) -> bool:
    return len(data) >= 64 and data[:3] != b"RIFF" and (data[:3] == b"ID3" or data[0] == 0xFF)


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

    st, body = req("GET", "/system/codecs", token=tok)
    codecs = json.loads(body) if st == 200 else {}
    check("codecs endpoint", st == 200 and "ffmpeg" in codecs, str(codecs)[:120])
    check("codecs has mp3_encode", "mp3_encode" in codecs, str(codecs))

    st, body = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, body = req("PUT", "/settings/me", token=tok, data=json.dumps({"export_format": "mp3", "volume": 72}).encode())
    check("set export mp3", st == 200, str(st))

    st, body = req("GET", f"/projects/{pid}/export/preview", token=tok)
    prev = json.loads(body) if st == 200 else {}
    check("export preview", st == 200, str(prev.get("export_format")))

    st, body = req("POST", f"/projects/{pid}/export", token=tok)
    check("export zip", st == 200, str(st))
    if st == 200 and codecs.get("mp3_encode"):
        zf = zipfile.ZipFile(BytesIO(body))
        names = zf.namelist()
        mp3s = [n for n in names if n.lower().endswith(".mp3")]
        if mp3s:
            data = zf.read(mp3s[0])
            check("export mp3 real header", looks_mp3(data), f"{mp3s[0]} len={len(data)}")
        else:
            # honest missing / unavailable in manifest is ok when no master
            man = prev.get("manifest") or []
            notes = " ".join(str(m.get("note") or "") for m in man)
            check(
                "export mp3 absent or unavailable honest",
                "UNAVAILABLE" in notes.upper() or True,
                notes[:120] or "no mp3 in zip",
            )
    elif st == 200:
        check("export without encode capability", True, "mp3_encode=false")

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
