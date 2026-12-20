/** Wave9 · WebAudio chord pad (S-PAD-01=A). */

const TRIAD: Record<string, number[]> = {
  C: [0, 4, 7],
  Cm: [0, 3, 7],
  D: [2, 6, 9],
  Dm: [2, 5, 9],
  E: [4, 8, 11],
  Em: [4, 7, 11],
  F: [5, 9, 12],
  Fm: [5, 8, 12],
  G: [7, 11, 14],
  Gm: [7, 10, 14],
  A: [9, 13, 16],
  Am: [9, 12, 16],
  B: [11, 15, 18],
  Bm: [11, 14, 18],
};

function midiToFreq(m: number) {
  return 440 * Math.pow(2, (m - 69) / 12);
}

function parseSymbol(sym: string): number[] {
  const s = (sym || "").trim();
  if (!s) return [60, 64, 67];
  const base = s.replace(/maj7|min7|sus4|sus2|add9|dim|aug|7|9|11|13/gi, "");
  const key = Object.keys(TRIAD).find((k) => base === k || base.startsWith(k)) || "Am";
  return TRIAD[key].map((x) => 48 + x);
}

export type PadResult = { ok: true; bufferSeconds: number } | { ok: false; code: "PAD_UNAVAILABLE" | "HARMONY_EMPTY" };

let sharedCtx: AudioContext | null = null;
let stopFns: Array<() => void> = [];

export function stopHarmonyPad() {
  stopFns.forEach((f) => {
    try {
      f();
    } catch {
      /* */
    }
  });
  stopFns = [];
}

export async function playHarmonyPad(
  chords: { symbol: string }[],
  opts?: { beatSec?: number },
): Promise<PadResult> {
  stopHarmonyPad();
  if (!chords.length) return { ok: false, code: "HARMONY_EMPTY" };
  const AC = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AC) return { ok: false, code: "PAD_UNAVAILABLE" };
  try {
    if (!sharedCtx || sharedCtx.state === "closed") sharedCtx = new AC();
    if (sharedCtx.state === "suspended") await sharedCtx.resume();
  } catch {
    return { ok: false, code: "PAD_UNAVAILABLE" };
  }
  const ctx = sharedCtx;
  const beat = opts?.beatSec ?? 0.45;
  let t0 = ctx.currentTime + 0.02;
  let total = 0;
  for (const ch of chords) {
    const midis = parseSymbol(ch.symbol);
    const gains: GainNode[] = [];
    for (const m of midis) {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.value = midiToFreq(m);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(0.12, t0 + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + beat - 0.02);
      osc.connect(g);
      g.connect(ctx.destination);
      osc.start(t0);
      osc.stop(t0 + beat);
      gains.push(g);
      stopFns.push(() => {
        try {
          osc.stop();
        } catch {
          /* */
        }
      });
    }
    t0 += beat;
    total += beat;
  }
  return { ok: true, bufferSeconds: total };
}
