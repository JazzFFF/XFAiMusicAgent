# Wave17 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-11

## 依赖顺序

```text
W15 PIPE + W16 Studio（已收口）
        ↓
FULL-DUR（满长证据 / 默认 240）
        ↔
PIPE-STUDIO（向导开关 → payload）
        ↓
VOCAL-LIVE（有钥支路；无钥 PARTIAL）
```

| 依赖 | 说明 |
|------|------|
| MusicGen local | 多段音频 |
| ffmpeg | STITCH |
| Mureka 钥 | VOCAL LIVE；无钥不阻塞门禁契约 |
| CreatePipeline / CreatePage | 加深挂接，非重写栈 |

## Spike

| ID | GO | NO-GO / 码 |
|----|-----|------------|
| S-FULL-DUR-01 | 真拼满长或容差内；可播证据 | `STITCH_DURATION_SHORT` · 禁假 loop 成功 |
| S-VOCAL-LIVE-01 | 有钥可播人声/混 | `VOCAL_UNAVAILABLE` / `VOCAL_LIVE_FAILED`；无钥 PARTIAL |
| S-PIPE-STUDIO-01 | 开关↔input_json 对账 | `PIPE_VOCAL_BLOCKED`（人声开无能力） |

## 错误码族

`STITCH_DURATION_SHORT` · `VOCAL_UNAVAILABLE` · `VOCAL_LIVE_FAILED` · `PIPE_VOCAL_BLOCKED` · `PIPE_UNHEALTHY` · `AUDIO_SEGMENT_FAILED`
