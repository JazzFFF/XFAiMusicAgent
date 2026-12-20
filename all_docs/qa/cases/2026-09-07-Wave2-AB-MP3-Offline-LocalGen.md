# CASE · Wave2 A/B · MP3 · Offline · LocalGen

> 2026-09-07 · Pl-Test=S3-Auto · 证据：`apps/api/scripts/wave2_contract.py` + smoke

## 锁定

- 计划已确认 · F1 · S3-Auto · E1
- API：`http://127.0.0.1:18082` · MusicGen fixture：`8090`（`XF_MUSICGEN_FIXTURE=1`）

## 契约结果（wave2_contract）

| # | 检查 | 结果 |
|---|------|------|
| 1 | ffmpeg available | PASS |
| 2 | mp3 not RIFF（真 ID3/MPEG） | PASS |
| 3 | MusicGen probe | PASS（fixture） |
| 4 | export 无资产 → 无假 mp3 字节 | PASS |
| 5 | local runtime health | PASS |
| 6 | local gen job → succeeded | PASS · source=`musicgen_local_fixture` |
| 7 | CAP-GEN-10 PRODUCT | **PARTIAL**（fixture 链路；真 MusicGen 未装） |
| 8 | export preview master.mp3 ready | PASS |
| 9 | zip 内真 MP3 | PASS |

smoke @18082：**22/22 PASS**

## CAP 出门

| CAP | 状态 | 说明 |
|-----|------|------|
| CAP-AB-03 | 代码已交付 | 版本页并排双波形 + 共享 playhead；契约未跑 UI 链时可手验 |
| CAP-EXPORT-08 | **PASS** | ffmpeg 真转码；禁 WAV 改后缀 |
| CAP-AUDIO-08 | 代码已交付 | IDB 音频缓存 + offline-bar + OFFLINE_AI_BLOCKED |
| CAP-GEN-10 | **PARTIAL** | F1 适配 + fixture E2E；真模型需 torch/transformers |

## 复现

```powershell
cd apps/api
$env:XF_MUSICGEN_FIXTURE='1'
python scripts/musicgen_local_server.py   # :8090
# 另窗
python -m uvicorn app.main:app --host 127.0.0.1 --port 18082
$env:API_BASE='http://127.0.0.1:18082'
python scripts/wave2_contract.py
```
