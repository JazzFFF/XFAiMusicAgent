# 验证报告：XFAiMusicAgent S1 → v0.2.0

> 日期：2026-07-17  
> 技能：sdlc-verification + sdlc-qa-testing  
> 证据：`apps/web` `npm run build` 通过；`apps/api/scripts/smoke.py` **19/19 PASS**；API `127.0.0.1:8000`

## Build 证据

```
apps/web@0.2.0: tsc -b && vite build OK → apps/web/dist/
apps/api@0.2.0: uvicorn + smoke 全绿（含 RIFF WAV 导出校验、adapter source）
```

## 演示账号

| 邮箱 | 密码 | 角色 |
|------|------|------|
| demo@example.com | demo1234 | Owner |
| viewer@example.com | demo1234 | Viewer |

## API 冒烟（映射 REQ）

| 检查项 | 结果 | 关联 REQ |
|--------|------|----------|
| health | PASS | — |
| 登录失败/成功 | PASS | 001 |
| 成员列表 | PASS | 002 |
| 创建工程 / 锁 | PASS | 003, 004 |
| capabilities / job / source / 非比特 | PASS | 005, 016, 019 |
| 歌词空 brief / 采纳 | PASS | 020, 021 |
| 词库检索 | PASS | 023–026 |
| 变体 / 合并 | PASS | 010–012 |
| 同步冲突 / 解决 | PASS | 014 |
| 关于 v0.2.0 | PASS | 017 |
| 导出 zip + WAV RIFF | PASS | 015, 030 |
| Viewer 拒建工程 | PASS | 002 |

## 缺陷关闭（v0.2.0）

| ID | 状态 |
|----|------|
| D-001 IndexedDB 离线缓存 | 已修复 |
| D-002 适配层 HTTP+stub | 已修复（有条件：需配置 endpoint 才走真 HTTP） |
| D-003 导出真实 WAV | 已修复（短 tone 占位，可导入） |

## 结论

- **验收：** 用户已于 2026-07-17「确认验收」；D-001～D-003 已在 v0.2.0 关闭。  
- **发布候选：** Web 前端 `dist/` + API 可运行包；非 Tauri 安装包形态。
