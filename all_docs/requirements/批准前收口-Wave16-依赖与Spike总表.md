# Wave16 · 依赖与 Spike 总表（批准前收口 #2）

> 日期：2026-09-11

## 执行顺序（同波建议）

| 序 | 专题 | 依赖 |
|----|------|------|
| 1 | TR-CREATE-KEYBPM | Project 元数据；生成 payload |
| 2 | TR-CREATE-DRIVE | 已有 form/harmony/melody 采纳资产 |
| 3 | TR-CREATE-GROOVE | BPM；可与 1 并行 |
| 4 | TR-CREATE-TITLE | 文本 runtime（可与歌词共用） |
| 5 | TR-CREATE-ARRANGE | MusicGen/多 role；Spike |
| 6 | TR-CREATE-VOCAL | Mureka 带词或等价；Spike；**不挡 1–5 契约** |
| 7 | TR-CREATE-ALIGN | 歌词文档 + 曲式；可后置于词/曲就绪 |
| — | W15 PIPE | 消费 KEYBPM/GROOVE/DRIVE/VOCAL 输出 |

## Spike

| ID | 专题 | 结论 |
|----|------|------|
| S-CREATE-VOCAL-01 | VOCAL | GO→LIVE；NO-GO/无钥→`VOCAL_UNAVAILABLE` · LIVE 可 PARTIAL |
| S-CREATE-ARRANGE-01 | ARRANGE | ≥2 层可区分或诚实失败 |
| S-CREATE-GROOVE-01 | GROOVE | BPM 写入 + 可听/可注入；纯文案不算完成 |

## NO-GO / 诚实码（摘要）

| 码 | 场景 |
|----|------|
| VOCAL_UNAVAILABLE | 无人声供应商/钥 |
| GROOVE_UNAVAILABLE | 律动能力不可用 |
| ARRANGE_LAYER_FAILED | 分层生成失败 |
| DRIVE_NO_CONSTRAINT | 无已采纳乐理却点约束生成 |
| ALIGN_MISMATCH | 段映射无法建立 |
| KEYBPM_INVALID | 非法调/BPM |
| TITLE_EMPTY | 空输入 |

## 跨专题

| 关系 | 说明 |
|------|------|
| DRIVE ⊃ 乐理线 | 复用采纳结果 |
| VOCAL ⊃ Mureka/W14 门禁 | 可共享凭据模型 |
| ALIGN ⊃ 歌词+曲式 | Wave5/6 |
| PACK → W15 PIPE | 约束与素材喂给流水线 |
