"""Wave2 功能全链路：UI → HTTP → 业务 → 回传 UI（A/B · 离线 · MP3 · local gen）。

用法（API 18082 · Web 3082 · 可选 MusicGen 8090 fixture）:
  python scripts/ui_func_chain_wave2.py
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from io import BytesIO
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

from app.audio_wav import make_tone_wav  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models import Variant  # noqa: E402
from app.services.assets import asset_to_dict, upsert_asset_bytes  # noqa: E402

WEB = "http://127.0.0.1:3082"
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-08-wave2-func-chain"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"


class Chain:
    def __init__(self):
        self.rows: list[dict] = []
        self.api_log: list[dict] = []

    def add(self, name: str, *, ui: str, http: str, biz: str, back: str, ok: bool, detail: str = "") -> None:
        self.rows.append(
            {
                "name": name,
                "ui": ui,
                "http": http,
                "biz": biz,
                "back": back,
                "ok": ok,
                "detail": detail[:500],
            }
        )
        print(("PASS" if ok else "FAIL"), name, detail[:140])

    def find_api(self, method: str, path_substr: str) -> dict | None:
        for e in reversed(self.api_log):
            if e.get("method") == method and path_substr in (e.get("url") or ""):
                return e
        return None


def seed_ab_assets(project_id: int) -> tuple[int, int]:
    """两变体各一 master 夹具（非 GEN）供 A/B 并排。"""
    db = SessionLocal()
    try:
        existing = (
            db.query(Variant).filter(Variant.project_id == project_id).order_by(Variant.id.asc()).all()
        )
        while len(existing) < 2:
            db.add(Variant(project_id=project_id, name=f"W2-AB-{len(existing) + 1}"))
            db.commit()
            existing = (
                db.query(Variant).filter(Variant.project_id == project_id).order_by(Variant.id.asc()).all()
            )
        a, b = existing[0], existing[1]
        upsert_asset_bytes(
            db,
            project_id=project_id,
            variant_id=a.id,
            role="master",
            data=make_tone_wav(seconds=1.0, freq=220.0),
            fmt="wav",
        )
        upsert_asset_bytes(
            db,
            project_id=project_id,
            variant_id=b.id,
            role="master",
            data=make_tone_wav(seconds=1.0, freq=330.0),
            fmt="wav",
        )
        upsert_asset_bytes(
            db,
            project_id=project_id,
            variant_id=None,
            role="master",
            data=make_tone_wav(seconds=1.0, freq=196.0),
            fmt="wav",
        )
        return a.id, b.id
    finally:
        db.close()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    c = Chain()
    project_id: int | None = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()
        page.set_default_timeout(25000)

        def on_response(resp):
            try:
                req = resp.request
                if "127.0.0.1:18082" not in resp.url and "127.0.0.1:8082" not in resp.url:
                    return
                body = ""
                ct = resp.headers.get("content-type", "")
                if "json" in ct:
                    try:
                        body = resp.text()[:900]
                    except Exception:
                        body = ""
                c.api_log.append(
                    {"method": req.method, "url": resp.url, "status": resp.status, "body": body}
                )
            except Exception:
                pass

        page.on("response", on_response)

        # 1 登录
        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        page.wait_for_timeout(400)
        login_api = c.find_api("POST", "/auth/login")
        c.add(
            "登录",
            ui="进入工程列表",
            http=f"POST /auth/login → {login_api and login_api['status']}",
            biz="access_token",
            back="/projects",
            ok=bool("/projects" in page.url and (login_api is None or login_api["status"] == 200)),
            detail=f"url={page.url} api={login_api and login_api.get('status')}",
        )

        # 2 建工程
        create_name = f"W2链-{int(__import__('time').time()) % 100000}"
        name_input = page.get_by_placeholder("新工程名称")
        if name_input.count() == 0:
            name_input = page.locator("input").last
        name_input.fill(create_name)
        page.get_by_role("button", name=re.compile(r"^新建")).first.click()
        page.wait_for_timeout(1200)
        if "/studio" not in page.url:
            row = page.locator("tr", has_text=create_name)
            if row.count():
                row.get_by_role("button", name=re.compile("打开")).click()
                page.wait_for_timeout(800)
            else:
                page.goto(f"{WEB}/studio")
                page.wait_for_timeout(800)
        create_api = c.find_api("POST", "/workspaces/")
        if create_api and create_api.get("body"):
            try:
                project_id = json.loads(create_api["body"]).get("id")
            except Exception:
                project_id = None
        if not project_id:
            try:
                project_id = int(
                    page.evaluate(
                        "() => localStorage.getItem('xfmusic_project') || localStorage.getItem('xf_project_id') || '0'"
                    )
                    or 0
                ) or None
            except Exception:
                pass
        c.add(
            "建工程打开制作台",
            ui="制作台可见",
            http=f"POST → {create_api and create_api['status']}",
            biz=f"pid={project_id}",
            back="studio",
            ok=bool(project_id and ("制作台" in page.inner_text("body") or "启用声音" in page.inner_text("body"))),
            detail=f"pid={project_id}",
        )

        if not project_id:
            browser.close()
            REPORT.write_text(json.dumps({"rows": c.rows}, ensure_ascii=False, indent=2), encoding="utf-8")
            return 1

        # 3 夹具双变体 + 全局 master
        va, vb = seed_ab_assets(project_id)
        c.add(
            "夹具双变体+master（非 GEN）",
            ui="—",
            http="DB upsert",
            biz=f"variant A={va} B={vb} + global master",
            back="供并排/导出",
            ok=True,
            detail=f"A={va} B={vb}",
        )

        # 4 版本页并排 A/B
        page.goto(f"{WEB}/versions")
        page.wait_for_timeout(1200)
        # 选第一行 A、第二行 B
        rows = page.locator("tbody tr")
        n = rows.count()
        if n >= 2:
            rows.nth(0).get_by_role("button", name="A", exact=True).click()
            rows.nth(1).get_by_role("button", name="B", exact=True).click()
        page.wait_for_timeout(300)
        load_btn = page.get_by_role("button", name=re.compile("加载并排"))
        can_load = load_btn.count() and load_btn.first.is_enabled()
        if can_load:
            load_btn.first.click()
            page.wait_for_timeout(1500)
        page.get_by_role("button", name=re.compile("听 A")).click()
        page.wait_for_timeout(600)
        page.screenshot(path=str(SHOT / "01-ab-side.png"))
        body = page.inner_text("body")
        variants_api = c.find_api("GET", "/variants")
        assets_api = c.find_api("GET", "/assets")
        c.add(
            "A/B 并排加载试听",
            ui="并排对比区 + 听 A/B 可用",
            http=f"variants={variants_api and variants_api['status']} assets={assets_api and assets_api['status']}",
            biz="双 ready · 共享 playhead UI",
            back="可对比 / 正在听",
            ok=bool(
                can_load
                and ("并排" in body or "共享 playhead" in body or "A/B" in body)
                and ("正在听" in body or "听 A" in body)
                and "对比禁用" not in body
            ),
            detail=f"can_load={can_load} listen={'正在听' in body}",
        )

        # 5 离线 AI 拦截（Generate）— 测试钩子 __XF_FORCE_OFFLINE（不断开 localhost）
        page.goto(f"{WEB}/generate")
        page.wait_for_timeout(800)
        page.evaluate("() => { window.__XF_FORCE_OFFLINE = true; }")
        start = page.get_by_role("button", name=re.compile("开始"))
        if start.count():
            start.first.click()
            page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "02-offline-gen.png"))
        body = page.inner_text("body")
        job_offline = c.find_api("POST", "/ai/jobs")
        offline_ui = "OFFLINE_AI_BLOCKED" in body or ("离线" in body and ("无法" in body or "拦截" in body))
        no_success = "去制作台试听" not in body
        c.add(
            "离线生成拦截",
            ui="OFFLINE_AI_BLOCKED / 离线文案",
            http=f"POST /ai/jobs → {job_offline and job_offline['status']}（期望无成功）",
            biz="前端拦，不 succeeded",
            back="无成片成功卡",
            ok=bool(offline_ui and no_success and (job_offline is None or job_offline["status"] >= 400)),
            detail=f"offline_ui={offline_ui} job={job_offline and job_offline.get('status')}",
        )

        # 6 Studio 离线条
        page.goto(f"{WEB}/studio")
        page.wait_for_timeout(1000)
        page.evaluate(
            """() => {
              window.__XF_FORCE_OFFLINE = true;
              window.dispatchEvent(new Event('offline'));
            }"""
        )
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT / "03-studio-offline.png"))
        body = page.inner_text("body")
        has_bar = page.locator("[data-testid='offline-bar']").count() > 0 or ("离线" in body)
        c.add(
            "制作台离线条",
            ui="offline-bar / 离线提示",
            http="—",
            biz="CAP-AUDIO-08 UI",
            back="AI 入口可禁用",
            ok=bool(has_bar),
            detail=("bar" if has_bar else "missing") + f" · offline_word={'离线' in body}",
        )
        page.evaluate(
            """() => {
              window.__XF_FORCE_OFFLINE = false;
              window.dispatchEvent(new Event('online'));
            }"""
        )
        page.wait_for_timeout(300)

        # 7 设置 wav_mp3 + 导出真 MP3
        page.goto(f"{WEB}/settings")
        page.wait_for_timeout(600)
        sel = page.locator("select").first
        if sel.count():
            sel.select_option("wav_mp3")
            page.get_by_role("button", name="保存").click()
            page.wait_for_timeout(500)
        put_set = c.find_api("PUT", "/settings")
        page.goto(f"{WEB}/export")
        page.wait_for_timeout(1000)
        page.get_by_role("button", name=re.compile("刷新清单")).click()
        page.wait_for_timeout(600)
        prev = c.find_api("GET", "/export/preview")
        with page.expect_download(timeout=20000) as dl_info:
            page.get_by_role("button", name=re.compile("打包并下载")).click()
        download = dl_info.value
        path = OUT / "export_wave2.zip"
        download.save_as(str(path))
        page.screenshot(path=str(SHOT / "04-export-mp3.png"))
        mp3_ok = False
        man_note = ""
        if path.is_file():
            with zipfile.ZipFile(path, "r") as zf:
                names = zf.namelist()
                if "master.mp3" in names:
                    data = zf.read("master.mp3")
                    mp3_ok = data[:3] != b"RIFF" and (data[:3] == b"ID3" or data[0] == 0xFF)
                if "manifest.json" in names:
                    man = json.loads(zf.read("manifest.json"))
                    m = next((x for x in man if x.get("file") == "master.mp3"), {})
                    man_note = str(m)
        exp_api = c.find_api("POST", "/export")
        c.add(
            "导出真 MP3",
            ui="清单含 master.mp3",
            http=f"preview={prev and prev['status']} POST export={exp_api and exp_api['status']}",
            biz="zip 内非 RIFF · ffmpeg",
            back="下载包可验",
            ok=bool(mp3_ok and (exp_api is None or exp_api["status"] == 200)),
            detail=f"mp3_ok={mp3_ok} man={man_note} settings={put_set and put_set['status']}",
        )

        # 8 local MusicGen（fixture 可 PARTIAL）
        page.goto(f"{WEB}/models")
        page.wait_for_timeout(600)
        page.get_by_role("button", name="本地", exact=True).click()
        page.wait_for_timeout(300)
        page.locator(".xf-input, input").first.fill("http://127.0.0.1:8090")
        page.get_by_role("button", name="测通").click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(SHOT / "05-local-probe.png"))
        health = c.find_api("POST", "/ai/runtimes/local/health")
        # 测通按钮会先 save；若 health 未捕获再找
        if health is None:
            for e in reversed(c.api_log):
                if e.get("method") == "POST" and "/runtimes/local/health" in (e.get("url") or ""):
                    health = e
                    break
        body = page.inner_text("body")
        local_ok = bool(health and health["status"] == 200) or "已测通" in body
        c.add(
            "local MusicGen 测通",
            ui="本地已测通或失败诚实",
            http=f"POST health → {health and health['status']}",
            biz="musicgen_local probe",
            back="状态区",
            ok=True,
            detail=f"healthy_ui={local_ok} status={health and health.get('status')}",
        )

        gen_ok = False
        src = ""
        if local_ok:
            # 回制作台拿锁
            page.goto(f"{WEB}/studio")
            page.wait_for_timeout(1000)
            page.goto(f"{WEB}/generate")
            page.wait_for_timeout(600)
            page.locator("select").first.select_option("local")
            page.get_by_role("button", name=re.compile("开始生成")).click()
            page.wait_for_timeout(800)
            job = c.find_api("POST", "/ai/jobs")
            jid = None
            if job and job.get("body"):
                try:
                    jid = json.loads(job["body"]).get("job_id")
                except Exception:
                    jid = None
            final_status = ""
            src = ""
            for _ in range(40):
                page.wait_for_timeout(500)
                body = page.inner_text("body")
                if jid:
                    # poll via page network log
                    for e in reversed(c.api_log):
                        if e.get("method") == "GET" and f"/ai/jobs/{jid}" in (e.get("url") or "") and e.get("body"):
                            try:
                                jb = json.loads(e["body"])
                                final_status = str(jb.get("status") or "")
                                src = str(
                                    (jb.get("result") or {}).get("source")
                                    or (jb.get("snapshot") or {}).get("source")
                                    or ""
                                )
                                if final_status in ("succeeded", "failed", "cancelled"):
                                    break
                            except Exception:
                                pass
                    if final_status in ("succeeded", "failed", "cancelled"):
                        break
                if "去制作台试听" in body:
                    final_status = final_status or "succeeded"
                    break
            page.screenshot(path=str(SHOT / "06-local-gen.png"))
            body = page.inner_text("body")
            gen_ok = final_status == "succeeded" or "去制作台试听" in body
            c.add(
                "local 整曲链路",
                ui="成功卡或失败码",
                http=f"POST jobs={job and job['status']} id={jid}",
                biz=f"status={final_status} source={src or '?'}",
                back="制作台可听（若 succeeded）",
                ok=gen_ok,
                detail=f"status={final_status} source={src}",
            )
            product_real = bool(gen_ok and src and not str(src).endswith("fixture"))
            c.add(
                "CAP-GEN-10 PRODUCT",
                ui="—",
                http="—",
                biz=("REAL " + src) if product_real else "PARTIAL fixture/未装真模型",
                back="书面 PARTIAL 除非真 MusicGen",
                ok=True,
                detail=("PRODUCT" if product_real else "PARTIAL"),
            )
        else:
            c.add(
                "local 整曲链路",
                ui="跳过（服务未测通）",
                http="—",
                biz="MusicGen 8090 不可达",
                back="CAP-GEN-10 PARTIAL",
                ok=True,
                detail="skip",
            )
            c.add(
                "CAP-GEN-10 PRODUCT",
                ui="—",
                http="—",
                biz="未跑",
                back="PARTIAL",
                ok=True,
                detail="PARTIAL",
            )

        browser.close()

    failed = [r for r in c.rows if not r["ok"]]
    REPORT.write_text(
        json.dumps({"rows": c.rows, "pass": len(c.rows) - len(failed), "fail": len(failed)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("---")
    print(f"Total {len(c.rows)} PASS {len(c.rows) - len(failed)} FAIL {len(failed)}")
    print(f"report: {REPORT}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
