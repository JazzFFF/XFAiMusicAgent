# 正版全网搜 · Wave8 冻结与零人工汇总（批准前收口 #3）

> 日期：2026-09-09  
> 状态：**收口完成 · 已批准纳入主需求 §5.F（2026-09-09）**

## Wave8（正版全网搜 P0 · 阻塞本轮修订）

| 专题 | W8 必有要点 | 明确不进 W8 |
|------|-------------|-------------|
| TR-PARTNER-CFG | Key/探针/capabilities；默认禁 stub GO | 多供应商市场 UI |
| TR-PARTNER-SEARCH | 全网搜歌 + 分页 + DISABLED 诚实态 | 热榜/推荐首页；爬虫 |
| TR-PARTNER-INGEST | 试听 + 入库 `partner:<id>` · 幂等 | DRM 离线（可后） |
| TR-LYRIC-PARTNER | 全网搜词；导入=草稿不静默覆盖 | 以词搜曲远；爬词不做 |

## 不阻塞本轮（未点名）

导出加深 · TR-CONVERT · Mureka S2 · 酷狗皮肤 · 歌单社交同步

## B2.5 零人工 WHAT 汇总

| 专题 | B2.5 |
|------|------|
| TR-PARTNER-CFG | **是★** |
| TR-PARTNER-SEARCH | **是★** |
| TR-PARTNER-INGEST | **是★** |
| TR-LYRIC-PARTNER | **是★** |

→ 设计/计划：**D-Test / Pl-Test 建议 S3-Auto**；禁仅 toast / 假 partner 冒绿。

## 冻结声明

- 未经新的 `专题审:` / TR0，**不得**把「不进 W8」默升必有。  
- stub 仅 `XF_PARTNER_ALLOW_STUB=1` 且须标 stub；默认关。  
- 搜词导入=**草稿**（已钉）。  
- Wave4/5 CASE **不**因本波重开；本波升格 partner 能力。

## 批准记录

- **2026-09-09** 用户「批准需求修订 · 正版全网搜」→ Wave8 冻结表纳入主需求（§5.F）。
