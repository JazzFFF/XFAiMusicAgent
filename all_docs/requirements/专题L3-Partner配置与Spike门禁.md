# 专题 L3：Partner 配置与 Spike 门禁（CAP-PARTNER-CFG）

> 日期：2026-09-09 | 分期：**Wave8 必有** · Spike `S-LIB-01`（搜歌）+ 共用门禁供 `S-LYRIC-SEARCH-01`  
> 对标：正版开放平台账号/探针（非酷狗壳）  
> 关联：TR-LEGAL · TR-PARTNER-SEARCH · TR-PARTNER-INGEST · TR-LYRIC-PARTNER  
> **Wave8：** 是 · **阻塞本波批准：是**  
> **定位：** 决定「全网搜」能否从 DISABLED 变为可用的**配置与探针平面**；**不是**搜结果 UI、不是试听入库、不是自有曲库 CRUD。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · Partner 配置门禁** | 工作区级 partner 运行时：Key/endpoint、健康探针、GO/NO-GO、能力开关（搜歌/搜词） |
| **≠ 易混 A · 全网搜歌 UI** | 查询与结果列表 — TR-PARTNER-SEARCH |
| **≠ 易混 B · 模型页 LLM 运行时** | nvidia.nim / cloud 文本模型 — TR-RUNTIME / 模型页 |
| **≠ 易混 C · 未授权爬虫 Cookie** | 爬站会话 — **不做 / LEGAL 禁止** |

> **四分钉死：** 配置门禁 ≠ 搜歌 UI ≠ LLM 运行时 ≠ 爬虫。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PARTNER-CFG | Partner 配置总帽 | **W8 必有** |
| CAP-PARTNER-CFG-01 | 工作区保存 partner 配置（api_key 脱敏、provider_id、endpoint） | **W8 必有** |
| CAP-PARTNER-CFG-02 | 健康探针：鉴权 + 最小 search 调用 | **W8 必有** |
| CAP-PARTNER-CFG-03 | 能力开关：`lib_search` / `lyric_search` 可独立 DISABLED | **W8 必有** |
| CAP-PARTNER-CFG-04 | GO 后 UI 解禁；NO-GO → 稳定错误码 | **W8 必有** |
| CAP-PARTNER-CFG-05 | 多供应商市场选购 UI | **远**（CAP-GEN-09 同源可后） |
| CAP-PARTNER-CFG-06 | 把第三方爬虫包装成 partner | **不做** |

---

## 3. 范围裁决与 Spike

| 做 | 不做（本期） |
|----|----------------|
| 至少 1 个可插拔 provider 适配器契约 | 强制签约某一家商业合同（可用试用 Key） |
| 探针失败诚实失败 | 探针失败仍显示「已连通」假绿 |
| Viewer 只读配置；Editor+ 可写 | Viewer 改 Key |

### Spike `S-LIB-01`（本专题收口 GO/NO-GO）

| 项 | 验收 |
|----|------|
| S1 | 选定 ≥1 家可试用/可 mock 契约的正版 API（文档+账号或官方 sandbox） |
| S2 | 探针：鉴权成功 + 搜索 1 次返回结构化结果（非空壳假列表冒充 GO） |
| S3 | 配额/鉴权失败码可观测（如 `PARTNER_QUOTA` / `PARTNER_AUTH`） |
| S4 | NO-GO → `PARTNER_LIB_DISABLED`（及搜词侧 `PARTNER_LYRIC_DISABLED`）；**不**回退为爬虫 |

> 调试仅允许 `XF_PARTNER_ALLOW_STUB=1` 返回明确 `source=stub`；**默认禁止** stub 冒充 GO。

---

## 4–5. 入口与数据

| REQ | 验收 |
|-----|------|
| REQ-PCFG-01 | 「模型」或「设置/Partner」可保存 partner 配置；Key 回显脱敏 |
| REQ-PCFG-02 | `PUT/GET` 工作区 partner 配置；测通接口返回 ok/latency 或错误码 |
| REQ-PCFG-03 | `GET` 能力开关：`{ lib_search: enabled\|disabled, lyric_search: …, provider_id }` |

```text
PartnerConfig {
  provider_id, endpoint?, api_key(masked),
  capabilities: { lib_search, lyric_search },
  healthy: bool, last_probe_at?, last_error_code?
}
```

---

## 6–8. 交互与错误

| REQ | 验收 |
|-----|------|
| REQ-PCFG-04 | 未配置/未测通：全网搜歌/搜词入口 disabled + LEGAL 文案 |
| REQ-PCFG-05 | 测通成功后入口可点；失败不改写既有自有库数据 |

| 码 | 含义 |
|----|------|
| `PARTNER_LIB_DISABLED` | 搜歌未启用 |
| `PARTNER_LYRIC_DISABLED` | 搜词未启用 |
| `PARTNER_AUTH` | 鉴权失败 |
| `PARTNER_QUOTA` | 配额/限流 |
| `PARTNER_PROBE_FAILED` | 探针失败 |

---

## 11. 必测场景（SC）

| ID | 场景 | 期望 | 证据 |
|----|------|------|------|
| SC-PCFG-01 | 无配置打开曲库全网搜 | disabled + PARTNER_LIB_DISABLED 文案 | UI |
| SC-PCFG-02 | 保存非法 Key 并测通 | 失败码可见；healthy=false | API |
| SC-PCFG-03 | Spike GO 后开关 | lib_search enabled | API |
| SC-PCFG-04 | Viewer 写配置 | 403 | API |
| SC-PCFG-05 | 默认无 stub GO | 未设 ALLOW_STUB 时不得 healthy=true 靠假数据 | 契约 |

---

## 12. 技术实现标准（00-v）

| 项 | 要求 |
|----|------|
| 真实现 | 真实 HTTP 探针或官方 sandbox；禁固定「ok」无请求 |
| 禁止 | 爬虫适配器；用 LLM 编造搜歌结果当 partner |
| 模块 | `services/partner/*` · Runtime/Settings 扩展 · 模型/设置 UI |
| 契约 | partner config GET/PUT · probe · capabilities |

---

## 13. 验收业务链（00-v）

**链：** Editor 填配置 → 探针 → capabilities 更新 → SEARCH/INGEST/LYRIC-PARTNER 读开关  

**跨专题：** 被 SEARCH / INGEST / LYRIC-PARTNER 依赖；对齐 TR-LEGAL  

### 零人工钩子

| 草案 ID | 覆盖 | 禁令 |
|---------|------|------|
| auto.partner.cfg.disabled | SC-01/05 | 禁仅 toast |
| auto.partner.cfg.probe | SC-02/03 | 禁假 healthy |

---

## 14. 分期钉死

**W8 必有** · 05 远 · 06 不做  
**阻塞 Wave8 批准：是** · **不**阻塞已出门 Wave4 自有库
