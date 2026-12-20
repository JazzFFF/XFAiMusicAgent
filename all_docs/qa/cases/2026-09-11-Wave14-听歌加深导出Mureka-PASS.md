# CASE · Wave14 听歌加深 + 导出音质 + Mureka S2 · PASS（D PARTIAL）

> 日期：2026-09-11 · **PASS**（Pl-Test=S3-Auto · E1）  
> 计划：`all_docs/plans/2026-09-11-Wave14-听歌加深导出Mureka-plan.md`  
> S2 规则：A+C 必达 PASS；**D（Mureka LIVE）无钥 → PARTIAL**（门禁 DISABLED 已验）

## 契约

| 脚本 | 结果 |
|------|------|
| `wave14_player_seek_shuffle_contract.py` | **8/8 PASS** |
| `wave14_export_flac_bitrate_contract.py` | **14/14 PASS** |
| `wave14_mureka_s2_contract.py` | **6/6 PASS**（DISABLED 门禁；无 `MUREKA_API_KEY` 未跑 LIVE） |

## UI

| 脚本 | 结果 |
|------|------|
| `ui_func_chain_wave14.py` | **11/11 PASS** |
| 证据 | `all_docs/qa/evidence/2026-09-11-wave14-ui/` |

## 包结论

| 包 | 结论 |
|----|------|
| A Seek/随机/Media/迷你 | **PASS** |
| C flac/多码率 | **PASS**（本机 ffmpeg flac_encode=true · 真 convert flac） |
| D Mureka S2 | **PARTIAL** · 门禁 `MUREKA_S2_DISABLED` PASS；LIVE 待钥 |

## 交付摘要

- PlayerEngine：`shuffle` / `canSeek` · Mini/NowPlaying 三态模式 · Media Session `seekto`/`setPositionState`
- codecs：`flac_encode/decode` · `bitrates_mp3`（192k/320k）· settings `export_bitrate`
- 导出/转换：`wav_flac`/`flac` · convert `flac` · 诚实 UNAVAILABLE
- 运行时：`mureka.s2` · 无钥禁 createJob（禁 stub LIVE）

## 未纳入（诚实）

托盘全功能迷你 · EQ · 假后缀 · Mureka S2 LIVE（无钥）· macOS
