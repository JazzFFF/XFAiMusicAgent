# 专题 L3：Mureka S2 生成（CAP-GEN-MUREKA-S2）

> 日期：2026-09-11 | 分期：**W14 必有（Spike 先）** · **S2：LIVE 可 PARTIAL**  
> 关联：Wave2/3 MusicGen · model-adapter · 长期 deferred  
> **阻塞批准：是**（门禁+契约必须；无凭据时 PARTIAL 不挡 A+C PASS）  
> **定位：** 真 Mureka S2 API/适配器生成并可入库。**不是** MusicGen 换皮、不是 stub 假进度。

## 1. 四分

| 术语 | 含义 |
|------|------|
| **本能力 · MUREKA-S2** | 供应商 S2 真调用 |
| **≠ 本地 MusicGen** | 已有 CAP-GEN-10 |
| **≠ Demo stub** | 禁止标 LIVE |
| **≠ 未授权爬曲** | LEGAL |

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-GEN-MUREKA-S2 | S2 总帽 | **W14 必有** |
| CAP-GEN-MUREKA-S2-01 | 凭据/配置门禁（无钥不可「成功」） | **必有** |
| CAP-GEN-MUREKA-S2-02 | 创建任务 · 轮询/回调 · 诚实态 | **必有** |
| CAP-GEN-MUREKA-S2-03 | 成功成片入库听歌线 | **必有（有钥时）** |
| CAP-GEN-MUREKA-S2-04 | 错误码人话 + 技术码 | **必有** |
| CAP-GEN-MUREKA-S2-05 | Spike NO-GO / 无钥 → `MUREKA_S2_DISABLED` 等 | **必有** |

## 3. Spike `S-MUREKA-S2-01`

| 项 | 验收 |
|----|------|
| S1 | 用有效凭据打通一次最小生成或官方沙箱 |
| S2 | 契约：禁用/失败码稳定 |
| S3 | GO → PRODUCT LIVE；NO-GO → DISABLED 出门，**S2 允许 PARTIAL** |
| S4 | 禁 stub 标 PASS |

## 4. SC

| ID | 期望 |
|----|------|
| SC-MS2-01 | 无凭据：不可提交成功 |
| SC-MS2-02 | 有凭据+GO：任务终态+可播（或供应商限流诚实） |
| SC-MS2-03 | Worker/adapter 路径可测 |

**零人工：** 是★（无钥路径必自动；有钥路径能跑则跑，否则 PARTIAL 证据）

## 5. S2 收口规则

- A+C CASE 全绿可标 Wave14 **A+C PASS**  
- D 仅门禁+DISABLED 契约 → **D PARTIAL** 允许同波记录  
- 有钥 LIVE 全绿 → D 升 PASS
