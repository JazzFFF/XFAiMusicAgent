# 正版全网搜 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
TR-PARTNER-CFG（配置 · 探针 · capabilities）
        │
        ├─► TR-PARTNER-SEARCH（全网搜歌）─► TR-PARTNER-INGEST（试听 · 入库）
        │                                         │
        │                                         └─► TR-LIB / TR-PLAYER
        │
        └─► TR-LYRIC-PARTNER（全网搜词）─►（可选）草稿 → TR-LYRIC 采纳
```

| 上游 | 下游 | 契约 |
|------|------|------|
| CFG | SEARCH / LYRIC-PARTNER | `lib_search` / `lyric_search` enabled |
| SEARCH | INGEST | `partner_track_id` + preview_available |
| INGEST | LIB/PLAYER | Track `source=partner:<id>` |
| LYRIC-PARTNER | LYRIC | 草稿 sections；不静默覆盖 |
| LEGAL | 全部 | 禁爬虫源 |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮批准 |
|----|------|-------|--------------|
| S-LIB-01 | CFG + SEARCH + INGEST | `PARTNER_LIB_DISABLED` | **是**（无 GO 不得标搜歌/入库 PRODUCT；DISABLED 诚实态须可测） |
| S-LYRIC-SEARCH-01 | LYRIC-PARTNER | `PARTNER_LYRIC_DISABLED` | **是**（本波已并入） |

## 错误码族（摘要）

`PARTNER_LIB_DISABLED` · `PARTNER_LYRIC_DISABLED` · `PARTNER_AUTH` · `PARTNER_QUOTA` · `PARTNER_PROBE_FAILED` · `PARTNER_SEARCH_FAILED` · `PARTNER_PREVIEW_DENIED` · `PARTNER_INGEST_FAILED` · `PARTNER_LYRIC_DENIED` · `QUERY_EMPTY`
