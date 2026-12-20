# 专题 L3：Partner DRM 离线授权（CAP-PARTNER-DRM）

> 日期：2026-09-09 | 分期：**W10 必有**  
> 对标：正版曲授权离线可播  
> 关联：升格 `CAP-PARTNER-INGEST-06` / `CAP-OFFLINE-05` · 依赖 LIVE 或至少可授权 preview 资产  
> **Wave10：** 是 · **阻塞本波批准修订：是**  
> **定位：** 对已入库 `partner:*` Track，在授权允许下 **下载/缓存可离线播放的受控副本**；过期/撤销诚实失败；**不是** 破解 DRM、不是自有库无 DRM 缓存（已有 OFFLINE-01…04）、不是爬取。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · DRM 离线** | 授权校验 → 受控缓存 → 离线可播；过期拒绝 |
| **≠ 易混 A · 自有曲离线** | 无 DRM 的 IDB 缓存 — W4 TR-OFFLINE |
| **≠ 易混 B · 试听预览** | 短时 preview URL — INGEST-01 |
| **≠ 易混 C · 破解/去水印** | **不做** |

> **四分钉死：** DRM 离线 ≠ 自有离线 ≠ 试听 ≠ 破解。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PARTNER-DRM | DRM 离线总帽 | **W10 必有** |
| CAP-PARTNER-DRM-01 | 仅 `source=partner:*` 且 provider 声明 offline 能力时可用 | **W10 必有** |
| CAP-PARTNER-DRM-02 | 「下载离线」→ 授权探针；拒绝则 `DRM_DENIED` | **W10 必有** |
| CAP-PARTNER-DRM-03 | 授权通过：本地可播缓存；断网可播至过期 | **W10 必有** |
| CAP-PARTNER-DRM-04 | 过期/撤销：停止播放 + 诚实提示；不可假绿 | **W10 必有** |
| CAP-PARTNER-DRM-05 | 配额/设备上限诚实 | **W10 必有** |
| CAP-PARTNER-DRM-06 | 防录屏/系统级 DRM | **远/不做于本包** |

---

## 3. 范围与 Spike

| 做 | 不做 |
|----|------|
| 按 partner 官方离线 API/许可证模型实现（文档化） | 自研破解 |
| 与 Player 离线路径接线 | 全曲永久无授权镜像 |

### Spike `S-DRM-01`

| 项 | 验收 |
|----|------|
| S1 | provider 离线能力文档化；无能力 → UI 灰态 + `DRM_UNSUPPORTED` |
| S2 | 沙箱/真环境：授权下载后断网可播（或模拟时钟过期） |
| S3 | 过期拒绝可测 |
| S4 | NO-GO（无 provider 离线 API）→ 不得标 DRM-03 完成；可诚实 UNSUPPORTED 出门策略须 B2 钉 |

**推荐：** 若 LIVE provider 暂无离线 API → B2 可选「UNSUPPORTED 诚实态为本波完成定义」或「阻塞至有 API」。

---

## 4. 错误码

`DRM_DENIED` · `DRM_EXPIRED` · `DRM_UNSUPPORTED` · `DRM_QUOTA` · `PARTNER_AUTH`

---

## 5. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-DRM-01 | 支持+授权 | 离线可播证据 |
| SC-DRM-02 | 拒绝 | DENIED |
| SC-DRM-03 | 过期 | EXPIRED 不可播 |
| SC-DRM-04 | 不支持 | UNSUPPORTED 灰态 |
| SC-DRM-05 | 非 partner 曲 | 不走本路径 |

---

## 6. 技术实现标准（00-v）

- **PRODUCT：** 真授权或诚实不支持；禁破解。  
- **模块：** partner offline API · OFFLINE 缓存扩展 · Player。  

---

## 7. 分期钉死

**W10 必有** 01…05 · 06 不做  
**Spike：** `S-DRM-01`  
**阻塞 Wave10 批准：是**  
**依赖：** TR-PARTNER-LIVE（或等价可授权环境）。

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · **UNSUPPORTED 可出门** · 专题状态 **已完成**
