# Spike 报告：S-GEN-01 + S-RT-01

> 日期：2026-09-06  
> 状态：**选型已定 G1=Mureka · S2 待 Key 验通**（2026-09-07：无 Key · spike 退出码 2 已验 · M6 PARTIAL）  
> 依据：L3 TR-GEN / TR-RUNTIME · PRODUCT 技术设计修订（已批）  
> 用户拍板：2026-09-06「G1」

---

## 0. 一句话结论

| Spike | 结论 | 含义 |
|-------|------|------|
| **S-RT-01** | **CONDITIONAL GO（设计通过 · 实现未绿）** | 四通路探测方式已钉死；当前代码**全体假绿**，须在 Wave1 换成真 probe。无 Key 时允许「未配置」，禁止假绿。 |
| **S-GEN-01** | **选型 GO · 接入 CONDITIONAL** | 主 provider = **Mureka**（用户 G1）。S1 书面选型完成。**S2**（真 Key→可播）仍 PENDING，完成前禁标 CAP-GEN PRODUCT 完成。 |

### 0.1 选型锁定（G1）

| 项 | 值 |
|----|-----|
| Provider id | `mureka` |
| 绑定 runtime（默认） | `cloud`（音乐生成能力） |
| 文档入口 | https://platform.mureka.ai/docs/ |
| Wave1 能力切片 | Song Generation / Instrumental Generation（优先）；Lyrics API 可复用歌词能力 |
| Stem | 若 API 无分轨 → **仅 master + missing 诚实**（§3 预钉不变） |
| 环境变量（建议） | `MUREKA_API_KEY`（仅服务端；勿提交 git）· 可选 `MUREKA_BASE_URL` |
| 适配模块（计划） | `apps/api/app/adapter/providers/mureka.py`（或 worker 同构） |

未完成 S2 前，**不得**将 CAP-GEN / CAP-REGEN 标 PRODUCT 完成。

---

## 1. 现状盘点（仓库事实）

| 项 | 事实 |
|----|------|
| Adapter | `apps/api/app/adapter/__init__.py`：LLM 可走 OpenAI 兼容；**音频一律 stub**（`source: stub`） |
| Health | `POST .../runtimes/{runtime}/health`：**硬编码** `healthy=True` + 假 latency |
| Seed | 四 runtime 种子假绿 |
| Worker | `apps/worker` 仅占位，Job 在 API `BackgroundTasks` 内跑 |
| AudioAsset | PRODUCT 模型未落地；导出 `make_tone_wav` |
| 环境变量 | **无**全局 `MUSIC_*` / `NVIDIA_*`；Key 设计在 `RuntimeConfig.config_json`，UI 尚未收 Key |

→ 触碰禁令：`GEN_STUB_FORBIDDEN` 风险 · `RT_FAKE_HEALTH_FORBIDDEN`（现状即假测通）。

---

## 2. S-RT-01 · 四通路最小探测（S1 文档）

| Runtime | 最小探测 | 成功判据 | 无账号时 UI |
|---------|----------|----------|-------------|
| `cloud` | `POST {endpoint}/chat/completions` 极短 ping（或供应商 `/models`）+ Bearer | HTTP 2xx + latency_ms>0 | 「未配置」· 禁假绿 |
| `local` | 同 OpenAI 兼容：`POST {base_url}/chat/completions` 或 `GET /health`（若自建暴露） | 同上 | 「未配置/不可达」 |
| `nvidia.nim` | NVIDIA Integrate：`POST https://integrate.api.nvidia.com/v1/chat/completions`（或 NIM 服务 OpenAPI health） | 同上；401→`RT_PROBE_FAILED` | 「未配置」OK |
| `nvidia.local` | 本机/内网 TRT-LLM / OpenAI 兼容 `base_url` ping | 同上 | 长期未配置 OK · **禁假绿** |

**S2 现状：** 本机 Spike **未能**对 cloud/local 打出真绿（无用户 Key/endpoint）。  
**S3：** UX 四入口在 v2 mock 已齐；实现须跟。  
**S4 NO-GO 条件：** 若 Wave1 仍保留硬编码 healthy → 正式 `RT_FAKE_HEALTH_FORBIDDEN` 阻塞。

**Spike 裁决（运行时）：** 探测规格 **GO**；实现须排进 Wave1 Task-0「真 health」作为硬前置。

---

## 3. S-GEN-01 · 供应商候选（S1 书面选型表）

| 候选 | 类型 | Stem | 试用/商用 | 备注 | 建议 |
|------|------|------|-----------|------|------|
| **A. Mureka API** | 官方音乐 API（歌/伴奏/扩写） | 文档称有能力演进；Wave1 可先 master | 需注册 platform.mureka.ai | 合规官方向 | **首选推荐** |
| **B. Replicate · MusicGen / Stable Audio 类** | 托管开源模型 | 常仅 master/伴奏 | Replicate Key 易得 | 工程友好、少人声整曲 | **次选（快速探路）** |
| **C. ElevenLabs Eleven Music** | 带人声整曲 API | 需查当前 docs | 付费 API | 人声向 | 备选 |
| **D. 聚合层（AI/ML API / EvoLink 等）** | 统一网关含音乐模型 | 视子模型 | 一 Key 多模 | 依赖第三方包装 | 备选 |
| **E. 自托管 MusicGen** | 本地 GPU | 通常 master | 无 SaaS 费 | 对齐 `local` / `nvidia.local` | 中长期 |
| ~~Suno 官方自助 API~~ | — | — | 2026 仍非稳定自助 | 不选为 Wave1 主路径 | **不选** |
| ~~Udio 公开 API~~ | — | — | 无稳定公开 API | — | **不选** |

### 无 stem 时产品行为（S3 · 预钉）

- 入库：**master 必有**  
- stems：`drums/bass/vocals/other` → manifest / UI **missing**（诚实）  
- 制作台：可播 master；分轨行标 `AUDIO_NOT_READY`  
- 导出：跳过缺失轨并写入 MANIFEST（与 CAP-EXPORT 一致）

### S2（真 Key E2E）

**本回合未执行**（环境无商用 Key）。须你选定候选并提供试用 Key 后，再跑：

`brief → provider HTTP → wav 落盘 → AudioAsset ready → 制作台可闻`

---

## 4. 选型决议（已关闭）

| 日期 | 用户 | 决议 |
|------|------|------|
| 2026-09-06 | `G1` | Wave1 主音乐 provider = **Mureka**；不选 G2/G3 |

### 仍待你配合（S2）

1. 在 https://platform.mureka.ai 注册并取得 API Key  
2. 本地配置（示例，**勿把完整 Key 发到聊天**）：

```bash
# apps/api/.env 或环境变量（勿提交）
MUREKA_API_KEY=sk-...
# 可选
MUREKA_BASE_URL=https://api.mureka.ai
```

3. 回复「Key 已就绪」或「先写 Wave1 计划」——有 Key 时再跑 brief→wav→入库→可播；无 Key 时可先排计划与骨架（禁 stub 成功路径）。

---

## 5. Wave1 衔接（G1 锁定后）

1. **Task-RT：** 删假绿；真 probe  
2. **Task-ASSET：** AudioAsset + Studio AudioEngine  
3. **Task-MUREKA：** `MusicProvider` → Mureka Song/Instrumental；映射 artifacts→AudioAsset  
4. **Task-GEN UI：** 未配置阻止开跑；成功去制作台试听  
5. REGEN → AB → EXPORT  

---

## 6. 记录

- 变更：`all_docs/changes/2026-09-06-Spike选型G1-Mureka.md`
