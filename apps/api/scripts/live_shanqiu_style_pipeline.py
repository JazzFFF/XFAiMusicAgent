#!/usr/bin/env python3
"""Manual LIVE: 山丘-style ~3.5min create pipeline."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

API = "http://127.0.0.1:18082"
OUT = os.path.join(
    os.path.dirname(__file__),
    "..",
    "..",
    "..",
    "all_docs",
    "qa",
    "evidence",
    "2026-09-12-shanqiu-style",
)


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


def main() -> int:
    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "demo@example.com", "password": "demo1234"}).encode(),
    )
    if st != 200:
        print("login fail", st, body[:200])
        return 1
    tok = json.loads(body)["access_token"]
    st, body = req("GET", "/workspaces/1/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"]
    print("project", pid, projects[0].get("name"))

    brief = (
        "李健《山丘》气质：温暖木吉他与钢琴铺底，中板叙事民谣流行，"
        "开阔怀旧、空灵余韵，器乐为主，旋律悠长可吟唱感"
    )
    payload = {
        "project_id": pid,
        "brief": brief,
        "duration_mode": "explicit",
        "goal_duration_sec": 210,
        "want_lyrics": False,
        "want_vocals": False,
        "key": "G",
        "bpm": 78,
        "groove": "ballad-brush",
    }
    print("start goal", payload["goal_duration_sec"], "sec")
    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    print("create", st, body[:400])
    if st != 200:
        return 1
    pipe_id = json.loads(body)["pipeline_id"]
    print("pipeline_id", pipe_id)

    t0 = time.time()
    final: dict = {}
    while True:
        st, body = req("GET", f"/create/pipelines/{pipe_id}", token=tok)
        final = json.loads(body) if st == 200 else {}
        status = final.get("status")
        prog = final.get("progress")
        steps = final.get("steps") or []
        step_s = ",".join(f"{s.get('name')}={s.get('status')}" for s in steps)
        print(f"[{int(time.time() - t0)}s] status={status} progress={prog} {step_s}")
        if status in ("succeeded", "failed", "cancelled"):
            break
        if time.time() - t0 > 3600:
            print("TIMEOUT")
            break
        time.sleep(15)

    summary = {
        "status": final.get("status"),
        "error_code": final.get("error_code"),
        "error_message": final.get("error_message"),
        "goal_duration_sec": final.get("goal_duration_sec"),
        "output_duration_ms": final.get("output_duration_ms"),
        "master_asset_id": final.get("master_asset_id"),
        "track_id": final.get("track_id"),
        "input_echo": final.get("input_echo"),
        "elapsed_sec": int(time.time() - t0),
    }
    print("RESULT", json.dumps(summary, ensure_ascii=False, indent=2))
    os.makedirs(OUT, exist_ok=True)
    out_path = os.path.join(OUT, "result.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(final, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("saved", out_path)

    if final.get("status") != "succeeded":
        return 1
    dur = int(final.get("output_duration_ms") or 0)
    # 3~4 min window with ±15s on 210s target => 195~225s; also accept 180~255 as "大概"
    sec = dur / 1000.0
    print(f"duration_sec={sec:.1f}")
    if not (180 <= sec <= 255):
        print("WARN duration outside 3~4min-ish band")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
