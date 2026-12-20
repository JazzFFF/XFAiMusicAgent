# 变更：Wave1 E1 · M3 Mureka/GEN + 诚实导出

> 2026-09-06 · Pl-Exec=E1 续作

## 做了什么

- `adapter/providers/mureka.py`：Song/Instrumental 提交·轮询·下载；`GEN_NOT_CONFIGURED` / 鉴权失败码
- Job：`audio.generate` / `audio.regenerate` 仅 Mureka；成功才落盘 AudioAsset 后 `succeeded`；禁 stub
- `scripts/spike_mureka_s2.py`：无 Key 退出码 2
- Generate / Models：未测通阻止、成功去制作台、cloud 默认 `music_provider=mureka`
- Export：`export_zip` 只打包真实资产；missing 入 manifest；去 tone/假 mp3
- Studio 显示 master 轨

## PRODUCT 出门条件（未满足）

- **S2**：本地配置 `MUREKA_API_KEY` 后跑 `python scripts/spike_mureka_s2.py` 与一次 Generate→Studio 试听
- 无 Key 时 **不得**标 CAP-GEN/REGEN PRODUCT 完成

## 测试

- 导入自检：无 Key 时 `run_capability` → `GEN_NOT_CONFIGURED`
- 需 API 起服后：`python scripts/smoke.py`（含诚实 export）
