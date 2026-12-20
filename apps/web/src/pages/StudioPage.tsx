import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  acquireLock,
  fetchAssetArrayBuffer,
  getLock,
  getProject,
  listProjectAssets,
  type AudioAssetDto,
} from "../api/client";
import { getLyrics, type LyricSection } from "../api/lyrics";
import { getForm, type FormSection } from "../api/suggest";
import { AudioEngine, type TrackRole } from "../audio/AudioEngine";
import { notifyStudioStarted, notifyStudioStopped, onStudioShouldPause } from "../audio/playbackBus";
import { LyricsFollowPanel } from "../components/lyrics/LyricsFollowPanel";
import {
  cacheAudioAsset,
  cacheProjectDetail,
  isOnline,
  listCachedAudioMeta,
  readCachedAudioAsset,
  readCachedProjectDetail,
  saveDraft,
} from "../offline/idb";
import { getProjectId } from "../state/session";

const ROLE_LABEL: Record<TrackRole, string> = {
  drums: "鼓",
  bass: "贝斯",
  vocals: "人声",
  other: "其它",
  master: "主混",
};

const ROLE_COLOR: Record<TrackRole, string> = {
  drums: "var(--track-drums)",
  bass: "var(--track-bass)",
  vocals: "var(--track-vox)",
  other: "var(--track-other)",
  master: "var(--track-master)",
};

const TRACK_ORDER: TrackRole[] = ["master", "drums", "bass", "vocals", "other"];

export function StudioPage() {
  const nav = useNavigate();
  const pid = getProjectId();
  const engineRef = useRef<AudioEngine | null>(null);
  const [name, setName] = useState("");
  const [meta, setMeta] = useState("");
  const [lockMsg, setLockMsg] = useState("");
  const [readonly, setReadonly] = useState(false);
  const [aiOpen, setAiOpen] = useState(true);
  const [revision, setRevision] = useState(0);
  const [offlineHint, setOfflineHint] = useState("");
  const [assets, setAssets] = useState<AudioAssetDto[]>([]);
  const [needUnlock, setNeedUnlock] = useState(true);
  const [playing, setPlaying] = useState(false);
  const [timeLabel, setTimeLabel] = useState("00:00.0");
  const [scrub, setScrub] = useState(0);
  const [volume, setVolume] = useState(72);
  const [muteMap, setMuteMap] = useState<Partial<Record<TrackRole, boolean>>>({});
  const [soloMap, setSoloMap] = useState<Partial<Record<TrackRole, boolean>>>({});
  const [err, setErr] = useState("");
  const [offline, setOffline] = useState(!isOnline());
  const [lyricSecs, setLyricSecs] = useState<LyricSection[]>([]);
  const [formSecs, setFormSecs] = useState<FormSection[]>([]);
  const [playheadMs, setPlayheadMs] = useState(0);

  if (!engineRef.current) engineRef.current = new AudioEngine();

  useEffect(() => {
    const on = () => setOffline(false);
    const off = () => setOffline(true);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  useEffect(() => {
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
      setPlaying(eng.isPlaying());
      if (d > 0) setScrub(Math.min(100, (t / d) * 100));
      setPlayheadMs(t * 1000);
    }, 200);
    return () => {
      window.clearInterval(id);
      engineRef.current?.dispose();
      engineRef.current = null;
    };
  }, []);

  useEffect(() => {
    const unsub = onStudioShouldPause(() => {
      engineRef.current?.pause();
      setPlaying(false);
    });
    return unsub;
  }, []);

  useEffect(() => {
    if (!pid) {
      nav("/projects");
      return;
    }
    void (async () => {
      try {
        const p = await getProject(pid);
        setName(p.name);
        setRevision(p.revision);
        setMeta(`${p.bpm} BPM · ${p.key} · ${p.style || "未设风格"}`);
        await cacheProjectDetail(p);
        setOfflineHint("");
        const lock = await getLock(pid);
        if (lock.readonly) {
          setReadonly(true);
          setLockMsg(`只读：${lock.holder || "他人"} 正在编辑`);
        } else {
          await acquireLock(pid);
          setReadonly(false);
          setLockMsg("编辑锁：你持有中");
        }
        const list = await listProjectAssets(pid);
        setAssets(list);
        try {
          const ly = await getLyrics(pid);
          setLyricSecs(ly.sections || []);
        } catch {
          setLyricSecs([]);
        }
        try {
          const fm = await getForm(pid);
          setFormSecs(fm.sections || []);
        } catch {
          setFormSecs([]);
        }
        for (const a of list.filter((x) => x.ready)) {
          try {
            const buf = await fetchAssetArrayBuffer(pid, a.id);
            await cacheAudioAsset(pid, a, buf);
          } catch {
            /* cache best-effort */
          }
        }
      } catch (e) {
        const cached = await readCachedProjectDetail(pid);
        const cachedAssets = await listCachedAudioMeta(pid);
        if (cached || cachedAssets.length) {
          setName(String(cached?.name ?? `工程 #${pid}`));
          setRevision(Number(cached?.revision ?? 0));
          setMeta(
            `${cached?.bpm ?? "?"} BPM · ${cached?.key ?? "?"} · ${cached?.style || "未设风格"}`,
          );
          setReadonly(true);
          setAssets(
            cachedAssets.map((a) => ({
              id: a.id,
              project_id: pid,
              variant_id: null,
              role: a.role,
              ready: a.ready,
              peaks: a.peaks,
              checksum: a.checksum,
              format: "wav",
              duration_ms: 0,
              revision: 0,
              stream_path: "",
            })),
          );
          setOfflineHint(
            isOnline()
              ? "请求失败，已用本地工程/音频缓存（只读）"
              : "离线：已缓存资产可播 · AI 已拦截（CAP-AUDIO-08）",
          );
          setLockMsg("离线/缓存模式");
        } else {
          setLockMsg(e instanceof Error ? e.message : "打开失败");
        }
      }
    })();
  }, [pid, nav]);

  async function unlockAudio() {
    setErr("");
    try {
      const eng = engineRef.current!;
      await eng.ensureContext();
      eng.setMasterVolume(volume / 100);
      setNeedUnlock(false);
      for (const a of assets.filter((x) => x.ready)) {
        const role = a.role as TrackRole;
        if (!TRACK_ORDER.includes(role)) continue;
        let buf: ArrayBuffer | null = null;
        try {
          if (isOnline() && !offlineHint) {
            buf = await fetchAssetArrayBuffer(pid!, a.id);
            await cacheAudioAsset(pid!, a, buf);
          }
        } catch {
          /* fall through to cache */
        }
        if (!buf) {
          const hit = await readCachedAudioAsset(pid!, a.id);
          if (hit) buf = hit.bytes;
        }
        if (!buf) continue;
        await eng.loadTrack(
          {
            role,
            assetId: a.id,
            ready: true,
            peaks: a.peaks || [],
            muted: Boolean(muteMap[role]),
            solo: Boolean(soloMap[role]),
          },
          buf,
        );
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "启用声音失败");
    }
  }

  const aiBlocked = offline || Boolean(offlineHint);

  const readyCount = assets.filter((a) => a.ready).length;
  const transportDisabled = readyCount === 0 || needUnlock;

  if (!pid) return null;

  return (
    <div className="studio">
      {offline || offlineHint ? (
        <div className="offline-bar" data-testid="offline-bar">
          <span className="tag warn">{offline ? "离线" : "缓存"}</span>
          <span>
            {offlineHint ||
              "离线：已缓存资产可播 · 生成/重生/同步已拦截（OFFLINE_AI_BLOCKED）"}
          </span>
        </div>
      ) : null}

      <div className="row" style={{ marginBottom: 12 }}>
        <Link to="/projects" className="btn ghost">
          ← 工程列表
        </Link>
        <strong>{name || `工程 #${pid}`}</strong>
        <span className="tag">{meta}</span>
        <span className={`tag ${readyCount ? "ok" : "warn"}`}>
          {readyCount ? `资产 ready · ${readyCount}` : "尚无 AudioAsset"}
        </span>
        <span className={`tag ${readonly ? "warn" : "ok"}`}>{lockMsg}</span>
        <div className="spacer" />
        <div className="transport">
          <button
            type="button"
            className={`btn ${playing ? "" : "primary"}`}
            disabled={transportDisabled}
            onClick={() => {
              const eng = engineRef.current!;
              if (eng.isPlaying()) {
                eng.pause();
                notifyStudioStopped();
              } else {
                notifyStudioStarted();
                eng.play();
              }
            }}
            title={playing ? "暂停" : "播放"}
          >
            {playing ? "❚❚" : "▶"}
          </button>
          <button
            type="button"
            className="btn"
            disabled={transportDisabled}
            onClick={() => {
              engineRef.current?.stop();
              notifyStudioStopped();
            }}
            title="停止"
          >
            ⏹
          </button>
          <span className="time">{timeLabel}</span>
          <input
            className="scrub"
            type="range"
            min={0}
            max={100}
            value={scrub}
            disabled={transportDisabled}
            title="定位 playhead"
            onChange={(e) => {
              const v = Number(e.target.value);
              setScrub(v);
              const eng = engineRef.current!;
              const d = eng.duration();
              if (d > 0) eng.seek((v / 100) * d);
            }}
          />
          <input
            type="range"
            min={0}
            max={100}
            value={volume}
            title="主音量"
            style={{ width: 72 }}
            onChange={(e) => {
              const v = Number(e.target.value);
              setVolume(v);
              engineRef.current?.setMasterVolume(v / 100);
            }}
          />
        </div>
        <button type="button" className="btn primary" onClick={() => setAiOpen((v) => !v)}>
          AI
        </button>
        <Link to="/generate" className="btn">
          生成
        </Link>
        <Link to="/versions" className="btn">
          版本
        </Link>
        <Link to="/export" className="btn">
          导出
        </Link>
        <button
          type="button"
          className="btn"
          disabled={readonly}
          onClick={() => {
            void saveDraft(pid, { name, note: "studio-local-draft" }, revision);
            setLockMsg("本地草稿已写入 IndexedDB");
          }}
        >
          存草稿
        </button>
      </div>

      {needUnlock ? (
        <div className="unlock-card">
          <h2 style={{ marginTop: 0 }}>启用声音</h2>
          <p className="sub">浏览器要求用户手势后才能出声（AudioContext · S-AUDIO-05）</p>
          <button type="button" className="btn primary" onClick={() => void unlockAudio()}>
            点击启用试听
          </button>
          {readyCount === 0 ? (
            <p className="sub" style={{ marginTop: 12, marginBottom: 0 }}>
              当前无就绪资产 — 可先去生成（cloud=Mureka · local=MusicGen）
            </p>
          ) : null}
        </div>
      ) : null}
      {err ? <p className="err">{err}</p> : null}

      {aiOpen ? (
        <div className="panel" style={{ padding: 12 }}>
          <div className="row" style={{ margin: 0 }}>
            <strong>AI 能力</strong>
            <span className="sub" style={{ margin: 0 }}>
              制作台入口（侧栏亦可）· 未测通运行时将阻止开跑
            </span>
          </div>
          {aiBlocked ? (
            <p className="err" style={{ marginTop: 8 }}>
              OFFLINE_AI_BLOCKED · 离线/缓存模式下禁用 AI 开跑
            </p>
          ) : null}
          <div className="row" style={{ margin: "8px 0 0" }}>
            <Link
              to="/generate"
              className={`btn primary ${aiBlocked ? "disabled" : ""}`}
              aria-disabled={aiBlocked}
              onClick={(e) => {
                if (aiBlocked) e.preventDefault();
              }}
            >
              生成音乐
            </Link>
            <Link to="/lyrics" className="btn">
              写歌词
            </Link>
            <Link to="/suggest" className="btn">
              乐理建议
            </Link>
            <Link
              to="/generate?mode=regen"
              className={`btn ${aiBlocked ? "disabled" : ""}`}
              aria-disabled={aiBlocked}
              onClick={(e) => {
                if (aiBlocked) e.preventDefault();
              }}
            >
              局部重生
            </Link>
            <Link to="/lexicon" className="btn">
              词库扩写
            </Link>
            <Link to="/models" className="btn ghost">
              配置模型 →
            </Link>
          </div>
        </div>
      ) : null}

      <div className="timeline">
        <div className="sections">
          {(formSecs.length
            ? formSecs.map((s) => s.label)
            : ["Intro", "Verse", "Pre", "Chorus", "Bridge", "Outro"]
          ).map((s, i) => (
            <div key={`${s}-${i}`} className={i === 1 ? "active" : undefined}>
              {s}
            </div>
          ))}
        </div>
        <div className="ruler">
          <div className="meta" style={{ padding: "0 8px", lineHeight: "28px", color: "var(--text-dim)" }}>
            段落 / 轨
          </div>
          <div className="marks">
            {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
              <span key={n}>{n}</span>
            ))}
          </div>
        </div>
        {TRACK_ORDER.map((role) => {
          const asset = assets.find((a) => a.role === role);
          const ready = Boolean(asset?.ready);
          const peaks = asset?.peaks?.length ? asset.peaks : [];
          const muted = Boolean(muteMap[role]);
          const solo = Boolean(soloMap[role]);
          return (
            <div className="track" key={role}>
              <div className="meta">
                <span style={{ color: ROLE_COLOR[role] }}>●</span>
                <span>{ROLE_LABEL[role]}</span>
                <button
                  type="button"
                  className={`btn mute ${muted ? "on" : ""}`}
                  style={{ padding: "2px 6px" }}
                  disabled={!ready || needUnlock}
                  onClick={() => {
                    const next = !muted;
                    setMuteMap((m) => ({ ...m, [role]: next }));
                    engineRef.current?.setMute(role, next);
                  }}
                >
                  M
                </button>
                <button
                  type="button"
                  className={`btn solo ${solo ? "on" : ""}`}
                  style={{ padding: "2px 6px" }}
                  disabled={!ready || needUnlock}
                  onClick={() => {
                    const next = !solo;
                    setSoloMap((m) => ({ ...m, [role]: next }));
                    engineRef.current?.setSolo(role, next);
                  }}
                >
                  S
                </button>
              </div>
              <div className="lane">
                {ready && peaks.length ? (
                  <div className="peaks" style={{ color: ROLE_COLOR[role] }}>
                    {peaks.map((p, i) => (
                      <i
                        key={i}
                        style={{
                          height: `${Math.max(8, p * 100)}%`,
                          background: ROLE_COLOR[role],
                        }}
                      />
                    ))}
                  </div>
                ) : (
                  <span className={`tag ${ready ? "ok" : "warn"}`}>
                    {ready ? "ready · 无峰值" : "音频未就绪 · AUDIO_NOT_READY"}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
      <p className="sub" style={{ marginTop: 8, marginBottom: 0 }}>
        真峰值 / Mute·Solo · 对齐 visual v2 · 无资产时运输条禁用
      </p>

      <div className="panel" style={{ marginTop: 12, padding: 12 }}>
        <strong>歌词跟唱</strong>
        <p className="sub" style={{ marginTop: 4 }}>
          由播放头驱动高亮 · CAP-LYRIC-FOLLOW
        </p>
        <LyricsFollowPanel
          sections={lyricSecs}
          currentTimeMs={playheadMs}
          playing={playing}
          onSeekMs={(ms) => {
            engineRef.current?.seek(ms / 1000);
            setPlayheadMs(ms);
          }}
        />
      </div>
    </div>
  );
}
