# CASE · 真 MusicGen UI 全链路（CAP-GEN-10 PRODUCT）

> 2026-09-08 · 补跑「Web 生成 → 制作台可听」

## 结果

**7/7 PASS** · `apps/api/scripts/ui_func_chain_musicgen_real.py`  
证据：`all_docs/qa/evidence/2026-09-08-musicgen-real-ui/`

| # | 步骤 | 结果 |
|---|------|------|
| 1 | MusicGen health `mode=musicgen` | PASS |
| 2 | 登录 | PASS |
| 3 | 建工程进制作台 | PASS |
| 4 | 模型页 local 测通 | PASS |
| 5 | 生成 Job · `source=musicgen_local` · succeeded | PASS |
| 6 | 制作台 ready + stream + 播放可用 | PASS |
| 7 | CAP-GEN-10 PRODUCT UI | PASS |

## 结论

真本地 MusicGen：**API + UI 均已出门**（非 fixture）。
