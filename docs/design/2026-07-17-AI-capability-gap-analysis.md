# 变更分析：AI 能力层补强（歌词 / 词典 / 创作助手）

> 类型：新功能（相对已批需求的缺口）  
> 日期：2026-07-17  
> 阶段：重入 requirements（设计并行修订）  
> 状态：待用户确认优先级后再改正式 REQ

## 问题诊断

当前已批 P0 把 AI 主要落在 **音频生成 + 局部重生成**（REQ-005～009），`E10 歌词/和弦工坊` 被标为 **P1（S2）**。  
结果是：制作台「能出声」，但缺少专业创作前半段最常用的 **词曲语义 AI**——歌词、押韵/意象词典、风格词库、提示词资产等。用户感知为「缺少使用 AI 创作的能力」。

## 目标架构：AI 能力平面（Capability Plane）

不要为每个能力单独堆页面；在现有 **model-adapter** 之上增加统一 **AI Capability Hub**：

```
制作台 UI / 歌词面板 / 词库面板 / 生成抽屉
        │
        ▼
AI Capability Hub（能力注册表 + 统一 Job）
  · capability_id · input_schema · output_schema · provider_binding
        │
        ▼
model-adapter（多供应商：音乐音频 / LLM 文本 / 可选 ASR·对齐）
        │
        ▼
工程资产：LyricsDocument · LexiconAsset · PromptTemplate · GenerationSnapshot
```

原则：

1. **能力可插拔**：歌词、词典、和弦建议、风格迁移描述等均为注册能力，不是写死按钮。  
2. **出入都是工程资产**：结果写入可版本化对象，可进变体/导出元数据。  
3. **与时间轴对齐**：歌词按 Section（Intro/Verse/Chorus）挂接，重生可选「只改词 / 只改声 / 词声一起」。  
4. **文本类 AI 与音频类 AI 分流**：LLM 负责词与结构；音乐模型负责声；适配层统一鉴权、计费、快照。

## AI 能力全景（建议纳入平台的能力目录）

### A. 语义与歌词（当前最大缺口）

| 能力 ID | 说明 | 输入 | 输出 |
|---------|------|------|------|
| `lyrics.generate` | 主题/情绪/结构 → 分段歌词 | brief, sections, lang, rhyme_scheme | LyricsDocument |
| `lyrics.rewrite` | 改写指定段（更押韵/更短/更贴人设） | section_id, constraints | 新段文本 |
| `lyrics.align` | 词与段落/拍点粗对齐 | lyrics + timeline | 时间码建议 |
| `lyrics.from_audio` | 听写/转写（可选） | 人声轨 | 带时间码词 |

### B. 词典 / 词库（「词典」应拆成多类，避免一个模糊功能）

| 能力 ID | 说明 | 专业价值 |
|---------|------|----------|
| `lexicon.rhyme` | 押韵词典：韵脚、多音、近韵 | 写词刚需 |
| `lexicon.imagery` | 意象/情绪词库（雨夜、赛博、史诗…） | 补 brief、防空洞词 |
| `lexicon.genre` | 曲风术语与配器提示词库 | 稳定生成风格 |
| `lexicon.prompt` | 工作室私有 Prompt/禁忌词模板 | 厂牌味道可复用 |
| `lexicon.phoneme` | 歌唱发音/咬字提示（中英） | 人声合成前处理 |

词典本身分两层：

- **检索型**：本地/云端词库查询（可弱网缓存）— 不全靠生成模型。  
- **生成型**：AI 根据上下文「扩写词簇 / 押韵候选」— 走 LLM。

### C. 结构与乐理辅助（可与 S2 合并分期）

| 能力 ID | 说明 |
|---------|------|
| `form.suggest` | 曲式段落建议 |
| `harmony.suggest` | 和弦进行建议 → 可导出 MIDI |
| `melody.suggest` | 主旋律 MIDI 草案 |

### D. 已有音频能力（保留并与词打通）

| 能力 ID | 已有对应 |
|---------|----------|
| `audio.generate` | REQ-005 |
| `audio.regenerate` | REQ-007～009 |
| `audio.stems` / `midi.export` | REQ-015 |

**打通点：** `lyrics.generate` → 用户确认词 → `audio.generate(lyrics=…)`；局部重生可选 `regenerate_mode: lyrics_only | audio_only | both`。

## 制作台里「怎么用」（交互挂载）

| 位置 | AI 入口 |
|------|---------|
| 生成抽屉 | 能力选择器：整曲 / 仅词 / 词+曲；挂词库与模板 |
| 段落右键 | 「重写本段歌词」「本段词+声重生」 |
| 右侧「词面板」 | 分段编辑、押韵检查、一键候选、采纳进工程 |
| 「词库」页/抽屉 | 韵脚检索、意象簇、工作室 Prompt 库 CRUD |
| 导出元数据 | `lyrics.lrc` / `lyrics.json` 进 DAW 包（扩展 REQ-015） |

## 对现有文档的影响（若采纳）

| 文档 | 变更 |
|------|------|
| 立项 | S2 部分能力 **提前**；或新增子系统 **S1.5 AI 语义工坊** |
| 需求 | 新增 Epic E11 AI Capability Hub；REQ：歌词/词库/能力注册；扩展导出 |
| 设计 | adapter 增加 text/LLM provider；数据实体 LyricsDocument、Lexicon* |
| 原型 | 增加「词面板」「词库」屏 |

## 建议分期（避免又做成空壳大全）

| 批次 | 内容 | 理由 |
|------|------|------|
| **P0+（建议立刻补进本期）** | Capability Hub 骨架 + `lyrics.generate/rewrite` + `lexicon.rhyme` + `lexicon.prompt` + 词挂时间轴 + 导出词文件 | 补齐「用 AI 创作」感知；与制作台强绑定 |
| P1 | imagery/genre 词库、align、harmony/melody suggest | 加深专业度 |
| P2 | from_audio 转写、phoneme、自有词库训练 | 成本与复杂度高 |

## 风险

- LLM 与音乐 API 双成本 → Job 统一计量。  
- 歌词版权/敏感词 → 过滤与声明。  
- 「词典」若只做静态表无 AI → 用户仍觉得不够 AI；检索 + 生成候选要同时有。
