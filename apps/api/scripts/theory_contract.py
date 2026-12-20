#!/usr/bin/env python3
"""Wave6 theory contract: form PUT · midi · export.mid · THEORY negatives."""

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


def req(method: str, path: str, token: str = "", data: bytes | None = None, headers: dict | None = None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    if data is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(f"{API}{path}", data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), {}


def main() -> int:
    st, body, _ = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    check("login", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]

    st, body, _ = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, _, _ = req("POST", f"/projects/{pid}/lock", token=tok)
    check("lock", st == 200, str(st))

    secs = [
        {"label": "Intro", "bars": 8},
        {"label": "Verse", "bars": 16},
        {"label": "Chorus", "bars": 16},
    ]
    st, body, _ = req(
        "PUT",
        f"/projects/{pid}/form",
        token=tok,
        data=json.dumps({"sections": secs}).encode(),
    )
    check("put form", st == 200, f"status={st}")

    st, body, _ = req("GET", f"/projects/{pid}/form", token=tok)
    got = json.loads(body) if st == 200 else {}
    check(
        "get form",
        st == 200 and len(got.get("sections") or []) == 3 and got["sections"][0]["label"] == "Intro",
        str(got)[:120],
    )

    st, body, _ = req(
        "PUT",
        f"/projects/{pid}/form",
        token=tok,
        data=json.dumps({"sections": [{"bars": 4}]}).encode(),
    )
    detail = {}
    try:
        detail = json.loads(body).get("detail") or {}
    except Exception:
        pass
    check("form invalid", st == 400 and detail.get("code") == "FORM_INVALID", f"{st} {detail}")

    chords = {
        "harmony": "Am – F – C – G",
        "chords": [
            {"symbol": "Am", "start_bar": 0, "duration_bars": 2},
            {"symbol": "F", "start_bar": 2, "duration_bars": 2},
            {"symbol": "C", "start_bar": 4, "duration_bars": 2},
            {"symbol": "G", "start_bar": 6, "duration_bars": 2},
        ],
    }
    st, body, _ = req(
        "PUT",
        f"/projects/{pid}/midi/harmony",
        token=tok,
        data=json.dumps({"content": chords}).encode(),
    )
    check("put harmony", st == 200, f"status={st}")

    st, body, _ = req("GET", f"/projects/{pid}/midi/harmony", token=tok)
    h = json.loads(body) if st == 200 else {}
    check("get harmony", st == 200 and len((h.get("content") or {}).get("chords") or []) == 4, str(h)[:100])

    # preserve old on invalid put
    st, body, _ = req(
        "PUT",
        f"/projects/{pid}/midi/harmony",
        token=tok,
        data=json.dumps({"content": {"chords": "bad"}}).encode(),
    )
    check("harmony invalid keep", st == 400, str(st))
    st, body, _ = req("GET", f"/projects/{pid}/midi/harmony", token=tok)
    h2 = json.loads(body) if st == 200 else {}
    check(
        "old harmony kept",
        len((h2.get("content") or {}).get("chords") or []) == 4,
        str(h2)[:80],
    )

    notes = {
        "notes": [
            {"pitch": "A4", "start_tick": 0, "duration": 480},
            {"pitch": "C5", "start_tick": 480, "duration": 480},
        ]
    }
    st, body, _ = req(
        "PUT",
        f"/projects/{pid}/midi/melody",
        token=tok,
        data=json.dumps({"content": notes}).encode(),
    )
    check("put melody", st == 200, str(st))

    st, body, _ = req("GET", f"/projects/{pid}/midi/harmony/export.mid", token=tok)
    check("export mid header", st == 200 and body[:4] == b"MThd" and len(body) > 16, f"len={len(body)} head={body[:4]!r}")

    # theory job negative (no stub success)
    st, body, _ = req(
        "POST",
        "/ai/jobs",
        token=tok,
        data=json.dumps(
            {
                "capability_id": "form.suggest",
                "project_id": pid,
                "runtime": "nvidia.nim",
                "input": {},
            }
        ).encode(),
    )
    if st == 503:
        check("form no runtime gate", True, "RT_UNHEALTHY 503")
    elif st == 200:
        job_id = json.loads(body)["job_id"]
        status = ""
        err_code = ""
        for _ in range(40):
            time.sleep(0.25)
            st2, body2, _ = req("GET", f"/ai/jobs/{job_id}", token=tok)
            j = json.loads(body2) if st2 == 200 else {}
            status = j.get("status") or ""
            err_code = j.get("error_code") or ""
            if status in ("succeeded", "failed", "cancelled"):
                break
        check(
            "form no stub success",
            status == "failed",
            f"status={status} code={err_code}",
        )
    else:
        check("form job create", False, f"status={st} body={body[:100]!r}")

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
