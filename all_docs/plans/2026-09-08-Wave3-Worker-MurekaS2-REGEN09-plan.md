# XFAiMusicAgent · Wave3 实现计划（Worker → Mureka S2 → C）

**Goal:** 先落地真 Worker 队列消费；再以 Key 跑通 Mureka 云端 GEN PRODUCT（S2）；再交付重生另存新变体（CAP-REGEN-09）。  
**Architecture:** Web → FastAPI BFF（`apps/api`）→ **SQLite `jobs` 表为队列源** → **独立 `apps/worker` 进程认领/执行**（可 Redis 后续增强；本波默认 **DB claim**，免强制 Docker Redis）；model-adapter 仍在 worker 侧调用（复用 api 包或共享调用）。  
**Tech Stack:** 既有 React+TS · FastAPI · SQLite · 可选 Redis（本波非硬依赖）  
**引用需求:** CAP-GEN-08（队列）· CAP-GEN（云端 Mureka）· CAP-REGEN-09  
**引用设计:** PRODUCT 技术设计修订 · Spike S-GEN  
**范围来源:** 用户 2026-09-08「开 Wave3 · C · 有 Key 跑 Mureka S2 · **先做 Worker**」  
**状态:** **已收口 PARTIAL**（2026-09-08 用户选「跳过 S2」）  
**进度:** W3-M1 **PASS** · W3-M3 **PASS**（local）· W3-M2 **跳过/deferred** · W3-M4 **PARTIAL**  
**Pl-Test:** **S3-Auto**  
**Pl-Exec:** **E1**（原序 Worker→S2→C；S2 经用户确认本波不做）

---

## 0. 纳入 / 不纳入

### 0.1 纳入（本波）

| 代号 | CAP / 目标 | 完成定义（摘要） |
|------|------------|------------------|
| **W** Worker | CAP-GEN-08 真消费 | 独立进程从队列认领 `queued` Job → 执行 → `succeeded/failed`；API 可切「仅入队不自跑」 |
| **S2** Mureka | 云端 CAP-GEN PRODUCT | Key 下 spike + UI/契约：cloud brief→成片→制作台可听；禁 stub |
| **C** | CAP-REGEN-09 | 重生可选「另存为新变体」；默认行为可配置；失败不脏写 |

### 0.2 明确不纳入

| 项 | 去向 |
|----|------|
| E 多供应商市场 UI（CAP-GEN-09） | 仍 deferred |
| 全功能混音 / 共编 | 不做 |
| Redis 集群 / K8s 运维大盘 | 远 |
| CAP-REGEN-10 stub 写回成功 | **禁止** |

### 0.3 执行顺序（用户钉死）

1. **Worker**  
2. **Mureka S2**（你有 Key；**勿把完整 Key 贴聊天**，写入 `apps/api/.env`）  
3. **C 另存变体**

---

## 1. CAP / 任务覆盖矩阵

| CAP / 目标 | Task | 验收要点 |
|------------|------|----------|
| CAP-GEN-08 | T-W-1…4 | worker 进程可跑；认领互斥；API 开关；冒烟 Job 经 worker 成功 |
| 云端 GEN PRODUCT | T-S2-1…3 | spike exit 0；cloud 测通；UI/契约成片可听 |
| CAP-REGEN-09 | T-C-1…3 | input 开关；新 Variant + 资产；UI；旧变体未勾选轨不变 |
| 测试 | T-W3-TEST-1…2 | 契约 + UI 链（Worker 路径 / S2 / 另存） |

---

## 2. 里程碑

| M | 名称 | 依赖 | 完成定义 |
|---|------|------|----------|
| **W3-M0** | 计划确认 | — | Pl-Test / Pl-Exec 锁定 |
| **W3-M1** | Worker 真队列 | M0 | 独立 worker 消费 Job；API 可委托 |
| **W3-M2** | Mureka S2 | M0（可与 M1 后） | 云端 PRODUCT 证据 |
| **W3-M3** | C 另存变体 | M0 | CAP-REGEN-09 出门 |
| **W3-M4** | 验证收口 | M1–M3 | CASE 全绿或书面 PARTIAL |

---

## 3. Tasks（摘要）

### W · Worker（先做）

#### T-W-1 — DB 认领协议
- **Files:** `apps/api/app/models.py`（可选 `claimed_by`/`claimed_at`）· `services/job_queue.py`（新）
- **Steps:** `claim_next()`：`queued`→`running` 原子更新（SQLite 短事务）；心跳/超时回收（可选简化：进程崩溃靠手工/超时重置）
- **禁:** 假成功

#### T-W-2 — 抽出执行核
- **Files:** 从 `routers/ai.py` `_complete_job` 抽到 `services/job_runner.py`
- **Steps:** API BackgroundTasks 与 Worker **共用同一 runner**；行为与 Wave2 一致

#### T-W-3 — Worker 进程
- **Files:** `apps/worker/app/main.py` · `requirements.txt` · README
- **Steps:** 循环 claim → runner → sleep；环境变量 `API_DATABASE_URL` / 共享 DB 路径；启动脚本 `scripts/start-worker.ps1`
- **依赖:** 与 API **同一 SQLite 文件**（本波）

#### T-W-4 — API 委托模式
- **Files:** `ai.py` create_job · `.env.example` `JOB_EXECUTOR=api|worker`
- **Steps:** `worker` 时只入队不 `BackgroundTasks`；`api` 保持兼容默认

### S2 · Mureka（有 Key）

#### T-S2-1 — 环境
- **Steps:** 用户本地设 `MUREKA_API_KEY`（不入库、不贴聊天）
- **验:** `python scripts/spike_mureka_s2.py` exit 0 + 产出文件

#### T-S2-2 — cloud 测通 + Job
- **Steps:** 模型页 cloud 保存 Key/测通；生成 runtime=cloud
- **验:** Job succeeded · source=mureka · asset ready

#### T-S2-3 — UI 链证据
- **Files:** `scripts/ui_func_chain_mureka_s2.py`（或扩既有）
- **验:** 制作台可听截图/报告

### C · CAP-REGEN-09

#### T-C-1 — 契约
- **Files:** `services/regen.py` · `ai.py` input
- **Steps:** `save_as_new_variant: bool`；true 时创建 Variant，资产写入新 `variant_id`；false 保持就地 upsert
- **禁:** 失败半写入

#### T-C-2 — UI
- **Files:** `GeneratePage.tsx`（regen 模式）
- **Steps:** 开关「另存为新变体」；成功提示含新变体入口

#### T-C-3 — 验收
- **Steps:** 旧变体 checksum 未勾选轨不变；新变体可 A/B

### 测试

#### T-W3-TEST-1 — Worker 契约：入队 → worker 消费 → succeeded
#### T-W3-TEST-2 — S2 UI 链 + C 另存链（S3-Auto）

---

## 4. 测试计划（Pl-Test · 求确认）

### 4.1 测什么（WHAT）

| 域 | 必测 | 负向 |
|----|------|------|
| Worker | 独立进程消费成功 | API=`worker` 时无 BackgroundTasks 仍能完成；双 worker 不双跑同一 job（认领） |
| S2 | spike+cloud 成片可听 | 无 Key → GEN_NOT_CONFIGURED；禁 stub |
| C | 另存开 → 新变体；关 → 覆盖 | 失败保留原资产 |

### 4.2 怎么测（HOW）· 建议 ★

| 方案 | 内容 |
|------|------|
| **★ S3-Auto** | 契约脚本 + Playwright UI 链；S2/观感要证据 |
| S3 | 同上+更多手验 |
| S2 | 仅冒烟（不建议本波） |

### 4.3 Pl-Test.7 单测
默认 **A 不写单测**。

---

## 5. Pl-Exec（求确认）

| 代号 | 含义 |
|------|------|
| **E1 ★** | 按序连做 M1→M2→M3→M4（S2 余额/Key 无效再停问） |
| E2 | 每里程碑停一次 |
| E3 | 仅计划，再说开工 |

---

## 6. 风险

| 风险 | 缓解 |
|------|------|
| SQLite 多进程写锁 | 短事务 claim；文档注明单机；后续可换 Redis |
| Mureka 扣费 | 用户已知收费；spike 少次；勿循环压测 |
| Worker 与 API 代码重复 | 抽 `job_runner` 共用 |
| C 与现有 A/B | 新变体接 Versions 页既有流 |

---

## 7. 求批回复模板

请直接回复一行，例如：

```text
确认 Wave3 计划 · Pl-Test=S3-Auto · Pl-Exec=E1
```

或改：`E2` / `Pl-Test=S3` 等。

**Key：** 确认后请把 `MUREKA_API_KEY` 写入 `apps/api/.env`（**不要发到聊天**）；Worker 阶段不需要 Key。
