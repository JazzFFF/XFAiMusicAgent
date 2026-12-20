#!/usr/bin/env python3
"""Wave9 contract: form edit bars · melody roll · lexicon CSV import."""

from __future__ import annotations

import json
import sys
import time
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
        return ""
    except Exception:
        return ""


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

    st, body = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, _ = req("POST", f"/projects/{pid}/lock", token=tok)
    check("lock", st == 200, str(st))

    secs = [
        {"label": "Intro", "bars": 8},
        {"label": "Verse", "bars": 16},
        {"label": "Chorus", "bars": 16},
    ]
    st, _ = req("PUT", f"/projects/{pid}/form", token=tok, data=json.dumps({"sections": secs}).encode())
    check("put form base", st == 200, str(st))

    secs2 = [
        {"label": "Intro", "bars": 8},
        {"label": "Verse", "bars": 20},
        {"label": "Chorus", "bars": 16},
    ]
    st, _ = req("PUT", f"/projects/{pid}/form", token=tok, data=json.dumps({"sections": secs2}).encode())
    check("form edit bars", st == 200, str(st))
    st, body = req("GET", f"/projects/{pid}/form", token=tok)
    got = json.loads(body) if st == 200 else {}
    verse = next((s for s in (got.get("sections") or []) if s.get("label") == "Verse"), {})
    check("get form bars=20", st == 200 and verse.get("bars") == 20, str(verse))

    st, body = req(
        "PUT",
        f"/projects/{pid}/form",
        token=tok,
        data=json.dumps({"sections": [{"label": "Bad", "bars": 0}]}).encode(),
    )
    check("form bars invalid", st == 400 and detail_code(body) == "FORM_INVALID", f"{st} {detail_code(body)}")

    notes = {
        "notes": [
            {"pitch": "A4", "start_tick": 0, "duration": 480},
            {"pitch": "C5", "start_tick": 480, "duration": 480},
        ]
    }
    st, _ = req("PUT", f"/projects/{pid}/midi/melody", token=tok, data=json.dumps({"content": notes}).encode())
    check("put melody base", st == 200, str(st))

    notes2 = {
        "notes": [
            {"pitch": "B4", "start_tick": 0, "duration": 480},
            {"pitch": "C5", "start_tick": 480, "duration": 480},
        ]
    }
    st, _ = req("PUT", f"/projects/{pid}/midi/melody", token=tok, data=json.dumps({"content": notes2}).encode())
    check("melody roll pitch", st == 200, str(st))
    st, body = req("GET", f"/projects/{pid}/midi/melody", token=tok)
    content = json.loads(body).get("content") if st == 200 else {}
    n0 = (content.get("notes") or [{}])[0]
    check("get melody pitch B4", st == 200 and str(n0.get("pitch")) == "B4", str(n0))

    notes_del = {"notes": [{"pitch": "B4", "start_tick": 0, "duration": 480}]}
    st, _ = req("PUT", f"/projects/{pid}/midi/melody", token=tok, data=json.dumps({"content": notes_del}).encode())
    check("melody delete note", st == 200, str(st))
    st, body = req("GET", f"/projects/{pid}/midi/melody", token=tok)
    content = json.loads(body).get("content") if st == 200 else {}
    check("get melody len=1", st == 200 and len(content.get("notes") or []) == 1, str(content)[:80])

    st, body = req(
        "PUT",
        f"/projects/{pid}/midi/melody",
        token=tok,
        data=json.dumps({"content": {"notes": [{"pitch": "C4", "duration": 0}]}}).encode(),
    )
    check("melody duration invalid", st == 400 and detail_code(body) == "MELODY_INVALID", f"{st} {detail_code(body)}")

    uniq = f"w9csv-{int(time.time()) % 100000}"
    csv_ok = f"kind,term,body\nrhyme,{uniq}-a,bodya\nrhyme,{uniq}-b,bodyb\n"
    st, body = req(
        "POST",
        "/workspaces/1/lexicons/import",
        token=tok,
        data=json.dumps({"csv_text": csv_ok}).encode(),
    )
    rep = json.loads(body) if st == 200 else {}
    check("csv import ok", st == 200 and rep.get("ok_count") == 2 and rep.get("fail_count") == 0, str(rep))

    csv_mix = (
        f"kind,term,body\nrhyme,{uniq}-c,ok\nbadkind,x,y\nrhyme,{uniq}-a,dup\n"
    )
    st, body = req(
        "POST",
        "/workspaces/1/lexicons/import",
        token=tok,
        data=json.dumps({"csv_text": csv_mix}).encode(),
    )
    rep = json.loads(body) if st == 200 else {}
    reasons = {f.get("reason") for f in (rep.get("failures") or [])}
    check(
        "csv partial",
        st == 200 and rep.get("ok_count") == 1 and "KIND_INVALID" in reasons and "CSV_DUPLICATE" in reasons,
        str(rep),
    )

    st, body = req(
        "POST",
        "/workspaces/1/lexicons/import",
        token=tok,
        data=json.dumps({"csv_text": ""}).encode(),
    )
    check("csv empty", st == 400 and detail_code(body) == "CSV_INVALID", f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "viewer@example.com", "password": "demo1234"}).encode(),
    )
    vtok = json.loads(body)["access_token"] if st == 200 else ""
    check("viewer login", bool(vtok), str(st))
    st, body = req(
        "POST",
        "/workspaces/1/lexicons/import",
        token=vtok,
        data=json.dumps({"csv_text": csv_ok}).encode(),
    )
    check("viewer csv 403", st == 403, f"{st} {body[:80]!r}")

    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
