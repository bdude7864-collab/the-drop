"""THE DROP - the sounds of mission 3.4 "The Cathedral", all of them made here (no recordings).

    python tools/make_cathedral_sounds.py [out_dir]          -> export/audio/cathedral/S_TD_Cathedral_*.wav, 48 kHz mono, 16 bit

A room three hundred metres long. What it sounds like is what it does to small things: a shout that comes back after one and three quarter seconds, a drop that falls past and lands a
hundred metres further down, a tone that is hardly there and never stops. What goes on for ever ends where it begins.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, circle, drop, hump, noise, put, ring, room, room_round, save, slow, t, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "cathedral")
K.OUT["prefix"] = "S_TD_Cathedral_"


def voice(sec, pitch, vowel):
    """A man who shouts: a buzz of the vocal cords through three formants that move from the first vowel to the second."""
    k = t(sec)
    f0 = np.interp(k / sec, (0, 0.18, 0.7, 1), pitch)
    p = 2 * np.pi * np.cumsum(f0 * (1 + 0.012 * np.sin(2 * np.pi * 5.6 * k))) / SR
    buzz = sum(np.sin(n * p + 0.4 * n) / n ** 0.75 for n in range(1, 26))
    x = np.zeros_like(k)
    for lo, hi in ((0, 0.5), (0.5, 1)):
        w = np.clip(1 - np.abs(k / sec - (0.25 if lo == 0 else 0.75)) / 0.5, 0, 1)
        for f, a, q in vowel[0 if lo == 0 else 1]:
            x += w * a * band(buzz, f / q, f * q)
    return x * np.minimum(k / 0.03, 1) * np.minimum((sec - k) / 0.12, 1)


def crunch(sec, grains, lo, hi, toe, dry):
    """A foot on a crust: many small breaks, first under the heel and then under the toe, and what lies under it gives a little."""
    k = t(sec)
    x = np.zeros_like(k)
    for i in range(grains):
        at = abs(R.normal(0.045, 0.030)) if i % 5 < 2 else toe + R.normal(0, 0.045)
        d = R.uniform(0.0015, 0.0075)
        n = int(5 * d * SR)
        j = int(np.clip(at, 0.004, sec - 6 * d) * SR)
        f = R.uniform(lo, hi)
        g = R.normal(size=n) * np.exp(-np.arange(n) / SR / d)
        g = g * 0.6 + 0.8 * np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / (0.6 * d))
        x[j:j + n] += g * R.uniform(0.15, 1.0) ** 2
    under = band(noise(sec), 70, 260) * (np.exp(-((k - 0.05) / 0.030) ** 2) + 0.8 * np.exp(-((k - toe) / 0.045) ** 2))
    return band(x, lo * 0.5, min(hi * 1.6, 15000)) * dry + under / max(np.abs(under).max(), 1e-6) * 0.5


# "Hey-oh": what comes back from the far wall has lost its consonants and its high notes
A = ((620, 1.0, 1.25), (1700, 0.55, 1.18), (2500, 0.3, 1.15))
O = ((480, 1.0, 1.25), (860, 0.7, 1.2), (2400, 0.12, 1.15))
x = np.zeros(int(1.4 * SR))
put(x, voice(0.42, (210, 262, 250, 225), (A, A)), 0.02)
put(x, voice(0.62, (240, 236, 214, 168), (O, O)), 0.46)
save("Echo", room(band(x, 180, 1500, 3), 0.85, 6.5, 900, 7.5), 0.7)

s = 23.0
low = circle(s, lambda f: hump(f, 41, 0.35))
air = circle(s, lambda f: hump(f, 260, 0.9))
x = low / np.std(low) * slow(s, (1, 2, 5), 0.5) + 0.22 * air / np.std(air) * slow(s, (2, 3, 7), 0.6)
for at in (3.1, 9.7, 16.4, 20.2):
    around(x, room(drop(R.uniform(700, 1300), 0.06), 0.9, 6.0, 1200, 5.0), at, R.uniform(1.0, 2.4))
save("Void", x, 0.5, True)

k = t(0.55)
fall = band(noise(0.55), 500, 4200) * np.exp(-((k - 0.27) / 0.09) ** 2)
save("DropPasses", fall + 0.5 * np.sin(2 * np.pi * np.cumsum(np.interp(k, (0, 0.27, 0.55), (980, 820, 560))) / SR) * np.exp(-((k - 0.27) / 0.06) ** 2), 0.35)

x = np.zeros(int(0.5 * SR))
put(x, drop(760, 0.07, 1.6), 0.02)
save("DropLands", room(band(x, 200, 2400), 0.95, 7.0, 1300, 8.0), 0.45)

x = np.zeros(int(5.2 * SR))
for at, sec, lo, hi, g in ((0.05, 0.7, 500, 3600, 0.6), (0.95, 0.5, 600, 4200, 0.7), (1.7, 0.9, 400, 3000, 0.8), (2.9, 0.4, 700, 4600, 0.6), (3.5, 1.1, 350, 2600, 1.0)):
    k = t(sec)
    n = band(noise(sec), lo, hi) * np.sin(np.pi * k / sec) ** 0.8 * (0.7 + 0.3 * np.sin(2 * np.pi * 47 * k))        # rope over rope, and at the end it is pulled tight
    put(x, n, at, g)
put(x, wood(0.4, 170, 0.06, 0.3), 4.5, 0.8)
save("Knot", room(x, 0.35, 2.6, 1600, 2.6), 0.5)

x = np.zeros(int(0.7 * SR))
put(x, ring(0.35, ((2850, 1.0), (4620, 0.7), (7300, 0.4)), 0.05), 0.02)
put(x, ring(0.2, ((3900, 1.0), (6100, 0.5)), 0.02), 0.16, 0.6)
save("Clip", room(x, 0.4, 3.0, 2600, 3.0), 0.55)

x = np.zeros(int(0.8 * SR))
put(x, ring(0.12, ((2100, 1.0), (3700, 0.5)), 0.01) + 0.4 * wood(0.12, 420, 0.02, 0.5), 0.03)
k = t(0.6)
put(x, 0.05 * np.sin(2 * np.pi * 100 * k) * np.minimum(k / 0.05, 1) * np.minimum((0.6 - k) / 0.2, 1), 0.1)
save("LampOn", room(x, 0.35, 3.0, 2200, 3.0), 0.5)

s = 5.0
k = t(s)
rise = np.clip(k / 2.2, 0, 1) ** 2 * np.clip((s - k) / 2.0, 0, 1)
x = (np.sin(2 * np.pi * np.cumsum(np.interp(k, (0, 2.2, s), (62, 98, 98))) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(np.interp(k, (0, 2.2, s), (93, 147, 147))) / SR)) * rise
x += 0.5 * band(noise(s), 900, 5200) * rise * 0.4
save("Lights", room(x, 0.7, 6.0, 1800, 6.5), 0.55)

s = 6.0
x = np.zeros(int(s * SR))
k = t(s)
for f, a in ((148, 1.0), (151, 0.8), (296, 0.5), (444, 0.35), (902, 0.12)):
    n = round(f * s) / s
    x += a * np.sin(2 * np.pi * n * k + R.uniform(0, 6.28))
buzz = circle(s, lambda f: hump(f, 2100, 0.6))
x = x * (1 + 0.12 * np.sin(2 * np.pi * 7 / s * k)) + 0.4 * buzz / np.std(buzz)
save("Hum", room_round(x, 0.3, 4.0, 1800, 4.0), 0.5, True)

# the floor: gypsum, a crust over powder
for i in range(1, 7):
    save("Step_%d" % i, room(crunch(0.42, 210, 1400, 6800, R.uniform(0.16, 0.21), 0.55), 0.22, 3.5, 2600, 3.0), R.uniform(0.42, 0.55))
