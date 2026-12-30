"""THE DROP - the sounds of mission 4.1 "Last Supplies", all of them made here (no recordings).

    python tools/make_supplies41_sounds.py [out_dir]          -> export/audio/supplies41/S_TD_Supplies41_*.wav, 48 kHz mono, 16 bit

A wet finger on a table; rubber, plastic and steel that are laid on canvas; a handle on a wire, and a hundred and eighteen metres further up a bell under six coats of whitewash; what a bag
sounds like that sits down on a timber, and what a cylinder does; three blows on an iron plate. The air in the shaft and the organ are mission 3.1's.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, circle, hump, noise, put, ring, room, room_round, save, slow, t, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "supplies41")
K.OUT["prefix"] = "S_TD_Supplies41_"
SHAFT = dict(rt=2.9, bright=2100, long=3.6)
CRYPT = dict(rt=1.4, bright=3000, long=1.7)


def cloth(sec, lo=300, hi=3200, folds=9):
    k = t(sec)
    x = np.zeros_like(k)
    for _ in range(folds):
        at, w = R.uniform(0.1, 0.9) * sec, R.uniform(0.03, 0.12)
        x += band(noise(sec), lo * R.uniform(0.7, 1.4), hi * R.uniform(0.6, 1.2)) * np.exp(-((k - at) / w) ** 2) * R.uniform(0.3, 1.0)
    return x * np.minimum(k / 0.03, 1) * np.minimum((sec - k) / 0.08, 1)


def thud(sec, f, decay, soft=600):
    k = t(sec)
    x = np.sin(2 * np.pi * f * k * (1 - 0.12 * np.exp(-k / 0.05))) * np.exp(-k / decay)
    return x + 0.5 * band(noise(sec), None, soft) * np.exp(-k / (0.35 * decay)) * 3.0


def steel(sec, f, decay=0.34):
    """An empty-sounding cylinder that is not empty: short, and never a pure note."""
    return ring(sec, [(f, 1.0), (f * 1.013, 0.6), (f * 2.71, 0.55), (f * 5.18, 0.30), (f * 8.3, 0.12)], decay)


def crumbs(sec, many, first=0.0, lo=900, hi=5200, floor=0.0):
    """Small things that fall and stop."""
    x = np.zeros(int(sec * SR))
    for _ in range(many):
        at = first + R.exponential(0.22)
        n = 0.05
        g = band(noise(n), lo * R.uniform(0.7, 1.5), hi * R.uniform(0.6, 1.0)) * np.exp(-t(n) / R.uniform(0.003, 0.012))
        put(x, g, at, R.uniform(0.1, 0.8))
        if floor:
            put(x, ring(0.2, [(floor * R.uniform(0.8, 1.6), 1.0), (floor * 3.1, 0.4)], 0.05), at, 0.12)
    return x


# ---- the crypt
k = t(6.0)
x = np.zeros_like(k)
for at, sec in ((0.2, 1.7), (2.2, 1.6), (4.3, 0.8)):
    n = t(sec)
    rub = band(noise(sec), 700, 3800) * (0.5 + 0.5 * np.sin(2 * np.pi * (31 + 9 * np.sin(3 * n)) * n)) * np.sin(np.pi * n / sec) ** 0.6
    put(x, rub, at)
save("Cup", room(x, 0.12, **CRYPT), 0.16)

x = cloth(0.5, 260, 2600, 6)
put(x, wood(0.08, 520, 0.018, 0.3), 0.10, 0.35)
save("Take", room(x, 0.10, **CRYPT), 0.34)
x = np.zeros(int(0.7 * SR))
put(x, thud(0.35, 118, 0.05, 900), 0.03, 0.8)
put(x, cloth(0.5, 300, 2200, 5), 0.02, 0.6)
save("Lay", room(x, 0.12, **CRYPT), 0.46)
x = np.zeros(int(0.7 * SR))
put(x, thud(0.3, 150, 0.035, 1400), 0.02, 0.8)
put(x, crumbs(0.4, 5, 0.03), 0.02, 0.4)
save("Back", room(x, 0.16, **CRYPT), 0.44)
x = np.zeros(int(1.0 * SR))
put(x, steel(0.8, 418, 0.20), 0.05, 0.30)
put(x, steel(0.4, 1130, 0.06), 0.02, 0.25)
put(x, cloth(0.5, 300, 2400, 4), 0.0, 0.7)
save("TakeSteel", room(x, 0.18, **CRYPT), 0.42)
x = np.zeros(int(1.3 * SR))
put(x, thud(0.5, 82, 0.09, 700), 0.04, 1.0)
put(x, steel(1.0, 402, 0.26), 0.045, 0.42)
put(x, steel(0.5, 415, 0.12), 0.21, 0.16)
save("LaySteel", room(x, 0.18, **CRYPT), 0.62)

# ---- the handle and the bell
x = np.zeros(int(1.0 * SR))
n = t(0.5)
put(x, band(noise(0.11), 900, 5200) * np.exp(-t(0.11) / 0.03), 0.0, 0.7)                            # the rod in its guide
put(x, ring(0.4, [(1240, 1.0), (2980, 0.5), (4700, 0.2)], 0.07), 0.055, 0.5)                          # and against its stop
put(x, np.sin(2 * np.pi * np.cumsum(300 + 3400 * np.exp(-n / 0.045)) / SR) * np.exp(-n / 0.10), 0.05, 0.20)     # a blow runs up a wire: the high notes first
for at in (0.21, 0.26, 0.34):
    put(x, ring(0.12, [(1900 * R.uniform(0.9, 1.2), 1.0), (4100, 0.4)], 0.02), at, R.uniform(0.08, 0.2))
save("Pull", room(x, 0.22, **SHAFT), 0.52)
n = t(4.5)
x = sum(a * np.sin(2 * np.pi * f * n + R.uniform(0, 6)) * np.exp(-n / d) for f, a, d in ((612, 1.0, 1.25), (617.5, 0.55, 1.1), (1268, 0.75, 0.7), (1291, 0.35, 0.6), (2105, 0.5, 0.36), (3180, 0.35, 0.2), (4620, 0.2, 0.09)))
x += band(noise(4.5), 1500, 6000) * np.exp(-n / 0.006) * 1.2
x = band(x, 260, 2600) * np.minimum(n / 0.004, 1)
save("BellFar", room(x, 0.62, rt=4.2, bright=1500, long=4.6), 0.62)
x = band(noise(0.09), 700, 2900) * np.exp(-t(0.09) / 0.007)
put(x, band(noise(0.05), 900, 2700) * np.exp(-t(0.05) / 0.004), 0.030, 0.6)
save("LampOn", x, 0.35)

# ---- the load
x = np.zeros(int(2.2 * SR))
put(x, thud(0.7, 62, 0.13, 420), 0.02, 1.0)
put(x, wood(0.6, 128, 0.11, 0.35), 0.02, 0.75)
put(x, cloth(0.5, 220, 1800, 5), 0.02, 0.35)
put(x, crumbs(1.7, 34, 0.25, 700, 4200, 640), 0.0, 0.35)
save("Knock", room(x, 0.42, **SHAFT), 0.78)
x = np.zeros(int(2.4 * SR))
put(x, thud(0.7, 58, 0.12, 460), 0.02, 0.8)
put(x, wood(0.6, 141, 0.10, 0.5), 0.02, 0.7)
for at, f, a in ((0.024, 388, 0.55), (0.047, 455, 0.35), (0.085, 402, 0.25), (0.15, 690, 0.12)):
    put(x, steel(1.6, f, 0.42), at, a)
put(x, crumbs(1.7, 34, 0.25, 700, 4200, 640), 0.0, 0.35)
save("KnockSteel", room(x, 0.46, **SHAFT), 0.86)
x = np.zeros(int(3.4 * SR))
put(x, cloth(0.62, 260, 2400, 14), 0.0, 1.0)
put(x, wood(0.5, 96, 0.12, 0.1), 0.30, 0.5)
n = t(1.0)
put(x, np.sin(2 * np.pi * (31 + 26 * np.exp(-n / 0.10)) * n) * np.exp(-n / 0.20), 0.98, 1.2)           # the rope has it again
put(x, band(noise(0.5), 180, 900) * np.exp(-t(0.5) / 0.05), 0.98, 1.2)
for i in range(9):
    put(x, wood(0.08, R.uniform(170, 300), 0.014, 0.3), 1.02 + 0.055 * i * R.uniform(0.8, 1.2), 0.3 * 0.8 ** i)
put(x, crumbs(1.6, 46, 0.1, 700, 5000, 620), 1.7, 0.55)
save("Tip", room(x, 0.40, **SHAFT), 0.82)
x = cloth(0.9, 380, 3000, 8)
put(x, crumbs(0.8, 10, 0.2), 0.05, 0.3)
save("Scrape", room(x, 0.40, **SHAFT), 0.36)
x = np.zeros(int(1.6 * SR))
put(x, thud(0.6, 74, 0.10, 520), 0.02, 1.0)
for f, a in ((212, 0.30), (547, 0.18), (1260, 0.10)):
    put(x, ring(0.6, [(f, 1.0), (f * 1.02, 0.6)], 0.09), 0.025, a)
put(x, cloth(0.7, 220, 1900, 6), 0.03, 0.45)
save("Land", room(x, 0.26, **SHAFT), 0.72)
x = np.zeros(int(2.2 * SR))
put(x, thud(0.6, 70, 0.10, 520), 0.02, 0.9)
for at, f, a in ((0.02, 391, 0.6), (0.06, 462, 0.4), (0.13, 398, 0.3), (0.24, 704, 0.12)):
    put(x, steel(1.6, f, 0.36), at, a)
for f, a in ((212, 0.35), (547, 0.2)):
    put(x, ring(0.7, [(f, 1.0), (f * 1.02, 0.6)], 0.10), 0.025, a)
save("LandSteel", room(x, 0.32, **SHAFT), 0.84)
x = np.zeros(int(0.8 * SR))
put(x, band(noise(0.03), 1800, 8000) * np.exp(-t(0.03) / 0.004), 0.02, 0.8)
put(x, ring(0.3, [(2620, 1.0), (4150, 0.6), (6900, 0.3)], 0.05), 0.02, 0.5)
put(x, ring(0.3, [(2280, 1.0), (3900, 0.5)], 0.04), 0.31, 0.6)
put(x, cloth(0.4, 400, 2600, 4), 0.1, 0.5)
save("Unhook", room(x, 0.20, **SHAFT), 0.5)
x = np.zeros(int(1.0 * SR))
put(x, ring(0.5, [(884, 1.0), (1530, 0.7), (2710, 0.5), (4300, 0.25)], 0.07), 0.02, 0.7)
put(x, thud(0.15, 190, 0.02, 1500), 0.02, 0.5)
for i in range(6):
    put(x, wood(0.05, R.uniform(700, 1400), 0.008, 0.6), 0.10 + 0.05 * i * R.uniform(0.6, 1.4), 0.16)
save("Tin", room(x, 0.18, **SHAFT), 0.46)

s = 8.0
hiss = circle(s, lambda f: hump(f, 1900, 0.7) + 0.5 * hump(f, 480, 0.5))
x = 0.5 * hiss / np.std(hiss) * slow(s, (3, 8, 13), 0.35)
for i in range(46):
    around(x, wood(0.09, R.uniform(150, 260), 0.018, 0.25), i * s / 46 + R.uniform(-0.03, 0.03), R.uniform(0.5, 1.6))
save("RopeRuns", room_round(x, 0.30, 2.9, 1900, 3.0), 0.42, True)

# ---- nine people, one iron plate, three blows
x = np.zeros(int(4.2 * SR))
for i in range(3):
    for _ in range(9):
        at = 0.05 + 0.98 * i + abs(R.normal(0, 0.012))
        put(x, thud(0.9, R.uniform(44, 52), 0.24, 260), at, 0.22)
        put(x, ring(1.4, [(163 * R.uniform(0.99, 1.01), 1.0), (271, 0.7), (418, 0.5), (766, 0.25), (1190, 0.1)], 0.40), at, 0.12)
x = band(x, 28, 1500)
save("Answer", room(x, 0.62, rt=5.0, bright=1100, long=5.6), 0.95)

# ---- boots on wet stone and on the grating
for i in range(3):
    x = np.zeros(int(0.5 * SR))
    put(x, thud(0.2, R.uniform(92, 118), 0.028, 900), 0.01, 0.8)
    put(x, band(noise(0.22), 900, 5200) * np.exp(-t(0.22) / 0.04), 0.012, 0.35)
    put(x, crumbs(0.3, 6, 0.02, 1500, 7000), 0.02, 0.35)
    put(x, ring(0.3, [(232, 1.0), (590, 0.5)], 0.05), 0.012, 0.10)
    save("Step_%d" % (i + 1), room(x, 0.20, **SHAFT), 0.40)
