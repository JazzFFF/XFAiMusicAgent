/** Map playhead → active lyric section (CAP-LYRIC-FOLLOW). */

export type FollowSection = {
  section: string;
  text: string;
  start_ms?: number | null;
  end_ms?: number | null;
};

export type FollowResult = {
  activeIndex: number | null;
  reason?: "empty" | "no_timeline";
};

export function mapFollow(sections: FollowSection[], tMs: number): FollowResult {
  if (!sections.length) return { activeIndex: null, reason: "empty" };
  const timed = sections.some(
    (s) => s.start_ms != null && Number.isFinite(Number(s.start_ms)),
  );
  if (!timed) return { activeIndex: null, reason: "no_timeline" };

  let active: number | null = null;
  for (let i = 0; i < sections.length; i++) {
    const start = Number(sections[i].start_ms);
    if (!Number.isFinite(start)) continue;
    const nextStart =
      i + 1 < sections.length && sections[i + 1].start_ms != null
        ? Number(sections[i + 1].start_ms)
        : Number.POSITIVE_INFINITY;
    const endRaw = sections[i].end_ms;
    const end =
      endRaw != null && Number.isFinite(Number(endRaw))
        ? Number(endRaw)
        : nextStart;
    if (tMs >= start && tMs < end) {
      active = i;
      break;
    }
    if (tMs >= start) active = i;
  }
  return { activeIndex: active };
}
