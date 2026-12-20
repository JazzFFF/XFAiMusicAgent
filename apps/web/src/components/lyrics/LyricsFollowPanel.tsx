import type { FollowSection } from "../../lyrics/FollowSync";
import { mapFollow } from "../../lyrics/FollowSync";

type Props = {
  sections: FollowSection[];
  currentTimeMs: number;
  playing: boolean;
  onSeekMs?: (ms: number) => void;
  emptyCtaHref?: string;
};

export function LyricsFollowPanel({
  sections,
  currentTimeMs,
  playing,
  onSeekMs,
  emptyCtaHref = "/lyrics",
}: Props) {
  const mapped = mapFollow(sections, currentTimeMs);
  if (mapped.reason === "empty") {
    return (
      <div className="card" style={{ padding: 16, textAlign: "center" }}>
        <p className="sub">LYRICS_EMPTY · 还没有歌词</p>
        <a className="btn primary" href={emptyCtaHref}>
          去歌词工坊
        </a>
      </div>
    );
  }
  if (mapped.reason === "no_timeline") {
    return (
      <div>
        <p className="sub" style={{ border: "1px solid var(--warn)", padding: 8, borderRadius: 6 }}>
          LYRICS_NO_TIMELINE · 有词但无时间轴，无法跟唱高亮（非假动画）
        </p>
        <ol style={{ paddingLeft: 18 }}>
          {sections.map((s, i) => (
            <li key={i} style={{ marginBottom: 8 }}>
              <strong>{s.section}</strong>
              <div className="sub" style={{ whiteSpace: "pre-wrap" }}>
                {s.text}
              </div>
            </li>
          ))}
        </ol>
      </div>
    );
  }

  return (
    <div>
      <p className="sub">
        {playing ? "跟唱中" : "已暂停 · 高亮冻结"} · active=
        {mapped.activeIndex == null ? "—" : `#${mapped.activeIndex + 1}`}
      </p>
      <table className="table">
        <tbody>
          {sections.map((s, i) => (
            <tr
              key={i}
              className={i === mapped.activeIndex ? "on" : undefined}
              style={
                i === mapped.activeIndex
                  ? { background: "rgba(34, 211, 238, 0.12)", boxShadow: "inset 3px 0 0 var(--accent)" }
                  : undefined
              }
              onClick={() => {
                if (s.start_ms != null && onSeekMs) onSeekMs(Number(s.start_ms));
              }}
            >
              <td style={{ width: 28 }}>{i + 1}</td>
              <td style={{ width: 88 }}>
                <span className="tag">{s.section}</span>
              </td>
              <td style={{ whiteSpace: "pre-wrap", cursor: onSeekMs ? "pointer" : "default" }}>
                {s.text}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="sub">点击行 → seek 到段起点</p>
    </div>
  );
}
