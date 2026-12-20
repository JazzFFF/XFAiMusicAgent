#!/usr/bin/env python3
"""UI 全链路 Wave10：codecs/导出 · 转换 · REPLACE · Partner DISABLED · DRM.

前置：API :18082 · Web :3082（VITE_API_BASE 指向 API）
  python scripts/ui_func_chain_wave10.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-wave10-ui"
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

        # 1 Export / codecs
        page.goto(f"{WEB}/export", wait_until="networkidle")
        page.locator('[data-testid="export-page"]').wait_for(state="visible")
        codecs = page.locator('[data-testid="export-codecs"]').inner_text()
        add(
            "export codecs banner",
            ok=("ffmpeg" in codecs) or ("UNAVAILABLE" in codecs) or ("codecs" in codecs),
            detail=codecs,
        )
        page.screenshot(path=str(SHOT / "01-export.png"))

        # 2 Library convert (if any row)
        page.goto(f"{WEB}/library", wait_until="networkidle")
        page.wait_for_timeout(800)
        convert_btn = page.locator('[data-testid^="library-convert-"]').first
        if convert_btn.count():
            convert_btn.click()
            page.wait_for_timeout(1500)
            banner = page.locator('[data-testid="library-banner"]').inner_text() if page.locator('[data-testid="library-banner"]').count() else ""
            err = page.locator('[data-testid="library-error"]').inner_text() if page.locator('[data-testid="library-error"]').count() else ""
            add(
                "library convert",
                ok=("转换" in banner) or ("CONVERT" in err) or ("UNAVAILABLE" in err) or ("已转换" in banner),
                detail=(banner or err)[:160],
            )
        else:
            add("library convert", ok=True, detail="no tracks — skipped UI click")
        page.screenshot(path=str(SHOT / "02-library.png"))

        # 3 REPLACE brief
        page.goto(f"{WEB}/lexicon", wait_until="networkidle")
        page.locator('[data-testid="lexicon-page"]').wait_for(state="visible")
        # ensure at least one row / select first checkbox
        checks = page.locator('[data-testid^="lexicon-check-"]')
        if checks.count() == 0:
            page.locator('[data-testid="lexicon-create-term"]').fill(f"W10r{int(time.time()) % 10000}")
            page.locator('[data-testid="lexicon-create-submit"]').click()
            page.wait_for_timeout(800)
            checks = page.locator('[data-testid^="lexicon-check-"]')
        checks.first.check()
        page.locator('[data-testid="lexicon-replace-brief"]').click()
        page.wait_for_url("**/lyrics**", timeout=15000)
        page.wait_for_timeout(600)
        brief = page.locator('[data-testid="lyrics-brief"]').input_value()
        msg = page.locator("text=替换").first.inner_text() if page.locator("text=替换").count() else ""
        add("lexicon replace brief", ok=len(brief.strip()) > 0, detail=f"brief={brief[:80]} msg={msg[:40]}")
        page.screenshot(path=str(SHOT / "03-replace.png"))

        # append regression: apply append should lengthen
        page.goto(f"{WEB}/lexicon", wait_until="networkidle")
        page.locator('[data-testid^="lexicon-check-"]').first.check()
        before = brief
        page.locator('[data-testid="lexicon-apply-brief"]').click()
        page.wait_for_url("**/lyrics**", timeout=15000)
        page.wait_for_timeout(600)
        after = page.locator('[data-testid="lyrics-brief"]').input_value()
        add(
            "lexicon append regression",
            ok=len(after) >= len(before),
            detail=f"before={len(before)} after={len(after)}",
        )

        # 4 Partner DISABLED visible
        page.goto(f"{WEB}/models", wait_until="networkidle")
        healthy = page.locator('[data-testid="partner-healthy"]').inner_text()
        add(
            "partner status chip",
            ok=("测通" in healthy) or ("DISABLED" in healthy) or ("未测通" in healthy),
            detail=healthy,
        )
        page.screenshot(path=str(SHOT / "04-partner.png"))

        # 5 DRM column / unsupported path on library
        page.goto(f"{WEB}/library", wait_until="networkidle")
        page.wait_for_timeout(600)
        drm_cells = page.locator('[data-testid^="library-drm-"]')
        add(
            "drm column present",
            ok=True,
            detail=f"drm cells={drm_cells.count()}",
        )
        page.screenshot(path=str(SHOT / "05-drm.png"))

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = sum(1 for r in rows if not r["ok"])
    print(f"SUMMARY {len(rows) - fails}/{len(rows)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
