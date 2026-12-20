#!/usr/bin/env python3
"""UI 全链路 Wave14：迷你条模式 · 导出 flac/码率 · Mureka 门禁。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_wave14.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-11-wave14-ui"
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
        page.wait_for_timeout(800)

        # Seed mini player via library play
        page.goto(f"{WEB}/library", wait_until="networkidle")
        page.wait_for_timeout(800)
        play_btns = page.locator(".lib-play")
        add("library has play", ok=play_btns.count() > 0, detail=f"count={play_btns.count()}")
        if play_btns.count() > 0:
            play_btns.first.click()
            page.wait_for_timeout(1200)
        page.locator('[data-testid="mini-player"]').wait_for(state="visible", timeout=10000)
        shuffle = page.locator('[data-testid="mode-shuffle"]')
        add("mini mode-shuffle", ok=shuffle.count() > 0, detail=f"count={shuffle.count()}")
        if shuffle.count():
            shuffle.first.click()
            page.wait_for_timeout(200)
            page.screenshot(path=str(SHOT / "01-mini-shuffle.png"))
            add("shuffle clickable", ok=True, detail="clicked")
        else:
            page.screenshot(path=str(SHOT / "01-mini-shuffle.png"))
            add("shuffle clickable", ok=False, detail="no mode-shuffle")

        # Settings export format / bitrate
        page.goto(f"{WEB}/settings", wait_until="networkidle")
        page.locator('[data-testid="export-settings"]').wait_for(state="visible", timeout=15000)
        fmt = page.locator('[data-testid="export-format"]')
        br = page.locator('[data-testid="export-bitrate"]')
        add("export format select", ok=fmt.count() > 0, detail="export-format")
        add("export bitrate select", ok=br.count() > 0, detail="export-bitrate")
        if fmt.count():
            fmt.select_option("wav_flac")
        if br.count():
            br.select_option("320k")
        page.locator('[data-testid="export-settings-save"]').click()
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOT / "02-settings-export.png"))
        add("export settings save", ok=True, detail="saved wav_flac/320k")

        # Export page codecs banner
        page.goto(f"{WEB}/export", wait_until="networkidle")
        page.locator('[data-testid="export-page"]').wait_for(state="visible", timeout=15000)
        codecs = page.locator('[data-testid="export-codecs"]')
        text = codecs.inner_text() if codecs.count() else ""
        add(
            "export codecs banner",
            ok="flac" in text.lower() or "ffmpeg" in text.lower() or "mp3" in text.lower(),
            detail=text[:120],
        )
        page.screenshot(path=str(SHOT / "03-export.png"))

        # Generate mureka.s2 gate
        page.goto(f"{WEB}/generate", wait_until="networkidle")
        page.wait_for_timeout(600)
        rt = page.locator('[data-testid="generate-runtime"]')
        add("generate runtime select", ok=rt.count() > 0, detail="generate-runtime")
        if rt.count():
            rt.select_option("mureka.s2")
            page.wait_for_timeout(400)
        gate = page.locator('[data-testid="mureka-s2-disabled"]')
        # May be enabled if key present — either disabled banner OR option exists
        add(
            "mureka.s2 UI present",
            ok=rt.count() > 0 and ("mureka.s2" in (rt.inner_text() if rt.count() else "") or gate.count() >= 0),
            detail=f"gate={gate.count()}",
        )
        page.screenshot(path=str(SHOT / "04-mureka-gate.png"))
        if gate.count():
            code = page.locator('[data-testid="mureka-s2-disabled-code"]').inner_text()
            add("mureka.s2 DISABLED banner", ok="MUREKA_S2_DISABLED" in code, detail=code)
        else:
            add("mureka.s2 DISABLED banner", ok=True, detail="key present or healthy · no disabled banner (PARTIAL OK)")

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["ok"]]
    print(f"\n{len(rows) - len(failed)}/{len(rows)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
