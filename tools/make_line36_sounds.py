"""THE DROP - the sounds of mission 3.6 "Theo's Line", all of them made here (no recordings).

    python tools/make_line36_sounds.py [out_dir]          -> export/audio/line36/S_TD_Line36_*.wav, 48 kHz mono, 16 bit

Two crutches on stone, webbing and steel, and one rope: what it sounds like under a hand while a man slides down it, when he stands up in his foot loop, and when a hundred kilos hang on it over
a stone sill. What goes on for ever ends where it begins. The room round it is mission 3.4's.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, circle, hump, noise, put, ring, room, room_round, save, slow, t, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "line36")
K.OUT["prefix"] = "S_TD_Line36_"


def cloth(sec, lo=300, hi=3200, folds=9):
    k = t(sec)
    x = np.zeros_like(k)
    for _ in range(folds):
        at, w = R.uniform(0.1, 0.9) * sec, R.uniform(0.03, 0.12)
        x += band(noise(sec), lo * R.uniform(0.7, 1.4), hi * R.uniform(0.6, 1.2)) * np.exp(-((k - at) / w) ** 2) * R.uniform(0.3, 1.0)
    return x * np.minimum(k / 0.03, 1) * np.minimum((sec - k) / 0.08, 1)


def grip(sec, rate, lo, hi, tight):
    """Rope that is pulled over something: it holds, it gives, it holds; many small slips, closer together the harder it is pulled."""
    x = np.zeros(int(sec * SR))
    at = 0.03
    while at < sec - 0.06:
        d = R.uniform(0.004, 0.014)
        n = int(6 * d * SR)
        g = band(R.normal(size=n), lo, hi) * np.exp(-np.arange(n) / SR / d) * R.uniform(0.3, 1.0)
        put(x, g, at)
        put(x, 0.5 * wood(0.06, R.uniform(180, 340), 0.012, 0.4), at, R.uniform(0.1, 0.5) * tight)
        at += R.exponential(1.0 / rate) + 0.006
    return x


# a rubber foot on stone, the tube that rings a little, the button in the tube that rattles; then his good leg
for i in (1, 2):
    x = np.zeros(int(1.1 * SR))
    put(x, wood(0.25, R.uniform(95, 120), 0.035, 0.25), 0.03, 1.0)
    put(x, ring(0.4, ((R.uniform(610, 700), 0.5), (1840, 0.35), (3320, 0.2)), 0.05), 0.035, 0.45)
    for at in (0.05, 0.075, 0.115):
        put(x, ring(0.08, ((4100, 1.0), (6900, 0.5)), 0.008), at, R.uniform(0.05, 0.16))
    put(x, cloth(0.45), 0.30, 0.25)
    put(x, wood(0.3, 72, 0.05, 0.12) + 0.5 * band(noise(0.3), 300, 2400) * np.exp(-t(0.3) / 0.04), 0.62, 0.7)
    save("Crutch_%d" % i, room(x, 0.42, 2.2, 2200, 2.4), 0.6)

x = np.zeros(int(3.4 * SR))
put(x, cloth(1.5, folds=16), 0.05, 0.9)
put(x, wood(0.4, 66, 0.07, 0.15), 1.25, 1.2)
for at in (1.65, 1.86):
    put(x, ring(0.5, ((660, 0.6), (1840, 0.5), (3320, 0.3)), 0.09), at, 0.5)
    put(x, wood(0.2, 130, 0.03, 0.4), at + 0.004, 0.5)
k = t(1.0)
breath = band(noise(1.0), 350, 1500) * np.sin(np.pi * k) ** 1.4
put(x, breath, 2.2, 0.5)
save("SitsDown", room(x, 0.35, 2.2, 2200, 2.4), 0.6)

x = np.zeros(int(0.9 * SR))
put(x, cloth(0.5, 500, 4200, 7), 0.02, 0.8)
put(x, ring(0.2, ((2300, 0.8), (3900, 0.5)), 0.02), 0.36, 0.5)
put(x, wood(0.1, 520, 0.012, 0.6), 0.37, 0.5)
save("Strap", room(x, 0.3, 2.2, 2400, 2.2), 0.45)

# a steel sleeve on a thread: it turns, and it turns, and it is shut
x = np.zeros(int(2.0 * SR))
for n in range(9):
    at = 0.08 + 0.135 * n + R.uniform(-0.012, 0.012)
    put(x, ring(0.14, ((3100 + 90 * n, 0.8), (5200, 0.5), (8100, 0.3)), 0.016), at, 0.35 + 0.03 * n)
    put(x, band(noise(0.07), 2400, 9000) * np.exp(-t(0.07) / 0.02), at + 0.02, 0.25)
put(x, ring(0.3, ((1900, 1.0), (3400, 0.7)), 0.05) + 0.5 * wood(0.3, 300, 0.02, 0.5), 1.38, 0.9)
save("Ring", room(x, 0.3, 2.2, 2600, 2.2), 0.5)

x = np.zeros(int(1.0 * SR))
put(x, grip(0.6, 60, 250, 2200, 1.0), 0.02, 1.0)
put(x, wood(0.5, 88, 0.09, 0.2), 0.10, 0.8)
save("Nod", room(x, 0.32, 2.4, 1500, 2.4), 0.55)

# a man slides down it a long way below: the whole rope sings, low, and it is rough
s = 6.0
k = t(s)
low = circle(s, lambda f: hump(f, 74, 0.10)) + 0.6 * circle(s, lambda f: hump(f, 148, 0.10)) + 0.25 * circle(s, lambda f: hump(f, 222, 0.12))
fine = circle(s, lambda f: hump(f, 1900, 0.8))
x = low / np.std(low) * slow(s, (2, 5, 9), 0.3) + 0.22 * fine / np.std(fine) * (1 + 0.6 * np.sin(2 * np.pi * round(74 * s) / s * k))
save("RopeHum", room_round(x, 0.2, 2.2, 1500, 2.2), 0.5, True)

x = grip(1.9, 34, 160, 1300, 1.6)
k = t(1.9)[:len(x)]
save("Groan", room(x * np.sin(np.pi * k / 1.9) ** 0.7, 0.4, 3.0, 1200, 3.0), 0.6)

s = 7.0
x = np.zeros(int(s * SR))
at = 0.0
while at < s:
    d = R.uniform(0.006, 0.02)
    n = int(6 * d * SR)
    around(x, band(R.normal(size=n), 140, 1200) * np.exp(-np.arange(n) / SR / d), at, R.uniform(0.2, 1.0))
    around(x, wood(0.08, R.uniform(120, 230), 0.02, 0.3), at, R.uniform(0.1, 0.5))
    at += R.exponential(1.0 / 26) + 0.01
save("Groaning", room_round(x, 0.35, 2.8, 1200, 2.8), 0.55, True)

x = np.zeros(int(0.7 * SR))
put(x, grip(0.12, 90, 500, 3200, 0.8), 0.01, 0.8)
put(x, ring(0.25, ((1250, 0.9), (2700, 0.6), (4800, 0.3)), 0.03) + 0.7 * wood(0.25, 210, 0.02, 0.5), 0.09, 0.8)
save("ClampHolds", room(x, 0.3, 2.4, 2200, 2.4), 0.5)
