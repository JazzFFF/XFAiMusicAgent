import { useEffect, useState } from "react";
import {
  getWorkspaceId,
  healthRuntime,
  listRuntimes,
  putRuntime,
} from "../api/client";
import {
  getPartnerConfig,
  probePartner,
  putPartnerConfig,
} from "../api/partner";

const TABS = [
  { id: "cloud", label: "云端" },
  { id: "local", label: "本地" },
  { id: "nvidia.nim", label: "NVIDIA NIM" },
  { id: "nvidia.local", label: "NVIDIA 本地 GPU" },
  { id: "mureka.s2", label: "Mureka S2" },
] as const;

const DEFAULT_ENDPOINTS: Record<(typeof TABS)[number]["id"], string> = {
  cloud: "",
  local: "http://127.0.0.1:8090",
  "nvidia.nim": "https://integrate.api.nvidia.com/v1",
  "nvidia.local": "http://127.0.0.1:8090",
  "mureka.s2": "",
};

const BINDINGS = [
  { cap: "生成音乐 (cloud)", runtime: "cloud", note: "Mureka" },
  { cap: "生成音乐 (mureka.s2)", runtime: "mureka.s2", note: "S2 门禁" },
  { cap: "生成音乐 (local)", runtime: "local", note: "MusicGen HTTP" },
  { cap: "歌词生成", runtime: "nvidia.nim", note: "—" },
  { cap: "乐理建议", runtime: "nvidia.local", note: "—" },
];

export function ModelsPage() {
  const ws = getWorkspaceId();
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("cloud");
  const [rows, setRows] = useState<Awaited<ReturnType<typeof listRuntimes>>>([]);
  const [endpoint, setEndpoint] = useState(DEFAULT_ENDPOINTS.cloud);
  const [apiKey, setApiKey] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [pProvider, setPProvider] = useState("sandbox.demo");
  const [pEndpoint, setPEndpoint] = useState("");
  const [pKey, setPKey] = useState("");
  const [pHealthy, setPHealthy] = useState(false);
  const [pMsg, setPMsg] = useState("");
  const [pErr, setPErr] = useState("");

  async function reload() {
    const list = await listRuntimes(ws);
    setRows(list);
    return list;
  }

  useEffect(() => {
    void reload()
      .then((list) => {
        const cur = list.find((r) => r.runtime === tab);
        const cfg = (cur?.config || {}) as Record<string, string>;
        setEndpoint(cfg.endpoint || cfg.base_url || DEFAULT_ENDPOINTS[tab]);
        setApiKey(typeof cfg.api_key === "string" ? cfg.api_key : "");
      })
      .catch((e: Error) => setErr(e.message));
    void getPartnerConfig()
      .then((c) => {
        setPProvider(c.provider_id || "sandbox.demo");
        setPEndpoint(c.endpoint || "");
        setPKey(c.api_key || "");
        setPHealthy(Boolean(c.healthy));
      })
      .catch(() => {
        /* first load */
      });
  }, []);

  useEffect(() => {
    const cur = rows.find((r) => r.runtime === tab);
    const cfg = (cur?.config || {}) as Record<string, string>;
    setEndpoint(cfg.endpoint || cfg.base_url || DEFAULT_ENDPOINTS[tab]);
    setApiKey(typeof cfg.api_key === "string" ? cfg.api_key : "");
    setMsg("");
    setErr("");
  }, [tab, rows]);

  const current = rows.find((r) => r.runtime === tab);

  async function saveConfig() {
    setErr("");
    const config: Record<string, string> = {
      endpoint,
      api_key: apiKey,
      model:
        tab === "cloud" || tab === "mureka.s2"
          ? "auto"
          : tab === "local"
            ? "musicgen-small"
            : "default",
    };
    if (tab === "cloud" || tab === "mureka.s2") {
      config.music_provider = "mureka";
    }
    if (tab === "local" || tab === "nvidia.local") {
      config.music_provider = "musicgen_local";
    }
    await putRuntime(ws, tab, config);
    setMsg(
      tab === "cloud" || tab === "mureka.s2"
        ? "已保存（Mureka；可留空 endpoint，用 Key / 环境变量测通）"
        : tab === "local" || tab === "nvidia.local"
          ? "已保存（MusicGen local · 先起 scripts/musicgen_local_server.py 再测通）"
          : "已保存（须重新测通）",
    );
    await reload();
  }

  function statusFor(runtime: string) {
    const r = rows.find((x) => x.runtime === runtime);
    if (!r) return { label: "未配置", cls: "warn" as const };
    if (runtime === "mureka.s2" && (r as { gate?: string }).gate === "disabled") {
      return { label: "MUREKA_S2_DISABLED", cls: "warn" as const };
    }
    if (r.healthy) return { label: `已测通 ${r.last_latency_ms}ms`, cls: "ok" as const };
    return { label: "未测通", cls: "warn" as const };
  }

  return (
    <div className="panel">
      <h1>模型</h1>
      <p className="sub">cloud · local · nvidia · mureka.s2 — 真测通后绑定能力（禁假绿 · 无钥禁 stub）</p>

      <div className="pill-tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className={`btn ${tab === t.id ? "active primary" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <p className="sub">
        状态：
        <span className={`tag ${current?.healthy ? "ok" : "warn"}`}>
          {current?.healthy
            ? `已测通 ${current.last_latency_ms}ms`
            : "未配置或未测通"}
        </span>
      </p>

      <div className="field" style={{ marginBottom: 12 }}>
        <label>Endpoint / Base URL</label>
        <input
          className="xf-input"
          value={endpoint}
          onChange={(e) => setEndpoint(e.target.value)}
          placeholder="cloud 可留空；local 填 http://127.0.0.1:8090"
        />
      </div>
      <div className="field" style={{ marginBottom: 12 }}>
        <label>API Key（仅服务端保存 · 回显掩码）</label>
        <input
          className="xf-input"
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder="留空则保留原 Key"
          autoComplete="off"
        />
      </div>

      <div className="row">
        <button
          type="button"
          className="btn"
          onClick={() => void saveConfig().catch((e: Error) => setErr(e.message))}
        >
          保存
        </button>
        <button
          type="button"
          className="btn primary"
          onClick={() =>
            void saveConfig()
              .then(() => healthRuntime(ws, tab))
              .then((r) => {
                setMsg(`测通成功 ${r.latency_ms}ms`);
                return reload();
              })
              .catch((e: Error) => setErr(e.message))
          }
        >
          测通
        </button>
      </div>
      {msg ? <p className="tag ok">{msg}</p> : null}
      {err ? <p className="err">{err}</p> : null}

      <h2 style={{ fontSize: 14, marginTop: 20 }}>能力绑定</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>能力</th>
              <th>运行时</th>
              <th>备注</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            {BINDINGS.map((b) => {
              const st = statusFor(b.runtime);
              return (
                <tr key={b.cap}>
                  <td>{b.cap}</td>
                  <td>
                    {b.runtime}
                    {b.note !== "—" ? ` · ${b.note}` : ""}
                  </td>
                  <td>{b.note}</td>
                  <td>
                    <span className={`tag ${st.cls}`}>{st.label}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {!rows.find((r) => r.runtime === "cloud")?.healthy ? (
        <p className="err" style={{ marginTop: 8 }}>
          生成音乐绑定未测通 → 开跑将被阻止 · GEN / RT_UNHEALTHY
        </p>
      ) : null}

      <h2 style={{ fontSize: 14, marginTop: 28 }} data-testid="partner-config-title">
        Partner 正版开放平台
      </h2>
      <p className="sub">全网搜歌/搜词门禁 · Key 仅服务端 · LIVE 需 endpoint · 默认禁假测通（调试 XF_PARTNER_ALLOW_STUB=1）</p>
      <p className="sub">
        状态：
        <span className={`tag ${pHealthy ? "ok" : "warn"}`} data-testid="partner-healthy">
          {pHealthy ? "已测通" : "未测通 / DISABLED"}
        </span>
      </p>
      <div className="field" style={{ marginBottom: 12 }}>
        <label>Provider</label>
        <input
          className="xf-input"
          data-testid="partner-provider"
          value={pProvider}
          onChange={(e) => setPProvider(e.target.value)}
        />
      </div>
      <div className="field" style={{ marginBottom: 12 }}>
        <label>Endpoint（LIVE 必填）</label>
        <input
          className="xf-input"
          data-testid="partner-endpoint"
          value={pEndpoint}
          onChange={(e) => setPEndpoint(e.target.value)}
          placeholder="https://partner.example/api"
        />
      </div>
      <div className="field" style={{ marginBottom: 12 }}>
        <label>API Key</label>
        <input
          className="xf-input"
          type="password"
          data-testid="partner-key"
          value={pKey}
          onChange={(e) => setPKey(e.target.value)}
          autoComplete="off"
        />
      </div>
      <div className="row">
        <button
          type="button"
          className="btn"
          data-testid="partner-save"
          onClick={() =>
            void putPartnerConfig({
              provider_id: pProvider,
              endpoint: pEndpoint,
              api_key: pKey,
              lib_search: true,
              lyric_search: true,
            })
              .then(() => {
                setPMsg("已保存（须测通）");
                setPHealthy(false);
                setPErr("");
              })
              .catch((e: Error) => setPErr(e.message))
          }
        >
          保存 Partner
        </button>
        <button
          type="button"
          className="btn primary"
          data-testid="partner-probe"
          onClick={() =>
            void putPartnerConfig({
              provider_id: pProvider,
              endpoint: pEndpoint,
              api_key: pKey,
              lib_search: true,
              lyric_search: true,
            })
              .then(() => probePartner())
              .then(() => {
                setPHealthy(true);
                setPMsg("Partner 测通成功");
                setPErr("");
              })
              .catch((e: Error & { code?: string }) => {
                setPHealthy(false);
                setPErr(e.code ? `${e.code} · ${e.message}` : e.message);
                setPMsg("");
              })
          }
        >
          测通 Partner
        </button>
      </div>
      {pMsg ? <p className="tag ok">{pMsg}</p> : null}
      {pErr ? (
        <p className="err" data-testid="partner-probe-error">
          {pErr}
        </p>
      ) : null}
    </div>
  );
}
