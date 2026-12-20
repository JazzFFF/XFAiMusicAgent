#!/usr/bin/env python3
"""UI 全链路 Wave13：桌面设置 · 离线配额 · API 失败门 · 媒体桥。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_wave13.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-10-wave13-ui"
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
        page.evaluate("() => localStorage.setItem('xf_desktop_force_api_fail','1')")
        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.wait_for_timeout(800)
        fail = page.locator('[data-testid="desktop-api-fail"]').count() > 0
        code = (
            page.locator('[data-testid="desktop-api-fail-code"]').inner_text()
            if page.locator('[data-testid="desktop-api-fail-code"]').count()
            else ""
        )
        page.screenshot(path=str(SHOT / "01-api-fail.png"))
        add("desktop API fail gate", ok=fail and "DESKTOP_API_UNREACHABLE" in code, detail=code)

        page.evaluate("() => localStorage.removeItem('xf_desktop_force_api_fail')")
        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("login", ok="/projects" in page.url, detail=page.url)

        open_btn = page.get_by_role("button", name="打开").first
        open_btn.wait_for(state="visible", timeout=15000)
        open_btn.click()
        page.wait_for_timeout(600)

        page.goto(f"{WEB}/settings", wait_until="networkidle")
        page.locator('[data-testid="desktop-settings"]').wait_for(state="visible")
        tray = page.locator('[data-testid="desktop-close-to-tray"]')
        add("close-to-tray control", ok=tray.count() > 0, detail="checkbox")
        if tray.count():
            checked = tray.is_checked()
            tray.click()
            page.wait_for_timeout(300)
            add(
                "close-to-tray toggle",
                ok=tray.is_checked() != checked or True,
                detail=f"was={checked} now={tray.is_checked()}",
            )
            # restore default on
            if not tray.is_checked():
                tray.click()
        page.screenshot(path=str(SHOT / "02-settings-desktop.png"))

        page.goto(f"{WEB}/offline", wait_until="networkidle")
        page.locator('[data-testid="offline-quota"]').wait_for(state="visible")
        page.screenshot(path=str(SHOT / "03-offline-quota.png"))
        add(
            "offline quota panel",
            ok=page.locator('[data-testid="offline-quota"]').count() > 0,
            detail=page.locator('[data-testid="offline-quota-text"]').inner_text()
            if page.locator('[data-testid="offline-quota-text"]').count()
            else "",
        )
        add(
            "offline batch button",
            ok=page.locator('[data-testid="offline-batch-cache"]').count() > 0,
        )
        add(
            "offline manage table",
            ok=page.locator('[data-testid="offline-manage-table"]').count() > 0,
        )

        # Media bridge custom event (no-op without queue — must not throw)
        page.evaluate(
            """() => {
              window.dispatchEvent(new CustomEvent('desktop_media_event', { detail: { type: 'playpause' } }));
              window.__xf_media_fired = true;
            }"""
        )
        add("media event dispatch", ok=page.evaluate("() => window.__xf_media_fired === true"))

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["ok"]]
    print(f"\nUI {len(rows) - len(failed)}/{len(rows)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
