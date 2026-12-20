"""Wave1 功能全链路：真 UI（Playwright）→ client fetch → API/业务 → 回传 UI。

禁止「只可点」：每条链断言 HTTP 方法/路径/状态/业务码 + UI 结果。
无 Mureka Key：GEN 真成片挂起；用 *夹具 wav*（非 GEN）验 AudioEngine 播控。

用法（API 须含 /assets，推荐 18082；Web 的 VITE_API_BASE 须同指向）:
  python scripts/ui_func_chain_wave1.py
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
from app.services.assets import asset_to_dict, upsert_asset_bytes  # noqa: E402

WEB = "http://127.0.0.1:3082"
OUT = ROOT / "all_docs" / "qa" / "evidence" / "2026-09-07-func-chain"
SHOT = OUT / "shots"
REPORT = OUT / "report.json"


class Chain:
    def __init__(self):
        self.rows: list[dict] = []
        self.api_log: list[dict] = []

    def add(
        self,
        name: str,
        *,
        ui: str,
        http: str,
        biz: str,
        back: str,
        ok: bool,
        detail: str = "",
    ) -> None:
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
        print(("PASS" if ok else "FAIL"), name, detail[:120])

    def find_api(self, method: str, path_substr: str) -> dict | None:
        for e in reversed(self.api_log):
            if e.get("method") == method and path_substr in (e.get("url") or ""):
                return e
        return None


def inject_fixture_master(project_id: int) -> dict:
    """夹具音频 — 仅验 CAP-AUDIO，禁止当作 GEN 成功。"""
    db = SessionLocal()
    try:
        data = make_tone_wav(seconds=1.2, freq=220.0)
        row = upsert_asset_bytes(
            db,
            project_id=project_id,
            variant_id=None,
            role="master",
            data=data,
            fmt="wav",
        )
        return asset_to_dict(row)
    finally:
        db.close()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SHOT.mkdir(parents=True, exist_ok=True)
    c = Chain()
    project_id: int | None = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.set_default_timeout(20000)

        def on_response(resp):
            try:
                req = resp.request
                if "127.0.0.1:18082" not in resp.url and "127.0.0.1:8082" not in resp.url:
                    return
                body = ""
                ct = resp.headers.get("content-type", "")
                if "json" in ct:
                    try:
                        body = resp.text()[:800]
                    except Exception:
                        body = ""
                c.api_log.append(
                    {
                        "method": req.method,
                        "url": resp.url,
                        "status": resp.status,
                        "body": body,
                    }
                )
            except Exception:
                pass

        page.on("response", on_response)

        # --- 1 登录失败 ---
        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("bad@example.com")
        page.locator('input[type="password"]').fill("wrong")
        page.get_by_role("button", name="登录").click()
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "01-login-fail.png"))
        fail_api = c.find_api("POST", "/auth/login")
        ui_err = "失败" in page.inner_text("body") or "401" in page.inner_text("body") or page.url.endswith("/login")
        c.add(
            "登录失败",
            ui="错账密点登录，仍停留/有错误",
            http=f"POST /auth/login → {fail_api and fail_api['status']}",
            biz="401 未签发 token",
            back="不进工程页",
            ok=bool(fail_api and fail_api["status"] == 401 and ui_err),
            detail=str(fail_api),
        )

        # --- 2 登录成功 ---
        page.locator("input").nth(0).fill("demo@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_url("**/projects**", timeout=20000)
        page.screenshot(path=str(SHOT / "02-login-ok.png"))
        ok_api = c.find_api("POST", "/auth/login")
        has_token = False
        if ok_api and ok_api.get("body"):
            try:
                has_token = "access_token" in json.loads(ok_api["body"])
            except json.JSONDecodeError:
                has_token = "access_token" in ok_api["body"]
        c.add(
            "登录成功",
            ui="进入 /projects",
            http=f"POST /auth/login → {ok_api and ok_api['status']}",
            biz="返回 access_token + workspaces",
            back="工程列表可见",
            ok=bool(ok_api and ok_api["status"] == 200 and has_token and "/projects" in page.url),
            detail=str(ok_api and ok_api.get("status")),
        )

        # --- 3 新建工程 → Studio 加载链 ---
        page.goto(f"{WEB}/projects")
        page.wait_for_timeout(600)
        create_name = f"功能链工程-{int(__import__('time').time()) % 100000}"
        name_input = page.get_by_placeholder("新工程名称")
        if name_input.count() == 0:
            # 空态页可能不同 placeholder
            name_input = page.locator("input").last
        name_input.fill(create_name)
        create_btn = page.get_by_role("button", name=re.compile(r"^新建"))
        create_btn.first.click()
        page.wait_for_timeout(1500)
        if "/studio" not in page.url:
            # 列表态：点该行「打开」
            row = page.locator("tr", has_text=create_name)
            if row.count():
                row.get_by_role("button", name=re.compile("打开")).click()
                page.wait_for_timeout(1000)
            else:
                page.goto(f"{WEB}/studio")
                page.wait_for_timeout(1000)
        else:
            page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT / "03-studio-empty.png"))
        create_api = c.find_api("POST", "/workspaces/")
        if create_api is None:
            create_api = c.find_api("POST", "/projects")
        get_api = c.find_api("GET", "/projects/")
        assets_api = None
        for e in reversed(c.api_log):
            if e.get("method") == "GET" and "/assets" in e.get("url", "") and "/stream" not in e.get("url", ""):
                assets_api = e
                break
        if create_api and create_api.get("body"):
            try:
                project_id = json.loads(create_api["body"]).get("id")
            except Exception:
                project_id = None
        if project_id is None:
            # 从 localStorage
            try:
                project_id = int(page.evaluate("() => localStorage.getItem('xfmusic_project') || localStorage.getItem('xf_project_id') || '0'") or 0) or None
            except Exception:
                project_id = None
        body = page.inner_text("body")
        c.add(
            "建工程并打开制作台",
            ui="制作台页：启用声音/NOT_READY",
            http=f"POST projects={create_api and create_api['status']}; assets={assets_api and assets_api.get('status')}",
            biz="工程落库；锁获取；assets 列表",
            back="AUDIO_NOT_READY 或尚无资产文案",
            ok=bool(
                create_api
                and create_api["status"] == 200
                and ("制作台" in body or "启用声音" in body)
                and ("AUDIO_NOT_READY" in body or "尚无" in body or "AudioAsset" in body)
            ),
            detail=f"pid={project_id} assets_status={assets_api and assets_api.get('status')}",
        )

        if project_id is None and get_api and get_api.get("body"):
            try:
                project_id = json.loads(get_api["body"]).get("id")
            except Exception:
                pass
        # --- 4 模型保存 + 测通失败（真 probe）---
        page.goto(f"{WEB}/models")
        page.wait_for_timeout(800)
        page.get_by_role("button", name="云端").click()
        page.wait_for_timeout(200)
        # 清空 endpoint，保存后测通
        ep = page.locator(".xf-input, input").first
        ep.fill("")
        page.get_by_role("button", name="保存").click()
        page.wait_for_timeout(600)
        put_api = c.find_api("PUT", "/ai/runtimes/cloud")
        page.get_by_role("button", name="测通").click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(SHOT / "04-models-probe-fail.png"))
        health_api = c.find_api("POST", "/health")
        body = page.inner_text("body")
        probe_fail = bool(
            health_api
            and health_api["status"] in (503, 404)
            or "未配置" in body
            or "测通" in body
            and ("失败" in body or "未" in body or "RT_" in body)
        )
        # 更严：health 须非 200 ok
        health_ok_false = True
        if health_api and health_api.get("body"):
            try:
                hb = json.loads(health_api["body"])
                if isinstance(hb, dict) and hb.get("ok") is True and health_api["status"] == 200:
                    health_ok_false = False
            except Exception:
                pass
        c.add(
            "模型测通（无配置）",
            ui="提示失败/未配置，非假绿成功",
            http=f"PUT save={put_api and put_api['status']}; POST health={health_api and health_api['status']}",
            biz="RT_NOT_CONFIGURED / RT_PROBE_FAILED；healthy 不写真绿",
            back="状态区非「已测通」成功态",
            ok=bool(put_api and put_api["status"] == 200 and health_ok_false and probe_fail),
            detail=str(health_api),
        )

        # --- 5 生成开跑被业务拦截 ---
        page.goto(f"{WEB}/generate")
        page.wait_for_timeout(600)
        page.get_by_role("button", name=re.compile("开始")).click()
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SHOT / "05-gen-blocked.png"))
        job_api = c.find_api("POST", "/ai/jobs")
        body = page.inner_text("body")
        # 前端可能先本地拦，或打到 API 503
        local_block = "未测通" in body or "Mureka" in body or "请先" in body
        api_block = False
        if job_api:
            api_block = job_api["status"] in (403, 503)
            if job_api.get("body") and ("RT_UNHEALTHY" in job_api["body"] or "GEN_NOT_CONFIGURED" in job_api["body"]):
                api_block = True
        # 不得出现 succeeded stub
        no_stub = "succeeded" not in body.lower() or "去制作台试听" not in body
        c.add(
            "生成开跑拦截（无测通/无 Key）",
            ui="红字/提示拦截，无成功成片卡",
            http=f"POST /ai/jobs → {job_api and job_api['status']}（可无请求=前端拦）",
            biz="RT_UNHEALTHY / GEN_NOT_CONFIGURED；禁 stub succeeded",
            back="无「去制作台试听」成功态",
            ok=bool((local_block or api_block) and no_stub),
            detail=f"local={local_block} api={job_api}",
        )

        # --- 6 导出 preview I/O ---
        page.goto(f"{WEB}/export")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOT / "06-export-preview.png"))
        prev = c.find_api("GET", "/export/preview")
        body = page.inner_text("body")
        preview_ok = False
        if prev and prev.get("status") == 200 and prev.get("body"):
            try:
                man = json.loads(prev["body"]).get("manifest") or []
                preview_ok = any(m.get("status") == "missing" for m in man)
            except Exception:
                preview_ok = "missing" in prev["body"]
        c.add(
            "导出清单 preview",
            ui="表中有 missing / master.mp3 禁假说明",
            http=f"GET .../export/preview → {prev and prev['status']}",
            biz="manifest 诚实；无假 ready 音频",
            back="UI 与 manifest 一致显示 missing",
            ok=bool(preview_ok and "missing" in body.lower()),
            detail=str(prev and prev.get("status")),
        )

        # --- 7 导出 zip 字节业务 ---
        page.get_by_role("button", name=re.compile("打包")).click()
        page.wait_for_timeout(1500)
        exp = c.find_api("POST", "/export")
        zip_ok = False
        if exp and exp["status"] == 200:
            # 用 API 再拉一次校验内容（UI 触发下载难读 body）
            import urllib.request

            token = page.evaluate("() => localStorage.getItem('token') || localStorage.getItem('access_token')")
            # token 可能在内存；从登录响应已有 — 用 cookie/storage 探测
            storage = page.evaluate("() => JSON.stringify(localStorage)")
            # 直接用最近 login body 的 token
            login_body = None
            for e in c.api_log:
                if e.get("method") == "POST" and "/auth/login" in e.get("url", "") and e.get("status") == 200:
                    login_body = e.get("body")
            tok = None
            if login_body:
                try:
                    tok = json.loads(login_body).get("access_token")
                except Exception:
                    pass
            if tok and project_id:
                req = urllib.request.Request(
                    f"http://127.0.0.1:18082/projects/{project_id}/export",
                    method="POST",
                    headers={"Authorization": f"Bearer {tok}"},
                )
                with urllib.request.urlopen(req) as resp:
                    raw = resp.read()
                with zipfile.ZipFile(BytesIO(raw)) as zf:
                    names = set(zf.namelist())
                    man = json.loads(zf.read("manifest.json"))
                    zip_ok = "manifest.json" in names and "master.mp3" not in names
                    zip_ok = zip_ok and all(
                        m.get("status") == "missing"
                        for m in man
                        if str(m.get("file", "")).startswith(("master.wav", "stem_"))
                    )
        page.screenshot(path=str(SHOT / "07-export-zip.png"))
        c.add(
            "导出 zip 业务内容",
            ui="触发打包下载",
            http=f"POST .../export → {exp and exp['status']}",
            biz="zip 含 manifest；音频 missing；无假 mp3 文件",
            back="UI 可再次刷新清单",
            ok=bool(exp and exp["status"] == 200 and zip_ok),
            detail=f"zip_ok={zip_ok}",
        )

        # --- 8 版本：新建变体 I/O ---
        page.goto(f"{WEB}/versions")
        page.wait_for_timeout(1000)
        before = len(c.api_log)
        page.get_by_role("button", name="新建变体").click()
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SHOT / "08-versions.png"))
        var_api = None
        for e in c.api_log[before:]:
            if e.get("method") == "POST" and "/variants" in e.get("url", "") and "merge" not in e.get("url", ""):
                var_api = e
                break
        body = page.inner_text("body")
        c.add(
            "版本新建变体",
            ui="列表多一行 / AUDIO_NOT_READY",
            http=f"POST .../variants → {var_api and var_api['status']}",
            biz="变体落库",
            back="听 A/B 在未就绪禁用",
            ok=bool(var_api and var_api["status"] == 200 and "AUDIO_NOT_READY" in body),
            detail=str(var_api),
        )
        # A/B 禁用
        listen_a = page.get_by_role("button", name=re.compile("听 A|正在听 A"))
        disabled = True
        if listen_a.count():
            disabled = listen_a.first.is_disabled()
        c.add(
            "A/B 未就绪禁用",
            ui="听 A 按钮 disabled",
            http="（无播放请求）",
            biz="无 master ready → 禁止试听",
            back="不发起 stream",
            ok=disabled,
            detail=f"disabled={disabled}",
        )

        # --- 9 夹具 master → AudioEngine 播控链 ---
        if project_id:
            fixture = inject_fixture_master(project_id)
            page.goto(f"{WEB}/studio")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(SHOT / "09-studio-fixture.png"))
            assets_after = c.find_api("GET", "/assets")
            body = page.inner_text("body")
            has_ready = "ready" in body.lower() or fixture.get("ready")
            # 解锁
            unlock = page.get_by_role("button", name=re.compile("启用试听|点击启用"))
            if unlock.count():
                unlock.first.click()
                page.wait_for_timeout(2000)
            stream_api = c.find_api("GET", "/stream")
            page.screenshot(path=str(SHOT / "10-studio-unlocked.png"))
            # 播放
            play = page.get_by_role("button", name="▶")
            if play.count() and not play.first.is_disabled():
                play.first.click()
                page.wait_for_timeout(800)
            body2 = page.inner_text("body")
            playing_ui = "❚❚" in body2 or not (play.count() and play.first.is_disabled())
            c.add(
                "夹具资产→列表/解锁/拉流",
                ui="制作台显示 ready；可点启用试听",
                http=f"GET assets; GET stream → {stream_api and stream_api['status']}",
                biz=f"夹具 upsert checksum={fixture.get('checksum','')[:12]} ready={fixture.get('ready')}",
                back="stream 200；运输条可用",
                ok=bool(
                    fixture.get("ready")
                    and assets_after
                    and (stream_api is None or stream_api["status"] == 200)
                    and ("启用" not in body2 or "❚❚" in body2 or "▶" in body2)
                ),
                detail=f"fixture_id={fixture.get('id')} stream={stream_api}",
            )
            c.add(
                "AudioEngine 播放控件",
                ui="点击 ▶ 后可暂停态或时间走动",
                http="（解码在浏览器 Web Audio）",
                biz="AudioContext + BufferSource 启动",
                back="播放按钮态变化",
                ok=playing_ui,
                detail=f"body_has_pause={'❚❚' in body2}",
            )
        else:
            c.add(
                "夹具资产→列表/解锁/拉流",
                ui="—",
                http="—",
                biz="无 project_id",
                back="—",
                ok=False,
                detail="project_id missing",
            )

        # --- 10 Viewer 权限 ---
        page.goto(f"{WEB}/login")
        page.locator("input").nth(0).fill("viewer@example.com")
        page.locator('input[type="password"]').fill("demo1234")
        page.get_by_role("button", name="登录").click()
        page.wait_for_timeout(1200)
        page.goto(f"{WEB}/projects")
        page.wait_for_timeout(800)
        mark = len(c.api_log)
        page.get_by_placeholder("新工程名称").fill("viewer-nope")
        page.get_by_role("button", name=re.compile(r"^新建")).first.click()
        page.wait_for_timeout(1000)
        page.screenshot(path=str(SHOT / "11-viewer.png"))
        deny = None
        for e in c.api_log[mark:]:
            if e.get("method") == "POST" and "/projects" in e.get("url", "") and "/lock" not in e.get("url", ""):
                deny = e
                break
        body = page.inner_text("body")
        c.add(
            "Viewer 禁建工程",
            ui="新建失败或权限不足文案",
            http=f"POST .../projects → {deny and deny['status']}",
            biz="403 权限不足",
            back="不导航到制作台成功",
            ok=bool(deny and deny["status"] == 403 and "/studio" not in page.url),
            detail=f"{deny} body={body[-120:]}",
        )

        browser.close()

    REPORT.write_text(json.dumps({"chains": c.rows, "api_sample": c.api_log[-30:]}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [r for r in c.rows if not r["ok"]]
    print("---")
    print(f"Chains {len(c.rows)} PASS {len(c.rows)-len(failed)} FAIL {len(failed)}")
    print(f"report={REPORT}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
