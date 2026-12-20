# 需求规格：XFAiMusicAgent（S1）

> 状态：**已批准（含 AI 语义 P0 + PRODUCT★包 Wave1 + 听歌线 Wave4 + 歌词线 Wave5 + 乐理线 Wave6 + 词库线 Wave7 + 正版全网搜 Wave8 + 乐理交互/词库加深 Wave9 + 导出/转换/Partner LIVE/DRM/REPLACE Wave10 + 版本合并/发布运维 Wave11 + 歌单社交/播放器皮肤 Wave12 + 深度桌面 Wave13 + Wave14 听歌加深/导出音质/Mureka S2 + Wave15 完整创作流水线 + Wave16 创作能力补齐 + Wave17 成片加深）**  
> 技能：sdlc-requirements + sdlc-iteration  
> 反 demo 门禁：修订后已重跑（见 §12）；PRODUCT 升格见 §5.A；听歌线见 §5.B；歌词线见 §5.C；乐理线见 §5.D；词库线见 §5.E；正版全网搜见 §5.F；乐理交互+词库加深见 §5.G；Wave10 见 §5.H；Wave11 见 §5.I；Wave12 见 §5.J；Wave13 见 §5.K；Wave14 见 §5.L；Wave15 见 §5.M；Wave16 见 §5.N；**Wave17 见 §5.O**  
> 引用立项：`docs/initiation/2026-07-17-XFAiMusicAgent-initiation.md`  
> 缺口分析：`docs/design/2026-07-17-AI-capability-gap-analysis.md`  
> **PRODUCT 升格：** ★包 6 专题 L3 **已纳入批准**（2026-09-06）→ `all_docs/requirements/专题审预约清单.md`  
> **听歌线：** LEGAL/LIB/PLAYER/OFFLINE-PLAY **已纳入批准**（2026-09-08）→ Wave4  
> **歌词线：** LYRIC / FOLLOW / SEARCH **已纳入批准**（2026-09-09「批准需求修订 · 歌词线」）→ Wave5 冻结  
> **乐理线：** FORM / HARMONY / MELODY **已纳入批准**（2026-09-09「批准需求修订 · 乐理线」）→ Wave6 冻结  
> **词库线：** CORE / EXPAND / APPLY **已纳入批准**（2026-09-09「批准需求修订 · 词库线」）→ Wave7 冻结  
> **正版全网搜：** CFG / SEARCH / INGEST / LYRIC-PARTNER **已纳入批准**（2026-09-09「批准需求修订 · 正版全网搜」）→ Wave8 冻结  
> **Wave9：** FORM-EDIT / HARMONY-PAD / MELODY-ROLL / LEXICON-CSV **已纳入批准**（2026-09-09「批准需求修订 · Wave9」）→ Wave9 冻结  
> **Wave10：** EXPORT-MP3 / CONVERT / PARTNER-LIVE / PARTNER-DRM / LEXICON-REPLACE **已纳入批准**（2026-09-09「批准需求修订 · Wave10」）→ Wave10 冻结  
> **Wave11：** VARIANT-MERGE / RELEASE-OPS **已纳入批准**（2026-09-10「批准需求修订 · Wave11」）→ Wave11 冻结  
> **Wave12：** PLAYLIST / SHARE / PLAYER-UX / PLAYER-SKIN **已纳入批准**（2026-09-10「批准需求修订 · Wave12」）→ Wave12 冻结  
> **Wave13：** DESKTOP-SHELL / TRAY / MEDIAKEY / OFFLINE-DEEP **已纳入批准**（2026-09-10「批准需求修订 · Wave13」）→ Wave13 冻结  
> **Wave14：** SEEK / SHUFFLE / MEDIA-DEEP / MINI / EXPORT-FLAC / CONVERT-FLAC / BITRATE / MUREKA-S2 **已纳入批准**（2026-09-11「批准需求修订 · Wave14」· **S2**）→ Wave14 冻结  
> **Wave15：** CREATE-PIPE / LYRIC / AUDIO / STITCH **已纳入批准**（2026-09-11「批准需求修订 · Wave15」）→ Wave15 冻结  
> **Wave16：** TITLE / VOCAL / GROOVE / ARRANGE / DRIVE / ALIGN / KEYBPM **已纳入批准**（2026-09-11「批准需求修订 · Wave16」）→ Wave16 冻结  
> **Wave17：** FULL-DUR / VOCAL-LIVE / PIPE-STUDIO **已纳入批准**（2026-09-11「批准需求修订 · Wave17」）→ Wave17 冻结  
> **形态：** Web 能力保留 + **Tauri 桌面壳（Windows 首发）**  
> 下一阶段：**Wave17 技术设计 / 视觉 / 计划**（建议 D-Test/Pl-Test=S3-Auto · Pl-Exec=E1）；已实现波次见 AGENTS.md

## 0. 引用与范围

### 本期交付定义（一句话）

工作室制作人可在 Web AI 制作台上完成：建工程 → **AI 写词/改词/查词典** → **结构与和弦建议** → 词曲生成与局部重生 → 多版本对比与合并 → 权限协作（非同时编辑）→ **导出含歌词与 MIDI 的 DAW 包**；离线可浏览/试听/编辑与检索已缓存词库（**AI 生成类能力须联网**）。

### 相对立项变更表

| 变更 | 原立项 | 本期 | 说明 |
|------|--------|------|------|
| 多席位权限 | S3 后续 | **P0** | Owner / Editor / Viewer |
| 同时共编 | 未写死 | **P0 禁止同时编辑** | 后开者只读或等待 |
| 局部重生粒度 | 段落或选区「至少一种」 | **段落 + 选区 + 分轨** 均 P0 | 用户确认加深 |
| 多版本 | 变体管理 | **+ A/B 对比 + 按轨/段合并** | 用户确认加深 |
| 导出 | MIDI + 分轨 WAV | **+ 整曲 + 工程元数据 + 歌词文件** | 加深 |
| 同步冲突 | 待决 | **阻止同步 + 逐项选择** | 字段/片段级 |
| **AI 语义工坊** | **S2 后续** | **P0 全集** | 用户选 B：歌词+全部词典+结构/和弦/旋律建议 + Capability Hub |
| **模型运行时** | 混合适配层（笼统） | **P0：云端 + 本地 + NVIDIA 双通路** | 用户选 C：`nvidia.nim` + `nvidia.local` 都要 |
| **听歌线（自有库）** | 无（制作台试听） | **P0·W4** | 合规+曲库+播放器+离线；不对标未授权全网曲库 |
| **歌词线** | 有 REQ-020～022 骨架 | **P0·W5 加深** | 工坊 PRODUCT + 跟唱高亮 + 自有搜词；非全网爬词/K 歌打分 |
| **乐理线** | 有 REQ-027～029 骨架 | **P0·W6 加深** | 曲式写时间轴 + 和弦/旋律资产（MIDI-B）；禁本地标记 |
| **词库线** | 有 REQ-023～026 / 031 骨架 | **P0·W7 加深** | CRUD+检索 + AI 扩写诚实失败 + 插入创作（追加） |
| **正版全网搜** | W4/W5 可后 · Spike | **P0·W8** | Partner 门禁 + 搜歌/试听入库 + 全网搜词；禁爬取 |

其余与立项一致；不做清单见 §0.1。

### 0.1 不做清单（本期 P0）

- 全功能 DAW（插件机架、自动化曲线、完整混音台）
- 实时共编光标/OT（已选禁止同时编辑）
- 社区 Remix / 社交
- 自研模型训练 / 自有词库「训练」（仅适配层与词库 CRUD）
- 短视频垂直包、广告卡点包
- 原生 App / 桌面客户端
- 复杂计费与版权结算中台（仅基础商用声明占位）
- 比特级音频复现承诺（降级为参数快照 + 风格级再生成明示）
- 人声转写 `lyrics.from_audio`、歌唱音素级 `lexicon.phoneme`（→ **P1**，不在用户 B 的「结构/词典/歌词」全集解释为必须时：B 含词典全类与结构建议；转写/音素仍 P1 以免范围无限）
- **未授权**爬取/镜像全网曲库或歌词（正版 partner 见 §5.F，≠爬虫）
---

## 1. 用户与客户对象

| 角色 | 说明 |
|------|------|
| 主用户 | 工作室 / 制作人（多版本、可复现、工程管理重） |
| 次用户（非本期深做） | 内容创作者、业余一键出歌用户 |
| 组织角色 | Owner / Editor / Viewer（工作区成员） |

**Jobs：** 用 AI 快速产出可编辑的前半段素材，再导出进 Ableton / Logic 等 DAW 精修。

**用户成功标准：** 导出包（整曲 + 分轨 WAV + MIDI + 元数据）可直接导入主流 DAW；制作人愿将其作日常前半段工具。

---

## 2. 业务目标与价值

- **价值主张：** 可控的 AI 创作操作系统——**词·结构·声**一体；局部重生、版本、分轨、DAW 互通。
- **业务成功（定性）：** 工作室复购；词曲前半段在平台完成后再进 DAW。
- **合规：** 生成内容/商用声明；歌词敏感词过滤；参考曲仿写仍可不做（P1）。

---

## 3. 同类产品对标

| 能力 | Suno/Udio | BandLab | Ableton/Logic | 本期我们 | 优先级 |
|------|-----------|---------|---------------|----------|--------|
| 文生曲 | 强 | 弱/无 | 无 | 有（适配层） | P0 |
| AI 歌词 | 弱/中 | 弱 | 无 | 生成+改写+挂段 | P0 |
| 押韵/意象词典 | 弱 | 弱 | 无 | 检索+AI 扩写 | P0 |
| 结构/和弦建议 | 弱 | 弱 | 人工 | AI 建议→可采纳 | P0 |
| 时间轴/分轨编辑 | 弱 | 中 | 极强 | DAW 式中等深度 | P0 |
| 局部重生成 | 部分 | 弱 | N/A | 段+选区+分轨+词/声模式 | P0 |
| 多版本/合并 | 弱 | 弱 | 工程自管 | 变体+A/B+合并 | P0 |
| 导出进专业 DAW | 弱 | 中 | 原生 | MIDI+Stem+元数据+歌词 | P0 |
| 团队权限 | 弱 | 有 | 弱（文件级） | Owner/Editor/Viewer | P0 |
| 实时共编 | — | 部分 | — | 不做 | 不做 |
| 全功能混音 | — | 中 | 强 | 不做 | 不做 |

**差异化：** AI Capability Hub（词·库·结构·声）+ 制作台 + DAW 交付包；非完整 DAW。

---

## 4. 能力地图与分期

| Epic | 说明 | 本期 |
|------|------|------|
| E1 账户与工作区 | 登录、工作区、角色权限、独占编辑 | P0 |
| E2 工程管理 | 创建/列表/打开/元数据/回流 | P0 |
| E3 AI 生成 | 参数生成、队列、适配层、失败恢复 | P0 |
| E4 制作台时间轴 | 段落、波形、分轨试听、运输控件 | P0 |
| E5 局部重生成 | 段落 / 时间选区 / 分轨勾选 | P0 |
| E6 版本变体 | 列表、回滚、A/B、按轨/段合并 | P0 |
| E7 同步与离线 | 本地缓存编辑、冲突逐项解决 | P0 |
| E8 导出 DAW 包 | 整曲/分轨/MIDI/元数据 | P0 |
| E9 可复现 | 快照回放、非比特明示 | P0 |
| E10 歌词工坊 | 生成/改写/挂时间轴/导出 | **P0**（原 S2 提前） |
| E11 AI Capability Hub | 能力注册、统一 Job、多 provider | **P0** |
| E12 词典/词库 | 押韵/意象/曲风/Prompt 库 | **P0** |
| E13 结构与乐理建议 | 曲式/和弦/旋律 MIDI 建议 | **P0** |
| E14 实时共编 | — | P2 |
| E15 自有模型私有化 | 适配层预留 | P1–P2 |
| E16 计费合规中台 | 占位声明 | P1 |
| E17 听写转写/音素词典 | from_audio / phoneme | P1 |

---

## 5. 功能需求（REQ）

### REQ-001 登录与工作区
- **优先级：** P0  
- **故事：** 作为制作人，我要登录并进入工作区，以便管理工程与成员。  
- **验收：**
  - Given 未登录，When 访问受保护页，Then 进入登录且不可见他人工程。
  - Given 登录成功，When 进入应用，Then 看到所属工作区与工程列表。
  - **负面：** Given 密码/令牌错误，When 登录，Then 明确错误且不进入空壳首页。
- **空错态：** 无工作区时引导创建；网络失败可重试。

### REQ-002 角色权限 Owner/Editor/Viewer
- **优先级：** P0  
- **故事：** 作为 Owner，我要分配 Editor/Viewer，以便控制谁能改工程。  
- **验收：**
  - Viewer 不可触发生成、局部重生、合并、导出写入类操作（可试听只读策略在设计定；默认 Viewer 可试听不可改）。
  - Editor 可编辑与生成；不可删除工作区或移除 Owner。
  - Owner 可邀请/改角色/移除成员。
  - **负面：** Viewer 调用写接口被拒绝并提示权限不足。

### REQ-003 独占编辑（禁止同时编辑）
- **优先级：** P0  
- **验收：**
  - Given A 以 Editor 打开工程，When B 再打开，Then B 为只读并显示「A 正在编辑」，或需等待 A 释放。
  - When A 关闭/心跳超时释放锁，Then B 可获取编辑权。
  - **负面：** 锁未释放时 B 无法保存写操作。

### REQ-004 工程 CRUD 与回流
- **优先级：** P0  
- **验收：**
  - 可创建工程（名称、BPM、调性、风格等基础元数据）。
  - 列表可搜索；二次打开回到最近工程状态。
  - **负面：** 名称为空不可创建；删除需确认且 Viewer 不可删。
- **空态：** 无工程时引导「新建工程」。

### REQ-005 AI 生成（模型适配层）
- **优先级：** P0  
- **验收：**
  - 用户可通过文本/参数发起生成；请求经统一适配层（默认真三方 API）。
  - 生成中有进度/队列状态；可取消进行中任务（取消后不写入成功成片）。
  - **负面：** 断网或 API 失败时展示原因与重试；不产生「假成功」成片。
- **依赖：** 联网。

### REQ-006 制作台主舞台
- **优先级：** P0  
- **验收：**
  - 展示段落时间轴、分轨（至少鼓/贝斯/人声/其它）、波形或等效可视化、播放/暂停/定位。
  - 可静音/独奏单轨试听。
  - **负面：** 无音频资源时显示未就绪态，不崩溃。

### REQ-007 按段落局部重生成
- **优先级：** P0  
- **验收：**
  - 选中段落可重生；完成后仅该段落（及所选轨）更新，可试听对比。
  - **负面：** 未选段落点重生 → 提示需选择；生成失败保留原文案/音频。

### REQ-008 按时间选区局部重生成
- **优先级：** P0  
- **验收：**
  - 可在时间轴拖选任意区间重生；边界外音频保持。
  - **负面：** 选区长度为 0 或非法 → 阻止并提示。

### REQ-009 分轨级局部重生成
- **优先级：** P0  
- **验收：**
  - 重生时可勾选影响的轨（如仅鼓）；未勾选轨保持不变。
  - **负面：** 未勾选任何轨 → 阻止并提示。

### REQ-010 多版本变体管理
- **优先级：** P0  
- **验收：**
  - 同一工程可管理 ≥5 个变体：命名、收藏、设为当前、回滚后继续编辑。
  - **负面：** 删除当前唯变体需确认或禁止导致工程空壳。

### REQ-011 A/B 对比试听
- **优先级：** P0  
- **验收：**
  - 可选两变体切换或并排对比试听（设计定交互，行为需可完成 A/B 判断）。
  - **负面：** 只选一个变体时对比入口不可用并说明原因。

### REQ-012 按轨/按段合并变体
- **优先级：** P0  
- **验收：**
  - 可从两变体按轨或按段挑选合成新变体并保存。
  - **负面：** 合并冲突片段未指定来源时不可完成合并。

### REQ-013 离线浏览/试听/编辑
- **优先级：** P0  
- **验收：**
  - 已缓存工程断网可打开、试听、编辑元数据与时间线标注类本地可存改动。
  - 发起 AI 生成时检测离线并阻止，提示需联网。
  - **负面：** 未缓存工程离线打开 → 明确不可用原因。

### REQ-014 同步冲突逐项解决
- **优先级：** P0  
- **验收：**
  - 本地与云端冲突时**阻止盲目同步**；呈现字段/片段级差异，用户逐项选择保留。
  - 全部项解决前不得覆盖云端为「静默合并完成」。
  - **负面：** 用户取消解决 → 保持冲突状态，不丢本地草稿。

### REQ-015 导出 DAW 包
- **优先级：** P0  
- **验收：**
  - 导出包含：整曲 WAV 与/或 MP3、分轨 WAV（鼓/贝斯/人声/其它）、MIDI（至少主旋律或和弦轨之一）、工程元数据清单（BPM、调性、段落时间码等 CSV 或 JSON）、**歌词 lyrics.json 与/或 .lrc**。
  - 提供导出清单预览后下载。
  - **负面：** 某分轨缺失时标明缺失项，不假装打进空文件；用户可取消导出。

### REQ-016 可复现（参数快照）
- **优先级：** P0  
- **验收：**
  - 每次成功生成保存参数+种子（或等价）+请求快照，可一键「按快照再生成」。
  - UI 明确标明：**不保证比特级相同音频**，为风格/参数级再生成。
  - **负面：** 快照不完整时禁用回放并说明缺项。

### REQ-017 基础商用/关于占位
- **优先级：** P0（完整度 C9）  
- **验收：** 关于页含版本号；有基础生成内容使用/商用声明入口（可为静态页）。  
- **负面：** N/A（只读页）。

### REQ-018 设置与偏好（主路径相关）
- **优先级：** P0  
- **验收：** 可持久化：默认导出格式偏好、主题深色（默认）、播放时音量等；刷新后仍在。  
- **负面：** 非法数值回退默认并提示。

### REQ-019 AI Capability Hub
- **优先级：** P0  
- **故事：** 作为制作人，我要通过统一能力入口调用歌词/词典/结构/音频 AI，以便能力可扩展且行为一致。  
- **验收：**
  - 系统维护能力注册表（id、输入输出 schema、provider）；前端能力选择器仅展示已启用能力。
  - 所有 AI 调用经统一 Job（进度/取消/错误码/快照字段）。
  - **负面：** 未知 capability_id → 400 且 UI 提示；禁用能力不可见或不可点。

### REQ-020 歌词生成
- **优先级：** P0  
- **验收：**
  - 可按主题/情绪/语言/押韵方案/段落结构生成 LyricsDocument，并按 Intro/Verse/Chorus… 分段展示。
  - 可一键采纳进当前工程变体；可先预览再采纳。
  - **负面：** 空 brief 不可提交；敏感词命中则拦截或改写提示，不静默写入。

### REQ-021 歌词改写（按段）
- **优先级：** P0  
- **验收：**
  - 选中段可改写（更押韵/更短/更贴人设等约束）；未选段不可改写。
  - **负面：** 改写失败保留原文。

### REQ-022 歌词挂接时间轴与词声重生模式
- **优先级：** P0  
- **验收：**
  - 每段歌词关联 Section；制作台可见词面板与段落联动高亮。
  - 局部重生可选：`只改词` / `只改声` / `词+声`。
  - **负面：** 无歌词时「只改词」不可用并说明。

### REQ-023 押韵词典 lexicon.rhyme
- **优先级：** P0  
- **验收：**
  - 输入字/词给出押韵/近韵候选列表（检索型）；可「AI 扩写词簇」。
  - 已缓存词库条目离线可检索；AI 扩写须联网。
  - **负面：** 无结果时空态引导换字，不报崩溃。

### REQ-024 意象词典 lexicon.imagery
- **优先级：** P0  
- **验收：** 按情绪/主题浏览或搜索意象词簇；可插入到 brief 或当前歌词段。  
- **负面：** 无匹配空态。

### REQ-025 曲风术语词典 lexicon.genre
- **优先级：** P0  
- **验收：** 曲风术语与配器提示可检索；可一键填入生成参数。  
- **负面：** 同上。

### REQ-026 工作室 Prompt/禁忌词库 lexicon.prompt
- **优先级：** P0  
- **验收：**
  - 工作区可 CRUD Prompt 模板与禁忌词列表；生成前可套用模板、应用禁忌过滤。
  - **负面：** Viewer 不可改词库；Editor+ 可改（Owner 可删库项策略：Owner/Editor 可写）。

### REQ-027 曲式结构建议 form.suggest
- **优先级：** P0  
- **验收：** 根据时长/风格建议段落结构；用户可采纳生成/更新 Section 时间轴。  
- **负面：** 用户取消采纳则时间轴不变。

### REQ-028 和弦进行建议 harmony.suggest
- **优先级：** P0  
- **验收：** 给出可编辑和弦进行；可采纳并生成/更新和弦 MIDI 资产。  
- **负面：** 采纳失败不破坏已有 MIDI。

### REQ-029 旋律建议 melody.suggest
- **优先级：** P0  
- **验收：** 给出主旋律 MIDI 草案；可试听（若有预览）并采纳进工程。  
- **负面：** 拒绝采纳则不写入。

### REQ-030 导出含歌词
- **优先级：** P0（扩展 REQ-015）  
- **验收：** DAW 包清单含 `lyrics.json` 与/或 `.lrc`（按段时间码）；无歌词时标明「歌词缺失」而非假空文件冒充完整。  
- **负面：** 用户可取消导出。

### REQ-031 词面板与词库界面
- **优先级：** P0  
- **验收：** 具备词面板、词库管理屏；空/加载/错误态齐全；主操作可见。  
- **负面：** 见各能力 REQ。

### REQ-032 AI 体验入口可见
- **优先级：** P0  
- **验收：**
  - 侧栏可到达：生成、歌词、乐理、词库（AI 扩写）；制作台工具条有「AI」入口打开能力选择器。
  - 系统有 **模型** 页，可查看当前默认运行时。
  - **负面：** 无可用运行时时，AI 入口可点但给出「请先配置模型」引导，不出现空白失败。

### REQ-033 多运行时：云端 / 本地 / NVIDIA（双通路）
- **优先级：** P0  
- **验收：**
  - 支持：`cloud`、`local`（通用本地/内网 endpoint）、`nvidia.nim`（NIM 云端或可部署）、`nvidia.local`（NVIDIA GPU 本地 TensorRT/自托管）。
  - 用户已确认 **C**：NIM 与本地 GPU **都要**，不可只做其一。
  - 可为能力绑定默认运行时+模型；单次任务可覆盖选择。
  - `local` / `nvidia.nim` / `nvidia.local` 均支持「测通」；失败展示原因。
  - Job/快照记录 runtime（含子通道）+ model_id。
  - **负面：** 选中的运行时不可达时阻止开跑并提示切换；不得静默落到未声明的运行时。

---

## 6. 关键用户旅程

### J1 首次使用到导出（主闭环）
注册/登录 → 创建工作区 → 建工程 →（可选）曲式建议 → **AI 生成歌词** →（可选）词典补韵/意象 → **词+曲生成** → 制作台试听 → 段落/选区/分轨/词声模式局部重生 → 存变体 → A/B/合并 → 导出 DAW 包（含歌词）→ 外部 DAW。  
失败分支：生成失败、敏感词、无权限、导出缺项。

### J6 词典辅助写词
打开词库 → 押韵检索或 AI 扩写 → 插入词面板 → 改写本段 → 再生成声。

### J7 结构和弦旋律建议
打开结构/乐理建议 → 采纳曲式 → 采纳和弦/旋律 MIDI → 再生成或导出。

### J2 二次打开回流
登录 → 最近工程 → 继续编辑 → 生成或导出。

### J3 离线编辑再同步
在线打开并缓存 → 离线编辑 → 恢复网络 → 若冲突则逐项解决（REQ-014）→ 同步成功。

### J4 团队权限与独占
Owner 邀请 Editor/Viewer → Editor 获取编辑锁 → 另一 Editor 只读等待 → 释放后接手。

### J5 可复现再生成
打开历史变体 → 按快照再生成 → 阅读非比特复现说明 → 得到新变体。

---

## 7. UI / 界面需求

### U1–U8 结论

| 题 | 结论 |
|----|------|
| U1 | **E** DAW 式时间轴中心 |
| U2 | **C** 深色 IDE/工作室风 |
| U3 | **C** 紧（高密度多栏） |
| U4 | **B** 可用组件库，必须按视觉稿重定制（禁止默认 Ant 皮交差） |
| U5 | Ableton Live、Logic、BandLab |
| U6 | **C** 完整产品级高保真 mocks |
| U7 | **全部：** 登录、成员、工程、制作台、生成、歌词、乐理、版本、导出、词库、设置；另演示局部重生/同步冲突/空态（非一级菜单名） || U8 | **B** 可交客户/干系人的完整产品展示原型 |

### 视觉原型约定

- 设计阶段须产出并**在对话中展示**完整产品级 mocks（`docs/design/.../mocks/`），再单独求「批准视觉设计」。
- **禁止**仅有导航壳或组件库默认皮作为视觉批准依据。

### 关键界面清单（屏职责 + 空错态）

| 屏 | 职责 | 空/错/未就绪 |
|----|------|----------------|
| 登录 | 鉴权 | 错误提示、重试 |
| 工作区与成员 | 角色管理 | 无成员引导邀请 |
| 工程列表 | 搜索/新建/打开 | 空态引导新建 |
| 制作台主舞台 | 轴/轨/运输 | 无音频未就绪 |
| 生成面板/队列 | 参数、进度、取消 | 失败原因+重试 |
| 局部重生 | 段/选区/轨勾选 | 未选提示 |
| 版本 | 列表/A/B/合并 | 单版本禁用对比 |
| 同步冲突 | 逐项选择 | 取消保持草稿 |
| 导出 | 清单预览/下载（含歌词项） | 缺项标明 |
| 词面板 | 分段歌词、生成/改写、与段落联动 | 无词空态 |
| 词库 | 押韵/意象/曲风/Prompt CRUD | 空态与只读 |
| 结构·乐理建议 | 曲式/和弦/旋律采纳 | 取消不写入 |
| 设置/关于 | 偏好、版本、声明 | — |

---

## 8. 数据与内容生命周期

| 数据 | 生命周期 |
|------|----------|
| 账户/工作区/成员 | 云端权威 |
| 工程与变体 | 云端权威 + 浏览器本地缓存 |
| LyricsDocument / Section 歌词 | 随变体版本化；可导出 |
| Lexicon（押韵/意象/曲风/Prompt） | 工作区级；检索可本地缓存；AI 扩写走 Job |
| 结构/和弦/旋律建议结果 | 采纳后写入 Timeline / MidiAsset |
| 生成快照 | 文本+音频 Job 均持久化；级联删除 |
| 音频/Stem/MIDI 资产 | 对象存储；本地可缓存驱逐 |
| 导出包 | 含歌词文件；缺项标明；用户自管下载副本 |
| 编辑锁 | 短时租约，超时释放 |

---

## 9. 非功能需求

### 9.1 性能（P）
- 工程列表 100 条内可交互打开（目标 <2s 首屏列表，视网络）。
- 制作台试听定位操作跟手；导出大文件走服务端打包+下载，不阻塞整页假死无反馈。

### 9.2 可靠与离线
- 编辑/试听/浏览可离线（已缓存）；**词库检索**可离线（已缓存条目）；**所有 AI 生成/扩写/建议**必须在线。
- 生成任务失败可查询状态；取消有确定语义。

### 9.3 安全与隐私（S）
- 鉴权访问控制；角色服务端强制。
- 传输 HTTPS；密钥不进前端仓库。
- 成员不可越权读写他室工程。

### 9.4 兼容与平台
- P0：桌面 Chrome / Edge 最新两个大版本。
- Safari/Firefox：P1 兼容目标。
- 形态：**Web 应用**（非 Tauri）。

### 9.5 可支持性
- 前端展示版本号；关键失败含可复制错误码/请求 id（便于支持）。

### 9.6 无障碍 / i18n
- P0：中文 UI。
- 无障碍：P1（运输控件键盘可达作为增强）。

---

## 10. 产品形态与分发

- **I4：** Web（浏览器）。
- 分发：URL 访问；无安装包。
- 更新：服务端发布即更新；前端需提示版本刷新（若有强缓存）。

---

## 11. 技术栈倾向（T，非详设）

| 项 | 倾向 |
|----|------|
| 前端 | React + TypeScript |
| UI | 组件库可有 + **强制视觉定制** |
| 后端 | 待设计选定（Node 或 Python 等） |
| AI | 第三方 API + 统一适配层，预留自有模型 |
| 存储 | 云端工程库 + 浏览器缓存 |

---

## 12. 商业完整度自检结果

| # | 结果 | 说明 |
|---|------|------|
| C1 | 通过 | J1 含词→曲→导出歌词 |
| C2 | 通过 | 空态 REQ-004、词库空态等 |
| C3 | 通过 | 生成/导出/权限/敏感词负面验收 |
| C4 | 通过 | REQ-018 |
| C5 | 通过 | 真实 API/适配层/LLM，禁止假数据冒充 |
| C6 | 通过 | J1 首次路径 |
| C7 | 通过 | REQ-004 回流 |
| C8 | 通过 | 歌词/词典/结构对标已落 REQ-019～031 |
| C9 | 通过 | REQ-017；Web 无安装项写 N/A |
| C10 | 通过 | 不做清单诚实（转写/音素仍 P1） |
| C11 | 通过 | 验收可测 |
| C12 | 通过 | 敏感词/取消采纳/冲突/失败分支已写 |

**书面降级：** 比特级复现 → 参数快照 + UI 明示（用户已选 B）。

---

## 13. 待决问题

| ID | 问题 | 阻塞设计? | 状态 |
|----|------|-----------|------|
| Q1 | 首发具体第三方音乐 API 供应商选型 | 否（适配层可先抽象） | 开放 |
| Q2 | MIDI 轨道语义（旋律 vs 和弦 vs 多轨）细则 | 否（REQ-015 已定至少一种） | 设计细化 |
| Q3 | Viewer 是否允许下载导出包 | 否 | 建议默认允许只读导出，待批 |
| Q4 | 编辑锁超时时长 | 否 | 设计定默认（如 15–30min） |

---

## 5.A PRODUCT 升格专题摘要（增量 · **已纳入 2026-09-06 批准**）

> 权威细节以各 `专题L3-*.md` 为准；本节约览。Wave1 冻结见 `批准前收口-Wave1冻结.md`。

### 变更记录（需求）

| 日期 | 来源 | 摘要 | 影响 | 批准状态 |
|------|------|------|------|----------|
| 2026-09-06 | 用户「批准需求修订」 | ★包 6 专题 L3 / REQ-034～101 / CAP-* 纳入 P0·W1 | §5.A 全节 | **已批准** |
| 2026-09-08 | 用户「批准需求修订 · 听歌线」 | LEGAL/LIB/PLAYER/OFFLINE-PLAY · Wave4 | §5.B | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · 歌词线」 | LYRIC/FOLLOW/SEARCH · Wave5 | §5.C | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · 乐理线」 | FORM/HARMONY/MELODY · Wave6 | §5.D | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · 词库线」 | CORE/EXPAND/APPLY · Wave7 | §5.E | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · 正版全网搜」 | CFG/SEARCH/INGEST/LYRIC-PARTNER · Wave8 | §5.F | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · Wave9」 | FORM-EDIT/HARMONY-PAD/MELODY-ROLL/LEXICON-CSV · Wave9 | §5.G | **已批准** |
| 2026-09-09 | 用户「批准需求修订 · Wave10」 | EXPORT-MP3/CONVERT/PARTNER-LIVE/DRM/REPLACE · Wave10 | §5.H | **已批准** |
| 2026-09-10 | 用户「批准需求修订 · Wave11」 | VARIANT-MERGE/RELEASE-OPS · Wave11 | §5.I | **已批准** |
| 2026-09-10 | 用户「批准需求修订 · Wave12」 | PLAYLIST/SHARE/PLAYER-UX/SKIN · Wave12 | §5.J | **已批准** |
| 2026-09-10 | 用户「批准需求修订 · Wave13」 | SHELL/TRAY/MEDIAKEY/OFFLINE-DEEP · Wave13 | §5.K | **已批准** |
| 2026-09-11 | 用户「批准需求修订 · Wave14」 | SEEK/SHUFFLE/MEDIA-DEEP/MINI/FLAC/BITRATE/MUREKA-S2 · Wave14 · S2 | §5.L | **已批准** |
| 2026-09-11 | 用户「批准需求修订 · Wave15」 | CREATE-PIPE/LYRIC/AUDIO/STITCH · Wave15 | §5.M | **已批准** |
| 2026-09-11 | 用户「批准需求修订 · Wave16」 | TITLE/VOCAL/GROOVE/ARRANGE/DRIVE/ALIGN/KEYBPM · Wave16 | §5.N | **已批准** |
| 2026-09-11 | 用户「批准需求修订 · Wave17」 | FULL-DUR/VOCAL-LIVE/PIPE-STUDIO · Wave17 | §5.O | **已批准** |
| 2026-09-11 | 用户钉死成片时长语义（三点） | 默认不强调 4 分钟；auto/explicit；成功不强制 240±15 | §5.O | **已纳入** |

### 5.A.1 专题 L3：制作台真音频（2026-09-06）

**权威：** `all_docs/requirements/专题L3-制作台真音频.md` · L4：`ui-inventory-制作台真音频.md` · Catalog：`能力catalog-PRODUCT升格.md`  
**分期：** **W1 必有** · 无 Spike · **阻塞批准需求修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ AI 生成（TR-GEN）；≠ 局部重生写回（TR-REGEN）；≠ DAW 导出（TR-EXPORT）；播放引擎可供 TR-AB 复用
- **要点：** AudioAsset + Web Audio 真播放；波形由真实峰值驱动；Mute/Solo；无资产不得假播放成功
- **REQ-034～051**；**CAP-AUDIO** / CAP-AUDIO-01…09
- **必测：** SC-AUDIO-01…07
- **B2：** `all_docs/requirements/问卷B2-制作台真音频.md`（零人工 WHAT=是）

### 5.A.2 专题 L3：真音乐生成（2026-09-06）

**权威：** `all_docs/requirements/专题L3-真音乐生成.md` · Catalog：`能力catalog-PRODUCT升格.md`  
**分期：** **W1 必有** · Spike `S-GEN-01` · **阻塞批准需求修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ 播放（TR-AUDIO）；≠ 局部重生（TR-REGEN）；≠ 纯 LLM 文本壳冒充成片；≠ 仅运行时测通
- **要点：** 至少 1 家真实音乐 API 端到端出声入库；禁 stub 成功；快照再生成；无配置阻止开跑
- **REQ-052～067**；**CAP-GEN** / CAP-GEN-01…11
- **必测：** SC-GEN-01…06
- **B2：** `all_docs/requirements/问卷B2-真音乐生成.md`（零人工 WHAT=是；Spike 同意）

### 5.A.3 专题 L3：局部重生写回（2026-09-06）

**权威：** `all_docs/requirements/专题L3-局部重生写回.md`  
**分期：** **W1 必有** · 依赖 GEN Spike GO · **阻塞批准需求修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ 整曲生成（TR-GEN）；≠ 仅播放（TR-AUDIO）；≠ A/B UI；≠ stub 无写回
- **要点：** 段落/选区/分轨 + 词声模式真写回；失败保留原件；成功后可试听
- **REQ-068～083**；**CAP-REGEN**
- **必测：** SC-REGEN-01…07
- **B2：** `all_docs/requirements/问卷B2-局部重生写回.md`

### 5.A.4 专题 L3：A/B 真对比试听（2026-09-06）

**权威：** `all_docs/requirements/专题L3-AB真对比试听.md`  
**分期：** **W1 必有**（并排双播放器 W2）· **阻塞批准需求修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ 变体元数据管理；≠ 合并写回；≠ 单变体播放；≠ 无声 A/B 壳
- **要点：** 两变体真音频切换对比；缺一禁用；可进合并
- **REQ-084～088**；**CAP-AB**
- **必测：** SC-AB-01…04
- **B2：** `all_docs/requirements/问卷B2-AB真对比试听.md`

### 5.A.5 专题 L3：生产级 DAW 导出（2026-09-06）

**权威：** `all_docs/requirements/专题L3-生产级DAW导出.md`  
**分期：** **W1 必有**（真 MP3 转码 W2）· **阻塞批准修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ 生成/重生；≠ 试听；≠ stub zip；≠ 同步冲突
- **要点：** 资产 checksum 一致；missing 诚实；合法 MIDI；禁假 mp3/假 tone 出门
- **REQ-089～095**；**CAP-EXPORT**
- **必测：** SC-EXP-01…05
- **B2：** `all_docs/requirements/问卷B2-生产级DAW导出.md`

### 5.A.6 专题 L3：四运行时真测通与绑定（2026-09-06）

**权威：** `all_docs/requirements/专题L3-四运行时真测通.md`  
**分期：** **W1 必有** · Spike `S-RT-01` · **阻塞批准修订：是** · 状态：**已完成（B2 已答 · 按★默认）**

- **四分：** ≠ 生成成片；≠ 文本能力本身；≠ 假测通；≠ 集群运维大盘
- **要点：** 四通路真探测；NIM+local GPU 双入口；绑定+覆盖；禁假绿与 Key 泄漏
- **REQ-096～101**；**CAP-RUNTIME**
- **必测：** SC-RT-01…06
- **B2：** `all_docs/requirements/问卷B2-四运行时真测通.md`

---

## 5.A.7 批准前收口索引（2026-09-06）

| # | 文档 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave1冻结.md` |

> ★包 6 专题 B2 已清。**已于 2026-09-06** 用户「批准需求修订」纳入主需求批准态。

---

## 5.B 听歌线专题摘要（增量 · **已纳入 2026-09-08 批准**）

> 权威细节以各 `专题L3-听歌*.md` 为准。Wave4 冻结见 `批准前收口-听歌线-Wave4冻结.md`。  
> **钉死：** 默认源=生成+导入；播放↔制作台=互斥提示；离线配额=上限拒绝；零人工=是★。

### 5.B.1 听歌版权与合规（TR-LEGAL）

**权威：** `all_docs/requirements/专题L3-听歌版权与合规.md` · L4：`ui-inventory-听歌版权与合规.md`  
**分期：** **W4 必有** · 无 Spike · 状态：**已批准纳入**

- 四分：≠ 曲库 ≠ 播放器 ≠ 制作台离线  
- CAP-LEGAL-LISTEN · CAP-LEGAL-01…04  
- 硬禁爬取酷狗/QQ；导入确认  

### 5.B.2 听歌曲库源（TR-LIB）

**权威：** `专题L3-听歌曲库源.md` · L4：`ui-inventory-听歌曲库源.md`  
**分期：** **W4 必有（自有库）** · Spike `S-LIB-01`（partner 可后）· **已批准纳入**

- 默认源：**生成 + 导入**；库内搜索  
- CAP-LIB · CAP-LIB-01…04；partner=可后；爬取=不做  

### 5.B.3 听歌播放器（TR-PLAYER）

**权威：** `专题L3-听歌播放器.md` · L4：`ui-inventory-听歌播放器.md`  
**分期：** **W4 必有** · **已批准纳入**

- 播控/队列/迷你条；与制作台**互斥提示**  
- CAP-PLAYER-01…04  

### 5.B.4 听歌离线播放（TR-OFFLINE-PLAY）

**权威：** `专题L3-听歌离线播放.md` · L4：`ui-inventory-听歌离线播放.md`  
**分期：** **W4 必有** · **已批准纳入**

- ≠ CAP-AUDIO-08；配额=**上限拒绝**  
- CAP-OFFLINE-PLAY · CAP-OFFLINE-01…04  

### 5.B.5 听歌线批准前收口索引（2026-09-08）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-听歌线-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-听歌线-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-听歌线-Wave4冻结.md` |

> 听歌★包 4 专题 B2 已清。**已于 2026-09-08**「批准需求修订 · 听歌线」纳入主需求批准态。

---

## 5.C 歌词线专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各歌词专题 L3 为准。Wave5 冻结见 `批准前收口-歌词线-Wave5冻结.md`。  
> **钉死：** 采纳=直接覆盖；零人工=是★；跟唱≠打分 K 歌；搜词=自有范围；全网搜词可后。

### 5.C.1 工程歌词工坊（TR-LYRIC）

**权威：** `all_docs/requirements/专题L3-工程歌词工坊.md` · L4：`ui-inventory-工程歌词工坊.md`  
**分期：** **W5 必有** · Spike `S-LYRIC-01` · 状态：**已批准纳入**

- 四分：≠ 跟唱 ≠ 搜词 ≠ 听歌库  
- CAP-LYRIC · CAP-LYRIC-01…05；生成/改写/采纳/挂段；采纳=**直接覆盖**  
- 禁范文假 succeeded；敏感词可后；转写不做于本包  

### 5.C.2 播放跟唱高亮（TR-LYRIC-FOLLOW）

**权威：** `专题L3-播放跟唱高亮.md` · L4：`ui-inventory-播放跟唱高亮.md`  
**分期：** **W5 必有** · 无 Spike · **已批准纳入**

- 段级高亮 + 滚动 + 点击 seek；无时间轴诚实降级  
- CAP-LYRIC-FOLLOW-01…05；音准评分=不做；LRC 导入默认可后  

### 5.C.3 歌词检索（TR-LYRIC-SEARCH）

**权威：** `专题L3-歌词检索.md` · L4：`ui-inventory-歌词检索.md`  
**分期：** **W5 必有（自有）** · Spike `S-LYRIC-SEARCH-01`（全网可后）· **已批准纳入**

- 工程内 + 工作区自有词检索；全网按钮 disabled  
- CAP-LYRIC-SEARCH-01…04；爬词=不做  

### 5.C.4 歌词线批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-歌词线-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-歌词线-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-歌词线-Wave5冻结.md` |

> 歌词★包 3 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · 歌词线」纳入主需求批准态。

---

## 5.D 乐理线专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各乐理专题 L3 为准。Wave6 冻结见 `批准前收口-乐理线-Wave6冻结.md`。  
> **钉死：** 曲式采纳=直接覆盖；零人工=是★；S-MIDI-01=**形态 B**（JSON + 可导出 `.mid`）；禁「本地标记」软实现。

### 5.D.1 曲式结构建议（TR-FORM）

**权威：** `all_docs/requirements/专题L3-曲式结构建议.md`  
**分期：** **W6 必有** · Spike `S-THEORY-01` · 状态：**已批准纳入**

- 四分：≠ 和弦 ≠ 旋律 ≠ 整曲音频  
- CAP-FORM · CAP-FORM-01…05；`form.suggest` → 预览 → **采纳直接覆盖** FormDocument；Studio 时间轴可读回  
- 拖拽改段长 → **W9 §5.G TR-FORM-EDIT**；模板市场远  

### 5.D.2 和弦进行建议（TR-HARMONY）

**权威：** `专题L3-和弦进行建议.md`  
**分期：** **W6 必有** · Spike `S-THEORY-01` + `S-MIDI-01`（**B**）· **已批准纳入**

- 四分：≠ 曲式 ≠ 旋律 ≠ 音频重生  
- CAP-HARMONY · CAP-HARMONY-01…05；采纳写 kind=`harmony`；失败不破坏旧资产  
- 试听垫 → **W9 §5.G TR-HARMONY-PAD**；罗马数字分析远  

### 5.D.3 旋律建议（TR-MELODY）

**权威：** `专题L3-旋律建议.md`  
**分期：** **W6 必有** · Spike `S-THEORY-01` + `S-MIDI-01`（**B**）· **已批准纳入**

- 四分：≠ 曲式 ≠ 和弦 ≠ 歌词工坊  
- CAP-MELODY · CAP-MELODY-01…05；采纳写 kind=`melody`；拒绝不写入  
- 钢琴卷帘 → **W9 §5.G TR-MELODY-ROLL**；人声录不做于本包  

### 5.D.4 乐理线批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-乐理线-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-乐理线-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-乐理线-Wave6冻结.md` |

> 乐理★包 3 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · 乐理线」纳入主需求批准态。

---

## 5.E 词库线专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各词库专题 L3 为准。Wave7 冻结见 `批准前收口-词库线-Wave7冻结.md`。  
> **钉死：** APPLY 插入=**追加**；零人工=是★；EXPAND 禁范文假成功（`S-LEXICON-01`）；四 kind CRUD+检索。

### 5.E.1 词库 CRUD 与检索（TR-LEXICON-CORE）

**权威：** `all_docs/requirements/专题L3-词库CRUD与检索.md`  
**分期：** **W7 必有** · 无 Spike · 状态：**已批准纳入**

- 四分：≠ 扩写 ≠ 插入应用 ≠ 听歌库  
- CAP-LEXICON-CORE · CAP-LEXICON-CORE-01…05；rhyme/imagery/genre/prompt；Viewer 只读；离线读已缓存  
- CSV 批量 → **W9 §5.G TR-LEXICON-CSV**；phoneme 不做于本包  

### 5.E.2 词库 AI 扩写（TR-LEXICON-EXPAND）

**权威：** `专题L3-词库AI扩写.md`  
**分期：** **W7 必有** · Spike `S-LEXICON-01` · **已批准纳入**

- 四分：≠ CORE CRUD ≠ APPLY ≠ 歌词生成  
- CAP-LEXICON-EXPAND-01…05；`lexicon.expand`；可存入词库；禁范文假 succeeded  
- 多模型对比远  

### 5.E.3 词库插入创作上下文（TR-LEXICON-APPLY）

**权威：** `专题L3-词库插入创作上下文.md`  
**分期：** **W7 必有** · 无 Spike · **已批准纳入**

- 四分：≠ CORE ≠ EXPAND ≠ 自动整曲生成  
- CAP-LEXICON-APPLY-01…04；插入 brief/段/生成参数；策略=**追加**  
- 整段替换可后；云剪贴板远  

### 5.E.4 词库线批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-词库线-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-词库线-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-词库线-Wave7冻结.md` |

> 词库★包 3 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · 词库线」纳入主需求批准态。

---

## 5.F 正版全网搜专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各 Partner / 搜词专题 L3 为准。Wave8 冻结见 `批准前收口-正版全网搜-Wave8冻结.md`。  
> **钉死：** 禁爬虫；默认禁 stub 冒充 GO；搜词导入=**草稿**不静默覆盖；零人工=是★；Spike `S-LIB-01` + `S-LYRIC-SEARCH-01`（共享 CFG）。

### 5.F.1 Partner 配置与 Spike 门禁（TR-PARTNER-CFG）

**权威：** `all_docs/requirements/专题L3-Partner配置与Spike门禁.md`  
**分期：** **W8 必有** · Spike `S-LIB-01`（门禁）· 状态：**已批准纳入**

- 四分：≠ 搜歌 UI ≠ LLM 运行时 ≠ 爬虫  
- CAP-PARTNER-CFG-01…04；Key/探针/capabilities；NO-GO → `PARTNER_LIB_DISABLED` / `PARTNER_LYRIC_DISABLED`  
- 多供应商市场 UI 远；爬虫包装=不做  

### 5.F.2 正版全网搜歌（TR-PARTNER-SEARCH）

**权威：** `专题L3-正版全网搜歌.md`  
**分期：** **W8 必有** · 依赖 CFG GO · **已批准纳入**

- 四分：≠ 自有库搜 ≠ 入库 ≠ 搜词  
- CAP-PARTNER-SEARCH-01…05；分页；配额/鉴权诚实失败  
- 热榜远；爬取不做  

### 5.F.3 Partner 试听与入库（TR-PARTNER-INGEST）

**权威：** `专题L3-Partner试听与入库.md`  
**分期：** **W8 必有** · **已批准纳入**

- 四分：≠ 搜歌列表 ≠ 本地导入 ≠ DRM 离线全集  
- CAP-PARTNER-INGEST-01…05；试听；入库 `source=partner:<id>`；幂等  
- DRM 离线可后（CAP-OFFLINE-05）  

### 5.F.4 全网正版搜词（TR-LYRIC-PARTNER）

**权威：** `专题L3-全网正版搜词.md`  
**分期：** **W8 必有**（本波并入）· Spike `S-LYRIC-SEARCH-01` · **已批准纳入**

- 四分：≠ 自有搜词 ≠ 搜歌 ≠ 爬词  
- CAP-LYRIC-PARTNER-01…05（升格原 CAP-LYRIC-SEARCH-05）；导入=草稿  
- 以词搜曲远；爬词不做  

### 5.F.5 正版全网搜批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-正版全网搜-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-正版全网搜-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-正版全网搜-Wave8冻结.md` |

> ★包 4 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · 正版全网搜」纳入主需求批准态。

---

## 5.G 乐理交互加深 + 词库加深专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各 Wave9 专题 L3 为准。冻结见 `批准前收口-Wave9乐理交互词库加深-Wave9冻结.md`。  
> **钉死：** 零人工=是★；CSV 冲突=**跳过记 fail**；`S-PAD-01`=WebAudio（A）；禁软拖/假播放/假导入计数。

### 5.G.1 曲式拖拽改段长（TR-FORM-EDIT）

**权威：** `all_docs/requirements/专题L3-曲式拖拽改段长.md`  
**分期：** **W9 必有** · 无 Spike · 状态：**已批准纳入**

- 四分：≠ AI 曲式建议 ≠ 卷帘 ≠ 歌词段  
- CAP-FORM-EDIT-01…05（升格 FORM-06）；拖/改段长 → PUT FormDocument；Studio 同步  
- 模板市场远  

### 5.G.2 和弦垫试听（TR-HARMONY-PAD）

**权威：** `专题L3-和弦垫试听.md`  
**分期：** **W9 必有** · Spike `S-PAD-01`（**A** WebAudio）· **已批准纳入**

- 四分：≠ AI 和弦建议 ≠ 听歌库试听 ≠ 整曲生成  
- CAP-HARMONY-PAD-01…05（升格 HARMONY-06）；真可听或诚实无可听；不破坏资产  
- 采样钢琴库远  

### 5.G.3 钢琴卷帘编辑（TR-MELODY-ROLL）

**权威：** `专题L3-钢琴卷帘编辑.md`  
**分期：** **W9 必有** · 沿用 S-MIDI-01=B · **已批准纳入**

- 四分：≠ AI 旋律建议 ≠ 曲式拖段 ≠ 人声录  
- CAP-MELODY-ROLL-01…05（升格 MELODY-06）；增删改音 → 写回 midi_json  
- 人声录不做；多轨全编曲远  

### 5.G.4 词库 CSV 批量导入（TR-LEXICON-CSV）

**权威：** `专题L3-词库CSV批量导入.md`  
**分期：** **W9 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 单条 CRUD ≠ 扩写 ≠ Partner 入库  
- CAP-LEXICON-CSV-01…05（升格 CORE-06）；报告 ok/fail；冲突跳过记 fail；Viewer 403  
- phoneme 不做；导出 CSV 可后  

### 5.G.5 Wave9 批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave9乐理交互词库加深-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave9乐理交互词库加深-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave9乐理交互词库加深-Wave9冻结.md` |

> ★包 4 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · Wave9」纳入主需求批准态。

---

## 5.H 导出/转换/Partner LIVE/DRM/REPLACE 专题摘要（增量 · **已纳入 2026-09-09 批准**）

> 权威细节以各 Wave10 专题 L3 为准。冻结见 `批准前收口-Wave10导出转换Partner-Wave10冻结.md`。  
> **钉死：** 零人工=是★；CONVERT=**仅 wav↔mp3**；LIVE GO=**凭据门禁**（无 Key=DISABLED 回归）；DRM=**UNSUPPORTED 可出门**；REPLACE=**显式 CTA**（默认仍追加）；禁假后缀/stub当LIVE/破解。

### 5.H.1 真 MP3 导出转码（TR-EXPORT-MP3）

**权威：** `all_docs/requirements/专题L3-真MP3导出转码.md`  
**分期：** **W10 必有** · Spike `S-EXPORT-MP3-01`（**A** ffmpeg）· **已批准纳入**

- 四分：≠ 导出壳 ≠ CONVERT ≠ 听歌缓存  
- CAP-EXPORT-MP3-01…05（升格 EXPORT-08）；真 MPEG；无编码器诚实  

### 5.H.2 素材格式转换（TR-CONVERT）

**权威：** `专题L3-素材格式转换.md`  
**分期：** **W10 必有** · Spike `S-CONVERT-01` · **已批准纳入**

- 四分：≠ 导出 MP3 ≠ 生成 ≠ Partner  
- CAP-CONVERT-01…05；wav↔mp3；原件保留；不做 flac/视频  

### 5.H.3 Partner 真开放平台接通（TR-PARTNER-LIVE）

**权威：** `专题L3-Partner真开放平台接通.md`  
**分期：** **W10 必有** · S-LIB-01 / S-LYRIC-SEARCH-01 LIVE · **已批准纳入**

- 四分：≠ stub ≠ DRM ≠ 爬虫  
- CAP-PARTNER-LIVE-01…05；真 adapter；禁 stub 当 LIVE  

### 5.H.4 Partner DRM 离线（TR-PARTNER-DRM）

**权威：** `专题L3-Partner-DRM离线.md`  
**分期：** **W10 必有** · Spike `S-DRM-01` · **已批准纳入**

- 四分：≠ 自有离线 ≠ 试听 ≠ 破解  
- CAP-PARTNER-DRM-01…05；授权离线或诚实 UNSUPPORTED  

### 5.H.5 词库插入整段替换（TR-LEXICON-REPLACE）

**权威：** `专题L3-词库插入整段替换.md`  
**分期：** **W10 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 追加 ≠ CSV ≠ 歌词 AI 采纳  
- CAP-LEXICON-REPLACE-01…04（升格 APPLY-05）；显式替换 CTA  

### 5.H.6 Wave10 批准前收口索引（2026-09-09）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave10导出转换Partner-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave10导出转换Partner-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave10导出转换Partner-Wave10冻结.md` |

> ★包 5 专题 B2 已清。**已于 2026-09-09**「批准需求修订 · Wave10」纳入主需求批准态。

---

## 5.I 版本合并加深 + 发布/运维 专题摘要（增量 · **已纳入 2026-09-10 批准**）

> 权威细节以各 Wave11 专题 L3 为准。冻结见 `批准前收口-Wave11合并发布-Wave11冻结.md`。  
> **钉死：** 零人工=是★；MERGE=**可配置轨/段 picks**（禁写死冒充完成）；未就绪=**整次失败**；成功=**新 variant_id**；RELEASE=**about + 冒烟 + 清单**；禁假冒烟/商店上架冒充本包。

### 5.I.1 按轨/按段合并加深（TR-VARIANT-MERGE）

**权威：** `all_docs/requirements/专题L3-按轨按段合并加深.md`  
**分期：** **W11 必有** · 无 Spike · **已批准纳入**

- 四分：≠ A/B 试听 ≠ 局部重生 ≠ 变体元数据切换  
- CAP-VARIANT-MERGE-01…07；REQ-012 PRODUCT；Viewer 403；不做智能自动选轨  

### 5.I.2 发布与运维出门包（TR-RELEASE-OPS）

**权威：** `all_docs/requirements/专题L3-发布与运维出门包.md`  
**分期：** **W11 必有** · 无 Spike · **已批准纳入**

- 四分：≠ Wave CASE ≠ 设置偏好 ≠ 完整 CI 矩阵  
- CAP-RELEASE-OPS-01…06；about 可追溯；smoke 可绿；发布清单；商店/CD 远  

### 5.I.3 Wave11 批准前收口索引（2026-09-10）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave11合并发布-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave11合并发布-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave11合并发布-Wave11冻结.md` |

> ★包 2 专题 B2 已清。**已于 2026-09-10**「批准需求修订 · Wave11」纳入主需求批准态。

---

## 5.J 歌单社交 + 播放器体验/皮肤 专题摘要（增量 · **已纳入 2026-09-10 批准**）

> 权威细节以各 Wave12 专题 L3 为准。冻结见 `批准前收口-Wave12歌单播放器-Wave12冻结.md`。  
> **钉死：** 零人工=是★；新建歌单默认 **private**；分享到 workspace **须显式**；皮肤=**≥2 自有主题**；禁爬取/山寨酷狗皮肤/公开社区评论；随机播放·Media Session=**可后**。

### 5.J.1 自有歌单（TR-PLAYLIST）

**权威：** `all_docs/requirements/专题L3-自有歌单.md`  
**分期：** **W12 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 曲库扁平列表 ≠ 临时播放队列 ≠ 外站镜像  
- CAP-PLAYLIST-01…05；CRUD+排序+播全部；Viewer 只读；不做外站导入  

### 5.J.2 歌单分享与协作（TR-PLAYLIST-SHARE）

**权威：** `all_docs/requirements/专题L3-歌单分享与协作.md`  
**分期：** **W12 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 个人 CRUD ≠ 公开社区 ≠ 外站同步  
- CAP-PLAYLIST-SHARE-01…05；`private`\|`workspace`；协作策略；深链；公开广场远  

### 5.J.3 播放器体验加深（TR-PLAYER-UX）

**权威：** `all_docs/requirements/专题L3-播放器体验加深.md`  
**分期：** **W12 必有** · 无 Spike · **已批准纳入**

- 四分：≠ CAP-PLAYER 基线从零 ≠ 皮肤 ≠ 酷狗整端  
- CAP-PLAYER-UX-01…05；详情/队列/迷你条/快捷键/制作台互斥；随机/Media Session 可后  

### 5.J.4 播放器主题/皮肤（TR-PLAYER-SKIN）

**权威：** `all_docs/requirements/专题L3-播放器主题皮肤.md`  
**分期：** **W12 必有** · 无 Spike · **已批准纳入**

- 四分：≠ UX 功能 ≠ 全局单开关敷衍 ≠ 第三方皮肤市场  
- CAP-PLAYER-SKIN-01…04；≥2 自有主题；持久化；作用于听歌壳；禁山寨酷狗资产  

### 5.J.5 Wave12 批准前收口索引（2026-09-10）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave12歌单播放器-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave12歌单播放器-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave12歌单播放器-Wave12冻结.md` |

> ★包 4 专题 B2 已清。**已于 2026-09-10**「批准需求修订 · Wave12」纳入主需求批准态。

---

## 5.K 深度桌面能力 专题摘要（增量 · **已纳入 2026-09-10 批准**）

> 权威细节以各 Wave13 专题 L3 为准。冻结见 `批准前收口-Wave13深度桌面-Wave13冻结.md`。  
> **钉死：** 零人工=是★；壳=**Tauri**；首发=**Windows only**；默认**关窗到托盘**；配额满=**拒绝**+`OFFLINE_QUOTA_EXCEEDED`；升格媒体键；禁仅 PWA 冒充 / 原生全重写 / 爬取 / DRM 破解。  
> **形态修订：** 保留 Web 开发与能力；交付增量 = **可安装桌面壳**（非废止 Web）。

### 5.K.1 桌面壳与进程（TR-DESKTOP-SHELL）

**权威：** `all_docs/requirements/专题L3-桌面壳与进程.md`  
**分期：** **W13 必有** · 可有轻量 S-DESKTOP-01 · **已批准纳入**

- 四分：≠ 浏览器开发态 ≠ PWA ≠ 原生全重写  
- CAP-DESKTOP-SHELL-01…04；同机 API；单实例；macOS/自动更新可后  

### 5.K.2 系统托盘（TR-DESKTOP-TRAY）

**权威：** `all_docs/requirements/专题L3-系统托盘.md`  
**分期：** **W13 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 壳总帽 ≠ 媒体键 ≠ 任务栏钉选  
- CAP-DESKTOP-TRAY-01…03；自有图标；显示/退出；开机自启可后  

### 5.K.3 媒体键 / Media Session（TR-PLAYER-MEDIAKEY）

**权威：** `all_docs/requirements/专题L3-媒体键与MediaSession.md`  
**分期：** **W13 必有** · 无 Spike · **已批准纳入**

- 四分：≠ 页内快捷键 ≠ 制作台 ≠ 随机  
- CAP-PLAYER-MEDIAKEY-01…04；升格自 W12 可后项  

### 5.K.4 深度离线（TR-OFFLINE-DEEP）

**权威：** `all_docs/requirements/专题L3-深度离线.md`  
**分期：** **W13 必有** · 无 Spike · **已批准纳入**

- 四分：≠ W4 基线从零 ≠ DRM 包 ≠ 离线 AI  
- CAP-OFFLINE-DEEP-01…05；批量缓存；无网冷启动听歌主路径  

### 5.K.5 Wave13 批准前收口索引（2026-09-10）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave13深度桌面-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave13深度桌面-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave13深度桌面-Wave13冻结.md` |

> ★包 4 专题 B2 已清。**已于 2026-09-10**「批准需求修订 · Wave13」纳入主需求批准态。

---

## 5.L 听歌加深 + 导出音质 + Mureka S2 专题摘要（增量 · **已纳入 2026-09-11 批准**）

> 权威细节以各 Wave14 专题 L3 为准。冻结见 `批准前收口-Wave14-Wave14冻结.md`。  
> **钉死：** 零人工=是★；切分=**S2**（A+C 必达 PASS；D LIVE 可 PARTIAL）；Spike=`S-EXPORT-FLAC-01` · `S-MUREKA-S2-01`；禁假 Seek / 假 flac / 假码率 / stub LIVE。  
> **包映射：** A=SEEK/SHUFFLE/MEDIA-DEEP/MINI · C=EXPORT-FLAC/CONVERT-FLAC/BITRATE · D=MUREKA-S2。

### 5.L.1 进度 Seek（TR-PLAYER-SEEK）

**权威：** `all_docs/requirements/专题L3-进度Seek.md` · **W14 必有** · **已批准纳入**

### 5.L.2 随机播放（TR-PLAYER-SHUFFLE）

**权威：** `all_docs/requirements/专题L3-随机播放.md` · **W14 必有** · **已批准纳入**

### 5.L.3 Media Session 加深（TR-PLAYER-MEDIA-DEEP）

**权威：** `all_docs/requirements/专题L3-MediaSession加深.md` · **W14 必有** · **已批准纳入**

### 5.L.4 迷你条能力（TR-PLAYER-MINI）

**权威：** `all_docs/requirements/专题L3-迷你条能力.md` · **W14 必有** · **已批准纳入**

### 5.L.5 flac 导出（TR-EXPORT-FLAC）

**权威：** `all_docs/requirements/专题L3-flac导出.md` · **W14 必有** · Spike S-EXPORT-FLAC-01 · **已批准纳入**

### 5.L.6 flac 转换（TR-CONVERT-FLAC）

**权威：** `all_docs/requirements/专题L3-flac转换.md` · **W14 必有** · **已批准纳入**

### 5.L.7 多码率导出（TR-EXPORT-BITRATE）

**权威：** `all_docs/requirements/专题L3-多码率导出.md` · **W14 必有** · **已批准纳入**

### 5.L.8 Mureka S2（TR-GEN-MUREKA-S2）

**权威：** `all_docs/requirements/专题L3-MurekaS2.md` · **W14 必有（Spike 先）** · **S2：LIVE 可 PARTIAL** · **已批准纳入**

### 5.L.9 Wave14 批准前收口索引（2026-09-11）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave14-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave14-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave14-Wave14冻结.md` |

> ★包 8 专题 B2 已清。**已于 2026-09-11**「批准需求修订 · Wave14」纳入主需求批准态。

---

## 5.M 完整创作流水线专题摘要（增量 · **已纳入 2026-09-11 批准**）

> 权威细节以 `专题L3-完整创作流水线.md` 为准。冻结见 `批准前收口-Wave15-Wave15冻结.md`。  
> **钉死：** 零人工=是★；目标时长默认 **240s±15s**；单段 MusicGen 上限诚实；禁假循环凑时长、stub 成片、无 runtime 假歌词成功；可售/真人棚录/翻唱原曲=不做；**VOCAL 升格见 §5.N（W16 必有门禁）**。  
> **包映射：** PIPE · LYRIC · AUDIO · STITCH。

### 5.M.1 完整创作流水线（TR-CREATE-PIPE）

**权威：** `all_docs/requirements/专题L3-完整创作流水线.md` · **W15 必有** · **已批准纳入**

### 5.M.2 创作歌词（TR-CREATE-LYRIC）

**权威：** 同上 § LYRIC · Spike `S-CREATE-LYRIC-01` · **W15 必有** · **已批准纳入**

### 5.M.3 创作旋律/成片（TR-CREATE-AUDIO）

**权威：** 同上 § AUDIO · **W15 必有** · **已批准纳入**

### 5.M.4 时长拼接（TR-CREATE-STITCH）

**权威：** 同上 § STITCH · Spike `S-CREATE-STITCH-01` · **W15 必有** · **已批准纳入**

### 5.M.5 Wave15 批准前收口索引（2026-09-11）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave15-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave15-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave15-Wave15冻结.md` |

> ★包 4 专题 B2 已清。**已于 2026-09-11**「批准需求修订 · Wave15」纳入主需求批准态。

---

## 5.N 创作能力补齐专题摘要（增量 · **已纳入 2026-09-11 批准**）

> 权威细节以 `专题L3-创作能力补齐.md` 为准。冻结见 `批准前收口-Wave16-Wave16冻结.md`。  
> 对照：`catalog-创作能力对照-人创AI.md`。  
> **钉死：** 零人工=是★；VOCAL=必有门禁（LIVE 可 PARTIAL）；DRIVE=乐理须可注入生成；禁 stub 人声/空分轨；混音母带/哼唱/可售/真人/翻唱=可后或不做。  
> **包映射：** TITLE · VOCAL · GROOVE · ARRANGE · DRIVE · ALIGN · KEYBPM。

### 5.N.1 AI 命题（TR-CREATE-TITLE）

**权威：** `专题L3-创作能力补齐.md` § TITLE · **W16 必有** · **已批准纳入**

### 5.N.2 AI 模拟人声（TR-CREATE-VOCAL）

**权威：** 同上 § VOCAL · Spike `S-CREATE-VOCAL-01` · **W16 必有** · LIVE 可 PARTIAL · **已批准纳入**

### 5.N.3 节奏/律动（TR-CREATE-GROOVE）

**权威：** 同上 § GROOVE · Spike `S-CREATE-GROOVE-01` · **W16 必有** · **已批准纳入**

### 5.N.4 编曲分层（TR-CREATE-ARRANGE）

**权威：** 同上 § ARRANGE · Spike `S-CREATE-ARRANGE-01` · **W16 必有** · **已批准纳入**

### 5.N.5 建议驱动成片（TR-CREATE-DRIVE）

**权威：** 同上 § DRIVE · **W16 必有** · **已批准纳入**

### 5.N.6 词曲粗对齐（TR-CREATE-ALIGN）

**权威：** 同上 § ALIGN · **W16 必有** · **已批准纳入**

### 5.N.7 调性·BPM（TR-CREATE-KEYBPM）

**权威：** 同上 § KEYBPM · **W16 必有** · **已批准纳入**

### 5.N.8 Wave16 批准前收口索引（2026-09-11）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave16-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave16-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave16-Wave16冻结.md` |

> ★包 7 专题 B2 已清。**已于 2026-09-11**「批准需求修订 · Wave16」纳入主需求批准态。

---

## 5.O 成片加深专题摘要（增量 · **已纳入 2026-09-11 批准**）

> 权威细节以 `专题L3-成片加深.md` 为准。冻结见 `批准前收口-Wave17-Wave17冻结.md`。  
> **钉死：** 零人工=是★；**成片时长 = 用户指定或结构/段数/模型自然结果**（默认不强调 4 分钟；仅 `duration_mode=explicit` 时才按目标±容差验收）；禁假 loop 凑时长；VOCAL LIVE 有钥可播、无钥 PARTIAL；PIPE↔Studio 开关须进 payload；MIX/MASTER/HUM/可售/真人/翻唱=可后或不做。  
> **包映射：** FULL-DUR（时长证据，非固定 240）· VOCAL-LIVE · PIPE-STUDIO。  
> **时长语义修订：** 2026-09-11 用户三点钉死（默认不强调满长 4 分钟；成功不强制 240±15，除非用户明确指定目标）。

### 5.O.1 成片时长证据（TR-FULL-DUR）

**权威：** `专题L3-成片加深.md` § FULL-DUR · Spike `S-FULL-DUR-01` · **W17 必有** · **已批准纳入** · **时长语义见上修订**

### 5.O.2 人声 LIVE（TR-VOCAL-LIVE）

**权威：** 同上 § VOCAL-LIVE · Spike `S-VOCAL-LIVE-01` · **W17 必有（有钥）** · 无钥 PARTIAL · **已批准纳入**

### 5.O.3 PIPE↔Studio 加深（TR-PIPE-STUDIO）

**权威：** 同上 § PIPE-STUDIO · Spike `S-PIPE-STUDIO-01` · **W17 必有** · **已批准纳入**

### 5.O.4 Wave17 批准前收口索引（2026-09-11）

| # | 路径 |
|---|------|
| 1 | `all_docs/requirements/批准前收口-Wave17-覆盖率重算.md` |
| 2 | `all_docs/requirements/批准前收口-Wave17-依赖与Spike总表.md` |
| 3 | `all_docs/requirements/批准前收口-Wave17-Wave17冻结.md` |

> ★包 3 专题 B2 已清。**已于 2026-09-11**「批准需求修订 · Wave17」纳入主需求批准态。

---

## 14. 批准

- 状态：**已批准（含 AI 语义 P0 + PRODUCT★包 Wave1 + 听歌线 Wave4 + 歌词线 Wave5 + 乐理线 Wave6 + 词库线 Wave7 + 正版全网搜 Wave8 + 乐理交互/词库加深 Wave9 + 导出/转换/Partner LIVE/DRM/REPLACE Wave10 + 版本合并/发布运维 Wave11 + 歌单社交/播放器皮肤 Wave12 + 深度桌面 Wave13 + Wave14 听歌加深/导出音质/Mureka S2 + Wave15 完整创作流水线 + Wave16 创作能力补齐 + Wave17 成片加深）**
- 原批准：2026-07-17「批准需求」
- 修订批准：2026-07-17「批准需求修订」（B：歌词+词典全集+结构/和弦/旋律建议）
- **PRODUCT 升格批准：** 2026-09-06「批准需求修订」（★包：真音频 / 真生成 / 局部重生写回 / A/B / DAW 导出 / 四运行时）
- **听歌线批准：** 2026-09-08「批准需求修订 · 听歌线」（LEGAL / LIB / PLAYER / OFFLINE-PLAY · Wave4）
- **歌词线批准：** 2026-09-09「批准需求修订 · 歌词线」（LYRIC / FOLLOW / SEARCH · Wave5）
- **乐理线批准：** 2026-09-09「批准需求修订 · 乐理线」（FORM / HARMONY / MELODY · Wave6）
- **词库线批准：** 2026-09-09「批准需求修订 · 词库线」（CORE / EXPAND / APPLY · Wave7）
- **正版全网搜批准：** 2026-09-09「批准需求修订 · 正版全网搜」（CFG / SEARCH / INGEST / LYRIC-PARTNER · Wave8）
- **Wave9 批准：** 2026-09-09「批准需求修订 · Wave9」（FORM-EDIT / HARMONY-PAD / MELODY-ROLL / LEXICON-CSV）
- **Wave10 批准：** 2026-09-09「批准需求修订 · Wave10」（EXPORT-MP3 / CONVERT / PARTNER-LIVE / PARTNER-DRM / LEXICON-REPLACE）
- **Wave11 批准：** 2026-09-10「批准需求修订 · Wave11」（VARIANT-MERGE / RELEASE-OPS）
- **Wave12 批准：** 2026-09-10「批准需求修订 · Wave12」（PLAYLIST / SHARE / PLAYER-UX / PLAYER-SKIN）
- **Wave13 批准：** 2026-09-10「批准需求修订 · Wave13」（DESKTOP-SHELL / TRAY / MEDIAKEY / OFFLINE-DEEP · Tauri Win）
- **Wave14 批准：** 2026-09-11「批准需求修订 · Wave14」（SEEK / SHUFFLE / MEDIA-DEEP / MINI / EXPORT-FLAC / CONVERT-FLAC / BITRATE / MUREKA-S2 · **S2**）
- **Wave15 批准：** 2026-09-11「批准需求修订 · Wave15」（CREATE-PIPE / LYRIC / AUDIO / STITCH）
- **Wave16 批准：** 2026-09-11「批准需求修订 · Wave16」（TITLE / VOCAL / GROOVE / ARRANGE / DRIVE / ALIGN / KEYBPM）
- **Wave17 批准：** 2026-09-11「批准需求修订 · Wave17」（FULL-DUR / VOCAL-LIVE / PIPE-STUDIO）
- 视觉：2026-09-06「批准视觉设计」（v2 · `all_docs/design/XFAiMusicAgent-visual-v2/mocks/`）
- 下一阶段：**Wave17 技术设计 / 视觉 / 计划（建议 D-Test/Pl-Test=S3-Auto · Pl-Exec=E1）**；MIX/MASTER/HUM/可售等须另 TR0
