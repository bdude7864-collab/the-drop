"""THE DROP - the sounds of mission 4.3 "DW-3", all of them made here (no recordings).

    python tools/make_lake43_sounds.py [out_dir]          -> export/audio/lake43/S_TD_Lake43_*.wav, 48 kHz mono, 16 bit

A lake without walls; wind that blows across the top of a pipe 160 m further up; the same pipe when a pump runs in it, and what falls off it then; a lunch box; and a camera on a cable.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, drop, hump, noise, put, ring, room, room_round, save, slow, t

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "lake43")
K.OUT["prefix"] = "S_TD_Lake43_"
LAKE = dict(rt=5.8, bright=1500, long=6.0)
NEAR = dict(rt=1.6, bright=2600, long=1.8)


def swell(sec, up, down):
    n = int(sec * SR)
    k = np.arange(n) / SR
    return np.clip(k / up, 0, 1) * np.clip((sec - k) / down, 0, 1)


def tick(sec, f, decay, hard=1.0):
    k = t(sec)
    return hard * band(noise(sec), f * 0.6, min(f * 1.7, 20000)) * np.exp(-k / decay)


def thud(sec, f, decay, top=900):
    k = t(sec)
    return np.sin(2 * np.pi * f * (1 + 0.25 * np.exp(-k / 0.02)) * k) * np.exp(-k / decay) + 0.4 * band(noise(sec), 60, top) * np.exp(-k / (0.5 * decay))


# ---- what is always there
sec = 18.0
x = 0.5 * band_round(noise(sec), 25, 90) * slow(sec, (3, 5, 7), 0.4) + 0.16 * band_round(noise(sec), 180, 900) * slow(sec, (2, 5, 9), 0.5)
for _ in range(16):
    f = R.uniform(520, 1500)
    around(x, drop(f, R.uniform(0.05, 0.11), R.uniform(1.2, 1.7)), R.uniform(0, sec), R.uniform(0.05, 0.4))
save("Lake", room_round(x, 0.72, **LAKE), 0.22, loop=True)

sec = 16.0                                                          # an organ pipe, stopped by the water: only its high modes can be heard
k = t(sec)
gust = slow(sec, (1, 2, 5), 0.55)
x = np.zeros(int(sec * SR))
for i, f in enumerate((47.5, 71.25, 95.0, 142.5, 190.0)):
    f = round(f * sec) / sec
    x += (0.9, 0.7, 0.55, 0.22, 0.10)[i] * np.sin(2 * np.pi * f * k + 0.9 * i + 0.5 * np.sin(2 * np.pi * (2 + i) * k / sec)) * slow(sec, (2 + i, 5 + i, 7), 0.45)
x = x * gust + 0.55 * band_round(noise(sec), 80, 420) * gust ** 2
save("Pipe", room_round(x, 0.45, **LAKE), 0.36, loop=True)

# ---- the pump runs
sec = 8.0
k = t(sec)
x = 1.0 * np.sin(2 * np.pi * 49 * k) + 0.7 * np.sin(2 * np.pi * 98 * k + 1.1) + 0.45 * np.sin(2 * np.pi * 147 * k + 0.4) + 0.3 * np.sin(2 * np.pi * 196 * k + 2.0)
shake = 0.5 + 0.5 * np.sin(2 * np.pi * 24.5 * k)
x += 0.55 * np.sin(2 * np.pi * 318.0 * k + 2.2 * np.sin(2 * np.pi * 49 * k)) * slow(sec, (3, 5), 0.6) * shake + 0.30 * np.sin(2 * np.pi * 513.0 * k + 1.7 * np.sin(2 * np.pi * 24.5 * k)) * slow(sec, (4, 7), 0.7)
x += 0.6 * band_round(noise(sec), 300, 2600) * shake ** 3 * slow(sec, (5, 9), 0.4)
for _ in range(70):                                                 # brackets
    around(x, ring(0.35, [(R.uniform(900, 2600), 1.0), (R.uniform(2600, 5200), 0.4)], 0.05), R.uniform(0, sec), R.uniform(0.05, 0.4))
save("Sing", room_round(x, 0.30, **LAKE), 0.72, loop=True)

sec = 3.2
x = np.zeros(int(sec * SR))
put(x, thud(0.5, 62, 0.09, 1600), 0.0, 0.5)                          # far up, a switch
put(x, thud(1.6, 38, 0.38, 700), 0.35, 1.3)
put(x, ring(2.6, [(108, 1.0), (212, 0.8), (347, 0.5), (590, 0.35), (980, 0.25), (1630, 0.15)], 0.75), 0.36, 0.55)
for i in range(16): put(x, ring(0.3, [(R.uniform(800, 2400), 1.0)], 0.06), 0.42 + 1.9 * R.random() ** 1.5, R.uniform(0.05, 0.30))
save("PumpOn", room(x, 0.34, **LAKE), 0.92)

sec = 4.6
k = t(sec)
f = 49 * np.exp(-k / 2.2)
x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.exp(-k / 1.5)
put(x, thud(0.9, 54, 0.16, 900), 1.7, 0.9)                           # the valve at its foot shuts
put(x, band(noise(2.4), 120, 900) * swell(2.4, 0.3, 2.0), 1.75, 0.35)      # and the water stands in the pipe again
save("PumpOff", room(x, 0.36, **LAKE), 0.66)

for i in range(3):                                                   # lime comes off steel
    sec = 0.9
    x = np.zeros(int(sec * SR))
    for _ in range(26): put(x, tick(0.05, R.uniform(700, 4200), R.uniform(0.002, 0.012)), 0.02 + 0.34 * R.random() ** 1.7, R.uniform(0.15, 1.0))
    put(x, thud(0.4, R.uniform(120, 190), 0.05, 1500), 0.02, 0.7)
    save("Crack_%d" % (i + 1), room(x, 0.42, **LAKE), 0.62)

for i in range(4):                                                   # and into the water
    sec = 2.0
    big = 0.7 + 0.25 * i
    x = np.zeros(int(sec * SR))
    n = 0.35
    put(x, band(noise(n), 250, 5200 / big) * np.exp(-t(n) / (0.035 * big)), 0.0, 1.0)
    put(x, thud(0.5, 95 / big, 0.07 * big, 700), 0.0, 0.9)
    put(x, drop(170 / big, 0.26 * big, 1.9), 0.055 * big, 1.1)        # the hole shuts behind it
    put(x, drop(290 / big, 0.14, 1.6), 0.16 * big, 0.5)
    for _ in range(int(26 * big)): put(x, drop(R.uniform(500, 2600), R.uniform(0.02, 0.06), 1.4), 0.25 + 0.9 * R.random() ** 1.4, R.uniform(0.03, 0.22))
    save("Plunge_%d" % (i + 1), room(x, 0.36, **LAKE), 0.86)

sec = 2.2                                                            # on his helmet
k = t(sec)
x = np.zeros(int(sec * SR))
put(x, ring(0.4, [(640, 1.0), (1180, 0.8), (1910, 0.5), (3050, 0.3)], 0.045), 0.0, 1.0)
put(x, thud(0.5, 78, 0.08, 1200), 0.0, 1.1)
put(x, band(noise(1.3), 80, 520) * swell(1.3, 0.04, 1.1), 0.12, 0.5)      # and under
x += 0.045 * np.sin(2 * np.pi * 3120 * k) * np.clip((k - 0.1) / 0.1, 0, 1) * np.exp(-k / 0.8)
save("Helmet", room(x, 0.10, **NEAR), 0.90)

# ---- his swimming
for i in range(3):
    sec = 1.1
    x = band(noise(sec), 220, 1700 + 300 * i) * np.sin(np.pi * np.clip(t(sec) / 0.75, 0, 1)) ** 2 * 0.6
    for _ in range(18): put(x, drop(R.uniform(260, 1100), R.uniform(0.03, 0.08), 1.4), 0.15 + 0.75 * R.random(), R.uniform(0.05, 0.35))
    save("Stroke_%d" % (i + 1), room(x, 0.28, **LAKE), 0.36)
for i in range(3):
    sec = 0.9
    x = np.zeros(int(sec * SR))
    for _ in range(7): put(x, drop(R.uniform(210, 620), R.uniform(0.06, 0.13), R.uniform(1.2, 1.7)), 0.5 * R.random(), R.uniform(0.2, 1.0))
    save("Lap_%d" % (i + 1), room(x, 0.22, **LAKE), 0.26)
for i in range(3):
    x = np.zeros(int(0.5 * SR))
    f = (760, 1040, 1390)[i]
    put(x, drop(f, 0.085, 1.5), 0.0, 1.0)
    put(x, drop(f * 1.55, 0.04, 1.5), 0.07, 0.35)
    save("Drip_%d" % (i + 1), room(x, 0.62, **LAKE), 0.40)

# ---- steel, and the lunch box
x = np.zeros(int(2.4 * SR))
put(x, ring(2.2, [(212, 1.0), (540, 0.6), (983, 0.42), (1652, 0.25), (2540, 0.12)], 0.55), 0.0, 0.8)
put(x, thud(0.3, 130, 0.04, 1500), 0.0, 0.7)
save("Clank", room(x, 0.34, **LAKE), 0.52)

x = np.zeros(int(1.0 * SR))
put(x, thud(0.2, 240, 0.025, 2600), 0.02, 0.8)
put(x, ring(0.2, [(610, 1.0), (1270, 0.5)], 0.02), 0.02, 0.5)
for _ in range(8): put(x, drop(R.uniform(300, 900), 0.05, 1.4), 0.1 + 0.5 * R.random(), R.uniform(0.1, 0.4))
put(x, band(noise(0.35), 700, 3200) * swell(0.35, 0.1, 0.2), 0.25, 0.16)
save("BoxTake", room(x, 0.12, **NEAR), 0.40)

x = np.zeros(int(1.9 * SR))
for at, f in ((0.05, 1500), (0.42, 1350), (0.80, 1620), (1.12, 1420)):
    put(x, tick(0.05, f, 0.006), at, 1.0)
    put(x, thud(0.12, 310, 0.014, 3000), at, 0.5)
put(x, band(noise(0.35), 350, 2200) * swell(0.35, 0.05, 0.2), 1.42, 0.20)
save("BoxOpen", room(x, 0.10, **NEAR), 0.42)

save("WheelTick", room(np.concatenate([tick(0.03, 3400, 0.0016), np.zeros(1200)]), 0.05, **NEAR), 0.20)
x = np.zeros(int(0.22 * SR))
put(x, tick(0.03, 1900, 0.003), 0.0, 1.0)
put(x, tick(0.03, 1300, 0.004), 0.085, 0.6)
save("Button", room(x, 0.06, **NEAR), 0.30)
x = np.zeros(int(0.9 * SR))
put(x, tick(0.04, 2600, 0.003), 0.0, 1.0)
put(x, band(noise(0.22), 1800, 7000) * swell(0.22, 0.05, 0.1), 0.10, 0.22)
put(x, tick(0.04, 1500, 0.005), 0.42, 0.7)
save("CardOut", room(x, 0.08, **NEAR), 0.30)
k = t(0.11)
save("Beep", room(np.concatenate([np.sign(np.sin(2 * np.pi * 2730 * k)) * swell(0.11, 0.002, 0.004) * 0.6 + 0.4 * np.sin(2 * np.pi * 2730 * k) * swell(0.11, 0.002, 0.004), np.zeros(4800)]), 0.22, **LAKE), 0.34)

# ---- the camera
sec = 6.0
x = 0.7 * band_round(noise(sec), 1100, 4800) * slow(sec, (7, 11, 17), 0.5) + 0.5 * band_round(noise(sec), 240, 700) * slow(sec, (5, 9), 0.5)
for i in range(5): around(x, ring(0.25, [(1450, 1.0), (2900, 0.5), (4300, 0.3)], 0.04), i * sec / 5, 0.9)
save("Cable", room_round(x, 0.34, **LAKE), 0.32, loop=True)
sec = 2.0
k = t(sec)
x = np.sin(2 * np.pi * 384 * k + 2.4 * np.sin(2 * np.pi * 32 * k)) + 0.5 * np.sin(2 * np.pi * 768 * k + 1.6 * np.sin(2 * np.pi * 64 * k)) + 0.35 * np.sin(2 * np.pi * 1536 * k) * (0.6 + 0.4 * np.sin(2 * np.pi * 32 * k)) + 0.5 * band_round(noise(sec), 900, 5200)
save("Servo", room_round(x, 0.16, **NEAR), 0.24, loop=True)
