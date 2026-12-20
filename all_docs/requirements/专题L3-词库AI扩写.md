# 专题 L3：词库 AI 扩写（CAP-LEXICON-EXPAND）

> 日期：2026-09-09 | 分期：**W7 必有** · Spike `S-LEXICON-01`  
> 对标：输入种子词 → AI 扩写词簇  
> 关联：REQ-023（扩写）· `lexicon.expand` · TR-LEXICON-CORE / APPLY  
> **Wave7：** 是 · **阻塞词库线批准：是**  
> **定位：** 联网 Job 扩写候选词；**不是** CRUD、不是自动写入词库（可一键另存属 APPLY/CORE 协作）。

---

## 1. 术语（四分）

| 术语 | 含义 |
|------|------|
| **本能力** | `lexicon.expand`：seed + kind → terms[] |
| **≠ CORE** | 持久化 CRUD |
| **≠ APPLY** | 插入歌词/生成 |
| **≠ 歌词生成** | lyrics.generate |

---

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-LEXICON-EXPAND | 扩写总帽 | **W7 必有** |
| CAP-LEXICON-EXPAND-01 | 有 seed 发起 Job | **W7 必有** |
| CAP-LEXICON-EXPAND-02 | 展示 terms 草稿（未自动入库） | **W7 必有** |
| CAP-LEXICON-EXPAND-03 | 离线拦截 | **W7 必有** |
| CAP-LEXICON-EXPAND-04 | 无 runtime 诚实失败 | **W7 必有** |
| CAP-LEXICON-EXPAND-05 | 「存入词库」单条/批量（写 CORE） | **W7 必有** |
| CAP-LEXICON-EXPAND-06 | 多模型对比扩写 | **远** |

---

## 3. Spike `S-LEXICON-01`

| 项 | 验收 |
|----|------|
| S1 | 默认 LLM runtime 文档化 |
| S2 | 无 Key → Job **failed** · `LEXICON_RUNTIME_DISABLED`；**禁止**固定范文 succeeded |
| S3 | 有运行时：terms ≥1 非空串 |
| S4 | NO-GO 阻塞扩写 PRODUCT 出门（手建词条仍属 CORE） |

---

## 4. 错误码

`SEED_EMPTY` · `OFFLINE_AI_BLOCKED` · `LEXICON_RUNTIME_DISABLED` · `JOB_FAILED`

---

## 5. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-LX-EXP-01 | 有 runtime | terms 非空 |
| SC-LX-EXP-02 | 无 runtime | failed/DISABLED；无假绿 |
| SC-LX-EXP-03 | 离线 | 不发 Job |
| SC-LX-EXP-04 | seed 空 | SEED_EMPTY |
| SC-LX-EXP-05 | 存入词库 | CORE 列表可见新 term |

---

## 6. 技术实现标准

- **PRODUCT：** Job 真 LLM 或诚实失败；结果可入库。  
- **禁止：** stub 固定「光芒、光亮」标 succeeded（除非 `XF_LEXICON_ALLOW_STUB=1` 调试）。  
- **契约：** input `{ seed, kind }`；result `{ terms: string[] }`。

---

## 7. 验收链

`UI：填 seed → expand Job → 展示 terms →（可选）存入 → GET lexicons 可见`

| 草案 | 覆盖 | 禁令 |
|------|------|------|
| auto.lexicon.expand_neg | SC-02/03/04 | 禁假成功 |
| auto.lexicon.expand_save | SC-05 | 禁只展示不入库断言 |

---

## 8. 分期钉死

**W7 必有** 01…05 · 06 远  
**Spike：** `S-LEXICON-01`  
**阻塞词库线批准：是**

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · Spike 同意 · 专题状态 **已完成**
