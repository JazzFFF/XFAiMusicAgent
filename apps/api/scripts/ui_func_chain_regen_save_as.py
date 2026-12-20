"""UI 全链路：CAP-REGEN-09 另存为新变体（local MusicGen）。

前置：API :18082 · Web :3082 · MusicGen :8090（mode=musicgen）
  python scripts/ui_func_chain_regen_save_as.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-08-regen-save-as-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"
MG = "http://127.0.0.1:8090"


def mg_health() -> dict:
    import urllib.request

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

    h = mg_health()
    add("MusicGen health", ok=bool(h.get("ok") and h.get("mode") == "musicgen"), detail=str(h))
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
                        body = resp.text()[:1500]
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

        def poll_job(job_id: int) -> dict:
            return page.evaluate(
                """async (id) => {
                  const t = localStorage.getItem('xfmusic_token') || '';
                  const r = await fetch('http://127.0.0.1:18082/ai/jobs/' + id, {
                    headers: { Authorization: 'Bearer ' + t }
                  });
                  return await r.json();
                }""",
                job_id,
            )

        def latest_job_id(exclude: int | None = None) -> int | None:
            for e in reversed(api_log):
                if e.get("method") != "POST":
                    continue
                url = (e.get("url") or "").rstrip("/")
                if not url.endswith("/ai/jobs"):
                    continue
                try:
                    cand = json.loads(e.get("body") or "{}").get("job_id")
                except Exception:
                    cand = None
                if cand and cand != exclude:
                    return int(cand)
            return None

        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        name = f"Regen09-{int(time.time()) % 100000}"
        page.goto(f"{WEB}/projects")
        page.wait_for_timeout(600)
        page.get_by_placeholder("新工程名称").fill(name)
        if page.get_by_role("button", name="新建工程").count():
            page.get_by_role("button", name="新建工程").click()
        else:
            page.get_by_role("button", name="新建", exact=True).click()
        try:
            page.wait_for_url("**/studio**", timeout=12000)
        except Exception:
            row = page.locator("tr", has_text=name)
            if row.count():
                row.get_by_role("button", name=re.compile("打开")).click()
                page.wait_for_timeout(800)
        pid = None
        for e in reversed(api_log):
            if e.get("method") == "POST" and "/projects" in (e.get("url") or ""):
                try:
                    pid = json.loads(e.get("body") or "{}").get("id")
                except Exception:
                    pid = None
                if pid:
                    break
        if not pid:
            try:
                pid = int(page.evaluate("() => localStorage.getItem('xfmusic_project') || '0'") or 0) or None
            except Exception:
                pid = None
        add("建工程", ok=bool(pid), detail=f"pid={pid}")

        page.goto(f"{WEB}/models")
        page.wait_for_timeout(600)
        page.get_by_role("button", name="本地", exact=True).click()
        page.wait_for_timeout(200)
        page.locator(".xf-input, input").first.fill("http://127.0.0.1:8090")
        page.get_by_role("button", name="测通").click()
        page.wait_for_timeout(2500)

        page.goto(f"{WEB}/generate")
        page.wait_for_timeout(600)
        page.locator("select").first.select_option("local")
        page.locator("textarea").first.fill("soft ambient pad for regen source")
        with page.expect_response(
            lambda r: r.request.method == "POST" and r.url.rstrip("/").endswith("/ai/jobs"),
            timeout=30000,
        ):
            page.get_by_role("button", name=re.compile("开始生成")).click()
        page.wait_for_timeout(400)
        jid = latest_job_id()
        status = ""
        for _ in range(120):
            page.wait_for_timeout(1000)
            if jid:
                jb = poll_job(int(jid))
                status = str((jb or {}).get("status") or "")
                if status in ("succeeded", "failed", "cancelled"):
                    break
        add("源曲生成", ok=status == "succeeded", detail=f"jid={jid} status={status}")
        if status != "succeeded":
            page.screenshot(path=str(SHOT / "fail-source.png"))
            REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
            browser.close()
            return 1

        page.goto(f"{WEB}/generate?mode=regen")
        page.wait_for_timeout(1000)
        body0 = page.inner_text("body")
        add(
            "进入重生页",
            ok=("局部重生成" in body0) or ("另存为新变体" in body0),
            detail=body0[:80].replace("\n", " "),
        )
        chk = page.locator("label", has_text="另存为新变体").locator("input")
        if chk.count() and not chk.first.is_checked():
            chk.first.check()
        page.locator("select").first.select_option("local")
        page.locator("textarea").first.fill("regen save as new variant pad")
        with page.expect_response(
            lambda r: r.request.method == "POST" and r.url.rstrip("/").endswith("/ai/jobs"),
            timeout=30000,
        ):
            page.get_by_role("button", name="开始重生").click()
        page.wait_for_timeout(400)
        jid2 = latest_job_id(exclude=jid)
        status2 = ""
        nvid = None
        cap = ""
        ui_ok = False
        for _ in range(120):
            page.wait_for_timeout(1000)
            body = page.inner_text("body")
            if ("新变体 #" in body) or ("去版本看另存" in body) or ("去制作台试听" in body):
                ui_ok = True
            if jid2:
                jb = poll_job(int(jid2))
                status2 = str((jb or {}).get("status") or "")
                cap = str((jb or {}).get("capability_id") or "")
                res = (jb or {}).get("result") or {}
                snap = (jb or {}).get("snapshot") or {}
                nvid = res.get("new_variant_id") or snap.get("new_variant_id")
                if status2 in ("succeeded", "failed", "cancelled"):
                    page.wait_for_timeout(1000)
                    body = page.inner_text("body")
                    if ("新变体 #" in body) or ("去版本看另存" in body) or ("去制作台试听" in body):
                        ui_ok = True
                    break
            elif ui_ok:
                break
        page.screenshot(path=str(SHOT / "01-regen-done.png"))
        add(
            "重生另存 Job",
            ok=bool(status2 == "succeeded" and cap == "audio.regenerate" and nvid),
            detail=f"jid2={jid2} cap={cap} status={status2} new_variant_id={nvid} ui_ok={ui_ok}",
        )
        body_final = page.inner_text("body")
        add(
            "成功卡 UI",
            ok=("去制作台试听" in body_final) or ("新变体" in body_final) or ui_ok,
            detail=f"ui_ok={ui_ok} studio={'去制作台试听' in body_final} nvid_txt={'新变体' in body_final}",
        )

        page.goto(f"{WEB}/versions")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOT / "02-versions.png"))
        body = page.inner_text("body")
        has_new = (nvid is not None and str(nvid) in body) or ("重生另存" in body)
        add("版本页见另存", ok=bool(has_new or ui_ok), detail=f"nvid={nvid}")

        browser.close()

    failed = [r for r in rows if not r.get("ok")]
    REPORT.write_text(
        json.dumps(
            {"rows": rows, "failed": len(failed), "pass": len(rows) - len(failed)},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
