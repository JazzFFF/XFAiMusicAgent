"""Minimal SMF Type-0 MIDI writer from midi_json (S-MIDI-01=B)."""

from __future__ import annotations

import struct
from typing import Any


def _vlq(value: int) -> bytes:
    value = max(0, int(value))
    buf = [value & 0x7F]
    value >>= 7
    while value:
        buf.append(0x80 | (value & 0x7F))
        value >>= 7
    return bytes(reversed(buf))


_NOTE_MAP = {
    "C": 0,
    "C#": 1,
    "DB": 1,
    "D": 2,
    "D#": 3,
    "EB": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "GB": 6,
    "G": 7,
    "G#": 8,
    "AB": 8,
    "A": 9,
    "A#": 10,
    "BB": 10,
    "B": 11,
}


def _pitch_to_midi(pitch: Any) -> int:
    if isinstance(pitch, int):
        return max(0, min(127, pitch))
    s = str(pitch or "C4").strip().upper().replace(" ", "")
    if s.isdigit():
        return max(0, min(127, int(s)))
    # A4, C#5, BB3
    i = 1
    if len(s) > 1 and s[1] in "#B":
        i = 2
    name = s[:i]
    oct_s = s[i:] or "4"
    try:
        octv = int(oct_s)
    except ValueError:
        octv = 4
    base = _NOTE_MAP.get(name, 0)
    return max(0, min(127, (octv + 1) * 12 + base))


def _chord_root_midi(symbol: str) -> int:
    s = str(symbol or "C").strip()
    root = s[0].upper()
    if len(s) > 1 and s[1] in "#b":
        root = s[:2].replace("b", "B").upper()
        if root.endswith("B") and len(root) == 2 and root[0] != "B":
            root = root[0] + "B"
    return _pitch_to_midi(f"{root}3")


def build_midi_bytes(kind: str, payload: dict[str, Any], *, ppq: int = 480) -> bytes:
    """Return non-empty Standard MIDI File bytes."""
    events: list[tuple[int, bytes]] = []  # abs_tick, event_without_delta

    if kind == "harmony":
        chords = payload.get("chords") or []
        tick = 0
        if not chords:
            # still valid mid from progression string fallback
            prog = str(payload.get("harmony") or payload.get("progression") or "C")
            parts = [p.strip() for p in prog.replace("–", "-").replace("—", "-").split("-") if p.strip()]
            if not parts:
                parts = ["C"]
            for sym in parts:
                note = _chord_root_midi(sym)
                events.append((tick, bytes([0x90, note, 80])))
                events.append((tick + ppq * 2, bytes([0x80, note, 0])))
                tick += ppq * 2
        else:
            for ch in chords:
                if not isinstance(ch, dict):
                    continue
                bars = max(1, int(ch.get("duration_bars") or 2))
                start_bar = int(ch.get("start_bar") or 0)
                tick = start_bar * ppq * 4
                note = _chord_root_midi(str(ch.get("symbol") or "C"))
                dur = bars * ppq * 4
                events.append((tick, bytes([0x90, note, 80])))
                events.append((tick + dur, bytes([0x80, note, 0])))
    else:
        notes = payload.get("notes") or []
        if not notes:
            # one placeholder note — still non-empty authentic mid
            events.append((0, bytes([0x90, 60, 80])))
            events.append((ppq, bytes([0x80, 60, 0])))
        else:
            for n in notes:
                if not isinstance(n, dict):
                    continue
                pitch = _pitch_to_midi(n.get("pitch", 60))
                if n.get("start_tick") is not None:
                    start = int(n["start_tick"])
                elif n.get("start_ms") is not None:
                    start = int(float(n["start_ms"]) / 1000.0 * 2 * ppq)  # ~120bpm rough
                else:
                    start = 0
                dur = int(n.get("duration") or n.get("duration_tick") or ppq)
                vel = max(1, min(127, int(n.get("velocity") or 80)))
                events.append((start, bytes([0x90, pitch, vel])))
                events.append((start + max(1, dur), bytes([0x80, pitch, 0])))

    events.sort(key=lambda x: x[0])
    track = bytearray()
    # tempo meta ~120bpm
    track += _vlq(0) + bytes([0xFF, 0x51, 0x03, 0x07, 0xA1, 0x20])
    prev = 0
    for abs_t, ev in events:
        delta = max(0, abs_t - prev)
        prev = abs_t
        track += _vlq(delta) + ev
    track += _vlq(0) + bytes([0xFF, 0x2F, 0x00])

    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ppq)
    track_chunk = b"MTrk" + struct.pack(">I", len(track)) + bytes(track)
    out = header + track_chunk
    if len(out) < 16 or not out.startswith(b"MThd"):
        raise ValueError("MIDI_WRITE_FAILED")
    return out
