# 专题 L3：词库 CRUD 与检索（CAP-LEXICON-CORE）

> 日期：2026-09-09 | 分期：**W7 必有**  
> 对标：工作室押韵/意象/曲风/Prompt 词库管理（非全网爬词）  
> 关联：主需求 REQ-023…026 · REQ-031 · TR-LEXICON-EXPAND / APPLY  
> **Wave7：** 是 · **阻塞词库线批准修订：是**  
> **定位：** 工作区词条的 **CRUD + 按 kind/关键词检索 + 离线读已缓存**；**不是** AI 扩写、不是插入创作上下文、不是听歌曲库。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · 词库 CORE** | LexiconEntry：kind ∈ rhyme\|imagery\|genre\|prompt；列表/搜/增/改/删 |
| **≠ 易混 A · AI 扩写** | Job `lexicon.expand` — **TR-LEXICON-EXPAND** |
| **≠ 易混 B · 插入应用** | 写入歌词/生成参数 — **TR-LEXICON-APPLY** |
| **≠ 易混 C · 听歌曲库** | Track 点播 — TR-LIB |

> **四分钉死：** CRUD 检索 ≠ 扩写 ≠ 插入应用 ≠ 听歌库。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-LEXICON-CORE | 词库壳总帽 | **W7 必有** |
| CAP-LEXICON-CORE-01 | 四 kind Tabs + 列表 | **W7 必有** |
| CAP-LEXICON-CORE-02 | 关键词检索（term/body） | **W7 必有** |
| CAP-LEXICON-CORE-03 | 新建 / 编辑 / 删除（Editor+） | **W7 必有** |
| CAP-LEXICON-CORE-04 | Viewer 只读；空态/无结果 | **W7 必有** |
| CAP-LEXICON-CORE-05 | 离线：可读已缓存命中；不可写 | **W7 必有** |
| CAP-LEXICON-CORE-06 | 批量导入 CSV | **可后 → W9 升格** · 见 `专题L3-词库CSV批量导入.md` |
| CAP-LEXICON-CORE-07 | 音素级 phoneme | **远/P1 · 不做于本包** |

---

## 3. 范围与 Spike

| 做 | 不做 |
|----|------|
| `/lexicon` 完成四 kind CRUD+搜 | 全网爬词 |
| API list/create/update/delete | 自研训练 |
| 离线 IndexedDB 缓存读 | 扩写/插入（另 TR） |

**Spike：** 无（本专题不依赖 LLM）

---

## 4. 数据模型

```text
LexiconEntry { id, workspace_id, kind, term, body, updated_at? }
kind: rhyme | imagery | genre | prompt
```

| REQ | 验收 |
|-----|------|
| REQ-LX-01 | GET 列表支持 kind + q；空 q 可列 kind 下条目（LIMIT 合理） |
| REQ-LX-02 | POST/PATCH/DELETE；Viewer → 403 |
| REQ-LX-03 | 删除后列表不可见；编辑后 GET 可读回 |

---

## 5. 交互

| REQ | 验收 |
|-----|------|
| REQ-LX-04 | Tabs 切换 kind 刷新列表 |
| REQ-LX-05 | 搜索框 + 空结果引导换词 |
| REQ-LX-06 | 表单新建/编辑；确认删除 |

---

## 6. 错误码

`LEXICON_FORBIDDEN` · `LEXICON_NOT_FOUND` · `KIND_INVALID` · `TERM_EMPTY` · `OFFLINE_WRITE_BLOCKED`

---

## 7. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-LX-CORE-01 | Editor 新建 rhyme | 列表可见 |
| SC-LX-CORE-02 | 检索命中 | 返回含 term |
| SC-LX-CORE-03 | Viewer 写 | 403 |
| SC-LX-CORE-04 | 删除 | 不再列出 |
| SC-LX-CORE-05 | 离线有缓存 | 可读；写被拒 |

---

## 8. 技术实现标准（00-v）

- **PRODUCT：** 侧栏词库页可完成 CRUD+搜；API 真写 SQLite。  
- **禁止：** 仅前端假列表；无 delete 冒充完成。  
- **模块：** `LexiconPage` · `api/lexicon` · `content` lexicons 路由 · IDB 缓存。  

---

## 9. 验收业务链

`UI：词库·新建 → API POST → DB → 列表可见 → 搜 q 命中 → 编辑/删除`

| 草案 ID | 覆盖 | 禁令 |
|---------|------|------|
| auto.lexicon.crud | SC-01…04 | 禁仅 UI 无 API |
| auto.lexicon.offline | SC-05 | 禁离线假写成功 |

---

## 10. 分期钉死

**W7 必有** 01…05 · 06 可后 · 07 不做于本包  
**阻塞词库线批准：是**

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · 专题状态 **已完成**
