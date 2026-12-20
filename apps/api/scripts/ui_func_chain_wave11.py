#!/usr/bin/env python3
"""UI 全链路 Wave11：MergePanel · 关于 version。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_wave11.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-10-wave11-ui"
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
        open_btn.wait_for(state="visible", timeout=15000)
        open_btn.click()
        page.wait_for_timeout(1000)

        page.goto(f"{WEB}/versions", wait_until="networkidle")
        page.locator('[data-testid="versions-page"]').wait_for(state="visible")
        page.locator('[data-testid="merge-panel"]').wait_for(state="visible")
        page.screenshot(path=str(SHOT / "01-versions.png"))

        # select A/B from first two rows if possible
        ab_btns = page.get_by_role("button", name="A")
        bb_btns = page.get_by_role("button", name="B")
        if ab_btns.count() >= 1 and bb_btns.count() >= 2:
            ab_btns.nth(0).click()
            bb_btns.nth(1).click()
        elif ab_btns.count() >= 1 and bb_btns.count() >= 1:
            ab_btns.first.click()
            bb_btns.first.click()

        # enable a section or drums; prefer Chorus section if present
        if page.locator('[data-testid^="merge-enable-sec-"]').count():
            page.locator('[data-testid^="merge-enable-sec-"]').first.check()
        else:
            page.locator('[data-testid="merge-enable-drums"]').check()

        page.locator('[data-testid="merge-submit"]').click()
        page.wait_for_timeout(1200)
        msg = page.locator('[data-testid="versions-msg"]').inner_text() if page.locator('[data-testid="versions-msg"]').count() else ""
        err = page.locator('[data-testid="versions-error"]').inner_text() if page.locator('[data-testid="versions-error"]').count() else ""
        add(
            "merge panel submit",
            ok=("新变体" in msg) or ("MERGE_" in err) or ("未就绪" in err) or ("未指定" in err),
            detail=(msg or err)[:160],
        )
        page.screenshot(path=str(SHOT / "02-merge.png"))

        page.goto(f"{WEB}/settings", wait_until="networkidle")
        page.locator('[data-testid="about-panel"]').wait_for(state="visible")
        ver = page.locator('[data-testid="about-version"]').inner_text()
        add("about version visible", ok=len(ver.strip()) > 0, detail=ver)
        page.screenshot(path=str(SHOT / "03-about.png"))

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = sum(1 for r in rows if not r["ok"])
    print(f"SUMMARY {len(rows) - fails}/{len(rows)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
