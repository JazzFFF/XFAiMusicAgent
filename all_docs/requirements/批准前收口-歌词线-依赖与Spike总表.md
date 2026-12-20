# 歌词线 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
TR-LYRIC（工坊·持久化词）
    ├──→ TR-LYRIC-FOLLOW（高亮消费词+时间码）
    └──→ TR-LYRIC-SEARCH（检索消费已采纳词）
TR-PLAYER / TR-AUDIO（currentTime / seek）──→ FOLLOW
TR-LIB（Track 关联词，可选）──→ FOLLOW / SEARCH
S-LYRIC-01（LLM runtime）──→ LYRIC PRODUCT 出门
S-LYRIC-SEARCH-01（全网 partner）── 可后，不阻塞
```

| 上游 | 下游 | 契约 |
|------|------|------|
| LYRIC | FOLLOW | sections（可选 start_ms/end_ms） |
| AUDIO/PLAYER | FOLLOW | currentTime；seek |
| LYRIC | SEARCH | 持久化 content_json 可匹配 |
| LIB | SEARCH/FOLLOW | Track↔歌词关联（无则空命中/空态） |
| RUNTIME | LYRIC | generate/rewrite Job |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮歌词批准 |
|----|------|-------|------------------|
| S-LYRIC-01 | TR-LYRIC LLM | `LYRICS_RUNTIME_DISABLED` | **是**（无真 runtime 不得标 PRODUCT 完成） |
| S-LYRIC-SEARCH-01 | TR-LYRIC-SEARCH 全网 | `PARTNER_LYRIC_DISABLED` | **否** |
| （无） | FOLLOW | — | — |

## 错误码族（摘要）

`PROJECT_REQUIRED` · `BRIEF_EMPTY` · `OFFLINE_AI_BLOCKED` · `LYRICS_RUNTIME_DISABLED` · `JOB_FAILED` · `LYRICS_EMPTY` · `LYRICS_NO_TIMELINE` · `QUERY_EMPTY` · `PARTNER_LYRIC_DISABLED`
