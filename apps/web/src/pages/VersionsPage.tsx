import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  activateVariant,
  createVariant,
  fetchAssetArrayBuffer,
  getMergeKeys,
  listProjectAssets,
  listVariants,
  mergeVariants,
  type AudioAssetDto,
} from "../api/client";
import { AudioEngine } from "../audio/AudioEngine";
import { getProjectId } from "../state/session";

function PeaksLane({ peaks, label, color }: { peaks: number[]; label: string; color: string }) {
  return (
    <div className="ab-lane">
      <div className="ab-lane-label" style={{ color }}>
        {label}
      </div>
      <div className="ab-lane-wave">
        {peaks.length ? (
          <div className="peaks" style={{ color }}>
            {peaks.map((p, i) => (
              <i
                key={i}
                style={{
                  height: `${Math.max(8, p * 100)}%`,
                  background: color,
                }}
              />
            ))}
          </div>
        ) : (
          <span className="tag warn">无峰值 / 未加载</span>
        )}
      </div>
    </div>
  );
}

export function VersionsPage() {
  const pid = getProjectId();
  const engineRef = useRef<AudioEngine | null>(null);
  const [rows, setRows] = useState<Awaited<ReturnType<typeof listVariants>>>([]);
  const [a, setA] = useState<number | null>(null);
  const [b, setB] = useState<number | null>(null);
  const [listenSide, setListenSide] = useState<"A" | "B">("A");
  const [readyMap, setReadyMap] = useState<Record<number, boolean>>({});
  const [peaksA, setPeaksA] = useState<number[]>([]);
  const [peaksB, setPeaksB] = useState<number[]>([]);
  const [scrub, setScrub] = useState(0);
  const [timeLabel, setTimeLabel] = useState("00:00");
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [needUnlock, setNeedUnlock] = useState(true);
  const [compareReady, setCompareReady] = useState(false);
  const [mergeKeys, setMergeKeys] = useState<{ track_roles: string[]; sections: string[] }>({
    track_roles: ["master", "drums", "bass", "vocals", "other"],
    sections: [],
  });
  const [pickSources, setPickSources] = useState<Record<string, "a" | "b" | "">>({});
  const [pickEnabled, setPickEnabled] = useState<Record<string, boolean>>({});
  const [merging, setMerging] = useState(false);

  if (!engineRef.current) engineRef.current = new AudioEngine();

  async function reload() {
    if (!pid) return;
    const list = await listVariants(pid);
    setRows(list);
    const map: Record<number, boolean> = {};
    for (const v of list) {
      const assets = await listProjectAssets(pid, v.id);
      map[v.id] = Boolean(assets.find((x) => x.role === "master" && x.ready));
    }
    const globalAssets = await listProjectAssets(pid);
    const globalMaster = globalAssets.find((x) => x.role === "master" && x.ready);
    for (const v of list) {
      if (!map[v.id] && globalMaster) map[v.id] = true;
    }
    setReadyMap(map);
  }

  useEffect(() => {
    void reload().catch((e: Error) => setErr(e.message));
    if (pid) {
      void getMergeKeys(pid)
        .then((k) => {
          setMergeKeys(k);
          const enabled: Record<string, boolean> = {};
          const sources: Record<string, "a" | "b" | ""> = {};
          for (const role of k.track_roles) {
            enabled[role] = role === "drums" || role === "vocals";
            sources[role] = role === "vocals" ? "b" : "a";
          }
          for (const sec of k.sections) {
            enabled[sec] = false;
            sources[sec] = "a";
          }
          setPickEnabled(enabled);
          setPickSources(sources);
        })
        .catch(() => {
          /* keep defaults */
        });
    }
    const id = window.setInterval(() => {
      const eng = engineRef.current;
      if (!eng) return;
      const t = eng.currentTime();
      const d = eng.duration();
      const fmt = (s: number) => {
        const m = Math.floor(s / 60);
        const sec = s - m * 60;
        return `${String(m).padStart(2, "0")}:${sec.toFixed(1).padStart(4, "0")}`;
      };
      setTimeLabel(d > 0 ? `${fmt(t)} / ${fmt(d)}` : fmt(t));
      if (d > 0) setScrub(Math.min(100, (t / d) * 100));
    }, 200);
    return () => {
      window.clearInterval(id);
      engineRef.current?.dispose();
      engineRef.current = null;
    };
  }, [pid]);

  async function resolveMaster(vid: number): Promise<AudioAssetDto | null> {
    if (!pid) return null;
    let assets = await listProjectAssets(pid, vid);
    let master = assets.find((x) => x.role === "master" && x.ready);
    if (!master) {
      assets = await listProjectAssets(pid);
      master = assets.find((x) => x.role === "master" && x.ready);
    }
    return master || null;
  }

  async function loadBothForCompare() {
    if (!pid || a == null || b == null) return;
    if (!readyMap[a] || !readyMap[b]) {
      setErr("两侧均需 AUDIO ready 才能并排对比");
      setCompareReady(false);
      return;
    }
    setErr("");
    const eng = engineRef.current!;
    await eng.ensureContext();
    setNeedUnlock(false);
    const mA = await resolveMaster(a);
    const mB = await resolveMaster(b);
    if (!mA || !mB) {
      setErr("A/B 侧缺 master（AUDIO_NOT_READY）");
      setCompareReady(false);
      return;
    }
    const [bufA, bufB] = await Promise.all([
      fetchAssetArrayBuffer(pid, mA.id),
      fetchAssetArrayBuffer(pid, mB.id),
    ]);
    await eng.loadAbSide(
      "A",
      { role: "master", assetId: mA.id, ready: true, peaks: mA.peaks || [], muted: false, solo: false },
      bufA,
    );
    await eng.loadAbSide(
      "B",
      { role: "master", assetId: mB.id, ready: true, peaks: mB.peaks || [], muted: false, solo: false },
      bufB,
    );
    setPeaksA(mA.peaks || []);
    setPeaksB(mB.peaks || []);
    eng.setListenSide(listenSide);
    eng.stop();
    setCompareReady(true);
  }

  async function listen(side: "A" | "B") {
    if (!compareReady) {
      await loadBothForCompare();
    }
    const eng = engineRef.current!;
    if (!eng.isAbReady("A") || !eng.isAbReady("B")) {
      setErr("并排未就绪");
      return;
    }
    eng.setListenSide(side);
    setListenSide(side);
    if (!eng.isPlaying()) eng.play();
  }

  if (!pid) {
    return (
      <div className="panel">
        <p className="sub">请先打开工程</p>
        <Link to="/projects" className="btn">
          去工程
        </Link>
      </div>
    );
  }

  const aReady = a != null && readyMap[a];
  const bReady = b != null && readyMap[b];
  const canCompare = Boolean(aReady && bReady);

  return (
    <div className="panel" data-testid="versions-page">
      <div className="row">
        <Link to="/studio" className="btn ghost">
          ← 制作台
        </Link>
        <h1 style={{ margin: 0 }}>版本</h1>
        <button
          type="button"
          className="btn"
          onClick={() =>
            void createVariant(pid, `v${rows.length + 1} 变体`)
              .then(reload)
              .catch((e: Error) => setErr(e.message))
          }
        >
          新建变体
        </button>
      </div>
      <p className="sub">A/B 并排双波形 · 可配置轨/段合并为新变体（CAP-VARIANT-MERGE）</p>
      {err ? (
        <p className="err" data-testid="versions-error">
          {err}
        </p>
      ) : null}
      {msg ? (
        <p className="tag ok" data-testid="versions-msg">
          {msg}
        </p>
      ) : null}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>变体</th>
              <th>音频</th>
              <th>A/B</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.index}</td>
                <td>
                  {r.name} {r.is_current ? <span className="tag ok">当前</span> : null}
                </td>
                <td>
                  <span className={`tag ${readyMap[r.id] ? "ok" : "warn"}`}>
                    {readyMap[r.id] ? "ready" : "AUDIO_NOT_READY"}
                  </span>
                </td>
                <td>
                  <button
                    type="button"
                    className={`btn ${a === r.id ? "primary" : ""}`}
                    onClick={() => {
                      setA(r.id);
                      setCompareReady(false);
                    }}
                  >
                    A
                  </button>{" "}
                  <button
                    type="button"
                    className={`btn ${b === r.id ? "primary" : ""}`}
                    onClick={() => {
                      setB(r.id);
                      setCompareReady(false);
                    }}
                  >
                    B
                  </button>
                </td>
                <td>
                  <button
                    type="button"
                    className="btn primary"
                    disabled={r.is_current}
                    onClick={() =>
                      void activateVariant(pid, r.id)
                        .then(reload)
                        .catch((e: Error) => setErr(e.message))
                    }
                  >
                    设为当前
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card ab-compare" style={{ marginTop: 16 }}>
        <h3>A/B 并排对比</h3>
        <p className="sub">
          A={a ?? "—"} · B={b ?? "—"} · 听 {listenSide}
          {needUnlock ? " · 需手势解锁" : ""} · {canCompare ? "可对比" : "对比禁用"}
        </p>

        <div className="ab-stack">
          <PeaksLane peaks={peaksA} label="A" color="var(--accent)" />
          <PeaksLane peaks={peaksB} label="B" color="var(--ok, #3d9)" />
          <div className="ab-playhead-row">
            <span className="time">{timeLabel}</span>
            <input
              className="scrub"
              type="range"
              min={0}
              max={100}
              value={scrub}
              disabled={!compareReady}
              title="共享 playhead"
              onChange={(e) => {
                const v = Number(e.target.value);
                setScrub(v);
                const eng = engineRef.current!;
                const d = eng.duration();
                if (d > 0) eng.seek((v / 100) * d);
              }}
            />
          </div>
        </div>

        <div className="row" style={{ marginBottom: 0 }}>
          <button
            type="button"
            className="btn primary"
            disabled={!canCompare}
            onClick={() => void loadBothForCompare()}
          >
            加载并排
          </button>
          <button
            type="button"
            className={`btn ${listenSide === "A" ? "primary" : ""}`}
            disabled={!canCompare}
            onClick={() => void listen("A")}
          >
            {listenSide === "A" ? "正在听 A" : "听 A"}
          </button>
          <button
            type="button"
            className={`btn ${listenSide === "B" ? "primary" : ""}`}
            disabled={!canCompare}
            onClick={() => void listen("B")}
          >
            {listenSide === "B" ? "正在听 B" : "听 B"}
          </button>
          <button type="button" className="btn" disabled={!compareReady} onClick={() => engineRef.current?.pause()}>
            暂停
          </button>
          <button type="button" className="btn" disabled={!compareReady} onClick={() => engineRef.current?.stop()}>
            停止
          </button>
        </div>
        {!canCompare ? (
          <p className="err">任一侧 AUDIO_NOT_READY → 并排对比运输禁用</p>
        ) : null}
      </div>

      <div className="card" style={{ marginTop: 16 }} data-testid="merge-panel">
        <h3>按轨/段合并</h3>
        <p className="sub">
          A={a ?? "—"} · B={b ?? "—"} · 勾选键并指定来源 · 成功创建新变体（不覆盖 A/B）
        </p>
        <table className="table">
          <thead>
            <tr>
              <th>选用</th>
              <th>键</th>
              <th>类型</th>
              <th>来源</th>
            </tr>
          </thead>
          <tbody>
            {mergeKeys.track_roles.map((role) => (
              <tr key={role}>
                <td>
                  <input
                    type="checkbox"
                    data-testid={`merge-enable-${role}`}
                    checked={Boolean(pickEnabled[role])}
                    onChange={(e) =>
                      setPickEnabled((prev) => ({ ...prev, [role]: e.target.checked }))
                    }
                  />
                </td>
                <td>
                  <code>{role}</code>
                </td>
                <td>轨</td>
                <td>
                  <select
                    className="xf-input"
                    data-testid={`merge-source-${role}`}
                    value={pickSources[role] || "a"}
                    onChange={(e) =>
                      setPickSources((prev) => ({
                        ...prev,
                        [role]: e.target.value === "b" ? "b" : "a",
                      }))
                    }
                  >
                    <option value="a">A</option>
                    <option value="b">B</option>
                  </select>
                </td>
              </tr>
            ))}
            {mergeKeys.sections.map((sec) => (
              <tr key={`sec-${sec}`}>
                <td>
                  <input
                    type="checkbox"
                    data-testid={`merge-enable-sec-${sec}`}
                    checked={Boolean(pickEnabled[sec])}
                    onChange={(e) =>
                      setPickEnabled((prev) => ({ ...prev, [sec]: e.target.checked }))
                    }
                  />
                </td>
                <td>
                  <code>{sec}</code>
                </td>
                <td>段</td>
                <td>
                  <select
                    className="xf-input"
                    data-testid={`merge-source-sec-${sec}`}
                    value={pickSources[sec] || "a"}
                    onChange={(e) =>
                      setPickSources((prev) => ({
                        ...prev,
                        [sec]: e.target.value === "b" ? "b" : "a",
                      }))
                    }
                  >
                    <option value="a">A</option>
                    <option value="b">B</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <button
          type="button"
          className="btn primary"
          style={{ marginTop: 12 }}
          data-testid="merge-submit"
          disabled={!a || !b || merging}
          onClick={() => {
            if (!a || !b) return;
            const picks = Object.keys(pickEnabled)
              .filter((k) => pickEnabled[k])
              .map((k) => ({
                key: k,
                source: (pickSources[k] === "b" ? "b" : "a") as string,
              }));
            setMerging(true);
            setErr("");
            setMsg("");
            void mergeVariants(pid, {
              a_id: a,
              b_id: b,
              picks,
              name: "合并变体",
            })
              .then((r) => {
                setMsg(`已合并为新变体 #${r.id}`);
                return reload();
              })
              .catch((e: Error) => setErr(e.message))
              .finally(() => setMerging(false));
          }}
        >
          {merging ? "合并中…" : "合并为新变体"}
        </button>
      </div>
    </div>
  );
}
