# 专题 L3：媒体键 / Media Session（CAP-PLAYER-MEDIAKEY）

> 日期：2026-09-10 | 分期：**W13 必有**（升格自 W12 CAP-PLAYER-UX-07 可后）  
> 对标：键盘/耳机媒体键控制听歌播控  
> 关联：CAP-PLAYER · CAP-PLAYER-UX · TR-DESKTOP-SHELL  
> **Wave13：** 是 · **阻塞本波批准修订：是**  
> **定位：** 系统播放/暂停/上一首/下一首驱动听歌 `PlayerEngine`。**不是**随机播放、不是 EQ、不是托盘菜单本身。

---

## 1. 术语（写死四分）

| 术语 | 含义 |
|------|------|
| **本能力 · MEDIAKEY** | OS 媒体键 / Media Session 动作 → 听歌引擎 |
| **≠ 易混 A · 页内快捷键** | W12 空格/方向键（页面焦点内） |
| **≠ 易混 B · 制作台试听** | Studio Audio；须保持互斥 |
| **≠ 易混 C · 随机播放** | shuffle 模式 — 可后另项 |

> **四分钉死：** 媒体键 ≠ 页内快捷键 ≠ 制作台 ≠ 随机模式。

---

## 2. L2 能力

| ID | L2 | 分期 |
|----|-----|------|
| CAP-PLAYER-MEDIAKEY | 媒体键总帽 | **W13 必有** |
| CAP-PLAYER-MEDIAKEY-01 | Play/Pause 系统键 ↔ 听歌播停 | **W13 必有** |
| CAP-PLAYER-MEDIAKEY-02 | Next / Previous | **W13 必有** |
| CAP-PLAYER-MEDIAKEY-03 | 媒体会话元数据（标题/艺人，可简） | **W13 必有** |
| CAP-PLAYER-MEDIAKEY-04 | 与制作台互斥：媒体键只控听歌线 | **W13 必有** |
| CAP-PLAYER-MEDIAKEY-05 | Seek 媒体键 | **可后** |
| CAP-PLAYER-MEDIAKEY-06 | 随机播放模式 | **可后** |

**钉死：** 无队列/无 ready 曲时媒体键不得假成功；禁驱动制作台冒充听歌。

---

## 3. 范围

| 做 | 不做 |
|----|------|
| 桌面壳内 Media Session / 全局媒体键 | 浏览器-only 未装壳的完整保证（Web 尽力即可） |

**Spike：** 无（Tauri + Web Media Session 路径二选一或组合，实现标准写清）。

---

## 4. 必测 SC

| ID | 场景 | 期望 |
|----|------|------|
| SC-MK-01 | 有队列时模拟 play/pause | 引擎状态切换 |
| SC-MK-02 | next/prev | 切曲或诚实边界 |
| SC-MK-03 | 空队列 | 无崩溃、无假播 |
| SC-MK-04 | 制作台在播时听歌媒体键 | 互斥策略不回归 |

---

## 5. 技术实现标准（00-v）

- **PRODUCT：** 真接到 `PlayerEngine`；桌面优先。  
- **禁止：** 只注册 Session 无动作；动作改 UI 文案不改音频。  
- **模块：** Media Session / Tauri globalShortcut 或系统 media 插件 · playbackBus。  

---

## 6. 验收业务链

`点播→系统暂停键停→播放键续→下一首键切曲`

**零人工 WHAT：** 是★（可用脚本注入/模拟媒体事件或桌面自动化）

---

## 7. 分期钉死

**W13 必有** 01…04 · 05–06 可后  
**阻塞 Wave13 批准：是**  
**B2（2026-09-10）：** 用户「按推荐」→ 同意当前 · 零人工=是★ · 阻塞=是 · 升格 W12 媒体键 · 专题状态 **已完成**
