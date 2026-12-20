# XFAiMusic · Desktop

Tauri 2 Windows 桌面壳，加载既有 Web 前端（`apps/web`）并探测本机 API。

## 前置条件

- [Rust](https://www.rust-lang.org/tools/install)（stable，≥ 1.77）
- [Node.js](https://nodejs.org/)（用于 Web 与 `@tauri-apps/cli`）
- Windows WebView2（Win10/11 通常已预装）

## 本地开发（三进程）

1. **API**（端口 **18082**）：

   ```powershell
   cd apps/api
   pip install -r requirements.txt
   python -m uvicorn app.main:app --host 127.0.0.1 --port 18082
   ```

   健康检查：`GET http://127.0.0.1:18082/health` → `{"status":"ok"}`

2. **Web**（端口 **3082**）：

   ```powershell
   cd apps/web
   $env:VITE_API_BASE = "http://127.0.0.1:18082"
   npm install
   npm run dev
   ```

3. **桌面壳**（从 `apps/desktop`）：

   ```powershell
   cd apps/desktop
   npm install
   cargo tauri dev
   ```

   开发态 WebView 加载 `http://127.0.0.1:3082`；生产构建使用 `../web/dist`。

## 行为摘要

| 能力 | 说明 |
|------|------|
| 单实例 | 二次启动聚焦已有主窗口 |
| 系统托盘 | 「显示主窗口」「退出」 |
| 关窗策略 | 默认隐藏到托盘；可在设置中关闭 `close_to_tray` |
| 命令 | `desktop_get_status` · `desktop_set_prefs` · `desktop_emit_media`（测试用） |
| 媒体键 | 全局快捷键 PlayPause / Next / Prev → 前端事件 `desktop_media_event` |

## 构建安装包

```powershell
cd apps/desktop
npm run build
```

产物位于 `src-tauri/target/release/bundle/`。
