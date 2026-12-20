# 缺陷登记

| ID | 严重度 | 描述 | 状态 |
|----|--------|------|------|
| D-001 | 中 | REQ-013 离线：未实现 IndexedDB 工程缓存，仅在线检测拦截生成 | **已修复**（`apps/web/src/offline/idb.ts` + 工程/词库/制作台接线） |
| D-002 | 中 | model-adapter 为 stub，未接真实 cloud/NIM/本地 GPU 推理 | **已修复（有条件）**：`apps/api/app/adapter` 支持 OpenAI 兼容 HTTP；无 endpoint 时 stub 回退 |
| D-003 | 低 | 导出分轨 WAV 为占位包（manifest 标明 missing/README） | **已修复**：导出含可播 RIFF WAV stems + 合法 MIDI 头 |
| D-004 | 低 | EmailStr 拒绝 `.local` 域名；种子账号改为 `@example.com` | 已修复 |
| D-005 | 低 | 导出 Content-Disposition 中文文件名导致 500 | 已修复（ASCII 文件名） |
