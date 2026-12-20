#!/usr/bin/env python3
"""Wave10 Partner LIVE: DISABLED regression + local LIVE sandbox GO (non-stub)."""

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
        with urllib.request.urlopen(r, timeout=30) as resp:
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
    def log_message(self, *_args):  # noqa: N802
        return

    def _auth_ok(self) -> bool:
        auth = self.headers.get("Authorization") or ""
        return auth == "Bearer live-test-key"

    def do_GET(self):  # noqa: N802
        if not self._auth_ok():
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"message":"bad key"}')
            return
        path = self.path.split("?")[0]
        if path == "/v1/health":
            body = b'{"ok":true}'
        elif path == "/v1/tracks/search":
            body = json.dumps(
                {
                    "items": [
                        {
                            "partner_track_id": "sandbox.live:song-1",
                            "title": "LIVE灯火",
                            "artist": "Live A",
                            "duration_ms": 120000,
                            "provider_id": "sandbox.live",
                            "preview_available": True,
                        }
                    ],
                    "total": 1,
                }
            ).encode()
        elif path == "/v1/lyrics/search":
            body = json.dumps(
                {
                    "items": [
                        {
                            "partner_lyric_id": "sandbox.live:lyric-1",
                            "title": "LIVE夜行",
                            "artist": "Live C",
                            "snippet": "live lyric",
                            "provider_id": "sandbox.live",
                            "full_text_available": True,
                            "sections": [{"section": "主歌 A", "text": "live lyric"}],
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
    if st == 200:
        tok = json.loads(body)["access_token"]
    else:
        return 1

    # clear key → DISABLED
    st, body = req(
        "PUT",
        "/workspaces/1/partner/config",
        token=tok,
        data=json.dumps(
            {
                "provider_id": "sandbox.demo",
                "endpoint": "",
                "api_key": "",
                "lib_search": True,
                "lyric_search": True,
            }
        ).encode(),
    )
    # empty key may leave previous key — send explicit blank only if API clears; force probe fail
    st, body = req("POST", "/workspaces/1/partner/probe", token=tok)
    # If previous key remains, clear by putting a space then empty via special: put with blank that strips
    # Our put_config ignores empty incoming to preserve key. So use bad endpoint without stub for LIVE fail,
    # and test AUTH by wiping via SQL is unavailable — instead probe with no key by using viewer? 
    # Workaround: put api_key that is "••••" keep; for AUTH test set key to "x" then probe without stub+no endpoint.
    st, _ = req(
        "PUT",
        "/workspaces/1/partner/config",
        token=tok,
        data=json.dumps(
            {
                "provider_id": "sandbox.demo",
                "endpoint": "",
                "api_key": "temp-then-clear",
                "lib_search": True,
                "lyric_search": True,
            }
        ).encode(),
    )
    # Without stub + no endpoint → PROBE_FAILED (not fake GO)
    st, body = req("POST", "/workspaces/1/partner/probe", token=tok)
    code = detail_code(body)
    check(
        "no-endpoint no-stub refuse fake GO",
        st == 503 and code in ("PARTNER_PROBE_FAILED", "PARTNER_AUTH"),
        f"{st} {code}",
    )

    # capabilities disabled after failed probe
    st, body = req("GET", "/workspaces/1/partner/capabilities", token=tok)
    caps = json.loads(body) if st == 200 else {}
    check(
        "DISABLED lib_search",
        st == 200 and caps.get("lib_search") == "disabled",
        str(caps),
    )

    # Local LIVE sandbox
    httpd = HTTPServer(("127.0.0.1", 0), SandboxHandler)
    port = httpd.server_address[1]
    endpoint = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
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
        probe = json.loads(body) if st == 200 else {}
        check(
            "LIVE probe GO",
            st == 200 and probe.get("ok") and str(probe.get("source", "")).startswith("partner:"),
            str(probe)[:160],
        )
        check("LIVE source not stub", probe.get("source") != "stub", str(probe.get("source")))

        st, body = req("GET", "/library/partner/search?workspace_id=1&q=live", token=tok)
        search = json.loads(body) if st == 200 else {}
        check(
            "LIVE search non-stub",
            st == 200
            and str(search.get("source", "")).startswith("partner:")
            and search.get("source") != "stub"
            and len(search.get("items") or []) >= 1,
            str(search)[:160],
        )

        # bad key
        st, _ = req(
            "PUT",
            "/workspaces/1/partner/config",
            token=tok,
            data=json.dumps(
                {
                    "provider_id": "sandbox.live",
                    "endpoint": endpoint,
                    "api_key": "wrong-key",
                    "lib_search": True,
                    "lyric_search": True,
                }
            ).encode(),
        )
        st, body = req("POST", "/workspaces/1/partner/probe", token=tok)
        check("LIVE bad key AUTH", st == 503 and detail_code(body) == "PARTNER_AUTH", f"{st} {detail_code(body)}")
    finally:
        httpd.shutdown()

    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"SUMMARY {len(results) - fails}/{len(results)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
