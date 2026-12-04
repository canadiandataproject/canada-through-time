"""Original adventure-march bed for the Expedition theme (2026-12-04). Composed here, not based on any existing piece:
own melody, own chord plan (I–IV–V–vi in C major), synthesized brass, low strings, snare and timpani.

  python3 tools/make_march.py <seconds> <out.wav>

The 8-bar tune (scale degrees in C major, durations in beats) is written out below so it can be checked by eye. It loops
to fill the requested length, with a soft fade at the end so the Short's loop seam stays smooth.
"""
import subprocess, sys
import numpy as np

SR, BPM = 48000, 116
B = 60 / BPM                      # seconds per beat
N = {"G3": 196.0, "A3": 220.0, "B3": 246.94, "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.0, "A4": 440.0, "B4": 493.88,
     "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.0, "C3": 130.81, "F2": 87.31, "G2": 98.0, "A2": 110.0, "C2": 65.41, "E2": 82.41, "D3": 146.83}
# melody: (note, beats) — 8 bars of 4/4. Opens on a leap up from the fifth (G-C-E), answers with a falling line.
TUNE = [("G4", 1), ("C5", 1), ("E5", 1.5), ("D5", .5), ("C5", 2), ("G4", 2),
        ("A4", 1), ("C5", 1), ("F5", 1.5), ("E5", .5), ("D5", 4),
        ("E5", 1), ("D5", 1), ("C5", 1), ("G4", 1), ("A4", 1.5), ("B4", .5), ("C5", 2),
        ("F5", 1), ("E5", 1), ("D5", 1), ("B4", 1), ("C5", 4)]
CHORDS = [("C3", "E4", "G4"), ("C3", "E4", "G4"), ("F2", "A3", "C4"), ("G2", "B3", "D4"), ("C3", "E4", "G4"), ("A2", "C4", "E4"), ("G2", "B3", "D4"), ("C3", "E4", "G4")]
assert abs(sum(d for _, d in TUNE) - 32) < 1e-9


def env(n, a=0.02, r=0.12):
    t = np.arange(n) / SR; e = np.minimum(1, t / a) * np.minimum(1, (n / SR - t) / r)
    return np.clip(e, 0, 1)


def brass(f, dur, vib=True):
    n = int(dur * SR); t = np.arange(n) / SR
    fm = f * (1 + (0.004 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3) if vib else 0))
    ph = 2 * np.pi * np.cumsum(fm) / SR
    x = sum(np.sin(k * ph) / k ** 1.15 for k in range(1, 12))          # saw-like stack, rolled off
    bright = 0.6 + 0.4 * np.exp(-t * 6)                                   # brass "blat" at the attack
    return x * env(n, 0.03, 0.08) * bright


def bar_len(): return 4 * B


def render(seconds):
    loop = 32 * B; reps = int(np.ceil(seconds / loop)); total = int(seconds * SR)
    out = np.zeros(int(reps * loop * SR) + SR, np.float32)
    rng = np.random.default_rng(3)
    snare_hit = lambda: (rng.normal(0, 1, int(0.12 * SR)) * np.exp(-np.arange(int(0.12 * SR)) / SR * 30)).astype(np.float32)
    for r in range(reps):
        t0 = r * loop
        pos = t0                                                          # melody (two octaves blended)
        for note, d in TUNE:
            s = brass(N[note], d * B * 0.95) * 0.22; i = int(pos * SR); out[i:i + len(s)] += s
            s2 = brass(N[note] / 2, d * B * 0.95, vib=False) * 0.08; out[i:i + len(s2)] += s2
            pos += d * B
        for b, (bass, m1, m2) in enumerate(CHORDS):                        # low brass/strings: march "oom-pah" on the beats
            for beat in range(4):
                i = int((t0 + (b * 4 + beat) * B) * SR)
                if beat % 2 == 0: s = brass(N[bass], B * 0.6, vib=False) * 0.16
                else: s = (brass(N[m1], B * 0.35, vib=False) + brass(N[m2], B * 0.35, vib=False)) * 0.06
                out[i:i + len(s)] += s
            i = int((t0 + b * 4 * B) * SR); tt = np.arange(int(0.6 * SR)) / SR          # timpani on each downbeat
            timp = np.sin(2 * np.pi * N[bass] * tt) * np.exp(-tt * 5) * 0.28; out[i:i + len(timp)] += timp
            for k in range(8):                                                           # snare on the off-beats, a roll into each 4th bar
                if k % 2 == 1 or (b % 4 == 3 and k >= 4):
                    i = int((t0 + b * 4 * B + k * B / 2) * SR); sn = snare_hit() * (0.10 if k % 2 else 0.07); out[i:i + len(sn)] += sn
    out = out[:total]
    k = int(0.3 * SR); out[-k:] *= np.linspace(1, 0.35, k)
    out = np.convolve(out, np.ones(3) / 3, "same")                           # take the edge off
    return np.stack([out, out], 1) / max(1e-9, np.abs(out).max()) * 0.9


if __name__ == "__main__":
    sec, dst = float(sys.argv[1]), sys.argv[2]
    a = render(sec).astype(np.float32)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", dst], input=a.tobytes(), check=True)
    print("wrote", dst, f"{sec:.1f}s at {BPM} bpm")
