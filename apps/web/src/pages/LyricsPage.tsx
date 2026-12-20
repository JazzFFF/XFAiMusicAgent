import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { acquireLock, createJob, getJob } from "../api/client";
import {
  getLyrics,
  putLyrics,
  searchLyrics,
  type LyricSection,
  type SearchHit,
} from "../api/lyrics";
import { appendLexiconText, consumeLexiconApply } from "../api/lexicon";
import {
  getPartnerCapabilities,
  partnerLyricImportDraft,
  partnerLyricSearch,
  type PartnerLyricHit,
} from "../api/partner";
import { isOnline } from "../offline/idb";
import { getProjectId, setProjectId } from "../state/session";

type Tab = "workshop" | "search";
type SearchScope = "workspace" | "partner";

function withDemoTiming(secs: LyricSection[]): LyricSection[] {
  let t = 0;
  return secs.map((s) => {
    const start = t;
    const dur = Math.max(8000, (s.text?.length || 20) * 120);
    t += dur;
    return { ...s, start_ms: start, end_ms: t };
  });
}

export function LyricsPage() {
  const pid = getProjectId();
  const [tab, setTab] = useState<Tab>("workshop");
  const [brief, setBrief] = useState("夜城、霓虹；中文；押韵 aabb");
  const [sections, setSections] = useState<LyricSection[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [highlightIdx, setHighlightIdx] = useState<number | null>(null);

  const [q, setQ] = useState("");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [searchTotal, setSearchTotal] = useState(0);
  const [searchScope, setSearchScope] = useState<SearchScope>("workspace");
  const [lyricSearchOn, setLyricSearchOn] = useState(false);
  const [partnerHits, setPartnerHits] = useState<PartnerLyricHit[]>([]);
  const [showRewrite, setShowRewrite] = useState(false);
  const [rwIndex, setRwIndex] = useState(0);
  const [rwInstr, setRwInstr] = useState("更口语一点，保留意象");

  useEffect(() => {
    if (!pid) return;
    void getLyrics(pid)
      .then((r) => setSections(r.sections || []))
      .catch((e) => setErr(e instanceof Error ? e.message : "加载失败"));
  }, [pid]);

  useEffect(() => {
    const apply = consumeLexiconApply(["lyrics_brief", "lyrics_section"]);
    if (!apply) return;
    const mode = apply.mode === "replace" ? "replace" : "append";
    if (apply.target === "lyrics_brief") {
      setBrief((prev) => (mode === "replace" ? apply.text : appendLexiconText(prev, apply.text)));
      setMsg(
        mode === "replace"
          ? `已从词库替换 brief：${apply.text}`
          : `已从词库追加到 brief：${apply.text}`,
      );
      return;
    }
    setSections((prev) => {
      if (!prev.length) {
        setMsg(`已从词库写入新段：${apply.text}`);
        return [{ section: "主歌 A", text: apply.text }];
      }
      const idx = Math.min(Math.max(apply.section_index ?? 0, 0), prev.length - 1);
      const next = prev.map((s, i) =>
        i === idx
          ? {
              ...s,
              text: mode === "replace" ? apply.text : appendLexiconText(s.text || "", apply.text),
            }
          : s,
      );
      setMsg(
        mode === "replace"
          ? `已从词库替换第 ${idx + 1} 段：${apply.text}`
          : `已从词库追加到第 ${idx + 1} 段：${apply.text}`,
      );
      return next;
    });
  }, []);

  async function generate() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!brief.trim()) return setErr("BRIEF_EMPTY · brief 不能为空");
    if (!isOnline()) return setErr("OFFLINE_AI_BLOCKED · 当前离线，无法发起 AI 生成");
    setErr("");
    setMsg("");
    setBusy(true);
    try {
      const { job_id } = await createJob({
        capability_id: "lyrics.generate",
        project_id: pid,
        runtime: "nvidia.nim",
        input: { brief },
      });
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 400));
        const j = await getJob(job_id);
        if (j.status === "succeeded") {
          const lyrics = (j.result.lyrics as LyricSection[]) || [];
          setSections(withDemoTiming(lyrics));
          setMsg("已生成，可采纳进工程（未采纳前为草稿）");
          setBusy(false);
          return;
        }
        if (j.status === "failed" || j.status === "cancelled") {
          const code = j.error_code || "JOB_FAILED";
          setErr(
            code === "LYRICS_RUNTIME_DISABLED"
              ? "LYRICS_RUNTIME_DISABLED · 未配置 LLM（禁止范文假成功）· 可手改后采纳"
              : `${code} · 生成失败`,
          );
          setBusy(false);
          return;
        }
      }
      setErr("JOB_FAILED · 等待超时");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    } finally {
      setBusy(false);
    }
  }

  async function rewrite() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!rwInstr.trim()) return setErr("BRIEF_EMPTY · 改写指令不能为空");
    if (!isOnline()) return setErr("OFFLINE_AI_BLOCKED · 当前离线");
    setBusy(true);
    setErr("");
    try {
      const { job_id } = await createJob({
        capability_id: "lyrics.rewrite",
        project_id: pid,
        runtime: "nvidia.nim",
        input: {
          instruction: rwInstr,
          section_index: rwIndex,
          sections,
        },
      });
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 400));
        const j = await getJob(job_id);
        if (j.status === "succeeded") {
          const lyrics = (j.result.lyrics as LyricSection[]) || [];
          if (lyrics.length) setSections(withDemoTiming(lyrics));
          else {
            // merge single-section fallback
            const next = sections.slice();
            if (next[rwIndex]) {
              next[rwIndex] = {
                ...next[rwIndex],
                text: `${next[rwIndex].text}\n（改写草稿）`,
              };
              setSections(next);
            }
          }
          setShowRewrite(false);
          setMsg("改写完成，请采纳以覆盖入库");
          setBusy(false);
          return;
        }
        if (j.status === "failed" || j.status === "cancelled") {
          setErr(j.error_code || "JOB_FAILED");
          setBusy(false);
          return;
        }
      }
      setErr("JOB_FAILED · 等待超时");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    } finally {
      setBusy(false);
    }
  }

  async function accept() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    setErr("");
    try {
      await acquireLock(pid);
      await putLyrics(pid, sections);
      setMsg("已采纳进工程 · 直接覆盖");
      const r = await getLyrics(pid);
      setSections(r.sections || []);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "采纳失败");
    }
  }

  useEffect(() => {
    void getPartnerCapabilities()
      .then((c) => setLyricSearchOn(c.lyric_search === "enabled"))
      .catch(() => setLyricSearchOn(false));
  }, []);

  async function doSearch() {
    setErr("");
    setPartnerHits([]);
    if (!q.trim()) {
      setErr("QUERY_EMPTY · 请输入关键词");
      setHits([]);
      return;
    }
    try {
      if (searchScope === "partner") {
        if (!lyricSearchOn) {
          setErr("PARTNER_LYRIC_DISABLED · 全网搜词未启用");
          return;
        }
        const res = await partnerLyricSearch(q.trim());
        setPartnerHits(res.items || []);
        setHits([]);
        setSearchTotal(res.total || 0);
        setMsg(res.total ? `全网 ${res.total} 条` : "无结果");
        return;
      }
      const res = await searchLyrics({ q, scope: "workspace" });
      setHits(res.items);
      setSearchTotal(res.total);
      if (!res.items.length) setMsg("无结果");
      else setMsg(`共 ${res.total} 条`);
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
    }
  }

  async function importPartnerDraft(hit: PartnerLyricHit) {
    if (!pid) {
      setErr("PROJECT_REQUIRED · 请先打开工程");
      return;
    }
    setErr("");
    try {
      await acquireLock(pid);
      const res = await partnerLyricImportDraft({
        project_id: pid,
        partner_lyric_id: hit.partner_lyric_id,
        title: hit.title,
        sections: hit.sections,
        snippet: hit.snippet,
      });
      setSections(res.sections || []);
      setTab("workshop");
      setMsg(res.message || "已导入为草稿 · 不覆盖已采纳（需再次采纳）");
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
    }
  }

  function openHit(h: SearchHit) {
    setProjectId(h.project_id);
    setTab("workshop");
    setHighlightIdx(h.section_index);
    void getLyrics(h.project_id).then((r) => setSections(r.sections || []));
    setMsg(`已从搜词跳转 · ${h.project_name} · ${h.section}`);
  }

  return (
    <div className="side">
      <div className="panel">
        <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2 style={{ margin: 0 }}>歌词</h2>
            <p className="sub">工程写词工坊 · 生成/改写后直接覆盖采纳 · 自有搜词</p>
          </div>
          <Link to="/studio" className="btn">
            ← 制作台
          </Link>
        </div>

        <div className="row" style={{ marginBottom: 12, gap: 8 }}>
          <button
            type="button"
            className={`btn ${tab === "workshop" ? "primary" : ""}`}
            onClick={() => setTab("workshop")}
          >
            工坊
          </button>
          <button
            type="button"
            className={`btn ${tab === "search" ? "primary" : ""}`}
            onClick={() => setTab("search")}
          >
            搜词
          </button>
        </div>

        {err ? <p className="err">{err}</p> : null}
        {msg ? <p className="tag ok">{msg}</p> : null}

        {tab === "search" ? (
          <>
            <div className="row" style={{ marginBottom: 8, gap: 8 }}>
              <button
                type="button"
                className={`btn ${searchScope === "workspace" ? "primary" : ""}`}
                data-testid="lyrics-scope-workspace"
                onClick={() => {
                  setSearchScope("workspace");
                  setPartnerHits([]);
                }}
              >
                工作区
              </button>
              <button
                type="button"
                className={`btn ${searchScope === "partner" ? "primary" : ""}`}
                data-testid="lyrics-scope-partner"
                onClick={() => setSearchScope("partner")}
              >
                全网搜词
              </button>
            </div>
            <div className="row" style={{ marginBottom: 12 }}>
              <input
                className="xf-input"
                placeholder={searchScope === "partner" ? "全网正版搜词…" : "搜索已采纳歌词…"}
                value={q}
                onChange={(e) => setQ(e.target.value)}
                data-testid="lyrics-search-q"
              />
              <button type="button" className="btn primary" onClick={() => void doSearch()} data-testid="lyrics-search-run">
                搜词
              </button>
              <button
                type="button"
                className="btn"
                data-testid="lyrics-partner-search"
                disabled={!lyricSearchOn}
                title={lyricSearchOn ? "全网搜词" : "PARTNER_LYRIC_DISABLED"}
                onClick={() => {
                  setSearchScope("partner");
                  void doSearch();
                }}
              >
                全网搜词
              </button>
            </div>
            {!lyricSearchOn ? (
              <p className="sub" data-testid="partner-lyric-disabled">
                PARTNER_LYRIC_DISABLED · 全网搜词未启用（LEGAL）
              </p>
            ) : (
              <p className="sub">命中 {searchTotal}</p>
            )}
            {searchScope === "partner" ? (
              partnerHits.length === 0 ? (
                <div className="card" style={{ textAlign: "center", padding: 24 }}>
                  <h3>无结果 / 尚未搜索</h3>
                  <p className="sub">全网结果不与工作区混标</p>
                </div>
              ) : (
                <ul style={{ listStyle: "none", padding: 0 }} data-testid="partner-lyric-hits">
                  {partnerHits.map((h) => (
                    <li key={h.partner_lyric_id} style={{ marginBottom: 8 }}>
                      <div className="card" style={{ padding: 12 }}>
                        <strong>
                          {h.title} · {h.artist}
                        </strong>
                        <div className="sub">{h.snippet}</div>
                        <button
                          type="button"
                          className="btn primary"
                          style={{ marginTop: 8 }}
                          data-testid="lyrics-import-draft"
                          onClick={() => void importPartnerDraft(h)}
                        >
                          导入为草稿
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )
            ) : hits.length === 0 ? (
              <div className="card" style={{ textAlign: "center", padding: 24 }}>
                <h3>无结果 / 尚未搜索</h3>
                <p className="sub">换关键词，或先在工坊生成并采纳。</p>
              </div>
            ) : (
              <ul style={{ listStyle: "none", padding: 0 }}>
                {hits.map((h, i) => (
                  <li key={`${h.project_id}-${h.section_index}-${i}`} style={{ marginBottom: 8 }}>
                    <button type="button" className="btn" style={{ width: "100%", textAlign: "left" }} onClick={() => openHit(h)}>
                      <strong>
                        {h.project_name} · {h.section}
                      </strong>
                      <div className="sub">{h.snippet}</div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </>
        ) : !pid ? (
          <div className="card" style={{ textAlign: "center", padding: 32 }}>
            <h3>未选择工程</h3>
            <p className="sub">PROJECT_REQUIRED · 请先打开工程后再写词</p>
            <Link to="/projects" className="btn primary">
              去工程列表
            </Link>
          </div>
        ) : (
          <>
            {!sections.length ? (
              <div className="card" style={{ textAlign: "center", padding: 32, marginBottom: 12 }}>
                <h3>尚无歌词</h3>
                <p className="sub">用 AI 生成，或在下方手填段落后采纳（直接覆盖）。</p>
                <button type="button" className="btn primary" disabled={busy} onClick={() => void generate()}>
                  用 AI 生成
                </button>
              </div>
            ) : null}

            <label className="sub">Brief</label>
            <textarea
              className="xf-input"
              data-testid="lyrics-brief"
              value={brief}
              onChange={(e) => setBrief(e.target.value)}
              rows={3}
              style={{ width: "100%", marginBottom: 8 }}
            />
            <div className="row" style={{ marginBottom: 12 }}>
              <button type="button" className="btn primary" disabled={busy} onClick={() => void generate()}>
                生成全歌词
              </button>
              <button
                type="button"
                className="btn"
                disabled={busy || !sections.length}
                onClick={() => setShowRewrite(true)}
              >
                按段改写
              </button>
              <button type="button" className="btn primary" disabled={busy} onClick={() => void accept()}>
                采纳进工程
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setSections((prev) =>
                    prev.length
                      ? prev
                      : withDemoTiming([
                          { section: "主歌 A", text: "霓虹在雨里碎成光，脚步把夜色量。" },
                          { section: "副歌", text: "别回头，灯火都在你这边；心跳是未写完的和弦。" },
                          { section: "主歌 B", text: "巷口的风学会了你的名字，低声又响起。" },
                        ]),
                  );
                  setMsg("已填入手改示范段（未采纳）");
                }}
              >
                填入手改示范
              </button>
            </div>

            {showRewrite ? (
              <div className="card" style={{ marginBottom: 12, padding: 12 }}>
                <h3 style={{ marginTop: 0 }}>按段改写</h3>
                <select
                  className="xf-input"
                  value={rwIndex}
                  onChange={(e) => setRwIndex(Number(e.target.value))}
                >
                  {sections.map((s, i) => (
                    <option key={i} value={i}>
                      {s.section}（第 {i + 1} 段）
                    </option>
                  ))}
                </select>
                <textarea
                  className="xf-input"
                  style={{ marginTop: 8 }}
                  rows={2}
                  value={rwInstr}
                  onChange={(e) => setRwInstr(e.target.value)}
                />
                <div className="row" style={{ marginTop: 8 }}>
                  <button type="button" className="btn" onClick={() => setShowRewrite(false)}>
                    取消
                  </button>
                  <button type="button" className="btn primary" disabled={busy} onClick={() => void rewrite()}>
                    提交改写
                  </button>
                </div>
              </div>
            ) : null}

            <table className="table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>段落</th>
                  <th>歌词</th>
                  <th>时间</th>
                </tr>
              </thead>
              <tbody>
                {sections.map((s, i) => (
                  <tr
                    key={i}
                    style={
                      highlightIdx === i
                        ? { background: "rgba(34, 211, 238, 0.12)" }
                        : undefined
                    }
                  >
                    <td>{i + 1}</td>
                    <td>
                      <input
                        className="xf-input"
                        value={s.section}
                        onChange={(e) => {
                          const next = sections.slice();
                          next[i] = { ...s, section: e.target.value };
                          setSections(next);
                        }}
                      />
                    </td>
                    <td>
                      <textarea
                        className="xf-input"
                        rows={2}
                        value={s.text}
                        onChange={(e) => {
                          const next = sections.slice();
                          next[i] = { ...s, text: e.target.value };
                          setSections(next);
                        }}
                      />
                    </td>
                    <td className="sub">
                      {s.start_ms != null
                        ? `${Math.floor(Number(s.start_ms) / 1000)}s`
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </div>
    </div>
  );
}
