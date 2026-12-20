# Changelog

## [0.2.0] — 2026-07-17

### Fixed
- **D-001**：前端 IndexedDB 离线缓存（工程列表、工程详情、词库、本地草稿）；离线拦截 AI 生成/扩写。
- **D-002**：模型适配层 `app/adapter`：OpenAI 兼容 HTTP（含 NIM/endpoint 配置）+ stub 回退；Job 结果含 `source`。
- **D-003**：导出 DAW pack 含可播 RIFF WAV（master + stems）与最小合法 MIDI。

### Changed
- 版本号统一为 **0.2.0**（API `/about`、FastAPI、`apps/web/package.json`）。
- 冒烟脚本校验导出 ZIP 内 WAV 魔数。

## [0.1.0] — 2026-07-17

### Added
- 首个可运行切片：Web 制作台 + FastAPI（SQLite）+ Capability Hub / 四运行时 / 导出 / 同步冲突 / 角色权限。
- 演示账号与 19 项 API 冒烟。
