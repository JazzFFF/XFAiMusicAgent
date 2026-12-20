import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getProject, getToken, getWorkspaceId } from "../api/client";
import {
  adoptTitle,
  cancelPipeline,
  driveSnapshot,
  getAlign,
  getPipeline,
  groovePadUrl,
  listGrooves,
  patchCreative,
  putAlign,
  runArrange,
  startPipeline,
  suggestTitle,
  vocalProbe,
  type PipelineStatus,
} from "../api/create";
import { getProjectId } from "../state/session";
import "./CreatePage.css";

type Tab = "pipe" | "title" | "key" | "drive" | "arrange" | "align" | "vocal";

export function CreatePage() {
  const ws = getWorkspaceId();
  const pid = getProjectId();
  const [tab, setTab] = useState<Tab>("pipe");
  const [brief, setBrief] = useState("雨夜城市，疏离感，电子流行");
  const [durationMode, setDurationMode] = useState<"auto" | "explicit">("auto");
  const [goal, setGoal] = useState(180);
  const [wantLyrics, setWantLyrics] = useState(true);
  const [wantVocals, setWantVocals] = useState(false);
  const [pipe, setPipe] = useState<PipelineStatus | null>(null);
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState("");

  const [cands, setCands] = useState<{ title: string; theme_line: string }[]>([]);
  const [picked, setPicked] = useState(0);
  const [key, setKey] = useState("Am");
  const [bpm, setBpm] = useState(96);
  const [groove, setGroove] = useState("four-on-floor");
  const [grooves, setGrooves] = useState<{ id: string; label: string }[]>([]);
  const [driveOn, setDriveOn] = useState(true);
  const [snapId, setSnapId] = useState("");
  const [layers, setLayers] = useState<{ role: string; status: string; error_code?: string | null }[]>([]);
  const [alignRows, setAlignRows] = useState<
    { lyric_section_id: string; form_section_id: string; start_ms?: number }[]
  >([]);
  const [vocalAvail, setVocalAvail] = useState<boolean | null>(null);
  const [vocalCode, setVocalCode] = useState("");

  useEffect(() => {
    void listGrooves().then((g) => setGrooves(g.map((x) => ({ id: x.id, label: x.label }))));
    if (pid) {
      void getProject(pid).then((p) => {
        setKey(p.key);
        setBpm(p.bpm);
      });
      void getAlign(pid).then((a) => {
        if (a.mappings?.length) setAlignRows(a.mappings);
        else
          setAlignRows([
            { lyric_section_id: "主歌 A", form_section_id: "Verse", start_ms: 0 },
            { lyric_section_id: "副歌", form_section_id: "Chorus", start_ms: 48000 },
          ]);
      });
    }
    void vocalProbe(ws).then((v) => {
      setVocalAvail(v.available);
      setVocalCode(v.code || "");
    });
  }, [pid, ws]);

  useEffect(() => {
    if (!pipe?.pipeline_id) return;
    if (pipe.status === "succeeded" || pipe.status === "failed" || pipe.status === "cancelled") return;
    const t = setInterval(() => {
      void getPipeline(pipe.pipeline_id).then(setPipe);
    }, 1200);
    return () => clearInterval(t);
  }, [pipe?.pipeline_id, pipe?.status]);

  async function onStartPipe() {
    setErr("");
    setNotice("");
    if (!pid) {
      setErr("请先在工程页选择工程");
      return;
    }
    try {
      let constraints: Record<string, unknown> | undefined;
      if (driveOn) {
        const snap = await driveSnapshot(ws, {
          project_id: pid,
          key,
          bpm,
          groove,
        });
        constraints = snap;
        setSnapId(String(snap.constraint_snapshot_id || ""));
      }
      const r = await startPipeline(ws, {
        project_id: pid,
        brief,
        duration_mode: durationMode,
        goal_duration_sec: durationMode === "explicit" ? goal : undefined,
        want_lyrics: wantLyrics,
        skip_lyrics_if_unavailable: true,
        want_vocals: wantVocals,
        constraints,
        key,
        bpm,
        groove,
      });
      const st = await getPipeline(r.pipeline_id);
      setPipe(st);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    }
  }

  const stepMap = Object.fromEntries((pipe?.steps || []).map((s) => [s.name, s]));

  return (
    <div className="create-page">
      <div className="create-demo">
        {(
          [
            ["pipe", "流水线"],
            ["title", "命题"],
            ["key", "调·BPM·律动"],
            ["drive", "约束生成"],
            ["arrange", "编曲分层"],
            ["align", "词曲对齐"],
            ["vocal", "人声"],
          ] as [Tab, string][]
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={tab === id ? "on" : ""}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {err ? <p className="create-tip err">{err}</p> : null}
      {notice ? <p className="create-tip">{notice}</p> : null}

      {tab === "pipe" && (
        <section className="create-screen">
          <p className="create-eyebrow">FULL-DUR · PIPE-STUDIO · VOCAL</p>
          <h1>一键完整成片</h1>
          <p className="create-lede">
            时长由你指定，或按曲式/段数与成片结果自然决定。乐理约束可注入 · AI 模拟人声可选。不做假循环凑分钟，不标真人。
          </p>
          {!pipe ? (
            <div className="create-card">
              <label>
                Brief
                <textarea value={brief} onChange={(e) => setBrief(e.target.value)} />
              </label>
              <label>
                成片时长
                <select
                  value={durationMode === "auto" ? "auto" : String(goal)}
                  onChange={(e) => {
                    const v = e.target.value;
                    if (v === "auto") {
                      setDurationMode("auto");
                    } else {
                      setDurationMode("explicit");
                      setGoal(Number(v) || 180);
                    }
                  }}
                >
                  <option value="auto">自动（按结构 / 成片自然时长）★默认</option>
                  <option value={120}>指定 · 2:00</option>
                  <option value={180}>指定 · 3:00</option>
                  <option value={240}>指定 · 4:00</option>
                  <option value={300}>指定 · 5:00</option>
                  <option value={16}>指定 · 0:16（短链）</option>
                </select>
              </label>
              <div className="create-switch">
                <span>需要歌词</span>
                <button type="button" className="btn" onClick={() => setWantLyrics((v) => !v)}>
                  {wantLyrics ? "开" : "关"}
                </button>
              </div>
              <div className="create-switch">
                <div>
                  <strong>用乐理约束生成</strong>
                  <div style={{ fontSize: 12, opacity: 0.7 }}>写入 constraint_snapshot_id</div>
                </div>
                <button type="button" className="btn" onClick={() => setDriveOn((v) => !v)}>
                  {driveOn ? "ON" : "OFF"}
                </button>
              </div>
              <div className="create-switch">
                <div>
                  <strong>AI 模拟人声</strong>
                  <div style={{ fontSize: 12, opacity: 0.7 }}>
                    {vocalAvail === false
                      ? `无钥将拦截 · ${vocalCode || "VOCAL_UNAVAILABLE"}`
                      : "有钥 LIVE · 无钥诚实拦截"}
                  </div>
                </div>
                <button type="button" className="btn" onClick={() => setWantVocals((v) => !v)}>
                  {wantVocals ? "ON" : "OFF"}
                </button>
              </div>
              {driveOn && snapId ? (
                <p className="create-tip">
                  快照预览 <code>{snapId}</code> · key {key} · {bpm} BPM
                </p>
              ) : null}
              <button type="button" className="btn primary" onClick={() => void onStartPipe()}>
                开始创作
              </button>
            </div>
          ) : null}

          {pipe && (
            <div className="create-card">
              <div className="create-steps">
                {["lyric", "audio_segments", "stitch", "vocal", "ingest"].map((name) => {
                  const s = stepMap[name];
                  const st = s?.status || "pending";
                  return (
                    <div
                      key={name}
                      className={
                        st === "done" ? "done" : st === "running" || st === "skipped" ? "on" : ""
                      }
                    >
                      {name}
                      <div style={{ fontSize: 10, opacity: 0.7 }}>{st}</div>
                    </div>
                  );
                })}
              </div>
              <div className="create-bar">
                <i style={{ width: `${pipe.progress || 0}%` }} />
              </div>
              <p>
                状态 <b>{pipe.status}</b>
                {pipe.input_echo?.duration_mode === "explicit" && pipe.goal_duration_sec
                  ? ` · 指定目标 ${pipe.goal_duration_sec}s`
                  : " · 自动时长"}
                {pipe.output_duration_ms
                  ? ` · 成片 ${(pipe.output_duration_ms / 1000).toFixed(1)}s`
                  : ""}
              </p>
              {pipe.input_echo ? (
                <p className="create-tip">
                  echo mode=
                  <code>{pipe.input_echo.duration_mode || "auto"}</code>
                  {" · enforce="}
                  <code>{String(!!pipe.input_echo.duration_enforce)}</code>
                  {" · want_vocals="}
                  <code>{String(pipe.input_echo.want_vocals)}</code>
                  {" · constraints="}
                  <code>{String(pipe.input_echo.has_constraints)}</code>
                  {pipe.input_echo.constraint_snapshot_id
                    ? ` · ${pipe.input_echo.constraint_snapshot_id}`
                    : ""}
                </p>
              ) : null}
              {pipe.status === "succeeded" && (
                <p className="create-tip">
                  成片就绪
                  {pipe.output_duration_ms
                    ? ` · 实际 ${(pipe.output_duration_ms / 1000).toFixed(1)}s`
                    : ""}
                  {pipe.input_echo?.duration_mode === "explicit" && pipe.goal_duration_sec
                    ? ` · 对照目标 ${pipe.goal_duration_sec}s`
                    : ""}
                  {pipe.vocal_asset_id ? ` · vocals #${pipe.vocal_asset_id}` : ""}
                  {pipe.track_id ? ` · track #${pipe.track_id}` : ""}
                  {" · "}
                  <Link to="/now-playing">正在播放</Link>
                </p>
              )}
              {pipe.error_code && (
                <p className="create-tip err">
                  {pipe.error_message} <code>{pipe.error_code}</code>
                  {pipe.error_code === "PIPE_VOCAL_BLOCKED" ? (
                    <>
                      {" "}
                      <button
                        type="button"
                        className="btn"
                        onClick={() => {
                          setWantVocals(false);
                          setPipe(null);
                        }}
                      >
                        关闭人声重试
                      </button>
                    </>
                  ) : null}
                </p>
              )}
              {pipe.status === "running" || pipe.status === "queued" ? (
                <button
                  type="button"
                  className="btn"
                  onClick={() =>
                    void cancelPipeline(pipe.pipeline_id).then(() =>
                      getPipeline(pipe.pipeline_id).then(setPipe),
                    )
                  }
                >
                  取消
                </button>
              ) : (
                <button type="button" className="btn" onClick={() => setPipe(null)}>
                  再来一次
                </button>
              )}
            </div>
          )}
        </section>
      )}

      {tab === "title" && (
        <section className="create-screen">
          <p className="create-eyebrow">TITLE</p>
          <h1>AI 命题</h1>
          <div className="create-card">
            <textarea value={brief} onChange={(e) => setBrief(e.target.value)} />
            <button
              type="button"
              className="btn primary"
              onClick={() =>
                void suggestTitle(ws, brief)
                  .then((r) => {
                    setCands(r.candidates);
                    setPicked(0);
                  })
                  .catch((e) => setErr(String(e.message || e)))
              }
            >
              生成命题
            </button>
          </div>
          {cands.map((c, i) => (
            <button
              key={c.title}
              type="button"
              className={`create-cand ${i === picked ? "on" : ""}`}
              onClick={() => setPicked(i)}
            >
              <strong>{c.title}</strong>
              <span>{c.theme_line}</span>
            </button>
          ))}
          {cands.length > 0 && (
            <button
              type="button"
              className="btn primary"
              onClick={() => {
                if (!pid) return setErr("请先选择工程");
                const c = cands[picked];
                void adoptTitle(ws, { project_id: pid, title: c.title, theme_line: c.theme_line })
                  .then((p) => setNotice(`已采纳：${p.name}`))
                  .catch((e) => setErr(String(e.message || e)));
              }}
            >
              采纳到工程
            </button>
          )}
        </section>
      )}

      {tab === "key" && (
        <section className="create-screen">
          <p className="create-eyebrow">KEYBPM · GROOVE</p>
          <h1>调 · BPM · 律动</h1>
          <div className="create-card create-row">
            <label>
              调性
              <select value={key} onChange={(e) => setKey(e.target.value)}>
                {["Am", "C", "F#m", "Dm", "G"].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              BPM
              <input type="number" value={bpm} onChange={(e) => setBpm(Number(e.target.value) || 120)} />
            </label>
            <label>
              律动
              <select value={groove} onChange={(e) => setGroove(e.target.value)}>
                {(grooves.length ? grooves : [{ id: groove, label: groove }]).map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <button
            type="button"
            className="btn"
            onClick={() => {
              const a = new Audio(groovePadUrl(groove) + (getToken() ? "" : ""));
              // pad endpoint needs auth — use fetch blob
              void fetch(groovePadUrl(groove), {
                headers: { Authorization: `Bearer ${getToken() || ""}` },
              })
                .then((r) => r.blob())
                .then((b) => {
                  const url = URL.createObjectURL(b);
                  const audio = new Audio(url);
                  void audio.play();
                })
                .catch((e) => setErr(String(e)));
            }}
          >
            试听律动垫
          </button>
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              if (!pid) return setErr("请先选择工程");
              void patchCreative(pid, { key, bpm, groove_id: groove })
                .then(() => setNotice("已写入工程"))
                .catch((e) => setErr(String(e.message || e)));
            }}
          >
            写入工程
          </button>
        </section>
      )}

      {tab === "drive" && (
        <section className="create-screen">
          <p className="create-eyebrow">DRIVE</p>
          <h1>用乐理约束生成</h1>
          <div className="create-card">
            <div className="create-switch">
              <span>注入 Form + Harmony + Melody</span>
              <button type="button" className="btn" onClick={() => setDriveOn((v) => !v)}>
                {driveOn ? "ON" : "OFF"}
              </button>
            </div>
            {snapId ? (
              <p className="create-tip">
                快照 <code>{snapId}</code>
              </p>
            ) : (
              <p className="create-tip">关闭时流水线不带 constraints；开启后写入 constraint_snapshot_id。</p>
            )}
            <button
              type="button"
              className="btn primary"
              onClick={() => {
                if (!pid) return setErr("请先选择工程");
                if (!driveOn) {
                  setSnapId("");
                  setNotice("未约束模式");
                  return;
                }
                void driveSnapshot(ws, { project_id: pid, key, bpm, groove })
                  .then((s) => {
                    setSnapId(String(s.constraint_snapshot_id || ""));
                    setNotice("已生成约束快照");
                  })
                  .catch((e) => setErr(String(e.message || e)));
              }}
            >
              约束快照
            </button>
          </div>
        </section>
      )}

      {tab === "arrange" && (
        <section className="create-screen">
          <p className="create-eyebrow">ARRANGE</p>
          <h1>编曲分层</h1>
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              if (!pid) return setErr("请先选择工程");
              void runArrange(ws, {
                project_id: pid,
                layers: ["drums", "bass", "lead"],
                brief,
              })
                .then((r) => setLayers(r.layers))
                .catch((e) => setErr(String(e.message || e)));
            }}
          >
            生成分层
          </button>
          <div className="create-card">
            {(layers.length
              ? layers
              : [
                  { role: "drums", status: "—" },
                  { role: "bass", status: "—" },
                  { role: "lead", status: "—" },
                ]
            ).map((l) => (
              <div key={l.role} className="create-layer">
                <span>{l.role}</span>
                <span className={l.status === "ready" ? "ok" : l.error_code ? "bad" : ""}>
                  {l.error_code || l.status}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === "align" && (
        <section className="create-screen">
          <p className="create-eyebrow">ALIGN</p>
          <h1>词曲粗对齐</h1>
          <div className="create-card" style={{ overflow: "auto" }}>
            <table className="create-map">
              <thead>
                <tr>
                  <th>歌词段</th>
                  <th>曲式段</th>
                  <th>start_ms</th>
                </tr>
              </thead>
              <tbody>
                {alignRows.map((r, i) => (
                  <tr key={i}>
                    <td>{r.lyric_section_id}</td>
                    <td>{r.form_section_id}</td>
                    <td>{r.start_ms ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button
            type="button"
            className="btn primary"
            onClick={() => {
              if (!pid) return setErr("请先选择工程");
              void putAlign(pid, alignRows)
                .then(() => setNotice("对齐已保存"))
                .catch((e) => setErr(String(e.message || e)));
            }}
          >
            保存映射
          </button>
        </section>
      )}

      {tab === "vocal" && (
        <section className="create-screen">
          <p className="create-eyebrow">VOCAL</p>
          <h1>AI 模拟人声</h1>
          <div className="create-card">
            {vocalAvail === false ? (
              <p className="create-tip err">
                当前无人声运行时。技术码 <code>{vocalCode || "VOCAL_UNAVAILABLE"}</code>
                。可继续器乐流水线。不标真人。
              </p>
            ) : vocalAvail ? (
              <p className="create-tip">人声路径可用（Mureka）。生成将走带词歌曲接口。</p>
            ) : (
              <p className="create-tip">探测中…</p>
            )}
            <button type="button" className="btn" disabled={!vocalAvail}>
              生成人声
            </button>
            <button type="button" className="btn primary" onClick={() => setTab("pipe")}>
              仅生成伴奏
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
