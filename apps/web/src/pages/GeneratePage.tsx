import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  cancelJob,
  createJob,
  getJob,
  getProject,
  getWorkspaceId,
  listRuntimes,
} from "../api/client";
import { addFromAsset } from "../api/library";
import { appendLexiconText, consumeLexiconApply } from "../api/lexicon";
import { isOnline } from "../offline/idb";
import { getProjectId } from "../state/session";

export function GeneratePage() {
  const [params] = useSearchParams();
  const regen = params.get("mode") === "regen";
  const pid = getProjectId();
  const [runtime, setRuntime] = useState("cloud");
  const [runtimes, setRuntimes] = useState<
    { runtime: string; healthy: boolean; gate?: string; disabled_code?: string | null }[]
  >([]);
  const [brief, setBrief] = useState("暗波电子，城市夜景，副歌更有冲击力，留人声空间");
  const [stems, setStems] = useState({ drums: true, bass: false, vocals: true, other: false });
  const [scope, setScope] = useState<"section" | "range">("section");
  const [mode, setMode] = useState<"lyrics" | "audio" | "both">("both");
  const [jobId, setJobId] = useState<number | null>(null);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState("");
  const [saveAsNew, setSaveAsNew] = useState(true);
  const [variantId, setVariantId] = useState<number | null>(null);
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState("");
  const [errorCode, setErrorCode] = useState("");
  const [requestId, setRequestId] = useState("");
  const [doneOk, setDoneOk] = useState(false);
  const [newVariantId, setNewVariantId] = useState<number | null>(null);
  const [masterAssetId, setMasterAssetId] = useState<number | null>(null);
  const [libMsg, setLibMsg] = useState("");

  useEffect(() => {
    void listRuntimes(getWorkspaceId()).then((rows) => {
      setRuntimes(
        rows.map((r) => ({
          runtime: r.runtime,
          healthy: r.healthy,
          gate: (r as { gate?: string }).gate,
          disabled_code: (r as { disabled_code?: string | null }).disabled_code,
        })),
      );
    });
  }, []);

  useEffect(() => {
    const apply = consumeLexiconApply("generate_prompt");
    if (!apply) return;
    const mode = apply.mode === "replace" ? "replace" : "append";
    setBrief((prev) => (mode === "replace" ? apply.text : appendLexiconText(prev, apply.text)));
    setNotice(
      mode === "replace"
        ? `已从词库替换生成参数：${apply.text}`
        : `已从词库追加到生成参数：${apply.text}`,
    );
  }, []);

  useEffect(() => {
    if (!pid) return;
    void getProject(pid).then((p) => setVariantId(p.current_variant_id));
  }, [pid]);

  useEffect(() => {
    if (!jobId) return;
    const t = setInterval(() => {
      void getJob(jobId).then((j) => {
        setProgress(j.progress);
        setStatus(j.status);
        if (j.snapshot?.notice) setNotice(String(j.snapshot.notice));
        if (j.error_code) setErrorCode(String(j.error_code));
        const rid =
          (j.result as { provider_request_id?: string })?.provider_request_id ||
          (j.snapshot as { provider_request_id?: string })?.provider_request_id;
        if (rid) setRequestId(String(rid));
        if (j.status === "succeeded") {
          setDoneOk(true);
          const nvid =
            (j.result as { new_variant_id?: number })?.new_variant_id ??
            (j.snapshot as { new_variant_id?: number })?.new_variant_id;
          if (nvid) setNewVariantId(Number(nvid));
          const assets = (j.result as { assets?: { id?: number; role?: string }[] })?.assets || [];
          const master = assets.find((a) => a.role === "master") || assets[0];
          if (master?.id) setMasterAssetId(Number(master.id));
          clearInterval(t);
        }
        if (j.status === "cancelled" || j.status === "failed") {
          setDoneOk(false);
          const msg = (j.result as { message?: string })?.message;
          if (msg) setErr(String(msg));
          clearInterval(t);
        }
      });
    }, 400);
    return () => clearInterval(t);
  }, [jobId]);

  async function run() {
    if (!pid) {
      setErr("请先打开工程");
      return;
    }
    if (!isOnline()) {
      setErr("OFFLINE_AI_BLOCKED · 当前离线，无法发起 AI 生成");
      setErrorCode("OFFLINE_AI_BLOCKED");
      return;
    }
    const rt = runtimes.find((r) => r.runtime === runtime);
    if (runtime === "mureka.s2" && (rt?.gate === "disabled" || rt?.disabled_code === "MUREKA_S2_DISABLED")) {
      setErr("MUREKA_S2_DISABLED · 未配置 Mureka Key，S2 未开通");
      setErrorCode("MUREKA_S2_DISABLED");
      return;
    }
    if (rt && !rt.healthy && runtime !== "mureka.s2") {
      setErr("运行时未测通 — 请先到「模型」页保存并测通（需 Mureka Key）");
      return;
    }
    if (runtime === "mureka.s2" && rt && !rt.healthy && rt.gate !== "disabled") {
      setErr("运行时未测通 — 请先到「模型」页保存并测通 Mureka S2");
      return;
    }
    if (regen && !stems.drums && !stems.bass && !stems.vocals && !stems.other) {
      setErr("请至少选择一条轨道");
      return;
    }
    setErr("");
    setErrorCode("");
    setRequestId("");
    setDoneOk(false);
    setNewVariantId(null);
    setMasterAssetId(null);
    setLibMsg("");
    try {
      const res = await createJob({
        capability_id: regen ? "audio.regenerate" : "audio.generate",
        project_id: pid,
        runtime,
        input: {
          brief,
          instrumental: !regen,
          scope,
          mode,
          stems,
          seed: "demo-seed",
          ...(regen
            ? {
                variant_id: variantId,
                save_as_new_variant: saveAsNew,
                new_variant_name: `重生另存 ${new Date().toLocaleString()}`,
              }
            : {}),
        },
      });
      setJobId(res.job_id);
      setStatus(res.status);
      setProgress(0);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    }
  }

  const healthy = runtimes.find((r) => r.runtime === runtime)?.healthy;
  const s2Row = runtimes.find((r) => r.runtime === "mureka.s2");
  const s2Disabled =
    runtime === "mureka.s2" &&
    (s2Row?.gate === "disabled" || s2Row?.disabled_code === "MUREKA_S2_DISABLED" || !s2Row);

  return (
    <div className="side">
      <div className="panel">
        <div className="row">
          <Link to="/studio" className="btn ghost">
            ← 制作台
          </Link>
          <h2 style={{ margin: 0 }}>{regen ? "局部重生成" : "生成"}</h2>
          {regen ? <span className="tag ok">CAP-REGEN · 真写回</span> : null}
        </div>
        <p className="sub">
          {regen
            ? "段落 / 时间选区 / 分轨 + 词声模式 · 失败保留原件"
            : "PRODUCT · 真实音乐 API · 禁 stub 成功成片"}
        </p>
        <div className="demo-banner">
          同参数快照可回放任务 · <strong>不保证比特级相同音频</strong> · 成功须有可验 AudioAsset
        </div>
        {!isOnline() ? (
          <p className="err">OFFLINE_AI_BLOCKED · 当前离线，无法发起 AI 生成。已缓存资产仍可在制作台试听。</p>
        ) : null}

        <div className="field" style={{ marginBottom: 10 }}>
          <label>描述</label>
          <textarea
            className="xf-textarea"
            rows={4}
            data-testid="generate-brief"
            value={brief}
            onChange={(e) => setBrief(e.target.value)}
          />
        </div>
        <div className="field" style={{ marginBottom: 10 }}>
          <label>本次运行时</label>
          <select
            className="xf-select"
            data-testid="generate-runtime"
            value={runtime}
            onChange={(e) => setRuntime(e.target.value)}
          >
            {(["cloud", "local", "nvidia.nim", "nvidia.local", "mureka.s2"] as const).map((r) => {
              const h = runtimes.find((x) => x.runtime === r)?.healthy;
              const gate = runtimes.find((x) => x.runtime === r)?.gate;
              const label =
                r === "mureka.s2" && gate === "disabled"
                  ? "mureka.s2（未开通）"
                  : `${r}${h === false ? "（未测通）" : h ? "（已测通）" : ""}`;
              return (
                <option key={r} value={r}>
                  {label}
                </option>
              );
            })}
          </select>
        </div>
        {s2Disabled ? (
          <div className="card" style={{ borderColor: "var(--warn)", marginBottom: 12 }} data-testid="mureka-s2-disabled">
            <p className="err" style={{ margin: 0 }} data-testid="mureka-s2-disabled-code">
              MUREKA_S2_DISABLED · 未配置 Mureka Key，S2 未开通（禁止 stub 成功）
            </p>
            <Link to="/models" className="btn" style={{ marginTop: 8, display: "inline-block" }}>
              打开模型配置 Key →
            </Link>
          </div>
        ) : null}
        {healthy === false && !s2Disabled ? (
          <div className="card" style={{ borderColor: "var(--warn)", marginBottom: 12 }}>
            <p className="err" style={{ margin: 0 }}>
              运行时未测通 — 请先到「模型」页保存并测通（cloud/mureka.s2=Mureka Key · local=MusicGen HTTP）
            </p>
            <Link to="/models" className="btn" style={{ marginTop: 8, display: "inline-block" }}>
              打开模型 →
            </Link>
          </div>
        ) : null}

        {regen ? (
          <>
            <div className="row">
              <div>
                <label style={{ display: "block", color: "var(--text-dim)", fontSize: 12, marginBottom: 4 }}>
                  范围模式
                </label>
                <label style={{ marginRight: 12 }}>
                  <input type="radio" checked={scope === "section"} onChange={() => setScope("section")} /> 段落
                </label>
                <label>
                  <input type="radio" checked={scope === "range"} onChange={() => setScope("range")} /> 时间选区
                </label>
              </div>
            </div>
            <div className="row">
              <div>
                <label style={{ display: "block", color: "var(--text-dim)", fontSize: 12, marginBottom: 4 }}>
                  词声模式
                </label>
                {(["lyrics", "audio", "both"] as const).map((m) => (
                  <label key={m} style={{ marginRight: 12 }}>
                    <input type="radio" checked={mode === m} onChange={() => setMode(m)} /> {m}
                  </label>
                ))}
              </div>
            </div>
            <div className="row">
              <span className="sub" style={{ margin: 0 }}>
                轨道：
              </span>
              {(Object.keys(stems) as (keyof typeof stems)[]).map((k) => (
                <label key={k}>
                  <input
                    type="checkbox"
                    checked={stems[k]}
                    onChange={(e) => setStems({ ...stems, [k]: e.target.checked })}
                  />{" "}
                  {k}
                </label>
              ))}
            </div>
            <div className="row" style={{ marginTop: 8 }}>
              <label>
                <input
                  type="checkbox"
                  checked={saveAsNew}
                  onChange={(e) => setSaveAsNew(e.target.checked)}
                />{" "}
                另存为新变体（CAP-REGEN-09）
              </label>
              <span className="sub" style={{ margin: 0 }}>
                {saveAsNew ? "写入新变体，原变体不动" : "就地覆盖当前变体勾选轨"}
              </span>
            </div>
          </>
        ) : null}

        <div className="row">
          <button
            type="button"
            className="btn primary"
            data-testid="generate-start"
            disabled={s2Disabled || !isOnline()}
            onClick={() => void run()}
          >
            {regen ? "开始重生" : "开始生成"}
          </button>
          <button
            type="button"
            className="btn"
            disabled={!jobId || status === "succeeded" || status === "failed"}
            onClick={() => jobId && void cancelJob(jobId)}
          >
            取消任务
          </button>
          <Link to="/models" className="btn ghost">
            配置模型
          </Link>
        </div>

        {err ? <p className="err">{err}</p> : null}
        {errorCode ? (
          <p className="sub">
            错误码 <code>{errorCode}</code>
            {requestId ? (
              <>
                {" "}
                · request_id <code>{requestId}</code>
                <button
                  type="button"
                  className="btn"
                  style={{ marginLeft: 8, padding: "2px 8px" }}
                  onClick={() => void navigator.clipboard.writeText(`${errorCode} ${requestId}`)}
                >
                  复制错误码
                </button>
              </>
            ) : null}
          </p>
        ) : null}

        {jobId ? (
          <div style={{ marginTop: 16 }}>
            <div className="row">
              <span>队列任务 #{jobId}</span>
              <span className={`tag ${status === "succeeded" ? "ok" : status === "failed" ? "warn" : "warn"}`}>
                {status} · {progress}%
              </span>
            </div>
            <div className="progress">
              <i style={{ width: `${progress}%` }} />
            </div>
            {notice ? <p className="sub">{notice}</p> : null}
          </div>
        ) : null}

        {doneOk ? (
          <div className="card" style={{ marginTop: 12, borderColor: "var(--accent-2)" }}>
            <h3>成功</h3>
            <p className="sub">
              AudioAsset ready · 可去制作台试听
              {newVariantId ? ` · 新变体 #${newVariantId}` : ""}
            </p>
            <div className="row">
              <Link to="/studio" className="btn primary">
                去制作台试听
              </Link>
              {masterAssetId ? (
                <button
                  type="button"
                  className="btn"
                  onClick={() => {
                    void addFromAsset(masterAssetId)
                      .then((t) => setLibMsg(`已加入我的音乐 #${t.id}`))
                      .catch((e) => setLibMsg(e instanceof Error ? e.message : "入库失败"));
                  }}
                >
                  加入我的音乐
                </button>
              ) : null}
              <Link to="/library" className="btn">
                打开音乐
              </Link>
              {newVariantId ? (
                <Link to="/versions" className="btn">
                  去版本看另存
                </Link>
              ) : null}
            </div>
            {libMsg ? <p className="sub">{libMsg}</p> : null}
          </div>
        ) : null}
      </div>

      <div className="panel">
        <h2>说明</h2>
        <p className="sub">Wave2 · cloud=Mureka · local=MusicGen HTTP（F1）</p>
        <ul className="sub" style={{ paddingLeft: 18, margin: 0 }}>
          <li>cloud 默认 music_provider=mureka</li>
          <li>local 默认 MusicGen · endpoint 如 http://127.0.0.1:8090</li>
          <li>无 Key / 服务未起 / 未测通 → 禁止开跑</li>
          <li>成功落盘后才 succeeded · 禁 tone stub</li>
        </ul>
        <Link to="/models" className="btn" style={{ marginTop: 12, display: "inline-block" }}>
          打开未配置态指引 →
        </Link>
      </div>
    </div>
  );
}
