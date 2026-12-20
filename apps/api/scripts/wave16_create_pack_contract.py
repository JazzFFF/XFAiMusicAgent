#!/usr/bin/env python3
"""Wave16 create pack contract — TITLE/KEYBPM/DRIVE/ALIGN/VOCAL/ARRANGE gate."""

from __future__ import annotations

import json
import sys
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
        with urllib.request.urlopen(r, timeout=180) as resp:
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
        "/workspaces/1/create/title/suggest",
        token=tok,
        data=json.dumps({"brief": ""}).encode(),
    )
    check("TITLE_EMPTY", st == 400 and detail_code(body) == "TITLE_EMPTY", f"{st} {detail_code(body)}")

    st, body = req(
        "POST",
        "/workspaces/1/create/title/suggest",
        token=tok,
        data=json.dumps({"brief": "霓虹未眠电子叙事"}).encode(),
    )
    check("title suggest", st == 200, str(st))
    title = json.loads(body)["title"] if st == 200 else ""
    theme = json.loads(body).get("theme_line", "") if st == 200 else ""

    st, body = req(
        "POST",
        "/workspaces/1/create/title/adopt",
        token=tok,
        data=json.dumps({"project_id": pid, "title": title or "契约命题", "theme_line": theme}).encode(),
    )
    check("title adopt", st == 200, str(st))
    st, body = req("GET", f"/projects/{pid}", token=tok)
    name = json.loads(body).get("name") if st == 200 else ""
    check("project name updated", bool(name) and name == (title or "契约命题"), str(name))

    st, body = req(
        "PATCH",
        f"/projects/{pid}/creative",
        token=tok,
        data=json.dumps({"key": "Dm", "bpm": 98, "groove_id": "trap-hat"}).encode(),
    )
    check("KEYBPM+GROOVE patch", st == 200, f"{st} {body[:80]!r}")
    st, body = req("GET", f"/projects/{pid}", token=tok)
    p = json.loads(body) if st == 200 else {}
    check("key bpm written", p.get("key") == "Dm" and p.get("bpm") == 98, str(p))

    st, body = req("GET", "/create/grooves", token=tok)
    check("grooves list", st == 200 and isinstance(json.loads(body), list), str(st))

    st, body = req(
        "POST",
        "/workspaces/1/create/drive/snapshot",
        token=tok,
        data=json.dumps({"project_id": pid, "key": "Dm", "bpm": 98, "groove": "trap-hat"}).encode(),
    )
    check("drive snapshot", st == 200 and "constraint_snapshot_id" in json.loads(body), str(body[:120]))
    snap_a = json.loads(body).get("constraint_snapshot_id") if st == 200 else ""
    st, body = req(
        "POST",
        "/workspaces/1/create/drive/snapshot",
        token=tok,
        data=json.dumps(
            {
                "project_id": pid,
                "include_form": False,
                "include_harmony": False,
                "include_melody": False,
                "key": "C",
                "bpm": 120,
            }
        ).encode(),
    )
    snap_b = json.loads(body).get("constraint_snapshot_id") if st == 200 else ""
    check("drive snapshots distinguishable", snap_a != snap_b, f"{snap_a} vs {snap_b}")

    mappings = [
        {"lyric_section_id": "verse_a", "form_section_id": "Verse", "start_ms": 0},
        {"lyric_section_id": "chorus", "form_section_id": "Chorus", "start_ms": 48000},
    ]
    st, body = req(
        "POST",
        f"/projects/{pid}/create/align",
        token=tok,
        data=json.dumps({"mappings": mappings}).encode(),
    )
    check("align save", st == 200, str(st))
    st, body = req("GET", f"/projects/{pid}/create/align", token=tok)
    got = json.loads(body).get("mappings") if st == 200 else []
    check("align get", len(got) == 2, str(got))

    st, body = req("GET", "/workspaces/1/create/vocal/probe", token=tok)
    probe = json.loads(body) if st == 200 else {}
    check("vocal probe", st == 200 and "available" in probe, str(probe))
    if not probe.get("available"):
        st, body = req(
            "POST",
            "/workspaces/1/create/vocal",
            token=tok,
            data=json.dumps({"project_id": pid, "brief": "x"}).encode(),
        )
        check(
            "VOCAL_UNAVAILABLE",
            st == 503 and detail_code(body) == "VOCAL_UNAVAILABLE",
            f"{st} {detail_code(body)}",
        )
    else:
        check("VOCAL available (LIVE path open)", True, str(probe.get("provider")))

    st, body = req(
        "POST",
        "/workspaces/1/create/arrange",
        token=tok,
        data=json.dumps(
            {"project_id": pid, "layers": ["drums", "bass", "lead"], "brief": "sparse arrange contract"}
        ).encode(),
    )
    check("arrange returns layers", st == 200, f"{st}")
    if st == 200:
        layers = json.loads(body).get("layers") or []
        check("arrange >=2 layers", len(layers) >= 2, str(layers))
        ready = [x for x in layers if x.get("status") == "ready"]
        failed = [x for x in layers if x.get("error_code") == "ARRANGE_LAYER_FAILED"]
        check(
            "arrange ready or honest fail",
            len(ready) >= 2 or len(failed) >= 1,
            f"ready={len(ready)} failed={len(failed)}",
        )

    failed_names = [n for n, ok, _ in results if not ok]
    print("SUMMARY", f"{len(results) - len(failed_names)}/{len(results)}")
    return 1 if failed_names else 0


if __name__ == "__main__":
    sys.exit(main())
