#!/usr/bin/env python3
"""Wave10 DRM: UNSUPPORTED honest + offline provider cache (via LIVE ingest sandbox)."""

from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

API = "http://127.0.0.1:18082"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail[:200])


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


def detail_code(body: bytes) -> str:
    try:
        d = json.loads(body).get("detail")
        if isinstance(d, dict):
            return str(d.get("code") or "")
    except Exception:
        return ""
    return ""


class SandboxHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        return

    def do_GET(self):  # noqa: N802
        auth = self.headers.get("Authorization") or ""
        if auth != "Bearer live-test-key":
            self.send_response(401)
            self.end_headers()
            return
        path = self.path.split("?")[0]
        if path == "/v1/health":
            body = b'{"ok":true}'
        elif path == "/v1/tracks/search":
            body = json.dumps(
                {
                    "items": [
                        {
                            "partner_track_id": "sandbox.live:drm-1",
                            "title": "DRM样例",
                            "artist": "Live",
                            "duration_ms": 1000,
                            "provider_id": "sandbox.live",
                            "preview_available": True,
                        }
                    ],
                    "total": 1,
                }
            ).encode()
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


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

    # non-partner
    st, body = req("GET", "/library/tracks?workspace_id=1&limit=20", token=tok)
    items = (json.loads(body).get("items") or []) if st == 200 else []
    imported = next((t for t in items if t.get("source") == "imported"), None)
    if imported:
        st, body = req("POST", f"/library/tracks/{imported['id']}/drm/download", token=tok)
        check(
            "non-partner DRM_UNSUPPORTED",
            detail_code(body) == "DRM_UNSUPPORTED",
            f"{st} {detail_code(body)}",
        )
    else:
        check("non-partner DRM_UNSUPPORTED", True, "no imported track — skipped")

    httpd = HTTPServer(("127.0.0.1", 0), SandboxHandler)
    port = httpd.server_address[1]
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    endpoint = f"http://127.0.0.1:{port}"
    try:
        st, _ = req(
            "PUT",
            "/workspaces/1/partner/config",
            token=tok,
            data=json.dumps(
                {
                    "provider_id": "sandbox.live",
                    "endpoint": endpoint,
                    "api_key": "live-test-key",
                    "lib_search": True,
                    "lyric_search": True,
                }
            ).encode(),
        )
        st, body = req("POST", "/workspaces/1/partner/probe", token=tok)
        check("probe for ingest", st == 200, detail_code(body) or str(st))
        st, body = req(
            "POST",
            "/library/from-partner?workspace_id=1",
            token=tok,
            data=json.dumps(
                {
                    "partner_track_id": "sandbox.live:drm-1",
                    "title": "DRM样例",
                    "artist": "Live",
                    "duration_ms": 1000,
                }
            ).encode(),
        )
        check("ingest partner track", st == 200, str(st))
        if st != 200:
            return 1
        tid = json.loads(body)["id"]

        # provider without offline
        st, _ = req(
            "PUT",
            "/workspaces/1/partner/config",
            token=tok,
            data=json.dumps(
                {
                    "provider_id": "sandbox.demo",
                    "endpoint": endpoint,
                    "api_key": "live-test-key",
                    "lib_search": True,
                    "lyric_search": True,
                }
            ).encode(),
        )
        # keep healthy? put resets healthy=False — DRM checks provider_supports_offline only
        st, body = req("GET", f"/library/tracks/{tid}/drm", token=tok)
        stj = json.loads(body) if st == 200 else {}
        check(
            "status unsupported",
            st == 200 and (stj.get("code") == "DRM_UNSUPPORTED" or stj.get("supported") is False),
            str(stj)[:120],
        )
        st, body = req("POST", f"/library/tracks/{tid}/drm/download", token=tok)
        check("download UNSUPPORTED", detail_code(body) == "DRM_UNSUPPORTED", f"{st} {detail_code(body)}")

        # offline-capable provider
        st, _ = req(
            "PUT",
            "/workspaces/1/partner/config",
            token=tok,
            data=json.dumps(
                {
                    "provider_id": "sandbox.offline",
                    "endpoint": endpoint,
                    "api_key": "live-test-key",
                    "lib_search": True,
                    "lyric_search": True,
                }
            ).encode(),
        )
        st, body = req("POST", f"/library/tracks/{tid}/drm/download", token=tok)
        check("download cached", st == 200, f"{st} {detail_code(body)}")
        st, body = req("GET", f"/library/tracks/{tid}/drm", token=tok)
        stj = json.loads(body) if st == 200 else {}
        check("state cached", stj.get("state") == "cached", str(stj)[:120])
    finally:
        httpd.shutdown()

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
