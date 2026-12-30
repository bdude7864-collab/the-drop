"""THE DROP - synthesized stand-ins for mission 1.1: the distant collapse under Low Bank and the bridge cables humming.

    python tools/synth/td_gb_sounds.py export/audio
Writes S_TD_GB_Rumble.wav (14 s) and S_TD_GB_CableHum.wav (12 s), 48 kHz mono 16-bit. Stand-ins until recorded.
"""
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(214)


def lowpass(x, hz, order=4):
    return sosfilt(butter(order, hz, "low", fs=SR, output="sos"), x)


def band(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def env(n, attack, release, total):
    t = np.arange(n) / SR
    e = np.clip(t / attack, 0, 1) * np.clip((total - t) / release, 0, 1)
    return e


def rumble():
    secs = 14.0
    n = int(SR * secs)
    t = np.arange(n) / SR
    brown = np.cumsum(rng.standard_normal(n))
    brown -= lowpass(brown, 4, 2)                      # no DC drift
    deep = lowpass(brown, 70)
    deep /= np.abs(deep).max()
    swell = env(n, 2.5, 6.0, secs) * (1 + 0.35 * np.sin(2 * np.pi * 0.37 * t) * np.sin(2 * np.pi * 0.11 * t))
    out = deep * swell
    # far-off breaking: a few low, smeared cracks and a tail of debris, two to six seconds in
    for when, size in ((2.1, 1.0), (2.9, 0.6), (3.6, 0.8), (4.4, 0.5), (5.8, 0.7)):
        i = int(when * SR)
        burst = rng.standard_normal(int(SR * 1.2)) * np.exp(-np.arange(int(SR * 1.2)) / (SR * 0.25))
        burst = lowpass(band(burst, 40, 400), 260)
        out[i:i + burst.size] += size * 0.9 * burst / np.abs(burst).max()
    debris = band(rng.standard_normal(n), 150, 900) * env(n, 4.0, 5.0, secs) * 0.08
    out += debris * (t > 3.0)
    return out / np.abs(out).max() * 0.71              # -3 dBFS peak


def cable_hum():
    secs = 12.0
    n = int(SR * secs)
    t = np.arange(n) / SR
    wobble = 1 + 0.004 * np.sin(2 * np.pi * 0.6 * t)
    tone = sum(a * np.sin(2 * np.pi * f * wobble * t + p) for f, a, p in
               ((46.0, 1.0, 0.0), (46.7, 0.8, 1.3), (92.4, 0.45, 0.4), (138.9, 0.22, 2.0), (231.0, 0.08, 0.9)))
    beat = 0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * t)      # two cables a hair apart in pitch
    sing = band(rng.standard_normal(n), 300, 1400) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t) ** 2)
    out = (tone * beat + sing) * env(n, 2.0, 4.0, secs)
    return out / np.abs(out).max() * 0.5               # -6 dBFS: under the rumble


def write(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    write(out + "/S_TD_GB_Rumble.wav", rumble())
    write(out + "/S_TD_GB_CableHum.wav", cable_hum())
    print("ok")
