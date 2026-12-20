# UI Inventory · S-AUDIO（制作台真音频）

> 日期：2026-09-06 | 专题：TR-AUDIO  
> 对齐 mocks：`docs/design/2026-07-17-XFAiMusicAgent/mocks/index.html` 制作台视图

| Screen/Region ID | 名称 | 关键控件 | 关联 CAP/SC |
|------------------|------|----------|-------------|
| S-AUDIO-01 | 制作台主舞台 | 段落条、分轨行、运输条 | CAP-AUDIO |
| S-AUDIO-02 | 运输条 | 播放/暂停/停止、playhead、主音量 | CAP-AUDIO-02/07 · SC-AUDIO-01 |
| S-AUDIO-03 | 分轨行×4 | 轨名、波形/峰值、Mute、Solo、就绪徽标 | CAP-AUDIO-03/04 · SC-AUDIO-02/03/05 |
| S-AUDIO-04 | 未就绪横幅 | 「音频未就绪」+ 禁用运输 | CAP-AUDIO-06 · SC-AUDIO-04 |
| S-AUDIO-05 | 启用声音提示 | AudioContext 手势引导 | REQ-050 · SC-AUDIO-01 前置 |
| S-AUDIO-06 | 轨错误态 | 解码/拉取失败文案 | SC-AUDIO-06 |

**空错态：** 加载中 / 未就绪 / 部分缺失 / 解码失败 — 均须可见，禁止空白崩溃。
