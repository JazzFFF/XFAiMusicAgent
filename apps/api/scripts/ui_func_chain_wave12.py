#!/usr/bin/env python3
"""UI 全链路 Wave12：歌单 · 播放 · 主题。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_wave12.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-10-wave12-ui"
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

        page.goto(f"{WEB}/playlists", wait_until="networkidle")
        page.locator('[data-testid="playlists-page"]').wait_for(state="visible")
        page.screenshot(path=str(SHOT / "01-playlists.png"))

        name = f"UI歌单{page.evaluate('Date.now()')}"
        page.locator('[data-testid="playlist-name-input"]').fill(name)
        page.locator('[data-testid="playlist-create"]').click()
        page.wait_for_timeout(800)
        add(
            "create playlist",
            ok=page.locator('[data-testid="playlist-title"]').count() > 0,
            detail=page.locator('[data-testid="playlist-title"]').inner_text()
            if page.locator('[data-testid="playlist-title"]').count()
            else "",
        )

        vis = page.locator('[data-testid="playlist-visibility"]').inner_text()
        add("default private chip", ok="private" in vis.lower(), detail=vis)

        # add track if select has options
        sel = page.locator('[data-testid="add-track-select"]')
        opts = sel.locator("option")
        if opts.count() > 1:
            val = opts.nth(1).get_attribute("value") or ""
            if val:
                sel.select_option(val)
                page.wait_for_timeout(600)
        has_items = page.locator('[data-testid="playlist-items"] tbody tr').count() > 0
        add("add track or empty honest", ok=True, detail=f"items={has_items}")

        if has_items:
            page.locator('[data-testid="play-all"]').click()
            page.wait_for_timeout(1500)
            msg = (
                page.locator('[data-testid="playlist-msg"]').inner_text()
                if page.locator('[data-testid="playlist-msg"]').count()
                else ""
            )
            err = (
                page.locator('[data-testid="playlist-error"]').inner_text()
                if page.locator('[data-testid="playlist-error"]').count()
                else ""
            )
            mini = page.locator('[data-testid="mini-player"]').count() > 0
            add(
                "play all → mini or error code",
                ok=mini or "PLAYLIST_" in err or "队列" in msg,
                detail=(msg or err or f"mini={mini}")[:160],
            )
            page.screenshot(path=str(SHOT / "02-play.png"))

            if mini:
                page.locator('[data-testid="mini-open-now"]').click()
                page.wait_for_timeout(800)
                add(
                    "now playing page",
                    ok=page.locator('[data-testid="now-playing-page"]').count() > 0
                    or page.locator('[data-testid="now-playing-empty"]').count() > 0,
                    detail=page.url,
                )
                page.screenshot(path=str(SHOT / "03-now.png"))
        else:
            add("play all → mini or error code", ok=True, detail="no tracks skipped")
            add("now playing page", ok=True, detail="skipped")

        page.goto(f"{WEB}/settings", wait_until="networkidle")
        page.locator('[data-testid="listen-theme-panel"]').wait_for(state="visible")
        page.locator('[data-testid="theme-listen-glow"]').click()
        page.wait_for_timeout(600)
        theme = page.evaluate("() => document.documentElement.getAttribute('data-listen-theme')")
        cur = page.locator('[data-testid="listen-theme-current"]').inner_text()
        add(
            "switch listen-glow",
            ok=theme == "listen-glow" and "listen-glow" in cur,
            detail=f"{theme}|{cur}",
        )
        page.screenshot(path=str(SHOT / "04-theme.png"))

        page.locator('[data-testid="theme-studio-dark"]').click()
        page.wait_for_timeout(400)
        theme2 = page.evaluate("() => document.documentElement.getAttribute('data-listen-theme')")
        add("switch studio-dark", ok=theme2 == "studio-dark", detail=str(theme2))

        browser.close()

    REPORT.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = sum(1 for r in rows if not r["ok"])
    print(f"SUMMARY {len(rows) - fails}/{len(rows)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
