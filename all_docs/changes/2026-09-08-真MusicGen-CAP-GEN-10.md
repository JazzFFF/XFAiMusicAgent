# 变更：真 MusicGen 安装与 CAP-GEN-10 PRODUCT 验通

> 2026-09-08

## 环境

- GPU：RTX 5060 Ti 16GB · Driver 591 · CUDA 13.x
- 依赖：`torch 2.11.0+cu128` · `transformers` · `accelerate` · `scipy` · `soundfile`
- 模型下载：直连 HF 超时 → `HF_ENDPOINT=https://hf-mirror.com`
- 服务：`scripts/musicgen_local_server.py`（**无** `XF_MUSICGEN_FIXTURE`）· `:8090`

## 证据

| 检查 | 结果 |
|------|------|
| GET `/health` | `mode=musicgen` · `facebook/musicgen-small` |
| POST `/v1/generate` 4s | `source=musicgen_local` · 真 WAV（RIFF）· ~5s |
| API local Job | **succeeded** · `source=musicgen_local` · asset ready |
| UI 全链路 | **7/7 PASS** · `ui_func_chain_musicgen_real.py` · CASE `2026-09-08-真MusicGen-UI全链路.md` |

## 出门

- **CAP-GEN-10 PRODUCT：PASS**（本机真推理 + Web UI 可听，非 fixture）
