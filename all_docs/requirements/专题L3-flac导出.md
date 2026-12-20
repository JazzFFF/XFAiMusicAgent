# 专题 L3：flac 导出（CAP-EXPORT-FLAC）

> 日期：2026-09-11 | 分期：**W14 必有**  
> 关联：Wave10 EXPORT-MP3 · codecs 探测  
> **阻塞批准：是**  
> **定位：** 成片/工程可导出 flac 真文件。**不是**改后缀、不是仅 wav 换皮。

## 1. 四分

| 术语 | 含义 |
|------|------|
| **本能力 · EXPORT-FLAC** | 导出流水线产出可播 flac |
| **≠ CONVERT 库内转** | TR-CONVERT-FLAC |
| **≠ 假 .flac** | 禁止 |
| **≠ 多码率 mp3** | TR-EXPORT-BITRATE |

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-EXPORT-FLAC | flac 导出总帽 | **W14 必有** |
| CAP-EXPORT-FLAC-01 | UI 可选 flac | **必有** |
| CAP-EXPORT-FLAC-02 | 无编码器 → `EXPORT_FLAC_UNAVAILABLE` 等诚实码 | **必有** |
| CAP-EXPORT-FLAC-03 | 成功文件可校验为 flac | **必有** |

## 3. Spike `S-EXPORT-FLAC-01`

| 项 | 验收 |
|----|------|
| S1 | 本机 ffmpeg 能 encode flac |
| S2 | NO-GO → 能力门禁关闭，**不**假成功；**仍可批准**（诚实不可用也算出门） |

## 4. SC

| ID | 期望 |
|----|------|
| SC-EFLAC-01 | 有编码器：导出 flac 可读 |
| SC-EFLAC-02 | 无编码器：明确错误，无假文件 |

**零人工：** 是★
