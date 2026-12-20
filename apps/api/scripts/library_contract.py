#!/usr/bin/env python3
"""Wave4 library contract: LEGAL + import + from-asset + list/search + stream."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:18082"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:160])


def req(method: str, path: str, token: str = "", data: bytes | None = None, headers: dict | None = None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{API}{path}", data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            body = resp.read()
            return resp.status, body
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main() -> int:
    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    check("login", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]
    ws = 1

    # LEGAL: import without ack
    boundary = "----xfbound"
    # empty minimal wav header-ish bytes
    from app.audio_wav import make_tone_wav

    wav = make_tone_wav(0.3, 440)
    parts = []
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"ack_rights\"\r\n\r\nfalse\r\n".encode())
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"t.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
        + wav
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    payload = b"".join(parts)
    st, body = req(
        "POST",
        f"/library/import?workspace_id={ws}",
        token=tok,
        data=payload,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    check("import without ack denied", st in (403, 400), f"status={st} body={body[:120]!r}")

    # import with ack
    parts = []
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"ack_rights\"\r\n\r\ntrue\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\n契约导入曲\r\n".encode())
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"ok.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
        + wav
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    payload = b"".join(parts)
    st, body = req(
        "POST",
        f"/library/import?workspace_id={ws}",
        token=tok,
        data=payload,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    check("import with ack", st == 200, f"status={st}")
    track = json.loads(body) if st == 200 else {}
    tid = track.get("id")
    check("import ready", bool(track.get("ready")), str(track.get("id")))

    # list + search
    st, body = req("GET", f"/library/tracks?workspace_id={ws}&q={urllib.parse.quote('契约')}", token=tok)
    items = json.loads(body).get("items", []) if st == 200 else []
    check("search hit", st == 200 and any(i.get("id") == tid for i in items), f"n={len(items)}")

    # stream
    if tid:
        st, body = req("GET", f"/library/tracks/{tid}/stream", token=tok)
        check("stream bytes", st == 200 and len(body) > 100, f"status={st} len={len(body)}")

    # from-asset if any asset exists
    st, body = req("GET", "/workspaces/1/projects", token=tok)
    # try latest project assets via smoke path — optional
    from app.db import SessionLocal
    from app.models import AudioAsset

    db = SessionLocal()
    try:
        asset = db.query(AudioAsset).filter(AudioAsset.ready.is_(True)).order_by(AudioAsset.id.desc()).first()
    finally:
        db.close()
    if asset:
        st, body = req(
            "POST",
            f"/library/from-asset?workspace_id={ws}",
            token=tok,
            data=json.dumps({"asset_id": asset.id, "title": "from-asset-contract"}).encode(),
            headers={"Content-Type": "application/json"},
        )
        check("from-asset", st == 200 and json.loads(body).get("source") == "generated", f"status={st}")
    else:
        check("from-asset skip", True, "no ready asset in db")

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
