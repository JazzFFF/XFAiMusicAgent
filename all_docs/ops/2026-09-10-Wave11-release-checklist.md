# Wave11 发布检查清单（CAP-RELEASE-OPS）

> 日期：2026-09-10 · 与 `专题L3-发布与运维出门包.md` / 技术设计对齐

## 启动

| 服务 | 命令 | 端口 |
|------|------|------|
| API | `cd apps/api && python -m uvicorn app.main:app --host 127.0.0.1 --port 18082` | **18082** |
| Web | `cd apps/web && set VITE_API_BASE=http://127.0.0.1:18082 && npm run dev -- --host 127.0.0.1 --port 3082` | **3082** |

健康：`GET http://127.0.0.1:18082/health` → `{"status":"ok"}`

## 演示账号

| 角色 | 邮箱 | 密码 |
|------|------|------|
| Owner | demo@example.com | demo1234 |
| Viewer | viewer@example.com | demo1234 |

## 冒烟

```bash
cd apps/api
set API_BASE=http://127.0.0.1:18082
python scripts/smoke.py
```

期望：exit **0**。

Wave11 加深契约（可选）：

```bash
python scripts/wave11_merge_contract.py
python scripts/wave11_release_contract.py
python scripts/ui_func_chain_wave11.py
```

## 关于

- `GET /about` → `version` / `build` 非空  
- 设置页「关于」展示与 API 一致  

## 已知 deferred（不挡本包）

- Mureka S2 · flac/多码率 · 多供应商市场 · 热榜 · phoneme · 商店上架 / 多环境 CD
