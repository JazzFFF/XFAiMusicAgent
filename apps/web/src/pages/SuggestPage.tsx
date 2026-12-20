import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { acquireLock, createJob, getJob } from "../api/client";
import {
  getForm,
  getMidi,
  midiExportUrl,
  putForm,
  putMidi,
  type ChordRow,
  type FormSection,
  type NoteRow,
} from "../api/suggest";
import { getToken } from "../api/client";
import { playHarmonyPad, stopHarmonyPad } from "../lib/harmonyPad";
import { getProjectId } from "../state/session";

const DEMO_FORM: FormSection[] = [
  { label: "Intro", bars: 8 },
  { label: "Verse", bars: 16 },
  { label: "Pre", bars: 8 },
  { label: "Chorus", bars: 16 },
  { label: "Outro", bars: 8 },
];

const DEMO_CHORDS: ChordRow[] = [
  { symbol: "Am", start_bar: 0, duration_bars: 2 },
  { symbol: "F", start_bar: 2, duration_bars: 2 },
  { symbol: "C", start_bar: 4, duration_bars: 2 },
  { symbol: "G", start_bar: 6, duration_bars: 2 },
];

const DEMO_NOTES: NoteRow[] = [
  { pitch: "A4", start_tick: 0, duration: 480 },
  { pitch: "C5", start_tick: 480, duration: 480 },
  { pitch: "E5", start_tick: 960, duration: 960 },
];

function pitchToNum(p: string | number): number {
  if (typeof p === "number") return p;
  const m = String(p).match(/^([A-G])(#|b)?(\d+)$/i);
  if (!m) return 60;
  const names: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  let n = names[m[1].toUpperCase()] ?? 0;
  if (m[2] === "#") n += 1;
  if (m[2] === "b") n -= 1;
  return (Number(m[3]) + 1) * 12 + n;
}

function numToPitch(n: number): string {
  const names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
  const octave = Math.floor(n / 12) - 1;
  return `${names[((n % 12) + 12) % 12]}${octave}`;
}

export function SuggestPage() {
  const pid = getProjectId();
  const [formDraft, setFormDraft] = useState<FormSection[]>([]);
  const [formStored, setFormStored] = useState<FormSection[]>([]);
  const [formEdit, setFormEdit] = useState<FormSection[]>([]);
  const [editIdx, setEditIdx] = useState(0);
  const [chords, setChords] = useState<ChordRow[]>([]);
  const [harmonyStr, setHarmonyStr] = useState("");
  const [notes, setNotes] = useState<NoteRow[]>([]);
  const [rollDraft, setRollDraft] = useState<NoteRow[]>([]);
  const [rollSel, setRollSel] = useState(0);
  const [padStatus, setPadStatus] = useState("");
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    if (!pid) return;
    void getForm(pid)
      .then((r) => {
        const secs = r.sections || [];
        setFormStored(secs);
        setFormEdit(secs.map((s) => ({ ...s })));
      })
      .catch(() => undefined);
    void getMidi(pid, "harmony")
      .then((r) => {
        const c = (r.content?.chords as ChordRow[]) || [];
        setChords(c);
        setHarmonyStr(String(r.content?.harmony || ""));
      })
      .catch(() => undefined);
    void getMidi(pid, "melody")
      .then((r) => {
        const ns = ((r.content?.notes as NoteRow[]) || []);
        setNotes(ns);
        setRollDraft(ns.map((n) => ({ ...n })));
      })
      .catch(() => undefined);
    return () => stopHarmonyPad();
  }, [pid]);

  async function runSuggest(cap: "form.suggest" | "harmony.suggest" | "melody.suggest") {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!navigator.onLine) return setErr("OFFLINE_AI_BLOCKED · 当前离线，无法发起 AI 建议");
    setErr("");
    setMsg("");
    setBusy(cap);
    try {
      await acquireLock(pid);
      const { job_id } = await createJob({
        capability_id: cap,
        project_id: pid,
        runtime: "nvidia.nim",
        input: {},
      });
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 300));
        const j = await getJob(job_id);
        if (j.status === "succeeded") {
          if (cap === "form.suggest") {
            const secs = (j.result.sections as FormSection[]) || [];
            setFormDraft(secs.length ? secs : DEMO_FORM);
            setMsg("曲式草稿已生成（未采纳）");
          } else if (cap === "harmony.suggest") {
            const ch = (j.result.chords as ChordRow[]) || [];
            setChords(ch.length ? ch : DEMO_CHORDS);
            setHarmonyStr(String(j.result.harmony || "Am – F – C – G"));
            setMsg("和弦草稿已生成（未采纳）");
          } else {
            const ns = (j.result.notes as NoteRow[]) || [];
            const next = ns.length ? ns : DEMO_NOTES;
            setNotes(next);
            setRollDraft(next.map((n) => ({ ...n })));
            setMsg("旋律草稿已生成（未采纳）");
          }
          setBusy(null);
          return;
        }
        if (j.status === "failed" || j.status === "cancelled") {
          const code = j.error_code || "JOB_FAILED";
          setErr(
            code === "THEORY_RUNTIME_DISABLED"
              ? "THEORY_RUNTIME_DISABLED · 未配置 LLM（禁止范文假成功）· 可手改后采纳"
              : `${code} · 建议失败`,
          );
          setBusy(null);
          return;
        }
      }
      setErr("JOB_FAILED · 等待超时");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    } finally {
      setBusy(null);
    }
  }

  async function acceptForm() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    const sections = formDraft.length ? formDraft : formStored;
    if (!sections.length) return setErr("FORM_INVALID · 无曲式可采纳");
    setErr("");
    try {
      await acquireLock(pid);
      await putForm(pid, sections);
      setFormStored(sections);
      setFormEdit(sections.map((s) => ({ ...s })));
      setFormDraft([]);
      setMsg("已采纳曲式 · 直接覆盖");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "采纳失败");
    }
  }

  async function saveFormEdit() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!formEdit.length) return setErr("FORM_NOT_FOUND · 尚无曲式可编辑");
    for (const s of formEdit) {
      if (s.bars != null && Number(s.bars) < 1) {
        return setErr("FORM_INVALID · 段长须 ≥ 1");
      }
    }
    setErr("");
    try {
      await acquireLock(pid);
      await putForm(pid, formEdit);
      setFormStored(formEdit.map((s) => ({ ...s })));
      setMsg("已保存段长 · PUT form");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "保存失败");
    }
  }

  function cancelFormEdit() {
    setFormEdit(formStored.map((s) => ({ ...s })));
    setMsg("已取消段长编辑 · DB 未变");
  }

  async function acceptHarmony() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!chords.length && !harmonyStr.trim()) return setErr("HARMONY_INVALID · 无和弦可采纳");
    setErr("");
    try {
      await acquireLock(pid);
      await putMidi(pid, "harmony", {
        harmony: harmonyStr || chords.map((c) => c.symbol).join(" – "),
        chords,
      });
      setMsg("已采纳和弦 · kind=harmony");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "采纳失败");
    }
  }

  async function onPadPlay() {
    setErr("");
    const list =
      chords.length > 0
        ? chords
        : harmonyStr
            .split(/[-–·,\s]+/)
            .map((s) => s.trim())
            .filter(Boolean)
            .map((symbol) => ({ symbol }));
    const r = await playHarmonyPad(list);
    if (!r.ok) {
      if (r.code === "PAD_UNAVAILABLE") {
        setPadStatus("PAD_UNAVAILABLE · 无可听预览");
        setErr("PAD_UNAVAILABLE · 无可听预览");
      } else {
        setPadStatus("HARMONY_EMPTY · 无和弦");
        setErr("HARMONY_EMPTY · 无和弦可试听");
      }
      return;
    }
    setPadStatus(`播放中 · ${r.bufferSeconds.toFixed(2)}s · WebAudio`);
    setMsg("和弦垫试听中（不改资产）");
  }

  async function acceptMelody() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!notes.length) return setErr("MELODY_INVALID · notes 不能为空");
    setErr("");
    try {
      await acquireLock(pid);
      await putMidi(pid, "melody", { notes });
      setRollDraft(notes.map((n) => ({ ...n })));
      setMsg("已采纳旋律 · kind=melody");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "采纳失败");
    }
  }

  async function saveRoll() {
    if (!pid) return setErr("PROJECT_REQUIRED · 请先打开工程");
    if (!rollDraft.length) return setErr("MELODY_INVALID · notes 不能为空");
    setErr("");
    try {
      await acquireLock(pid);
      await putMidi(pid, "melody", { notes: rollDraft });
      setNotes(rollDraft.map((n) => ({ ...n })));
      setMsg("已保存卷帘 · PUT midi/melody");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "保存失败");
    }
  }

  function cancelRoll() {
    setRollDraft(notes.map((n) => ({ ...n })));
    setMsg("已取消卷帘 · DB 未变");
  }

  function bumpPitch(delta: number) {
    setRollDraft((prev) => {
      const next = prev.map((n) => ({ ...n }));
      const cur = next[rollSel];
      if (!cur) return prev;
      const p = pitchToNum(cur.pitch) + delta;
      cur.pitch = numToPitch(Math.max(24, Math.min(96, p)));
      return next;
    });
  }

  function deleteSelNote() {
    setRollDraft((prev) => prev.filter((_, i) => i !== rollSel));
    setRollSel(0);
  }

  async function downloadMid(kind: "harmony" | "melody") {
    if (!pid) return;
    const token = getToken();
    const res = await fetch(midiExportUrl(pid, kind), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      setErr(`导出失败 · ${res.status}`);
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${kind}.mid`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const formView = formDraft.length ? formDraft : formStored;
  const editSource = formStored.length ? formEdit : [];

  if (!pid) {
    return (
      <div className="panel" data-testid="suggest-page">
        <h1>乐理</h1>
        <div className="card" style={{ textAlign: "center", padding: 32 }}>
          <h3>未选择工程</h3>
          <p className="sub">PROJECT_REQUIRED · 请先打开工程后再请求建议</p>
          <Link to="/projects" className="btn primary">
            去工程列表
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="panel" data-testid="suggest-page">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h1 style={{ margin: 0 }}>乐理</h1>
          <p className="sub">建议采纳 · Wave9 拖段 / 垫试听 / 卷帘</p>
        </div>
        <Link to="/studio" className="btn">
          ← 制作台
        </Link>
      </div>
      {err ? (
        <p className="err" data-testid="suggest-error">
          {err}
        </p>
      ) : null}
      {msg ? (
        <p className="tag ok" data-testid="suggest-msg">
          {msg}
        </p>
      ) : null}

      <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))" }}>
        <div className="card" style={{ padding: 14 }} data-testid="form-card">
          <h3 style={{ marginTop: 0 }}>曲式</h3>
          {!formView.length ? (
            <p className="sub" data-testid="form-empty">
              尚未生成。可生成建议或填入示范后采纳。
            </p>
          ) : (
            <ul style={{ paddingLeft: 18, margin: "8px 0" }}>
              {formView.map((s, i) => (
                <li key={`${s.label}-${i}`}>
                  {s.label}
                  {s.bars != null ? ` · ${s.bars} bars` : ""}
                </li>
              ))}
            </ul>
          )}
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <button type="button" className="btn primary" disabled={!!busy} onClick={() => void runSuggest("form.suggest")}>
              生成建议
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setFormDraft(DEMO_FORM);
                setMsg("已填入曲式示范（未采纳）");
              }}
            >
              填入示范
            </button>
            <button type="button" className="btn primary" disabled={!formView.length} onClick={() => void acceptForm()}>
              采纳
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setFormDraft([]);
                setMsg("已取消曲式草稿");
              }}
            >
              取消
            </button>
          </div>

          <hr style={{ border: 0, borderTop: "1px solid var(--line)", margin: "14px 0" }} />
          <h4 style={{ margin: "0 0 8px" }} data-testid="form-edit-title">
            拖拽/改段长（已采纳）
          </h4>
          {!editSource.length ? (
            <p className="sub" data-testid="form-edit-empty">
              FORM_NOT_FOUND · 请先采纳曲式
            </p>
          ) : (
            <>
              <div className="row" style={{ gap: 6, flexWrap: "wrap", marginBottom: 8 }} data-testid="form-edit-rail">
                {formEdit.map((s, i) => (
                  <button
                    key={`${s.label}-${i}`}
                    type="button"
                    className="btn"
                    data-testid={`form-seg-${i}`}
                    style={{
                      flex: Math.max(1, Number(s.bars) || 1),
                      borderColor: i === editIdx ? "var(--accent)" : undefined,
                    }}
                    onClick={() => setEditIdx(i)}
                  >
                    {s.label}
                    <br />
                    {s.bars ?? "?"} bars
                  </button>
                ))}
              </div>
              <div className="row" style={{ gap: 8, alignItems: "center" }}>
                <label className="sub">选中段 bars</label>
                <input
                  className="xf-input"
                  data-testid="form-bars-input"
                  type="number"
                  min={1}
                  style={{ width: 88 }}
                  value={formEdit[editIdx]?.bars ?? 1}
                  onChange={(e) => {
                    const v = Number(e.target.value);
                    setFormEdit((prev) => {
                      const next = prev.map((x) => ({ ...x }));
                      if (next[editIdx]) next[editIdx].bars = v;
                      return next;
                    });
                  }}
                />
                <button type="button" className="btn primary" data-testid="form-edit-save" onClick={() => void saveFormEdit()}>
                  保存段长
                </button>
                <button type="button" className="btn" data-testid="form-edit-cancel" onClick={cancelFormEdit}>
                  取消编辑
                </button>
              </div>
            </>
          )}
        </div>

        <div className="card" style={{ padding: 14 }} data-testid="harmony-card">
          <h3 style={{ marginTop: 0 }}>和弦</h3>
          <input
            className="xf-input"
            value={harmonyStr}
            onChange={(e) => setHarmonyStr(e.target.value)}
            placeholder="Am – F – C – G"
          />
          {chords.length ? (
            <p className="sub" style={{ marginTop: 8 }}>
              {chords.map((c) => c.symbol).join(" · ")}
            </p>
          ) : (
            <p className="sub">尚未生成</p>
          )}
          <div className="row" style={{ gap: 8, flexWrap: "wrap", marginTop: 8 }}>
            <button type="button" className="btn primary" disabled={!!busy} onClick={() => void runSuggest("harmony.suggest")}>
              生成建议
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setChords(DEMO_CHORDS);
                setHarmonyStr("Am – F – C – G");
                setMsg("已填入和弦示范（未采纳）");
              }}
            >
              填入示范
            </button>
            <button type="button" className="btn primary" onClick={() => void acceptHarmony()}>
              采纳
            </button>
            <button type="button" className="btn" onClick={() => void downloadMid("harmony")}>
              导出 .mid
            </button>
          </div>
          <div className="row" style={{ gap: 8, flexWrap: "wrap", marginTop: 10 }}>
            <button type="button" className="btn primary" data-testid="harmony-pad-play" onClick={() => void onPadPlay()}>
              试听垫
            </button>
            <button
              type="button"
              className="btn"
              data-testid="harmony-pad-stop"
              onClick={() => {
                stopHarmonyPad();
                setPadStatus("已停止");
              }}
            >
              停止
            </button>
            <span className="sub" data-testid="harmony-pad-status">
              {padStatus || "就绪"}
            </span>
          </div>
        </div>

        <div className="card" style={{ padding: 14 }} data-testid="melody-card">
          <h3 style={{ marginTop: 0 }}>旋律 · 卷帘</h3>
          {!rollDraft.length ? (
            <p className="sub">尚未生成。可生成/示范后采纳，或在卷帘编辑已采纳音符。</p>
          ) : (
            <div data-testid="melody-roll" style={{ margin: "8px 0" }}>
              {rollDraft.map((n, i) => (
                <button
                  key={i}
                  type="button"
                  className="btn"
                  data-testid={`melody-note-${i}`}
                  style={{
                    margin: 2,
                    borderColor: i === rollSel ? "var(--accent)" : undefined,
                  }}
                  onClick={() => setRollSel(i)}
                >
                  {String(n.pitch)} · d={n.duration ?? "?"}
                </button>
              ))}
            </div>
          )}
          <div className="row" style={{ gap: 8, flexWrap: "wrap", marginTop: 8 }}>
            <button type="button" className="btn primary" disabled={!!busy} onClick={() => void runSuggest("melody.suggest")}>
              生成建议
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setNotes(DEMO_NOTES);
                setRollDraft(DEMO_NOTES.map((n) => ({ ...n })));
                setMsg("已填入旋律示范（未采纳）");
              }}
            >
              填入示范
            </button>
            <button type="button" className="btn primary" onClick={() => void acceptMelody()}>
              采纳
            </button>
            <button type="button" className="btn" onClick={() => void downloadMid("melody")}>
              导出 .mid
            </button>
          </div>
          <div className="row" style={{ gap: 8, flexWrap: "wrap", marginTop: 10 }}>
            <button type="button" className="btn" data-testid="melody-pitch-up" disabled={!rollDraft.length} onClick={() => bumpPitch(1)}>
              音高 +1
            </button>
            <button type="button" className="btn" data-testid="melody-note-del" disabled={!rollDraft.length} onClick={deleteSelNote}>
              删除选中
            </button>
            <button type="button" className="btn primary" data-testid="melody-roll-save" disabled={!rollDraft.length} onClick={() => void saveRoll()}>
              保存卷帘
            </button>
            <button type="button" className="btn" data-testid="melody-roll-cancel" onClick={cancelRoll}>
              取消卷帘
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
