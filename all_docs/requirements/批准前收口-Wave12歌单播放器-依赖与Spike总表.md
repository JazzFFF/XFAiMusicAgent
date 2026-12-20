# Wave12 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-10

## 执行顺序（S3 同波实现建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-PLAYLIST | 既有 Library/Track · CAP-PLAYER 队列；Workspace 范围 |
| 2 | TR-PLAYLIST-SHARE | 依赖 1（可见性/协作挂 Playlist）；成员角色 Owner/Editor/Viewer |
| 3 | TR-PLAYER-UX | 既有 CAP-PLAYER（W4）· FOLLOW 歌词；可与 1 并行部分 |
| 4 | TR-PLAYER-SKIN | 依赖听歌壳（迷你条/详情/歌单页）；视觉 v2 tokens；可与 3 并行 |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| — | 四专题 | **无 Spike** |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| PLAYLIST_NOT_FOUND / PLAYLIST_FORBIDDEN | 无歌单或无权限 |
| PLAYLIST_EMPTY | 空播全部 |
| TRACK_NOT_IN_WS | 曲目不在工作区 |
| （分享）403/404 | 无权限访问 workspace/private 歌单 |
| （皮肤）禁第三方 IP 文案 | UI/文档不得称「酷狗官方皮肤」 |

## 跨专题

| 关系 | 说明 |
|------|------|
| PLAYLIST → PLAYER | 「播放全部」真接队列；假 toast 禁止 |
| SHARE → 角色 | Viewer 只读；写操作服务端强制 |
| UX ↔ SKIN | UX 交互加深 ≠ 换肤；皮肤作用于听歌壳 |
| ≠ Partner / 爬取 | 不替代 W8/W10 正版搜；禁止外站镜像 |
