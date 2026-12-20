/** Wire Media Session + desktop media keys → PlayerEngine (listen line only). */

import { getPlayerEngine } from "../audio/PlayerEngine";
import { isStudioTransportActive } from "../audio/playbackBus";
import { onDesktopMediaEvent } from "../api/desktop";

export function setupMediaSession(): void {
  if (typeof navigator === "undefined" || !("mediaSession" in navigator)) return;
  const eng = getPlayerEngine();

  const apply = () => {
    const cur = eng.getCurrent();
    if (!cur) {
      navigator.mediaSession.metadata = null;
      return;
    }
    navigator.mediaSession.metadata = new MediaMetadata({
      title: cur.title || "XFAiMusic",
      artist: cur.artist || "工作区曲库",
      album: "XFAiMusic",
    });
    navigator.mediaSession.playbackState = eng.isPlaying() ? "playing" : "paused";
    const dur = eng.duration();
    if (Number.isFinite(dur) && dur > 0) {
      try {
        navigator.mediaSession.setPositionState({
          duration: dur,
          playbackRate: 1,
          position: Math.min(Math.max(0, eng.currentTime()), dur),
        });
      } catch {
        /* platform may reject */
      }
    }
  };
  eng.subscribe(apply);
  apply();

  const act = async (fn: () => Promise<void> | void) => {
    if (isStudioTransportActive()) return;
    if (!eng.getQueue().length) return;
    await fn();
  };

  navigator.mediaSession.setActionHandler("play", () => void act(() => eng.play()));
  navigator.mediaSession.setActionHandler("pause", () => void act(() => eng.pause()));
  navigator.mediaSession.setActionHandler("previoustrack", () => void act(() => eng.prev()));
  navigator.mediaSession.setActionHandler("nexttrack", () => void act(() => eng.next()));

  try {
    navigator.mediaSession.setActionHandler("seekto", (details) => {
      void act(() => {
        if (details.seekTime != null && eng.canSeek()) eng.seek(details.seekTime);
      });
    });
  } catch {
    /* seekto unsupported — honest no claim */
  }

  try {
    navigator.mediaSession.setActionHandler("seekbackward", (details) => {
      void act(() => {
        const off = details.seekOffset || 10;
        eng.seek(Math.max(0, eng.currentTime() - off));
      });
    });
    navigator.mediaSession.setActionHandler("seekforward", (details) => {
      void act(() => {
        const off = details.seekOffset || 10;
        eng.seek(eng.currentTime() + off);
      });
    });
  } catch {
    /* optional */
  }
}

export async function setupDesktopMediaBridge(): Promise<() => void> {
  const eng = getPlayerEngine();
  return onDesktopMediaEvent((type: string) => {
    if (isStudioTransportActive()) return;
    if (!eng.getQueue().length) return;
    const t = (type || "").toLowerCase();
    if (t === "playpause" || t === "play_pause") void eng.toggle();
    else if (t === "next") void eng.next();
    else if (t === "prev" || t === "previous") void eng.prev();
    else if (t.startsWith("seek:")) {
      const sec = Number(t.slice(5));
      if (Number.isFinite(sec) && eng.canSeek()) eng.seek(sec);
    }
  });
}
