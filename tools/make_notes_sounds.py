"""THE DROP - the sounds of mission 2.8 "Lena's Notes", all of them made here (no recordings).

    python tools/make_notes_sounds.py [out_dir]          -> export/audio/notes/S_TD_Notes_*.wav, 48 kHz mono, 16 bit

A river that falls eleven metres into a round pool; krabs, a boot that slips, a dry bag and stiff wet pages; ninety metres of rope and a bag that come down a shaft, and what they
sound like when they are there; a radio that is taken away from somebody; hands that search a helmet; floodlights that are switched off; a town at night.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, circle, drop, hump, noise, put, ring, room, room_round, save, slow, t, water, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "notes")
K.OUT["prefix"] = "S_TD_Notes_"
POOL = dict(rt=3.2, bright=2400, long=3.4)
STREET = dict(rt=1.5, bright=3000, long=1.8)

# ---- goes on
s = 13.0
low = circle(s, lambda f: hump(f, 55, 0.5))
mid = circle(s, lambda f: hump(f, 620, 0.8))
x = 0.9 * low / np.std(low) * slow(s, (3, 8), 0.3) + 0.8 * mid / np.std(mid) * slow(s, (5, 13), 0.15) + 0.45 * band_round(water(s, (3, 7), 7000, 0.2), 900, None)
save("Fall", room_round(x, 0.25, 3.2, 2400, 3.4), 0.8, True)

s = 11.0
low = circle(s, lambda f: hump(f, 88, 0.4))
x = 0.8 * low / np.std(low) * slow(s, (4, 9), 0.55) + 6.0 * bubbles(s, 260, 90, 900) + 0.3 * band_round(water(s, (3, 11), 2600, 0.5), 200, 2200)
save("Boil", room_round(x, 0.3, 3.2, 1800, 3.4), 0.7, True)

s = 3.0
air = circle(s, lambda f: hump(f, 900, 0.22) + 0.7 * hump(f, 1650, 0.16))
flap = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 27 * t(s))) * np.abs(np.sin(2 * np.pi * 27 * t(s))) ** 0.4
x = air / np.std(air) * flap
save("Falling", x, 0.7, True)

s = 16.0
town = circle(s, lambda f: hump(f, 105, 0.6))
hiss = circle(s, lambda f: hump(f, 2600, 0.7))
hum = 0.10 * np.sin(2 * np.pi * 100 * t(s)) + 0.05 * np.sin(2 * np.pi * 300 * t(s))
x = 0.7 * town / np.std(town) * slow(s, (2, 5), 0.3) + 0.10 * hiss / np.std(hiss) * slow(s, (3, 4), 0.5) + hum
save("Night", x, 0.35, True)

# ---- once
x = np.zeros(int(0.5 * SR))
put(x, ring(0.35, [(2850, 1.0), (4420, 0.7), (6900, 0.45), (9300, 0.2)], 0.045), 0.0, 0.9)
put(x, ring(0.2, [(3300, 1.0), (5200, 0.5)], 0.02), 0.06, 0.7)
put(x, band(noise(0.05) * np.exp(-t(0.05) / 0.006), 1500, 9000), 0.0, 0.5)
save("Krab", room(x, 0.2, **POOL), 0.7)

x = np.zeros(int(1.3 * SR))
put(x, band(noise(0.28) * np.sin(np.pi * t(0.28) / 0.28) ** 0.7, 600, 5200), 0.0, 1.1)
put(x, wood(0.3, 95, 0.05, 0.6), 0.26, 1.2)
put(x, ring(0.3, [(2700, 1.0), (4300, 0.6)], 0.04), 0.30, 0.5)
for i in range(16):
    put(x, ring(0.05, [(R.uniform(800, 3000), 1.0)], 0.008), 0.05 + 0.9 * R.random(), R.uniform(0.1, 0.4))
save("Slip", room(x, 0.25, **POOL), 0.85)

x = np.zeros(int(1.4 * SR))
for i in range(9):
    d = R.uniform(0.05, 0.16)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 900, R.uniform(4200, 7800)), 0.02 + 1.1 * R.random(), R.uniform(0.3, 1.0))
put(x, ring(0.05, [(1900, 1.0), (3600, 0.6)], 0.006), 0.35, 0.8)
save("Bag", x, 0.55)

x = np.zeros(int(0.7 * SR))
k = t(0.42)
put(x, band(noise(0.42) * np.sin(np.pi * k / 0.42) ** 1.3 * (1 + 0.8 * np.sin(2 * np.pi * (14 * k + 20 * k * k))), 1200, 8500), 0.0, 0.8)
put(x, band(noise(0.06) * np.exp(-t(0.06) / 0.012), 300, 4000), 0.40, 0.9)
save("Page", x, 0.45)

x = np.zeros(int(3.4 * SR))
put(x, band(noise(0.5) * np.exp(-t(0.5) / 0.07), 40, 2600), 0.0, 3.2)
put(x, wood(0.6, 62, 0.10, 0.7), 0.0, 3.0)
for i in range(26):                                             # what was in the bag, and the last of the rope
    put(x, ring(0.25, [(R.uniform(700, 2400), 1.0), (R.uniform(2500, 5200), 0.6)], R.uniform(0.01, 0.05)), 0.03 + 1.5 * R.random() ** 1.8, R.uniform(0.15, 0.7))
for i in range(40):
    d = R.uniform(0.03, 0.09)
    put(x, band(noise(d) * np.exp(-t(d) / 0.02), 150, 2200), 0.05 + 2.2 * R.random() ** 1.5, R.uniform(0.1, 0.6))
save("Land", room(x, 0.28, **STREET), 0.97)

x = np.zeros(int(1.6 * SR))
put(x, band(noise(0.7) * (0.4 + 0.6 * (R.random(int(0.7 * SR)) > 0.3)), 500, 3200), 0.0, 0.6)
put(x, wood(0.1, 300, 0.02, 0.5), 0.70, 1.0)
put(x, ring(0.08, [(1200, 1.0)], 0.01), 0.74, 0.6)
save("Dead", band(x, 300, 3400), 0.6)

x = np.zeros(int(3.0 * SR))
for i in range(22):
    d = R.uniform(0.08, 0.26)
    put(x, band(noise(d) * np.sin(np.pi * t(d) / d), 250, R.uniform(1800, 5200)), 2.6 * R.random(), R.uniform(0.2, 0.8))
for at in (0.4, 1.2, 1.35, 2.3):
    put(x, ring(0.12, [(R.uniform(1800, 2600), 1.0), (R.uniform(3000, 5200), 0.5)], 0.02), at, 0.5)
save("Search", x, 0.5)

x = np.zeros(int(1.6 * SR))
put(x, wood(0.3, 130, 0.03, 0.8), 0.0, 1.6)
put(x, ring(0.5, [(310, 1.0), (740, 0.6), (1650, 0.4)], 0.09), 0.0, 0.8)
k = t(1.0)
put(x, np.sin(2 * np.pi * np.cumsum(100 * np.exp(-k / 1.4)) / SR) * np.exp(-k / 0.30), 0.02, 0.35)      # the ballast runs down
save("Clunk", room(x, 0.35, rt=1.9, bright=2200, long=2.0), 0.8)
