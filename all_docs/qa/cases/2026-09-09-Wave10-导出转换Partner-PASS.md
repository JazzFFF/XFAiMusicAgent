# CASE · Wave10 导出/转换/Partner LIVE/DRM/REPLACE · PASS

> 日期：2026-09-09  
> Pl-Test=**S3-Auto** · Pl-Exec=**E1**  
> 结果：**PASS**

## 契约

| 脚本 | 结果 |
|------|------|
| `wave10_codecs_contract.py` | **8/8** |
| `wave10_convert_contract.py` | **6/6** |
| `wave10_partner_live_contract.py` | **7/7** |
| `wave10_drm_contract.py` | **8/8** |
| `wave10_replace_contract.py` | **3/3** |
| **合计** | **32/32** |

要点：
- `GET /system/codecs` · 真 MP3 文件头（禁 RIFF 改后缀）
- CONVERT wav↔mp3 · Viewer 403
- Partner：无 endpoint 拒假 GO · LIVE sandbox `source=partner:*` ≠ stub · 坏 Key=AUTH
- DRM：非 partner / 无能力 → `DRM_UNSUPPORTED`；`sandbox.offline` 可缓存
- REPLACE：mode 枚举 + UI 全等替换 / 追加回归

## UI

| 脚本 | 结果 |
|------|------|
| `ui_func_chain_wave10.py` | **7/7** |

证据：`all_docs/qa/evidence/2026-09-09-wave10-ui/`

## 未纳入（deferred）

flac/多码率 · 多供应商市场 · 爬取 · 防录屏级 DRM · Mureka S2 · phoneme
