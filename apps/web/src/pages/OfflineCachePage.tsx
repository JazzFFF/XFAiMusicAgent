import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchTrackArrayBuffer, listTracks, type TrackRow } from "../api/library";
import {
  cacheTrack,
  getOfflineQuota,
  listCachedTracks,
  removeTrackCaches,
  TRACK_CACHE_MAX_BYTES,
  type CacheListItem,
} from "../offline/trackCache";
import { isOnline } from "../offline/idb";

function fmtBytes(n: number) {
  if (n >= 1024 * 1024 * 1024) return `${(n / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  if (n >= 1024 * 1024) return `${(n / (1024 * 1024)).toFixed(1)} MB`;
  if (n >= 1024) return `${(n / 1024).toFixed(0)} KB`;
  return `${n} B`;
}

type Filter = "all" | "ready" | "online";

export function OfflineCachePage() {
  const nav = useNavigate();
  const [used, setUsed] = useState(0);
  const [max, setMax] = useState(TRACK_CACHE_MAX_BYTES);
  const [cached, setCached] = useState<CacheListItem[]>([]);
  const [tracks, setTracks] = useState<TrackRow[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [q, setQ] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [view, setView] = useState<"table" | "cards">("table");
  const [progress, setProgress] = useState("");
  const [err, setErr] = useState("");
  const [banner, setBanner] = useState("");
  const offline = !isOnline();

  async function reload() {
    const quota = await getOfflineQuota();
    setUsed(quota.used_bytes);
    setMax(quota.max_bytes);
    setCached(await listCachedTracks());
    try {
      const res = await listTracks({});
      setTracks(res.items.filter((t) => t.ready));
    } catch {
      setTracks([]);
    }
  }

  useEffect(() => {
    void reload();
  }, []);

  const cachedSet = useMemo(() => new Set(cached.map((c) => c.trackId)), [cached]);

  const filtered = useMemo(() => {
    let rows = tracks;
    if (q.trim()) {
      const s = q.trim().toLowerCase();
      rows = rows.filter((t) => (t.title || "").toLowerCase().includes(s));
    }
    if (filter === "ready") rows = rows.filter((t) => cachedSet.has(t.id));
    if (filter === "online") rows = rows.filter((t) => !cachedSet.has(t.id));
    return rows;
  }, [tracks, q, filter, cachedSet]);

  async function batchCache() {
    setErr("");
    setBanner("");
    setProgress("");
    const targets = filtered.filter((t) => selected.has(t.id) || selected.size === 0);
    const toCache = targets.length ? targets : filtered.slice(0, 5);
    let done = 0;
    for (const t of toCache) {
      try {
        setProgress(`缓存中 ${done + 1}/${toCache.length} · ${t.title}`);
        const buf = await fetchTrackArrayBuffer(t.id);
        await cacheTrack(t.id, t.checksum || "", buf);
        done += 1;
      } catch (e) {
        const msg = e instanceof Error ? e.message : "CACHE_FAILED";
        if (msg.includes("OFFLINE_QUOTA_EXCEEDED")) {
          setErr("OFFLINE_QUOTA_EXCEEDED · 请清理后再缓存");
          setProgress("");
          await reload();
          return;
        }
        setErr(msg);
      }
    }
    setProgress("");
    setBanner(`批量完成 · ${done}/${toCache.length}`);
    setSelected(new Set());
    await reload();
  }

  async function cleanSelected() {
    const ids = [...selected].filter((id) => cachedSet.has(id));
    if (!ids.length) {
      setErr("请先勾选已缓存副本");
      return;
    }
    await removeTrackCaches(ids);
    setSelected(new Set());
    setBanner(`已清理 ${ids.length} 首`);
    await reload();
  }

  const pct = max > 0 ? Math.min(100, Math.round((used / max) * 100)) : 0;
  const full = pct >= 100;

  return (
    <div className="w13-page" data-testid="offline-page">
      <div className="w13-crumb">
        <button type="button" className="back" onClick={() => nav(-1)}>
          ← 返回
        </button>
        <span>桌面</span>
        <span>/</span>
        <span>离线缓存</span>
      </div>
      <p className="w13-eyebrow">OFFLINE-DEEP</p>
      <h1 className="w13-title">缓存空间一眼看清</h1>
      <p className="w13-lede">批量缓存歌单/曲库所选；达到上限返回 OFFLINE_QUOTA_EXCEEDED，并引导清理。</p>

      {offline ? (
        <div className="w13-banner warn" data-testid="offline-mode-readonly">
          OFFLINE_MODE_READONLY · 仅已缓存可听 · 写/AI 请联网
        </div>
      ) : null}
      {err ? (
        <div className="w13-banner err" data-testid="offline-quota-error">
          {err}
        </div>
      ) : null}
      {banner ? <div className="w13-banner ok">{banner}</div> : null}
      {progress ? (
        <p className="sub" data-testid="offline-batch-progress">
          {progress}
        </p>
      ) : null}

      <div className="w13-card" data-testid="offline-quota">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
          <h2>本地缓存</h2>
          <span className="w13-mono" data-testid="offline-quota-text">
            {fmtBytes(used)} / {fmtBytes(max)}
          </span>
        </div>
        <div className={`w13-quota${full ? " full" : ""}`}>
          <i data-testid="offline-quota-bar" style={{ width: `${pct}%` }} />
        </div>
        <div className="w13-actions">
          <button type="button" className="w13-btn primary" data-testid="offline-batch-cache" onClick={() => void batchCache()}>
            缓存所选 / 前几首
          </button>
          <button type="button" className="w13-btn" data-testid="offline-clean" onClick={() => void cleanSelected()}>
            清理勾选
          </button>
          <button type="button" className="w13-btn ghost" onClick={() => void reload()}>
            刷新
          </button>
        </div>
      </div>

      <div className="w13-toolbar">
        <input
          className="w13-search"
          type="search"
          placeholder="搜索曲名…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label="搜索缓存"
        />
        <div className="w13-seg" role="group" aria-label="视图">
          <button type="button" className={view === "table" ? "on" : ""} onClick={() => setView("table")}>
            表
          </button>
          <button type="button" className={view === "cards" ? "on" : ""} onClick={() => setView("cards")}>
            卡
          </button>
        </div>
      </div>
      <div className="w13-chips">
        {(
          [
            ["all", "全部"],
            ["ready", "已就绪"],
            ["online", "仅在线"],
          ] as const
        ).map(([id, lab]) => (
          <button
            key={id}
            type="button"
            className={`w13-chip${filter === id ? " on" : ""}`}
            onClick={() => setFilter(id)}
          >
            {lab}
          </button>
        ))}
      </div>

      {selected.size > 0 ? (
        <div className="w13-batch">
          <strong>已选 {selected.size}</strong>
          <button type="button" className="w13-btn" onClick={() => void cleanSelected()}>
            批量删除
          </button>
          <button type="button" className="w13-btn ghost" onClick={() => setSelected(new Set())}>
            取消选择
          </button>
        </div>
      ) : null}

      <div className="w13-card" data-testid="offline-manage-table">
        <h3>曲库 · 缓存状态</h3>
        {filtered.length === 0 ? (
          <div className="w13-empty" data-testid="offline-empty">
            <svg width="64" height="48" viewBox="0 0 64 48" fill="none" aria-hidden="true">
              <rect x="8" y="14" width="48" height="28" rx="6" stroke="#6e655c" strokeWidth="2" />
              <path d="M20 28h24M24 34h16" stroke="#6e655c" strokeWidth="2" strokeLinecap="round" />
              <circle cx="32" cy="12" r="6" stroke="#e8a87c" strokeWidth="2" />
            </svg>
            <p>无匹配 / 暂无就绪曲目</p>
          </div>
        ) : view === "table" ? (
          <div className="w13-table-wrap">
            <table>
              <thead>
                <tr>
                  <th></th>
                  <th>#</th>
                  <th>曲目</th>
                  <th>状态</th>
                </tr>
              </thead>
              <tbody>
                {filtered.slice(0, 40).map((t, i) => (
                  <tr key={t.id}>
                    <td>
                      <input
                        type="checkbox"
                        checked={selected.has(t.id)}
                        onChange={(e) => {
                          setSelected((prev) => {
                            const n = new Set(prev);
                            if (e.target.checked) n.add(t.id);
                            else n.delete(t.id);
                            return n;
                          });
                        }}
                      />
                    </td>
                    <td>{i + 1}</td>
                    <td>
                      <span className="w13-art" />
                      {t.title}
                    </td>
                    <td>
                      <span className={`w13-badge${cachedSet.has(t.id) ? " ok" : ""}`}>
                        {cachedSet.has(t.id) ? "就绪" : "在线"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(140px,1fr))", gap: 10 }}>
            {filtered.slice(0, 24).map((t) => (
              <div key={t.id} className="w13-card" style={{ margin: 0 }}>
                <div className="w13-art" style={{ width: "100%", height: 72, display: "block", margin: "0 0 8px" }} />
                <strong>{t.title}</strong>
                <p className="sub">{cachedSet.has(t.id) ? "就绪" : "在线"}</p>
              </div>
            ))}
          </div>
        )}
        <div className="w13-pager">
          <span>
            共 {filtered.length} 条 · #=页内序号
          </span>
        </div>
      </div>
    </div>
  );
}
