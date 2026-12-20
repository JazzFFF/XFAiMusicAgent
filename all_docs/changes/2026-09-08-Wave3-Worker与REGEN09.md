# 变更：Wave3 Worker 出门 + CAP-REGEN-09（S2 挂起）

> 2026-09-08 · 计划已确认 · Pl-Test=S3-Auto · Pl-Exec=E1  
> CASE：`all_docs/qa/cases/2026-09-08-Wave3-REGEN09-另存变体.md`

## Decision Delta

| 项 | 状态 |
|----|------|
| W3-M0 计划确认 | 已确认（用户原话） |
| W3-M1 Worker 真队列 | **PASS** · claim 契约 7/7 |
| W3-M2 Mureka S2 | **阻塞** · 无 `apps/api/.env` / Key |
| W3-M3 CAP-REGEN-09 | **PASS** · 契约 4/4 + UI 8/8（local） |

## 落点

- Worker：`job_queue.py` · `job_runner.py` · `apps/worker/app/main.py` · `JOB_EXECUTOR`
- Regen：`services/regen.py`（`save_as_new_variant`）· `GeneratePage.tsx`（开关 + 成功卡新变体）
- 脚本：`regen_save_as_contract.py` · `ui_func_chain_regen_save_as.py`

## 测试

- S3-Auto：契约 + Playwright UI 链（见 CASE）
- S2：待用户写入 `MUREKA_API_KEY` 后 `spike_mureka_s2.py`
