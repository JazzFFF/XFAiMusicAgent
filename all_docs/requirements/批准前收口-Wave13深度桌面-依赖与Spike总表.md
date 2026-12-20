# Wave13 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-10

## 执行顺序（S3 同波实现建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-DESKTOP-SHELL | 现有 `apps/web` 构建 · `apps/api` · 端口约定 |
| 2 | TR-DESKTOP-TRAY | 依赖 1（Tauri tray 插件） |
| 3 | TR-PLAYER-MEDIAKEY | 依赖 1；复用 PlayerEngine · playbackBus；升格 W12 可后项 |
| 4 | TR-OFFLINE-DEEP | 依赖 W4 OFFLINE 基线；壳内可用应用数据目录；可与 2–3 部分并行 |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| S-DESKTOP-01 | SHELL | **允许轻量**：空壳加载前端 + API health（实现首 Task 可等价完成） |
| — | 其余三专题 | **无 Spike** |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| DESKTOP_API_UNREACHABLE / START_FAILED | API 不可达 |
| OFFLINE_TRACK_MISSING / QUOTA_EXCEEDED / QUEUE_BLOCKED | 深度离线 |
| （媒体键）空队列 | 无假播成功 |

## 跨专题

| 关系 | 说明 |
|------|------|
| SHELL → 全包 | 无壳则托盘/媒体键深度不成立 |
| MEDIAKEY ↔ 制作台 | 互斥不回归 |
| OFFLINE-DEEP ⊃ W4 | 加深非替代；LEGAL 不变 |
| ≠ PWA / 原生重写 | 本波不做 |
