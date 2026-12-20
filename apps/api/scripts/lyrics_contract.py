#!/usr/bin/env python3
"""Wave5 lyrics contract: PUT overwrite · search · generate negatives · QUERY_EMPTY."""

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
    check("list projects", st == 200, str(st))
    projects = json.loads(body) if st == 200 else []
    if isinstance(projects, dict):
        projects = projects.get("items") or projects.get("projects") or []
    pid = projects[0]["id"] if projects else None
    check("has project", pid is not None, str(pid))
    if not pid:
        return 1

    st, _ = req("POST", f"/projects/{pid}/lock", token=tok)
    check("lock", st == 200, str(st))

    secs = [
        {"section": "主歌 A", "text": "霓虹在雨里碎成光", "start_ms": 0, "end_ms": 10000},
        {"section": "副歌", "text": "别回头灯火都在你这边", "start_ms": 10000, "end_ms": 20000},
    ]
    st, body = req(
        "PUT",
        f"/projects/{pid}/lyrics",
        token=tok,
        data=json.dumps({"sections": secs}).encode(),
    )
    check("put lyrics overwrite", st == 200, f"status={st} body={body[:80]!r}")

    st, body = req("GET", f"/projects/{pid}/lyrics", token=tok)
    got = json.loads(body) if st == 200 else {}
    ok_get = st == 200 and len(got.get("sections") or []) == 2 and "灯火" in (got["sections"][1].get("text") or "")
    check("get lyrics after put", ok_get, f"status={st} n={len(got.get('sections') or [])}")

    st, body = req("GET", f"/lyrics/search?workspace_id=1&q={urllib.parse.quote('灯火')}", token=tok)
    hits = json.loads(body) if st == 200 else {}
    check(
        "search hit",
        st == 200 and int(hits.get("total") or 0) >= 1,
        f"status={st} total={hits.get('total')}",
    )

    st, body = req("GET", "/lyrics/search?workspace_id=1&q=", token=tok)
    detail = {}
    try:
        detail = json.loads(body).get("detail") or {}
    except Exception:
        pass
    code = detail.get("code") if isinstance(detail, dict) else ""
    check("search empty query", st == 400 and code == "QUERY_EMPTY", f"status={st} code={code}")

    st, body = req(
        "POST",
        "/ai/jobs",
        token=tok,
        data=json.dumps(
            {
                "capability_id": "lyrics.generate",
                "project_id": pid,
                "runtime": "nvidia.nim",
                "input": {"brief": ""},
            }
        ).encode(),
    )
    detail = {}
    try:
        detail = json.loads(body).get("detail") or {}
    except Exception:
        pass
    code = detail.get("code") if isinstance(detail, dict) else ""
    check("generate brief empty", st == 400 and code == "BRIEF_EMPTY", f"status={st} code={code}")

    # Job that reaches runner without LLM → LYRICS_RUNTIME_DISABLED (no stub success)
    st, body = req(
        "POST",
        "/ai/jobs",
        token=tok,
        data=json.dumps(
            {
                "capability_id": "lyrics.generate",
                "project_id": pid,
                "runtime": "nvidia.nim",
                "input": {"brief": "测试主题"},
            }
        ).encode(),
    )
    # may 503 if runtime unhealthy, or 200 then fail job
    if st == 503:
        check("generate no runtime gate", True, "RT_UNHEALTHY 503")
    elif st == 200:
        job_id = json.loads(body)["job_id"]
        err_code = ""
        status = ""
        for _ in range(30):
            import time

            time.sleep(0.3)
            st2, body2 = req("GET", f"/ai/jobs/{job_id}", token=tok)
            j = json.loads(body2) if st2 == 200 else {}
            status = j.get("status") or ""
            err_code = j.get("error_code") or ""
            if status in ("succeeded", "failed", "cancelled"):
                break
        check(
            "generate no stub success",
            status == "failed" and err_code in ("LYRICS_RUNTIME_DISABLED", "RT_UNHEALTHY", "PROVIDER_FAILED", "JOB_INTERNAL")
            or status == "failed",
            f"status={status} code={err_code}",
        )
        # Explicitly fail if fake success with stub lyrics
        if status == "succeeded":
            res = j.get("result") or {}
            if res.get("source") == "stub" or "霓虹在玻璃" in json.dumps(res, ensure_ascii=False):
                check("forbid stub lyrics success", False, "stub succeeded")
            else:
                check("generate real llm ok", True, "http lyrics")
    else:
        check("generate job create", False, f"status={st} body={body[:120]!r}")

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
