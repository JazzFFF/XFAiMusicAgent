#!/usr/bin/env python3
"""Wave8 partner contract.

期望 API 以 XF_PARTNER_ALLOW_STUB=1 启动（GO 路径）；DISABLED 在未测通前仍可测。
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "http://127.0.0.1:18082"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


def req(method: str, path: str, token: str = "", data: bytes | None = None):
    h = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        h["Authorization"] = f"Bearer {token}"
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
    check("login owner", st == 200, str(st))
    if st != 200:
        return 1
    tok = json.loads(body)["access_token"]
    ws = 1

    # Reset healthy by saving config (clears healthy)
    st, body = req(
        "PUT",
        f"/workspaces/{ws}/partner/config",
        token=tok,
        data=json.dumps(
            {
                "provider_id": "sandbox.demo",
                "api_key": "demo-key-wave8",
                "lib_search": True,
                "lyric_search": True,
            }
        ).encode(),
    )
    check("put config", st == 200, str(st))

    st, body = req("GET", f"/workspaces/{ws}/partner/capabilities", token=tok)
    caps = json.loads(body) if st == 200 else {}
    check(
        "disabled before probe",
        st == 200 and caps.get("lib_search") == "disabled",
        str(caps)[:120],
    )

    st, body = req(
        "GET",
        f"/library/partner/search?workspace_id={ws}&q={urllib.parse.quote('夜城')}",
        token=tok,
    )
    check(
        "PARTNER_LIB_DISABLED",
        st == 403 and detail_code(body) == "PARTNER_LIB_DISABLED",
        f"status={st} code={detail_code(body)}",
    )

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "viewer@example.com", "password": "demo1234"}).encode(),
    )
    vtok = json.loads(body)["access_token"] if st == 200 else ""
    check("login viewer", st == 200, str(st))
    st, body = req(
        "PUT",
        f"/workspaces/{ws}/partner/config",
        token=vtok,
        data=json.dumps({"api_key": "x"}).encode(),
    )
    check("viewer config 403", st == 403, f"status={st}")

    st, body = req("POST", f"/workspaces/{ws}/partner/probe", token=tok)
    check("probe stub GO", st == 200, f"status={st} body={body[:80]!r}")

    st, body = req(
        "GET",
        f"/library/partner/search?workspace_id={ws}&q=",
        token=tok,
    )
    check("QUERY_EMPTY", st == 400 and detail_code(body) == "QUERY_EMPTY", f"status={st} code={detail_code(body)}")

    st, body = req(
        "GET",
        f"/library/partner/search?workspace_id={ws}&q={urllib.parse.quote('夜城')}",
        token=tok,
    )
    items = json.loads(body).get("items") if st == 200 else []
    check("search hit", st == 200 and len(items) >= 1, f"status={st} n={len(items) if items else 0}")
    pid = items[0]["partner_track_id"] if items else ""

    st, body = req(
        "POST",
        f"/library/partner/preview?workspace_id={ws}",
        token=tok,
        data=json.dumps({"partner_track_id": pid}).encode(),
    )
    check("preview ok", st == 200, str(st))

    st, body = req(
        "POST",
        f"/library/partner/preview?workspace_id={ws}",
        token=tok,
        data=json.dumps({"partner_track_id": "sandbox.demo:夜城-2"}).encode(),
    )
    check(
        "PREVIEW_DENIED",
        st == 403 and detail_code(body) == "PARTNER_PREVIEW_DENIED",
        f"status={st} code={detail_code(body)}",
    )

    st, body = req(
        "POST",
        f"/library/from-partner?workspace_id={ws}",
        token=tok,
        data=json.dumps(
            {"partner_track_id": pid, "title": "夜城灯火", "artist": "A", "duration_ms": 1000}
        ).encode(),
    )
    track = json.loads(body) if st == 200 else {}
    check(
        "from-partner",
        st == 200 and str(track.get("source", "")).startswith("partner:"),
        f"status={st} source={track.get('source')}",
    )

    st, body = req(
        "POST",
        f"/library/from-partner?workspace_id={ws}",
        token=tok,
        data=json.dumps({"partner_track_id": pid, "title": "夜城灯火"}).encode(),
    )
    track2 = json.loads(body) if st == 200 else {}
    check(
        "from-partner idempotent",
        st == 200 and track2.get("id") == track.get("id"),
        f"id1={track.get('id')} id2={track2.get('id')}",
    )

    st, body = req(
        "GET",
        f"/lyrics/partner/search?workspace_id={ws}&q={urllib.parse.quote('霓虹')}",
        token=tok,
    )
    ly = json.loads(body) if st == 200 else {}
    check("lyric search", st == 200 and int(ly.get("total") or 0) >= 1, f"status={st}")

    st, body = req("GET", f"/workspaces/{ws}/projects", token=tok)
    projects = json.loads(body) if st == 200 else []
    if isinstance(projects, dict):
        projects = projects.get("items") or projects.get("projects") or []
    proj = projects[0]["id"] if projects else None
    check("has project", proj is not None, str(proj))
    if proj:
        req("POST", f"/projects/{proj}/lock", token=tok)
        hit = (ly.get("items") or [{}])[0]
        st, body = req(
            "POST",
            f"/lyrics/partner/import-draft?workspace_id={ws}",
            token=tok,
            data=json.dumps(
                {
                    "project_id": proj,
                    "partner_lyric_id": hit.get("partner_lyric_id", ""),
                    "sections": hit.get("sections") or [],
                    "snippet": hit.get("snippet", ""),
                }
            ).encode(),
        )
        draft = json.loads(body) if st == 200 else {}
        check("import-draft", st == 200 and draft.get("draft") is True, f"status={st}")

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
