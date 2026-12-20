# Session handoff — XFAiMusicAgent

> 更新：2026-07-17

## 当前状态

- SDLC：**发布候选 v0.2.0**，等待用户确认发布说明。
- 冒烟：19/19 PASS；Web `npm run build` OK。
- 缺陷 D-001～D-003：**已关闭**。

## 下一步（用户确认后）

1. 用户回复「确认发布」→ 标记 release 已确认，可进入 `sdlc-operations`。
2. 可选：`sdlc-workflow-pack` 打包可复用工作流。

## 关键入口

- API：`apps/api` → `uvicorn app.main:app --port 8000`
- Web：`apps/web` → `npm run dev` 或 `npm run preview`
- 账号：`demo@example.com` / `demo1234`
