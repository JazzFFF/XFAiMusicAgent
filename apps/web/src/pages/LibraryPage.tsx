import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  fetchTrackArrayBuffer,
  importTrackFile,
  listTracks,
  type TrackRow,
} from "../api/library";
import { convertTrack, downloadDrm, getCodecs, getDrmStatus } from "../api/convert";
import {
  fromPartner,
  getPartnerCapabilities,
  partnerLibSearch,
  partnerPreview,
  type PartnerSearchHit,
  PARTNER_API_BASE,
} from "../api/partner";
import { getLyrics, type LyricSection } from "../api/lyrics";
import { getToken } from "../api/client";
import { getPlayerEngine } from "../audio/PlayerEngine";
import { LyricsFollowPanel } from "../components/lyrics/LyricsFollowPanel";
import { isOnline } from "../offline/idb";
import { cacheTrack, listCachedTrackIds } from "../offline/trackCache";
import "./LibraryPage.css";

function fmtMs(ms: number) {
  const s = Math.floor((ms || 0) / 1000);
  const m = Math.floor(s / 60);
  return `${m}:${String(s % 60).padStart(2, "0")}`;
}

function coverClass(id: number) {
  const n = id % 3;
  return n === 1 ? "lib-cover" : n === 2 ? "lib-cover c2" : "lib-cover c3";
}

/** mocks 曲目副标：imported / generated / partner */
function sourceTag(source: string) {
  if ((source || "").startsWith("partner:")) return "partner";
  if ((source || "").startsWith("generate") || source === "ai" || (source || "").includes("asset")) return "generated";
  if ((source || "").includes("import") || source === "local") return "imported";
  return source || "track";
}

function artistDisplay(row: TrackRow) {
  if (row.artist?.trim()) return row.artist;
  const tag = sourceTag(row.source);
  if (tag === "imported") return "导入";
  if (tag === "generated") return "本机生成";
  if (tag === "partner") return "Live";
  return "—";
}

function statusChip(row: TrackRow, cached: boolean, drm: string | undefined) {
  const partner = (row.source || "").startsWith("partner:");
  if (partner && (drm === "DRM_UNSUPPORTED" || drm === "need_auth")) {
    return { label: "需授权", cls: "lib-chip warn", testId: true as const };
  }
  if (cached) return { label: "已缓存", cls: "lib-chip ok", testId: false as const };
  return { label: "未缓存", cls: "lib-chip", testId: partner };
}

export function LibraryPage() {
  const [items, setItems] = useState<TrackRow[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [mode, setMode] = useState<"mine" | "partner">("mine");
  const [libSearchOn, setLibSearchOn] = useState(false);
  const [partnerHits, setPartnerHits] = useState<PartnerSearchHit[]>([]);
  const [partnerTotal, setPartnerTotal] = useState(0);
  const [err, setErr] = useState("");
  const [banner, setBanner] = useState("");
  const [showImport, setShowImport] = useState(false);
  const [ack, setAck] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [cachedIds, setCachedIds] = useState<Set<number>>(new Set());
  const [drmMap, setDrmMap] = useState<Record<number, string>>({});
  const [codecsOk, setCodecsOk] = useState(true);
  const [lyricOpen, setLyricOpen] = useState(false);
  const [lyricSecs, setLyricSecs] = useState<LyricSection[]>([]);
  const [lyricTitle, setLyricTitle] = useState("");
  const [playheadMs, setPlayheadMs] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [playingId, setPlayingId] = useState<number | null>(null);
  const [menuId, setMenuId] = useState<number | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const eng = getPlayerEngine();

  async function reload() {
    setErr("");
    try {
      const [caps, codecs] = await Promise.all([getPartnerCapabilities(), getCodecs().catch(() => null)]);
      setLibSearchOn(caps.lib_search === "enabled");
      if (codecs) {
        setCodecsOk(
          Boolean(codecs.ffmpeg && (codecs.mp3_encode || codecs.mp3_decode || codecs.flac_encode)),
        );
      }
      const res = await listTracks({ q: mode === "mine" ? q : "" });
      setItems(res.items);
      setTotal(res.total);
      const ids = await listCachedTrackIds();
      setCachedIds(new Set(ids));
      const nextDrm: Record<number, string> = {};
      await Promise.all(
        res.items
          .filter((r) => (r.source || "").startsWith("partner:"))
          .map(async (r) => {
            try {
              const st = await getDrmStatus(r.id);
              nextDrm[r.id] = st.code || st.state || "";
            } catch {
              nextDrm[r.id] = "DRM_UNSUPPORTED";
            }
          }),
      );
      setDrmMap(nextDrm);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "加载失败");
    }
  }

  useEffect(() => {
    void reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const close = () => setMenuId(null);
    if (menuId == null) return;
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, [menuId]);

  async function runPartnerSearch() {
    setErr("");
    setBanner("");
    if (!libSearchOn) {
      setErr("全网搜索未开通 · 请先在模型页配置正版 Partner 并测通");
      return;
    }
    if (!q.trim()) {
      setErr("请输入搜索关键词");
      return;
    }
    try {
      const res = await partnerLibSearch(q.trim());
      setPartnerHits(res.items || []);
      setPartnerTotal(res.total || 0);
      if (!(res.items || []).length) setBanner("无匹配结果");
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
      setPartnerHits([]);
    }
  }

  async function onPartnerPreview(hit: PartnerSearchHit) {
    setErr("");
    try {
      const prev = await partnerPreview(hit.partner_track_id);
      const token = getToken();
      const url = prev.url.startsWith("http") ? prev.url : `${PARTNER_API_BASE}${prev.url}`;
      const audio = new Audio(url);
      if (token) {
        const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
        if (!res.ok) throw new Error("PARTNER_PREVIEW_DENIED");
        const blob = await res.blob();
        audio.src = URL.createObjectURL(blob);
      }
      await audio.play();
      setBanner("试听中…");
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(
        errObj.code === "PARTNER_PREVIEW_DENIED" || (errObj.message || "").includes("PREVIEW")
          ? "该曲目无试听权或预览已过期"
          : errObj.message,
      );
    }
  }

  async function onPartnerIngest(hit: PartnerSearchHit) {
    setErr("");
    try {
      await fromPartner({
        partner_track_id: hit.partner_track_id,
        title: hit.title,
        artist: hit.artist || "",
        duration_ms: hit.duration_ms || 0,
      });
      setBanner("已加入我的音乐");
      setMode("mine");
      await reload();
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
    }
  }

  useEffect(() => {
    const unsub = eng.subscribe(() => {
      if (eng.isPlaying()) setBanner("制作台试听已让路 · 听歌线占用中");
      setPlaying(eng.isPlaying());
      setPlayheadMs(eng.currentTime() * 1000);
      const cur = eng.getCurrent();
      setPlayingId(cur?.id ?? null);
    });
    return unsub;
  }, [eng]);

  async function openLyrics(row: TrackRow) {
    setMenuId(null);
    setLyricTitle(row.title);
    setLyricOpen(true);
    const pid = row.lyrics_project_id;
    if (!pid) {
      setLyricSecs([]);
      return;
    }
    try {
      const r = await getLyrics(pid);
      setLyricSecs(r.sections || []);
    } catch {
      setLyricSecs([]);
    }
  }

  async function onPlay(row: TrackRow) {
    setErr("");
    try {
      await eng.playTrack(row, items);
      setPlayingId(row.id);
      setBanner("制作台试听已让路 · 听歌线占用中");
    } catch (e) {
      const msg = e instanceof Error ? e.message : "播放失败";
      setErr(msg === "OFFLINE_TRACK_MISSING" ? "未缓存，离线不可播" : msg);
    }
  }

  async function onCache(row: TrackRow) {
    setMenuId(null);
    setErr("");
    try {
      if (!isOnline()) {
        setErr("在线时才能下载缓存");
        return;
      }
      const buf = await fetchTrackArrayBuffer(row.id);
      await cacheTrack(row.id, row.checksum, buf);
      setCachedIds(new Set(await listCachedTrackIds()));
      setBanner("已加入离线缓存");
    } catch (e) {
      const msg = e instanceof Error ? e.message : "缓存失败";
      setErr(msg === "OFFLINE_QUOTA_EXCEEDED" ? "缓存配额已满" : msg);
    }
  }

  async function onConvert(row: TrackRow) {
    setMenuId(null);
    setErr("");
    setBanner("");
    const fmt = (row.format || "").toLowerCase();
    let target: "mp3" | "wav" | "flac" = "mp3";
    if (fmt === "mp3") target = "wav";
    else if (fmt === "flac") target = "wav";
    else if (fmt === "wav" || !fmt) target = "flac";
    try {
      const r = await convertTrack(row.id, target);
      setBanner(`已转换 → ${r.format} · 新曲 #${r.track_id}（原件保留）`);
      await reload();
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
    }
  }

  async function onDrm(row: TrackRow) {
    setMenuId(null);
    setErr("");
    setBanner("");
    try {
      const st = await getDrmStatus(row.id);
      if (!st.supported || st.code === "DRM_UNSUPPORTED") {
        setErr("当前渠道不支持 DRM 离线");
        setDrmMap((m) => ({ ...m, [row.id]: "DRM_UNSUPPORTED" }));
        return;
      }
      const r = await downloadDrm(row.id);
      setBanner(`DRM 已缓存 · 过期 ${r.expires_at}`);
      setDrmMap((m) => ({ ...m, [row.id]: "cached" }));
    } catch (e) {
      const errObj = e as Error & { code?: string };
      setErr(errObj.code ? `${errObj.code} · ${errObj.message}` : errObj.message);
      if (errObj.code) setDrmMap((m) => ({ ...m, [row.id]: errObj.code || "" }));
    }
  }

  async function onImport() {
    if (!file) return;
    setErr("");
    try {
      await importTrackFile(file, ack);
      setShowImport(false);
      setAck(false);
      setFile(null);
      await reload();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "导入失败");
    }
  }

  return (
    <div className="library-page" data-testid="library-page">
      {mode === "partner" && !libSearchOn ? (
        <>
          <div className="lib-head">
            <div>
              <p className="lib-eyebrow">全网</p>
              <h1 className="lib-title">正版全网搜 · 尚未开通</h1>
              <p className="lib-lede">不把错误码甩在主舞台中央；说明用人话，码留给可展开详情。</p>
            </div>
            <div className="lib-actions">
              <button type="button" className="btn primary" onClick={() => setShowImport(true)}>
                导入本地
              </button>
              <Link to="/models" className="btn">
                Partner 配置
              </Link>
            </div>
          </div>
          <div className="lib-seg" role="tablist">
            <button
              type="button"
              data-testid="library-tab-mine"
              onClick={() => {
                setMode("mine");
                setPartnerHits([]);
                void reload();
              }}
            >
              我的
            </button>
            <button type="button" className="on" data-testid="library-tab-partner">
              全网
            </button>
          </div>
          <p className="lib-soft-tip" data-testid="partner-lib-disabled">
            全网搜索暂不可用：还没有可用的正版 Partner，或尚未测通。
            <br />
            可先「导入本地」或「去生成」。详情 <code>PARTNER_LIB_DISABLED</code>
          </p>
          <div className="lib-toolbar">
            <input
              className="lib-search"
              data-testid="library-q"
              placeholder="输入关键词（开通后可搜）"
              disabled
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <button type="button" className="btn" data-testid="library-partner-search" disabled title="PARTNER_LIB_DISABLED">
              全网搜索
            </button>
            <Link to="/models" className="btn primary">
              去 Partner 配置
            </Link>
            <button type="button" className="btn" data-testid="library-search" style={{ display: "none" }} aria-hidden />
          </div>
          <div className="lib-empty" data-testid="partner-empty">
            <div className="lib-cover" style={{ width: 72, height: 72, margin: "0 auto", borderRadius: 16 }} />
            <h2>先把曲库存起来</h2>
            <p>开通全网搜之前，导入与生成本机曲目照常可用。</p>
            <button type="button" className="btn primary" onClick={() => setShowImport(true)}>
              导入本地
            </button>
          </div>
        </>
      ) : (
        <>
          <div className="lib-head">
            <div>
              <p className="lib-eyebrow">曲库</p>
              <h1 className="lib-title">今晚想听的，都在这里</h1>
              <p className="lib-lede">自有导入与生成入库；正版全网搜需 Partner 测通。不爬取未授权来源。</p>
            </div>
            <div className="lib-actions">
              <button type="button" className="btn primary" onClick={() => setShowImport(true)}>
                导入本地
              </button>
              <Link to="/models" className="btn">
                Partner 配置
              </Link>
              <Link to="/generate" className="btn ghost">
                去生成
              </Link>
            </div>
          </div>

          {banner ? (
            <div className="lib-notice" data-testid="library-banner">
              <span>{banner}</span>
              <button type="button" aria-label="关闭" onClick={() => setBanner("")}>
                ✕
              </button>
            </div>
          ) : null}
          {err ? (
            <p className="lib-err" data-testid="library-error">
              {err}
            </p>
          ) : null}
          {!codecsOk ? (
            <p className="lib-soft-tip" data-testid="codecs-unavailable">
              本机暂不可转换格式 · 可先听歌与导入
            </p>
          ) : null}
          {!isOnline() ? <p className="lib-soft-tip">当前离线 · 仅已缓存曲目可播</p> : null}

          <div className="lib-seg" role="tablist">
            <button
              type="button"
              className={mode === "mine" ? "on" : ""}
              data-testid="library-tab-mine"
              onClick={() => {
                setMode("mine");
                setPartnerHits([]);
                void reload();
              }}
            >
              我的
            </button>
            <button
              type="button"
              className={mode === "partner" ? "on" : ""}
              data-testid="library-tab-partner"
              onClick={() => setMode("partner")}
            >
              全网
            </button>
          </div>

          <div className="lib-toolbar">
            <input
              className="lib-search"
              data-testid="library-q"
              placeholder={mode === "partner" ? "搜索标题或艺人…" : "搜索标题或艺人…"}
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  if (mode === "partner") void runPartnerSearch();
                  else void reload();
                }
              }}
            />
            {mode === "partner" ? (
              <button
                type="button"
                className="btn primary"
                data-testid="library-partner-search"
                disabled={!libSearchOn}
                title={libSearchOn ? "全网搜索" : "PARTNER_LIB_DISABLED"}
                onClick={() => void runPartnerSearch()}
              >
                全网搜索
              </button>
            ) : (
              <>
                <button
                  type="button"
                  className="btn"
                  data-testid="library-search"
                  onClick={() => void reload()}
                >
                  搜索
                </button>
                <button type="button" className="btn ghost" title="筛选（后续加深）">
                  筛选
                </button>
                <button
                  type="button"
                  className="btn"
                  data-testid="library-partner-search"
                  style={{ display: "none" }}
                  aria-hidden
                  disabled
                />
              </>
            )}
            {mode === "partner" ? (
              <button
                type="button"
                className="btn"
                data-testid="library-search"
                onClick={() => void runPartnerSearch()}
              >
                搜索
              </button>
            ) : null}
          </div>

          {mode === "partner" ? (
            partnerHits.length === 0 ? (
              <div className="lib-empty" data-testid="partner-empty">
                <h2>还没有搜索结果</h2>
                <p>输入关键词后点全网搜索</p>
              </div>
            ) : (
              <div className="lib-tracklist" data-testid="partner-hits">
                <div className="lib-col-head">
                  <span>#</span>
                  <span />
                  <span>曲目</span>
                  <span className="hide-sm">艺人</span>
                  <span className="hide-sm">时长</span>
                  <span className="hide-sm">格式</span>
                  <span className="hide-sm">状态</span>
                  <span />
                </div>
                {partnerHits.map((hit, i) => (
                  <div className="lib-track" key={hit.partner_track_id}>
                    <span className="lib-idx">{i + 1}</span>
                    <div className={coverClass(i + 1)} aria-hidden />
                    <div className="lib-meta">
                      <strong>{hit.title}</strong>
                      <span>partner</span>
                    </div>
                    <div className="lib-artist">{hit.artist || "—"}</div>
                    <div className="lib-dur">{fmtMs(hit.duration_ms || 0)}</div>
                    <div className="lib-chip-col">
                      <span className="lib-chip">mp3</span>
                    </div>
                    <div className="lib-chip-col">
                      <span className="lib-chip">{hit.preview_available ? "可试听" : "无试听"}</span>
                    </div>
                    <div className="lib-row-acts">
                      <button
                        type="button"
                        className="lib-play"
                        disabled={!hit.preview_available}
                        onClick={() => void onPartnerPreview(hit)}
                        aria-label="试听"
                      >
                        ▶
                      </button>
                      <button type="button" className="lib-icon-btn" onClick={() => void onPartnerIngest(hit)}>
                        加入
                      </button>
                    </div>
                  </div>
                ))}
                <div className="lib-list-foot">
                  <span>全网命中 {partnerTotal}</span>
                </div>
              </div>
            )
          ) : items.length === 0 ? (
            <div className="lib-empty" data-testid="library-empty">
              <div className="lib-cover c2" style={{ width: 88, height: 88, margin: "0 auto", borderRadius: 20 }} />
              <h2>放进第一首歌</h2>
              <p>导入本机音频，或去制作台生成后入库。</p>
              <div className="lib-actions" style={{ justifyContent: "center" }}>
                <button type="button" className="btn primary" onClick={() => setShowImport(true)}>
                  导入本地
                </button>
                <Link to="/generate" className="btn">
                  去生成
                </Link>
              </div>
            </div>
          ) : (
            <div className="lib-tracklist" data-testid="library-tracklist">
              <div className="lib-col-head">
                <span>#</span>
                <span />
                <span>曲目</span>
                <span className="hide-sm">艺人</span>
                <span className="hide-sm">时长</span>
                <span className="hide-sm">格式</span>
                <span className="hide-sm">状态</span>
                <span />
              </div>
              {items.map((row, i) => {
                const isPlaying = playingId === row.id && playing;
                const cached = cachedIds.has(row.id);
                const partner = (row.source || "").startsWith("partner:");
                const drm = drmMap[row.id];
                const st = statusChip(row, cached, drm);
                const secondary = partner ? "DRM" : cached ? "转换" : "缓存";
                return (
                  <div
                    key={row.id}
                    className={`lib-track${isPlaying ? " playing" : ""}${menuId === row.id ? " menu-open" : ""}`}
                    data-testid={`library-row-${row.id}`}
                  >
                    <span className="lib-idx">{isPlaying ? "♪" : i + 1}</span>
                    <div className={coverClass(row.id)} aria-hidden />
                    <div className="lib-meta">
                      <strong>{row.title}</strong>
                      <span>{isPlaying ? "正在播放" : sourceTag(row.source)}</span>
                    </div>
                    <div className="lib-artist">{artistDisplay(row)}</div>
                    <div className="lib-dur">{fmtMs(row.duration_ms)}</div>
                    <div className="lib-chip-col">
                      <span className="lib-chip" data-testid={`library-fmt-${row.id}`}>
                        {row.format || "—"}
                      </span>
                    </div>
                    <div className="lib-chip-col">
                      <span
                        className={st.cls}
                        data-testid={st.testId ? `library-drm-${row.id}` : undefined}
                        title={partner && drm === "DRM_UNSUPPORTED" ? "DRM_UNSUPPORTED" : undefined}
                      >
                        {st.label}
                      </span>
                      {!st.testId && partner ? (
                        <span data-testid={`library-drm-${row.id}`} style={{ display: "none" }} aria-hidden>
                          {drm || "—"}
                        </span>
                      ) : null}
                    </div>
                    <div className="lib-row-acts">
                      <button
                        type="button"
                        className="lib-play"
                        onClick={() => void onPlay(row)}
                        aria-label={isPlaying ? "暂停" : "播放"}
                      >
                        {isPlaying ? "❚❚" : "▶"}
                      </button>
                      {partner ? (
                        <button
                          type="button"
                          className="lib-icon-btn"
                          data-testid={`library-drm-btn-${row.id}`}
                          disabled={drm === "DRM_UNSUPPORTED"}
                          onClick={() => void onDrm(row)}
                        >
                          DRM
                        </button>
                      ) : cached ? (
                        <button
                          type="button"
                          className="lib-icon-btn"
                          data-testid={`library-convert-${row.id}`}
                          disabled={!codecsOk}
                          onClick={() => void onConvert(row)}
                        >
                          转换
                        </button>
                      ) : (
                        <button type="button" className="lib-icon-btn" onClick={() => void onCache(row)}>
                          缓存
                        </button>
                      )}
                      <button type="button" className="lib-icon-btn" onClick={() => void openLyrics(row)}>
                        词
                      </button>
                      <button
                        type="button"
                        className="lib-icon-btn more"
                        aria-label="更多"
                        onClick={(e) => {
                          e.stopPropagation();
                          setMenuId(menuId === row.id ? null : row.id);
                        }}
                      >
                        ···
                      </button>
                      {menuId === row.id ? (
                        <div className="lib-menu" role="menu" onClick={(e) => e.stopPropagation()}>
                          {secondary !== "缓存" ? (
                            <button type="button" onClick={() => void onCache(row)}>
                              缓存离线
                            </button>
                          ) : null}
                          {secondary !== "转换" ? (
                            <button
                              type="button"
                              data-testid={
                                secondary === "缓存" ? `library-convert-${row.id}` : undefined
                              }
                              disabled={!codecsOk}
                              onClick={() => void onConvert(row)}
                            >
                              转换格式
                            </button>
                          ) : null}
                          {partner && secondary !== "DRM" ? (
                            <button
                              type="button"
                              data-testid={`library-drm-btn-${row.id}`}
                              disabled={drm === "DRM_UNSUPPORTED"}
                              onClick={() => void onDrm(row)}
                            >
                              DRM 离线
                            </button>
                          ) : null}
                          <button type="button" onClick={() => void openLyrics(row)}>
                            查看歌词
                          </button>
                        </div>
                      ) : null}
                    </div>
                  </div>
                );
              })}
              <div className="lib-list-foot">
                <span>共 {total} 首 · 列表展示曲目优先，技术码收进次要态</span>
                <span>转换 / DRM 在「···」或悬停操作里</span>
              </div>
            </div>
          )}
        </>
      )}

      {showImport ? (
        <div className="lib-modal-back" role="dialog" aria-modal="true">
          <div className="lib-modal">
            <h2>导入本地音频</h2>
            <p className="lib-lede" style={{ marginBottom: 8 }}>
              请确认你拥有或已获授权使用该文件。
            </p>
            <label style={{ display: "flex", gap: 8, margin: "14px 0", fontSize: 13, color: "var(--text-dim)" }}>
              <input type="checkbox" checked={ack} onChange={(e) => setAck(e.target.checked)} />
              <span>我确认拥有相应权利（必勾）</span>
            </label>
            <button
              type="button"
              className="btn"
              style={{ width: "100%", marginBottom: 12 }}
              onClick={() => fileRef.current?.click()}
            >
              {file ? `已选：${file.name}` : "选择文件…"}
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".wav,.mp3,.flac,.ogg,.m4a"
              style={{ display: "none" }}
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
            <div className="lib-actions">
              <button
                type="button"
                className="btn primary"
                disabled={!file || !ack}
                onClick={() => void onImport()}
              >
                开始导入
              </button>
              <button type="button" className="btn ghost" onClick={() => setShowImport(false)}>
                取消
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {lyricOpen ? (
        <div className="lib-lyrics">
          <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
            <strong>歌词 · {lyricTitle}</strong>
            <button type="button" className="btn" onClick={() => setLyricOpen(false)}>
              关闭
            </button>
          </div>
          <LyricsFollowPanel
            sections={lyricSecs}
            currentTimeMs={playheadMs}
            playing={playing}
            onSeekMs={(ms) => {
              eng.seek(ms / 1000);
              setPlayheadMs(ms);
            }}
          />
        </div>
      ) : null}
    </div>
  );
}
