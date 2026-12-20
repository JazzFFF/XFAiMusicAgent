# 乐理线 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
S-THEORY-01（LLM）──→ FORM / HARMONY / MELODY 建议 Job
S-MIDI-01 形态 B（JSON + 可导出 .mid）──→ HARMONY / MELODY 采纳
TR-FORM（FormDocument → Studio sections）
TR-HARMONY（MidiDoc kind=harmony）
TR-MELODY（MidiDoc kind=melody）
工程锁 / Editor+ ──→ 全部采纳
（可后）导出 DAW ── 消费 form/midi 诚实入包
```

| 上游 | 下游 | 契约 |
|------|------|------|
| RUNTIME/LLM | 三建议 Job | `form` / `harmony` / `melody` 可解析结果 |
| FORM 采纳 | Studio 时间轴 | FormDocument.sections |
| HARMONY 采纳 | 资产 GET / 导出 | kind=`harmony` · format=`midi_json`（+ 可导出 mid） |
| MELODY 采纳 | 同上 | kind=`melody` |
| 写失败 | HARMONY/MELODY | 旧资产仍在 |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮乐理批准 |
|----|------|-------|------------------|
| S-THEORY-01 | 三专题共用 LLM | `THEORY_RUNTIME_DISABLED` | **是**（无真 runtime 不得标建议 Job PRODUCT；手改结构化后采纳旁路可测持久化） |
| S-MIDI-01 | HARMONY+MELODY · **形态 B** | `MIDI_WRITE_FAILED` / 空文件 | **是**（须 JSON 持久化 + 可导出 .mid；禁空 mid） |
| （无独立） | FORM | `FORM_INVALID` | 持久化 FormDocument 阻塞出门 |

## 错误码族（摘要）

`PROJECT_REQUIRED` · `OFFLINE_AI_BLOCKED` · `THEORY_RUNTIME_DISABLED` · `FORM_INVALID` · `HARMONY_INVALID` · `MELODY_INVALID` · `MIDI_WRITE_FAILED` · `LOCK_REQUIRED` · `JOB_FAILED`
