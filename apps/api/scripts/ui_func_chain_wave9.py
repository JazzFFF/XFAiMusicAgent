"""UI 全链路 Wave9：拖段 · 垫试听 · 卷帘 · CSV。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_wave9.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-wave9-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    uniq = f"W9csv-{int(time.time()) % 100000}"

    def add(name: str, *, ok: bool, detail: str = ""):
        rows.append({"name": name, "ok": ok, "detail": detail[:400]})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(35000)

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

        page.goto(f"{WEB}/suggest", wait_until="networkidle")
        page.locator('[data-testid="suggest-page"]').wait_for(state="visible")
        page.screenshot(path=str(SHOT / "01-suggest.png"))

        # ensure adopted form for edit rail
        form_card = page.locator('[data-testid="form-card"]')
        if page.locator('[data-testid="form-edit-empty"]').count():
            form_card.get_by_role("button", name="填入示范").click()
            page.wait_for_timeout(200)
            form_card.get_by_role("button", name="采纳").click()
            page.wait_for_timeout(900)

        page.locator('[data-testid="form-bars-input"]').wait_for(state="visible", timeout=15000)
        page.locator('[data-testid="form-bars-input"]').fill("22")
        page.locator('[data-testid="form-edit-save"]').click()
        page.wait_for_timeout(700)
        msg = page.locator('[data-testid="suggest-msg"]').inner_text() if page.locator('[data-testid="suggest-msg"]').count() else ""
        add("form edit save", ok="保存段长" in msg or "PUT form" in msg or "已保存" in msg, detail=msg)
        page.screenshot(path=str(SHOT / "02-form-edit.png"))

        # pad
        harmony = page.locator('[data-testid="harmony-card"]')
        harmony.get_by_role("button", name="填入示范").click()
        page.wait_for_timeout(200)
        page.locator('[data-testid="harmony-pad-play"]').click()
        page.wait_for_timeout(500)
        pad = page.locator('[data-testid="harmony-pad-status"]').inner_text()
        add(
            "harmony pad",
            ok=("播放" in pad) or ("WebAudio" in pad) or ("PAD_UNAVAILABLE" in pad) or ("无可听" in pad),
            detail=pad,
        )

        # roll
        melody = page.locator('[data-testid="melody-card"]')
        if page.locator('[data-testid="melody-roll"]').count() == 0:
            melody.get_by_role("button", name="填入示范").click()
            page.wait_for_timeout(200)
            melody.get_by_role("button", name="采纳").click()
            page.wait_for_timeout(800)
        page.locator('[data-testid="melody-pitch-up"]').click()
        page.locator('[data-testid="melody-roll-save"]').click()
        page.wait_for_timeout(700)
        msg2 = page.locator('[data-testid="suggest-msg"]').inner_text() if page.locator('[data-testid="suggest-msg"]').count() else ""
        add("melody roll save", ok="卷帘" in msg2 or "melody" in msg2 or "已保存" in msg2, detail=msg2)
        page.screenshot(path=str(SHOT / "03-roll.png"))

        # csv
        page.goto(f"{WEB}/lexicon", wait_until="networkidle")
        page.locator('[data-testid="lexicon-import-open"]').click()
        page.locator('[data-testid="lexicon-csv-text"]').fill(
            f"kind,term,body\nrhyme,{uniq},ui-wave9\n"
        )
        page.locator('[data-testid="lexicon-import-go"]').click()
        page.wait_for_timeout(900)
        msg3 = page.locator('[data-testid="lexicon-msg"]').inner_text() if page.locator('[data-testid="lexicon-msg"]').count() else ""
        add("csv import", ok="ok=" in msg3 or "导入完成" in msg3, detail=msg3)
        page.locator('[data-testid="lexicon-q"]').fill(uniq)
        page.locator('[data-testid="lexicon-search"]').click()
        page.wait_for_timeout(500)
        body = page.locator('[data-testid="lexicon-list"]').inner_text()
        add("csv list visible", ok=uniq in body, detail=body[:120])
        page.screenshot(path=str(SHOT / "04-csv.png"))

        browser.close()

    REPORT.write_text(json.dumps({"checks": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["ok"]]
    print(f"\n{len(rows) - len(failed)}/{len(rows)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
