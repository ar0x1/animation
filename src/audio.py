"""Original synthesized soundtrack for ep-001 "Star-Catcher".

Every sound is generated here from oscillators / seeded noise -- no
samples, no third-party recordings, so rights are trivially clean
(project-original, recorded in audio/sources.json per the skill's
audio manifest).  Cue timing derives from the same master clock as
the picture (timeline.foot_contacts(), CATCH_FRAME, etc.).
"""
from __future__ import annotations
import math, os, wave, hashlib
import numpy as np
import timeline as tl

SR = 48000
DUR = tl.FRAMES / tl.FPS           # 20.0 s
N = int(SR * DUR)
rng = np.random.default_rng(20261226)


def fft_lowpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= np.exp(-(f / cutoff) ** 2)
    return np.fft.irfft(X, len(x))


def fft_bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = (f >= lo) & (f <= hi)
    X *= m
    return np.fft.irfft(X, len(x))


class Mix:
    def __init__(self):
        self.L = np.zeros(N); self.R = np.zeros(N)

    def add(self, sig, t0, pan=0.0, amp=1.0):
        i0 = int(t0 * SR)
        if i0 >= N:
            return
        seg = sig[:N - i0] * amp
        n = len(seg)
        gl = math.cos((pan + 1) * math.pi / 4); gr = math.sin((pan + 1) * math.pi / 4)
        self.L[i0:i0 + n] += seg * gl
        self.R[i0:i0 + n] += seg * gr

    def tone(self, freq, t0, dur, amp=0.2, pan=0.0, kind="pluck"):
        n = int(dur * SR); t = np.arange(n) / SR
        if kind == "pluck":
            x = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t)
                 + 0.12 * np.sin(6 * np.pi * freq * t)) * np.exp(-t * 4.2)
        elif kind == "pad":
            env = np.minimum(1, t / 0.8) * np.minimum(1, np.maximum(0, (dur - t)) / 0.8)
            x = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * env * 0.5
        else:  # chime
            x = (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2.76 * t)
                 + 0.22 * np.sin(2 * np.pi * freq * 5.4 * t)) * np.exp(-t * 2.6)
        self.add(x, t0, pan, amp)

    def sweep(self, f0, f1, t0, dur, amp=0.2, pan=0.0):
        n = int(dur * SR); t = np.arange(n) / SR
        ph = 2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * dur))
        x = np.sin(ph) * np.exp(-t * 3.0)
        self.add(x, t0, pan, amp)

    def noise_burst(self, t0, dur, amp=0.2, pan=0.0, lo=400, hi=4000, decay=18.0):
        n = int(dur * SR)
        x = rng.standard_normal(n)
        x = fft_bandpass(x, lo, hi)
        x *= np.exp(-np.arange(n) / SR * decay)
        self.add(x, t0, pan, amp)


def build():
    m = Mix()
    F = {"D4": 293.66, "E4": 329.63, "F#4": 369.99, "A4": 440.0, "B4": 493.88,
         "D5": 587.33, "E5": 659.25, "F#5": 739.99, "A5": 880.0, "D6": 1174.66}
    # ---- pad progression (5 s blocks) ----
    chords = [["D3", "A3", "F#4"], ["B2", "F#3", "D4"], ["G2", "D3", "B3"], ["D3", "A3", "F#4"]]
    freq3 = {"D3": 146.83, "A3": 220.0, "F#4": 369.99, "B2": 123.47, "F#3": 185.0,
             "D4": 293.66, "G2": 98.0, "B3": 246.94}
    for i, ch in enumerate(chords):
        for j, nm in enumerate(ch):
            m.tone(freq3[nm], i * 5.0, 5.4, amp=0.055, pan=(j - 1) * 0.3, kind="pad")
    # ---- pluck melody (eighth-note grid ~92 bpm: 0.326 s) ----
    step = 20.0 / (2 * 30.6)
    motif = ["A4", "D5", "F#5", "E5", "D5", "F#5", "A4", "E5"]
    runpat = ["D5", "E5", "F#5", "A5", "F#5", "E5", "D5", "E5",
              "F#5", "A5", "F#5", "E5", "D5", "E5", "F#4", "A4"]
    for k, nm in enumerate(motif):
        m.tone(F[nm], 0.65 + k * step, 1.3, amp=0.15, pan=-0.15, kind="pluck")
    for k, nm in enumerate(runpat):
        m.tone(F[nm], 5.0 + k * step, 1.1, amp=0.115, pan=0.05 * ((k % 3) - 1), kind="pluck")
    for k, nm in enumerate(["A4", "D5", "F#5", "E5"]):
        m.tone(F[nm], 12.0 + k * step * 2, 1.4, amp=0.11, pan=0.1, kind="pluck")
    # leap: two rising notes then breath
    m.tone(F["A5"], 13.05, 1.2, amp=0.13, kind="pluck")
    m.tone(F["F#5"], 13.62, 1.4, amp=0.13, kind="pluck")
    # catch chime arpeggio + pop
    ct = tl.CATCH_FRAME / tl.FPS
    for k, nm in enumerate(["D5", "F#5", "A5", "D6"]):
        m.tone(F[nm], ct + k * 0.09, 2.4, amp=0.17, pan=(k - 1.5) * 0.18, kind="chime")
    m.sweep(520, 180, ct, 0.1, amp=0.16)
    # settle reprise + final ring
    for k, nm in enumerate(["F#5", "E5", "D5", "A4"]):
        m.tone(F[nm], 16.1 + k * 0.55, 1.8, amp=0.13, pan=-0.08, kind="pluck")
    m.tone(F["D5"], 18.55, 1.6, amp=0.14, kind="chime")
    m.tone(F["A4"], 18.55, 1.6, amp=0.06, kind="pluck")
    # ---- wind bed (gust envelope from the timeline) ----
    gust = np.array([tl.gust_envelope(f) for f in range(tl.FRAMES)])
    env = np.repeat(gust, SR // tl.FPS + 1)[:N]
    env = np.convolve(env, np.ones(4000) / 4000, mode="same")
    wind = fft_lowpass(rng.standard_normal(N), 520) * (0.10 + 0.85 * env) * 0.16
    m.add(wind, 0.0, 0.0, 1.0)
    # ---- narrative foley ----
    # watering can: soft clink + thud at release (f118)
    t_rel = tl.RELEASE_CAN / tl.FPS
    for fr, a in ((1560, 0.10), (2210, 0.07), (3100, 0.045)):
        m.tone(fr, t_rel, 0.35, amp=a, kind="pluck")
    m.sweep(150, 75, t_rel, 0.12, amp=0.10)
    # footsteps: drum thump + wet splash at every planted contact
    for (cf, _nm, _fx) in tl.foot_contacts():
        t = cf / tl.FPS
        big = 2.1 if cf >= tl.LAND_FRAME else 1.0
        m.sweep(118, 58, t, 0.11, amp=0.13 * big)
        m.noise_burst(t, 0.10 if big == 1 else 0.24, amp=0.10 * big, lo=900, hi=5200,
                      decay=26 if big == 1 else 12)
        m.sweep(750, 1350, t + 0.015, 0.055, amp=0.035 * big)
    # leap whoosh at takeoff (f400)
    m.noise_burst(400 / tl.FPS, 0.55, amp=0.20, lo=500, hi=2600, decay=5.5)
    # star flight sparkle ticks in S1 (soft, sparse)
    for f in (84, 96, 108, 122):
        m.tone(2093, f / tl.FPS, 0.3, amp=0.035, kind="chime")
    # ---- master ----
    out = np.stack([m.L, m.R], axis=1)
    peak = np.max(np.abs(out)) or 1.0
    out *= 0.89 / peak
    fade_in = int(0.25 * SR); fade_out = int(0.8 * SR)
    out[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    out[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    return out


def main(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes", "ep-001-star-catcher", "audio", "mix.wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = build()
    ints = np.clip(x * 32767, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(ints.tobytes())
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print(f"wrote {path}  peak={np.max(np.abs(x)):.3f}  sha256={h}")
    return h


if __name__ == "__main__":
    main()
