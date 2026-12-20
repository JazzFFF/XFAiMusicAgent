# 专题 L3：生产级 DAW 导出（CAP-EXPORT）

> 日期：2026-09-06 | 分期：**W1 必有** · 无 Spike  
> 对标：可导入 Ableton/Logic 等的交付包（文件级，非 DAW 插件）  
> 关联：REQ-015/030；资产源 TR-AUDIO/GEN/REGEN  
> **Wave1：** 是 · **阻塞批准需求修订：是**  
> **定位：** 导出与工程资产一致的可下载包（真 WAV/MIDI/元数据/歌词）；**不是** tone 占位冒充成片、不是播放、不是生成。

---

## 1. 术语四分

| 术语 | 含义 |
|------|------|
| **本能力 · 生产级 DAW 导出** | 打包当前变体：master WAV、可得 stems WAV、合法 MIDI、meta JSON、lyrics.json/.lrc、manifest（诚实 missing） |
| **≠ 易混 A · 生成/重生** | 产出资产（TR-GEN/REGEN） |
| **≠ 易混 B · 制作台试听** | 在线播放（TR-AUDIO） |
| **≠ 易混 C · stub zip** | 短 tone / 假 mp3 名 / 空 MIDI 头冒充 PRODUCT — 禁止作为完成定义 |
| **≠ 易混 D · 云盘同步** | 工程同步冲突（REQ-014） |

---

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-EXPORT | 生产级导出总帽 | **W1 必有** |
| CAP-EXPORT-01 | 导出前清单预览（含 missing） | **W1 必有** |
| CAP-EXPORT-02 | master 为工程真实 master 资产字节（非随机 tone） | **W1 必有** |
| CAP-EXPORT-03 | stems：有则真文件；无则 manifest missing（禁止假轨冒充） | **W1 必有** |
| CAP-EXPORT-04 | MIDI：至少主旋律或和弦轨之一，Standard MIDI File 合法可开 | **W1 必有** |
| CAP-EXPORT-05 | meta：BPM/调性/风格/段落时间码 JSON | **W1 必有** |
| CAP-EXPORT-06 | 歌词 lyrics.json + .lrc；无词则标明缺失 | **W1 必有** |
| CAP-EXPORT-07 | 可取消导出；Viewer 可下载只读包（与既有建议一致） | **W1 必有** |
| CAP-EXPORT-08 | 真 MP3 转码（若设置要求 mp3） | **可后 → W10 升格** · 见 `专题L3-真MP3导出转码.md` |
| CAP-EXPORT-09 | tone/假文件当 PRODUCT 成片 | **不做** |

---

## 3. 范围

| 做 | 不做 |
|----|------|
| 与 AudioAsset/歌词一致的 zip | 导出时现场编造假 stem |
| 预览清单 + 下载 | 自动上传到第三方 DAW 云 |
| 诚实 missing | 静默空文件当 ready |

**Spike：** 无（依赖资产已 PRODUCT；若仅有探路 tone，导出须标「非成片占位」且**不得**通过本专题 PRODUCT 验收）。

---

## 4–6. REQ

| REQ | 验收 |
|-----|------|
| REQ-089 | 导出页展示 manifest 预览后再下载。 |
| REQ-090 | zip 内 master.wav 与当前变体 master asset 一致（checksum）。 |
| REQ-091 | 缺失 stem 仅出现在 manifest.missing，不出现假 ready 文件。 |
| REQ-092 | melody.mid（或 chords.mid）可用标准库打开，含有效 track。 |
| REQ-093 | meta + 歌词规则同 REQ-015/030 PRODUCT 化。 |
| REQ-094 | 用户可取消；取消无残缺「成功」提示。 |
| REQ-095 | 设置「仅 wav」时不写假 .mp3；若写 mp3 必须真转码（W2）。 |

---

## 11. 必测

| ID | 期望 |
|----|------|
| SC-EXP-01 | 有完整资产：zip 含真 master+stems+midi+meta+lyrics |
| SC-EXP-02 | 缺 other：manifest missing，无假 other.wav ready |
| SC-EXP-03 | 无歌词：lyrics 标 missing |
| SC-EXP-04 | master checksum = 资产库 |
| SC-EXP-05 | 取消：无误导成功 |

---

## 技术实现标准

- **PRODUCT：** 字节来自 AudioAsset/歌词存储；MIDI 合法；manifest 诚实。
- **禁止：** `make_tone_wav` 当 PRODUCT 出门；`.mp3` 内藏 WAV；空 MThd 无 track 当完成。
- **模块：** Export API · 打包器 · 预览 UI · 设置格式。
- **契约：** 入 project/variant；出 zip 流 + manifest。

---

## 验收

### D. E2E
`UI：预览清单 → POST export → zip 字节 → 解压校验 checksum/MIDI/歌词`

### E. 零人工
auto.export.checksum · auto.export.missing_honest · auto.export.midi_valid — 禁只检查 HTTP 200。
