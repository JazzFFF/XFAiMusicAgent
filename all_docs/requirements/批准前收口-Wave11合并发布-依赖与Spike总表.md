# Wave11 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-10

## 执行顺序（S3 同波实现建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-VARIANT-MERGE | 既有 variants/merge API · VersionsPage · AudioAsset/role · CAP-AB 回归 |
| 2 | TR-RELEASE-OPS | about · smoke · AGENTS 端口约定；可与 1 并行 |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| — | 两专题 | **无 Spike** |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| MERGE_PICKS_EMPTY / MERGE_SOURCE_MISSING | 未指定来源 |
| MERGE_SOURCE_NOT_READY | 源侧未就绪 → 整次失败 |
| MERGE_FORBIDDEN | Viewer / 无锁 |
| （冒烟）非 0 | API 不可达等 |

## 跨专题

| 关系 | 说明 |
|------|------|
| MERGE ↔ AB | 合并后 A/B 试听须回归 |
| RELEASE ↔ 各波 CASE | 冒烟≠替代 Wave CASE；checklist 指向已知 deferred |
