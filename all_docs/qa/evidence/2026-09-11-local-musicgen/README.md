# 证据 · 方案 B 本地 MusicGen 成片验证（2026-09-11）

## 结论

**PASS（真 MusicGen，非 fixture）**  
模拟用户：登录 → 测通 `local` → `audio.generate`（突然的自我风格 prompt）→ 成功写出 master WAV。

## 诚实边界

- 这是 **MusicGen 按文案条件生成**，不是翻唱/还原《突然的自我》原曲。
- `raw_meta.fixture=false` · `source=musicgen_local` · 约 **7.9s** RIFF WAV。

## 步骤摘要

1. 离线加载缓存模型 `facebook/musicgen-small`（`:8090` health `mode=musicgen`）
2. PUT/health `workspaces/1/ai/runtimes/local` → 200
3. createJob `#33` · brief 含 Xu Wei / 突然的自我 风格描述
4. status `succeeded` · asset `#46` · checksum 已登记
5. 下载：`/projects/31/assets/46/stream` → `xuwei-suddenly-self-style.wav`（508204 bytes · RIFF）

## 产物

- `xuwei-suddenly-self-style.wav`
- UI 截图（若有）：`02-generate-form.png` / `04-generate-result.png`
