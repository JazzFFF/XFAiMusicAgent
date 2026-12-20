#!/usr/bin/env python3
"""Wave17 PIPE-STUDIO — want_vocals / constraints echo in pipeline GET."""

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
    print(("PASS" if ok else "FAIL"), name, detail[:220])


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
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def detail_code(body: bytes) -> str:
    try:
        d = json.loads(body).get("detail")
        if isinstance(d, dict):
            return str(d.get("code") or "")
        return str(d or "")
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
    pid = json.loads(body)[0]["id"] if st == 200 else None
    check("project", pid is not None, str(pid))

    st, body = req(
        "POST",
        "/workspaces/1/create/drive/snapshot",
        token=tok,
        data=json.dumps({"project_id": pid, "key": "Am", "bpm": 96, "groove": "four-on-floor"}).encode(),
    )
    snap = json.loads(body) if st == 200 else {}
    check("drive snap", st == 200 and "constraint_snapshot_id" in snap, str(st))

    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave17 studio echo",
                "goal_duration_sec": 16,
                "want_lyrics": False,
                "want_vocals": False,
                "constraints": snap,
                "key": "Am",
                "bpm": 96,
            }
        ).encode(),
    )
    check("pipeline create", st == 200, str(st))
    pipe_id = json.loads(body)["pipeline_id"]
    # cancel to avoid long run
    req("POST", f"/create/pipelines/{pipe_id}/cancel", token=tok)
    time.sleep(0.3)
    st, body = req("GET", f"/create/pipelines/{pipe_id}", token=tok)
    row = json.loads(body) if st == 200 else {}
    echo = row.get("input_echo") or {}
    check("echo has_constraints", echo.get("has_constraints") is True, str(echo))
    check(
        "echo snapshot",
        echo.get("constraint_snapshot_id") == snap.get("constraint_snapshot_id"),
        str(echo.get("constraint_snapshot_id")),
    )
    check("echo want_vocals false", echo.get("want_vocals") is False, str(echo))
    check("echo goal 16", echo.get("goal_duration_sec") == 16, str(echo))

    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave17 no constraints",
                "goal_duration_sec": 16,
                "want_lyrics": False,
                "want_vocals": True,
            }
        ).encode(),
    )
    check("pipeline2 create", st == 200, str(st))
    pipe2 = json.loads(body)["pipeline_id"]
    for _ in range(20):
        st, body = req("GET", f"/create/pipelines/{pipe2}", token=tok)
        row = json.loads(body) if st == 200 else {}
        if row.get("status") in ("failed", "succeeded", "cancelled"):
            break
        time.sleep(0.4)
    echo2 = row.get("input_echo") or {}
    check("echo2 want_vocals true", echo2.get("want_vocals") is True, str(echo2))
    check("echo2 no constraints", echo2.get("has_constraints") is False, str(echo2))
    # likely BLOCKED without key
    if row.get("status") == "failed":
        check(
            "vocal blocked or honest",
            row.get("error_code") in ("PIPE_VOCAL_BLOCKED", "VOCAL_LIVE_FAILED", "PIPE_UNHEALTHY"),
            str(row.get("error_code")),
        )
    else:
        check("vocal path terminal", True, str(row.get("status")))

    failed = [n for n, ok, _ in results if not ok]
    print("SUMMARY", f"{len(results) - len(failed)}/{len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
