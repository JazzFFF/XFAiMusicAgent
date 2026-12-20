/** Listen-line player (CAP-PLAYER) — separate from Studio AudioEngine. */

import { getToken } from "../api/client";
import { trackStreamUrl, type TrackRow } from "../api/library";
import { isOnline } from "../offline/idb";
import { readTrackCache } from "../offline/trackCache";
import { notifyListenStarted } from "./playbackBus";

export type LoopMode = "off" | "one" | "all";

type Listener = () => void;

export class PlayerEngine {
  private audio = new Audio();
  private queue: TrackRow[] = [];
  private index = 0;
  private loop: LoopMode = "all";
  private shuffle = false;
  private listeners = new Set<Listener>();
  private objectUrl: string | null = null;

  constructor() {
    this.audio.preload = "auto";
    this.audio.addEventListener("timeupdate", () => this.emit());
    this.audio.addEventListener("ended", () => void this.onEnded());
    this.audio.addEventListener("play", () => this.emit());
    this.audio.addEventListener("pause", () => this.emit());
  }

  subscribe(fn: Listener): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit() {
    this.listeners.forEach((f) => f());
  }

  getQueue() {
    return this.queue.slice();
  }

  getCurrent(): TrackRow | null {
    return this.queue[this.index] || null;
  }

  getIndex() {
    return this.index;
  }

  isPlaying() {
    return !this.audio.paused;
  }

  currentTime() {
    return this.audio.currentTime || 0;
  }

  duration() {
    return this.audio.duration || 0;
  }

  getLoop() {
    return this.loop;
  }

  setLoop(mode: LoopMode) {
    this.loop = mode;
    this.emit();
  }

  getShuffle() {
    return this.shuffle;
  }

  setShuffle(on: boolean) {
    this.shuffle = Boolean(on);
    this.emit();
  }

  /** True when seek UI may drive the engine (finite duration). */
  canSeek() {
    const d = this.duration();
    const cur = this.getCurrent();
    const fallback = cur ? (cur.duration_ms || 0) / 1000 : 0;
    return (Number.isFinite(d) && d > 0) || fallback > 0;
  }

  setQueue(tracks: TrackRow[], startIndex = 0) {
    this.queue = tracks.filter((t) => t.ready);
    this.index = Math.max(0, Math.min(startIndex, this.queue.length - 1));
    this.emit();
  }

  async playTrack(track: TrackRow, queue?: TrackRow[]) {
    if (!track.ready) throw new Error("AUDIO_NOT_READY");
    if (queue) this.setQueue(queue, queue.findIndex((t) => t.id === track.id));
    else if (!this.queue.find((t) => t.id === track.id)) {
      this.queue = [track];
      this.index = 0;
    } else {
      this.index = this.queue.findIndex((t) => t.id === track.id);
    }
    await this.loadCurrent();
    notifyListenStarted();
    await this.audio.play();
    this.emit();
  }

  private revokeObjectUrl() {
    if (this.objectUrl) {
      URL.revokeObjectURL(this.objectUrl);
      this.objectUrl = null;
    }
  }

  private async loadCurrent() {
    const t = this.getCurrent();
    if (!t) throw new Error("EMPTY_QUEUE");
    this.revokeObjectUrl();

    if (!isOnline()) {
      const cached = await readTrackCache(t.id);
      if (!cached) throw new Error("OFFLINE_TRACK_MISSING");
      this.objectUrl = URL.createObjectURL(new Blob([cached]));
      this.audio.src = this.objectUrl;
      await this.audio.load();
      return;
    }

    const token = getToken();
    const res = await fetch(trackStreamUrl(t.id), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("STREAM_FAILED");
    const blob = await res.blob();
    this.objectUrl = URL.createObjectURL(blob);
    this.audio.src = this.objectUrl;
    await this.audio.load();
  }

  async play() {
    if (!this.getCurrent()) return;
    if (!this.audio.src) await this.loadCurrent();
    notifyListenStarted();
    await this.audio.play();
    this.emit();
  }

  pause() {
    this.audio.pause();
    this.emit();
  }

  async toggle() {
    if (this.isPlaying()) this.pause();
    else await this.play();
  }

  seek(seconds: number) {
    if (!this.canSeek() && !Number.isFinite(this.audio.duration)) return;
    const max = Number.isFinite(this.audio.duration) && this.audio.duration > 0 ? this.audio.duration : seconds;
    this.audio.currentTime = Math.max(0, Math.min(seconds, max || seconds));
    this.emit();
  }

  private pickShuffleIndex(exclude: number): number {
    if (this.queue.length <= 1) return 0;
    let n = exclude;
    let guard = 0;
    while (n === exclude && guard++ < 24) {
      n = Math.floor(Math.random() * this.queue.length);
    }
    return n;
  }

  async next() {
    if (!this.queue.length) return;
    if (this.shuffle && this.queue.length > 1) {
      this.index = this.pickShuffleIndex(this.index);
    } else if (this.index >= this.queue.length - 1) {
      if (this.loop === "all") this.index = 0;
      else return;
    } else this.index += 1;
    await this.loadCurrent();
    notifyListenStarted();
    await this.audio.play();
    this.emit();
  }

  async prev() {
    if (!this.queue.length) return;
    if (this.audio.currentTime > 3) {
      this.seek(0);
      return;
    }
    if (this.shuffle && this.queue.length > 1) {
      this.index = this.pickShuffleIndex(this.index);
    } else if (this.index <= 0) {
      if (this.loop === "all") this.index = this.queue.length - 1;
      else {
        this.seek(0);
        return;
      }
    } else this.index -= 1;
    await this.loadCurrent();
    notifyListenStarted();
    await this.audio.play();
    this.emit();
  }

  private async onEnded() {
    if (this.loop === "one") {
      this.seek(0);
      await this.audio.play();
      return;
    }
    if (this.index < this.queue.length - 1 || this.loop === "all") {
      await this.next();
    } else {
      this.emit();
    }
  }

  clear() {
    this.pause();
    this.revokeObjectUrl();
    this.audio.removeAttribute("src");
    this.queue = [];
    this.index = 0;
    this.emit();
  }

  removeAt(index: number) {
    if (index < 0 || index >= this.queue.length) return;
    const wasCurrent = index === this.index;
    this.queue.splice(index, 1);
    if (!this.queue.length) {
      this.clear();
      return;
    }
    if (index < this.index) this.index -= 1;
    else if (wasCurrent) {
      this.index = Math.min(index, this.queue.length - 1);
      void this.loadCurrent().then(() => {
        if (this.isPlaying()) void this.audio.play();
        this.emit();
      });
      return;
    }
    this.emit();
  }

  insertNext(tracks: TrackRow[]) {
    const ready = tracks.filter((t) => t.ready);
    if (!ready.length) return;
    const at = this.index + 1;
    this.queue.splice(at, 0, ...ready);
    this.emit();
  }
}

let singleton: PlayerEngine | null = null;

export function getPlayerEngine(): PlayerEngine {
  if (!singleton) singleton = new PlayerEngine();
  return singleton;
}
