# CASE · Wave3 收口 PARTIAL

> 2026-09-08 · 用户选「2 跳过 S2」· CHG：`all_docs/changes/2026-09-08-Wave3收口-跳过S2.md`

## 总判

**PARTIAL** — 出门项 PASS；云端 Mureka S2 明确延期。

| 里程碑 | 结果 | 证据 |
|--------|------|------|
| W3-M1 Worker | **PASS** | `worker_claim_contract.py` 7/7 |
| W3-M2 Mureka S2 | **SKIP / deferred** | 用户确认跳过；无 Key PRODUCT |
| W3-M3 CAP-REGEN-09 | **PASS** | 契约 4/4 · UI 8/8（local） |
| W3-M4 验证收口 | **PARTIAL** | 本 CASE |

## 不做声称

- 不声称 cloud / `source=mureka` PRODUCT 已通
- 本地 MusicGen ≠ S2 验收

## 再开条件

`apps/api/.env` 配置 `MUREKA_API_KEY` 后新开「Mureka S2」波次。
