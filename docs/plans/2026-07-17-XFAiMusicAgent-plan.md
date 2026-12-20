# XFAiMusicAgent S1 实现计划

**Goal:** 交付已批 P0 全集——Web AI 制作台（词·库·乐理·声）+ 多运行时（cloud / local / nvidia.nim / nvidia.local）+ DAW 导出。  
**Architecture:** React SPA → BFF → Postgres/Redis/对象存储 + Queue Worker → model-adapter（多运行时）。  
**Tech Stack:** React + TypeScript（前端）· Node 或 Python BFF（实现时二选一，默认 **FastAPI**）· PostgreSQL · Redis · S3 兼容。  
**引用设计:** `docs/design/2026-07-17-XFAiMusicAgent-design.md`（技术+视觉已批准）  
**引用需求:** `docs/requirements/2026-07-17-XFAiMusicAgent-requirements.md`  
**视觉对齐:** `docs/design/2026-07-17-XFAiMusicAgent/mocks/index.html`  
**状态:** **已确认并实现收口**（2026-07-17）→ 验证见 `docs/qa/2026-07-17-verification.md`  

---

## 需求覆盖矩阵

| REQ-ID | 摘要 | 对应 Task | 验收要点 | 状态 |
|--------|------|-----------|----------|------|
| REQ-001 | 登录与工作区 | T2 | 登录进工作区；错误不进空壳 | 纳入 |
| REQ-002 | Owner/Editor/Viewer | T2, T3 | 写接口拒 Viewer | 纳入 |
| REQ-003 | 独占编辑 | T3 | 后开只读/等待 | 纳入 |
| REQ-004 | 工程 CRUD 回流 | T4 | 列表/新建/空态/回流 | 纳入 |
| REQ-005 | AI 生成适配层 | T5, T6, T8 | Job 进度/取消/失败 | 纳入 |
| REQ-006 | 制作台主舞台 | T7 | 段落/分轨/运输 | 纳入 |
| REQ-007 | 段落重生 | T8 | 选段重生 | 纳入 |
| REQ-008 | 选区重生 | T8 | 拖选重生 | 纳入 |
| REQ-009 | 分轨重生 | T8 | 勾选轨 | 纳入 |
| REQ-010 | 变体管理 | T11 | ≥5 变体 | 纳入 |
| REQ-011 | A/B 对比 | T11 | 双变体试听 | 纳入 |
| REQ-012 | 按轨/段合并 | T11 | 合并新变体 | 纳入 |
| REQ-013 | 离线编辑试听 | T12 | 缓存可离线；生成拦截 | 纳入 |
| REQ-014 | 冲突逐项解决 | T12 | 阻止盲目同步 | 纳入 |
| REQ-015 | 导出 DAW 包 | T13 | 整曲/分轨/MIDI/元数据 | 纳入 |
| REQ-016 | 可复现快照 | T6, T8 | 快照回放+非比特明示 | 纳入 |
| REQ-017 | 关于/商用声明 | T14 | 版本号+声明 | 纳入 |
| REQ-018 | 设置偏好 | T14 | 持久化 | 纳入 |
| REQ-019 | Capability Hub | T5 | 注册表+统一 Job | 纳入 |
| REQ-020 | 歌词生成 | T9 | 分段采纳/敏感词 | 纳入 |
| REQ-021 | 歌词改写 | T9 | 按段改写 | 纳入 |
| REQ-022 | 词挂轴+词声模式 | T7, T8, T9 | lyrics/audio/both | 纳入 |
| REQ-023 | 押韵词典 | T10 | 检索+AI 扩写 | 纳入 |
| REQ-024 | 意象词典 | T10 | 插入 brief/段 | 纳入 |
| REQ-025 | 曲风词典 | T10 | 填入生成参数 | 纳入 |
| REQ-026 | Prompt/禁忌库 | T10 | CRUD+套用 | 纳入 |
| REQ-027 | 曲式建议 | T10 | 采纳改时间轴 | 纳入 |
| REQ-028 | 和弦建议 | T10 | 采纳 MIDI | 纳入 |
| REQ-029 | 旋律建议 | T10 | 采纳 MIDI | 纳入 |
| REQ-030 | 导出含歌词 | T13 | lyrics.json/lrc | 纳入 |
| REQ-031 | 歌词/词库 UI | T9, T10 | 对齐 mocks | 纳入 |
| REQ-032 | AI 体验入口 | T7, T14 | 侧栏+制作台 AI+模型页 | 纳入 |
| REQ-033 | 云端/本地/NVIDIA 双通路 | T5, T6, T14 | nim+local GPU 都要 | 纳入 |

**不在此次：** 需求 P1（听写转写/音素）、不做清单项、实时共编。无已批 P0 排除。

---

## 仓库布局（Greenfield）

```
apps/web/                 React + TS（Vite）
apps/api/                 FastAPI BFF
apps/worker/              队列消费者 + model-adapter
packages/shared/          共享类型（可选，M1 可内联 api 类型）
docs/                     已有 SDLC 文档
```

---

## 里程碑

| 里程碑 | 内容 | 出口 |
|--------|------|------|
| M1 | 脚手架、鉴权壳、侧栏导航壳（对齐 mocks） | 可登录假数据进壳 |
| M2 | 工作区/成员/锁/工程 CRUD | REQ-001～004 |
| M3 | Capability Hub + 四运行时测通骨架 | REQ-019, 033 |
| M4 | 制作台 + 生成/局部重生 | REQ-005～009, 016, 022 |
| M5 | 歌词/词库/乐理 | REQ-020～031 相关 |
| M6 | 版本 A/B/合并 | REQ-010～012 |
| M7 | 离线同步冲突 | REQ-013～014 |
| M8 | 导出 DAW+歌词、设置/关于/AI 入口收口 | REQ-015, 017, 018, 030, 032 |

---

## Task 列表

### Task 1: 脚手架与共享约定（M1）

**Files:**
- Create: `apps/web/package.json`, `apps/web/vite.config.ts`, `apps/web/src/main.tsx`, `apps/web/src/App.tsx`
- Create: `apps/web/src/styles/tokens.css`（从 mocks/tokens.css 迁移）
- Create: `apps/api/pyproject.toml` 或 `requirements.txt`, `apps/api/app/main.py`
- Create: `apps/worker/README.md`, `apps/worker/app/main.py`
- Create: `docker-compose.yml`（postgres, redis, minio）

**Steps:**
- [x] Step 1: 初始化 web/api/worker 空项目与 compose
- [x] Step 2: 前端挂路由占位与深色 tokens
- [x] Step 3: API 健康检查 `/health`
- [x] Step 4: 手动打开 web 见导航壳（对齐 mocks 侧栏分组）

**验证:** 壳可跑；无业务逻辑亦可。  
**REQ:** 导航壳服务 032  
**完成:** 2026-07-17（M1 脚手架）

---

### Task 2: 登录与工作区（M2）

**Files:**
- Create: `apps/api/app/auth/*`, `apps/api/app/workspaces/*`
- Create: `apps/web/src/api/auth.ts`, `apps/web/src/pages/LoginPage.tsx`
- Create: `apps/web/src/pages/WorkspaceLayout.tsx`

**Steps:**
- [ ] Step 1: 用户表 + JWT 登录
- [ ] Step 2: 工作区创建/列表
- [ ] Step 3: LoginPage 校验错误态（对齐 mocks 登录）
- [ ] Step 4: 手动：错密提示；成功进工作区

**验证:** REQ-001

---

### Task 3: 成员 RBAC + 编辑锁（M2）

**Files:**
- Create: `apps/api/app/members/*`, `apps/api/app/locks/*`
- Create: `apps/web/src/pages/MembersPage.tsx`
- Modify: 工程打开流程加锁

**Steps:**
- [ ] Step 1: membership role 校验中间件
- [ ] Step 2: lock acquire/release/heartbeat
- [ ] Step 3: MembersPage（对齐 mocks「成员」）
- [ ] Step 4: 手动：Viewer 写拒绝；双开第二人只读

**验证:** REQ-002, REQ-003

---

### Task 4: 工程 CRUD 与列表（M2）

**Files:**
- Create: `apps/api/app/projects/*`
- Create: `apps/web/src/pages/ProjectsPage.tsx`, `apps/web/src/api/projects.ts`

**Steps:**
- [ ] Step 1: Project CRUD API
- [ ] Step 2: 列表搜索/分页/批删 UI（对齐 mocks「工程」）
- [ ] Step 3: 空态引导新建
- [ ] Step 4: 手动：新建→离开→回流

**验证:** REQ-004

---

### Task 5: AI Capability Hub + Job 骨架（M3）

**Files:**
- Create: `apps/api/app/ai/capabilities.py`, `apps/api/app/ai/jobs.py`
- Create: `apps/worker/app/adapter/base.py`
- Create: `packages/shared` 或 `apps/web/src/types/ai.ts`

**Steps:**
- [ ] Step 1: 能力注册表（audio/lyrics/lexicon/suggest）
- [ ] Step 2: Job 入队/查状态/取消
- [ ] Step 3: Worker 消费空跑 stub
- [ ] Step 4: 手动：创建 job→进度→完成/取消

**验证:** REQ-019, REQ-005（骨架）

---

### Task 6: 多运行时 cloud / local / nvidia.nim / nvidia.local（M3）

**Files:**
- Create: `apps/api/app/ai/runtimes.py`
- Create: `apps/worker/app/adapter/cloud.py`, `local.py`, `nvidia_nim.py`, `nvidia_local.py`
- Create: `apps/web/src/pages/ModelsPage.tsx`

**Steps:**
- [ ] Step 1: 四通道配置存库 + health API
- [ ] Step 2: Worker 按 runtime 路由；不可达拒绝
- [ ] Step 3: ModelsPage 四栏测通（对齐 mocks「模型」）
- [ ] Step 4: Job/快照写 runtime+model_id
- [ ] Step 5: 手动：NIM 与本地 GPU 配置页均可保存；未测通开跑被拦

**验证:** REQ-033, REQ-016（快照字段）

---

### Task 7: 制作台时间轴 UI（M4）

**Files:**
- Create: `apps/web/src/pages/StudioPage.tsx`, `apps/web/src/components/studio/*`
- Modify: `apps/web/src/App.tsx` 路由

**Steps:**
- [ ] Step 1: 段落条/分轨/运输控件（对齐 mocks「制作台」）
- [ ] Step 2: 工具条「AI」能力选择器（REQ-032）
- [ ] Step 3: 词面板侧栏入口与段落联动高亮
- [ ] Step 4: 手动：播放定位、静音独奏、AI 入口可见

**验证:** REQ-006, REQ-022（挂接 UI）, REQ-032

---

### Task 8: 生成与局部重生（M4）

**Files:**
- Create: `apps/web/src/pages/GeneratePage.tsx`, `apps/web/src/components/studio/RegenPanel.tsx`
- Modify: `apps/api/app/ai/jobs.py`, worker audio 适配

**Steps:**
- [ ] Step 1: generate API + 运行时选择
- [ ] Step 2: regenerate：section / range / stems + mode lyrics|audio|both
- [ ] Step 3: 队列 UI/失败/离线拦截
- [ ] Step 4: 快照回放入口
- [ ] Step 5: 手动：三段重生模式；未选轨/段负面提示

**验证:** REQ-005, 007, 008, 009, 016, 022

---

### Task 9: 歌词工坊（M5）

**Files:**
- Create: `apps/api/app/lyrics/*`
- Create: `apps/web/src/pages/LyricsPage.tsx`
- Modify: worker llm 适配（nim/local）

**Steps:**
- [ ] Step 1: LyricsDocument CRUD
- [ ] Step 2: generate/rewrite jobs + 敏感词
- [ ] Step 3: LyricsPage（对齐 mocks「歌词」）
- [ ] Step 4: 采纳进变体；挂 Section
- [ ] Step 5: 手动：生成→改写→采纳；空 brief/敏感词负面

**验证:** REQ-020, 021, 022, 031

---

### Task 10: 词库 + 乐理建议（M5）

**Files:**
- Create: `apps/api/app/lexicons/*`, `apps/api/app/suggest/*`
- Create: `apps/web/src/pages/LexiconPage.tsx`, `apps/web/src/pages/SuggestPage.tsx`

**Steps:**
- [ ] Step 1: 四类词典 CRUD + 缓存检索
- [ ] Step 2: lexicon.expand job
- [ ] Step 3: form/harmony/melody suggest + accept
- [ ] Step 4: UI 对齐 mocks「词库」「乐理」
- [ ] Step 5: 手动：离线可检索缓存；AI 扩写需在线；取消采纳不写入

**验证:** REQ-023～029, 031

---

### Task 11: 版本变体 A/B/合并（M6）

**Files:**
- Create: `apps/api/app/variants/*`
- Create: `apps/web/src/pages/VersionsPage.tsx`

**Steps:**
- [ ] Step 1: 变体列表/激活/回滚
- [ ] Step 2: compare 试听
- [ ] Step 3: merge by track/section
- [ ] Step 4: 手动：≥5 变体；合并缺项不可完成

**验证:** REQ-010, 011, 012

---

### Task 12: 离线缓存与同步冲突（M7）

**Files:**
- Create: `apps/web/src/offline/idb.ts`, `apps/web/src/offline/sync.ts`
- Create: `apps/api/app/sync/*`
- Create: `apps/web/src/pages/ConflictPage.tsx`

**Steps:**
- [ ] Step 1: IndexedDB 缓存工程与词库条目
- [ ] Step 2: change-set + base_revision
- [ ] Step 3: conflict diff 字段/片段级 UI（对齐 mocks）
- [ ] Step 4: 手动：离线编辑→上线冲突逐项解决；取消保留草稿

**验证:** REQ-013, 014

---

### Task 13: 导出 DAW 包（含歌词）（M8）

**Files:**
- Create: `apps/api/app/export/*`, `apps/worker/app/export_pack.py`
- Create: `apps/web/src/pages/ExportPage.tsx`

**Steps:**
- [ ] Step 1: 打包 WAV/MP3/stems/MIDI/meta/lyrics
- [ ] Step 2: manifest 预览缺项标明
- [ ] Step 3: 签名下载 URL
- [ ] Step 4: 手动：清单含歌词；缺轨不假文件

**验证:** REQ-015, 030

---

### Task 14: 设置 / 关于 / AI 入口收口（M8）

**Files:**
- Create: `apps/web/src/pages/SettingsPage.tsx`, `apps/web/src/pages/AboutPanel.tsx`
- Modify: `StudioPage` AI 条、侧栏「模型」入口已在 T6/T7 则联调

**Steps:**
- [ ] Step 1: 偏好持久化
- [ ] Step 2: 关于版本+商用声明+非比特复现说明
- [ ] Step 3: 无运行时时 AI 引导「请先配置模型」
- [ ] Step 4: 对照 mocks 全路径手跑 J1

**验证:** REQ-017, 018, 032

---

## 风险

| 风险 | 影响 | 缓解 |
|------|------|------|
| 音乐 API Stem/MIDI 质量 | 导出成功标准 | adapter 可接后处理；缺项诚实标明 |
| NVIDIA NIM/本地环境差异 | 测通失败 | 健康检查+明确错误；能力可绑 cloud 兜底（须用户显式选） |
| 离线冲突复杂度 | 工期 | 严格按字段/片段协议，不做 OT |
| FastAPI vs Node 未终选 | 脚手架 | **默认 FastAPI**；若改 Node 须改计划文件路径 |

## 手动验证总表（实现后）

按 REQ-001～033 验收标准手跑；主路径 J1（词→曲→导出含歌词）；模型页四通道测通各至少一次（可用 stub）。

## 不在此次

- P1：听写转写、音素词典  
- 实时共编、完整 DAW、自研训练  
- 自动化单测任务  

---

## 确认

请审阅覆盖矩阵（33 条 P0 均「纳入」）。若同意，回复 **「确认计划」** 后进入 `sdlc-implementation`。
