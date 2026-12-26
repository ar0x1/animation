"""Original synthesized battle score + foley for ep-002 "Storm Warden".

100% oscillator/seeded-noise synthesis (project-original, clean rights).
Every SFX cue is timed from battle_timeline.EVENT_LIST / LIGHTNING /
foot_contacts_battle() -- the same master clock as the picture, so sound
and FX cannot drift.  Rain bed follows battle_timeline.rain_intensity.
"""
from __future__ import annotations
import math, os, sys, wave, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battle_timeline as bt
import audio as ea  # ep-001 synth primitives (Mix, fft filters, SR)

SR = ea.SR
N = ea.N
rng = ea.rng
FPS = getattr(bt, 'FPS', 30)
FRAMES = getattr(bt, 'FRAMES', 600)


def F(f):
    return f / FPS


def saw_pulse(freq, dur, duty_env_decay=7.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * freq * t)
         + 0.55 * np.sin(2 * np.pi * 2 * freq * t)
         + 0.30 * np.sin(2 * np.pi * 3 * freq * t)
         + 0.15 * np.sin(2 * np.pi * 4 * freq * t))
    x *= np.exp(-t * duty_env_decay)
    return x


def gliss(f0, f1, dur, amp_env_pow=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * dur))
    env = (t / dur) ** amp_env_pow * np.minimum(1, (dur - t) * 6)
    return np.sin(ph) * env + 0.4 * np.sin(2 * ph) * env


def boom(t0, amp=0.5, f0=100, f1=32, dur=0.55, pan=0.0, mix=None):
    (mix or M).sweep(f0, f1, t0, dur, amp=amp, pan=pan)


def build():
    m = Mix = ea.Mix()
    # ---------------------------------------------------------------- score
    # 140 BPM driving synth score.  Beat = 60/140 s.
    beat = 60.0 / 140.0
    # Am - F - C - G roots (Hz), one bar (8 eighths) each, bars 0..5
    roots = [55.0, 43.65, 65.41, 49.0, 55.0, 43.65]
    # pads: minor/major triads per bar
    triads = [[110.0, 130.81, 164.81],   # Am
              [87.31, 110.0, 130.81],    # F
              [130.81, 164.81, 196.0],   # C
              [98.0, 123.47, 146.83],    # G
              [110.0, 130.81, 164.81],
              [87.31, 110.0, 130.81]]
    for bar in range(6):
        t_start = bar * 8 * beat
        if t_start >= 19.6:
            break
        # intensity by section: intro sparse, battle driving, release sparse
        if t_start < 5.0:
            bass_amp, hat_amp, kick_on = 0.10, 0.0, False
        elif t_start < 17.1:
            bass_amp, hat_amp, kick_on = 0.16, 0.05, True
        else:
            bass_amp, hat_amp, kick_on = 0.07, 0.0, False
        for j, fr in enumerate(triads[bar]):
            m.tone(fr, t_start, 8 * beat + 0.3, amp=0.045, pan=(j - 1) * 0.25, kind="pad")
        for e in range(8):
            te = t_start + e * beat / 2
            if te > 19.7:
                break
            oct_up = (e % 4 == 2)
            amp = bass_amp * (1.0 if e % 2 == 0 else 0.8)
            m.add(saw_pulse(roots[bar] * (2 if oct_up else 1), beat / 2), te, 0.0, amp)
            if kick_on and e % 2 == 0:
                m.sweep(125, 40, te, 0.16, amp=0.30)
                m.noise_burst(te, 0.03, amp=0.05, lo=3000, hi=9000, decay=60)
            if hat_amp and e % 2 == 1:
                m.noise_burst(te, 0.05, amp=hat_amp, lo=5200, hi=14000, decay=45, pan=0.12)
    # star charge riser f468-512 (15.60-17.07s)
    m.add(gliss(280, 1320, F(512) - F(468)), F(468), 0.0, 0.10)
    m.add(gliss(560, 2640, F(512) - F(468)), F(468), 0.1, 0.045)

    # ---------------------------------------------------------------- rain bed
    inten = np.array([bt.rain_intensity(f) for f in range(FRAMES)])
    env = np.repeat(inten, SR // FPS + 1)[:N]
    env = np.convolve(env, np.ones(6000) / 6000, mode="same")
    rain = ea.fft_lowpass(rng.standard_normal(N), 2100) * (0.25 + 0.75 * env) * 0.085
    hiss = ea.fft_bandpass(rng.standard_normal(N), 4200, 12000) * (0.2 + 0.8 * env) * 0.030
    m.add(rain + hiss, 0.0, 0.0, 1.0)
    # storm wind gusts under the rain
    wind = ea.fft_lowpass(rng.standard_normal(N), 420) * (0.5 + 0.5 * env) * 0.05
    m.add(wind, 0.0, -0.1, 1.0)

    # ---------------------------------------------------------------- thunder
    thunder_amp = {35: 0.10, 98: 0.17, 205: 0.20, 330: 0.12, 455: 0.18}
    for lf in bt.LIGHTNING:
        t0 = F(lf); a = thunder_amp.get(lf, 0.15)
        n = int(1.9 * SR)
        th = ea.fft_lowpass(rng.standard_normal(n), 240) * np.exp(-np.arange(n) / SR * 1.5)
        m.add(th, t0, 0.15, a * 2.2)
        if a >= 0.16:  # near strikes get a crack transient
            m.noise_burst(t0, 0.16, amp=a * 0.9, lo=900, hi=7000, decay=16, pan=0.15)

    # ---------------------------------------------------------------- event foley
    for (fr, kind, ex, ey) in bt.EVENT_LIST:
        t = F(fr)
        pan = max(-0.6, min(0.6, (ex - 1500) / 1600.0)) if ex else 0.0
        if kind == "warden_land":
            boom(t, amp=0.55, f0=98, f1=30, dur=0.6, pan=pan, mix=m)
            m.noise_burst(t, 0.5, amp=0.30, lo=120, hi=1800, decay=7, pan=pan)
            for k in range(3):  # stone crackle
                m.noise_burst(t + 0.05 + k * 0.13, 0.08, amp=0.10, lo=2000, hi=8000, decay=30, pan=pan)
        elif kind == "blade_raise":
            m.sweep(900, 2500, t, 0.22, amp=0.07, pan=pan)
            for frq in (2093, 3136):
                m.tone(frq, t, 0.4, amp=0.030, kind="pluck")
        elif kind == "slash_miss":
            m.noise_burst(t, 0.34, amp=0.30, lo=500, hi=3200, decay=6.5, pan=pan)
            m.sweep(2600, 650, t, 0.20, amp=0.10, pan=pan)
        elif kind == "skid":
            m.noise_burst(t, 0.42, amp=0.13, lo=280, hi=1400, decay=4.5, pan=pan)
        elif kind == "orb_launch":
            m.sweep(480, 1900, t, 0.20, amp=0.13, pan=0.15)
            m.tone(1175, t, 0.25, amp=0.06, kind="pluck")
        elif kind == "orb_hit":
            m.tone(1568 if fr % 40 == 8 else 1760, t, 0.5, amp=0.12, kind="chime", pan=pan)
            m.noise_burst(t, 0.09, amp=0.10, lo=1800, hi=8000, decay=30, pan=pan)
        elif kind == "hit_block":
            m.sweep(165, 68, t, 0.16, amp=0.30, pan=pan)
            for frq in (740, 1175):
                m.tone(frq, t, 0.35, amp=0.07, kind="pluck", pan=pan)
            m.noise_burst(t, 0.10, amp=0.12, lo=1200, hi=6000, decay=24, pan=pan)
        elif kind == "hit_elbow":
            m.sweep(210, 80, t, 0.12, amp=0.26, pan=pan)
            m.noise_burst(t, 0.08, amp=0.14, lo=1600, hi=8000, decay=32, pan=pan)
        elif kind == "kick_whiff":
            m.noise_burst(t, 0.30, amp=0.22, lo=420, hi=2600, decay=7.5, pan=pan)
        elif kind == "wave_raise":
            m.sweep(380, 1500, t, 0.55, amp=0.10, pan=pan)
            m.tone(1319, t + 0.1, 0.5, amp=0.04, kind="pluck", pan=pan)
        elif kind == "wave_slash":
            m.noise_burst(t, 0.5, amp=0.26, lo=380, hi=2400, decay=5.5, pan=pan)
            m.sweep(300, 90, t, 0.7, amp=0.20, pan=pan)
        elif kind == "shield_hit":
            for frq, a in ((523, 0.12), (784, 0.10), (1047, 0.08), (1568, 0.06)):
                m.tone(frq, t, 1.1, amp=a, kind="chime", pan=pan)
            boom(t, amp=0.40, f0=120, f1=38, dur=0.5, pan=pan, mix=m)
            m.noise_burst(t, 0.3, amp=0.16, lo=900, hi=7000, decay=9, pan=pan)
        elif kind == "clash":
            boom(t, amp=0.70, f0=112, f1=27, dur=0.95, pan=0.0, mix=m)
            m.noise_burst(t, 1.1, amp=0.34, lo=300, hi=11000, decay=3.2, pan=0.0)
            for frq, a in ((2637, 0.10), (3951, 0.06), (5274, 0.035)):
                m.tone(frq, t, 1.6, amp=a, kind="chime", pan=0.0)
            for frq in (220.0, 261.63, 329.63, 440.0):  # Am add9 stab
                m.tone(frq, t, 1.3, amp=0.09, kind="pluck", pan=0.0)
            for k, frq in enumerate((880, 1174.66, 1568, 2093)):  # star sparkle release
                m.tone(frq, t + 0.14 + k * 0.09, 1.2, amp=0.08, kind="chime", pan=(k - 1.5) * 0.15)
        elif kind == "hero_land":
            m.sweep(135, 62, t, 0.14, amp=0.16)
            m.noise_burst(t, 0.16, amp=0.09, lo=800, hi=4500, decay=18)
    # warden kneel / blade retract settle (f545, from glow track)
    t = F(545)
    m.sweep(820, 210, t, 0.32, amp=0.055, pan=0.25)
    m.tone(1568, t + 0.05, 0.3, amp=0.03, kind="pluck", pan=0.25)
    # footsteps: soft wet taps at planted contacts
    for item in bt.foot_contacts_battle():
        cf = item[0]
        t = F(cf)
        m.sweep(138, 72, t, 0.09, amp=0.045, pan=0.0)
        m.noise_burst(t, 0.07, amp=0.035, lo=1100, hi=5200, decay=30)
    # gentle dawn sting as the sun shaft enters (f545+)
    for k, frq in enumerate((587.33, 739.99, 880.0)):
        m.tone(frq, F(548) + k * 0.22, 2.2, amp=0.06, kind="pluck", pan=(k - 1) * 0.12)

    # ---------------------------------------------------------------- master
    out = np.stack([m.L, m.R], axis=1)
    out = np.tanh(out * 1.15) * 0.92
    peak = np.max(np.abs(out)) or 1.0
    out *= 0.89 / peak
    fade_in = int(0.20 * SR); fade_out = int(0.9 * SR)
    out[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    out[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    return out


def main(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                            "episodes", "ep-002-storm-warden", "audio", "mix.wav")
    path = os.path.normpath(path)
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
