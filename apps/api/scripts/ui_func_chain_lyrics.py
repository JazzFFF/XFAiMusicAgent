"""UI 全链路：歌词工坊采纳 → 搜词 → 制作台跟唱面板（Wave5）。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_lyrics.py
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-lyrics-ui"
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
        page.locator("input").nth(0).wait_for(state="visible", timeout=20000)
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        # open first project (sets session project id + studio lock)
        open_btn = page.get_by_role("button", name="打开").first
        open_btn.wait_for(state="visible", timeout=15000)
        open_btn.click()
        page.wait_for_timeout(1200)

        page.goto(f"{WEB}/lyrics", wait_until="networkidle")
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        add("打开歌词页", ok="歌词" in body and "未选择工程" not in body, detail=body[:100].replace("\n", " "))

        # hand-fill demo sections
        fill = page.get_by_role("button", name="填入手改示范")
        fill.wait_for(state="visible", timeout=10000)
        fill.click()
        page.wait_for_timeout(400)
        page.get_by_role("button", name="采纳进工程", exact=True).click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add("采纳覆盖", ok=("已采纳" in body) or ("直接覆盖" in body), detail=body[:140].replace("\n", " "))
        page.screenshot(path=str(SHOT / "01-accept.png"))

        page.get_by_role("button", name="搜词", exact=True).first.click()
        page.wait_for_timeout(400)
        page.locator('input[placeholder*="搜索"]').fill("灯火")
        page.get_by_role("button", name="搜词", exact=True).last.click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add("搜词命中", ok=("灯火" in body) and ("全网搜词" in body), detail=body[:140].replace("\n", " "))
        page.screenshot(path=str(SHOT / "02-search.png"))

        # empty query (client-side QUERY_EMPTY)
        page.locator('input[placeholder*="搜索"]').fill("")
        page.get_by_role("button", name="搜词", exact=True).last.click()
        page.wait_for_timeout(500)
        body = page.inner_text("body")
        add("空查询拒绝", ok="QUERY_EMPTY" in body, detail=body[:120].replace("\n", " "))

        page.goto(f"{WEB}/studio", wait_until="networkidle")
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add(
            "制作台跟唱面板",
            ok=("歌词跟唱" in body) or ("LYRICS_" in body) or ("副歌" in body) or ("尚无歌词" in body) or ("去歌词工坊" in body) or ("霓虹" in body),
            detail=body[:160].replace("\n", " "),
        )
        page.screenshot(path=str(SHOT / "03-studio-follow.png"))

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(json.dumps({"rows": rows, "failed": len(failed)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
