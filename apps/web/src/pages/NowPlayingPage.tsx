import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getPlayerEngine } from "../audio/PlayerEngine";

/**
 * 对齐清单 · W12 NowPlaying
 * - 封面位 + 标题 + seek + 上/下一首 + 循环 + 队列抽屉
 * - 禁假进度：seek 真改 playhead
 */

function fmt(sec: number) {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

export function NowPlayingPage() {
  const eng = getPlayerEngine();
  const [, tick] = useState(0);

  useEffect(() => eng.subscribe(() => tick((n) => n + 1)), [eng]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable)) {
        return;
      }
      if (e.code === "Space") {
        e.preventDefault();
        void eng.toggle();
      } else if (e.code === "ArrowLeft") {
        eng.seek(Math.max(0, eng.currentTime() - 5));
      } else if (e.code === "ArrowRight") {
        eng.seek(eng.currentTime() + 5);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [eng]);

  const cur = eng.getCurrent();
  const queue = eng.getQueue();
  const rawDur = eng.duration() || (cur ? cur.duration_ms / 1000 : 0) || 0;
  const canSeek = eng.canSeek() && rawDur > 0;
  const dur = canSeek ? rawDur : 1;
  const t = eng.currentTime();
  const pct = canSeek ? Math.min(100, (t / dur) * 100) : 0;
  const shuffle = eng.getShuffle();
  const loop = eng.getLoop();

  if (!cur) {
    return (
      <div className="panel" data-testid="now-playing-empty">
        <h1>正在播放</h1>
        <p className="sub">队列为空 · 从曲库或歌单点播</p>
        <Link to="/library">去音乐库</Link> · <Link to="/playlists">去歌单</Link>
      </div>
    );
  }

  return (
    <div className="panel" data-testid="now-playing-page">
      <h1>正在播放</h1>
      <p className="sub">空格播停 · ←/→ seek（输入框聚焦时不抢）</p>
      <div style={{ display: "grid", gridTemplateColumns: "200px 1fr", gap: 20, marginTop: 12 }}>
        <div
          data-testid="now-cover"
          style={{
            width: 200,
            height: 200,
            borderRadius: 12,
            background: "var(--cover-tint, var(--bg-3))",
            border: "1px solid var(--line)",
          }}
        />
        <div>
          <h2 style={{ margin: "0 0 4px" }} data-testid="now-title">
            {cur.title}
          </h2>
          <p className="sub" style={{ margin: 0 }}>
            {cur.artist || "—"} · {cur.source}
          </p>
          <input
            data-testid="seek-bar"
            className="mini-seek"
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
            style={{ width: "100%", margin: "12px 0" }}
          />
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <span className="sub">{fmt(t)}</span>
            <span className="sub">{canSeek ? fmt(rawDur) : "—:—"}</span>
          </div>
          <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
            <button type="button" className="btn" onClick={() => void eng.prev()}>
              上一首
            </button>
            <button type="button" className="btn primary" data-testid="now-toggle" onClick={() => void eng.toggle()}>
              {eng.isPlaying() ? "暂停" : "播放"}
            </button>
            <button type="button" className="btn" onClick={() => void eng.next()}>
              下一首
            </button>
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
        </div>
      </div>

      <div data-testid="queue-drawer" style={{ marginTop: 20 }}>
        <h3>队列</h3>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <tbody>
            {queue.map((tr, i) => (
              <tr key={`${tr.id}-${i}`} style={i === eng.getIndex() ? { background: "rgba(34,211,238,0.08)" } : undefined}>
                <td>{i === eng.getIndex() ? "播" : i + 1}</td>
                <td>{tr.title}</td>
                <td>
                  <button type="button" className="btn" data-testid={`queue-remove-${i}`} onClick={() => eng.removeAt(i)}>
                    移除
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <button type="button" className="btn" style={{ marginTop: 8 }} data-testid="queue-clear" onClick={() => eng.clear()}>
          清空队列
        </button>
      </div>
    </div>
  );
}
