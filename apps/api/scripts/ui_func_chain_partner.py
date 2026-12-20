"""UI 全链路：Partner DISABLED → 测通(stub) → 全网搜入库 · 搜词草稿（Wave8）。

前置：API :18082（XF_PARTNER_ALLOW_STUB=1）· Web :3082
  python scripts/ui_func_chain_partner.py
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-09-partner-ui"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"
WEB = "http://127.0.0.1:3082"
API = "http://127.0.0.1:18082"


def api_json(method: str, path: str, token: str = "", data: dict | None = None):
    body = None if data is None else json.dumps(data).encode()
    h = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{API}{path}", data=body, headers=h, method=method)
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read().decode())


def reset_partner_disabled():
    login = api_json("POST", "/auth/login", data={"email": "demo@example.com", "password": "demo1234"})
    tok = login["access_token"]
    api_json(
        "PUT",
        "/workspaces/1/partner/config",
        token=tok,
        data={
            "provider_id": "sandbox.demo",
            "api_key": "demo-key-wave8",
            "lib_search": True,
            "lyric_search": True,
        },
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    reset_partner_disabled()

    def add(name: str, *, ok: bool, detail: str = ""):
        rows.append({"name": name, "ok": ok, "detail": detail[:400]})
        print(("PASS" if ok else "FAIL"), name, detail[:160])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(30000)

        page.goto(f"{WEB}/login", wait_until="networkidle")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        add("登录", ok="/projects" in page.url, detail=page.url)

        open_btn = page.get_by_role("button", name="打开").first
        open_btn.wait_for(state="visible", timeout=15000)
        open_btn.click()
        page.wait_for_timeout(800)

        page.goto(f"{WEB}/library", wait_until="networkidle")
        page.wait_for_timeout(1000)
        disabled = page.locator('[data-testid="partner-lib-disabled"]')
        body = page.inner_text("body")
        ok_dis = disabled.count() > 0 or "PARTNER_LIB_DISABLED" in body or "全网搜索未启用" in body
        add("全网 DISABLED 文案", ok=ok_dis, detail=body[:180].replace("\n", " "))
        page.screenshot(path=str(SHOT / "01-disabled.png"))

        page.goto(f"{WEB}/models", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.locator('[data-testid="partner-key"]').fill("demo-key-wave8")
        page.locator('[data-testid="partner-save"]').click()
        page.wait_for_timeout(400)
        page.locator('[data-testid="partner-probe"]').click()
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        add("Partner 测通", ok=("测通成功" in body) or ("已测通" in body), detail=body[:140].replace("\n", " "))
        page.screenshot(path=str(SHOT / "02-probe.png"))

        page.goto(f"{WEB}/library", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.locator('[data-testid="library-tab-partner"]').click()
        page.locator('[data-testid="library-q"]').fill("夜城")
        page.locator('[data-testid="library-partner-search"]').click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add("全网搜命中", ok=("夜城" in body) and ("partner:" in body), detail=body[:160].replace("\n", " "))
        page.get_by_role("button", name="加入我的音乐").first.click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        add("入库 partner", ok=("partner:" in body) or ("已加入" in body), detail=body[:140].replace("\n", " "))
        page.screenshot(path=str(SHOT / "03-ingest.png"))

        page.goto(f"{WEB}/lyrics", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.get_by_role("button", name="搜词", exact=True).first.click()
        page.wait_for_timeout(400)
        page.locator('[data-testid="lyrics-scope-partner"]').click()
        page.locator('[data-testid="lyrics-search-q"]').fill("霓虹")
        page.locator('[data-testid="lyrics-search-run"]').click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        add("全网搜词命中", ok=("霓虹" in body) or ("导入为草稿" in body), detail=body[:140].replace("\n", " "))
        btn = page.locator('[data-testid="lyrics-import-draft"]')
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(1000)
            body = page.inner_text("body")
            add("导入草稿", ok=("草稿" in body) or ("已导入" in body), detail=body[:140].replace("\n", " "))
        else:
            add("导入草稿", ok=False, detail="no import button")
        page.screenshot(path=str(SHOT / "04-lyric-draft.png"))

        browser.close()

    failed = [r for r in rows if not r["ok"]]
    REPORT.write_text(json.dumps({"rows": rows, "failed": len(failed)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("---")
    print(f"Total {len(rows)} PASS {len(rows) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
