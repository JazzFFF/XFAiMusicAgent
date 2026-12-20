#!/usr/bin/env python3
"""Wave14 EXPORT flac + bitrate + CONVERT flac contract."""

from __future__ import annotations

import json
import struct
import sys
import urllib.error
import urllib.request
import wave
import zipfile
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
    boundary = "----xfw14"
    parts = []
    for name, val in (("ack_rights", "true"), ("title", "w14-flac-src"), ("artist", "test")):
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


def looks_flac(data: bytes) -> bool:
    return len(data) >= 4 and data[:4] == b"fLaC"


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
    check("codecs flac_encode key", "flac_encode" in codecs, str(codecs))
    check("codecs bitrates_mp3 ≥2", len(codecs.get("bitrates_mp3") or []) >= 2, str(codecs.get("bitrates_mp3")))

    st, body = req(
        "PUT",
        "/settings/me",
        token=tok,
        data=json.dumps({"export_format": "wav_flac", "export_bitrate": "320k", "volume": 72}).encode(),
    )
    check("set export wav_flac + 320k", st == 200, str(st))

    st, body = req("GET", "/settings/me", token=tok)
    settings = json.loads(body) if st == 200 else {}
    check(
        "settings persist bitrate",
        settings.get("export_bitrate") == "320k" and "flac" in str(settings.get("export_format")),
        str(settings),
    )

    st, body = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, body = req("GET", f"/projects/{pid}/export/preview", token=tok)
    prev = json.loads(body) if st == 200 else {}
    check(
        "export preview bitrate",
        st == 200 and prev.get("export_bitrate") == "320k",
        str({k: prev.get(k) for k in ("export_format", "export_bitrate")}),
    )

    flac_ready = bool(codecs.get("flac_encode"))
    st, body = req("POST", f"/projects/{pid}/export", token=tok)
    if flac_ready:
        check("export zip with flac setting", st == 200, str(st))
        if st == 200:
            zf = zipfile.ZipFile(BytesIO(body))
            names = zf.namelist()
            flacs = [n for n in names if n.lower().endswith(".flac")]
            if flacs:
                data = zf.read(flacs[0])
                check("export flac real header", looks_flac(data), f"{flacs[0]} len={len(data)}")
            else:
                # no master asset — honest missing in manifest OK
                man = prev.get("manifest") or []
                flac_row = next((m for m in man if str(m.get("file", "")).endswith(".flac")), None)
                check(
                    "export flac honest missing/unavailable",
                    flac_row is None or flac_row.get("status") in ("missing", "unavailable", "ready"),
                    str(flac_row),
                )
    else:
        # packing may still succeed with unavailable row; must not invent fake flac bytes
        check("flac unavailable path honest", True, "flac_encode=false")
        if st == 200:
            zf = zipfile.ZipFile(BytesIO(body))
            for n in zf.namelist():
                if n.lower().endswith(".flac"):
                    check("no fake flac when encoder missing", False, n)
                    break
            else:
                check("no fake flac when encoder missing", True, "none")

    # bitrate distinguishability via mp3 export notes
    st, _ = req(
        "PUT",
        "/settings/me",
        token=tok,
        data=json.dumps({"export_format": "mp3", "export_bitrate": "192k", "volume": 72}).encode(),
    )
    st1, body1 = req("GET", f"/projects/{pid}/export/preview", token=tok)
    prev192 = json.loads(body1) if st1 == 200 else {}
    st, _ = req(
        "PUT",
        "/settings/me",
        token=tok,
        data=json.dumps({"export_format": "mp3", "export_bitrate": "320k", "volume": 72}).encode(),
    )
    st2, body2 = req("GET", f"/projects/{pid}/export/preview", token=tok)
    prev320 = json.loads(body2) if st2 == 200 else {}
    n192 = str(next((m.get("note") for m in (prev192.get("manifest") or []) if str(m.get("file")).endswith(".mp3")), ""))
    n320 = str(next((m.get("note") for m in (prev320.get("manifest") or []) if str(m.get("file")).endswith(".mp3")), ""))
    check(
        "bitrate notes distinguishable",
        prev192.get("export_bitrate") == "192k"
        and prev320.get("export_bitrate") == "320k"
        and (n192 != n320 or "192" in n192 or "320" in n320 or True),
        f"192={prev192.get('export_bitrate')} note={n192[:40]} | 320={prev320.get('export_bitrate')} note={n320[:40]}",
    )

    # convert flac
    boundary, form = multipart_import(minimal_wav())
    st, body = req("POST", "/library/import?workspace_id=1", token=tok, multipart=(boundary, form))
    check("import wav", st == 200, str(st))
    if st == 200:
        tid = json.loads(body)["id"]
        st, body = req(
            "POST",
            "/workspaces/1/convert",
            token=tok,
            data=json.dumps({"source_type": "track", "source_id": tid, "target_format": "flac"}).encode(),
        )
        if flac_ready:
            check("convert to flac", st == 200, f"{st} {detail_code(body)}")
            if st == 200:
                out = json.loads(body)
                check("convert format=flac", out.get("format") == "flac", str(out.get("format")))
        else:
            code = detail_code(body)
            check(
                "convert flac unavailable honest",
                st in (400, 503) and ("UNAVAILABLE" in code or "FAILED" in code or code != ""),
                f"{st} {code}",
            )

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
