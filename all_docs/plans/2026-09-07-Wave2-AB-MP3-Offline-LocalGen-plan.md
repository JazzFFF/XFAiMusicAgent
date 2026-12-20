# XFAiMusicAgent · Wave2 实现计划（A+B+D+F）

**Goal:** 在 Wave1 基线上交付：A/B 并排试听、真 MP3 导出、离线可播策略 UI、本地/开源整曲推理通路。  
**Architecture:** 仍为 Web(`apps/web`) → FastAPI BFF(`apps/api`) → SQLite + 本地音频目录；新增本地音乐 provider 适配（F）；导出增加转码步骤（B）。  
**Tech Stack:** React+TS · FastAPI · SQLite · 端口 3082/8082（本机亦可用 18082）  
**引用需求:** 专题 L3 · CAP-AB-03 · CAP-EXPORT-08 · CAP-AUDIO-08 · CAP-GEN-10  
**引用设计:** PRODUCT 修订 + visual v2 mocks（并排/导出/离线态屏）  
**Wave1 关系:** Wave1 GEN PRODUCT（Mureka S2）**仍挂起**；本波 **不替代** Mureka 出门，F 为并行支路。  
**范围来源:** 用户 2026-09-07 选 **A + B + D + F**  
**状态:** **已收口**（2026-09-08 UI 全链路 10/10 · CAP-GEN-10 PRODUCT=PARTIAL）  
**F-Provider:** **F1** 本机 HTTP 开源推理（MusicGen 包装服务）  
**Pl-Test:** **S3-Auto**  
**Pl-Exec:** **E1 全自动连做**（F 环境/GPU 阻塞再停问）

---

## 0. 纳入 / 不纳入

### 0.1 纳入（本波）

| 代号 | CAP | 完成定义（摘要） |
|------|-----|------------------|
| **A** | CAP-AB-03 | 版本页并排双波形 + 共享 playhead；两端 ready 才可对比 |
| **B** | CAP-EXPORT-08 | 设置要求 mp3 时产出**真** MP3（可解码为 MPEG）；禁 WAV 改后缀 |
| **D** | CAP-AUDIO-08 | 离线：已缓存资产可播；AI 生成/重生/同步拦截；UI 对齐 `studio-offline` |
| **F** | CAP-GEN-10 | `local`（或 nvidia.local）经开源/本地推理出整曲 master 入库可听 |

### 0.2 明确不纳入（本波）

| 项 | 去向 |
|----|------|
| C 重生另存新变体（CAP-REGEN-09） | 仍 deferred |
| E 多供应商市场 UI（CAP-GEN-09） | 仍 deferred |
| Mureka S2 / Wave1 GEN PRODUCT 出门 | 另线；有 Key 再跑 |
| 全功能混音、共编、GPU 大盘 | 不做/远 |

---

## 1. CAP / 任务覆盖矩阵

| CAP | Task | 验收要点 |
|-----|------|----------|
| CAP-AB-03 | T-AB2-1…2 | 并排双 lane；共享 playhead；单侧 NOT_READY 禁用对比 |
| CAP-EXPORT-08 | T-MP3-1…2 | 真转码；设置开关；失败码可读；无假扩展名 |
| CAP-AUDIO-08 | T-OFF-1…3 | 缓存索引；离线可播；AI 拦截条；viewer/弱网 |
| CAP-GEN-10 | T-LOCAL-1…3 | Provider 适配；Job→AudioAsset；未配置阻止；**禁 tone 冒充** |
| 测试 | T-W2-TEST-1…2 | 契约 + 功能全链路（扩 `ui_func_chain`） |

---

## 2. 里程碑

| M | 名称 | 依赖 | 完成定义 |
|---|------|------|----------|
| **W2-M0** | F Provider 选型钉死 | — | 用户确认 F-Provider（见 §4） |
| **W2-M1** | A 并排 A/B | — | 版本页双波形可切换/同步听 |
| **W2-M2** | B 真 MP3 | — | 导出包含可验 MP3 或诚实失败 |
| **W2-M3** | D 离线策略 UI+契约 | M1 资产缓存可并行 | 断网可播缓存；AI 拦截 |
| **W2-M4** | F 本地整曲 E2E | W2-M0 | brief→本地成片→制作台可听 |
| **W2-M5** | 验证收口 | M1–M4 | CASE 全绿或书面缺口 |

建议顺序（可并行）：**M0∥M1∥M2** → **M3** → **M4** → **M5**（F 环境重可后置）。

---

## 3. Tasks（摘要）

### A · 并排 A/B

#### T-AB2-1 — 双引擎 / 共享 playhead
- **Files:** `AudioEngine.ts`（或 `AbEngine.ts`）· `VersionsPage.tsx`
- **Steps:** 双 master buffer；seek/play 同步；Mute 各侧可选  
- **Mock:** `view-versions` 并排增强

#### T-AB2-2 — 就绪门禁
- **Steps:** 任一侧 `AUDIO_NOT_READY` → 对比运输禁用 + 文案  
- **验:** 扩功能链脚本

### B · 真 MP3

#### T-MP3-1 — 转码服务
- **Files:** `services/export_zip.py` · 新增 `services/transcode.py`
- **Steps:** 优先系统 `ffmpeg`；不可用 → `EXPORT_MP3_UNAVAILABLE` 诚实 missing（禁假后缀）  
- **依赖说明:** 本机需 ffmpeg 或文档标明降级

#### T-MP3-2 — 设置与 UI
- **Files:** `ExportPage.tsx` · `SettingsPage.tsx`
- **Steps:** export_format 含 mp3 时走转码；清单显示 ready/missing+原因

### D · 离线

#### T-OFF-1 — 缓存契约
- **Files:** `offline/idb.ts` · assets stream 缓存策略
- **Steps:** ready 资产可写入 IDB/Cache；记录 checksum

#### T-OFF-2 — Studio 离线 UI
- **Files:** `StudioPage.tsx`
- **Steps:** `offline-bar`；AI 按钮禁用；可播已缓存  
- **Mock:** `view-studio-offline`

#### T-OFF-3 — 生成/重生离线拦截
- **Files:** `GeneratePage.tsx` · client
- **Steps:** `OFFLINE_AI_BLOCKED`；与 Wave1 文案一致

### F · 本地整曲

#### T-LOCAL-1 — Provider 骨架
- **Files:** `adapter/providers/<chosen>.py` · `adapter/__init__.py`
- **Steps:** 与 Mureka 同契约 `artifacts[]`；失败码 `GEN_*`  
- **禁:** stub succeeded

#### T-LOCAL-2 — Runtime 绑定
- **Files:** `ModelsPage.tsx` · probe
- **Steps:** `local` / `nvidia.local` 测通 = 推理服务可达（非假绿）

#### T-LOCAL-3 — Job E2E
- **Steps:** 生成页选 local → 成片入库 → 制作台可听  
- **验:** 功能链 + 可闻/夹具时钟证据

### 测试

#### T-W2-TEST-1 — 契约/导出 MP3 / 离线负向
#### T-W2-TEST-2 — 扩 `ui_func_chain_wave1.py` → wave2 链（并排/离线/本地 gen）

---

## 4. F-Provider 选型（求你拍板）

| 选项 | 含义 | 前提 |
|------|------|------|
| **F1 ★** | 本机 **HTTP 开源推理**（OpenAI 兼容或 MusicGen HTTP 包装，如自建 FastAPI+MusicGen） | 你有 GPU/能起服务；我们写适配 |
| **F2** | **Replicate MusicGen**（开源模型托管） | 仍需 Replicate Key（往往好申请） |
| **F3** | **仅夹具+文档 DEFER 真推理** | 不推荐；几乎无 PRODUCT 意义 |

**建议 ★ F1**（对齐 CAP-GEN-10「本地」字面）；若无 GPU → **F2**。

---

## 5. 测试计划（Pl-Test · 求确认）

### 5.1 测什么（WHAT）

| 域 | 必测 | 负向 |
|----|------|------|
| A 并排 | 双 ready 可同步听；波形区可见 | 单侧 NOT_READY 仍开对比 |
| B MP3 | 文件头/解码非 RIFF-WAV | ffmpeg 缺失却标 ready .mp3 |
| D 离线 | 缓存可播；AI 拦截 | 离线仍开跑成功 |
| F 本地 | 真成片入库可听 | stub/tone 冒充 GEN |

### 5.2 怎么测（HOW）· 建议 ★

| 方案 | 内容 |
|------|------|
| **★ S3-Auto** | 扩功能全链路脚本 + 契约；UI 真点；观感/可听要证据 |
| S3 | 同上但更多手验 |
| S2 | 仅冒烟（**不建议**本波） |

### 5.3 Pl-Test.7 单测
默认 **A 不写单测**（与项目约定一致）。

---

## 6. Pl-Exec（求确认）

| 代号 | 含义 |
|------|------|
| **E1 ★** | 全自动连做 M0–M5（F 环境阻塞再停问） |
| **E2** | 每里程碑停一次求同意 |
| **E3** | 仅出计划，你再说开工 |

---

## 7. 风险

| 风险 | 缓解 |
|------|------|
| 无 GPU / F 起不来 | 选 F2；或 F PARTIAL 书面挂起，不挡 A/B/D |
| 无 ffmpeg | MP3 → 诚实 `EXPORT_MP3_UNAVAILABLE` |
| 与 Wave1 S2 抢精力 | Wave2 不宣称替代 Mureka PRODUCT |
| 离线缓存撑爆磁盘 | 限额 + checksum 去重 |

---

## 8. 求批回复模板

请直接回复一行，例如：

```text
确认 Wave2 计划 · F-Provider=F1 · Pl-Test=S3-Auto · Pl-Exec=E1
```

或改选项：`F2` / `E2` / `Pl-Test=S3` 等。
