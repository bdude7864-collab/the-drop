"""THE DROP - the sounds of mission 3.1 "The Back Door", all of them made here (no recordings).

    python tools/make_shaft_sounds.py [out_dir]          -> export/audio/shaft/S_TD_Shaft_*.wav, 48 kHz mono, 16 bit

A crypt; an iron plate; air that comes up a shaft and air that is drawn down it; one organ pipe upstairs that nobody plays; a stone that needs five seconds; what a hammer says to good
rock, to cracked rock, to a loose slab, to rust and to oak; a drill; a bolt that comes out; beams that let go, go past, and land a hundred metres further down.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, band, band_round, circle, hump, noise, put, ring, room, room_round, save, slow, t, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "shaft")
K.OUT["prefix"] = "S_TD_Shaft_"
SHAFT = dict(rt=2.7, bright=2300, long=3.2)
CRYPT = dict(rt=1.5, bright=3000, long=1.8)

# ---- goes on
s = 12.0
low = circle(s, lambda f: hump(f, 70, 0.7))
throat = circle(s, lambda f: hump(f, 185, 0.16) + 0.5 * hump(f, 318, 0.10))
x = 0.8 * low / np.std(low) * slow(s, (2, 5), 0.25) + 0.40 * throat / np.std(throat) * slow(s, (3, 7), 0.4)
save("Air", room_round(x, 0.25, 2.7, 1500, 3.0), 0.55, True)

s = 15.0
low = circle(s, lambda f: hump(f, 90, 0.8))
body = circle(s, lambda f: hump(f, 420, 0.9))
howl = circle(s, lambda f: hump(f, 142, 0.05) + 0.9 * hump(f, 231, 0.05) + 0.7 * hump(f, 408, 0.045) + 0.25 * hump(f, 655, 0.04))
gust = slow(s, (4, 9), 0.42)
x = 0.9 * low / np.std(low) * gust + 0.62 * body / np.std(body) * gust ** 1.4 + 0.75 * howl / np.std(howl) * slow(s, (5, 7), 0.55)
save("Gale", room_round(x, 0.28, 2.7, 2200, 3.0), 0.9, True)

# one pipe of eight foot, the octave over it, and a fifth that does not quite want to; every one of them with its own breath
s = 14.0
k = t(s)
turn = lambda f: round(f * s) / s      # noqa: E731  whole turns, so that it closes
x = np.zeros(len(k))
for f, loud, wide in ((110.0, 1.0, 0.10), (220.6, 0.42, 0.16), (330.9, 0.30, 0.45), (109.4, 0.55, 0.10)):
    f = turn(f)
    sway = slow(s, (3, 5) if wide < 0.3 else (2, 7), wide)
    for h, a in enumerate((1.0, 0.36, 0.30, 0.12, 0.10, 0.05, 0.04), 1):
        x += loud * a * sway ** (1.0 + 0.25 * h) * np.sin(2 * np.pi * turn(f * h) * k + 1.7 * h * f)
breath = circle(s, lambda f: hump(f, 900, 0.8) + 0.8 * hump(f, 330, 0.3))
x = x / np.std(x) + 0.10 * breath / np.std(breath) * slow(s, (4, 9), 0.4)
save("Organ", room_round(band_round(x, 60, 1700), 0.55, 4.6, 1500, 4.6), 0.6, True)

s = 13.0
low = circle(s, lambda f: hump(f, 62, 0.6))
rain = circle(s, lambda f: hump(f, 1900, 0.6))
x = 0.6 * low / np.std(low) * slow(s, (2, 3), 0.2) + 0.09 * rain / np.std(rain) * slow(s, (3, 8), 0.3) + 0.03 * np.sin(2 * np.pi * 50 * t(s))
for at in (1.7, 5.1, 8.8, 11.2):
    K.around(x, 0.5 * ring(0.25, [(R.uniform(900, 1500), 1.0), (R.uniform(2100, 2900), 0.4)], 0.03), at, 0.8)
save("Crypt", room_round(x, 0.35, 1.8, 2400, 2.0), 0.35, True)

s = 4.0
k = t(s)
motor = sum(a * np.sin(2 * np.pi * round(f * s) / s * k + p) for f, a, p in ((96, 0.5, 0.0), (192, 0.6, 1.0), (576, 0.45, 2.0), (1152, 0.35, 0.4), (1728, 0.22, 1.7), (3456, 0.12, 0.9)))
beat = (0.5 + 0.5 * np.sin(2 * np.pi * 48 * k)) ** 6                                              # the hammer in it, 48 to the second
grind = band_round(noise(s), 1200, 7500)
x = 0.55 * motor + 1.5 * grind / np.std(grind) * (0.25 + 1.1 * beat) * 0.5 + 0.8 * beat * np.sin(2 * np.pi * round(240 * s) / s * k)
save("Drill", room_round(x, 0.18, 1.6, 3400, 1.8), 0.8, True)

# ---- what the hammer says
def hit(name, partials, decay, thud, crisp, extra=None, wet=0.28, peak=0.85):
    y = np.zeros(int(2.2 * SR))
    put(y, band(noise(0.03) * np.exp(-t(0.03) / 0.003), 900, 12000), 0.0, crisp)
    if partials:
        put(y, ring(min(2.0, 8 * decay), partials, decay), 0.0, 1.0)
    put(y, wood(0.25, thud[0], thud[1], 0.5), 0.0, thud[2])
    if extra is not None:
        extra(y)
    save(name, room(y, wet, **SHAFT), peak)


def crumbs(many, lo, hi, over, loud):
    def go(y):
        for _ in range(many):
            put(y, ring(0.05, [(R.uniform(lo, hi), 1.0)], R.uniform(0.003, 0.010)), 0.04 + over * R.random() ** 1.6, loud * R.uniform(0.3, 1.0))
    return go


hit("KnockRings", [(1840, 1.0), (2975, 0.75), (4310, 0.5), (6120, 0.35), (8240, 0.2)], 0.16, (210, 0.018, 0.5), 0.9)
hit("KnockDull", [(720, 0.6), (1130, 0.3)], 0.022, (150, 0.03, 1.2), 0.45, crumbs(8, 1200, 3600, 0.5, 0.25))
hit("KnockHollow", [(148, 1.0), (236, 0.8), (391, 0.5), (610, 0.22)], 0.11, (98, 0.07, 1.3), 0.35)
hit("KnockRattles", [(980, 0.5), (1720, 0.35)], 0.03, (170, 0.03, 0.8), 0.7, crumbs(34, 900, 5200, 0.55, 0.45))
hit("KnockThud", [], 0.05, (74, 0.055, 1.6), 0.10, crumbs(10, 500, 1500, 0.35, 0.10), 0.15, 0.75)

# ---- once
x = np.zeros(int(4.4 * SR))
put(x, band(noise(0.5) * np.sin(np.pi * t(0.5) / 0.5) * (0.4 + 0.6 * (R.random(int(0.5 * SR)) > 0.5)), 200, 3600), 0.0, 0.8)            # the bar finds its place
k = t(3.2)
squeal = np.sin(2 * np.pi * np.cumsum(410 + 60 * np.sin(2 * np.pi * 0.7 * k) + 26 * np.sin(2 * np.pi * 11 * k)) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(1130 + 130 * np.sin(2 * np.pi * 0.5 * k + 1)) / SR)
grip = np.clip(band(noise(3.2), None, 14), 0, None)
put(x, squeal * (grip / np.max(grip)) ** 0.8 * np.sin(np.pi * k / 3.2) ** 0.5, 0.5, 0.8)
put(x, band(noise(3.2) * np.sin(np.pi * k / 3.2), 60, 700), 0.4, 0.7)
save("Plate", room(x, 0.38, **CRYPT), 0.9)

x = np.zeros(int(3.6 * SR))
for at, g in ((0.0, 1.0), (0.13, 0.55), (0.21, 0.3)):
    put(x, ring(2.8, [(87, 1.0), (163, 0.9), (271, 0.7), (438, 0.55), (702, 0.35), (1190, 0.2), (2050, 0.12)], 0.55), at, g)
    put(x, band(noise(0.06) * np.exp(-t(0.06) / 0.012), 200, 6000), at, g)
save("PlateDown", room(x, 0.42, **CRYPT), 0.95)

x = np.zeros(int(0.8 * SR))
put(x, ring(0.12, [(1500, 1.0), (2650, 0.6)], 0.012), 0.02, 0.8)
put(x, band(noise(0.25) * np.sin(np.pi * t(0.25) / 0.25), 300, 2600), 0.0, 0.3)
save("StoneGo", room(x, 0.35, **SHAFT), 0.5)

# a hundred and eighteen metres down, on iron and then on stones; what is high in it does not come so far
x = np.zeros(int(2.0 * SR))
put(x, ring(1.0, [(310, 1.0), (522, 0.8), (905, 0.5)], 0.14), 0.0, 1.0)
for at, g in ((0.0, 1.0), (0.24, 0.5), (0.41, 0.35), (0.55, 0.2), (0.64, 0.14)):
    put(x, wood(0.2, 240, 0.03, 0.7), at, g)
save("Stone", band(room(x, 0.75, rt=4.8, bright=1000, long=5.5), 90, 1500), 0.75)

x = np.zeros(int(1.9 * SR))
for at in (0.05, 0.42, 0.80, 1.05):
    d = R.uniform(0.18, 0.32)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 500, 4800), at, R.uniform(0.4, 0.8))
put(x, ring(0.3, [(2700, 1.0), (4300, 0.7), (6700, 0.4)], 0.04), 1.30, 0.8)
put(x, ring(0.2, [(3150, 1.0), (5050, 0.5)], 0.02), 1.37, 0.6)
save("Sling", room(x, 0.2, **CRYPT), 0.65)

x = np.zeros(int(1.4 * SR))
put(x, band(noise(0.7) * np.sin(np.pi * t(0.7) / 0.7) ** 1.5, 150, 1900), 0.0, 0.7)
put(x, wood(0.35, 82, 0.06, 0.3), 0.62, 1.4)
put(x, band(noise(0.3) * np.exp(-t(0.3) / 0.08), 200, 2600), 0.62, 0.6)
save("Carpet", room(x, 0.25, **CRYPT), 0.7)

x = np.zeros(int(1.5 * SR))
put(x, wood(0.3, 105, 0.045, 0.6), 0.0, 1.3)
put(x, band(noise(0.35) * np.exp(-t(0.35) / 0.10), 250, 3400), 0.02, 0.8)
put(x, band(noise(1.0) * np.sin(np.pi * t(1.0) / 1.0), 200, 900), 0.3, 0.35)
save("PushOff", room(x, 0.3, **SHAFT), 0.75)

x = np.zeros(int(0.9 * SR))
put(x, wood(0.3, 88, 0.05, 0.6), 0.0, 1.4)
put(x, band(noise(0.25) * np.exp(-t(0.25) / 0.06), 250, 3000), 0.0, 0.7)
for i in range(10):
    put(x, ring(0.05, [(R.uniform(900, 3400), 1.0)], 0.006), 0.05 + 0.5 * R.random(), R.uniform(0.1, 0.4))
save("Lands", room(x, 0.3, **SHAFT), 0.7)

x = np.zeros(int(2.4 * SR))
for i in range(3):
    put(x, ring(0.2, [(2350, 1.0), (3900, 0.7), (6100, 0.4)], 0.035), 0.05 + 0.26 * i, 0.9 + 0.1 * i)
    put(x, wood(0.1, 220, 0.02, 0.6), 0.05 + 0.26 * i, 0.7)
for i in range(30):
    put(x, ring(0.03, [(R.uniform(3000, 3600), 1.0), (5200, 0.4)], 0.004), 0.95 + 0.032 * i + (0.18 if i >= 15 else 0.0), 0.45)            # the ratchet
put(x, band(noise(0.12) * np.sin(np.pi * t(0.12) / 0.12), 900, 3000), 2.12, 0.5)
save("BoltIn", room(x, 0.25, **SHAFT), 0.7)

x = np.zeros(int(2.2 * SR))
put(x, wood(0.25, 130, 0.04, 0.9), 0.0, 1.6)
put(x, band(noise(0.4) * np.exp(-t(0.4) / 0.10), 150, 5200), 0.0, 1.2)
put(x, ring(0.6, [(1900, 1.0), (3300, 0.7), (5600, 0.4)], 0.07), 0.03, 0.8)
for i in range(46):
    put(x, ring(0.05, [(R.uniform(500, 3600), 1.0)], R.uniform(0.004, 0.014)), 0.05 + 1.5 * R.random() ** 1.5, R.uniform(0.15, 0.8))
save("Rip", room(x, 0.32, **SHAFT), 0.95)

# oak of 1893 that has had enough
x = np.zeros(int(2.4 * SR))
for i in range(26):
    at = 0.75 * R.random() ** 0.7
    put(x, wood(R.uniform(0.04, 0.12), R.uniform(260, 1500), R.uniform(0.006, 0.02), 0.9), at, R.uniform(0.2, 0.9))
put(x, wood(0.5, 92, 0.09, 0.8), 0.72, 2.0)
put(x, band(noise(0.8) * np.exp(-t(0.8) / 0.22), 120, 1700), 0.72, 1.0)
save("BeamGoes", room(x, 0.35, **SHAFT), 0.95)

x = np.zeros(int(2.6 * SR))
for at, g in ((0.0, 1.0), (0.11, 0.8), (0.27, 0.45), (0.5, 0.25)):
    put(x, wood(0.5, 58, 0.11, 0.7), at, 1.8 * g)
    put(x, band(noise(0.3) * np.exp(-t(0.3) / 0.07), 80, 1300), at, g)
save("BeamLands", band(room(x, 0.7, rt=4.8, bright=1100, long=5.5), 40, 1700), 0.95)

# past him: the air first, then a corner against the rock
d = 1.5
k = t(d)
swell = np.exp(-((k - 0.55) / 0.16) ** 2)
x = np.zeros(int(2.2 * SR))
put(x, band(noise(d), 90, 900) * swell, 0.0, 2.0)
put(x, band(noise(d), 700, 4200) * np.exp(-((k - 0.52) / 0.09) ** 2), 0.0, 0.7)
put(x, wood(0.4, 120, 0.05, 0.9), 0.64, 1.5)
put(x, band(noise(0.35) * np.exp(-t(0.35) / 0.07), 200, 3800), 0.64, 0.9)
put(x, wood(0.3, 160, 0.04, 0.8), 0.95, 0.6)
save("BeamPast", room(x, 0.3, **SHAFT), 0.98)

x = np.zeros(int(1.5 * SR))
put(x, wood(0.5, 60, 0.10, 0.9), 0.0, 2.4)
put(x, band(noise(0.2) * np.exp(-t(0.2) / 0.03), 80, 1800), 0.0, 1.2)
put(x, np.sin(2 * np.pi * 3100 * t(1.3)) * np.exp(-t(1.3) / 0.45), 0.05, 0.10)
save("Struck", x, 0.98)

x = np.zeros(int(1.4 * SR))
for i in range(4):
    d = R.uniform(0.18, 0.30)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 700, 4600), 0.02 + 0.28 * i, R.uniform(0.5, 0.9))
save("Wipe", room(x, 0.2, **SHAFT), 0.45)

x = np.zeros(int(1.2 * SR))
put(x, ring(0.1, [(2100, 1.0), (3500, 0.6)], 0.012), 0.10, 0.8)
put(x, band(noise(0.35) * np.sin(np.pi * t(0.35) / 0.35), 700, 5200), 0.20, 0.5)
put(x, ring(0.1, [(2500, 1.0), (4100, 0.6)], 0.012), 0.62, 0.9)
put(x, wood(0.1, 240, 0.015, 0.5), 0.86, 0.6)
save("Buckle", room(x, 0.2, **CRYPT), 0.5)
