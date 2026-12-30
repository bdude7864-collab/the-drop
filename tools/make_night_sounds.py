"""THE DROP - the sounds of mission 3.2 "Night Work", all of them made here (no recordings).

    python tools/make_night_sounds.py [out_dir]          -> export/audio/night/S_TD_Night_*.wav, 48 kHz mono, 16 bit

Black tape off its roll; a drill far away in the rock, coming through a roof, and in the air; grey water that falls out of a hole, and somebody's radio through the same hole; two drill
rigs a hundred metres up; rain; six propellers; a loudspeaker; a stone that goes over an edge.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, circle, hump, noise, put, ring, room, room_round, save, slow, t, water, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "night")
K.OUT["prefix"] = "S_TD_Night_"
LEVEL = dict(rt=1.6, bright=2400, long=1.9)
HOLE = dict(rt=4.6, bright=1500, long=5.0)


def closes(f, s):
    return round(f * s) / s


# ---- goes on
s = 6.0
k = t(s)
turn = sum(a * np.sin(2 * np.pi * closes(f, s) * k + p) for f, a, p in ((2.33, 0.9, 0.0), (23.3, 0.7, 1.0), (46.7, 1.0, 0.3), (93.3, 0.55, 2.0), (140.0, 0.3, 0.7)))
grind = circle(s, lambda f: hump(f, 190, 0.5) + 0.35 * hump(f, 640, 0.35))
beat = 0.55 + 0.45 * np.sin(2 * np.pi * closes(4.67, s) * k) ** 3
x = 0.55 * turn + 1.0 * grind / np.std(grind) * beat
save("InRock", band_round(room_round(x, 0.35, 1.8, 900, 2.0), 30, 900), 0.8, True)

s = 5.0
k = t(s)
metal = circle(s, lambda f: hump(f, 520, 0.12) + 0.8 * hump(f, 1240, 0.08) + 0.6 * hump(f, 2300, 0.07) + 0.4 * hump(f, 3900, 0.08))
low = circle(s, lambda f: hump(f, 85, 0.4))
beat = 0.45 + 0.55 * np.abs(np.sin(2 * np.pi * closes(4.6, s) * k)) ** 2
x = 0.8 * metal / np.std(metal) * beat + 0.9 * low / np.std(low) + 0.5 * band_round(noise(s), 700, 7000) * beat * 3.0
save("InAir", room_round(x, 0.3, **LEVEL), 0.95, True)

s = 7.0
x = 0.8 * band_round(water(s, (3, 7), 5200, 0.3), 250, None) + 5.0 * bubbles(s, 180, 160, 1500) + 0.4 * circle(s, lambda f: hump(f, 300, 0.7)) * 40
save("Slurry", room_round(x, 0.25, **LEVEL), 0.7, True)

# a slow song on a small radio beside a drill rig, through a hundred metres of pipe. The tune is ours.
bpm, bars = 72.0, 8
one = 60.0 / bpm
s = bars * 4 * one
x = np.zeros(int(round(s * SR)))


def note(m, at, long, loud, soft=False):
    f = 440.0 * 2 ** ((m - 69) / 12.0)
    k = t(long)
    env = np.minimum(k / (0.05 if soft else 0.008), 1.0) * np.exp(-k / (long * (0.9 if soft else 0.45)))
    y = np.sin(2 * np.pi * f * k + 0.35 * np.sin(2 * np.pi * 5.2 * k) * (soft * np.minimum(k / 0.4, 1.0))) + 0.32 * np.sin(4 * np.pi * f * k) + 0.12 * np.sin(6 * np.pi * f * k)
    around(x, y * env, at % s, loud)


chords = ((48, 55, 64, 71), (45, 57, 60, 67), (41, 53, 60, 69), (43, 55, 59, 65), (48, 55, 64, 67), (52, 59, 62, 67), (41, 57, 60, 65), (43, 55, 62, 65))
tune = ((0, 1.5, 76), (1.5, 0.5, 74), (2, 2, 72), (4, 1, 72), (5, 1, 74), (6, 1.5, 76), (7.5, 0.5, 72), (8, 3, 69), (11, 1, 72), (12, 3.4, 71), (16, 1.5, 76), (17.5, 0.5, 79), (18, 2, 79), (20, 1, 78), (21, 1, 76), (22, 2, 74),
        (24, 1.5, 72), (25.5, 0.5, 74), (26, 1.8, 77), (28, 1, 76), (29, 1, 74), (30, 1.8, 71))
for i, c in enumerate(chords):
    for j, m in enumerate(c):
        for b in (0.0, 2.0):
            note(m, (4 * i + b + 0.03 * j) * one, 2.0 * one, 0.35 if j else 0.5)
    for b in range(4):
        around(x, band(noise(0.05) * np.exp(-t(0.05) / 0.012), 3000, 9000), (4 * i + b) * one, 0.10)
for at, long, m in tune:
    note(m, at * one, long * one * 1.05, 0.85, True)
x = band_round(np.tanh(1.6 * x / np.max(np.abs(x))), 330, 2900) + 0.004 * noise(len(x) / SR)[:len(x)]
pipe = room_round(x, 0.6, 2.4, 1700, 2.8) + 0.5 * band_round(x, 480, 620) + 0.4 * band_round(x, 1050, 1250)
save("Radio", pipe, 0.45, True)

s = 9.0
k = t(s)
diesel = sum(a * np.sin(2 * np.pi * closes(f, s) * k + p) for f, a, p in ((27.0, 1.0, 0.0), (54.0, 0.9, 1.3), (81.0, 0.5, 0.2), (108.0, 0.5, 2.2), (162.0, 0.25, 0.9)))
blows = circle(s, lambda f: hump(f, 620, 0.35))
beat = np.clip(np.sin(2 * np.pi * closes(9.0, s) * k), 0, 1) ** 4
clank = np.zeros(len(k))
for i in range(int(s * 9)):
    around(clank, ring(0.12, [(R.uniform(780, 860), 1.0), (R.uniform(1900, 2200), 0.5)], 0.02), i / 9.0, R.uniform(0.6, 1.0))
x = 0.5 * diesel + 0.5 * blows / np.std(blows) * (0.25 + beat) + 0.7 * clank
save("Rig", band_round(room_round(x, 0.55, 4.6, 1300, 5.0), 25, 1900), 0.85, True)

s = 11.0
x = 0.9 * circle(s, lambda f: hump(f, 2600, 0.8)) * 30 * slow(s, (3, 7), 0.2) + 3.0 * bubbles(s, 420, 900, 4200, 0.5, (0.003, 0.012))
save("Rain", x, 0.35, True)

s = 6.0
k = t(s)
x = np.zeros(len(k))
for i, f in enumerate((186.0, 189.5, 192.0, 184.5, 194.5, 188.0)):
    f = closes(f, s)
    for h, a in enumerate((1.0, 0.7, 0.45, 0.35, 0.2, 0.15, 0.08), 1):
        x += a * np.sin(2 * np.pi * closes(f * h, s) * k + 0.9 * i * h)
air = circle(s, lambda f: hump(f, 1500, 0.6))
x = x / np.std(x) * slow(s, (4, 9), 0.15) + 0.45 * air / np.std(air)
save("Hum", x, 0.6, True)

# ---- once
x = np.zeros(int(1.7 * SR))
n = noise(0.85)
stick = np.clip(band(noise(0.85), None, 60), 0, None)
put(x, band(n, 900, 7000) * (0.25 + stick / np.max(stick)) * np.sin(np.pi * t(0.85) / 0.85) ** 0.4, 0.0, 1.0)
put(x, band(noise(0.10) * np.exp(-t(0.10) / 0.016), 700, 9000), 0.95, 1.3)                    # torn off
put(x, band(noise(0.35) * np.sin(np.pi * t(0.35) / 0.35), 300, 2400), 1.15, 0.5)               # rubbed down
save("Tape", room(x, 0.12, **LEVEL), 0.6)

x = np.zeros(int(1.6 * SR))
for i in range(4):
    d = R.uniform(0.14, 0.26)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 150, 1500), 0.05 + 0.32 * i, 1.0)
put(x, bubbles(1.4, 40, 180, 700), 0.0, 6.0)
save("Mud", room(x, 0.15, **LEVEL), 0.6)

x = np.zeros(int(3.4 * SR))
put(x, wood(0.6, 70, 0.10, 0.9), 0.0, 2.2)
put(x, band(noise(1.4) * np.exp(-t(1.4) / 0.35), 90, 4200), 0.0, 1.6)
for i in range(70):
    put(x, ring(0.06, [(R.uniform(400, 3200), 1.0)], R.uniform(0.004, 0.016)), 0.05 + 2.4 * R.random() ** 1.7, R.uniform(0.2, 0.9))
put(x, band(noise(2.2) * np.sin(np.pi * t(2.2) / 2.2) ** 0.5, 400, 5200), 0.5, 0.5)
save("Through", room(x, 0.35, **LEVEL), 0.98)

x = np.zeros(int(0.9 * SR))
k = t(0.5)
put(x, sum(np.sin(2 * np.pi * np.cumsum(f * (1.0 - 0.10 * np.minimum(k / 0.4, 1.0))) / SR) for f in (190.0, 382.0, 575.0)) * np.exp(-k / 0.25), 0.0, 0.5)
put(x, ring(0.12, [(2900, 1.0)], 0.02), 0.42, 0.5)
put(x, ring(0.12, [(2900, 1.0)], 0.02), 0.58, 0.5)
save("EyeStops", x, 0.5)

x = np.zeros(int(3.0 * SR))
k = t(2.6)
put(x, (np.sin(2 * np.pi * 61 * k) + 0.6 * np.sin(2 * np.pi * 92.4 * k) + 0.4 * np.sin(2 * np.pi * 123 * k)) * np.minimum(k / 0.03, 1) * np.exp(-k / 0.9), 0.0, 1.0)
put(x, band(noise(0.25) * np.exp(-t(0.25) / 0.05), 60, 900), 0.0, 1.2)
save("Seen", x, 0.8)

x = np.zeros(int(1.1 * SR))
for at, g in ((0.0, 1.0), (0.12, 0.6), (0.21, 0.4), (0.27, 0.25)):
    put(x, ring(0.07, [(R.uniform(900, 1400), 1.0), (R.uniform(2200, 3000), 0.5)], 0.010), at, g)
put(x, band(noise(0.30) * np.exp(-t(0.30) / 0.09), 400, 3600), 0.02, 0.5)
save("Kick", room(x, 0.3, **HOLE), 0.6)

x = np.zeros(int(1.6 * SR))
put(x, band(noise(0.5) * np.exp(-t(0.5) / 0.10), 150, 2600), 0.0, 1.0)
put(x, bubbles(0.9, 30, 120, 600), 0.05, 5.0)
save("Splash", band(room(x, 0.7, **HOLE), 80, 1900), 0.55)

x = np.zeros(int(1.4 * SR))
put(x, ring(0.05, [(1200, 1.0)], 0.008), 0.0, 0.8)
k = t(0.8)
put(x, np.sin(2 * np.pi * 2350 * k) * np.exp(-((k - 0.30) / 0.14) ** 2), 0.05, 0.5)              # it whistles once before anybody speaks
put(x, band(noise(0.9), 400, 3200) * 0.10, 0.1, 1.0)
save("Speaker", band(room(x, 0.6, **HOLE), 300, 3400), 0.5)

x = np.zeros(int(2.6 * SR))
for i in range(9):
    d = R.uniform(0.10, 0.22)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 300, 2600), 0.24 * i, R.uniform(0.3, 0.8))
put(x, wood(0.2, 180, 0.03, 0.5), 2.1, 1.0)
save("RopeDown", room(x, 0.4, **HOLE), 0.55)
