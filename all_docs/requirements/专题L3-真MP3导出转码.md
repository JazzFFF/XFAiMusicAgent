# 专题 L3：真 MP3 导出转码（CAP-EXPORT-MP3）

> 日期：2026-09-09 | 分期：**W10 必有**  
> 对标：导出包可选真 MP3 master（非 WAV 改后缀）  
> 关联：升格 `CAP-EXPORT-08` · 父专题 `专题L3-生产级DAW导出.md`  
> **Wave10：** 是 · **阻塞本波批准修订：是**  
> **定位：** 用户选择 MP3 时，导出 zip 内 master（及可选 stems）为 **真 MPEG Layer III 字节**；**不是** 新生成曲、不是 CONVERT 通用工具、不是假 .mp3。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · 真 MP3 转码** | WAV/PCM 资产 → 真 MP3 写入导出包；设置「仅 wav」则不写假 mp3 |
| **≠ 易混 A · W1 导出壳** | 已出门 zip/manifest — **TR-EXPORT** |
| **≠ 易混 B · TR-CONVERT** | 库内/工程素材任意格式互转工具 — 另专题 |
| **≠ 易混 C · 听歌缓存** | Track 离线缓存 — TR-OFFLINE / DRM |

> **四分钉死：** 导出 MP3 ≠ 导出壳 ≠ CONVERT ≠ 听歌缓存。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-EXPORT-MP3 | 真 MP3 总帽（=升格 EXPORT-08） | **W10 必有** |
| CAP-EXPORT-MP3-01 | 设置/导出选项含「master=mp3」 | **W10 必有** |
| CAP-EXPORT-MP3-02 | 选 mp3 时 zip 内文件为可解码 MP3（非 WAV 换扩展名） | **W10 必有** |
| CAP-EXPORT-MP3-03 | 转码失败 → 诚实错误码；**不**产出假成功 zip | **W10 必有** |
| CAP-EXPORT-MP3-04 | 「仅 wav」路径不写 .mp3 | **W10 必有** |
| CAP-EXPORT-MP3-05 | stems 可选同策略或诚实 missing（文档钉死） | **W10 必有** |
| CAP-EXPORT-MP3-06 | 多码率 UI 市场 / VBR 专家面板 | **远/可后** |

---

## 3. 范围与 Spike

| 做 | 不做 |
|----|------|
| 导出链路真转码（本机 ffmpeg/lame 或等价） | 云端转码 SaaS 必绑 |
| 契约验 magic/帧头或 mutagen 可解析 | `.mp3` 内藏 WAV |

### Spike `S-EXPORT-MP3-01`

| 项 | 验收 |
|----|------|
| S1 | 选定引擎：A 系统 ffmpeg · B 嵌入式 lame · C 其它（须文档） |
| S2 | 有 master WAV → 导出 mp3 可被标准解码器打开 |
| S3 | 无编码器 → `EXPORT_MP3_UNAVAILABLE`；禁假绿 |
| S4 | NO-GO → 不得标 MP3-02 完成；阻塞本波出门 |

**推荐默认：** A（ffmpeg，路径可配置）。

---

## 4. 错误码

`EXPORT_MP3_UNAVAILABLE` · `EXPORT_MP3_FAILED` · `ASSET_MISSING`

---

## 5. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-MP3-01 | 选 mp3 导出 | zip 内 master 为真 MP3 |
| SC-MP3-02 | 仅 wav | 无假 .mp3 |
| SC-MP3-03 | 无编码器 | UNAVAILABLE 诚实 |
| SC-MP3-04 | 转码失败 | 无「成功」残包 |

---

## 6. 技术实现标准（00-v）

- **PRODUCT：** 真转码或诚实不可用。  
- **禁止：** 改后缀；静默 WAV。  
- **模块：** export 打包器 · 设置格式 · 契约验文件头。  

---

## 7. 验收业务链

`UI：导出选 mp3 → POST export → zip → 解压 master 可解码为 MP3`

| 草案 ID | 禁令 |
|---------|------|
| auto.export.mp3_real | 禁仅检查扩展名 |
| auto.export.mp3_neg | 禁无编码器假绿 |

---

## 8. 分期钉死

**W10 必有** 01…05 · 06 远/可后  
**Spike：** `S-EXPORT-MP3-01`（推荐 A）  
**阻塞 Wave10 批准：是**

**B2（2026-09-09）：** 同意当前 · 零人工=是★ · 阻塞=是 · Spike=A ffmpeg · 专题状态 **已完成**
