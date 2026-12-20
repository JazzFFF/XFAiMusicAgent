import io
import json
import time
import urllib.error
import urllib.request
import zipfile

import os

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8082")
results: list[tuple[str, str, str]] = []


def req(method: str, path: str, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None if data is None else json.dumps(data).encode()
    request = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request) as resp:
            raw = resp.read()
            if not raw:
                return resp.status, None
            if "zip" in (resp.headers.get("Content-Type") or ""):
                return resp.status, {"zip_bytes": len(raw), "raw": raw}
            return resp.status, json.loads(raw.decode())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode()).get("detail", str(e))
        except Exception:  # noqa: BLE001
            detail = str(e)
        return e.code, {"detail": detail}


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, "PASS" if cond else "FAIL", detail))
    print(("PASS" if cond else "FAIL"), name, detail)


def main() -> int:
    st, health = req("GET", "/health")
    check("health", st == 200 and health.get("status") == "ok")

    st, _ = req("POST", "/auth/login", {"email": "x@y.com", "password": "bad"})
    check("login negative", st == 401)

    st, login = req(
        "POST",
        "/auth/login",
        {"email": "demo@example.com", "password": "demo1234"},
    )
    check("login", st == 200 and "access_token" in login, str(login)[:120])
    token = login["access_token"]
    ws = login["workspaces"][0]["id"]

    st, members = req("GET", f"/workspaces/{ws}/members", token=token)
    check("members", st == 200 and len(members) >= 2)

    st, proj = req(
        "POST",
        f"/workspaces/{ws}/projects",
        {"name": "验收工程", "bpm": 128, "key": "Am", "style": "暗波"},
        token=token,
    )
    check("create project", st == 200 and "id" in proj)
    pid = proj["id"]

    st, _ = req("POST", f"/projects/{pid}/lock", token=token)
    check("lock", st == 200)

    st, caps = req("GET", "/ai/capabilities", token=token)
    check("capabilities", st == 200 and len(caps) >= 5)

    st, rts = req("GET", f"/workspaces/{ws}/ai/runtimes", token=token)
    check(
        "runtimes not fake-green",
        st == 200
        and isinstance(rts, list)
        and all(
            (not r.get("healthy"))
            or (r.get("config") or {}).get("endpoint")
            or (r.get("config") or {}).get("music_provider") == "mureka"
            for r in rts
        ),
    )

    st, probe = req("POST", f"/workspaces/{ws}/ai/runtimes/cloud/health", token=token)
    detail = (probe or {}).get("detail")
    code = detail.get("code") if isinstance(detail, dict) else None
    check(
        "probe without endpoint fails",
        st == 503 and code in ("RT_NOT_CONFIGURED", "RT_PROBE_FAILED", None),
    )

    st, job = req(
        "POST",
        "/ai/jobs",
        {
            "capability_id": "audio.generate",
            "project_id": pid,
            "runtime": "cloud",
            "input": {"brief": "test", "seed": "s1"},
        },
        token=token,
    )
    jdetail = (job or {}).get("detail")
    jcode = jdetail.get("code") if isinstance(jdetail, dict) else None
    check(
        "job blocked when unhealthy",
        st == 503 and (jcode == "RT_UNHEALTHY" or "未测通" in str(jdetail)),
    )

    st, assets = req("GET", f"/projects/{pid}/assets", token=token)
    check("assets list", st == 200 and isinstance(assets, list))

    st, _ = req(
        "POST",
        "/ai/jobs",
        {
            "capability_id": "lyrics.generate",
            "project_id": pid,
            "runtime": "nvidia.nim",
            "input": {"brief": ""},
        },
        token=token,
    )
    check("lyrics empty brief", st == 400)

    st, lj = req(
        "POST",
        "/ai/jobs",
        {
            "capability_id": "lyrics.generate",
            "project_id": pid,
            "runtime": "nvidia.nim",
            "input": {"brief": "夜城霓虹"},
        },
        token=token,
    )
    check("lyrics blocked when unhealthy", st == 503)

    # Lyrics accept with local draft (no provider job)
    secs = [
        {"section": "Verse", "text": "霓虹在玻璃上碎成雨"},
        {"section": "Chorus", "text": "跑出城墙 别回头望"},
    ]
    st, _ = req("PUT", f"/projects/{pid}/lyrics", {"sections": secs}, token=token)
    check("lyrics accept", st == 200)

    st, lex = req("GET", f"/workspaces/{ws}/lexicons?kind=rhyme", token=token)
    check("lexicon", st == 200 and len(lex) >= 1)

    st, _ = req("POST", f"/projects/{pid}/variants", {"name": "v2"}, token=token)
    st, vs = req("GET", f"/projects/{pid}/variants", token=token)
    check("variants", st == 200 and len(vs) >= 2)
    a, b = vs[0]["id"], vs[1]["id"]
    # Wave11: non-track picks need no audio asset
    st, merged = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        {
            "a_id": a,
            "b_id": b,
            "picks": [{"key": "Chorus", "source": "b"}, {"key": "Verse", "source": "a"}],
            "name": "merge",
        },
        token=token,
    )
    check("merge", st == 200 and isinstance(merged, dict) and "id" in merged, str(merged)[:120])

    st, empty = req(
        "POST",
        f"/projects/{pid}/variants/merge",
        {"a_id": a, "b_id": b, "picks": [], "name": "bad"},
        token=token,
    )
    detail = (empty or {}).get("detail") if isinstance(empty, dict) else empty
    empty_code = detail.get("code") if isinstance(detail, dict) else ""
    check("merge empty rejects", st == 400 and empty_code == "MERGE_PICKS_EMPTY", str(empty)[:120])

    st, pinfo = req("GET", f"/projects/{pid}", token=token)
    st, sync = req(
        "POST",
        f"/projects/{pid}/sync",
        {"base_revision": pinfo["revision"] - 1, "changes": {"name": "冲突名", "bpm": 130}},
        token=token,
    )
    check("sync conflict", st == 200 and sync.get("status") == "conflict")
    st, _ = req(
        "POST",
        f"/projects/{pid}/sync/resolve",
        {
            "resolutions": [
                {"key": "name", "choice": "cloud", "value": "x"},
                {"key": "bpm", "choice": "local", "value": 130},
            ]
        },
        token=token,
    )
    check("sync resolve", st == 200)

    st, about = req("GET", "/about")
    check(
        "about",
        st == 200
        and bool((about or {}).get("version"))
        and "build" in (about or {}),
        str(about)[:120],
    )

    st, exp = req("POST", f"/projects/{pid}/export", token=token)
    export_ok = False
    if st == 200 and exp and exp.get("raw"):
        with zipfile.ZipFile(io.BytesIO(exp["raw"])) as zf:
            names = set(zf.namelist())
            export_ok = "manifest.json" in names and "README.txt" in names
            if export_ok and "manifest.json" in names:
                man = json.loads(zf.read("manifest.json"))
                # Honest: without assets, audio files should be missing — never fake RIFF tone
                audio_entries = [m for m in man if str(m.get("file", "")).startswith(("master", "stem_"))]
                export_ok = all(m.get("status") == "missing" for m in audio_entries) and "master.mp3" not in names
    check("export honest zip", st == 200 and (exp or {}).get("zip_bytes", 0) > 200 and export_ok)

    st, vlogin = req(
        "POST",
        "/auth/login",
        {"email": "viewer@example.com", "password": "demo1234"},
    )
    vtoken = vlogin["access_token"]
    st, _ = req(
        "POST",
        f"/workspaces/{ws}/projects",
        {"name": "nope"},
        token=vtoken,
    )
    check("viewer denied create", st == 403)

    failed = [r for r in results if r[1] == "FAIL"]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
