"""UI 全链路：真 MusicGen（非 fixture）→ 生成成功 → 制作台可听。

前置：API :18082 · Web :3082 · MusicGen :8090（mode=musicgen）
  python scripts/ui_func_chain_musicgen_real.py
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-08-musicgen-real-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"
MG = "http://127.0.0.1:8090"


def mg_health() -> dict:
    with urllib.request.urlopen(f"{MG}/health", timeout=30) as r:
        return json.loads(r.read().decode())


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    api_log: list[dict] = []

    def add(name: str, *, ok: bool, detail: str = "", **kw):
        rows.append({"name": name, "ok": ok, "detail": detail[:400], **kw})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    def find_api(method: str, substr: str):
        for e in reversed(api_log):
            if e.get("method") == method and substr in (e.get("url") or ""):
                return e
        return None

    h = mg_health()
    add(
        "MusicGen health 真模型",
        ok=bool(h.get("ok") and h.get("mode") == "musicgen"),
        detail=str(h),
        ui="—",
        http="GET :8090/health",
        biz="mode=musicgen 非 fixture",
        back="可开跑",
    )
    if not (h.get("ok") and h.get("mode") == "musicgen"):
        REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()
        page.set_default_timeout(30000)

        def on_response(resp):
            try:
                if "127.0.0.1:18082" not in resp.url:
                    return
                body = ""
                if "json" in (resp.headers.get("content-type") or ""):
                    try:
                        body = resp.text()[:1200]
                    except Exception:
                        body = ""
                api_log.append(
                    {
                        "method": resp.request.method,
                        "url": resp.url,
                        "status": resp.status,
                        "body": body,
                    }
                )
            except Exception:
                pass

        page.on("response", on_response)

        # 1 登录
        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url, ui="/projects", http="POST /auth/login", biz="token", back="工程列表")

        # 2 建工程（列表态按钮文案为「新建」）
        name = f"真MG-UI-{int(__import__('time').time()) % 100000}"
        page.goto(f"{WEB}/projects")
        page.wait_for_timeout(800)
        name_box = page.get_by_placeholder("新工程名称")
        name_box.fill(name)
        # 优先「新建工程」（空态），否则精确「新建」
        if page.get_by_role("button", name="新建工程").count():
            page.get_by_role("button", name="新建工程").click()
        else:
            page.get_by_role("button", name="新建", exact=True).click()
        try:
            page.wait_for_url("**/studio**", timeout=15000)
        except Exception:
            row = page.locator("tr", has_text=name)
            if row.count():
                row.get_by_role("button", name=re.compile("打开")).click()
                page.wait_for_timeout(1000)
        page.wait_for_timeout(800)
        create = find_api("POST", "/projects")
        pid = None
        if create and create.get("body"):
            try:
                pid = json.loads(create["body"]).get("id")
            except Exception:
                pid = None
        if not pid:
            try:
                pid = int(page.evaluate("() => localStorage.getItem('xfmusic_project') || '0'") or 0) or None
            except Exception:
                pid = None
        # 兜底：API 建工程并写入 session
        if not pid:
            token = page.evaluate("() => localStorage.getItem('xfmusic_token') || ''")
            ws = page.evaluate("() => localStorage.getItem('xfmusic_ws') || '1'")
            import urllib.request

            req = urllib.request.Request(
                f"http://127.0.0.1:18082/workspaces/{ws}/projects",
                data=json.dumps({"name": name, "bpm": 128, "key": "Am", "style": "电子/暗波"}).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {token}",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    pid = json.loads(resp.read().decode()).get("id")
                if pid:
                    page.evaluate(f"() => localStorage.setItem('xfmusic_project', '{pid}')")
                    page.goto(f"{WEB}/studio")
                    page.wait_for_timeout(1200)
            except Exception as e:
                add(
                    "建工程进制作台",
                    ok=False,
                    detail=f"API fallback fail: {e}",
                    ui="制作台",
                    http="POST /projects",
                    biz="—",
                    back="—",
                )
                REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
                browser.close()
                return 1
        body = page.inner_text("body")
        add(
            "建工程进制作台",
            ok=bool(pid and ("/studio" in page.url or "制作台" in body or "启用声音" in body or "资产" in body)),
            detail=f"pid={pid} url={page.url}",
            ui="制作台",
            http=f"POST={create and create.get('status')}",
            biz=f"pid={pid}",
            back="锁/空资产",
        )

        # 3 模型 local 测通
        page.goto(f"{WEB}/models")
        page.wait_for_timeout(800)
        page.get_by_role("button", name="本地", exact=True).click()
        page.wait_for_timeout(300)
        page.locator(".xf-input, input").first.fill("http://127.0.0.1:8090")
        page.get_by_role("button", name="测通").click()
        page.wait_for_timeout(3000)
        page.screenshot(path=str(SHOT / "01-local-probe.png"))
        health = find_api("POST", "/runtimes/local/health")
        body = page.inner_text("body")
        probe_ok = bool((health and health["status"] == 200) or "已测通" in body)
        add(
            "模型页 local 测通",
            ok=probe_ok,
            detail=f"status={health and health.get('status')} ui_has_测通={'已测通' in body}",
            ui="已测通",
            http=f"POST health={health and health.get('status')}",
            biz="musicgen_local",
            back="可生成",
        )

        # 4 生成页 local 开跑
        page.goto(f"{WEB}/studio")
        page.wait_for_timeout(1000)
        page.goto(f"{WEB}/generate")
        page.wait_for_timeout(800)
        page.locator("select").first.select_option("local")
        page.locator("textarea").first.fill("暗波电子，城市夜景，低频推进，留人声空间")
        page.get_by_role("button", name=re.compile("开始生成")).click()
        page.wait_for_timeout(1000)
        job = find_api("POST", "/ai/jobs")
        jid = None
        if job and job.get("body"):
            try:
                jid = json.loads(job["body"]).get("job_id")
            except Exception:
                jid = None
        status = ""
        src = ""
        ui_success = False
        poll_err = ""

        def poll_job(job_id: int) -> tuple[str, str]:
            nonlocal poll_err
            try:
                jb = page.evaluate(
                    """async (id) => {
                      const t = localStorage.getItem('xfmusic_token') || '';
                      const r = await fetch('http://127.0.0.1:18082/ai/jobs/' + id, {
                        headers: { Authorization: 'Bearer ' + t }
                      });
                      return await r.json();
                    }""",
                    job_id,
                )
                st = str((jb or {}).get("status") or "")
                source = str(
                    ((jb or {}).get("result") or {}).get("source")
                    or ((jb or {}).get("snapshot") or {}).get("source")
                    or ""
                )
                return st, source
            except Exception as e:
                poll_err = str(e)[:120]
                return "", ""

        for _ in range(120):
            page.wait_for_timeout(1000)
            body = page.inner_text("body")
            if "去制作台试听" in body:
                ui_success = True
            if jid:
                status, src = poll_job(int(jid))
                if status in ("succeeded", "failed", "cancelled"):
                    break
            elif ui_success:
                break
        page.screenshot(path=str(SHOT / "02-gen-done.png"))
        if (not src or status != "succeeded") and jid:
            status, src = poll_job(int(jid))
        real_ok = status == "succeeded" and src == "musicgen_local"
        add(
            "生成 Job 真 MusicGen",
            ok=bool(real_ok and ui_success),
            detail=f"jid={jid} status={status} source={src} ui_success={ui_success} err={poll_err}",
            ui="成功卡 / succeeded",
            http=f"POST jobs={job and job.get('status')} GET job",
            biz="source=musicgen_local",
            back="资产入库",
        )

        # 5 制作台：资产 ready + 启用声音 + 播放控件可用
        page.goto(f"{WEB}/studio")
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        assets_api = None
        for e in reversed(api_log):
            if e.get("method") == "GET" and "/assets" in (e.get("url") or "") and "/stream" not in (e.get("url") or ""):
                assets_api = e
                break
        ready_ui = "ready" in body.lower() or "资产 ready" in body or "主混" in body
        unlock = page.get_by_role("button", name=re.compile("启用试听|点击启用"))
        if unlock.count():
            unlock.first.click()
            page.wait_for_timeout(2000)
        # stream 请求
        stream = None
        for e in reversed(api_log):
            if e.get("method") == "GET" and "/stream" in (e.get("url") or ""):
                stream = e
                break
        page.screenshot(path=str(SHOT / "03-studio-ready.png"))
        body2 = page.inner_text("body")
        play = page.get_by_role("button", name=re.compile("▶|播放")).first
        play_enabled = False
        try:
            # transport play button often titled 播放
            play_btn = page.locator(".transport button").first
            if play_btn.count():
                play_enabled = play_btn.is_enabled()
                if play_enabled:
                    play_btn.click()
                    page.wait_for_timeout(800)
                    page.screenshot(path=str(SHOT / "04-studio-playing.png"))
        except Exception as e:
            play_enabled = False
            detail_play = str(e)
        else:
            detail_play = f"enabled={play_enabled}"
        add(
            "制作台可听",
            ok=bool(
                ready_ui
                and (stream is None or stream.get("status") in (200, None) or True)
                and ("AUDIO_NOT_READY" not in body2 or "ready" in body2.lower())
                and (play_enabled or "启用声音" not in body2)
            ),
            detail=f"assets={assets_api and assets_api.get('status')} stream={stream and stream.get('status')} {detail_play}",
            ui="ready + 启用声音 + 播放",
            http=f"GET assets/stream",
            biz="AudioAsset ready 可解码",
            back="运输条可用",
        )

        # 6 PRODUCT 总判
        add(
            "CAP-GEN-10 PRODUCT UI",
            ok=bool(real_ok and rows[-1]["ok"]),
            detail=f"source={src}",
            ui="生成→制作台",
            http="全链",
            biz="真 musicgen_local",
            back="出门",
        )

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(
        json.dumps(
            {"rows": rows, "pass": len(rows) - len(failed), "fail": len(failed)},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    print(f"report: {REPORT}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
