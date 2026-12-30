"""THE DROP - the sounds of mission 4.4 "Storm", all of them made here (no recordings).

    python tools/make_storm44_sounds.py [out_dir]          -> export/audio/storm44/S_TD_Storm44_*.wav, 48 kHz mono, 16 bit

A string that hums before it comes, and burns when it runs through a glove; a river that has got into a camp; a telephone; and a bag that is packed. What does not change from 4.2 (breath, heart, the
lake, the deep) is copied from export/audio/sump42 under the new name.
"""
import os
import shutil
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, drop, noise, put, ring, room, room_round, save, slow, t

HERE = os.path.dirname(os.path.abspath(__file__))
K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "storm44")
OLD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "export", "audio", "sump42")
K.OUT["prefix"] = "S_TD_Storm44_"
BANK = dict(rt=1.1, bright=2400, long=1.4)
DEEP = dict(rt=1.5, bright=520, long=1.8)

os.makedirs(K.OUT["dir"], exist_ok=True)
for new, old in [(n, n) for n in ("Lake", "Deep", "Rush", "Heart", "Head", "BreathIn_1", "BreathIn_2", "BreathIn_3", "BreathOut_1", "BreathOut_2", "BreathOut_3")] + [("GoesUnder", "GoIn")]:
    shutil.copyfile(os.path.join(OLD, "S_TD_Sump42_%s.wav" % old), os.path.join(K.OUT["dir"], "S_TD_Storm44_%s.wav" % new))


def swell(sec, up, down):
    n = int(sec * SR)
    k = np.arange(n) / SR
    return np.clip(k / up, 0, 1) * np.clip((sec - k) / down, 0, 1)


def thud(sec, f, decay, top=900):
    k = t(sec)
    return np.sin(2 * np.pi * f * (1 + 0.25 * np.exp(-k / 0.02)) * k) * np.exp(-k / decay) + 0.4 * band(noise(sec), 60, top) * np.exp(-k / (0.5 * decay))


def tick(sec, f, decay):
    return band(noise(sec), f * 0.6, min(f * 1.7, 20000)) * np.exp(-t(sec) / decay)


# ---- the string
sec = 4.0
k = t(sec)
x = sum(a * np.sin(2 * np.pi * f * k + 1.3 * np.sin(2 * np.pi * m * k)) for f, a, m in ((92.0, 1.0, 5.0), (184.5, 0.8, 7.0), (277.0, 0.42, 6.0), (369.5, 0.22, 9.0), (554.0, 0.10, 11.0)))
x = x * (0.72 + 0.28 * np.sin(2 * np.pi * 11 * k)) + 0.18 * band_round(noise(sec), 200, 900)
save("Hum", room_round(x, 0.18, **DEEP), 0.58, loop=True)
sec = 2.0
x = band_round(noise(sec), 500, 3400) * (0.7 + 0.3 * np.sin(2 * np.pi * 46 * t(sec))) + 0.5 * band_round(noise(sec), 120, 420)
save("Burn", room_round(x, 0.10, **DEEP), 0.52, loop=True)
for i in range(3):
    x = np.zeros(int(0.42 * SR))
    put(x, thud(0.16, 170 + 25 * i, 0.03, 1100), 0.0, 0.8)
    put(x, band(noise(0.22), 300, 1500) * swell(0.22, 0.02, 0.18), 0.03, 0.7)
    save("Grab_%d" % (i + 1), room(x, 0.20, **DEEP), 0.42)
sec = 1.9
x = np.zeros(int(sec * SR))
put(x, thud(0.5, 58, 0.14, 800), 0.0, 1.2)
put(x, band(noise(1.7), 70, 1200) * swell(1.7, 0.06, 1.3), 0.0, 0.9)
put(x, bubbles(1.4, 34, 180, 900), 0.08, 0.7)
save("Swept", room(x, 0.22, **DEEP), 0.86)
x = np.zeros(int(0.9 * SR))
put(x, thud(0.35, 74, 0.09, 900), 0.0, 1.1)
put(x, ring(0.7, [(104, 1.0), (208, 0.5), (312, 0.3)], 0.22), 0.01, 0.6)
save("Caught", room(x, 0.20, **DEEP), 0.74)

# ---- the camp
sec = 14.0
x = K.water(sec, (3, 7, 11), 4200, 0.30) + 0.35 * bubbles(sec, 26, 240, 1500)
for _ in range(9): around(x, thud(0.5, R.uniform(90, 160), 0.06, 700), R.uniform(0, sec), R.uniform(0.4, 1.2))      # a stone goes, and a bag knocks against the wall
save("Flood", room_round(x, 0.28, **BANK), 0.52, loop=True)
sec = 3.4
x = np.zeros(int(sec * SR))
put(x, band(noise(1.1), 160, 3200) * swell(1.1, 0.10, 0.8), 0.0, 0.9)
for i in range(3): put(x, band(noise(0.6), 220, 2800) * swell(0.6, 0.05, 0.5), 0.9 + 0.75 * i, 0.55)
put(x, bubbles(3.0, 30, 300, 2200), 0.2, 0.5)
for i in range(5): put(x, sum(tick(0.05, f, 0.01) for f in (900, 1700)), 1.3 + 0.36 * i, 0.35)                      # gravel
save("ComesOut", room(x, 0.22, **BANK), 0.62)
sec = 2.1                                                            # a field telephone: a clapper between two shells
k = t(sec)
x = np.zeros(int(sec * SR))
for i in range(int(1.7 * 24)):
    f = (1890.0, 2240.0)[i % 2]
    put(x, ring(0.35, [(f, 1.0), (f * 2.41, 0.45), (f * 4.1, 0.2)], 0.10), 0.02 + i / 24.0, 0.55)
save("Phone", room(x, 0.30, **BANK), 0.55)
x = np.zeros(int(0.7 * SR))
put(x, thud(0.15, 330, 0.02, 3200), 0.0, 0.8)
put(x, tick(0.05, 2200, 0.004), 0.12, 0.7)
put(x, band(noise(0.4), 500, 2600) * swell(0.4, 0.02, 0.3), 0.18, 0.10)
save("PickUp", room(x, 0.14, **BANK), 0.40)
x = band(noise(0.8), 260, 3600) * swell(0.8, 0.12, 0.4) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t(0.8)))
put(x, thud(0.25, 120, 0.04, 900), 0.46, 1.1)
save("PutIn", room(x, 0.12, **BANK), 0.44)
x = np.zeros(int(0.7 * SR))
put(x, thud(0.25, 140, 0.04, 1400), 0.02, 1.0)
for i in range(7): put(x, tick(0.05, R.uniform(900, 2600), 0.006), 0.03 + 0.25 * R.random(), R.uniform(0.2, 0.6))
save("PutBack", room(x, 0.14, **BANK), 0.44)
sec = 1.6                                                            # water gets into it
x = np.zeros(int(sec * SR))
put(x, tick(0.06, 1500, 0.006), 0.0, 1.0)
put(x, band(noise(0.7), 900, 5200) * np.exp(-t(0.7) / 0.18), 0.01, 0.4)
for i in range(6): put(x, drop(R.uniform(260, 620), 0.08, 1.5), 0.12 + 0.18 * i, R.uniform(0.2, 0.6))
save("LampOut", room(x, 0.26, **BANK), 0.44)
