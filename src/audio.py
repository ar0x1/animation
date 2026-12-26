#!/usr/bin/env python3
"""Procedural, deterministic soundtrack for ep-001 (20.0 s, 30 fps master clock).

Music bed (soft pad + pentatonic plucks) plus action-synced foley:
paper rustle, wing flutter, footsteps, splash, slip whoa, catch snap,
laugh pulses, chirps, boops. All synthesized with numpy; seeded RNG.
Output: 48 kHz 16-bit WAV, exactly 20.0 seconds.
"""
import math
import wave
import pathlib

import numpy as np

SR = 48000
DUR = 20.0
N = int(SR * DUR)
rng = np.random.default_rng(20261226)


def T(f):
    """frame -> seconds (master clock)"""
    return f / 30.0


mix = np.zeros(N)


def add(sig, t0, gain=1.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    n = min(len(sig), N - i0)
    mix[i0:i0 + n] += gain * sig[:n]


def env_decay(n, tau_s):
    t = np.arange(n) / SR
    return np.exp(-t / tau_s)


def env_bump(n, a=0.3):
    """sin^2 bump envelope"""
    return np.sin(np.linspace(0, math.pi, n)) ** 2


def colored_noise(n, smooth=24):
    x = rng.standard_normal(n)
    if smooth > 1:
        k = np.ones(smooth) / smooth
        x = np.convolve(x, k, mode='same')
    x /= (np.max(np.abs(x)) + 1e-9)
    return x


def sine_gliss(dur, f0, f1, curve=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = (t / dur) ** curve
    f = f0 + (f1 - f0) * u
    ph = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(ph), f


def flutter(dur, rate, smooth=18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    mod = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * math.pi * rate * t))
    return colored_noise(n, smooth) * mod * env_bump(n)


def thud(dur=0.12, f0=95, f1=52):
    s, _ = sine_gliss(dur, f0, f1)
    n = len(s)
    return s * env_decay(n, 0.045) + 0.5 * colored_noise(n, 8) * env_decay(n, 0.02)


def chirp(dur=0.14, f0=1250, f1=1900):
    s, _ = sine_gliss(dur, f0, f1)
    s = s + 0.35 * np.sin(2 * np.cumsum(np.full(len(s), 2.0)) * 0 + np.cumsum(np.linspace(f0, f1, len(s)) * 0))  # placeholder no-op guard
    return s[:int(dur * SR)] * env_bump(int(dur * SR))


def tone(dur, freq, decay=0.25, harm=0.25):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * math.pi * freq * t) + harm * np.sin(2 * math.pi * freq * 2 * t) + 0.12 * np.sin(2 * math.pi * freq * 3 * t)
    return s * np.exp(-t / decay)


# ---------------------------------------------------------------- music bed
CHORDS = [(261.63, 329.63, 392.00),   # C
          (196.00, 246.94, 293.66),   # G
          (220.00, 261.63, 329.63),   # Am
          (174.61, 220.00, 261.63)]   # F
SEG = 2.5  # seconds per chord
for ci in range(int(DUR / SEG) + 1):
    t0 = ci * SEG
    if t0 >= DUR:
        break
    chord = CHORDS[ci % 4]
    n = int(SEG * SR)
    t = np.arange(n) / SR
    att = np.minimum(1.0, t / 0.8)
    rel = np.minimum(1.0, np.maximum(0.0, (SEG - t) / 0.8))
    e = np.minimum(att, rel)
    pad = sum(np.sin(2 * math.pi * f * t) + 0.3 * np.sin(2 * math.pi * f * 3 * t) for f in chord) / 3.0
    add(pad * e, t0, gain=0.045)
    add(tone(1.2, chord[0] / 2, decay=0.8, harm=0.1) * np.minimum(1, np.arange(int(1.2 * SR)) / SR / 0.2), t0, gain=0.05)

PENTA = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50, 1174.66]
idx = 3
t = 0.4
while t < DUR - 0.5:
    idx = int(np.clip(idx + rng.integers(-2, 3), 0, len(PENTA) - 1))
    add(tone(0.5, PENTA[idx], decay=0.16, harm=0.18), t, gain=0.055)
    t += 1 / 3  # eighth-note-ish at 90 bpm
    if rng.random() < 0.18:
        t += 1 / 3  # rest

# ---------------------------------------------------------------- foley cues
# paper rustle + stir (f0-35)
for f0, d in [(2, 0.22), (9, 0.18), (16, 0.25), (26, 0.3)]:
    add(flutter(d, 6, smooth=10), T(f0), gain=0.10)
# flap burst (f36) + wing flutter caption (f36-98)
add(flutter(0.5, 9), T(36), gain=0.16)
for f0 in range(42, 98, 9):
    add(flutter(0.18, 11, smooth=14), T(f0), gain=0.07)
# chase wing wash (f120-299), quiet
add(flutter(1.2, 10, smooth=30), T(120), gain=0.035)
add(flutter(1.5, 11, smooth=30), T(190), gain=0.04)
add(flutter(1.6, 12, smooth=30), T(258), gain=0.05)
# footsteps on wet tile (f120-299, ~every 6 frames, alternating)
f = 124
k = 0
while f < 299:
    g = 0.10 if not (233 <= f <= 252) else 0.05
    add(thud(0.10, 100 if k % 2 == 0 else 88), T(f), gain=g)
    f += 6
    k += 1
# run-through-puddle splashes (f~282-299)
for f0 in (284, 290, 296):
    add(colored_noise(int(0.18 * SR), 10) * env_decay(int(0.18 * SR), 0.05), T(f0), gain=0.10)
# planter duck whoosh (f233)
add(flutter(0.65, 14, smooth=40), T(230), gain=0.12)
# camera move whoosh (f300)
add(flutter(0.7, 5, smooth=60), T(300), gain=0.05)
# slip + splash (f351-400)
add(colored_noise(int(0.5 * SR), 8) * env_decay(int(0.5 * SR), 0.12), T(351), gain=0.22)
for _ in range(14):
    f0 = rng.integers(351, 398)
    s, _ = sine_gliss(0.09, rng.uniform(900, 1600), rng.uniform(1600, 2600))
    add(s * env_bump(len(s)), T(int(f0)), gain=0.05)
# "whoa—!" gliss (f351-394)
n_w = int(1.35 * SR)
tt = np.arange(n_w) / SR
fpath = np.where(tt < 0.45, 250 + (640 - 250) * (tt / 0.45), 640 + (330 - 640) * ((tt - 0.45) / 0.9))
ph = 2 * math.pi * np.cumsum(fpath) / SR
whoa = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * env_bump(n_w) * np.minimum(1, tt / 0.08)
add(whoa, T(356), gain=0.10)
# leap whoosh (f396-414) + catch snap (f432) + happy chirp (f432-449)
add(flutter(0.8, 8, smooth=36), T(398), gain=0.14)
add(thud(0.09, 300, 160), T(432), gain=0.16)
add(flutter(0.3, 16, smooth=8), T(432), gain=0.14)
s, _ = sine_gliss(0.16, 1300, 2100)
add(s * env_bump(len(s)), T(438), gain=0.09)
# kneel landing thud (f449)
add(thud(0.14, 85, 48), T(449), gain=0.16)
# laugh pulses (f468-512): three staccato "ha"
for f0 in (468, 478, 490):
    s, _ = sine_gliss(0.13, 520, 340)
    s = s + 0.4 * np.roll(s, 40)
    add(s * env_bump(len(s)), T(f0), gain=0.10)
# happy chirp caption (f505-538)
for f0, f1 in [(508, 2200), (520, 2400)]:
    s, _ = sine_gliss(0.15, 1200, f1)
    add(s * env_bump(len(s)), T(f0), gain=0.08)
# crane hops to palm (f516-540): paper ticks
for f0 in (518, 526, 534):
    add(flutter(0.12, 20, smooth=6), T(f0), gain=0.08)
    add(thud(0.06, 500, 300), T(f0 + 3), gain=0.05)
# second crane wakes (f540+): tiny chirps + flutter
for f0 in (545, 558, 575):
    s, _ = sine_gliss(0.12, 1500, 2300)
    add(s * env_bump(len(s)), T(f0), gain=0.07)
add(flutter(0.7, 18, smooth=10), T(552), gain=0.06)
# nose-pat boops (f550, f560)
for f0 in (550, 560):
    add(thud(0.09, 210, 130), T(f0), gain=0.14)
# end-title sparkle (f552)
for i, frq in enumerate((1046.5, 1318.5, 1568.0)):
    add(tone(0.6, frq, decay=0.3, harm=0.15), T(552 + i * 4), gain=0.05)

# ---------------------------------------------------------------- master
fade_in = np.minimum(1.0, np.arange(N) / (0.06 * SR))
fade_out = np.minimum(1.0, np.maximum(0.0, (N - np.arange(N)) / (0.6 * SR)))
mix *= np.minimum(fade_in, fade_out)
mix = np.tanh(mix * 1.15)
peak = np.max(np.abs(mix)) + 1e-9
mix *= 0.89 / peak
pcm = (mix * 32767).astype('<i2')

out = pathlib.Path('renders/ep-001/audio/ep001.wav')
out.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(out), 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('wrote', out, 'samples', N, 'dur', N / SR, 'peak', round(float(peak), 3))
