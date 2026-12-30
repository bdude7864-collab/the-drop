"""THE DROP - placeholder sound of a window pane breaking (until a real recording replaces it).

Built from what you hear when annealed glass goes: a sharp crack, a bright shatter as the pane fails, then shards
ringing as they hit each other and, a fraction of a second later, crunching onto the ground below. 48 kHz mono.
    python make_glass_sound.py out.wav [seed]
"""
import sys
import wave

import numpy as np

RATE = 48000


def ping(t0, freq, amp, decay, length, rng):
    """A shard ringing: a few inharmonic partials (thin plates don't ring in octaves)."""
    n = int(length * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    for ratio, gain in ((1.0, 1.0), (2.76, 0.5), (5.40, 0.25), (8.93, 0.12)):
        f = freq * ratio * rng.uniform(0.99, 1.01)
        if f > RATE * 0.45:
            continue
        out += gain * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / (decay / ratio ** 0.5))
    return int(t0 * RATE), amp * out


def bandnoise(n, lo, hi, rng):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    spec[(f < lo) | (f > hi)] = 0.0
    x = np.fft.irfft(spec, n)
    return x / (np.abs(x).max() + 1e-9)


def make(path, seed=7, length=2.6):
    rng = np.random.default_rng(seed)
    n = int(length * RATE)
    out = np.zeros(n)
    t = np.arange(n) / RATE

    # 1. The crack: a hard, very short broadband click.
    k = int(0.004 * RATE)
    out[:k] += rng.standard_normal(k) * np.exp(-np.arange(k) / (0.0008 * RATE)) * 1.0
    # 2. The pane failing: bright noise, 2-14 kHz, gone in ~0.15 s.
    sh = bandnoise(n, 2000, 14000, rng) * np.exp(-t / 0.06) * 0.9
    sh[: int(0.002 * RATE)] *= np.linspace(0, 1, int(0.002 * RATE))
    out += sh
    # 3. Shards ringing against each other right after the break.
    for _ in range(70):
        start, p = ping(rng.uniform(0.005, 0.35) ** 1.3, rng.uniform(2500, 9000), rng.uniform(0.05, 0.25),
                        rng.uniform(0.02, 0.08), 0.4, rng)
        end = min(n, start + len(p))
        out[start:end] += p[: end - start]
    # 4. Landing a fraction of a second later: crunchy, lower bursts plus more rings, thinning out.
    for _ in range(45):
        t0 = 0.45 + rng.gamma(2.0, 0.12)
        if t0 > length - 0.3:
            continue
        m = int(rng.uniform(0.01, 0.04) * RATE)
        s = int(t0 * RATE)
        burst = bandnoise(m, 1200, 7000, rng) * np.exp(-np.arange(m) / (0.008 * RATE)) * rng.uniform(0.1, 0.45)
        out[s:s + m] += burst[: max(0, min(m, n - s))]
        start, p = ping(t0 + rng.uniform(0, 0.01), rng.uniform(2000, 7000), rng.uniform(0.03, 0.15),
                        rng.uniform(0.015, 0.06), 0.3, rng)
        end = min(n, start + len(p))
        out[start:end] += p[: end - start]

    out *= 0.89 / (np.abs(out).max() + 1e-9)   # peak at -1 dBFS
    fade = int(0.05 * RATE)
    out[-fade:] *= np.linspace(1, 0, fade)
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7)
