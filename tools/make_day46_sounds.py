"""THE DROP - the sounds of mission 4.6 "Daylight", all of them made here (no recordings).

    python tools/make_day46_sounds.py [out_dir]          -> export/audio/day46/S_TD_Day46_*.wav, 48 kHz mono, 16 bit

A table in a cellar, a pen, somebody who goes up the stairs; a morning in March; and a hole at night.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, around, band, band_round, drop, noise, put, ring, room, room_round, save, t, wood

HERE = os.path.dirname(os.path.abspath(__file__))
K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "day46")
K.OUT["prefix"] = "S_TD_Day46_"
os.makedirs(K.OUT["dir"], exist_ok=True)
CELLAR = dict(rt=0.9, bright=2300, long=1.2)
AIR = dict(rt=0.6, bright=3200, long=0.8)
HOLE = dict(rt=4.0, bright=1500, long=5.0)
U = K.R.uniform


def swell(sec, up, down):
    n = int(sec * SR)
    k = np.arange(n) / SR
    return np.clip(k / up, 0, 1) * np.clip((sec - k) / down, 0, 1)


def thud(sec, f, decay, top=900):
    k = t(sec)
    return np.sin(2 * np.pi * f * (1 + 0.25 * np.exp(-k / 0.02)) * k) * np.exp(-k / decay) + 0.4 * band(noise(sec), 60, top) * np.exp(-k / (0.5 * decay))


def tick(sec, f, decay):
    return band(noise(sec), f * 0.6, min(f * 1.7, 20000)) * np.exp(-t(sec) / decay)


x = np.zeros(int(0.7 * SR))
put(x, band(noise(0.40), 1400, 8200) * swell(0.40, 0.10, 0.22) * (0.6 + 0.4 * np.sin(2 * np.pi * 21 * t(0.40))), 0.0, 0.7)
put(x, thud(0.12, 190, 0.02, 1500), 0.30, 0.5)
put(x, tick(0.05, 2600, 0.008), 0.31, 0.5)
save("PaperDown", room(x, 0.12, **CELLAR), 0.34)
x = np.zeros(int(0.8 * SR))
put(x, thud(0.2, 165, 0.035, 1900), 0.0, 1.0)
put(x, ring(0.25, ((1180, 1.0), (2050, 0.6), (3300, 0.3)), 0.022), 0.0, 0.7)
put(x, tick(0.05, 2100, 0.009), 0.085, 0.45)
put(x, band(noise(0.18), 500, 3000) * swell(0.18, 0.01, 0.15), 0.11, 0.25)
save("StoneDown", room(x, 0.16, **CELLAR), 0.52)
x = np.zeros(int(1.2 * SR))
put(x, wood(0.3, 210, 0.03), 0.0, 0.7)
put(x, tick(0.06, 1500, 0.014), 0.0, 0.9)
for i, at in enumerate((0.42, 0.55)):                                # two of the four clips
    put(x, tick(0.05, 3400 - 300 * i, 0.007), at, 1.0)
    put(x, ring(0.12, ((1900 + 120 * i, 1.0), (2900, 0.4)), 0.014), at, 0.5)
put(x, band(noise(0.25), 700, 3800) * swell(0.25, 0.04, 0.15), 0.70, 0.35)
save("BoxDown", room(x, 0.14, **CELLAR), 0.46)
x = np.zeros(int(0.6 * SR))
for at in (0.0, 0.17):
    put(x, wood(0.2, 620, 0.014, 0.8), at, 0.9)
    put(x, tick(0.03, 3600, 0.004), at, 0.8)
save("PenTaps", room(x, 0.14, **CELLAR), 0.32)
sec = 1.9
x = np.zeros(int(sec * SR))
at = 0.02
while at < sec - 0.2:                                                # words, and the gaps between them
    n = U(0.05, 0.13)
    put(x, band(noise(n), 2300 * U(0.8, 1.2), 7200) * swell(n, 0.01, 0.6 * n), at, U(0.4, 0.9))
    at += n + (U(0.10, 0.22) if U(0, 1) < 0.22 else U(0.0, 0.03))
save("Writes", room(x, 0.10, **CELLAR), 0.14)
x = np.zeros(int(1.4 * SR))
sec = 0.7
k = t(sec)
put(x, band(noise(sec), 220, 1600) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (31 + 18 * k) * k))) * swell(sec, 0.05, 0.3), 0.0, 0.9)
put(x, wood(0.3, 140, 0.05), 0.72, 0.8)
put(x, band(noise(0.4), 400, 3000) * swell(0.4, 0.08, 0.2), 0.9, 0.3)
save("Chair", room(x, 0.20, **CELLAR), 0.50)
x = np.zeros(int(6.2 * SR))
at = 0.2
for i in range(11):                                                  # good shoes on old stone, up and away, and at the top a head
    a = 0.95 * 0.86 ** i
    put(x, thud(0.2, 118 + 5 * (i % 2), 0.035, 1500), at, a)
    put(x, tick(0.05, 2300, 0.010), at + 0.012, 0.6 * a)
    put(x, band(noise(0.12), 900, 4800) * swell(0.12, 0.02, 0.08), at + 0.05, 0.20 * a)
    at += U(0.40, 0.47)
put(x, thud(0.3, 86, 0.05, 700), at + 0.05, 0.40)
save("StairsUp", room(x, 0.34, rt=1.5, bright=1900, long=1.9), 0.46)
x = np.zeros(int(0.6 * SR))
put(x, band(noise(0.22), 600, 3400) * swell(0.22, 0.03, 0.15), 0.0, 0.7)
put(x, ring(0.3, ((980, 1.0), (1710, 0.4)), 0.05), 0.14, 0.35)
save("Hand", room(x, 0.10, **AIR), 0.26)
sec = 9.0
x = 0.5 * band_round(noise(sec), 60, 260) * K.slow(sec, (2, 5), 0.4) + 0.10 * band_round(noise(sec), 260, 1400)
for i in range(3):
    around(x, room(drop(U(600, 1100), 0.05), 0.6, **CELLAR), U(0, sec), 0.20)
for i in range(7):                                                   # somebody shifts from one foot to the other
    around(x, band(noise(0.4), 300, 2600) * swell(0.4, 0.1, 0.25), U(0, sec), 0.10)
save("Cellar", room_round(x, 0.25, **CELLAR), 0.17, loop=True)
sec = 16.0
x = 0.5 * band_round(noise(sec), 70, 380) * K.slow(sec, (2, 3, 7), 0.5) + 0.25 * band_round(noise(sec), 380, 2100) * K.slow(sec, (3, 5), 0.6)


def bird(base, notes, long_, bend, gap):
    out = np.zeros(int((notes * (long_ + gap) + 0.1) * SR))
    for j in range(notes):
        kk = t(long_)
        g = base * (1 + bend * np.sin(np.pi * kk / long_ * U(0.8, 2.6) + j))
        put(out, np.sin(2 * np.pi * np.cumsum(g) / SR) * np.sin(np.pi * kk / long_) ** 2, j * (long_ + gap), U(0.6, 1.0))
    return out


for i in range(7):                                                   # a blackbird close by, two others that answer him, sparrows in the hoarding
    around(x, bird(U(1900, 2700), int(U(4, 8)), U(0.10, 0.19), 0.17, 0.05), U(0, sec), 0.12)
for i in range(6):
    around(x, bird(U(3100, 3800), 2, 0.13, 0.05, 0.10), U(0, sec), 0.045)
for i in range(26):
    around(x, bird(U(3900, 5200), int(U(1, 4)), 0.045, 0.22, 0.09), U(0, sec), U(0.01, 0.045))
for i in range(2):                                                   # a van goes by, streets away
    s = 4.0
    around(x, band(noise(s), 60, 420) * np.sin(np.pi * t(s) / s) ** 2, U(0, sec), 0.9)
save("Spring", room_round(x, 0.18, rt=1.4, bright=3600, long=1.8), 0.36, loop=True)
sec = 10.0
x = 0.12 * band_round(noise(sec), 200, 900) * K.slow(sec, (2, 5), 0.5)
for i in range(20):
    around(x, band(noise(0.3), 500, 3800) * swell(0.3, 0.08, 0.2), U(0, sec), 0.22)
for i in range(3):                                                   # cups
    around(x, ring(0.3, ((U(2100, 2700), 1.0), (4300, 0.4)), 0.05), U(0, sec), 0.22)
save("People", room_round(x, 0.10, **AIR), 0.24, loop=True)
sec = 14.0
x = 0.9 * band_round(noise(sec), 30, 130) * K.slow(sec, (1, 3, 4), 0.6) + 0.22 * band_round(noise(sec), 130, 620) * K.slow(sec, (2, 5), 0.5)
for i in range(5):                                                   # it drips, a very long way down
    around(x, room(drop(U(480, 900), 0.06), 0.9, **HOLE), U(0, sec), U(0.05, 0.14))
save("Hole", room_round(x, 0.45, **HOLE), 0.40, loop=True)
print("%d sounds in %s" % (len([f for f in os.listdir(K.OUT["dir"]) if f.endswith(".wav")]), K.OUT["dir"]))
