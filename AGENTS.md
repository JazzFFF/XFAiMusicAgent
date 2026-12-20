# XFAiMusicAgent — Agent 指引

## 形态

Web 能力 + **Tauri 桌面壳（Windows 首发，Wave13 已批）**。栈：React + TypeScript（`apps/web`）· FastAPI（`apps/api`）· Worker（`apps/worker`）· 桌面宿主（待实现 `apps/desktop`）。

## 文档

| 阶段 | 路径 |
|------|------|
| 立项 | `docs/initiation/2026-07-17-XFAiMusicAgent-initiation.md` |
| 需求 | `docs/requirements/2026-07-17-XFAiMusicAgent-requirements.md` |
| 设计 | `docs/design/2026-07-17-XFAiMusicAgent-design.md` |
| 原型 | `docs/design/2026-07-17-XFAiMusicAgent/mocks/index.html` |
| 计划 | `docs/plans/2026-07-17-XFAiMusicAgent-plan.md`（已确认） |

## 目录

```
apps/web/src/api/       唯一后端访问入口
apps/web/src/pages/     路由页
apps/web/src/layout/    壳与导航
apps/api/app/           BFF
apps/worker/app/        队列 + model-adapter
```

## 约定

- 前端只通过 `src/api/*` 调后端
- 侧栏命名：工程/词库/成员/制作台/音乐/歌单/正在播放/生成/歌词/乐理/版本/导出/模型/设置
- AI 运行时：`cloud` · `local` · `nvidia.nim` · `nvidia.local` · `mureka.s2`
- UI 对齐已批 mocks；不写默认单测除非用户要求

## 本地启动

```bash
# API（SQLite，无需 docker）
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8082

# Web
cd apps/web
# 端口 3082；可用 scripts/start-*.ps1
npm run dev

# 桌面源码开发（API + Web + Tauri）
.\scripts\start-desktop.ps1
# 已起前后端时：.\scripts\start-desktop.ps1 -DesktopOnly
```

演示账号：`demo@example.com` / `demo1234`（Owner）；`viewer@example.com` / `demo1234`（Viewer）。

冒烟：`cd apps/api && python scripts/smoke.py`

## 当前门禁（2026-09-11）

- 需求：**已批准**（含 PRODUCT★ Wave1）
- 视觉 v2：**已批准** · `all_docs/design/XFAiMusicAgent-visual-v2/mocks/`
- 技术设计 PRODUCT 修订：**已批准** · `all_docs/design/2026-09-06-PRODUCT-技术设计修订.md`
- Wave2：**已收口**（A/B·真MP3·离线 PASS；**CAP-GEN-10 PRODUCT PASS** · 真 MusicGen）
- Wave3：**已收口 PARTIAL** · Worker + CAP-REGEN-09；Mureka S2 deferred
- **Wave4 听歌线：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave4-听歌线-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave4-听歌线-PASS.md`（契约 7/7 · UI 6/6）  
  - 未纳入：正版 partner 全网搜（S-LIB-01）· 转换 · Mureka S2
- **Wave5 歌词线：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave5-歌词线-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave5-歌词线-PASS.md`（契约 10/10 · UI 6/6）  
  - 未纳入：全网正版搜词 · K 歌评分/LRC 主路径 · TR-CONVERT · Mureka S2  
- **Wave6 乐理线：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave6-乐理线-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave6-乐理线-PASS.md`（契约 13/13 · UI 5/5）  
  - 未纳入：拖拽段长/卷帘/试听垫 · 导出加深 · TR-CONVERT · Mureka S2  
- **Wave7 词库线：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave7-词库线-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave7-词库线-PASS.md`（契约 14/14 · UI 6/6）  
  - 未纳入：CSV/phoneme · 全网搜 · TR-CONVERT · Mureka S2  
- **Wave8 正版全网搜：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave8-正版全网搜-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave8-正版全网搜-PASS.md`（契约 16/16 · UI 7/7）  
  - 未纳入：DRM 离线 · 热榜 · 多供应商市场 · 爬取 · CONVERT · 导出加深 · Mureka S2  
- **Wave9 乐理交互+词库加深：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave9-乐理交互词库加深-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave9-乐理交互词库加深-PASS.md`（契约 18/18 · UI 6/6）  
  - 未纳入：phoneme · 人声录 · 模板市场 · APPLY-REPLACE · CONVERT · 导出加深 · Mureka S2  
- **Wave10 导出+转换+Partner LIVE+DRM+REPLACE：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-09-Wave10-导出转换Partner-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-09-Wave10-导出转换Partner-PASS.md`（契约 32/32 · UI 7/7）  
  - 未纳入：flac/多码率 · 多供应商市场 · 爬取 · 防录屏 DRM · Mureka S2  
- **Wave11 版本合并+发布运维：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-10-Wave11-合并发布-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-10-Wave11-合并发布-PASS.md`（契约 20/20 · UI 3/3）  
  - 未纳入：智能选轨 · 商店/CD · Mureka S2 · flac · 市场墙  
- **Wave12 歌单社交+播放器皮肤：已收口 PASS**（Pl-Test=S3-Auto · E1）  
  - 需求/技术/视觉：已批准 · 计划 `all_docs/plans/2026-09-10-Wave12-歌单播放器-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-10-Wave12-歌单播放器-PASS.md`（契约 24/24 · UI 8/8）  
  - 未纳入：公开社区评论 · 随机/Media Session · 皮肤商店 · 爬取 · Mureka S2  
- **Wave13 深度桌面：已收口 PASS**（Pl-Test=S3-Auto · E1）· **视觉 1:1 已对齐 mocks**  
  - CASE：`all_docs/qa/cases/2026-09-10-Wave13-深度桌面-PASS.md` · `…Wave13视觉1比1.md`  
  - mocks：`all_docs/design/XFAiMusicAgent-wave13-v1/mocks/`（UI 权威）  
  - 桌面：`apps/desktop` · 听音室 tokens（暖墨+琥珀）  
  - 未纳入：macOS · 开机自启 · 托盘全功能迷你条  
- **Wave14 听歌加深+导出+Mureka：已收口 PASS**（Pl-Test=S3-Auto · E1 · **D PARTIAL**）  
  - 计划：`all_docs/plans/2026-09-11-Wave14-听歌加深导出Mureka-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-11-Wave14-听歌加深导出Mureka-PASS.md`（契约 28/28 · UI 11/11）  
  - mocks：`all_docs/design/XFAiMusicAgent-wave14-v1/mocks/`  
  - 未纳入：托盘全功能迷你 · Mureka S2 LIVE（无钥）· EQ  
- **Wave15+16 完整创作：已收口 PASS**（Pl-Test=S3-Auto · E1 · VOCAL LIVE PARTIAL）  
  - 计划：`all_docs/plans/2026-09-11-Wave15-16-完整创作-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-11-Wave15-16-完整创作-PASS.md`（契约 34/34 · UI 11/11）  
  - mocks：`wave15-v1` · `wave16-v1`（UI 权威）· §5.M / §5.N  
  - 未纳入：MIX/MASTER/HUM · 可售 · 真人棚录 · 翻唱原曲 · VOCAL LIVE（无钥）  
- **Wave17 成片加深：已收口 PASS**（Pl-Test=S3-Auto · E1 · VOCAL LIVE PARTIAL）  
  - 计划：`all_docs/plans/2026-09-11-Wave17-成片加深-plan.md`  
  - CASE：`all_docs/qa/cases/2026-09-11-Wave17-成片加深-PASS.md`（契约 25/25 · UI 6/6）  
  - **时长语义修订（2026-09-11）：** 默认 auto，不强调 4 分钟；仅 explicit 才 ±容差验收  
  - mocks：`wave17-v1`（UI 权威）· §5.O  
  - 未纳入：MIX/MASTER/HUM · 可售 · 真人 · 翻唱 · VOCAL LIVE（无钥）  
- **音乐页视觉：实现 PASS**（2026-09-11）· mocks `library-v1` · CASE `2026-09-10-音乐页视觉1比1.md`



