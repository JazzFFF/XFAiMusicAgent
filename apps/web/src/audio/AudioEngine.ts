/** Web Audio engine for Studio / A-B — PRODUCT CAP-AUDIO / CAP-AB-03. */

export type TrackRole = "master" | "drums" | "bass" | "vocals" | "other";

export type EngineTrack = {
  role: TrackRole;
  assetId: number;
  ready: boolean;
  peaks: number[];
  buffer?: AudioBuffer;
  muted: boolean;
  solo: boolean;
};

type TrackSlot = {
  gain: GainNode;
  source: AudioBufferSourceNode | null;
  data: EngineTrack;
};

export class AudioEngine {
  private ctx: AudioContext | null = null;
  private masterGain: GainNode | null = null;
  private tracks = new Map<TrackRole, TrackSlot>();
  /** A/B side masters for side-by-side compare */
  private ab = new Map<"A" | "B", TrackSlot>();
  private listenSide: "A" | "B" = "A";
  private abMode = false;
  private startedAt = 0;
  private offset = 0;
  private playing = false;
  private unlocked = false;

  async ensureContext(): Promise<AudioContext> {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.masterGain = this.ctx.createGain();
      this.masterGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") {
      await this.ctx.resume();
    }
    this.unlocked = true;
    return this.ctx;
  }

  isUnlocked() {
    return this.unlocked;
  }

  setMasterVolume(v01: number) {
    if (this.masterGain) this.masterGain.gain.value = Math.min(1, Math.max(0, v01));
  }

  async loadTrack(track: EngineTrack, arrayBuffer: ArrayBuffer) {
    this.abMode = false;
    const ctx = await this.ensureContext();
    const buffer = await ctx.decodeAudioData(arrayBuffer.slice(0));
    const prev = this.tracks.get(track.role);
    if (prev?.source) {
      try {
        prev.source.stop();
      } catch {
        /* */
      }
    }
    const gain = ctx.createGain();
    gain.connect(this.masterGain!);
    this.tracks.set(track.role, {
      gain,
      source: null,
      data: { ...track, buffer, ready: true },
    });
    this.applyMuteSolo();
  }

  /** Load A or B master for side-by-side; shared playhead. */
  async loadAbSide(side: "A" | "B", track: EngineTrack, arrayBuffer: ArrayBuffer) {
    this.abMode = true;
    const ctx = await this.ensureContext();
    const buffer = await ctx.decodeAudioData(arrayBuffer.slice(0));
    const prev = this.ab.get(side);
    if (prev?.source) {
      try {
        prev.source.stop();
      } catch {
        /* */
      }
    }
    const gain = ctx.createGain();
    gain.connect(this.masterGain!);
    this.ab.set(side, {
      gain,
      source: null,
      data: { ...track, buffer, ready: true, role: "master" },
    });
    this.applyAbGains();
  }

  setListenSide(side: "A" | "B") {
    this.listenSide = side;
    this.applyAbGains();
  }

  getListenSide() {
    return this.listenSide;
  }

  getAbPeaks(side: "A" | "B"): number[] {
    return this.ab.get(side)?.data.peaks || [];
  }

  isAbReady(side: "A" | "B") {
    return Boolean(this.ab.get(side)?.data.ready && this.ab.get(side)?.data.buffer);
  }

  private applyAbGains() {
    for (const [side, slot] of this.ab) {
      slot.gain.gain.value = side === this.listenSide ? 1 : 0;
    }
  }

  setMute(role: TrackRole, muted: boolean) {
    const t = this.tracks.get(role);
    if (!t) return;
    t.data.muted = muted;
    this.applyMuteSolo();
  }

  setSolo(role: TrackRole, solo: boolean) {
    const t = this.tracks.get(role);
    if (!t) return;
    t.data.solo = solo;
    this.applyMuteSolo();
  }

  private applyMuteSolo() {
    const anySolo = [...this.tracks.values()].some((t) => t.data.solo);
    for (const t of this.tracks.values()) {
      const audible = t.data.ready && !t.data.muted && (!anySolo || t.data.solo);
      t.gain.gain.value = audible ? 1 : 0;
    }
  }

  play() {
    if (!this.ctx || !this.masterGain) return;
    this.stopSources(false);
    const ctx = this.ctx;
    this.startedAt = ctx.currentTime;
    const slots: TrackSlot[] = this.abMode
      ? [...this.ab.values()]
      : [...this.tracks.values()];
    for (const t of slots) {
      if (!t.data.buffer || !t.data.ready) continue;
      const src = ctx.createBufferSource();
      src.buffer = t.data.buffer;
      src.connect(t.gain);
      src.start(0, this.offset);
      t.source = src;
    }
    if (this.abMode) this.applyAbGains();
    this.playing = true;
  }

  pause() {
    if (!this.ctx || !this.playing) return;
    this.offset = this.currentTime();
    this.stopSources(false);
    this.playing = false;
  }

  stop() {
    this.offset = 0;
    this.stopSources(false);
    this.playing = false;
  }

  seek(seconds: number) {
    this.offset = Math.max(0, seconds);
    if (this.playing) this.play();
  }

  currentTime(): number {
    if (!this.ctx) return this.offset;
    if (!this.playing) return this.offset;
    return this.offset + (this.ctx.currentTime - this.startedAt);
  }

  duration(): number {
    let d = 0;
    const slots = this.abMode ? this.ab.values() : this.tracks.values();
    for (const t of slots) {
      if (t.data.buffer) d = Math.max(d, t.data.buffer.duration);
    }
    return d;
  }

  isPlaying() {
    return this.playing;
  }

  getTracks(): EngineTrack[] {
    return [...this.tracks.values()].map((t) => ({ ...t.data }));
  }

  private stopSources(resetOffset: boolean) {
    for (const t of this.tracks.values()) {
      if (t.source) {
        try {
          t.source.stop();
        } catch {
          /* */
        }
        t.source = null;
      }
    }
    for (const t of this.ab.values()) {
      if (t.source) {
        try {
          t.source.stop();
        } catch {
          /* */
        }
        t.source = null;
      }
    }
    if (resetOffset) this.offset = 0;
  }

  dispose() {
    this.stop();
    void this.ctx?.close();
    this.ctx = null;
    this.tracks.clear();
    this.ab.clear();
  }
}
