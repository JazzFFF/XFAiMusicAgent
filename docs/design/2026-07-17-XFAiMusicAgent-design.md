# 技术设计：XFAiMusicAgent（S1）

> 状态：**技术设计已批准（基线 2026-07-17 + PRODUCT Wave1 修订 2026-09-06）· 视觉 v2 已批准**  
> 引用需求：`docs/requirements/2026-07-17-XFAiMusicAgent-requirements.md`（已批准含 PRODUCT★包）  
> **PRODUCT 修订权威：** `all_docs/design/2026-09-06-PRODUCT-技术设计修订.md`（**已批准**）  
> 缺口分析：`docs/design/2026-07-17-AI-capability-gap-analysis.md`  
> 视觉权威：`all_docs/design/XFAiMusicAgent-visual-v2/mocks/index.html`（历史 mocks 仅参考）  
> 下一阶段：Spike → Wave1 计划 → 实现  
> 形态：**Web** · 安全：secure-dev-checklist（Web）

---

## 1. 方案对比与推荐

| 方案 | 结构 | 优点 | 缺点 |
|------|------|------|------|
| **A. BFF + 队列 Worker** ★推荐 | React SPA → API Gateway/BFF → 领域服务；生成任务进队列由 Worker 调模型适配层 | 生成耗时长解耦；适配层可换供应商；易扩容 | 组件多，运维略重 |
| B. 单体 API | React → 单一后端同步/异步生成 | 实现快 | 长任务拖垮请求；难隔离模型故障 |
| C. 全 Serverless | SPA → 函数 + 托管队列 | 弹性 | 冷启动、本地缓存/冲突协议更难控 |

**推荐 A：** 匹配「不赶工期但要扎实」、混合模型适配、生成队列与失败恢复（REQ-005）。

---

## 2. 架构与模块划分

```
[Browser: React SPA]
  studio · lyrics · lexicon · suggest · generate · …
  api/ · offline/
        │ HTTPS + Bearer
        ▼
[API Gateway / BFF]
  auth · rbac · lock · projects · versions · sync · export
  · ai-capabilities（Hub）· lyrics · lexicons · suggest
        │
        ├─► [Postgres] 元数据 / 歌词 / 词库 / 变体 / 快照 / 锁
        ├─► [Object Storage] 音频 / MIDI / 导出包
        └─► [Queue] audio.* / lyrics.* / lexicon.expand / suggest.* / export
                    │
                    ▼
              [Worker] model-adapter（多运行时）
                 ├─ cloud   第三方云端音乐/LLM API
                 ├─ local   本地/内网推理端点（GPU 主机、OpenAI 兼容 API 等）
                 └─ nvidia  NVIDIA 模型通道（NIM / NGC / TensorRT 推理，见 §2.1）
                      │
                      ├─ music.* 音频能力
                      └─ llm.*   词/词典/结构·和弦·旋律
```

**前端模块：** 原有 + `lyrics` · `lexicon` · `suggest` · `ai-hub` · `models`（模型与运行时）

**后端模块：** 原有 + `ai-capabilities` · `lyrics` · `lexicons` · `suggest` · `model-runtime` + adapter **多 provider**

### 2.1 AI 体验入口（用户从哪用）

| 入口 | 菜单位置 | 体验什么 |
|------|----------|----------|
| **生成** | 创作 → 生成 | 文生曲、词+曲、任务队列；可选本次运行时 |
| **歌词** | 创作 → 歌词 | 生成/改写歌词 |
| **乐理** | 创作 → 乐理 | 曲式/和弦/旋律建议 |
| **词库** | 工作区 → 词库 | 检索 + **AI 扩写** |
| **制作台工具条** | 创作 → 制作台 | 「AI」快捷钮：打开能力选择器（生成/歌词/乐理/局部重生） |
| **模型** | 系统 → 模型 | 配置/切换 **云端 · 本地 · NVIDIA**，测通、默认绑定能力 |

> 纯 Web 下「本地模型」= 浏览器连到用户/工作室提供的 **本地或内网推理服务**（含本机 NVIDIA GPU 上的 NIM/兼容 API），不是把大模型塞进浏览器。

### 2.2 运行时与 NVIDIA 接入策略

| 运行时 | 含义 | 适配方式 |
|--------|------|----------|
| `cloud` | 公有云音乐/LLM API | HTTPS + Key；默认快速通路 |
| `local` | 用户指定 base URL（OpenAI 兼容或自定义） | 工作区配置；健康检查；可选仅内网 |
| `nvidia` | NVIDIA 双通路（用户确认 **C**） | 见下表 |

**NVIDIA 双通路（已锁定 C）：**

| 子通道 | 代号 | 说明 |
|--------|------|------|
| NIM | `nvidia.nim` | NVIDIA NIM 云端或可部署微服务（OpenAPI/gRPC） |
| 本地 GPU | `nvidia.local` | 本机/内网 NVIDIA GPU：TensorRT / TensorRT-LLM / 自托管兼容 API（可与 NGC 模型配合） |

能力绑定示例：`lyrics.generate → nvidia.nim|llama-3.1` 或 `nvidia.local|trt-llm`；`audio.generate → cloud|music-api`。  
每次 Job 记录 `runtime`（含子通道）+ `model_id` 写入快照（可复现）。  
「模型」页须分栏：**云端 · 本地（通用）· NVIDIA NIM · NVIDIA 本地 GPU**（后两者同属 nvidia 运行时族）。

---

## 3. 技术栈与运行时（门禁节）

| 层 | 选型倾向 |
|----|----------|
| 前端 | React + TypeScript；状态：按领域 hooks；音频：Web Audio |
| UI | 可用组件库，**必须按视觉稿重定制**（U4=B） |
| BFF | Node（Nest/Fastify）或 Python（FastAPI）— 实现阶段二选一，接口契约不变 |
| DB | PostgreSQL |
| 缓存/锁 | Redis（编辑锁、队列辅助） |
| 对象存储 | S3 兼容 |
| 队列 | Redis Stream / SQS / 等价 |
| AI 运行时 | **cloud / local / nvidia**；NVIDIA 优先 NIM；本地为内网/本机推理 endpoint |
| 部署 | 容器化 BFF/Worker；浏览器 Chrome/Edge P0 |

---

## 4. 数据与存储（门禁节）

### 4.1 云端权威（Postgres 逻辑实体）

| 实体 | 要点 |
|------|------|
| User / Workspace / Membership | role: owner \| editor \| viewer |
| Project | bpm, key, style, current_variant_id |
| Variant | name, parent, snapshot_ref, created_at |
| Timeline / Section | 段落起止、标签 |
| StemAsset | type: drums/bass/vocals/other；存储 URI |
| MidiAsset | 类型：melody \| chords（至少一种） |
| GenerationSnapshot | params, seed, request_payload, capability_id, **runtime**, **model_id** |
| ModelRuntimeConfig | workspace 级 cloud/local/nvidia 配置与健康状态 |
| EditLock | project_id, user_id, expires_at |
| Job | type, capability_id, runtime, model_id, status, error_code, progress |
| LyricsDocument | project/variant 级；按 section 分片；lang；rhyme_scheme |
| LexiconEntry | workspace 级；kind: rhyme\|imagery\|genre\|prompt；tags；body |
| PromptTemplate | 工作区模板 + 禁忌词列表 |
| CapabilityRegistry | id, schema, provider_binding, enabled |
| SuggestResult | form/harmony/melody 草案；采纳前临时，采纳后写 Timeline/MidiAsset |

### 4.2 浏览器本地（IndexedDB）

- 已打开工程的音频缓存、时间线草稿、待同步变更集（change-set）
- 离线可写草稿；上线后走同步协议（REQ-014）

### 4.3 同步与冲突

1. 客户端提交 change-set + base_revision  
2. 若 revision 冲突 → **不自动合并**；返回 field/segment 级 diff  
3. 用户逐项选择 → 提交 resolution → 新 revision  

### 4.4 Migration

- DB 用版本化 migration（如 Prisma/Alembic）  
- 对象存储 key 带 content-hash；导出包临时 URL 有过期

---

## 5. 性能预算与策略（门禁节）

| 场景 | 预算/策略 |
|------|-----------|
| 工程列表首屏 | 目标 <2s（100 条内分页） |
| 打开工程 | 元数据优先；音频渐进加载/Range |
| 试听 seek | 本地已缓冲片段优先；未缓冲显示未就绪 |
| 生成/重生 | 异步 Job；UI 进度；可取消 |
| 导出 | 服务端打包 → 签名下载 URL；前端不拼巨大 ArrayBuffer |
| 离线 | 仅已缓存可工作；未缓存明确失败 |

---

## 6. 安全与威胁（门禁节 · Web）

| 威胁 | 缓解 |
|------|------|
| 越权读写工程 | 服务端 RBAC；所有写接口校验 membership + 角色 |
| 锁绕过 | 写操作校验 EditLock 持有者 |
| XSS | CSP；React 默认转义；富文本不进 P0 |
| CSRF | Bearer Token（非 Cookie 会话）或 SameSite + CSRF token |
| 密钥泄露 | 模型 API Key 仅 Worker；不上前端 |
| 对象存储盗链 | 短时签名 URL |
| 暴力登录 | 限流 + 锁定策略 |
| 导出包泄露 | 鉴权后签发；Viewer 策略见待决 Q3（建议允许只读导出） |

**Capabilities（Web 等价最小权限）：** 仅调用本 API；无任意 SSRF 用户 URL；上传仅白名单 MIME（音频）。

---

## 7. HTTP API 接口表（P0 · 等价 command）

权限列：O=Owner E=Editor V=Viewer；写操作另需持锁（标注 🔒）

| API | 方法 | 入参摘要 | 出参 | 错误 | 权限 |
|-----|------|----------|------|------|------|
| `/auth/login` | POST | credentials | tokens | 401 | 公 |
| `/workspaces` | GET/POST | — / name | list/ws | 403 | 登录 |
| `/workspaces/:id/members` | GET/POST/PATCH | email, role | members | 403 | O |
| `/projects` | GET/POST | ws_id, meta | list/project | 403 | E+ 写 |
| `/projects/:id` | GET/PATCH/DELETE | meta | project | 404/403 | V 读 / E🔒 写 / O 删 |
| `/projects/:id/lock` | POST/DELETE | — | lock | 409 occupied | E |
| `/projects/:id/generate` | POST | params | job_id | 503 offline-provider | E🔒 |
| `/projects/:id/regenerate` | POST | scope: section\|range\|stems | job_id | 400 | E🔒 |
| `/jobs/:id` | GET | — | status, progress | 404 | 成员 |
| `/jobs/:id/cancel` | POST | — | ok | 409 | E |
| `/projects/:id/variants` | GET/POST | name | variants | — | V 读 / E🔒 |
| `/variants/:id/activate` | POST | — | project | — | E🔒 |
| `/variants/compare` | POST | a,b | urls/meta | — | V+ |
| `/variants/merge` | POST | a,b, picks[] | new_variant | 400 | E🔒 |
| `/projects/:id/sync` | POST | change_set, base_rev | ok \| conflict_diff | 409 | E🔒 |
| `/projects/:id/sync/resolve` | POST | resolutions | new_rev | 400 | E🔒 |
| `/projects/:id/export` | POST | formats | job_id | — | E🔒（建议 V 只读导出另议） |
| `/exports/:id` | GET | — | download_url, manifest | 404 | 成员 |
| `/ai/capabilities` | GET | — | 能力列表 | — | 成员 |
| `/ai/jobs` | POST | capability_id, input, runtime?, model_id? | job_id | 400 | E🔒 |
| `/ai/runtimes` | GET | — | cloud/local/nvidia 状态 | — | 成员 |
| `/ai/runtimes/local` | PUT | base_url, protocols | ok | 400 | O/E |
| `/ai/runtimes/nvidia/nim` | PUT | nim_endpoint, api_key?, model_map | ok | 400 | O/E |
| `/ai/runtimes/nvidia/local` | PUT | endpoint, device, backend | ok | 400 | O/E |
| `/ai/runtimes/:id/health` | POST | — | latency, ok | 503 | E |
| `/projects/:id/lyrics` | GET/PUT | LyricsDocument | doc | — | V 读 / E🔒 |
| `/projects/:id/lyrics/generate` | POST | brief,… | job_id | 400/sensitive | E🔒 |
| `/projects/:id/lyrics/rewrite` | POST | section_id, constraints | job_id | 400 | E🔒 |
| `/workspaces/:id/lexicons` | GET/POST | kind, query | entries | — | V 读 / E 写 |
| `/lexicons/expand` | POST | kind, seed | job_id | offline-block | E |
| `/projects/:id/suggest/form` | POST | duration, style | job_id | — | E🔒 |
| `/projects/:id/suggest/harmony` | POST | key, style | job_id | — | E🔒 |
| `/projects/:id/suggest/melody` | POST | … | job_id | — | E🔒 |
| `/projects/:id/suggest/:id/accept` | POST | — | assets updated | 409 | E🔒 |
| `/projects/:id/regenerate` | POST | + mode: lyrics\|audio\|both | job_id | 400 | E🔒 |

**错误模型：** `{ code, message, request_id }`；前端可复制 request_id（NFR 9.5）。

---

## 8. React 信息架构与侧栏导航规范

### 8.1 产品侧栏（正式菜单 · 二字命名）

| 分组 | 菜单名 | 路由 | 说明 |
|------|--------|------|------|
| 工作区 | **工程** | `/workspaces/:wsId/projects` | 原「工程列表」 |
| 工作区 | **词库** | `/workspaces/:wsId/lexicons` | 押韵/意象/曲风/Prompt |
| 工作区 | **成员** | `/workspaces/:wsId/members` | 原「工作区与权限」 |
| 创作 | **制作台** | `/projects/:id/studio` | 原「制作台主舞台」；时间轴主界面 |
| 创作 | **生成** | `/projects/:id/generate` | 原「生成队列」 |
| 创作 | **歌词** | `/projects/:id/lyrics` | 原「词面板」 |
| 创作 | **乐理** | `/projects/:id/suggest` | 原「结构·乐理建议」 |
| 创作 | **版本** | `/projects/:id/versions` | 原「多版本 / A-B / 合并」 |
| 创作 | **导出** | `/projects/:id/export` | 原「导出 DAW 包」 |
| 系统 | **模型** | `/settings/models` | 云端/本地/NVIDIA 运行时与测通 |
| 系统 | **设置** | `/settings` | 偏好与关于 |

**禁止进一级侧栏：** 登录、空态、局部重生、同步冲突（后两者为制作台内面板/模态）。

侧栏须展示：工作区名 + 当前工程名；当前菜单高亮（色条 + 背景）。

### 8.2 其它路由

```
/login                              登录（无侧栏）
/projects/:id/regen                 局部重生（抽屉/子页，非一级菜单）
/projects/:id/sync-conflict         同步冲突（模态/全页，非一级菜单）
```

**关键交互状态：** loading / error / empty / offline-blocked-generate / lock-readonly — 每屏必有。

**工艺约束：** Select 展开选项（中文）；Dropdown 展开态；导航分组+当前态；深页返回；表单标签+校验；工程列表 CRUD。

---

## 9. P0 需求覆盖矩阵

| REQ | 设计落点 |
|-----|----------|
| 001–003 | auth / members / lock API + 页 |
| 004 | projects CRUD + 列表 IA |
| 005–009 | generate/regenerate jobs + studio |
| 010–012 | variants compare/merge |
| 013–014 | offline IndexedDB + sync/resolve |
| 015 | export job + manifest |
| 016 | snapshot replay |
| 019–022 | ai-hub + lyrics APIs + studio 词声模式 |
| 023–026 | lexicons APIs + 缓存检索 |
| 027–029 | suggest.* + accept |
| 030–031 | export manifest + 词/库 UI |
| 032–033 | AI 入口可见 + cloud/local/nvidia 运行时 |

---

## 10. 视觉 PM 分析（摘要 · 详 mocks）

- **隐喻：** DAW 时间轴主舞台（Ableton/Logic），Web 协作壳参考 BandLab。  
- **主题：** 深色、高密度；非 Ant 默认皮。  
- **关键屏：** U7 全部 + **词面板、词库、结构/乐理建议**。  
- **原型门槛：** 完整产品级高保真，可交客户（U6=C, U8=B）。  
- **资产目录：** `docs/design/2026-07-17-XFAiMusicAgent/mocks/`

### 原型资产表（展示登记）

| 资产 | 路径 | 已在对话展示 |
|------|------|----------------|
| 综合原型入口 | mocks/index.html | 是（已打开浏览器；含 U7 全屏） |
| Design tokens | mocks/tokens.css | 是（随原型） |

---

## 11. 待决（带入实现可）

| ID | 项 | 建议默认 |
|----|-----|----------|
| Q1 | 首发模型供应商 | 适配层抽象，设计不绑死 |
| Q3 | Viewer 导出 | 允许只读导出 |
| Q4 | 锁超时 | 20 分钟无操作释放 |

---

## 12. 批准

- **技术设计（基线）：** 已批准（2026-07-17「两者都批准」）
- **技术设计（PRODUCT Wave1 修订）：** **已批准**（2026-09-06「批准技术设计修订」）→ `all_docs/design/2026-09-06-PRODUCT-技术设计修订.md`
- **视觉设计：**  
  - 初版已批准（2026-07-17）  
  - **v2 已批准（2026-09-06）** · `all_docs/design/XFAiMusicAgent-visual-v2/mocks/`
- 下一阶段：Spike `S-GEN-01`/`S-RT-01` → Wave1 计划 → 实现
