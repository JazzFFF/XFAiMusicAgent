# 专题 L3：进度 Seek（CAP-PLAYER-SEEK）

> 日期：2026-09-11 | 分期：**W14 必有**  
> 关联：CAP-PLAYER · MiniPlayer · Now Playing · Wave4/12  
> **Wave14 · S2：** A 包必达 · **阻塞批准：是**  
> **定位：** 听歌线可按时间跳转并与引擎真同步。**不是**假进度条、不是制作台时间线。

## 1. 四分

| 术语 | 含义 |
|------|------|
| **本能力 · SEEK** | UI/快捷 → `PlayerEngine.seek` → 音频位置真变 |
| **≠ 装饰进度** | 只动 UI 不 seek |
| **≠ 歌词跟读 seek** | 可复用引擎，入口不同 |
| **≠ 媒体键 Seek** | 归 MEDIA-DEEP |

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PLAYER-SEEK | Seek 总帽 | **W14 必有** |
| CAP-PLAYER-SEEK-01 | 迷你条拖拽/点击跳转 | **必有** |
| CAP-PLAYER-SEEK-02 | 正在播放页同源 Seek | **必有** |
| CAP-PLAYER-SEEK-03 | 无 duration / 未 ready 诚实不可用 | **必有** |

## 3. 范围

| 做 | 不做 |
|----|------|
| 听歌线 Seek | 制作台 MIDI/卷帘 Seek |

**Spike：** 无

## 4. SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-SEEK-01 | 播放中 Seek 到中段 | currentTime≈目标 |
| SC-SEEK-02 | 未 ready | 控件禁用或错误码，无假成功 |
| SC-SEEK-03 | Seek 后继续播 | 从新位置出声 |

## 5. 实现标准（00-v）

PRODUCT：接既有 `seek`；禁只改显示。模块：MiniPlayer · NowPlaying · PlayerEngine。

## 6. 业务链

`播曲→拖进度→听感跳转→暂停再 Seek 仍准`

**零人工：** 是★
