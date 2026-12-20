# PRODUCT 升格 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-06

## 跨专题依赖顺序（实现建议）

```text
TR-RUNTIME (S-RT-01) ──┐
                       ├─→ TR-GEN (S-GEN-01) ─→ TR-AUDIO
                       │         │                  ↑
                       │         └─→ TR-REGEN ──────┘
                       │         └─→ TR-EXPORT ←────┘
TR-AUDIO ──────────────┴─→ TR-AB
```

| 上游 | 下游 | 契约 |
|------|------|------|
| RUNTIME | GEN | 可用 runtime 绑定；禁假绿 |
| GEN | AUDIO / REGEN / EXPORT | AudioAsset ready 真文件 |
| AUDIO | AB / REGEN 试听 | 播放引擎 API |
| REGEN | AUDIO 重载 / EXPORT | 写回后资产 |
| AB | （合并 API 既有） | 双变体可闻 |

## Spike 总表

| ID | 专题 | NO-GO | 阻塞修订 |
|----|------|-------|----------|
| S-GEN-01 | TR-GEN | `GEN_PROVIDER_DISABLED` | 是（无真音乐 API 则本包 GEN/REGEN 不可 PRODUCT 出门） |
| S-RT-01 | TR-RUNTIME | `RT_FAKE_HEALTH_FORBIDDEN` | 是（禁止全体假测通）；单通路无账号可「未配置」但不得假绿 |
| （无） | AUDIO/REGEN/AB/EXPORT | — | REGEN 依赖 S-GEN-01 GO |

## 错误码族（摘要）

`AUDIO_*` · `GEN_*` · `REGEN_*` · `AB_*` ·（EXPORT 用 missing/校验）· `RT_*`
