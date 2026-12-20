#!/usr/bin/env python3
"""Wave17 FULL-DUR — short-chain duration evidence + SHORT negative (module)."""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:18082"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.stitch import StitchError, assert_duration_ok  # noqa: E402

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
        with urllib.request.urlopen(r, timeout=120) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def main() -> int:
    try:
        assert_duration_ok(2000, goal_sec=240, tolerance_sec=15)
        check("SHORT raises", False, "should raise")
    except StitchError as e:
        check("STITCH_DURATION_SHORT", e.code == "STITCH_DURATION_SHORT", e.code)

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    check("login", st == 200, str(st))
    tok = json.loads(body)["access_token"]
    st, body = req("GET", "/workspaces/1/projects", token=tok)
    pid = json.loads(body)[0]["id"]

    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave17 full dur short chain",
                "duration_mode": "explicit",
                "goal_duration_sec": 16,
                "want_lyrics": False,
                "want_vocals": False,
            }
        ).encode(),
    )
    check("pipeline explicit", st == 200, str(st))
    pipe_id = json.loads(body)["pipeline_id"]
    final = {}
    for _ in range(90):
        st, body = req("GET", f"/create/pipelines/{pipe_id}", token=tok)
        final = json.loads(body) if st == 200 else {}
        if final.get("status") in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(2)
    check("terminal", final.get("status") in ("succeeded", "failed"), str(final.get("status")))
    echo = final.get("input_echo") or {}
    check("enforce true", echo.get("duration_enforce") is True, str(echo))
    if final.get("status") == "succeeded":
        dur = int(final.get("output_duration_ms") or 0)
        goal = int(final.get("goal_duration_sec") or 16)
        check("duration evidence", dur > 1000, str(dur))
        check("master asset", bool(final.get("master_asset_id")), str(final.get("master_asset_id")))
        lo, hi = (goal - 15) * 1000, (goal + 15) * 1000
        check("explicit within tolerance", lo <= dur <= hi, f"dur={dur} goal={goal}")
    else:
        check(
            "honest fail",
            str(final.get("error_code") or "")
            in (
                "PIPE_UNHEALTHY",
                "AUDIO_SEGMENT_FAILED",
                "STITCH_UNAVAILABLE",
                "STITCH_DURATION_SHORT",
                "PIPE_INGEST_FAILED",
            ),
            str(final.get("error_code")),
        )

    # auto: no 240 enforce
    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave17 auto duration",
                "duration_mode": "auto",
                "want_lyrics": False,
                "want_vocals": False,
            }
        ).encode(),
    )
    check("pipeline auto", st == 200, str(st))
    pipe_a = json.loads(body)["pipeline_id"]
    req("POST", f"/create/pipelines/{pipe_a}/cancel", token=tok)
    time.sleep(0.3)
    st, body = req("GET", f"/create/pipelines/{pipe_a}", token=tok)
    row_a = json.loads(body) if st == 200 else {}
    echo_a = row_a.get("input_echo") or {}
    check("auto mode", echo_a.get("duration_mode") == "auto", str(echo_a))
    check("auto not enforce", echo_a.get("duration_enforce") is False, str(echo_a))

    failed = [n for n, ok, _ in results if not ok]
    print("SUMMARY", f"{len(results) - len(failed)}/{len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
