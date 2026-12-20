#!/usr/bin/env python3
"""Wave12 playlist + share contract."""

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


def req(method: str, path: str, token: str = "", data: bytes | None = None, headers: dict | None = None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    if data is not None and "Content-Type" not in h:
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


def import_track(tok: str, ws: int, title: str) -> dict:
    from app.audio_wav import make_tone_wav

    wav = make_tone_wav(0.25, 440)
    boundary = "----xfbound"
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"ack_rights\"\r\n\r\ntrue\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\n{title}\r\n".encode(),
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"t.wav\"\r\n"
            f"Content-Type: audio/wav\r\n\r\n"
        ).encode()
        + wav
        + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    st, body = req(
        "POST",
        f"/library/import?workspace_id={ws}",
        token=tok,
        data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    assert st == 200, body[:200]
    return json.loads(body)


def main() -> int:
    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    check("login owner", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "viewer@example.com", "password": "demo1234"}).encode(),
    )
    vtok = json.loads(body)["access_token"] if st == 200 else ""
    check("login viewer", bool(vtok), str(st))
    ws = 1

    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists",
        token=tok,
        data=json.dumps({"name": "W12契约歌单"}).encode(),
    )
    check("create default private", st == 200, body[:120].decode("utf-8", "replace"))
    pl = json.loads(body) if st == 200 else {}
    pid = pl.get("id")
    check("visibility private", pl.get("visibility") == "private", str(pl.get("visibility")))

    # viewer cannot see private
    st, body = req("GET", f"/workspaces/{ws}/playlists", token=vtok)
    rows = json.loads(body) if st == 200 else []
    check("viewer list hides private", all(r.get("id") != pid for r in rows), f"n={len(rows)}")

    st, body = req("GET", f"/workspaces/{ws}/playlists/{pid}", token=vtok)
    check("viewer get private forbidden", st == 403 and detail_code(body) == "PLAYLIST_FORBIDDEN", f"{st}:{detail_code(body)}")

    # empty play
    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/play",
        token=tok,
        data=json.dumps({"mode": "replace"}).encode(),
    )
    check("empty play PLAYLIST_EMPTY", st == 400 and detail_code(body) == "PLAYLIST_EMPTY", f"{st}:{detail_code(body)}")

    t1 = import_track(tok, ws, "W12曲A")
    t2 = import_track(tok, ws, "W12曲B")
    check("import tracks", bool(t1.get("ready") and t2.get("ready")), f"{t1.get('id')},{t2.get('id')}")

    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/items",
        token=tok,
        data=json.dumps({"track_id": t1["id"]}).encode(),
    )
    check("add item 1", st == 200, detail_code(body) or str(st))
    it1 = json.loads(body) if st == 200 else {}
    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/items",
        token=tok,
        data=json.dumps({"track_id": t2["id"]}).encode(),
    )
    it2 = json.loads(body) if st == 200 else {}
    check("add item 2", st == 200, str(st))

    st, body = req(
        "PATCH",
        f"/workspaces/{ws}/playlists/{pid}/items/reorder",
        token=tok,
        data=json.dumps({"item_ids": [it2["id"], it1["id"]]}).encode(),
    )
    items = json.loads(body) if st == 200 else []
    check(
        "reorder persist",
        st == 200 and items and items[0]["track_id"] == t2["id"],
        str([i.get("track_id") for i in items]),
    )

    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/play",
        token=tok,
        data=json.dumps({"mode": "replace"}).encode(),
    )
    play = json.loads(body) if st == 200 else {}
    check("play all queue", st == 200 and play.get("count") == 2, str(play.get("count")))

    # viewer write forbidden
    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/items",
        token=vtok,
        data=json.dumps({"track_id": t1["id"]}).encode(),
    )
    # still private → FORBIDDEN on load
    check(
        "viewer write private forbidden",
        st == 403 and detail_code(body) == "PLAYLIST_FORBIDDEN",
        f"{st}:{detail_code(body)}",
    )

    # share workspace
    st, body = req(
        "PATCH",
        f"/workspaces/{ws}/playlists/{pid}",
        token=tok,
        data=json.dumps({"visibility": "workspace", "collab_mode": "owner_edit"}).encode(),
    )
    check("share workspace", st == 200 and json.loads(body).get("visibility") == "workspace", str(st))

    st, body = req("GET", f"/workspaces/{ws}/playlists", token=vtok)
    rows = json.loads(body) if st == 200 else []
    check("viewer sees workspace playlist", any(r.get("id") == pid for r in rows), f"n={len(rows)}")

    st, body = req(
        "POST",
        f"/workspaces/{ws}/playlists/{pid}/items",
        token=vtok,
        data=json.dumps({"track_id": t1["id"]}).encode(),
    )
    check(
        "viewer write workspace forbidden",
        st == 403 and detail_code(body) == "PLAYLIST_FORBIDDEN",
        f"{st}:{detail_code(body)}",
    )

    st, body = req(
        "PATCH",
        f"/workspaces/{ws}/playlists/{pid}",
        token=tok,
        data=json.dumps({"visibility": "private"}).encode(),
    )
    check("unshare private", st == 200 and json.loads(body).get("visibility") == "private", str(st))

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
