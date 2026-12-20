# 专题 L3：Media Session 加深（CAP-PLAYER-MEDIA-DEEP）

> 日期：2026-09-11 | 分期：**W14 必有**（加深 W13 MEDIAKEY）  
> **阻塞批准：是**  
> **定位：** Session/媒体键补 Seek（平台支持时）与更完整元数据。**不是**页内 Seek 本体（SEEK）、不是随机。

## 1. 四分

| 术语 | 含义 |
|------|------|
| **本能力 · MEDIA-DEEP** | 系统层 seekto / 位置更新 · artwork/标题完整 |
| **≠ W13 播停上下首** | 已交付；本波加深 |
| **≠ 页内 Seek** | CAP-PLAYER-SEEK |
| **≠ 托盘菜单** | 未选 B 包 |

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PLAYER-MEDIA-DEEP | 加深总帽 | **W14 必有** |
| CAP-PLAYER-MEDIA-DEEP-01 | positionState / seekto（支持则真接；不支持诚实降级） | **必有** |
| CAP-PLAYER-MEDIA-DEEP-02 | metadata 标题/艺人/封面（有则显） | **必有** |
| CAP-PLAYER-MEDIA-DEEP-03 | 与壳媒体键一致、互斥制作台不回归 | **必有** |

## 3. Spike

无强制 Spike；平台无 seekto → 文档/UI 不宣称有，SC 标 N/A 允许。

## 4. SC

| ID | 期望 |
|----|------|
| SC-MD-01 | 元数据随切曲更新 |
| SC-MD-02 | 支持 seekto 时系统 Seek ↔ 引擎 |
| SC-MD-03 | W13 播停/上下首回归 PASS |

**零人工：** 是★（Web 可测部分 + 桌面烟）
