# CASE · Wave1 UI 视觉 polish（对照 v2）

> ID：CASE-WAVE1-UI-POLISH-20260907  
> CHG：`all_docs/changes/2026-09-07-Wave1-UI视觉polish.md`  
> Mock：`all_docs/design/XFAiMusicAgent-visual-v2/mocks/`  
> 前置：`cases/2026-09-07-Wave1-UI手验.md`

## 期望

| 项 | 期望 |
|----|------|
| Token | accent cyan、bg 蓝黑系与 mock 一致 |
| 制作台 | unlock-card · 轨色 · sections/ruler · scrub |
| 生成 | side 双栏 · demo-banner · 未测通卡 |
| 模型 | 绑定表含测通状态 |
| 导出 | missing warn 标签 · banner |

## 结果

| # | 检查 | 结果 |
|---|------|------|
| 1 | Playwright 行为回归 34 项 | **PASS** |
| 2 | 截图刷新（studio/gen/models/versions/export） | **PASS**（已落盘） |
| 3 | 相对 mock 气质 | **明显贴近**；并排波形等仍 W2 |

## 结论

**视觉 polish 本轮通过（行为不回退）** · 像素级一比一仍非目标。
