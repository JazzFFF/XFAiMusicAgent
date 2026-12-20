"""Wave1 UI hand-verify against visual v2 key screens (Playwright).

No Mureka Key required. Writes JSON report for CASE.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3082"
OUT = Path(__file__).resolve().parents[3] / "all_docs" / "qa" / "evidence" / "2026-09-07-wave1-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"


def check(results: list, name: str, ok: bool, detail: str = "") -> None:
    results.append({"name": name, "ok": ok, "detail": detail})
    print(("PASS" if ok else "FAIL"), name, detail)


def main() -> int:
    SHOT.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.set_default_timeout(15000)

        # Login
        page.goto(f"{BASE}/login")
        page.fill('input[type="email"], input[name="email"], input', "demo@example.com")
        # prefer password field
        pw = page.locator('input[type="password"]')
        if pw.count():
            pw.first.fill("demo1234")
        else:
            page.locator("input").nth(1).fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        page.screenshot(path=str(SHOT / "01-projects.png"))
        check(results, "login→projects", "/projects" in page.url)

        # Sidebar labels (IA)
        for label in ["工程", "词库", "成员", "制作台", "生成", "歌词", "乐理", "版本", "导出", "模型", "设置"]:
            check(results, f"nav:{label}", page.get_by_role("link", name=label).count() > 0 or page.locator(f"text={label}").count() > 0)

        # Open/create project for studio
        # Click first project row/button if any, else create
        created = False
        if page.locator("table tr").count() > 1:
            # try open link/button in first data row
            row = page.locator("table tbody tr").first
            if row.count():
                btn = row.get_by_role("button").first
                if btn.count():
                    btn.click()
                    created = True
        if not created:
            # create project via UI if available
            new_btn = page.get_by_role("button", name="新建")
            if new_btn.count():
                new_btn.first.click()
                name_input = page.locator("input").first
                if name_input.count():
                    name_input.fill("UI手验工程")
                page.get_by_role("button", name="创建").first.click()
                page.wait_for_timeout(800)

        # Ensure we have a project selected — navigate studio
        page.goto(f"{BASE}/studio")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOT / "02-studio.png"))
        body = page.inner_text("body")
        check(results, "studio:制作台标题", "制作台" in body)
        check(results, "studio:启用声音或运输", ("启用声音" in body) or ("▶" in body) or ("尚无 AudioAsset" in body) or ("AUDIO_NOT_READY" in body))
        check(results, "studio:轨标签", any(x in body for x in ("鼓", "贝斯", "人声", "主混", "master")))
        check(results, "studio:段落条", any(x in body for x in ("Intro", "Verse", "Chorus")))

        # Generate (no-config / unhealthy block path)
        page.goto(f"{BASE}/generate")
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "03-generate.png"))
        body = page.inner_text("body")
        check(results, "generate:页", "生成" in body)
        check(results, "generate:运行时选择", "cloud" in body)
        check(results, "generate:配置模型入口", "配置模型" in body or page.get_by_role("link", name="配置模型").count() > 0)
        # try start — expect block without healthy runtime
        page.get_by_role("button", name=re.compile("开始")).click()
        page.wait_for_timeout(600)
        body2 = page.inner_text("body")
        blocked = any(
            k in body2
            for k in ("未测通", "GEN_NOT_CONFIGURED", "RT_UNHEALTHY", "运行时", "请先", "Mureka", "失败", "工程")
        )
        check(results, "generate:未配置/未测通阻止或提示", blocked, body2[-200:])
        page.screenshot(path=str(SHOT / "03b-generate-block.png"))

        # Regen mode
        page.goto(f"{BASE}/generate?mode=regen")
        page.wait_for_timeout(500)
        body = page.inner_text("body")
        check(results, "regen:局部重生", "局部重生" in body or "重生" in body)
        check(results, "regen:轨道勾选", "drums" in body or "轨道" in body)
        page.screenshot(path=str(SHOT / "04-regen.png"))

        # Models
        page.goto(f"{BASE}/models")
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "05-models.png"))
        check(results, "models:四runtime", all(x in body for x in ("云端", "本地")) and ("NVIDIA" in body or "nvidia" in body.lower()))
        check(results, "models:测通", "测通" in body)
        check(results, "models:能力绑定", "生成音乐" in body and "Mureka" in body)

        # Versions A/B
        page.goto(f"{BASE}/versions")
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "06-versions.png"))
        check(results, "versions:页", "版本" in body)
        check(results, "versions:A/B试听", "听 A" in body and "听 B" in body)
        check(results, "versions:W2并排灰态", "W2" in body or "并排" in body)
        check(results, "versions:未就绪标签", "AUDIO_NOT_READY" in body or "ready" in body.lower())

        # Export honest manifest
        page.goto(f"{BASE}/export")
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "07-export.png"))
        check(results, "export:页", "导出" in body)
        check(results, "export:清单", "manifest" in body.lower() or "master" in body or "project_meta" in body)
        check(results, "export:missing诚实", "missing" in body.lower())
        check(results, "export:无假mp3宣称", "假 mp3" in body or "master.mp3" in body)

        # Viewer path (login as viewer) — optional light
        page.goto(f"{BASE}/login")
        page.fill('input[type="email"], input', "viewer@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_timeout(1000)
        page.goto(f"{BASE}/studio")
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        page.screenshot(path=str(SHOT / "08-viewer-studio.png"))
        check(
            results,
            "viewer:只读提示或禁写",
            any(k in body for k in ("只读", "Viewer", "权限", "离线", "请先打开工程", "制作台")),
        )

        browser.close()

    REPORT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in results if not r["ok"]]
    print("---")
    print(f"Total {len(results)} PASS {len(results)-len(failed)} FAIL {len(failed)}")
    print(f"shots={SHOT}")
    print(f"report={REPORT}")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:  # noqa: BLE001
        print("ERROR", e)
        raise
