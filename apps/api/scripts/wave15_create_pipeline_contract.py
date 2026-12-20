#!/usr/bin/env python3
"""Wave15 create pipeline contract — empty brief, cancel, unhealthy honesty."""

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
        with urllib.request.urlopen(r, timeout=120) as resp:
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
    projects = json.loads(body) if st == 200 else []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps({"project_id": pid, "brief": "  "}).encode(),
    )
    check("empty brief rejected", st in (400, 422), f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave15 contract brief city night",
                "goal_duration_sec": 16,
                "want_lyrics": False,
                "skip_lyrics_if_unavailable": True,
            }
        ).encode(),
    )
    check("pipeline created", st == 200, f"{st} {body[:120]!r}")
    if st != 200:
        return 1
    pipe_id = json.loads(body)["pipeline_id"]

    # Cancel quickly — may already be running
    st, body = req("POST", f"/create/pipelines/{pipe_id}/cancel", token=tok)
    check("cancel ok", st == 200, f"{st}")
    st, body = req("GET", f"/create/pipelines/{pipe_id}", token=tok)
    row = json.loads(body) if st == 200 else {}
    check(
        "cancel terminal or raced",
        row.get("status") in ("cancelled", "failed", "succeeded", "running", "queued"),
        str(row.get("status")),
    )
    # If still running, wait a bit then assert get shape
    for _ in range(8):
        st, body = req("GET", f"/create/pipelines/{pipe_id}", token=tok)
        row = json.loads(body) if st == 200 else {}
        if row.get("status") in ("cancelled", "failed", "succeeded"):
            break
        time.sleep(0.5)
    check("pipeline has steps", isinstance(row.get("steps"), list) and len(row.get("steps") or []) >= 4, str(row.get("steps")))

    # Second pipeline: expect either succeed (MusicGen up) or honest PIPE_UNHEALTHY / AUDIO
    st, body = req(
        "POST",
        "/workspaces/1/create/pipelines",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "brief": "wave15 short instrumental pulse",
                "goal_duration_sec": 16,
                "want_lyrics": False,
            }
        ).encode(),
    )
    check("pipeline2 created", st == 200, str(st))
    pipe2 = json.loads(body)["pipeline_id"] if st == 200 else None
    final = {}
    if pipe2:
        for _ in range(90):
            st, body = req("GET", f"/create/pipelines/{pipe2}", token=tok)
            final = json.loads(body) if st == 200 else {}
            if final.get("status") in ("succeeded", "failed", "cancelled"):
                break
            time.sleep(2)
        check(
            "pipeline2 terminal",
            final.get("status") in ("succeeded", "failed"),
            f"{final.get('status')} {final.get('error_code')}",
        )
        if final.get("status") == "succeeded":
            check(
                "master duration evidence",
                int(final.get("output_duration_ms") or 0) > 1000,
                str(final.get("output_duration_ms")),
            )
            check("master_asset_id", bool(final.get("master_asset_id")), str(final.get("master_asset_id")))
        else:
            check(
                "honest fail code",
                str(final.get("error_code") or "")
                in (
                    "PIPE_UNHEALTHY",
                    "AUDIO_SEGMENT_FAILED",
                    "STITCH_UNAVAILABLE",
                    "STITCH_DURATION_SHORT",
                    "PIPE_INGEST_FAILED",
                    "LYRICS_RUNTIME_UNAVAILABLE",
                ),
                str(final.get("error_code")),
            )

    failed = [n for n, ok, _ in results if not ok]
    print("SUMMARY", f"{len(results) - len(failed)}/{len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
