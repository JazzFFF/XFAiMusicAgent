# 专题 L3：flac 转换（CAP-CONVERT-FLAC）

> 日期：2026-09-11 | 分期：**W14 必有**  
> 关联：Wave10 CONVERT wav↔mp3  
> **阻塞批准：是**  
> **定位：** 库内/资产 flac↔wav（及与 mp3 路径共存）；原件保留。**不是**导出下载、不是删源。

## 1. 四分

| 术语 | 含义 |
|------|------|
| **本能力 · CONVERT-FLAC** | 格式转换新曲入库 |
| **≠ EXPORT-FLAC** | 导出流水线 |
| **≠ 仅改扩展名** | 禁止 |
| **≠ stem 分轨** | 不做 |

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-CONVERT-FLAC | flac 转换总帽 | **W14 必有** |
| CAP-CONVERT-FLAC-01 | flac→wav | **必有** |
| CAP-CONVERT-FLAC-02 | wav→flac（有编码时） | **必有** |
| CAP-CONVERT-FLAC-03 | 原件保留 · Viewer 403 | **必有** |
| CAP-CONVERT-FLAC-04 | 不可用 → `CONVERT_UNAVAILABLE` | **必有** |

## 3. Spike

与 `S-EXPORT-FLAC-01` / 既有 codecs 探测共用。

## 4. SC

| ID | 期望 |
|----|------|
| SC-CFLAC-01 | flac→wav 新曲可播 |
| SC-CFLAC-02 | 原件仍在 |
| SC-CFLAC-03 | 无能力诚实失败 |

**零人工：** 是★
