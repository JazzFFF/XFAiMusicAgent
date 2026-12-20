# 专题 L3：词库 CSV 批量导入（CAP-LEXICON-CSV）

> 日期：2026-09-09 | 分期：**W9 必有**  
> 对标：工作室词库批量入库  
> 关联：升格 `CAP-LEXICON-CORE-06` · 父专题 `专题L3-词库CRUD与检索.md`  
> **Wave9：** 是 · **阻塞本波批准修订：是**  
> **定位：** 上传 CSV → 校验 kind/term/body → **批量写入** LexiconEntry + 错误行报告；**不是** AI 扩写、不是插入创作、不是 phoneme、不是全网爬词。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · CSV 导入** | 文件解析 + 逐行校验 + 批量 create；报告成功/失败行 |
| **≠ 易混 A · 单条 CRUD** | 表单新建/编辑 — **TR-LEXICON-CORE 01…05** |
| **≠ 易混 B · AI 扩写入库** | expand 后再存 — **TR-LEXICON-EXPAND** |
| **≠ 易混 C · 听歌/Partner 入库** | Track from-partner — TR-PARTNER |

> **四分钉死：** CSV 批量 ≠ 单条 CRUD ≠ 扩写 ≠ Partner 入库。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-LEXICON-CSV | CSV 批量导入总帽（=升格 CORE-06） | **W9 必有** |
| CAP-LEXICON-CSV-01 | Editor+ 可上传 CSV（或粘贴文本）入口 | **W9 必有** |
| CAP-LEXICON-CSV-02 | 表头约定：`kind,term,body`（kind∈四值）；缺列/非法 kind 行失败 | **W9 必有** |
| CAP-LEXICON-CSV-03 | 合法行写入 DB；列表/检索可见 | **W9 必有** |
| CAP-LEXICON-CSV-04 | 返回报告：`ok_count` / `fail_count` / 失败行号+原因 | **W9 必有** |
| CAP-LEXICON-CSV-05 | Viewer → 403；空文件/超限诚实错误 | **W9 必有** |
| CAP-LEXICON-CSV-06 | 音素列 phoneme / 模糊去重合并 UI | **远/不做于本包**（phoneme 仍不做） |
| CAP-LEXICON-CSV-07 | 导出 CSV | **可后** |

---

## 3. 范围裁决与 Spike

| 做 | 不做 |
|----|------|
| `/lexicon` 导入对话框 + API `POST …/import`（或等价） | 全网爬词 |
| UTF-8 CSV；行级部分成功允许（成功行提交、失败行报告） | 静默丢弃失败行且报告全绿 |
| 单次行数上限文档化（建议 ≤500 或可配置） | 自研训练 |

**Spike：** 无

**冲突策略（钉死草案，B2 可改）：** 同 workspace+kind+term **跳过并记 fail「duplicate」**（不静默覆盖）；B2 可选改为覆盖。

---

## 4. 数据与契约

```text
CSV header: kind,term,body
kind: rhyme | imagery | genre | prompt
ImportReport { ok_count, fail_count, failures: [{ line, reason }] }
```

| REQ | 验收 |
|-----|------|
| REQ-CSV-01 | 合法 3 行 → ok_count=3；GET 可见 |
| REQ-CSV-02 | 1 合法 + 1 非法 kind → ok=1 fail=1；报告含行号 |
| REQ-CSV-03 | Viewer → `LEXICON_FORBIDDEN` |
| REQ-CSV-04 | 空文件 / 无表头 → `CSV_INVALID`；零写入 |

---

## 5. 交互

| REQ | 验收 |
|-----|------|
| REQ-CSV-05 | 选择文件 → 预检（可选）→ 确认导入 → 展示报告 |
| REQ-CSV-06 | 导入后当前 kind Tab 列表可刷新见到成功行 |

---

## 6. 错误码

`LEXICON_FORBIDDEN` · `CSV_INVALID` · `CSV_TOO_LARGE` · `KIND_INVALID` · `TERM_EMPTY` · `CSV_DUPLICATE`

---

## 7. 必测场景（SC）

| ID | 场景 | 期望 | 证据 |
|----|------|------|------|
| SC-CSV-01 | 合法多行导入 | ok_count 与列表一致 | API |
| SC-CSV-02 | 混入非法行 | 部分成功 + failures | API |
| SC-CSV-03 | Viewer | 403 | API |
| SC-CSV-04 | 空/坏表头 | 零写入 + CSV_INVALID | API |
| SC-CSV-05 | 重复 term（同 kind） | 按钉死策略跳过/记 fail | API |
| SC-CSV-06 | UI 导入后列表可见 | 成功行出现 | UI |

---

## 8. 技术实现标准（00-v）

- **PRODUCT：** 真写 SQLite + 真报告。  
- **禁止：** 前端假「已导入 N 条」无 API；吞掉失败行。  
- **模块：** LexiconPage 导入 · `api/lexicon` import · content 路由。  
- **契约：** `auto.lexicon_csv.import` 禁仅 toast。

---

## 9. 验收业务链

`UI：词库·导入CSV → API import → DB 写入合法行 → 报告 → 列表可见`

| 草案 ID | 覆盖 SC | 禁令 |
|---------|---------|------|
| auto.lexicon_csv.import | SC-01/02/06 | 禁假计数 |
| auto.lexicon_csv.neg | SC-03/04/05 | 禁 Viewer 可写 |

---

## 10. 分期钉死

**W9 必有** 01…05 · 06 不做（phoneme）· 07 可后  
**Spike：** 无  
**阻塞 Wave9 批准：是**  
**父表：** `CAP-LEXICON-CORE-06` 升格为本专题。  
**冲突默认：** duplicate = 跳过记 fail（B2 已钉）。

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · CSV 冲突=跳过记 fail · 专题状态 **已完成**
