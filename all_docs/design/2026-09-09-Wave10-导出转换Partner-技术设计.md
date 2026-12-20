# 技术设计：Wave10 导出MP3 / CONVERT / Partner LIVE / DRM / REPLACE（增量）

> 日期：2026-09-09  
> 状态：**已批准技术设计**（用户 2026-09-09「批准技术设计 · Wave10」）  
> 角色：资深系统架构师 · 详细设计 / 可落地  
> 依据：已批需求 §5.H · 五专题 L3 · Wave10 冻结  
> 母文档：导出 / Partner / 词库既有设计（本文为 **增量**，不废止既有）  
> 视觉：**已批准** · `all_docs/design/XFAiMusicAgent-wave10-v1/mocks/`（用户 2026-09-09「批准视觉设计 · Wave10」）  
> **D-Test：** **S3-Auto** · **V-Scope：** V2 · **V-Depth：** C

---

## 0. 门禁继承与目标

### 0.1 沿用（D 卡 A）

| 门禁 | 结论 |
|------|------|
| 形态 / 栈 | Web · React+TS · FastAPI · SQLite |
| 拓扑 | 转码/转换本机；Partner 出站 HTTPS；DRM 授权缓存；REPLACE 前端载荷 |
| 端口 | Web **3082** · API **18082** |
| D-Test | **S3-Auto** |
| 范围 | **仅** EXPORT-MP3 / CONVERT / PARTNER-LIVE / PARTNER-DRM / LEXICON-REPLACE |

### 0.2 要解决什么

1. 导出可选 **真 MP3**（禁假后缀）  
2. 曲库/资产 **wav↔mp3** 显式转换  
3. Partner **真 API GO**（禁 stub 当 LIVE）；无 Key=DISABLED  
4. DRM 离线或 **UNSUPPORTED 诚实**  
5. 词库 **显式替换** CTA（追加回归）

### 0.3 钉死（B2）

| 规则 | 落点 |
|------|------|
| CONVERT 仅 wav↔mp3 | API `target_format` 枚举 |
| LIVE 凭据门禁 | 无 Key → DISABLED；有 Key 才标 LIVE |
| DRM UNSUPPORTED 可出门 | provider 无 offline → 灰态+码 |
| REPLACE 显式 | `mode=replace`；默认按钮仍 append |
| ffmpeg 共用 | `S-EXPORT-MP3-01` = `S-CONVERT-01` 探测 |

---

## 1. 架构增量

```
[React]
  ExportPage · format=mp3|wav
  LibraryPage ·「转换」
  Models Partner · LIVE/DISABLED
  Library/Player · DRM 离线/UNSUPPORTED
  LexiconPage · 追加 | 替换
  api/export · api/convert · api/partner · api/lexicon
        │
        ▼
[FastAPI]
  export 打包 + ffmpeg 转码
  POST /convert
  partner adapter LIVE（真 HTTPS）
  partner offline / DRM_* 
        │
        └─► ffmpeg 探测 · SQLite · IDB/本地 DRM 缓存
```

### 1.1 模块落点

| CAP | 前端 | BFF |
|-----|------|-----|
| EXPORT-MP3 | 导出格式选项 | export_zip + ffmpeg |
| CONVERT | Library 行操作 | `/convert` |
| LIVE | Partner 配置/全网 Tab | partner 真 adapter |
| DRM | Track「离线」 | offline license API |
| REPLACE | Lexicon CTA | session payload only（无新表） |

---

## 2. 数据与契约

### 2.1 ffmpeg 探测（共用）

```text
GET /system/codecs → { ffmpeg: bool, path?, mp3_encode: bool, mp3_decode: bool }
```

无能力 → 导出/转换返回 `*_UNAVAILABLE`。

### 2.2 CONVERT

```text
POST /workspaces/{ws}/convert
{ source_type: "track"|"asset", source_id, target_format: "mp3"|"wav" }
→ { asset_id|track_id, format, bytes }
```

原件不删。Viewer 403。

### 2.3 EXPORT-MP3

既有 `POST …/export` 增加/尊重 `export_format=mp3|wav`：  
- mp3：master 真转码后入 zip；失败不标成功  
- wav：不写假 .mp3  

契约验文件头（ID3/帧）或 mutagen，**禁**仅看扩展名。

### 2.4 PARTNER-LIVE

- 配置 Key → probe 真 endpoint  
- 默认 `XF_PARTNER_ALLOW_STUB` 关；stub 不得出现在 LIVE 验收  
- `source=partner:<provider>` 且 ≠ stub  

### 2.5 PARTNER-DRM

```text
POST /library/tracks/{id}/drm/download → ok | DRM_DENIED|UNSUPPORTED|…
GET  缓存态；播放前校验未过期
```

无 offline 能力 → UI 灰 + `DRM_UNSUPPORTED`（本波可出门）。

### 2.6 REPLACE

```text
LexiconApplyPayload { …, mode: "append"|"replace" }
```

Lyrics/Generate：`replace` → 字段全等载荷；`append` 回归不变。

---

## 3. 交互流（摘要）

| 流 | 步骤 |
|----|------|
| MP3 导出 | 选 mp3 → 预览 → 导出 → zip 可解码 |
| CONVERT | 曲库行「转换」→ 选目标 → 新资产出现 |
| LIVE | 配 Key → 测通 GO → 全网搜非 stub |
| DRM | partner 曲「离线」→ 支持则缓存；否则 UNSUPPORTED |
| REPLACE | 词库「替换 brief」→ 歌词 brief === 词 |

---

## 4. 异步 / 安全 / IA

| 门禁 | 结论 |
|------|------|
| D-Async | 转码可同步短请求（≤30s）或 Job；Partner 同步 |
| D-API | 各 `api/*` 唯一入口 |
| 安全 | Key 仅 BFF；禁破解 DRM；参数化 |

路由：导出 `/export` · 曲库 `/library` · 词库 `/lexicon` · 模型 Partner 区。

---

## 5. 测试策略（S3-Auto）

| 脚本 | 覆盖 |
|------|------|
| `wave10_codecs_contract.py` | ffmpeg 探测 · mp3 真头 · UNAVAILABLE |
| `wave10_convert_contract.py` | wav↔mp3 · Viewer403 |
| `wave10_partner_live_contract.py` | DISABLED ·（有 Key）GO 非 stub |
| `wave10_drm_contract.py` | UNSUPPORTED / DENIED 形态 |
| `wave10_replace_contract.py` / UI 链 | replace 全等 · append 回归 |
| `ui_func_chain_wave10.py` | 五路径关键态 |

禁令：假后缀 · stub GO · 假离线 · 标替换实追加。

---

## 6. 已知坑规避

| 坑 | 规避 |
|----|------|
| .mp3 内藏 WAV | 文件头契约 |
| stub 冒充 LIVE | 默认关旗标；验收查 source |
| DRM 破解诱惑 | UNSUPPORTED 诚实出门 |
| 破坏追加 | append 回归用例 |
| 双份 ffmpeg 配置 | 单一探测模块 |

---

## 7. Spike

| ID | 阻塞 |
|----|------|
| S-EXPORT-MP3-01 | **是** |
| S-CONVERT-01 | **是**（共用探测） |
| S-LIB-01 / S-LYRIC LIVE | **是**（GO 凭据门禁） |
| S-DRM-01 | **是**（UNSUPPORTED 可出门） |

---

## 8. 实现顺序（建议）

1. codecs 探测 + EXPORT-MP3  
2. CONVERT API/UI  
3. REPLACE CTA + 消费  
4. LIVE adapter（凭据）  
5. DRM / UNSUPPORTED  
6. S3-Auto CASE  

---

## 9. 视觉 PM 摘要

- mocks：`XFAiMusicAgent-wave10-v1/mocks/`  
- 未画：flac · 视频 · 市场墙 · 防录屏  

### UI 状态矩阵

| 场景 | Mock |
|------|------|
| 导出 mp3 成功 / UNAVAILABLE | 必画 |
| CONVERT 成功 / 失败 | 必画 |
| Partner DISABLED / LIVE | 必画 |
| DRM UNSUPPORTED / 已缓存 / 过期 | 必画 |
| 替换 vs 追加 | 必画 |

---

## 10. 批准记录

- **2026-09-09** 用户「批准技术设计 · Wave10」→ 本文纳入实现权威  
- **2026-09-09** 用户「批准视觉设计 · Wave10」→ `XFAiMusicAgent-wave10-v1/mocks/` 为 Wave10 UI 权威  
- 下一阶段：Wave10 计划确认（建议 Pl-Test=S3-Auto · Pl-Exec=E1）
