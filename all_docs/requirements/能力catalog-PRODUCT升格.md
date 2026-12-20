# 能力 Catalog（PRODUCT 升格 · 专题审增量）

> 日期：2026-09-06 · 增量 2026-09-08 听歌线 · 增量 2026-09-09 歌词线（未批准）  
> 说明：既有 REQ-001～033 见 `docs/requirements/…-requirements.md`。本表为 TR0 专题 CAP 索引。

| CAP | 名称 | 专题 | 分期 | 状态 |
|-----|------|------|------|------|
| CAP-AUDIO | 制作台真音频总帽 | TR-AUDIO | W1 必有 | **已批准·待实现** |
| CAP-AUDIO-01…07 | 资产/运输/分轨/波形/段落/空错/音量 | TR-AUDIO | W1 必有 | **已批准·待实现** |
| CAP-AUDIO-08 | 离线已缓存可播契约 | TR-AUDIO | W2 可后 | 已钉 |
| CAP-AUDIO-09 | 全功能混音台 | TR-AUDIO | 不做 | 钉死 |
| CAP-GEN | 真音乐生成总帽 | TR-GEN | W1 必有 | **已批准·待实现**（provider=**Mureka** · S2 待 Key） |
| CAP-GEN-01…08 | 适配/真通路/Job/资产/快照/再生成/禁stub/异步 | TR-GEN | W1 必有 | **已批准·待实现** |
| CAP-GEN-09…10 | 多供应商 UI / 本地整曲 | TR-GEN | 可后 | 已钉 |
| CAP-GEN-11 | stub 冒充成功 | TR-GEN | 不做 | 钉死 |
| CAP-REGEN | 局部重生写回总帽 | TR-REGEN | W1 必有 | **已批准·待实现** |
| CAP-REGEN-01…08 | 段/选区/轨/词声/校验/失败保留/试听/快照 | TR-REGEN | W1 必有 | **已批准·待实现** |
| CAP-REGEN-09 | 另存新变体 | TR-REGEN | W2 可后 | 已钉 |
| CAP-REGEN-10 | stub 写回 | TR-REGEN | 不做 | 钉死 |
| CAP-AB | A/B 真对比总帽 | TR-AB | W1 必有 | **已批准·待实现** |
| CAP-AB-01…02/04…06 | 双选/切换试听/就绪/合并入口 | TR-AB | W1 必有 | **已批准·待实现** |
| CAP-AB-03 | 并排双波形 | TR-AB | W2 可后 | 已钉 |
| CAP-AB-07 | 无声假对比 | TR-AB | 不做 | 钉死 |
| CAP-EXPORT | 生产级导出总帽 | TR-EXPORT | W1 必有 | **已批准·待实现** |
| CAP-EXPORT-01…07 | 预览/真master/诚实stem/MIDI/meta/歌词/取消 | TR-EXPORT | W1 必有 | **已批准·待实现** |
| CAP-EXPORT-08 | 真 MP3 | TR-EXPORT | W2 可后 | 已钉 |
| CAP-EXPORT-09 | tone 假成片 | TR-EXPORT | 不做 | 钉死 |
| CAP-RUNTIME | 四运行时总帽 | TR-RUNTIME | W1 必有 | **已批准·待实现**（依赖 S-RT-01） |
| CAP-RUNTIME-01…07 | 配置/真测通/失败可见/绑定/覆盖/阻止/双NVIDIA | TR-RUNTIME | W1 必有 | **已批准·待实现** |
| CAP-RUNTIME-08 | Key 明文泄漏 | TR-RUNTIME | 不做 | 钉死 |
| CAP-RUNTIME-09 | GPU 大盘 | TR-RUNTIME | 远/可后 | 已钉 |
| CAP-LEGAL-LISTEN | 听歌合规总帽 | TR-LEGAL | W4 必有 | **已批准纳入** |
| CAP-LEGAL-01…04 | 白名单/硬禁爬取/导入确认/来源追溯 | TR-LEGAL | W4 必有 | **已批准纳入** |
| CAP-LIB | 听歌曲库总帽 | TR-LIB | W4 必有（自有库） | **已批准纳入** |
| CAP-LIB-01…04 | Track/入库/导入/库内搜索 | TR-LIB | W4 必有 | **已批准纳入** |
| CAP-LIB-05 | 正版 partner | TR-LIB / **W8 TR-PARTNER-*** | **已批准纳入 W8** · S-LIB-01 | §5.F |
| CAP-LIB-07 | 未授权爬取 | TR-LIB | 不做 | 钉死 |
| CAP-PLAYER | 听歌播放器总帽 | TR-PLAYER | W4 必有 | **已批准纳入** |
| CAP-PLAYER-01…04 | 播控/队列/上下首/迷你条 | TR-PLAYER | W4 必有 | **已批准纳入** |
| CAP-OFFLINE-PLAY | 听歌离线总帽 | TR-OFFLINE-PLAY | W4 必有 | **已批准纳入** |
| CAP-OFFLINE-01…04 | 缓存/离线可播/缺缓存失败/配额 | TR-OFFLINE-PLAY | W4 必有 | **已批准纳入** |
| CAP-LYRIC | 工程歌词工坊总帽 | TR-LYRIC | W5 必有 | **已批准纳入** |
| CAP-LYRIC-01…05 | 生成/改写/采纳/挂段/空错 | TR-LYRIC | W5 必有 | **已批准纳入** |
| CAP-LYRIC-06 | 敏感词过滤 | TR-LYRIC | 可后 | 已钉 |
| CAP-LYRIC-08 | 人声转写 | TR-LYRIC | 远/P1 | 本包不做 |
| CAP-LYRIC-FOLLOW | 播放跟唱高亮总帽 | TR-LYRIC-FOLLOW | W5 必有 | **已批准纳入** |
| CAP-LYRIC-FOLLOW-01…05 | 段高亮/听歌跟/滚动/seek/降级 | TR-LYRIC-FOLLOW | W5 必有 | **已批准纳入** |
| CAP-LYRIC-FOLLOW-07 | 音准评分 | TR-LYRIC-FOLLOW | 不做 | 钉死 |
| CAP-LYRIC-SEARCH | 歌词检索总帽 | TR-LYRIC-SEARCH | W5 必有（自有） | **已批准纳入** |
| CAP-LYRIC-SEARCH-01…04 | 工程/工作区/关联词/空态 | TR-LYRIC-SEARCH | W5 必有 | **已批准纳入** |
| CAP-LYRIC-SEARCH-05 | 全网正版搜词 | TR-LYRIC-SEARCH / **W8 TR-LYRIC-PARTNER** | **已批准纳入 W8** · S-LYRIC-SEARCH-01 | §5.F |
| CAP-LYRIC-SEARCH-06 | 未授权爬词 | TR-LYRIC-SEARCH | 不做 | 钉死 |
| CAP-FORM-EDIT | 曲式拖拽改段长 | TR-FORM-EDIT | W9 必有 | **已批准纳入** §5.G |
| CAP-HARMONY-PAD | 和弦垫试听 | TR-HARMONY-PAD | W9 必有 · S-PAD-01=A | **已批准纳入** §5.G |
| CAP-MELODY-ROLL | 钢琴卷帘编辑 | TR-MELODY-ROLL | W9 必有 | **已批准纳入** §5.G |
| CAP-LEXICON-CSV | 词库 CSV 批量导入 | TR-LEXICON-CSV | W9 必有 | **已批准纳入** §5.G |
| CAP-EXPORT-MP3 | 真 MP3 导出 | TR-EXPORT-MP3 | W10 必有 · S-EXPORT-MP3-01 | **已批准纳入** §5.H |
| CAP-CONVERT | 素材 wav↔mp3 | TR-CONVERT | W10 必有 · S-CONVERT-01 | **已批准纳入** §5.H |
| CAP-PARTNER-LIVE | Partner 真 API | TR-PARTNER-LIVE | W10 必有 | **已批准纳入** §5.H |
| CAP-PARTNER-DRM | Partner DRM 离线 | TR-PARTNER-DRM | W10 必有 · S-DRM-01 | **已批准纳入** §5.H |
| CAP-LEXICON-REPLACE | 词库整段替换 | TR-LEXICON-REPLACE | W10 必有 | **已批准纳入** §5.H |
| CAP-PLAYLIST | 自有歌单 | TR-PLAYLIST | W12 必有 | **已批准纳入** §5.J |
| CAP-PLAYLIST-SHARE | 歌单分享协作 | TR-PLAYLIST-SHARE | W12 必有 | **已批准纳入** §5.J |
| CAP-PLAYER-UX | 播放器体验加深 | TR-PLAYER-UX | W12 必有 | **已批准纳入** §5.J |
| CAP-PLAYER-SKIN | 播放器主题皮肤 | TR-PLAYER-SKIN | W12 必有 | **已批准纳入** §5.J |
| CAP-DESKTOP-SHELL | 桌面壳与进程 | TR-DESKTOP-SHELL | W13 必有 | **已批准纳入** §5.K |
| CAP-DESKTOP-TRAY | 系统托盘 | TR-DESKTOP-TRAY | W13 必有 | **已批准纳入** §5.K |
| CAP-PLAYER-MEDIAKEY | 媒体键/Media Session | TR-PLAYER-MEDIAKEY | W13 必有 | **已批准纳入** §5.K |
| CAP-OFFLINE-DEEP | 深度离线 | TR-OFFLINE-DEEP | W13 必有 | **已批准纳入** §5.K |
| CAP-PLAYER-SEEK | 进度 Seek | TR-PLAYER-SEEK | W14 必有 | **已批准纳入** §5.L |
| CAP-PLAYER-SHUFFLE | 随机播放 | TR-PLAYER-SHUFFLE | W14 必有 | **已批准纳入** §5.L |
| CAP-PLAYER-MEDIA-DEEP | Media Session 加深 | TR-PLAYER-MEDIA-DEEP | W14 必有 | **已批准纳入** §5.L |
| CAP-PLAYER-MINI | 迷你条能力 | TR-PLAYER-MINI | W14 必有 | **已批准纳入** §5.L |
| CAP-EXPORT-FLAC | flac 导出 | TR-EXPORT-FLAC | W14 必有 · S-EXPORT-FLAC-01 | **已批准纳入** §5.L |
| CAP-CONVERT-FLAC | flac 转换 | TR-CONVERT-FLAC | W14 必有 | **已批准纳入** §5.L |
| CAP-EXPORT-BITRATE | 多码率导出 | TR-EXPORT-BITRATE | W14 必有 | **已批准纳入** §5.L |
| CAP-GEN-MUREKA-S2 | Mureka S2 | TR-GEN-MUREKA-S2 | W14 必有 · S-MUREKA-S2-01 · S2 PARTIAL | **已批准纳入** §5.L |

