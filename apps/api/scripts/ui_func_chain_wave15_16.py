#!/usr/bin/env python3
"""UI 全链路 Wave15+16：/create 流水线 + CreateStudio 六态。

前置：API :18082 · Web :3082（VITE_API_BASE→18082）
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-11-wave15-16-ui"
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
        page.set_default_timeout(40000)

        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("login", ok="/projects" in page.url, detail=page.url)

        open_btn = page.get_by_role("button", name="打开").first
        if open_btn.count():
            open_btn.click()
            page.wait_for_timeout(500)

        page.goto(f"{WEB}/create", wait_until="networkidle")
        page.wait_for_timeout(600)
        add("create route", ok="/create" in page.url, detail=page.url)
        add("pipe heading", ok=page.get_by_text("完整创作").count() > 0, detail="")
        page.screenshot(path=str(SHOT / "01-pipe.png"))

        for label in ("命题", "调·BPM·律动", "约束生成", "编曲分层", "词曲对齐", "人声"):
            btn = page.get_by_role("button", name=label)
            add(f"tab {label}", ok=btn.count() > 0, detail="")
            if btn.count():
                btn.first.click()
                page.wait_for_timeout(250)

        page.get_by_role("button", name="人声").first.click()
        page.wait_for_timeout(300)
        add("vocal copy", ok=page.get_by_text("AI 模拟人声").count() > 0, detail="")
        page.screenshot(path=str(SHOT / "02-vocal.png"))

        page.get_by_role("button", name="命题").first.click()
        page.wait_for_timeout(200)
        add("title heading", ok=page.get_by_text("AI 命题").count() > 0, detail="")
        page.screenshot(path=str(SHOT / "03-title.png"))

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["ok"]]
    print("SUMMARY", f"{len(rows) - len(failed)}/{len(rows)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
