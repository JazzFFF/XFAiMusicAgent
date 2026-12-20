# XFAiMusicAgent · Wave10 实现计划（导出/转换/Partner LIVE/DRM/REPLACE）

**Goal:** 交付已批 Wave10：真 MP3 导出 · wav↔mp3 转换 · Partner 真 API · DRM/UNSUPPORTED · 词库显式替换；S3-Auto 收口。  
**Architecture:** Export/Library/Lexicon/Models → api/* → FastAPI + 共用 ffmpeg 探测 + partner LIVE adapter。  
**Tech Stack:** 既有 React+TS · FastAPI · SQLite  
**引用需求:** §5.H  
**引用设计:** `all_docs/design/2026-09-09-Wave10-导出转换Partner-技术设计.md`（已批）  
**引用视觉:** `all_docs/design/XFAiMusicAgent-wave10-v1/mocks/`（已批）  
**范围来源:** 用户 2026-09-09 双批准设计；计划已确认  
**状态:** **已收口 PASS**（2026-09-09 E1 · S3-Auto）  
**Pl-Test:** **S3-Auto**  
**Pl-Exec:** **E1**

---

## 0. 纳入 / 不纳入

| 纳入 | 不纳入 |
|------|--------|
| EXPORT-MP3 真转码 | flac / 多码率专家面板 |
| CONVERT wav↔mp3 | 视频 / stem AI |
| PARTNER-LIVE | stub 当 LIVE；多供应商市场 |
| PARTNER-DRM（含 UNSUPPORTED） | 破解 / 防录屏 |
| LEXICON-REPLACE | 云剪贴板 |
| S3-Auto 契约+UI | Mureka S2 |

---

## 1. 里程碑（建议 E1）

| M | 名称 | 完成定义 |
|---|------|----------|
| W10-M0 | 计划确认 | 用户确认句 |
| W10-M1 | codecs 探测 + EXPORT-MP3 | 真头/UNAVAILABLE |
| W10-M2 | CONVERT API/UI | wav↔mp3 · Viewer403 |
| W10-M3 | LEXICON-REPLACE | 替换全等 · 追加回归 |
| W10-M4 | PARTNER-LIVE | DISABLED 回归 ·（有 Key）GO 非 stub |
| W10-M5 | PARTNER-DRM | UNSUPPORTED/缓存/过期态 |
| W10-M6 | S3-Auto CASE | 契约+UI PASS |

---

## 2. Pl-Exec

| 选项 | 含义 |
|------|------|
| **E1** ★ | 连做 M1→M6 |
| E2 | 先 M1–M3（本地编解码+替换），再 M4–M5（Partner） |
| E3 | 仅 M1，停门再开 |

## 3. 确认记录

- **2026-09-09** 用户确认：`确认 Wave10 计划 · Pl-Test=S3-Auto · Pl-Exec=E1` → W10-M0 完成；按 E1 连做 M1→M6。
- **2026-09-09** E1 收口：**PASS** · CASE `all_docs/qa/cases/2026-09-09-Wave10-导出转换Partner-PASS.md`（契约 32/32 · UI 7/7）
