# Wave9 乐理交互+词库加深 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
W6 已出门 FormDocument / harmony midi_json / melody midi_json
        │
        ├─► TR-FORM-EDIT（拖改段长 → PUT Form → Studio）
        ├─► TR-HARMONY-PAD（读 chords → S-PAD-01 合成试听；不破坏资产）
        └─► TR-MELODY-ROLL（卷帘 → PUT melody midi_json）

W7 已出门 LexiconEntry CRUD
        │
        └─► TR-LEXICON-CSV（import → 批量写入 + 报告）
```

| 上游 | 下游 | 契约 |
|------|------|------|
| CAP-FORM-03 | FORM-EDIT | 已有 FormDocument 可编辑 |
| CAP-HARMONY-03 / 预览 chords | HARMONY-PAD | 可解析 chords[] |
| CAP-MELODY-03 | MELODY-ROLL | 已有 notes[] |
| CAP-LEXICON-CORE | LEXICON-CSV | 同 LexiconEntry 模型；冲突=跳过记 fail |
| S-MIDI-01=B | ROLL（及既有） | JSON + 可导出 .mid |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮批准 |
|----|------|-------|--------------|
| S-PAD-01 | TR-HARMONY-PAD | `PAD_UNAVAILABLE` | **是**（无真可听且无诚实态 → 不得标 PAD-02 完成） |

其余三专题：**无 Spike**。

## 错误码族（摘要）

`FORM_NOT_FOUND` · `FORM_INVALID` · `LOCK_REQUIRED` · `PAD_UNAVAILABLE` · `HARMONY_EMPTY` · `MELODY_NOT_FOUND` · `MELODY_INVALID` · `MIDI_WRITE_FAILED` · `LEXICON_FORBIDDEN` · `CSV_INVALID` · `CSV_TOO_LARGE` · `CSV_DUPLICATE`
