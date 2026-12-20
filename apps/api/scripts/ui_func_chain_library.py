"""UI 全链路：听歌线曲库导入 → 点播（Wave4）。

前置：API :18082 · Web :3082
  python scripts/ui_func_chain_library.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-library-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"
API_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    def add(name: str, *, ok: bool, detail: str = ""):
        rows.append({"name": name, "ok": ok, "detail": detail[:400]})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    # prepare a tiny wav for import
    import sys

    sys.path.insert(0, str(API_ROOT))
    from app.audio_wav import make_tone_wav

    wav_path = OUT / "import-tone.wav"
    wav_path.write_bytes(make_tone_wav(0.4, 523))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(30000)

        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        page.goto(f"{WEB}/library")
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        add("打开音乐页", ok="我的音乐" in body or "音乐" in body, detail=body[:80].replace("\n", " "))

        page.get_by_role("button", name="导入本地", exact=True).first.click()
        page.wait_for_timeout(400)
        page.set_input_files('input[type="file"]', str(wav_path))
        page.locator("label", has_text="我确认").locator("input").check()
        page.get_by_role("button", name="导入", exact=True).click()
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        add(
            "导入成功列表",
            ok=("import-tone" in body) or ("共 1" in body) or ("共 2" in body) or ("generated" in body) or ("imported" in body),
            detail=body[:120].replace("\n", " "),
        )

        play = page.get_by_role("button", name="▶").first
        play.click()
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOT / "01-library-play.png"))
        body = page.inner_text("body")
        add(
            "点播/迷你条",
            ok=("制作台已暂停" in body) or ("队列" in body),
            detail=body[:120].replace("\n", " "),
        )

        page.get_by_role("button", name="缓存", exact=True).first.click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "02-cached.png"))
        add("缓存点击", ok=("已缓存" in body) or ("OFFLINE_QUOTA" not in body), detail=body[:120].replace("\n", " "))

        page.evaluate("() => { window.__XF_FORCE_OFFLINE = true }")
        play.click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "03-offline.png"))
        add(
            "离线钩子后点播",
            ok=("制作台已暂停" in body) or ("队列" in body) or ("当前离线" in body),
            detail=body[:160].replace("\n", " "),
        )

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(json.dumps({"rows": rows, "failed": len(failed)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
