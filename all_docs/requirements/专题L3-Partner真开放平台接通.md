# 专题 L3：Partner 真开放平台接通（CAP-PARTNER-LIVE）

> 日期：2026-09-09 | 分期：**W10 必有**  
> 对标：去掉 stub，接通真实正版 partner API  
> 关联：升格 W8 CFG/SEARCH/INGEST/LYRIC 的 **PRODUCT GO 路径** · Spike `S-LIB-01` / `S-LYRIC-SEARCH-01`  
> **Wave10：** 是 · **阻塞本波批准修订：是**  
> **定位：** 在已有 DISABLED 诚实态上，用 **真实 Key+endpoint** 使 probe/search/preview/ingest/搜词 **GO**；**不是** 再造 stub、不是 DRM 离线全集、不是爬虫。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · LIVE** | 真 HTTPS adapter；`source≠stub`；capabilities GO 可测 |
| **≠ 易混 A · W8 stub 测通** | `XF_PARTNER_ALLOW_STUB=1` 仅契约旁路 |
| **≠ 易混 B · DRM 离线** | **TR-PARTNER-DRM** |
| **≠ 易混 C · 未授权爬取** | LEGAL 禁止 |

> **四分钉死：** 真 API ≠ stub ≠ DRM 离线 ≠ 爬虫。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PARTNER-LIVE | 真 API 总帽 | **W10 必有** |
| CAP-PARTNER-LIVE-01 | 文档化至少 1 家真实 provider adapter | **W10 必有** |
| CAP-PARTNER-LIVE-02 | 有合法 Key：probe GO；search/preview/ingest 非 stub | **W10 必有** |
| CAP-PARTNER-LIVE-03 | 默认仍禁 stub 冒充 GO（旗标仅测） | **W10 必有** |
| CAP-PARTNER-LIVE-04 | AUTH/QUOTA/网络失败诚实码 | **W10 必有** |
| CAP-PARTNER-LIVE-05 | 搜词 LIVE 同步（若 provider 支持 lyric_search） | **W10 必有** |
| CAP-PARTNER-LIVE-06 | 多供应商市场选购墙 | **远** |

---

## 3. 范围与 Spike

| 做 | 不做 |
|----|------|
| 真 adapter + 密钥保管（BFF） | 前端存明文 Key |
| CI：无 Key 测 DISABLED；有 Key/沙箱测 GO | 爬虫镜像 |

### Spike 收口（沿用并升级）

| ID | 验收 |
|----|------|
| S-LIB-01 | **GO**：真实或官方 sandbox；响应 `source` ≠ stub（除非旗标） |
| S-LYRIC-SEARCH-01 | 同上（搜词） |
| S4 | 无 Key → 保持 DISABLED 可测出门；**有 Key 环境**方可标 LIVE PRODUCT |

**钉死：** 无真实凭据时，本专题 **不得** 用 stub 标 LIVE 完成；可保留 DISABLED 回归。

---

## 4. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-LIVE-01 | 无 Key | DISABLED 诚实（回归） |
| SC-LIVE-02 | 有 Key（沙箱/真） | probe healthy；search≥0 条或诚实空 |
| SC-LIVE-03 | preview/ingest | Track source=partner:* 非 stub |
| SC-LIVE-04 | 坏 Key | AUTH 诚实 |
| SC-LIVE-05 | stub 旗标关 | 不得假 GO |

---

## 5. 技术实现标准（00-v）

- **PRODUCT：** 真出站；密钥仅服务端。  
- **禁止：** stub 当 LIVE；Key 进 localStorage。  
- **模块：** `services/partner` 真 adapter · 配置页 · 既有 UI Tab。  

---

## 6. 分期钉死

**W10 必有** 01…05 · 06 远  
**阻塞 Wave10 批准：是**（无 Key 时：DISABLED 回归必须 PASS；LIVE GO 项标「凭据门禁」并在冻结表写清）  
**依赖：** 用户/环境提供 provider 凭据（勿贴聊天）。

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · **DISABLED 回归 + GO 凭据门禁** · 专题状态 **已完成**
