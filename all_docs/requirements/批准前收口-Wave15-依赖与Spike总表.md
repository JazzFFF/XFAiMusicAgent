# Wave15 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-11

## 执行顺序（同波建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-CREATE-LYRIC | lyrics.generate / 文本 runtime；可与向导并行设计 |
| 2 | TR-CREATE-AUDIO | MusicGen local · CAP-GEN；单段上限诚实 |
| 3 | TR-CREATE-STITCH | ffmpeg/codecs；依赖多段音频产物 |
| 4 | TR-CREATE-PIPE | 编排 1–3；状态机 + UI 向导；最后串 ingest |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| S-CREATE-LYRIC-01 | LYRIC | 有文本 runtime→GO；全无→`LYRICS_RUNTIME_UNAVAILABLE`；可「跳过词」 |
| S-CREATE-STITCH-01 | STITCH | ffmpeg 真拼接 GO；NO-GO→`STITCH_UNAVAILABLE`；短于目标→`STITCH_DURATION_SHORT` |
| — | AUDIO / PIPE | 无独立 Spike（复用 MusicGen 健康与 job 门禁） |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| LYRICS_RUNTIME_UNAVAILABLE | 要词但无文本模型 |
| PIPE_UNHEALTHY / AUDIO_* | MusicGen 未测通或段失败 |
| STITCH_UNAVAILABLE | 无拼接能力 |
| STITCH_DURATION_SHORT | 拼后达不到目标−容差 |
| PIPE_CANCELLED | 用户取消 |

## 跨专题

| 关系 | 说明 |
|------|------|
| PIPE ⊃ LYRIC+AUDIO+STITCH | 编排总帽 |
| STITCH ⊃ AUDIO 多段 | 无段不可拼 |
| 听歌线 | 成功 master 须可播（复用 library/player） |
