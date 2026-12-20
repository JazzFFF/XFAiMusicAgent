# 听歌线 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-08

## 跨专题依赖顺序（实现）

```text
TR-LEGAL ──→ TR-LIB ──→ TR-PLAYER
                │            ↑
                └─→ TR-OFFLINE-PLAY ─┘
既有 TR-GEN / AudioAsset ──→ LIB（生成入库）
既有 CAP-AUDIO-08 ── 并行，≠ OFFLINE-PLAY
```

| 上游 | 下游 | 契约 |
|------|------|------|
| LEGAL | LIB | source 白名单；导入确认 |
| LIB | PLAYER | Track ready + media URI |
| LIB | OFFLINE-PLAY | 仅合规 Track 可缓存 |
| OFFLINE-PLAY | PLAYER | 离线 URI / 缺缓存错误码 |
| GEN/AudioAsset | LIB | 一键入库 |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞本轮听歌批准 |
|----|------|-------|------------------|
| S-LIB-01 | TR-LIB partner | `PARTNER_LIB_DISABLED` | **否**（自有库可出门） |
| （无） | LEGAL/PLAYER/OFFLINE | — | — |

## 错误码族（摘要）

`LEGAL_*` · `OFFLINE_TRACK_MISSING` · `OFFLINE_QUOTA_EXCEEDED` ·（播放沿用 AUDIO/媒体错误）
