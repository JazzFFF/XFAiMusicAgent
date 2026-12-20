#!/usr/bin/env python3
"""Wave2 contract checks: MP3 transcode · MusicGen local probe · export honesty."""

from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.audio_wav import make_tone_wav  # noqa: E402
from app.services.transcode import TranscodeError, ffmpeg_available, wav_bytes_to_mp3  # noqa: E402

API = os.environ.get("API_BASE", "http://127.0.0.1:18082")
results: list[tuple[str, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    status = "PASS" if ok else "FAIL"
    results.append((name, status, detail))
    print(f"[{status}] {name}" + (f" · {detail}" if detail else ""))


def req(method: str, path: str, body=None, token: str | None = None, raw=False):
    import urllib.error
    import urllib.request

    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            raw_bytes = resp.read()
            if raw:
                return resp.status, {"raw": raw_bytes, "zip_bytes": len(raw_bytes)}
            if not raw_bytes:
                return resp.status, {}
            return resp.status, json.loads(raw_bytes.decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_b = e.read()
        try:
            return e.code, json.loads(body_b.decode("utf-8"))
        except Exception:  # noqa: BLE001
            return e.code, {"detail": body_b.decode("utf-8", errors="replace")[:300]}


def main() -> int:
    check("ffmpeg available", ffmpeg_available(), "need system ffmpeg for CAP-EXPORT-08")
    wav = make_tone_wav(seconds=0.4, freq=220)
    try:
        mp3 = wav_bytes_to_mp3(wav)
        check(
            "mp3 not RIFF",
            mp3[:3] != b"RIFF" and (mp3[:3] == b"ID3" or mp3[0] == 0xFF),
            f"len={len(mp3)} head={mp3[:4]!r}",
        )
    except TranscodeError as e:
        check("mp3 transcode", False, f"{e.code}: {e.message}")

    # MusicGen local probe (optional live)
    from app.adapter.providers import musicgen_local as mg

    probe = mg.probe({"endpoint": os.environ.get("MUSICGEN_LOCAL_URL", "http://127.0.0.1:8090")})
    check(
        "musicgen probe (informational)",
        True,
        f"ok={probe.get('ok')} code={probe.get('code')} msg={probe.get('message')}",
    )

    st, login = req("POST", "/auth/login", {"email": "demo@example.com", "password": "demo1234"})
    if st != 200:
        check("login", False, str(login))
        return 1
    token = login["access_token"]
    check("login", True)
    ws = (login.get("workspaces") or [{}])[0].get("id")
    check("workspace", bool(ws), str(ws))

    st, proj = req("POST", f"/workspaces/{ws}/projects", {"name": "wave2-contract"}, token=token)
    pid = (proj or {}).get("id")
    check("create project", st in (200, 201) and bool(pid), str(proj)[:120])
    req("POST", f"/projects/{pid}/lock", token=token)
    # Export without assets: mp3 must NOT appear as ready file in zip
    st, exp = req("POST", f"/projects/{pid}/export", token=token, raw=True)
    if st == 200 and exp.get("raw"):
        with zipfile.ZipFile(io.BytesIO(exp["raw"])) as zf:
            names = set(zf.namelist())
            man = json.loads(zf.read("manifest.json"))
            mp3_m = next((m for m in man if m.get("file") == "master.mp3"), None)
            check(
                "export no fake mp3 bytes",
                "master.mp3" not in names
                and mp3_m is not None
                and mp3_m.get("status") == "missing",
                str(mp3_m),
            )
    else:
        check("export zip", False, str(exp)[:200])

    # Seed asset via upsert path through internal service if API has no upload —
    # use musicgen fixture job when server up, else skip PRODUCT local gen.
    fixture_on = os.environ.get("XF_MUSICGEN_FIXTURE") == "1" or probe.get("ok")
    if probe.get("ok"):
        st, _ = req(
            "PUT",
            f"/workspaces/{ws}/ai/runtimes/local",
            {
                "config": {
                    "endpoint": "http://127.0.0.1:8090",
                    "music_provider": "musicgen_local",
                    "model": "musicgen-small",
                }
            },
            token=token,
        )
        st, health = req("POST", f"/workspaces/{ws}/ai/runtimes/local/health", token=token)
        health_ok = st == 200 and (health.get("ok") is True or "latency_ms" in health)
        if st == 503 and isinstance(health.get("detail"), dict):
            health = health["detail"]
        check("local runtime health", health_ok, str(health)[:160])
        if health_ok:
            st, job = req(
                "POST",
                "/ai/jobs",
                {
                    "capability_id": "audio.generate",
                    "project_id": pid,
                    "runtime": "local",
                    "input": {"brief": "darkwave night city pulse", "instrumental": True, "duration_sec": 3},
                },
                token=token,
            )
            check("local gen job accepted", st in (200, 201) and job.get("job_id"), str(job)[:160])
            import time

            jid = job.get("job_id")
            final = None
            for _ in range(90):
                time.sleep(0.5)
                st, final = req("GET", f"/ai/jobs/{jid}", token=token)
                if final and final.get("status") in ("succeeded", "failed", "cancelled"):
                    break
            src = (final or {}).get("result", {}).get("source") or (final or {}).get("snapshot", {}).get("source")
            ok = final and final.get("status") == "succeeded"
            check(
                "local gen job result",
                bool(ok),
                f"status={final and final.get('status')} source={src} err={final and final.get('error_code')}",
            )
            if ok and src and str(src).endswith("fixture"):
                check(
                    "CAP-GEN-10 PRODUCT note",
                    True,
                    "fixture 链路 PASS · 真 MusicGen 未跑 → PRODUCT PARTIAL",
                )
            elif ok:
                check("CAP-GEN-10 PRODUCT", True, f"source={src}")

            st, prev = req("GET", f"/projects/{pid}/export/preview", token=token)
            mp3_m = next((m for m in (prev.get("manifest") or []) if m.get("file") == "master.mp3"), None)
            check(
                "export preview mp3 after asset",
                mp3_m is not None,
                str(mp3_m),
            )
            if mp3_m and mp3_m.get("status") == "ready":
                st, exp2 = req("POST", f"/projects/{pid}/export", token=token, raw=True)
                with zipfile.ZipFile(io.BytesIO(exp2["raw"])) as zf:
                    data = zf.read("master.mp3")
                    check(
                        "exported mp3 real",
                        data[:3] != b"RIFF" and (data[:3] == b"ID3" or data[0] == 0xFF),
                        f"len={len(data)}",
                    )
    else:
        check(
            "local gen skipped",
            True,
            "MusicGen server 未就绪 — 起 scripts/musicgen_local_server.py（可 XF_MUSICGEN_FIXTURE=1）",
        )

    failed = [r for r in results if r[1] == "FAIL"]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
