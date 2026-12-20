# 词库线 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
TR-LEXICON-CORE（CRUD · 检索 · 离线缓存读）
    ↑ 存入
TR-LEXICON-EXPAND（Job expand · S-LEXICON-01）──→ 可选写入 CORE
TR-LEXICON-APPLY（追加 brief/段/生成参数）──← 选中 CORE 词条
TR-LYRIC / 生成页 ── 消费 APPLY 载荷
```

| 上游 | 下游 | 契约 |
|------|------|------|
| CORE | APPLY | term/body + id |
| EXPAND | CORE | terms[] → POST lexicon |
| APPLY | Lyrics/Generate | session/query 追加文本 |
| RUNTIME | EXPAND | lexicon.expand Job |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮词库批准 |
|----|------|-------|------------------|
| S-LEXICON-01 | EXPAND LLM | `LEXICON_RUNTIME_DISABLED` | **是**（无 runtime 不得标扩写 PRODUCT；手建词条属 CORE） |
| （无） | CORE / APPLY | — | CRUD/插入仍阻塞出门 |

## 错误码族（摘要）

`TERM_EMPTY` · `KIND_INVALID` · `LEXICON_FORBIDDEN` · `LEXICON_NOT_FOUND` · `SEED_EMPTY` · `OFFLINE_AI_BLOCKED` · `OFFLINE_WRITE_BLOCKED` · `LEXICON_RUNTIME_DISABLED` · `PROJECT_REQUIRED` · `SECTION_REQUIRED` · `APPLY_TARGET_MISSING` · `JOB_FAILED`
