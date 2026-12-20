# Wave14 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-11 · 切分 **S2**

## 执行顺序（同波建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-PLAYER-SEEK | PlayerEngine.seek · MiniPlayer · Now Playing |
| 2 | TR-PLAYER-SHUFFLE | PlayerEngine 队列；可与 1 并行 UI |
| 3 | TR-PLAYER-MINI | 依赖 1–2 指示与 Seek |
| 4 | TR-PLAYER-MEDIA-DEEP | W13 MEDIAKEY；依赖 1 的引擎位置 |
| 5 | TR-EXPORT-BITRATE | W10 EXPORT-MP3 · ffmpeg |
| 6 | TR-EXPORT-FLAC / TR-CONVERT-FLAC | codecs 探测；可与 5 并行 |
| 7 | TR-GEN-MUREKA-S2 | Spike 先；model-adapter · Worker；**不挡 1–6 收口** |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| S-EXPORT-FLAC-01 | EXPORT/CONVERT-FLAC | 探测 flac 编解码；NO-GO → UNAVAILABLE 诚实出门 |
| S-MUREKA-S2-01 | MUREKA-S2 | GO→LIVE PRODUCT；NO-GO/无钥 → DISABLED · **S2 允许 D PARTIAL** |
| — | A 包四专题 | **无 Spike** |
| — | BITRATE | 共用 ffmpeg 探测即可 |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| AUDIO_NOT_READY / 控件禁用 | Seek 不可用 |
| EXPORT_FLAC_UNAVAILABLE / CONVERT_UNAVAILABLE | 无 flac 能力 |
| EXPORT_BITRATE_* / CONVERT_* | 码率/转换失败 |
| MUREKA_S2_DISABLED / 凭据类 | S2 无钥或 NO-GO |

## 跨专题

| 关系 | 说明 |
|------|------|
| MINI ⊃ SEEK/SHUFFLE UI | 迷你条为载体 |
| MEDIA-DEEP ⊃ W13 | 加深非替代 |
| FLAC ↔ BITRATE | 共用 codecs；flac 不走假码率 |
| MUREKA ≠ MusicGen | 禁换皮 |
| S2 | A+C PASS 可先于 D LIVE |
