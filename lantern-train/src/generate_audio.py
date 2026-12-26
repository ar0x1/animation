#!/usr/bin/env python3
"""Deterministic procedural audio generator for The Last Lantern Train (20s, 48kHz stereo)."""

from pathlib import Path
import numpy as np
import wave

SR = 48000
DURATION = 20.0
N = int(SR * DURATION)


def synth_pad(t: np.ndarray) -> np.ndarray:
    """Warm, evolving twilight synth pad with gentle stereo detune."""
    chords = [
        (0.0, 5.0, [146.83, 220.00, 261.63, 329.63]),   # Dm7
        (5.0, 10.0, [174.61, 220.00, 261.63, 329.63]),  # Fmaj7
        (10.0, 15.0, [196.00, 246.94, 293.66, 392.00]), # G
        (15.0, 20.0, [220.00, 261.63, 329.63, 440.00]), # Am7
    ]
    left = np.zeros_like(t)
    right = np.zeros_like(t)

    for start, end, freqs in chords:
        env = np.clip((t - start) / 1.2, 0.0, 1.0) * np.clip((end - t) / 1.4, 0.0, 1.0)
        # Keep slight overlap feel by smoothing
        env = env ** 1.3
        for idx, f in enumerate(freqs):
            detune = 0.003 * (idx - 1.5)
            lfo = 1.0 + 0.08 * np.sin(2 * np.pi * (0.18 + 0.04 * idx) * t + idx)
            sig_l = np.sin(2 * np.pi * f * (1.0 - detune) * t) + 0.25 * np.sin(2 * np.pi * f * 2.0 * t)
            sig_r = np.sin(2 * np.pi * f * (1.0 + detune) * t + 0.3) + 0.25 * np.sin(2 * np.pi * f * 2.0 * t + 0.2)
            left += 0.075 * env * lfo * sig_l
            right += 0.075 * env * lfo * sig_r

    return np.stack([left, right], axis=1)


def synth_chime(t: np.ndarray, start_s: float, freq: float, amp: float = 0.14, decay: float = 2.8) -> np.ndarray:
    """Bell-like pentatonic chime."""
    dt = t - start_s
    mask = dt >= 0
    env = np.zeros_like(t)
    env[mask] = np.exp(-dt[mask] * decay) * np.clip(dt[mask] / 0.015, 0.0, 1.0)
    tone = (
        np.sin(2 * np.pi * freq * np.maximum(dt, 0))
        + 0.45 * np.sin(2 * np.pi * freq * 2.002 * np.maximum(dt, 0)) * np.exp(-np.maximum(dt, 0) * 1.4)
        + 0.20 * np.sin(2 * np.pi * freq * 3.0 * np.maximum(dt, 0)) * np.exp(-np.maximum(dt, 0) * 2.5)
    )
    pan = 0.5 + 0.25 * np.sin(freq)
    return np.stack([amp * env * tone * (1.0 - pan), amp * env * tone * pan], axis=1)


def synth_wind(t: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Soft filtered coastal wind bed."""
    noise_l = rng.standard_normal(len(t))
    noise_r = rng.standard_normal(len(t))
    # Simple moving-average lowpass for warm wind
    win = 48
    kernel = np.ones(win) / win
    wl = np.convolve(noise_l, kernel, mode="same")
    wr = np.convolve(noise_r, kernel, mode="same")
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.14 * t + 0.8)
    return np.stack([0.07 * gust * wl, 0.07 * gust * wr], axis=1)


def synth_train(t: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Rising distant train rumble + subtle rhythmic rail click-clack in shots 2-4."""
    env = np.clip((t - 6.2) / 5.0, 0.0, 1.0) * np.clip((19.8 - t) / 2.0, 0.0, 1.0)
    # Peak during shot 4 (15-18.5s)
    surge = 0.35 + 0.65 * np.exp(-((t - 16.8) / 2.6) ** 2)
    rumble = rng.standard_normal(len(t))
    kernel = np.ones(120) / 120
    rumble = np.convolve(rumble, kernel, mode="same")
    sub = 0.09 * np.sin(2 * np.pi * 55.0 * t) + 0.05 * np.sin(2 * np.pi * 82.4 * t)
    # Gentle rhythmic clack
    clack = (np.sin(2 * np.pi * 3.2 * t) > 0.96).astype(np.float64)
    clack_env = np.convolve(clack, np.ones(240) / 240, mode="same")
    clack_sig = clack_env * rng.standard_normal(len(t)) * 0.12

    left = env * surge * (0.28 * rumble + sub + clack_sig)
    right = env * surge * (0.28 * np.roll(rumble, 40) + sub + np.roll(clack_sig, 20))
    return np.stack([left, right], axis=1)


def main():
    out_path = Path("lantern-train/renders/ep-001/final/soundtrack.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    t = np.arange(N, dtype=np.float64) / SR

    mix = synth_pad(t)
    mix += synth_wind(t, rng)
    mix += synth_train(t, rng)

    # Pentatonic lantern chimes at key story beats
    chime_notes = [
        (0.4, 587.33, 0.12, 1.6),   # D5 opening
        (2.1, 659.25, 0.10, 1.8),   # E5
        (5.0, 523.25, 0.13, 1.5),   # C5 shot 2
        (7.4, 659.25, 0.11, 1.7),   # E5
        (10.0, 783.99, 0.14, 1.3),  # G5 shot 3 glint
        (11.6, 880.00, 0.11, 1.5),  # A5
        (15.0, 587.33, 0.15, 1.2),  # D5 shot 4 train arrival
        (16.2, 880.00, 0.12, 1.4),  # A5
        (17.8, 1046.50, 0.10, 1.2), # C6 hook sparkle
    ]
    for s, f, a, d in chime_notes:
        mix += synth_chime(t, s, f, a, d)

    # Master fade-in & fade-out
    master_env = np.clip(t / 0.8, 0.0, 1.0) * np.clip((DURATION - t) / 1.2, 0.0, 1.0)
    mix *= master_env[:, None]

    # Soft normalize to -1.5 dBFS
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.84 / peak)

    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print(f"Generated audio: {out_path} ({DURATION}s, {SR}Hz stereo)")


if __name__ == "__main__":
    main()
