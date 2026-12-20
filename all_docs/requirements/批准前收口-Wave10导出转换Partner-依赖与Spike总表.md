# Wave10 · 依赖 / Spike 总表（批准前收口 #2）

> 日期：2026-09-09

## 跨专题依赖顺序（实现）

```text
S-EXPORT-MP3-01 / S-CONVERT-01（共用 ffmpeg 探测）
        │
        ├─► TR-EXPORT-MP3（导出链路转码）
        └─► TR-CONVERT（库内/资产 wav↔mp3）

W8 Partner 壳
        │
        └─► TR-PARTNER-LIVE（真 adapter + Key）
                 │
                 └─► TR-PARTNER-DRM（授权离线；无 API→UNSUPPORTED）

W7 APPLY 追加
        │
        └─► TR-LEXICON-REPLACE（显式替换 CTA；追加回归）
```

## Spike 总表

| ID | 专题 | NO-GO / 诚实态 | 阻塞本轮 |
|----|------|----------------|----------|
| S-EXPORT-MP3-01 | EXPORT-MP3 | `EXPORT_MP3_UNAVAILABLE` | **是** |
| S-CONVERT-01 | CONVERT | `CONVERT_UNAVAILABLE` | **是** |
| S-LIB-01 / S-LYRIC-SEARCH-01 | LIVE | DISABLED 无 Key；GO 凭据门禁 | **是** |
| S-DRM-01 | DRM | `DRM_UNSUPPORTED` 可出门（已钉） | **是**（诚实态） |

REPLACE：**无 Spike**。

## 错误码族（摘要）

`EXPORT_MP3_*` · `CONVERT_*` · `PARTNER_*` · `DRM_*` · `PROJECT_REQUIRED`
