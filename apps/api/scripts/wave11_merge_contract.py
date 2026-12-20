#!/usr/bin/env python3
"""Wave11 merge contract: picks validation · new variant · asset copy · viewer 403."""

from __future__ import annotations

import json
import struct
import sys
import urllib.error
import urllib.request
import wave
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import SessionLocal  # noqa: E402
from app.services.assets import upsert_asset_bytes  # noqa: E402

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
    except Exception:
        return ""
    return ""


def minimal_wav() -> bytes:
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", 0) for _ in range(1600)))
    return buf.getvalue()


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

    st, body = req(
        "POST",
        "/workspaces/1/projects",
        token=tok,
        data=json.dumps({"name": "W11-merge", "bpm": 120, "key": "Am", "style": ""}).encode(),
    )
    check("create project", st == 200, str(st))
    pid = json.loads(body)["id"]

    st, _ = req("POST", f"/projects/{pid}/lock", token=tok)
    check("lock", st == 200, str(st))

    st, body = req("POST", f"/projects/{pid}/variants", token=tok, data=json.dumps({"name": "vA"}).encode())
    va = json.loads(body)["id"] if st == 200 else None
    st, body = req("POST", f"/projects/{pid}/variants", token=tok, data=json.dumps({"name": "vB"}).encode())
    vb = json.loads(body)["id"] if st == 200 else None
    check("variants", va is not None and vb is not None, f"{va},{vb}")

    st, body = req(
        "PUT",
        f"/projects/{pid}/form",
        token=tok,
        data=json.dumps({"sections": [{"label": "Chorus", "bars": 8}, {"label": "Verse", "bars": 16}]}).encode(),
    )
    check("put form", st == 200, str(st))

    st, body = req("GET", f"/projects/{pid}/merge/keys", token=tok)
    keys = json.loads(body) if st == 200 else {}
    check(
        "merge keys",
        st == 200 and "drums" in (keys.get("track_roles") or []) and "Chorus" in (keys.get("sections") or []),
        str(keys)[:120],
    )

    st, body = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        token=tok,
        data=json.dumps({"a_id": va, "b_id": vb, "picks": [], "name": "x"}).encode(),
    )
    check("empty picks", st == 400 and detail_code(body) == "MERGE_PICKS_EMPTY", f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        token=tok,
        data=json.dumps(
            {"a_id": va, "b_id": vb, "picks": [{"key": "drums", "source": "a"}], "name": "need-ready"}
        ).encode(),
    )
    check(
        "track not ready",
        st == 409 and detail_code(body) == "MERGE_SOURCE_NOT_READY",
        f"{st} {detail_code(body)}",
    )

    wav = minimal_wav()
    db = SessionLocal()
    try:
        upsert_asset_bytes(db, project_id=pid, variant_id=va, role="drums", data=wav, fmt="wav")
        upsert_asset_bytes(db, project_id=pid, variant_id=vb, role="vocals", data=wav, fmt="wav")
    finally:
        db.close()

    st, body = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        token=vtok,
        data=json.dumps(
            {
                "a_id": va,
                "b_id": vb,
                "picks": [{"key": "drums", "source": "a"}, {"key": "vocals", "source": "b"}],
                "name": "viewer-no",
            }
        ).encode(),
    )
    # viewer may fail lock or forbidden
    check("viewer merge forbidden", st in (403, 409), f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        token=tok,
        data=json.dumps(
            {
                "a_id": va,
                "b_id": vb,
                "picks": [
                    {"key": "drums", "source": "a"},
                    {"key": "vocals", "source": "b"},
                    {"key": "Chorus", "source": "b"},
                ],
                "name": "合并·鼓A+人声B",
            }
        ).encode(),
    )
    out = json.loads(body) if st == 200 else {}
    check("merge success", st == 200 and out.get("id") not in (None, va, vb), str(out)[:160])
    new_id = out.get("id")
    snap = (out.get("snapshot") or {}).get("merge") or {}
    check("snapshot picks", isinstance(snap.get("picks"), list) and len(snap["picks"]) == 3, str(snap)[:120])

    # assets on new variant
    st, body = req("GET", f"/projects/{pid}/assets?variant_id={new_id}", token=tok)
    assets = json.loads(body) if st == 200 else []
    if isinstance(assets, dict):
        assets = assets.get("items") or assets.get("assets") or []
    roles = {a.get("role") for a in assets if isinstance(a, dict)}
    check("copied assets", "drums" in roles and "vocals" in roles, str(roles))

    # section-only merge (no audio)
    st, body = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        token=tok,
        data=json.dumps(
            {"a_id": va, "b_id": vb, "picks": [{"key": "Verse", "source": "a"}], "name": "段合并"}
        ).encode(),
    )
    check("section merge", st == 200 and "id" in json.loads(body), str(st))

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
