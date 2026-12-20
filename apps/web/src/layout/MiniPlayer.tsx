import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getPlayerEngine } from "../audio/PlayerEngine";
import { onListenShouldPause } from "../audio/playbackBus";
import "./MiniPlayer.css";

function fmt(sec: number) {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

export function MiniPlayer() {
  const eng = getPlayerEngine();
  const nav = useNavigate();
  const [, tick] = useState(0);
  const [showQueue, setShowQueue] = useState(false);
  const [mutexHint, setMutexHint] = useState(false);

  useEffect(() => {
    const unsub = eng.subscribe(() => tick((n) => n + 1));
    const unpause = onListenShouldPause(() => eng.pause());
    return () => {
      unsub();
      unpause();
    };
  }, [eng]);

  useEffect(() => {
    if (eng.isPlaying()) {
      setMutexHint(true);
      const t = window.setTimeout(() => setMutexHint(false), 3500);
      return () => window.clearTimeout(t);
    }
  }, [eng, eng.isPlaying()]);

  const cur = eng.getCurrent();
  if (!cur) return null;

  const rawDur = eng.duration() || cur.duration_ms / 1000 || 0;
  const canSeek = eng.canSeek() && rawDur > 0;
  const dur = canSeek ? rawDur : 1;
  const t = eng.currentTime();
  const pct = canSeek ? Math.min(100, (t / dur) * 100) : 0;
  const shuffle = eng.getShuffle();
  const loop = eng.getLoop();

  return (
    <>
      {mutexHint ? (
        <div className="listen-mutex-banner" data-testid="mutex-banner">
          已暂停制作台试听 · 正在使用听歌播放器
        </div>
      ) : null}
      <div className="mini-player" data-testid="mini-player">
        <button
          type="button"
          className="mini-meta mini-meta-btn"
          data-testid="mini-open-now"
          onClick={() => nav("/now-playing")}
        >
          <div className="mini-title">{cur.title}</div>
          <div className="mini-artist">
            {cur.source} · {cur.artist || "—"} · 点进详情
          </div>
        </button>
        <div className="mini-center">
          <div className="mini-transport">
            <button type="button" className="btn" onClick={() => void eng.prev()}>
              ⏮
            </button>
            <button type="button" className="btn primary" onClick={() => void eng.toggle()}>
              {eng.isPlaying() ? "❚❚" : "▶"}
            </button>
            <button type="button" className="btn" onClick={() => void eng.next()}>
              ⏭
            </button>
            <span className="mini-time">
              {fmt(t)} / {canSeek ? fmt(rawDur) : "—:—"}
            </span>
          </div>
          <input
            className="mini-seek"
            data-testid="mini-seek"
            type="range"
            min={0}
            max={100}
            value={pct}
            disabled={!canSeek}
            title={canSeek ? "拖拽跳转" : "时长未知，不可 Seek"}
            onChange={(e) => {
              if (!canSeek) return;
              eng.seek((Number(e.target.value) / 100) * rawDur);
            }}
          />
        </div>
        <div className="mini-right">
          <div className="mini-mode" data-testid="mini-mode">
            <button
              type="button"
              className={`btn${!shuffle && loop !== "one" ? " primary" : ""}`}
              data-testid="mode-order"
              onClick={() => {
                eng.setShuffle(false);
                if (loop === "one") eng.setLoop("all");
              }}
            >
              顺序
            </button>
            <button
              type="button"
              className={`btn${shuffle ? " primary" : ""}`}
              data-testid="mode-shuffle"
              onClick={() => eng.setShuffle(!shuffle)}
            >
              随机
            </button>
            <button
              type="button"
              className={`btn${loop === "one" ? " primary" : ""}`}
              data-testid="mode-one"
              onClick={() => {
                eng.setShuffle(false);
                eng.setLoop(loop === "one" ? "all" : "one");
              }}
            >
              单曲
            </button>
          </div>
          <button
            type="button"
            className="btn"
            data-testid="open-queue"
            onClick={() => setShowQueue((v) => !v)}
          >
            队列
          </button>
        </div>
        {showQueue ? (
          <div className="mini-queue" data-testid="queue-drawer">
            <h4>播放队列</h4>
            <ol>
              {eng.getQueue().map((tr, i) => (
                <li key={`${tr.id}-${i}`} className={i === eng.getIndex() ? "on" : ""}>
                  {tr.title}{" "}
                  <button type="button" className="btn" onClick={() => eng.removeAt(i)}>
                    移除
                  </button>
                </li>
              ))}
            </ol>
            <button type="button" className="btn" onClick={() => eng.clear()}>
              清空并关闭
            </button>
          </div>
        ) : null}
      </div>
    </>
  );
}
