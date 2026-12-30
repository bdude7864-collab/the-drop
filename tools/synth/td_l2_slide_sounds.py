# THE DROP - Layer 2: the grit a debris slope sheds before it goes (World/TDSlideZone's warning).
#   python tools/synth/td_l2_slide_sounds.py <out dir>   ->  S_TD_L2_Trickle.wav (3.2 s, 48 kHz, mono, 16 bit)
# A dry trickle: tiny grains ticking down over each other, thickening as it runs, a few small stones knocking, and the
# hiss of grit under it. The slide itself is the rim's own rockfall (S_TD_Rockfall_03). Seeded, so it's the same each run.
import os
import sys
import wave

import numpy as np

SR = 48000
DUR = 3.2


def band(x, lo, hi):
    """Band-limit by FFT, with soft edges a quarter-octave wide."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    m = np.clip((f - lo * 0.84) / (lo * 0.16), 0.0, 1.0) * np.clip((hi * 1.19 - f) / (hi * 0.19), 0.0, 1.0)
    return np.fft.irfft(X * m, len(x))


def trickle(seed=1891):
    rng = np.random.default_rng(seed)
    n = int(SR * DUR)
    t = np.arange(n) / SR
    grit = np.zeros(n)
    now = 0.0
    while True:
        rate = 25.0 + 120.0 * min(1.0, now / 2.3)          # thickening as more of the slope gives
        now += rng.exponential(1.0 / rate)
        i = int(now * SR)
        L = int(SR * rng.uniform(0.0006, 0.003))
        if i + L >= n:
            break
        env = np.exp(-np.arange(L) / (L / 4.0))
        grit[i:i + L] += rng.normal(0.0, 1.0, L) * env * rng.uniform(0.15, 1.0)
    grit = band(grit, 1800.0, 9000.0)
    stones = np.zeros(n)
    now = 0.1
    while True:
        now += rng.exponential(1.0 / 7.0)
        i = int(now * SR)
        L = int(SR * rng.uniform(0.008, 0.022))
        if i + L >= n:
            break
        k = np.arange(L)
        f0 = rng.uniform(700.0, 1600.0)
        stones[i:i + L] += np.sin(2 * np.pi * f0 * k / SR + rng.uniform(0, 6.28)) * np.exp(-k / (L / 5.0)) * rng.uniform(0.2, 0.7)
    hiss = band(rng.normal(0.0, 1.0, n), 2500.0, 11000.0) * 0.06 * np.clip(t / 1.5, 0.0, 1.0)
    x = grit + 0.5 * stones + hiss
    x *= np.minimum(1.0, t / 0.15) * np.minimum(1.0, (DUR - t) / 0.6)
    x = x / np.max(np.abs(x))
    return np.tanh(3.0 * x) / np.tanh(3.0) * 0.7      # the grains' peaks rounded off, so the trickle carries


def write(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1.0, 1.0) * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "S_TD_L2_Trickle.wav")
    write(p, trickle())
    print(p)
