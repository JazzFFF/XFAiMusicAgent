# XFAiMusicAgent · Wave1 PRODUCT 实现计划

**Goal:** 按已批 L3 + 技术设计修订，把六专题从 stub/假绿升级为 **PRODUCT 真能力**（Mureka 出声、真测通、真播放/写回/A/B/诚实导出），UI 对齐视觉 v2。  
**Architecture:** React(`apps/web`) → FastAPI BFF(`apps/api`) → SQLite + 本地对象目录；Job 后台任务；`adapter/providers/mureka` 真音乐；AudioEngine Web Audio。  
**Tech Stack:** React+TS · FastAPI · SQLite · 端口 3082/8082  
**引用设计:** `all_docs/design/2026-09-06-PRODUCT-技术设计修订.md`（已批）· 基线 `docs/design/2026-07-17-XFAiMusicAgent-design.md`  
**引用需求:** `docs/requirements/…-requirements.md` §5.A · 六专题 L3 · Wave1 冻结  
**视觉权威:** `all_docs/design/XFAiMusicAgent-visual-v2/mocks/index.html`（已批）  
**Spike:** G1=Mureka · S2 Key 验通可与 M2 并行（无 Key 时 GEN Task 不得标完成）  
**状态:** **已确认**（2026-09-06「确认 Wave1 计划 · Pl-Exec=E1」）· E1 执行中  
**进度:** M0–M5 **代码已推** · UI 手验/视觉 polish **已过** · 冒烟 22/22（无 Key）  
**M6:** **PARTIAL**（见 `all_docs/qa/cases/2026-09-07-Wave1-M6收口.md`）  
**阻塞:** **S2** 需 `MUREKA_API_KEY` → 禁标 CAP-GEN/REGEN PRODUCT  
**Pl-Exec:** **E1**（遇 Key 阻塞已停问）

---

## 0. 计划门禁锁定（求批时一并确认）

| 项 | 建议锁定（★） | 说明 |
|----|----------------|------|
| **Pl-Depth** | B（可执行拆分） | Wave1 专题深做 |
| **Pl-Test** | 沿用专题 B2.5=是 → **S3-Auto / 契约+手验 CASE**；禁仅点按钮 | 见 §测试计划 |
| **Pl-Test.7 单测** | A 不写单测（除非另命） | 默认 |
| **Pl-Visual** | 含 UI 的里程碑 **同交** mock 对齐 | 禁骨架末轮返工 |
| **Pl-Async** | Job 提交/进度轮询/取消/超时；禁半异步假成功 | T-ASYNC |
| **Pl-Concur** | 编辑锁已有；Job 串行 per-project 队列即可 | T-CONCUR |
| **Pl-DB-Perf** | 列表 LIMIT；资产查询按 project/variant | 挂 T-ASSET |
| **Pl-DB-Sec** | 参数化 SQLAlchemy；Key 不入快照明文 | 挂 T-RT / T-GEN |
| **Pl-API** | 唯一 `apps/web/src/api/*`；错误码 AUDIO/GEN/REGEN/RT/EXPORT | 各 Task |
| **Pl-UI** | B-List 已有工程列表；V-Adapt 1280/960/窄不破坏 IA | 挂 UI Tasks |
| **Pl-Comm** | Browser↔BFF HTTPS；BFF↔Mureka HTTPS；超时取消 | T-GEN / T-RT |
| **Pl-Exec** | **E1 全自动连做**（用户已确认） | 阻塞时再停问 |

**执行锁定句（已生效）：**  
「按本计划 Wave1 CAP 全量实现；测试按 §测试计划；UI 对齐 v2 mocks；无 Mureka Key 不得将 CAP-GEN/REGEN 标 PRODUCT 完成；Pl-Exec=E1。」

---

## 1. 范围

### 1.1 纳入（Wave1）

CAP-AUDIO-01…07 · CAP-GEN（Mureka）· CAP-REGEN-01…08 · CAP-AB（切换）· CAP-EXPORT（无假 mp3）· CAP-RUNTIME-01…07

### 1.2 不在此次（已冻结 / deferred）

| 项 | 去向 |
|----|------|
| A/B 并排、真 MP3、全功能混音、GPU 大盘、共编 | `all_docs/backlog/deferred.md` |
| 多供应商市场 UI | 可后 |
| CAP-GEN S2 | 有 Key 后补验；无 Key 则 GEN/REGEN 完成定义挂起 |

### 1.3 基线说明

登录/工程/成员/歌词/词库/乐理等既有 P0 **不重做**；本计划只升级 PRODUCT 真链路。若回归破坏，修回归并记 CASE。

---

## 2. CAP / REQ 覆盖矩阵

| CAP / REQ | Task | 验收要点 |
|-----------|------|----------|
| CAP-RUNTIME / REQ-096…101 | T-RT-1…3 | 真 probe；未配置非假绿；Key 掩码；绑定表 |
| CAP-AUDIO / REQ-034…051 | T-ASSET-1…3 · T-STUDIO-1…3 | AudioAsset；真播；peaks；M/S；空错 |
| CAP-GEN / REQ-052…067 | T-MUREKA-1…2 · T-GEN-1…3 | 未配置阻止；真文件入库；禁 stub succeeded |
| CAP-REGEN / REQ-068…083 | T-REGEN-1…2 | 写回 checksum；失败保留 |
| CAP-AB / REQ-084…088 | T-AB-1 | 切换真听；未就绪禁用 |
| CAP-EXPORT / REQ-089…095 | T-EXP-1…2 | 真 zip；missing 诚实；禁 tone 出门 |
| 异步 Job | T-ASYNC | 进度/取消/超时 |
| 测试 | T-TEST-1…3 | CASE + auto 断言契约 |

---

## 3. 里程碑

| M | 名称 | 依赖 | 完成定义 |
|---|------|------|----------|
| **M0** | 真 Runtime + 去假绿 | — | health 真请求；seed 不全体绿 |
| **M1** | AudioAsset + 流 | M0 可并行 | 资产 CRUD/流/checksum API |
| **M2** | Studio 真音频 UI | M1 | 对齐 mock 制作台；可播 ready 资产 |
| **M3** | Mureka + Generate | M0+M1 · **需 Key 才 PRODUCT 出门** | Job→真 wav→ready；禁 stub |
| **M4** | Regenerate 写回 | M3 | 段/选区/轨写回可验 |
| **M5** | A/B + Export | M1+M2 | 切换试听；诚实 zip |
| **M6** | 验证收口 | M3–M5 | §测试计划全绿或书面缺口 |

---

## 4. Tasks（可勾选）

### M0 · Runtime

#### T-RT-1 — 拆除假绿 health
- **Files:** Modify `apps/api/app/routers/ai.py` · `apps/api/app/seed.py` · `apps/api/app/adapter/__init__.py`（probe 辅助）
- **Steps:**
  - [ ] 删除 `healthy=True` 硬编码与假 latency
  - [ ] 实现 OpenAI 兼容 ping / 配置缺失 → `RT_NOT_CONFIGURED`（不写 healthy）
  - [ ] 错误 Key → `healthy=false` + `RT_PROBE_FAILED`
- **CAP:** CAP-RUNTIME-02/03 · **验:** SC-RT-01/02

#### T-RT-2 — Key 持久化与掩码
- **Files:** Modify `apps/api/app/models.py` · `apps/api/app/routers/ai.py` · `apps/web/src/pages/ModelsPage.tsx` · `apps/web/src/api/*`
- **Steps:**
  - [ ] 模型页可填 api_key（只提交；回显掩码）
  - [ ] 读 `MUREKA_API_KEY` 环境变量作为 cloud 音乐 Key 回退
  - [ ] 快照/日志脱敏
- **Mock:** `view-models` · **CAP:** CAP-RUNTIME-01/08

#### T-RT-3 — 能力绑定表
- **Files:** Modify `ModelsPage.tsx` · API bindings 存储（config_json 或表）
- **Steps:**
  - [ ] 生成音乐默认 → `cloud`+`mureka`
  - [ ] 不可达 runtime 开跑阻止
- **Mock:** 模型能力绑定表 · **CAP:** CAP-RUNTIME-04…07

### M1 · AudioAsset

#### T-ASSET-1 — 模型与存储
- **Files:** Modify `apps/api/app/models.py` · Create `apps/api/app/services/assets.py` · Create `apps/api/data/audio/`（gitignore）
- **Steps:**
  - [ ] `AudioAsset` 表字段对齐设计（role/checksum/ready/peaks/storage_key）
  - [ ] 落盘写文件 + checksum
  - [ ] 迁移/建表与 seed 夹具（**真实短 wav 夹具**，非作 GEN 成功冒充）
- **CAP:** CAP-AUDIO-01 · REQ-036

#### T-ASSET-2 — API
- **Files:** Create/Modify `apps/api/app/routers/assets.py` · `main.py` 挂载 · `apps/web/src/api/assets.ts`
- **Steps:**
  - [ ] `GET .../assets` · `GET .../assets/:id/stream`（Range）
  - [ ] 前端仅经 `src/api/*`
- **Pl-API** · **CAP:** CAP-AUDIO

#### T-ASSET-3 — peaks 抽取
- **Files:** Modify `apps/api/app/services/assets.py`（或 `audio_peaks.py`）
- **Steps:**
  - [ ] 从 PCM 抽 peaks_json；禁止纯装饰假波
- **CAP:** CAP-AUDIO-04

### M2 · Studio

#### T-STUDIO-1 — AudioEngine
- **Files:** Create `apps/web/src/audio/AudioEngine.ts` · Modify `StudioPage.tsx`
- **Steps:**
  - [ ] AudioContext；手势解锁；play/pause/stop/scrub/volume
  - [ ] 分轨 Gain；Mute/Solo
  - [ ] 无 ready → 禁用运输/诚实标签
- **Mock:** `view-studio` · `view-studio-unlock` · `view-studio-blocked` · **CAP:** CAP-AUDIO-02…06

#### T-STUDIO-2 — 波形与段落
- **Files:** Modify `StudioPage.tsx` · 样式 tokens 对齐 v2
- **Steps:**
  - [ ] 用 peaks 渲染；段落高亮随 playhead
- **Mock:** 制作台 · **验:** SC-AUDIO-01…05

#### T-STUDIO-3 — 离线/Viewer 态（轻量）
- **Files:** Modify `StudioPage.tsx`
- **Steps:**
  - [ ] 离线条禁用 AI；Viewer 禁写（对齐 mock）
- **Mock:** `view-studio-offline` · `view-studio-viewer`

### M3 · Mureka + Generate

#### T-MUREKA-1 — Provider
- **Files:** Create `apps/api/app/adapter/providers/mureka.py` · Modify `adapter/__init__.py`
- **Steps:**
  - [ ] Song/Instrumental 调用；下载音频字节
  - [ ] 映射 `MusicProvider.generate` → artifacts
  - [ ] **禁止** `source=stub` 写入 succeeded
- **CAP:** CAP-GEN-01…04 · Spike G1

#### T-MUREKA-2 — S2 验通脚本
- **Files:** Create `apps/api/scripts/spike_mureka_s2.py`
- **Steps:**
  - [ ] 读环境变量 Key；brief→文件→打印路径/时长
  - [ ] 无 Key → 明确退出码与 `GEN_NOT_CONFIGURED`
- **验:** Spike S2

#### T-GEN-1 — Job 成功契约
- **Files:** Modify `apps/api/app/routers/ai.py` · content generate 路径
- **Steps:**
  - [ ] succeeded 仅当 AudioAsset ready
  - [ ] 未配置 → 不入队 stub；返回 `GEN_RUNTIME_UNCONFIGURED` / `GEN_NOT_CONFIGURED`
- **CAP:** CAP-GEN-07 · **禁:** GEN_STUB

#### T-GEN-2 — Generate UI
- **Files:** Modify `GeneratePage.tsx` · `apps/web/src/api/*`
- **Steps:**
  - [ ] 进度/取消/失败码复制；非比特提示；成功「去制作台」
  - [ ] 任务历史/快照再生成入口
- **Mock:** `view-generate` · `view-gen-noconfig` · **CAP:** CAP-GEN-05…06

#### T-GEN-3 — 去 tone 冒充导出依赖
- **Files:** Modify `apps/api/app/routers/content.py` · `audio_wav.py` 用途收窄
- **Steps:**
  - [ ] 导出不得用 `make_tone_wav` 当 PRODUCT master
  - [ ] tone 仅允许标注为 fixture/dev（若保留）
- **CAP:** CAP-EXPORT-09 禁令

### M4 · Regenerate

#### T-REGEN-1 — 写回服务
- **Files:** Create `apps/api/app/services/regen.py` · Modify AI regenerate 路由 · mureka provider
- **Steps:**
  - [ ] scope section|range|stems · mode lyrics|audio|both
  - [ ] 成功更新资产 checksum；失败原件不变
- **CAP:** CAP-REGEN · **验:** SC-REGEN-01…07

#### T-REGEN-2 — UI
- **Files:** Modify `StudioPage.tsx`（面板）或 regen 路由页
- **Steps:**
  - [ ] 对齐 mock `view-regen`；负面码提示
- **Mock:** `view-regen`

### M5 · A/B + Export

#### T-AB-1 — 切换试听
- **Files:** Modify `VersionsPage.tsx` · AudioEngine 复用
- **Steps:**
  - [ ] 共享 playhead；切换 A/B；未就绪禁用
  - [ ] 并排标 W2 灰态即可
- **Mock:** `view-versions` · **CAP:** CAP-AB

#### T-EXP-1 — Manifest + zip
- **Files:** Modify `apps/api/app/routers/content.py` · Create `apps/api/app/services/export_zip.py`
- **Steps:**
  - [ ] 预览清单；打包真实文件；missing 写入 MANIFEST
  - [ ] master checksum = 资产
  - [ ] 无假 mp3
- **CAP:** CAP-EXPORT · **验:** SC-EXP-01…05

#### T-EXP-2 — Export UI
- **Files:** Modify `ExportPage.tsx`
- **Steps:**
  - [ ] 对齐 `view-export` / `view-export-pack`
- **Mock:** 导出清单与打包中

### 横切

#### T-ASYNC — Job 进度/取消/超时
- **Files:** Modify `ai.py` Job runner
- **Steps:**
  - [ ] progress 可见；cancel 不留下新成功成片；超时 `GEN_TIMEOUT`
- **Pl-Async**

#### T-CONCUR — 每工程 Job 互斥（轻）
- **Files:** Modify Job 调度
- **Steps:**
  - [ ] 同 project 生成/重生排队或拒绝并发写回冲突
- **Pl-Concur**

### 测试 Tasks

#### T-TEST-1 — API/契约 CASE
- **Files:** Create `all_docs/qa/cases/wave1-*.md` · 可选 `apps/api/scripts/verify_wave1.py`
- **Steps:**
  - [ ] checksum / ready / 未配置拒绝 / probe 失败可见
- **禁:** 仅 HTTP 200

#### T-TEST-2 — UI 手验对照 mock
- **Steps:**
  - [ ] 制作台/生成/模型/版本/导出 与 v2 屏清单走查
- **Mock 根:** `XFAiMusicAgent-visual-v2/mocks`

#### T-TEST-3 — auto.* 钩子（能自动则做）
- **Steps:**
  - [ ] 按 L3：`auto.audio.*` / `auto.gen.*` / `auto.rt.*` / `auto.export.*` 能挂的挂；不能则 CASE 手验+原因
- **Pl-Test S3-Auto**

---

## 5. 测试计划（Pl-Test）

### 5.1 测什么（WHAT）

| 域 | 必测 | 负向 |
|----|------|------|
| Runtime | 真 Key→绿+latency；错 Key→失败 | 假绿 |
| Audio | ready 可播；M/S；peaks 真 | 无资产播放成功 |
| Gen | Mureka 成功成片；未配置阻止 | stub succeeded；tone 当 GEN |
| Regen | 写回后 checksum 变；失败保留 | 无写回假成功 |
| AB | 两变体可切换出声 | 单侧未就绪仍对比成功 |
| Export | zip 含真 master；missing 诚实 | tone/假 mp3 |

### 5.2 怎么测（HOW）

- 契约脚本 + 手验 CASE +（可行）ui_sim  
- **观感/可闻：** 制作台/A/B 须 currentTime 或可闻证据，禁只点按钮  

### 5.3 锁定句

确认计划即锁定：Wave1 完成以 L3 SC-* 与上表为准；S3-Auto 不降级为仅 build。

---

## 6. 风险

| 风险 | 缓解 |
|------|------|
| 无 Mureka Key | M0–M2/M5 可推进；M3/M4 PRODUCT 出门挂起 |
| Mureka API 形状变化 | T-MUREKA 隔离；文档钉版本 |
| 假绿回潮 | T-TEST-1 断言；CR 禁 hardcode healthy |
| 范围膨胀到 W2 | 冻结表；deferred |

---

## 7. 不在此次 → backlog

见 `all_docs/backlog/deferred.md`（本回合创建/更新）。

---

## 8. 确认

- **已确认：** 2026-09-06「确认 Wave1 计划 · Pl-Exec=E1」
- 实现中：按 E1 连做 M0→M6；无 Key 时 M3/M4 PRODUCT 出门挂起并明示。
