#!/usr/bin/env python3
"""Wave10 CONVERT wav↔mp3 + Viewer 403."""

from __future__ import annotations

import json
import struct
import sys
import urllib.error
import urllib.request
import wave
from io import BytesIO

API = "http://127.0.0.1:18082"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def req(method: str, path: str, token: str = "", data: bytes | None = None, multipart: tuple | None = None):
    h: dict[str, str] = {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    body = data
    if multipart:
        boundary, body = multipart
        h["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif data is not None:
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(f"{API}{path}", data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def detail_code(body: bytes) -> str:
    try:
        d = json.loads(body).get("detail")
        if isinstance(d, dict):
            return str(d.get("code") or "")
    except Exception:
        return ""
    return ""


def minimal_wav() -> bytes:
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", 0) for _ in range(800)))
    return buf.getvalue()


def multipart_import(wav: bytes) -> tuple[str, bytes]:
    boundary = "----xfw10"
    parts = []
    for name, val in (("ack_rights", "true"), ("title", "w10-convert-src"), ("artist", "test")):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode()
        )
    parts.append(
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"src.wav\"\r\n"
            f"Content-Type: audio/wav\r\n\r\n"
        ).encode()
        + wav
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return boundary, b"".join(parts)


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

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "viewer@example.com", "password": "demo1234"}).encode(),
    )
    vtok = json.loads(body)["access_token"] if st == 200 else ""

    boundary, form = multipart_import(minimal_wav())
    st, body = req("POST", "/library/import?workspace_id=1", token=tok, multipart=(boundary, form))
    check("import wav", st == 200, str(st))
    if st != 200:
        return 1
    track = json.loads(body)
    tid = track["id"]

    st, body = req(
        "POST",
        "/workspaces/1/convert",
        token=vtok,
        data=json.dumps({"source_type": "track", "source_id": tid, "target_format": "mp3"}).encode(),
    )
    check("viewer convert 403", st == 403, f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        "/workspaces/1/convert",
        token=tok,
        data=json.dumps({"source_type": "track", "source_id": tid, "target_format": "mp3"}).encode(),
    )
    code = detail_code(body)
    if st == 200:
        out = json.loads(body)
        check("convert wav→mp3", out.get("format") == "mp3" and out.get("bytes", 0) > 64, str(out)[:120])
        # stream new track and verify header
        ntid = out["track_id"]
        st2, mp3 = req("GET", f"/library/tracks/{ntid}/stream", token=tok)
        check("converted mp3 header", st2 == 200 and looks_mp3(mp3), f"{st2} {len(mp3)}")
        st3, body3 = req(
            "POST",
            "/workspaces/1/convert",
            token=tok,
            data=json.dumps({"source_type": "track", "source_id": ntid, "target_format": "wav"}).encode(),
        )
        if st3 == 200:
            out3 = json.loads(body3)
            check("convert mp3→wav", out3.get("format") == "wav", str(out3)[:80])
        else:
            check("convert mp3→wav", False, f"{st3} {detail_code(body3)}")
    else:
        check("convert wav→mp3 unavailable honest", code in ("CONVERT_UNAVAILABLE", "EXPORT_MP3_UNAVAILABLE") or "UNAVAILABLE" in code, f"{st} {code}")

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
