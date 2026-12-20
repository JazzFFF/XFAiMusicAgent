# 专题 L3：Partner 试听授权流与入库（CAP-PARTNER-INGEST）

> 日期：2026-09-09 | 分期：**Wave8 必有**（依赖 SEARCH 候选）· Spike `S-LIB-01`  
> 对标：正版试听/授权拉流 + 加入我的音乐  
> 关联：TR-PARTNER-SEARCH · TR-PLAYER · TR-LIB · TR-OFFLINE-PLAY（DRM 离线仍可后）  
> **Wave8：** 是 · **阻塞本波批准：是**  
> **定位：** 对 partner 候选做**合法试听**与可选**入库为 Track**；**不是**搜列表本身、不是制作台分轨、不是 DRM 离线全集。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · 试听与入库** | 获取 partner 授权预览 URL（或短时 token 流）可播；可选写入 Track(`source=partner:<id>`) |
| **≠ 易混 A · 全网搜歌** | 仅元数据列表 — TR-PARTNER-SEARCH |
| **≠ 易混 B · 自有导入** | 用户本地文件 — CAP-LIB-03 |
| **≠ 易混 C · partner DRM 离线包** | 长期离线授权 — **可后**（CAP-OFFLINE-05） |

> **四分钉死：** 试听入库 ≠ 搜歌 ≠ 本地导入 ≠ DRM 离线。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PARTNER-INGEST | 试听+入库总帽 | **W8 必有** |
| CAP-PARTNER-INGEST-01 | 候选「试听」：拿到可播预览（时效内） | **W8 必有** |
| CAP-PARTNER-INGEST-02 | PLAYER 可播 partner 预览（在线） | **W8 必有** |
| CAP-PARTNER-INGEST-03 | 「加入我的音乐」→ Track source=`partner:<provider>` | **W8 必有** |
| CAP-PARTNER-INGEST-04 | 重复加入幂等（同 partner_track_id） | **W8 必有** |
| CAP-PARTNER-INGEST-05 | 预览过期/授权失败诚实错误 | **W8 必有** |
| CAP-PARTNER-INGEST-06 | partner DRM 离线下载 | **可后 → W10 升格** · 见 `专题L3-Partner-DRM离线.md` |
| CAP-PARTNER-INGEST-07 | 缓存未授权整轨永久文件冒充正版 | **不做** |

---

## 3. 范围裁决与 Spike

| 做 | 做 |
|----|----------------|
| 预览流在授权窗口可播 | 把预览 URL 当永久 CDN 无鉴存盘冒充正版库 |
| 入库记录可追溯 provider + partner_track_id | 入库后伪装 source=imported 去掉合规痕迹 |

`S-LIB-01` S2 含「试听 URL 合法可播」——本专题收口播放与入库 SC。

---

## 4–6. 入口与数据

| REQ | 验收 |
|-----|------|
| REQ-PI-01 | 搜索结果行有「试听」「加入我的音乐」（GO 后） |
| REQ-PI-02 | API：预览 `POST/GET …/partner/preview` → `{ url\|stream_path, expires_at }` |
| REQ-PI-03 | API：入库 `POST /library/from-partner` → Track；`source` 前缀 `partner:` |
| REQ-PI-04 | NO-GO 或无 preview_available → 不可假装试听成功 |

```text
Track {
  source: "partner:<provider_id>",
  partner_track_id, title, artist?, duration_ms,
  media: preview_or_authorized_ref
}
```

---

## 7. 错误码

| 码 | 含义 |
|----|------|
| `PARTNER_LIB_DISABLED` | 未启用 |
| `PARTNER_PREVIEW_DENIED` | 无试听权/过期 |
| `PARTNER_INGEST_FAILED` | 入库失败 |
| `PARTNER_AUTH` / `PARTNER_QUOTA` | 上游 |

---

## 8. 必测场景（SC）

| ID | 场景 | 期望 | 证据 |
|----|------|------|------|
| SC-PI-01 | GO + 可预览曲 | 试听可开播或返回合法 url | API/UI |
| SC-PI-02 | 加入我的音乐 | Track 出现且 source 为 partner: | API |
| SC-PI-03 | 重复加入 | 幂等同一 track 或明确已存在 | API |
| SC-PI-04 | 预览过期 | PREVIEW_DENIED，不假成功 | API |
| SC-PI-05 | NO-GO 入库 | DISABLED，不写 Track | API |

---

## 9. 技术实现标准（00-v）

- **真实现：** 预览须可被播放器拉取（或契约层验证 URL/流）；禁只改按钮文案。  
- **禁止：** 下载盗版整轨；stub 成功写入假 mp3 冒充 partner（除非 `XF_PARTNER_ALLOW_STUB` 且标记 stub，**默认关**）。  
- **模块：** library from-partner · player 拉流 · partner adapter preview。  

---

## 10. 验收业务链（00-v）

**链：** SEARCH 选中 → preview → PLAYER 播 →（可选）from-partner → 自有列表可再搜到  

### 零人工钩子

| 草案 ID | 覆盖 | 禁令 |
|---------|------|------|
| auto.partner.ingest | SC-02/03/05 | 禁无 source 断言 |
| auto.partner.preview | SC-01/04 | 禁仅点击无播/无码 |

---

## 11. 分期钉死

**W8 必有**（01–05）· 06 可后 · 07 不做  
**阻塞 Wave8 批准：是**
