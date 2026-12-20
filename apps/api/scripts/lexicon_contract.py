#!/usr/bin/env python3
"""Wave7 lexicon contract: CRUD · Viewer403 · expand negatives · TERM/SEED_EMPTY."""

from __future__ import annotations

import json
import sys
import time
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


def poll_job(tok: str, job_id: int, n: int = 40):
    last = {}
    for _ in range(n):
        st, body = req("GET", f"/ai/jobs/{job_id}", token=tok)
        if st != 200:
            return st, {}
        last = json.loads(body)
        if last.get("status") in ("succeeded", "failed", "cancelled"):
            return st, last
        time.sleep(0.2)
    return 200, last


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

    term_u = f"W7-霓虹-{int(time.time())}"
    st, body = req(
        "POST",
        f"/workspaces/{ws}/lexicons",
        token=tok,
        data=json.dumps({"kind": "imagery", "term": term_u, "body": "wave7"}).encode(),
    )
    created = json.loads(body) if st == 200 else {}
    eid = created.get("id")
    check("create lexicon", st == 200 and eid, f"status={st} id={eid}")

    st, body = req(
        "POST",
        f"/workspaces/{ws}/lexicons",
        token=tok,
        data=json.dumps({"kind": "imagery", "term": "  ", "body": ""}).encode(),
    )
    check("TERM_EMPTY", st == 400 and detail_code(body) == "TERM_EMPTY", f"status={st} code={detail_code(body)}")

    st, body = req(
        "POST",
        f"/workspaces/{ws}/lexicons",
        token=tok,
        data=json.dumps({"kind": "nope", "term": "x", "body": ""}).encode(),
    )
    check("KIND_INVALID", st == 400 and detail_code(body) == "KIND_INVALID", f"status={st} code={detail_code(body)}")

    st, body = req("GET", f"/workspaces/{ws}/lexicons?q={urllib.parse.quote(term_u)}&limit=20", token=tok)
    rows = json.loads(body) if st == 200 else []
    check(
        "search hit",
        st == 200 and any(r.get("term") == term_u for r in rows),
        f"status={st} n={len(rows) if isinstance(rows, list) else 0}",
    )

    if eid:
        st, body = req(
            "PATCH",
            f"/workspaces/{ws}/lexicons/{eid}",
            token=tok,
            data=json.dumps({"term": term_u + "-patched", "body": "edited"}).encode(),
        )
        patched = json.loads(body) if st == 200 else {}
        check(
            "patch lexicon",
            st == 200 and patched.get("term", "").endswith("-patched"),
            f"status={st} term={patched.get('term')}",
        )

    st, body = req(
        "POST",
        "/ai/jobs",
        token=tok,
        data=json.dumps(
            {
                "capability_id": "lexicon.expand",
                "workspace_id": ws,
                "runtime": "cloud",
                "input": {"seed": ""},
            }
        ).encode(),
    )
    check("SEED_EMPTY", st == 400 and detail_code(body) == "SEED_EMPTY", f"status={st} code={detail_code(body)}")

    st, body = req(
        "POST",
        "/ai/jobs",
        token=tok,
        data=json.dumps(
            {
                "capability_id": "lexicon.expand",
                "workspace_id": ws,
                "runtime": "cloud",
                "input": {"seed": "光", "kind": "imagery"},
            }
        ).encode(),
    )
    job = json.loads(body) if st == 200 else {}
    jid = job.get("job_id")
    check("expand job created", st == 200 and jid, f"status={st} job={jid}")
    if jid:
        _, j = poll_job(tok, int(jid))
        code = str(j.get("error_code") or "")
        check(
            "LEXICON_RUNTIME_DISABLED",
            j.get("status") == "failed" and code == "LEXICON_RUNTIME_DISABLED",
            f"status={j.get('status')} code={code}",
        )

    st, body = req(
        "POST",
        "/auth/login",
        data=json.dumps({"email": "viewer@example.com", "password": "demo1234"}).encode(),
    )
    check("login viewer", st == 200, str(st))
    vtok = json.loads(body)["access_token"] if st == 200 else ""

    st, body = req("GET", f"/workspaces/{ws}/lexicons?limit=5", token=vtok)
    check("viewer can list", st == 200, str(st))

    st, body = req(
        "POST",
        f"/workspaces/{ws}/lexicons",
        token=vtok,
        data=json.dumps({"kind": "imagery", "term": "viewer-should-fail", "body": ""}).encode(),
    )
    check("viewer create 403", st == 403, f"status={st} code={detail_code(body)}")

    if eid:
        st, body = req(
            "DELETE",
            f"/workspaces/{ws}/lexicons/{eid}",
            token=vtok,
        )
        check("viewer delete 403", st == 403, f"status={st}")

        st, body = req("DELETE", f"/workspaces/{ws}/lexicons/{eid}", token=tok)
        check("owner delete", st == 200, str(st))

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
