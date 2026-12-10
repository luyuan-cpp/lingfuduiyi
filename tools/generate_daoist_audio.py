#!/usr/bin/env python3
"""Generate authentic Daoist pentatonic (宫商角徵羽) BGM & game SFX WAV pack into ./art/audio.

Zero external dependencies (Python stdlib wave + math + struct). Deterministic output so
any machine reproduces crisp, warm Guqin/Guzheng-inspired loops and tactile game SFX.
"""

from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "art" / "audio"
SAMPLE_RATE = 22050

# D-major pentatonic scale (宫商角徵羽): D4, E4, F#4, A4, B4, D5, E5, F#5, A5
NOTES = {
    "D3": 146.83, "A3": 220.00, "B3": 246.94,
    "D4": 293.66, "E4": 329.63, "Fs4": 369.99, "A4": 440.00, "B4": 493.88,
    "D5": 587.33, "E5": 659.25, "Fs5": 739.99, "A5": 880.00, "B5": 987.77,
    "D6": 1174.66,
}


def write_wav(path: Path, samples: list[float]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.88 / peak if peak > 0.88 else 1.0
    pcm = bytearray()
    for s in samples:
        v = max(-1.0, min(1.0, s * scale))
        pcm.extend(struct.pack("<h", int(v * 32767)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))
    return {
        "file": f"audio/{path.name}",
        "key": path.stem,
        "sample_rate": SAMPLE_RATE,
        "duration_sec": round(len(samples) / SAMPLE_RATE, 3),
        "bytes": path.stat().st_size,
    }


def plucked_string(buf: list[float], start_sec: float, freq: float, dur_sec: float, amp: float = 0.45, decay: float = 3.8) -> None:
    """Warm Guzheng/Guqin harmonic pluck with subtle vibrato & soft attack."""
    n0 = int(start_sec * SAMPLE_RATE)
    n_len = int(dur_sec * SAMPLE_RATE)
    for i in range(n_len):
        idx = n0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.012)
        env = attack * math.exp(-decay * t) * (1.0 - max(0.0, (t - (dur_sec - 0.04)) / 0.04))
        vib = 1.0 + 0.003 * math.sin(2.0 * math.pi * 5.2 * t)
        f = freq * vib
        val = (
            1.00 * math.sin(2.0 * math.pi * f * t)
            + 0.42 * math.sin(2.0 * math.pi * 2.0 * f * t) * math.exp(-1.5 * t)
            + 0.18 * math.sin(2.0 * math.pi * 3.0 * f * t) * math.exp(-2.8 * t)
            + 0.07 * math.sin(2.0 * math.pi * 4.0 * f * t) * math.exp(-4.0 * t)
        )
        buf[idx] += val * env * amp


def flute_pad(buf: list[float], start_sec: float, freq: float, dur_sec: float, amp: float = 0.14) -> None:
    """Soft Daoist bamboo xiao/dizi sustained breath note."""
    n0 = int(start_sec * SAMPLE_RATE)
    n_len = int(dur_sec * SAMPLE_RATE)
    for i in range(n_len):
        idx = n0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SAMPLE_RATE
        env = math.sin(math.pi * min(1.0, t / dur_sec)) ** 0.75
        vib = 1.0 + 0.005 * math.sin(2.0 * math.pi * 4.6 * t)
        val = math.sin(2.0 * math.pi * freq * vib * t) + 0.16 * math.sin(2.0 * math.pi * 2.0 * freq * t)
        buf[idx] += val * env * amp


def drum_hit(buf: list[float], start_sec: float, base_hz: float = 95.0, dur_sec: float = 0.22, amp: float = 0.42) -> None:
    """Temple war drum / wooden clapper hit."""
    n0 = int(start_sec * SAMPLE_RATE)
    n_len = int(dur_sec * SAMPLE_RATE)
    for i in range(n_len):
        idx = n0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SAMPLE_RATE
        f = base_hz * (1.0 + 0.9 * math.exp(-32.0 * t))
        env = math.exp(-13.0 * t)
        buf[idx] += math.sin(2.0 * math.pi * f * t) * env * amp


def noise_burst(buf: list[float], start_sec: float, dur_sec: float, amp: float = 0.22, decay: float = 16.0, seed: int = 17) -> None:
    """Deterministic LCG noise burst for paper talisman whoosh / sword slash / firecracker pop."""
    n0 = int(start_sec * SAMPLE_RATE)
    n_len = int(dur_sec * SAMPLE_RATE)
    x = seed
    prev = 0.0
    for i in range(n_len):
        idx = n0 + i
        if idx < 0 or idx >= len(buf):
            continue
        t = i / SAMPLE_RATE
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        raw = (x / 0x3FFFFFFF) - 1.0
        # Gentle low-pass smoothing
        lp = 0.55 * prev + 0.45 * raw
        prev = lp
        env = min(1.0, t / 0.008) * math.exp(-decay * t)
        buf[idx] += lp * env * amp


def gen_bgm_lobby() -> list[float]:
    dur = 8.0  # Seamless 8-second Daoist courtyard loop
    buf = [0.0] * int(dur * SAMPLE_RATE)
    melody = [
        (0.00, "D4", 1.2), (0.50, "Fs4", 1.1), (1.00, "A4", 1.3), (1.50, "B4", 1.1),
        (2.00, "D5", 1.6), (2.75, "B4", 1.0), (3.25, "A4", 1.2), (3.75, "Fs4", 1.0),
        (4.00, "E4", 1.3), (4.50, "A4", 1.2), (5.00, "B4", 1.2), (5.50, "D5", 1.3),
        (6.00, "E5", 1.4), (6.75, "D5", 1.0), (7.25, "A4", 1.1),
    ]
    for st, n, d in melody:
        plucked_string(buf, st, NOTES[n], d, amp=0.34, decay=2.6)
    for st, n in ((0.0, "D3"), (2.0, "A3"), (4.0, "B3"), (6.0, "A3")):
        plucked_string(buf, st, NOTES[n], 2.1, amp=0.26, decay=1.8)
    flute_pad(buf, 0.2, NOTES["A4"], 3.6, amp=0.11)
    flute_pad(buf, 4.2, NOTES["Fs4"], 3.6, amp=0.11)
    return buf


def gen_bgm_battle() -> list[float]:
    dur = 6.4  # Brisk 16-beat Daoist martial loop (0.4s/beat)
    buf = [0.0] * int(dur * SAMPLE_RATE)
    for beat in range(16):
        t = beat * 0.4
        if beat % 4 == 0:
            drum_hit(buf, t, 88.0, 0.26, amp=0.46)
        elif beat % 2 == 0:
            drum_hit(buf, t, 132.0, 0.16, amp=0.28)
        else:
            drum_hit(buf, t, 260.0, 0.08, amp=0.14)
    riff = [
        (0.0, "D4"), (0.4, "A4"), (0.8, "B4"), (1.2, "A4"),
        (1.6, "D5"), (2.0, "B4"), (2.4, "A4"), (2.8, "Fs4"),
        (3.2, "E4"), (3.6, "Fs4"), (4.0, "A4"), (4.4, "B4"),
        (4.8, "D5"), (5.2, "E5"), (5.6, "D5"), (6.0, "A4"),
    ]
    for st, n in riff:
        plucked_string(buf, st, NOTES[n], 0.65, amp=0.36, decay=4.5)
    for st, n in ((0.0, "D3"), (1.6, "B3"), (3.2, "A3"), (4.8, "D3")):
        plucked_string(buf, st, NOTES[n], 1.5, amp=0.30, decay=2.4)
    return buf


def gen_sfx_button() -> list[float]:
    buf = [0.0] * int(0.14 * SAMPLE_RATE)
    plucked_string(buf, 0.0, NOTES["A5"], 0.13, amp=0.45, decay=18.0)
    drum_hit(buf, 0.0, 420.0, 0.05, amp=0.25)
    return buf


def gen_sfx_card_play() -> list[float]:
    buf = [0.0] * int(0.28 * SAMPLE_RATE)
    noise_burst(buf, 0.0, 0.11, amp=0.35, decay=24.0, seed=31)
    plucked_string(buf, 0.04, NOTES["D5"], 0.22, amp=0.45, decay=10.0)
    plucked_string(buf, 0.09, NOTES["A5"], 0.18, amp=0.35, decay=12.0)
    return buf


def gen_sfx_attack() -> list[float]:
    buf = [0.0] * int(0.32 * SAMPLE_RATE)
    noise_burst(buf, 0.0, 0.18, amp=0.48, decay=14.0, seed=73)
    drum_hit(buf, 0.05, 110.0, 0.20, amp=0.55)
    plucked_string(buf, 0.05, 620.0, 0.20, amp=0.30, decay=16.0)
    return buf


def gen_sfx_spell() -> list[float]:
    buf = [0.0] * int(0.45 * SAMPLE_RATE)
    for i, n in enumerate(("D5", "Fs5", "A5", "D6")):
        plucked_string(buf, i * 0.06, NOTES[n], 0.26, amp=0.38, decay=7.5)
    noise_burst(buf, 0.02, 0.22, amp=0.14, decay=10.0, seed=99)
    return buf


def gen_sfx_shield() -> list[float]:
    buf = [0.0] * int(0.42 * SAMPLE_RATE)
    drum_hit(buf, 0.0, 140.0, 0.25, amp=0.45)
    plucked_string(buf, 0.02, NOTES["D4"], 0.38, amp=0.42, decay=5.0)
    plucked_string(buf, 0.05, NOTES["A4"], 0.34, amp=0.34, decay=5.5)
    return buf


def gen_sfx_heal() -> list[float]:
    buf = [0.0] * int(0.50 * SAMPLE_RATE)
    flute_pad(buf, 0.0, NOTES["A4"], 0.45, amp=0.25)
    for i, n in enumerate(("E5", "Fs5", "A5")):
        plucked_string(buf, i * 0.09, NOTES[n], 0.28, amp=0.35, decay=6.5)
    return buf


def gen_sfx_pack_open() -> list[float]:
    buf = [0.0] * int(0.75 * SAMPLE_RATE)
    noise_burst(buf, 0.0, 0.12, amp=0.42, decay=20.0, seed=55)
    drum_hit(buf, 0.05, 120.0, 0.18, amp=0.45)
    for i, n in enumerate(("D4", "Fs4", "A4", "D5", "Fs5", "A5", "D6")):
        plucked_string(buf, 0.08 + i * 0.065, NOTES[n], 0.38, amp=0.36, decay=5.5)
    return buf


def gen_sfx_reward() -> list[float]:
    buf = [0.0] * int(0.45 * SAMPLE_RATE)
    for i, n in enumerate(("A5", "B5", "D6")):
        plucked_string(buf, i * 0.08, NOTES[n], 0.28, amp=0.42, decay=8.5)
    return buf


def gen_sfx_victory() -> list[float]:
    buf = [0.0] * int(1.10 * SAMPLE_RATE)
    drum_hit(buf, 0.0, 82.0, 0.35, amp=0.55)
    for i, n in enumerate(("D4", "A4", "D5", "Fs5", "A5", "D6")):
        plucked_string(buf, i * 0.11, NOTES[n], 0.55, amp=0.40, decay=3.6)
    flute_pad(buf, 0.35, NOTES["D5"], 0.70, amp=0.20)
    return buf


def gen_sfx_defeat() -> list[float]:
    buf = [0.0] * int(0.85 * SAMPLE_RATE)
    for i, n in enumerate(("A4", "Fs4", "E4", "D4")):
        plucked_string(buf, i * 0.15, NOTES[n], 0.45, amp=0.38, decay=4.2)
    return buf


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    clips = [
        ("bgm_lobby.wav", gen_bgm_lobby(), True),
        ("bgm_battle.wav", gen_bgm_battle(), True),
        ("sfx_button.wav", gen_sfx_button(), False),
        ("sfx_card_play.wav", gen_sfx_card_play(), False),
        ("sfx_attack.wav", gen_sfx_attack(), False),
        ("sfx_spell.wav", gen_sfx_spell(), False),
        ("sfx_shield.wav", gen_sfx_shield(), False),
        ("sfx_heal.wav", gen_sfx_heal(), False),
        ("sfx_pack_open.wav", gen_sfx_pack_open(), False),
        ("sfx_reward.wav", gen_sfx_reward(), False),
        ("sfx_victory.wav", gen_sfx_victory(), False),
        ("sfx_defeat.wav", gen_sfx_defeat(), False),
    ]
    manifest_entries = []
    total_bytes = 0
    for fn, samples, loop in clips:
        info = write_wav(AUDIO_DIR / fn, samples)
        info["loop"] = loop
        total_bytes += info["bytes"]
        manifest_entries.append(info)

    (AUDIO_DIR / "audio_manifest.json").write_text(
        json.dumps(
            {
                "schema": "lingfuduiyi.audio-pack.v1",
                "synthesis": "daoist_pentatonic_d_major_procedural_pcm",
                "clip_count": len(manifest_entries),
                "total_bytes": total_bytes,
                "clips": manifest_entries,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"AUDIO_OK clips={len(manifest_entries)} total={total_bytes / 1024:.1f}KiB")


if __name__ == "__main__":
    main()
