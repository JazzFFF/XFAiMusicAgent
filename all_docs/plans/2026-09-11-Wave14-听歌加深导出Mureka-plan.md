# XFAiMusicAgent · Wave14 实现计划（听歌加深 + 导出音质 + Mureka S2）

**Goal:** 交付已批 §5.L：Seek/随机/Media加深/迷你条 · flac/多码率 · Mureka S2（S2）；S3-Auto 收口。  
**Architecture:** PlayerEngine 加深 · Mini/NowPlaying · codecs/export/convert · Mureka adapter（Spike）。  
**Tech Stack:** React+TS · FastAPI · ffmpeg · Worker/model-adapter · Tauri（Media 加深可挂壳）  
**引用需求:** §5.L  
**引用设计:** `all_docs/design/2026-09-11-Wave14-听歌加深导出Mureka-技术设计.md`（已批）  
**引用视觉:** `all_docs/design/XFAiMusicAgent-wave14-v1/mocks/` + 视觉专章（已批）  
**范围来源:** 用户 2026-09-11 双批准设计；计划待确认  
**状态:** **已收口 PASS**（2026-09-11 · A+C PASS · D PARTIAL）  
**Pl-Test:** **S3-Auto**  
**Pl-Exec:** **E1**  
**CASE:** `all_docs/qa/cases/2026-09-11-Wave14-听歌加深导出Mureka-PASS.md`

---

## 0. 纳入 / 不纳入

| 纳入 | 不纳入 |
|------|--------|
| SEEK · SHUFFLE · MEDIA-DEEP · MINI | 托盘全功能迷你 · EQ |
| EXPORT-FLAC · CONVERT-FLAC · BITRATE | 假后缀 · 视频导出 |
| MUREKA-S2：门禁+Spike；LIVE 可 PARTIAL（S2） | stub LIVE · MusicGen 换皮 |
| S3-Auto 契约+UI | 爬取 · 公开社区 · 酷狗 IP |

---

## 1. 里程碑（建议 E1）

| M | 名称 | 完成定义 | CAP |
|---|------|----------|-----|
| W14-M0 | 计划确认 | 用户确认句 | — |
| W14-M1 | Seek + 迷你条进度 | 迷你/正在播放真 seek · 无 duration 禁用 | SEEK · MINI |
| W14-M2 | 随机 + 模式 UI | shuffle 引擎 · 三态指示 · next 行为 | SHUFFLE · MINI |
| W14-M3 | Media Session 加深 | metadata/artwork · seekto 能则接 | MEDIA-DEEP |
| W14-M4 | Spike flac + codecs | 探测 flac；NO-GO 诚实码 | EXPORT/CONVERT-FLAC |
| W14-M5 | flac 导出/转换 + 多码率 | 真文件或 UNAVAILABLE；≥2 档 mp3 | FLAC · BITRATE |
| W14-M6 | Mureka Spike + 门禁 | DISABLED 契约；GO 则 LIVE 路径 | MUREKA-S2 |
| W14-M7 | 视觉 1:1 + S3-Auto CASE | 对齐 mocks · A+C PASS · D PARTIAL|PASS | 全包 |

---

## 2. 需求覆盖矩阵（§5.L）

| CAP | 里程碑 | 验收要点 |
|-----|--------|---------|
| SEEK | M1 | currentTime≈目标；禁假进度 |
| SHUFFLE | M2 | 开/关可区分；空队列诚实 |
| MEDIA-DEEP | M3 | 元数据随切曲；seekto N/A 不宣称 |
| MINI | M1–M2 | 进度+模式+播控同源 |
| EXPORT-FLAC | M4–M5 | 真 flac 或 EXPORT_FLAC_UNAVAILABLE |
| CONVERT-FLAC | M5 | 原件保留；不可用诚实 |
| BITRATE | M5 | ≥2 档可区分；禁文案造假 |
| MUREKA-S2 | M6 | 无钥禁成功；S2 允许 PARTIAL |

---

## 3. 测试计划（Pl-Test=S3-Auto）

| 脚本/证据 | 覆盖 |
|-----------|------|
| `wave14_player_seek_shuffle_contract.py`（拟） | seek · shuffle |
| `wave14_export_flac_bitrate_contract.py`（拟） | codecs · flac · bitrate |
| `wave14_mureka_s2_contract.py`（拟） | DISABLED /（有钥）LIVE |
| `ui_func_chain_wave14.py`（拟） | 迷你条 · 导出面板 · Mureka 门禁 |

禁令：假 Seek · 假 flac · 假码率 · stub Mureka 标 PASS。

---

## 4. Pl-Exec

| 选项 | 含义 |
|------|------|
| **E1** ★ | 连做 M1→M7 |
| E2 | 先 A（M1–M3），再 C（M4–M5），再 D（M6） |
| E3 | 仅 A，C/D 另开确认 |

请确认：

```text
确认 Wave14 计划 · Pl-Test=S3-Auto · Pl-Exec=E1
```
