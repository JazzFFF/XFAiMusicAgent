"""UI 全链路：乐理曲式采纳 → 制作台同步（Wave6）。

前置：API :18082 · Web :3082 · VITE_API_BASE=18082
  python scripts/ui_func_chain_theory.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-theory-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    def add(name: str, *, ok: bool, detail: str = ""):
        rows.append({"name": name, "ok": ok, "detail": detail[:400]})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(30000)

        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.locator("input").nth(0).wait_for(state="visible")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        page.get_by_role("button", name="打开").first.click()
        page.wait_for_timeout(1000)

        page.goto(f"{WEB}/suggest", wait_until="networkidle")
        page.wait_for_timeout(600)
        body = page.inner_text("body")
        add("打开乐理页", ok="乐理" in body and "未选择工程" not in body, detail=body[:100].replace("\n", " "))

        page.get_by_role("button", name="填入示范").first.click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="采纳").first.click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        add("采纳曲式", ok="已采纳曲式" in body or "直接覆盖" in body, detail=body[:120].replace("\n", " "))
        page.screenshot(path=str(SHOT / "01-form-accept.png"))

        page.get_by_role("button", name="填入示范").nth(1).click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="采纳").nth(1).click()
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        add("采纳和弦", ok="harmony" in body.lower() or "已采纳和弦" in body, detail=body[:120].replace("\n", " "))

        page.goto(f"{WEB}/studio", wait_until="networkidle")
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add("制作台见曲式", ok="Intro" in body and "Chorus" in body, detail=body[:140].replace("\n", " "))
        page.screenshot(path=str(SHOT / "02-studio-form.png"))

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(json.dumps({"rows": rows, "failed": len(failed)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
