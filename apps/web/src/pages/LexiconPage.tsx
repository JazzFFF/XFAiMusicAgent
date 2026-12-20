import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createJob, getJob, getWorkspaceId, getWorkspaceRole } from "../api/client";
import {
  createLexicon,
  deleteLexicon,
  importLexiconCsv,
  listLexicon,
  patchLexicon,
  writeLexiconApply,
} from "../api/lexicon";
import type { LexiconEntry, LexiconImportReport, LexiconKind } from "../api/lexicon";
import { isOnline } from "../offline/idb";
import { getProjectId } from "../state/session";

const KINDS: { id: LexiconKind | ""; label: string }[] = [
  { id: "", label: "全部" },
  { id: "rhyme", label: "押韵" },
  { id: "imagery", label: "意象" },
  { id: "genre", label: "曲风" },
  { id: "prompt", label: "提示词" },
];

const KIND_LABEL: Record<string, string> = {
  rhyme: "押韵",
  imagery: "意象",
  genre: "曲风",
  prompt: "提示词",
};

export function LexiconPage() {
  const navigate = useNavigate();
  const offline = !isOnline();
  const wsRole = getWorkspaceRole();
  const canEdit = wsRole !== "viewer" && !offline;

  const [kind, setKind] = useState<LexiconKind | "">("");
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<LexiconEntry[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const [term, setTerm] = useState("");
  const [body, setBody] = useState("");
  const [createKind, setCreateKind] = useState<LexiconKind>("imagery");

  const [editId, setEditId] = useState<number | null>(null);
  const [editTerm, setEditTerm] = useState("");
  const [editBody, setEditBody] = useState("");

  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [expandSeed, setExpandSeed] = useState("光");
  const [candidates, setCandidates] = useState<string[]>([]);
  const [candPick, setCandPick] = useState<Set<number>>(new Set());
  const [csvText, setCsvText] = useState("kind,term,body\nrhyme,月光,清辉如银\nrhyme,潮汐,涨落有声");
  const [csvReport, setCsvReport] = useState<LexiconImportReport | null>(null);
  const [showImport, setShowImport] = useState(false);

  async function load(nextKind = kind, nextQ = q) {
    setErr("");
    try {
      const list = await listLexicon({
        kind: nextKind || undefined,
        q: nextQ || undefined,
        limit: 50,
      });
      setRows(list);
      setSelected(new Set());
    } catch (e) {
      setErr(e instanceof Error ? e.message : "加载失败");
      setRows([]);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!canEdit) {
      setErr(offline ? "OFFLINE_WRITE_BLOCKED · 离线不可写词库" : "LEXICON_FORBIDDEN · Viewer 不可编辑");
      return;
    }
    if (!term.trim()) {
      setErr("TERM_EMPTY · term 不能为空");
      return;
    }
    setErr("");
    setMsg("");
    setBusy(true);
    try {
      await createLexicon({ kind: createKind, term, body });
      setTerm("");
      setBody("");
      setMsg("已新增词条");
      await load();
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "新增失败");
    } finally {
      setBusy(false);
    }
  }

  async function onSaveEdit() {
    if (editId == null || !canEdit) return;
    setBusy(true);
    setErr("");
    try {
      await patchLexicon(editId, { term: editTerm, body: editBody });
      setEditId(null);
      setMsg("已保存");
      await load();
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "保存失败");
    } finally {
      setBusy(false);
    }
  }

  async function onDelete(id: number) {
    if (!canEdit) return;
    if (!window.confirm("确认删除该词条？")) return;
    setBusy(true);
    setErr("");
    try {
      await deleteLexicon(id);
      setMsg("已删除");
      await load();
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "删除失败");
    } finally {
      setBusy(false);
    }
  }

  async function onImportCsv() {
    if (!canEdit) {
      setErr(offline ? "OFFLINE_WRITE_BLOCKED · 离线不可写词库" : "LEXICON_FORBIDDEN · Viewer 不可导入");
      return;
    }
    setBusy(true);
    setErr("");
    setMsg("");
    try {
      const report = await importLexiconCsv(csvText);
      setCsvReport(report);
      setMsg(`导入完成 · ok=${report.ok_count} · fail=${report.fail_count}`);
      await load(kind, q);
      if (report.fail_count === 0) setShowImport(false);
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "导入失败");
    } finally {
      setBusy(false);
    }
  }

  function toggleRow(id: number) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function selectedText(): string {
    return rows
      .filter((r) => selected.has(r.id))
      .map((r) => r.term)
      .join(" ");
  }

  function onApplyBrief() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    writeLexiconApply("lyrics_brief", text, undefined, "append");
    setMsg("已准备插入歌词 brief · 正在打开歌词页");
    navigate("/lyrics");
  }

  function onReplaceBrief() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    writeLexiconApply("lyrics_brief", text, undefined, "replace");
    setMsg("已准备替换歌词 brief · 正在打开歌词页");
    navigate("/lyrics");
  }

  function onApplyGenerate() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    writeLexiconApply("generate_prompt", text, undefined, "append");
    setMsg("已准备插入生成参数 · 正在打开生成页");
    navigate("/generate");
  }

  function onReplaceGenerate() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    writeLexiconApply("generate_prompt", text, undefined, "replace");
    setMsg("已准备替换生成参数 · 正在打开生成页");
    navigate("/generate");
  }

  function onApplySection() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    if (!getProjectId()) {
      setErr("PROJECT_REQUIRED · 请先打开工程再插入当前段");
      return;
    }
    writeLexiconApply("lyrics_section", text, 0, "append");
    setMsg("已准备插入当前段 · 正在打开歌词页");
    navigate("/lyrics");
  }

  function onReplaceSection() {
    const text = selectedText();
    if (!text) {
      setErr("请先勾选要插入的词条");
      return;
    }
    if (!getProjectId()) {
      setErr("PROJECT_REQUIRED · 请先打开工程再替换当前段");
      return;
    }
    writeLexiconApply("lyrics_section", text, 0, "replace");
    setMsg("已准备替换当前段 · 正在打开歌词页");
    navigate("/lyrics");
  }

  async function onExpand() {
    if (!canEdit) {
      setErr(offline ? "OFFLINE_WRITE_BLOCKED · 离线不可扩写" : "LEXICON_FORBIDDEN");
      return;
    }
    if (!expandSeed.trim()) {
      setErr("SEED_EMPTY · seed 不能为空");
      return;
    }
    setBusy(true);
    setErr("");
    setMsg("");
    setCandidates([]);
    try {
      const { job_id } = await createJob({
        capability_id: "lexicon.expand",
        workspace_id: getWorkspaceId(),
        runtime: "cloud",
        input: { seed: expandSeed, kind: createKind, workspace_id: getWorkspaceId() },
      });
      let cur = await getJob(job_id);
      for (let i = 0; i < 40; i++) {
        if (cur.status === "succeeded" || cur.status === "failed" || cur.status === "cancelled") break;
        await new Promise((r) => setTimeout(r, 200));
        cur = await getJob(job_id);
      }
      if (cur.status !== "succeeded") {
        const code = String(cur.error_code || "");
        if (code === "LEXICON_RUNTIME_DISABLED") {
          setErr("LEXICON_RUNTIME_DISABLED · 未配置可用 LLM 运行时（禁止范文假成功）· 可手建词条后使用");
        } else if (code === "SEED_EMPTY") {
          setErr("SEED_EMPTY · seed 不能为空");
        } else {
          setErr(cur.error_code || "扩写失败");
        }
        return;
      }
      const terms = (cur.result?.terms as string[]) || [];
      setCandidates(terms);
      setCandPick(new Set(terms.map((_, i) => i)));
      setMsg(terms.length ? `扩写候选 ${terms.length} 条` : "无候选");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "扩写失败");
    } finally {
      setBusy(false);
    }
  }

  async function saveCandidates() {
    if (!canEdit) return;
    const terms = candidates.filter((_, i) => candPick.has(i));
    if (!terms.length) {
      setErr("请勾选要存入的候选");
      return;
    }
    setBusy(true);
    try {
      for (const t of terms) {
        await createLexicon({ kind: createKind, term: t, body: "AI 扩写" });
      }
      setCandidates([]);
      setMsg(`已存入 ${terms.length} 条`);
      await load();
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "存入失败");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel" data-testid="lexicon-page">
      <header style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div>
          <h1>词库</h1>
          <p className="sub">押韵 · 意象 · 曲风 · 提示词 · 可插入歌词/生成上下文</p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link className="btn" to="/lyrics">
            歌词
          </Link>
          <Link className="btn" to="/generate">
            生成
          </Link>
        </div>
      </header>

      {offline ? (
        <p className="banner" data-testid="lexicon-offline" style={{ color: "var(--warn, #fbbf24)" }}>
          离线：可浏览与检索；新增/编辑/删除/扩写暂不可用
        </p>
      ) : null}
      {wsRole === "viewer" ? (
        <p className="banner" data-testid="lexicon-viewer" style={{ color: "var(--warn, #fbbf24)" }}>
          Viewer 只读 · 不可编辑词库
        </p>
      ) : null}
      {err ? (
        <p data-testid="lexicon-error" style={{ color: "var(--danger)" }}>
          {err}
        </p>
      ) : null}
      {msg ? (
        <p data-testid="lexicon-msg" style={{ color: "var(--accent)" }}>
          {msg}
        </p>
      ) : null}

      <section data-testid="lexicon-toolbar" style={{ marginTop: 12 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "end" }}>
          <label>
            分类
            <select
              data-testid="lexicon-kind"
              value={kind}
              onChange={(e) => setKind(e.target.value as LexiconKind | "")}
              style={{ display: "block", marginTop: 4 }}
            >
              {KINDS.map((k) => (
                <option key={k.id || "all"} value={k.id}>
                  {k.label}
                </option>
              ))}
            </select>
          </label>
          <label style={{ flex: 1, minWidth: 160 }}>
            检索
            <input
              data-testid="lexicon-q"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="按词条/正文搜索"
              style={{ display: "block", width: "100%", marginTop: 4 }}
            />
          </label>
          <button type="button" className="btn" data-testid="lexicon-search" disabled={busy} onClick={() => void load(kind, q)}>
            搜索
          </button>
          <button
            type="button"
            className="btn primary"
            data-testid="lexicon-import-open"
            disabled={!canEdit || busy}
            onClick={() => {
              setShowImport(true);
              setCsvReport(null);
            }}
          >
            导入 CSV
          </button>
          <button
            type="button"
            className="btn primary"
            data-testid="lexicon-apply-brief"
            disabled={!selected.size}
            onClick={onApplyBrief}
          >
            插入 brief（{selected.size}）
          </button>
          <button
            type="button"
            className="btn"
            data-testid="lexicon-replace-brief"
            disabled={!selected.size}
            onClick={onReplaceBrief}
          >
            替换 brief
          </button>
          <button
            type="button"
            className="btn"
            data-testid="lexicon-apply-section"
            disabled={!selected.size}
            onClick={onApplySection}
          >
            插入当前段
          </button>
          <button
            type="button"
            className="btn"
            data-testid="lexicon-replace-section"
            disabled={!selected.size}
            onClick={onReplaceSection}
          >
            替换当前段
          </button>
          <button
            type="button"
            className="btn"
            data-testid="lexicon-apply-generate"
            disabled={!selected.size}
            onClick={onApplyGenerate}
          >
            用于生成
          </button>
          <button
            type="button"
            className="btn"
            data-testid="lexicon-replace-generate"
            disabled={!selected.size}
            onClick={onReplaceGenerate}
          >
            替换生成
          </button>
        </div>
      </section>

      {showImport ? (
        <section data-testid="lexicon-import" className="card" style={{ marginTop: 12, padding: 12 }}>
          <h3 style={{ marginTop: 0 }}>CSV 批量导入</h3>
          <p className="sub">表头 kind,term,body · 冲突跳过记 fail · ≤500 行</p>
          <textarea
            data-testid="lexicon-csv-text"
            value={csvText}
            onChange={(e) => setCsvText(e.target.value)}
            rows={6}
            style={{ width: "100%", marginTop: 8, fontFamily: "var(--mono, monospace)" }}
          />
          <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
            <button type="button" className="btn primary" data-testid="lexicon-import-go" disabled={busy} onClick={() => void onImportCsv()}>
              确认导入
            </button>
            <button type="button" className="btn" data-testid="lexicon-import-cancel" onClick={() => setShowImport(false)}>
              取消
            </button>
          </div>
          {csvReport ? (
            <div data-testid="lexicon-import-report" style={{ marginTop: 10 }}>
              <p className="sub">
                ok={csvReport.ok_count} · fail={csvReport.fail_count}
              </p>
              {csvReport.failures.length ? (
                <ul data-testid="lexicon-import-failures">
                  {csvReport.failures.map((f) => (
                    <li key={`${f.line}-${f.reason}`}>
                      line {f.line}: {f.reason}
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}
        </section>
      ) : null}

      {canEdit ? (
        <section data-testid="lexicon-create" style={{ marginTop: 16 }}>
          <h2 style={{ fontSize: 16 }}>新增词条</h2>
          <form onSubmit={onCreate}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <label>
                类型
                <select
                  data-testid="lexicon-create-kind"
                  value={createKind}
                  onChange={(e) => setCreateKind(e.target.value as LexiconKind)}
                  style={{ display: "block", marginTop: 4 }}
                >
                  {KINDS.filter((k) => k.id).map((k) => (
                    <option key={k.id} value={k.id}>
                      {k.label}
                    </option>
                  ))}
                </select>
              </label>
              <label style={{ flex: 1, minWidth: 140 }}>
                词条
                <input
                  data-testid="lexicon-create-term"
                  value={term}
                  onChange={(e) => setTerm(e.target.value)}
                  required
                  style={{ display: "block", width: "100%", marginTop: 4 }}
                />
              </label>
              <label style={{ flex: 1, minWidth: 140 }}>
                备注
                <input
                  data-testid="lexicon-create-body"
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  style={{ display: "block", width: "100%", marginTop: 4 }}
                />
              </label>
              <button type="submit" className="btn primary" data-testid="lexicon-create-submit" disabled={busy || !term.trim()}>
                新增
              </button>
            </div>
          </form>
        </section>
      ) : null}

      <section data-testid="lexicon-list" style={{ marginTop: 16 }}>
        <h2 style={{ fontSize: 16 }}>词条列表（{rows.length}）</h2>
        {!rows.length ? (
          <p className="sub" data-testid="lexicon-empty">
            暂无词条 · 可手建或使用 AI 扩写（需已配置 LLM）
          </p>
        ) : (
          <ul data-testid="lexicon-rows" style={{ listStyle: "none", padding: 0, margin: 0 }}>
            {rows.map((r) => (
              <li
                key={r.id}
                data-testid={`lexicon-row-${r.id}`}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  gap: 8,
                  padding: "10px 0",
                  borderTop: "1px solid var(--line)",
                  flexWrap: "wrap",
                }}
              >
                {editId === r.id ? (
                  <div style={{ flex: 1, display: "grid", gap: 8 }}>
                    <input data-testid="lexicon-edit-term" value={editTerm} onChange={(e) => setEditTerm(e.target.value)} />
                    <input data-testid="lexicon-edit-body" value={editBody} onChange={(e) => setEditBody(e.target.value)} />
                    <div style={{ display: "flex", gap: 8 }}>
                      <button type="button" className="btn primary" data-testid="lexicon-edit-save" onClick={() => void onSaveEdit()}>
                        保存
                      </button>
                      <button type="button" className="btn" onClick={() => setEditId(null)}>
                        取消
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <label style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                      <input
                        type="checkbox"
                        data-testid={`lexicon-check-${r.id}`}
                        checked={selected.has(r.id)}
                        onChange={() => toggleRow(r.id)}
                      />
                      <span>
                        <strong>{r.term}</strong>
                        <span className="sub"> · {KIND_LABEL[r.kind] || r.kind}</span>
                        {r.body ? <span className="sub"> — {r.body}</span> : null}
                      </span>
                    </label>
                    {canEdit ? (
                      <div style={{ display: "flex", gap: 8 }}>
                        <button
                          type="button"
                          className="btn"
                          data-testid={`lexicon-edit-${r.id}`}
                          onClick={() => {
                            setEditId(r.id);
                            setEditTerm(r.term);
                            setEditBody(r.body || "");
                          }}
                        >
                          编辑
                        </button>
                        <button type="button" className="btn" data-testid={`lexicon-del-${r.id}`} onClick={() => void onDelete(r.id)}>
                          删除
                        </button>
                      </div>
                    ) : null}
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      {canEdit ? (
        <section data-testid="lexicon-expand" style={{ marginTop: 16 }}>
          <h2 style={{ fontSize: 16 }}>AI 扩写</h2>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "end" }}>
            <label style={{ flex: 1, minWidth: 160 }}>
              seed
              <input
                data-testid="lexicon-expand-seed"
                value={expandSeed}
                onChange={(e) => setExpandSeed(e.target.value)}
                style={{ display: "block", width: "100%", marginTop: 4 }}
              />
            </label>
            <button
              type="button"
              className="btn"
              data-testid="lexicon-expand-run"
              disabled={busy || !expandSeed.trim()}
              onClick={() => void onExpand()}
            >
              扩写
            </button>
          </div>
          {candidates.length ? (
            <div data-testid="lexicon-candidates" style={{ marginTop: 12 }}>
              <ul style={{ listStyle: "none", padding: 0 }}>
                {candidates.map((t, i) => (
                  <li key={`${t}-${i}`}>
                    <label style={{ display: "flex", gap: 8 }}>
                      <input
                        type="checkbox"
                        checked={candPick.has(i)}
                        onChange={() => {
                          setCandPick((prev) => {
                            const next = new Set(prev);
                            if (next.has(i)) next.delete(i);
                            else next.add(i);
                            return next;
                          });
                        }}
                      />
                      {t}
                    </label>
                  </li>
                ))}
              </ul>
              <button type="button" className="btn primary" data-testid="lexicon-candidates-save" onClick={() => void saveCandidates()}>
                存入词库
              </button>
            </div>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
