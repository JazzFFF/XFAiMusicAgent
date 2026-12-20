"""UI 全链路：词库新建→搜→插入 brief→歌词含词（Wave7）。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_lexicon.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-lexicon-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    uniq = f"W7词-{int(time.time()) % 100000}"

    def add(name: str, *, ok: bool, detail: str = ""):
        rows.append({"name": name, "ok": ok, "detail": detail[:400]})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(30000)

        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.locator("input").nth(0).wait_for(state="visible", timeout=20000)
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        open_btn = page.get_by_role("button", name="打开").first
        open_btn.wait_for(state="visible", timeout=15000)
        open_btn.click()
        page.wait_for_timeout(1000)

        page.goto(f"{WEB}/lexicon", wait_until="networkidle")
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        add("打开词库页", ok="词库" in body, detail=body[:100].replace("\n", " "))
        page.screenshot(path=str(SHOT / "01-lexicon.png"))

        page.locator('[data-testid="lexicon-create-term"]').fill(uniq)
        page.locator('[data-testid="lexicon-create-body"]').fill("ui-chain")
        page.locator('[data-testid="lexicon-create-submit"]').click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        add("新建词条", ok=uniq in body or "已新增" in body, detail=body[:140].replace("\n", " "))

        page.locator('[data-testid="lexicon-q"]').fill(uniq)
        page.locator('[data-testid="lexicon-search"]').click()
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        add("搜索命中", ok=uniq in body, detail=body[:120].replace("\n", " "))
        page.screenshot(path=str(SHOT / "02-search.png"))

        # check first matching checkbox
        checks = page.locator('input[type="checkbox"][data-testid^="lexicon-check-"]')
        if checks.count() > 0:
            checks.first.check()
        page.locator('[data-testid="lexicon-apply-brief"]').click()
        page.wait_for_url("**/lyrics**", timeout=15000)
        page.wait_for_timeout(800)
        brief = page.locator('[data-testid="lyrics-brief"]').input_value()
        add("插入 brief", ok=uniq in brief, detail=brief[:160])
        page.screenshot(path=str(SHOT / "03-lyrics-brief.png"))

        page.goto(f"{WEB}/lexicon", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.locator('[data-testid="lexicon-expand-run"]').click()
        page.wait_for_timeout(2500)
        body = page.inner_text("body")
        add(
            "扩写诚实失败",
            ok="LEXICON_RUNTIME_DISABLED" in body or "禁止范文" in body or "未配置" in body,
            detail=body[:180].replace("\n", " "),
        )
        page.screenshot(path=str(SHOT / "04-expand-disabled.png"))

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(json.dumps({"rows": rows, "failed": len(failed)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
