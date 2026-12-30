"""THE DROP - the sounds of mission 2.7 "The River", all of them made here (no recordings).

    python tools/make_river_sounds.py [out_dir]          -> export/audio/river/S_TD_River_*.wav, 48 kHz mono, 16 bit

A river in a gallery eighty metres long and forty-five high: from its bank, from the roof, from round a corner. A whistle, near and from far away. A pulley on a rope, a spike of
rock that creaks and then does not hold, a loop that is thrown and lies, a man who falls into cold water, and drops in a dry room. What goes on for ever ends where it begins.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, circle, drop, hump, noise, put, ring, room, room_round, save, slow, t, water, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "river")
K.OUT["prefix"] = "S_TD_River_"
HALL = dict(rt=4.8, bright=1900, long=5.0)      # the Roaring Gallery


def blast(sec, near=True):
    """A whistle without a pea: three small chambers, a little out of tune with each other, and the breath in it."""
    k = t(sec)
    push = np.minimum(k / 0.018, 1) * np.minimum((sec - k) / 0.03, 1)
    rise = 1 - 0.018 * np.exp(-k / 0.02)                       # it comes up to its pitch
    x = sum(a * np.sin(2 * np.pi * np.cumsum(f * rise * (1 + 0.0015 * np.sin(2 * np.pi * 5.5 * k + p))) / SR) for f, a, p in ((3140, 1.0, 0.0), (3390, 0.8, 1.0), (3710, 0.7, 2.2)))
    x = np.tanh(1.3 * x) * push
    if near:
        x += 0.16 * band(noise(sec), 2200, 9000) * push
    return x


# ---- goes on
s = 13.0
x = water(s, (2, 5, 9), 6000, 0.22)
low = circle(s, lambda f: hump(f, 62, 0.45))
x += 0.9 * low / np.std(low) * slow(s, (3, 7), 0.4)
hiss = circle(s, lambda f: hump(f, 5200, 0.55))
x += 0.32 * hiss / np.std(hiss) * slow(s, (5, 11, 17), 0.35)
x += 5.0 * bubbles(s, 120, 180, 1500)
save("Near", room_round(x, 0.18, 4.8, 1900, 5.0), 0.8, True)

s = 15.0
x = water(s, (2, 3, 7), 1500, 0.18)
low = circle(s, lambda f: hump(f, 74, 0.5))
x = band_round(x, None, 1100) + 1.3 * low / np.std(low) * slow(s, (2, 5), 0.35)
save("Far", room_round(x, 0.7, 5.5, 900, 6.0), 0.75, True)

s = 15.0
x = band_round(water(s, (2, 5), 700, 0.15), None, 330, 3)
low = circle(s, lambda f: hump(f, 58, 0.4))
save("Corner", x / np.std(x) * 0.6 + low / np.std(low) * 0.8 * slow(s, (3, 4), 0.25), 0.5, True)

s = 12.0
x = np.zeros(int(s * SR))
for at in (1.1, 4.7, 5.05, 8.8):
    around(x, drop(R.uniform(900, 1700), R.uniform(0.04, 0.07)), at, R.uniform(0.4, 1.0))
save("CampDrip", room_round(x, 0.4, 0.9, 4200, 1.2), 0.45, True)

s = 2.4
x = np.zeros(int(s * SR))
whirr = circle(s, lambda f: hump(f, 1350, 0.35) + 0.6 * hump(f, 480, 0.3))
x += 0.5 * whirr / np.std(whirr)
for i in range(29):                                              # the lay of the sheath under the wheel
    around(x, ring(0.05, [(1900, 1.0), (3300, 0.5)], 0.008), i * s / 29 + R.uniform(-0.004, 0.004), R.uniform(0.6, 1.5))
save("Pulley", x, 0.55, True)

# ---- once
save("Whistle", room(blast(0.42), 0.30, **HALL), 0.85)
far = band(blast(0.42, False), 2600, 3900)
save("WhistleFar", room(far, 0.86, 5.2, 3600, 5.4), 0.6)

x = np.zeros(int(1.1 * SR))
for i in range(26):                                              # rock that begins to part: grains first, then groups of them
    put(x, ring(0.05, [(R.uniform(700, 2600), 1.0), (R.uniform(2700, 5200), 0.5)], 0.006), 0.05 + 0.95 * R.random() ** 0.7, R.uniform(0.2, 1.0))
put(x, band(noise(0.8), 90, 420) * np.sin(np.pi * t(0.8) / 0.8) ** 2, 0.15, 0.5)
save("Creak", room(x, 0.2, **HALL), 0.7)

x = np.zeros(int(2.6 * SR))
put(x, band(noise(0.25) * np.exp(-t(0.25) / 0.02), 200, 9000), 0.0, 2.6)
put(x, ring(0.6, [(105, 1.0), (240, 0.8), (610, 0.6), (1450, 0.4)], 0.07), 0.0, 1.8)
twang = t(0.7)
put(x, np.sin(2 * np.pi * np.cumsum(190 * np.exp(-twang / 0.25) + 45) / SR) * np.exp(-twang / 0.16), 0.03, 1.1)      # the line lets go
for i in range(34):
    put(x, ring(0.08, [(R.uniform(500, 2200), 1.0), (R.uniform(2300, 4600), 0.5)], 0.01), 0.12 + 1.6 * R.random() ** 1.8, R.uniform(0.15, 0.8))
save("Break", room(x, 0.32, **HALL), 0.95)

k = t(0.75)
x = band(noise(0.75), 350, 2600) * np.sin(np.pi * np.minimum(k / 0.75, 1)) ** 2 * (1 + 0.6 * np.sin(2 * np.pi * (5 * k + 4 * k * k)))
save("Throw", room(x, 0.1, **HALL), 0.5)

x = np.zeros(int(0.7 * SR))
put(x, wood(0.3, 210, 0.04, 0.8), 0.0, 0.9)
put(x, band(noise(0.3) * np.exp(-t(0.3) / 0.05), 500, 5000), 0.01, 0.7)
put(x, ring(0.3, [(2900, 1.0), (4700, 0.6), (7100, 0.3)], 0.05), 0.05, 0.35)                                       # the krab on the rock
save("Catch", room(x, 0.25, **HALL), 0.7)

x = np.zeros(int(2.4 * SR))
put(x, band(noise(0.5) * np.exp(-t(0.5) / 0.09), 70, 5200), 0.0, 2.2)
put(x, band(noise(1.6) * np.exp(-t(1.6) / 0.42) * np.minimum(t(1.6) / 0.05, 1), 600, 8000), 0.06, 0.9)
for i in range(70):
    put(x, drop(np.exp(R.uniform(np.log(160), np.log(1400))), R.uniform(0.02, 0.07)), 0.08 + 1.6 * R.random() ** 1.6, R.uniform(0.1, 0.5))
save("Splash", room(x, 0.25, **HALL), 0.9)

x = np.zeros(int(0.8 * SR))
put(x, band(noise(0.35) * np.sin(np.pi * t(0.35) / 0.35) ** 1.5, 500, 4200), 0.0, 0.8)
put(x, wood(0.2, 120, 0.03, 0.5), 0.05, 0.8)
for i in range(7):
    put(x, ring(0.05, [(R.uniform(900, 2600), 1.0)], 0.008), 0.2 + 0.5 * R.random(), R.uniform(0.1, 0.35))
save("Push", room(x, 0.25, **HALL), 0.6)

x = np.zeros(int(0.9 * SR))
for at in (0.02, 0.30, 0.52):
    put(x, band(noise(0.22) * np.sin(np.pi * t(0.22) / 0.22), 300, 3600), at, 0.7)
    put(x, ring(0.12, [(2600, 1.0), (4100, 0.5)], 0.02), at + 0.17, 0.25)
save("Stroke", room(x, 0.16, **HALL), 0.55)
