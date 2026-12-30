"""THE DROP - the sounds of mission 3.7 "The Story Breaks", all of them made here (no recordings).

    python tools/make_story37_sounds.py [out_dir]          -> export/audio/story37/S_TD_Story37_*.wav, 48 kHz mono, 16 bit

Paper and wood in the crypt of 3.1, the lamp on a news camera, and all the lamps on the rim of the hole at once, from half a street away.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, band, noise, put, ring, room, save, t, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "story37")
K.OUT["prefix"] = "S_TD_Story37_"


def sheet(sec, crackles, lo=900, hi=7600):
    """Paper that is moved: it rustles as a whole, and here and there a crease snaps."""
    k = t(sec)
    x = band(noise(sec), lo, hi) * (0.25 + 0.75 * np.abs(np.interp(k, np.linspace(0, sec, 9), R.uniform(0.0, 1.0, 9)))) * np.minimum(k / 0.02, 1) * np.minimum((sec - k) / 0.09, 1) * 0.5
    for _ in range(crackles):
        d = R.uniform(0.0012, 0.004)
        n = int(7 * d * SR)
        put(x, band(R.normal(size=max(n, 64)), 1600, 9800) * np.exp(-np.arange(max(n, 64)) / SR / d), R.uniform(0.02, sec - 0.05), R.uniform(0.2, 0.9))
    return x


# three sheets are laid down one after the other, and smoothed with the flat of a hand
x = np.zeros(int(2.7 * SR))
for at in (0.05, 0.72, 1.36):
    put(x, sheet(0.42, 16), at, 0.8)
    put(x, wood(0.2, R.uniform(120, 150), 0.03, 0.25), at + 0.36, 0.7)
put(x, sheet(0.55, 5, 500, 4200), 1.95, 0.5)
save("Sheets", room(x, 0.34, 1.7, 2400, 2.0), 0.55)

# something is taken off a table of old boards
x = np.zeros(int(0.7 * SR))
put(x, wood(0.12, 210, 0.014, 0.5), 0.03, 0.8)
put(x, band(noise(0.22), 500, 3600) * np.exp(-t(0.22) / 0.05), 0.04, 0.35)
put(x, sheet(0.25, 4), 0.08, 0.3)
save("Take", room(x, 0.28, 1.7, 2400, 1.4), 0.45)

# and put down again, on paper
x = np.zeros(int(0.8 * SR))
put(x, sheet(0.20, 5), 0.02, 0.4)
put(x, wood(0.25, 135, 0.035, 0.35), 0.16, 1.0)
put(x, wood(0.12, 290, 0.012, 0.5), 0.168, 0.4)
save("Lay", room(x, 0.30, 1.7, 2200, 1.6), 0.5)

# a rocker switch, and what a small lamp's supply does until it is warm
x = np.zeros(int(1.6 * SR))
put(x, ring(0.08, ((2600, 1.0), (4100, 0.7), (6200, 0.4)), 0.006), 0.03, 0.9)
put(x, wood(0.08, 420, 0.008, 0.6), 0.031, 0.8)
k = t(1.4)
put(x, (np.sin(2 * np.pi * 9800 * k) * 0.02 + np.sin(2 * np.pi * 100 * k) * 0.05) * np.exp(-k / 0.5) * np.minimum(k / 0.05, 1), 0.06, 1.0)
save("LampOn", room(x, 0.26, 1.7, 2600, 1.6), 0.4)

# the contactors of ten lamp masts, half a street off, and the echo of the hole behind them; then they hum
x = np.zeros(int(7.0 * SR))
for i in range(10):
    at = 0.05 + 0.35 * i + R.uniform(-0.05, 0.05)
    put(x, wood(0.5, R.uniform(58, 74), 0.09, 0.18), at, 1.0 - 0.05 * i)
    put(x, ring(0.6, ((R.uniform(300, 360), 0.6), (910, 0.4), (1740, 0.25)), 0.08), at + 0.004, 0.35)
    put(x, band(noise(0.25), 200, 1800) * np.exp(-t(0.25) / 0.03), at, 0.4)
k = t(6.6)
hum = sum(a * np.sin(2 * np.pi * f * k + p) for f, a, p in ((100, 1.0, 0.0), (200, 0.5, 1.0), (300, 0.22, 2.0), (400, 0.12, 0.4))) * np.minimum(k / 3.4, 1) * np.minimum((6.6 - k) / 1.4, 1)
put(x, hum, 0.3, 0.12)
x = band(x, 40, 2600)
save("RimOn", room(x, 0.55, 3.6, 1500, 4.2), 0.7)
