"""THE DROP - the sounds of mission 3.3 "Finding Lena", all of them made here (no recordings).

    python tools/make_cabin_sounds.py [out_dir]          -> export/audio/cabin/S_TD_Cabin_*.wav, 48 kHz mono, 16 bit

The only level by daylight: a river that hardly moves, reeds with frost on them, a robin that sings in January, a wood pigeon, crows a long way off; a channel with shallow quick water, once
with one pump and once with two; a stove; and what he uses: a door, a stopwatch, a cork float that falls into the water, chalk on slate. What goes on for ever ends where it begins.
"""
import os
import sys

import numpy as np

import td_sound_kit as K
from td_sound_kit import SR, R, around, band, band_round, bubbles, circle, drop, hump, noise, put, ring, room, room_round, save, slow, t, water, wood

K.OUT["dir"] = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "audio", "cabin")
K.OUT["prefix"] = "S_TD_Cabin_"
OPEN = dict(rt=0.9, bright=3200, long=1.2)       # out of doors, with a wood on the other bank


def glide(freqs, sec, tremble=0.0, rate=0.0, over=0.10):
    """One bird's note: through these pitches, soft at both ends, a little of the octave over it."""
    k = t(sec)
    f = np.interp(np.linspace(0, len(freqs) - 1, len(k)), np.arange(len(freqs)), freqs)
    f = f * (1 + tremble * np.sin(2 * np.pi * rate * k))
    p = 2 * np.pi * np.cumsum(f) / SR
    e = np.sin(np.pi * np.clip(k / sec, 0, 1)) ** 0.7
    return (np.sin(p) + over * np.sin(2 * p + 0.6)) * e


def robin():
    """A phrase: a few thin high notes, a trill, and something that falls over itself."""
    sec = R.uniform(1.8, 2.8)
    x, at = np.zeros(int((sec + 0.4) * SR)), 0.0
    while at < sec:
        kind = R.integers(0, 4)
        if kind == 0:
            n = glide(R.uniform(5200, 7600) * np.array([1.0, 0.97, 1.02]), R.uniform(0.10, 0.22))
        elif kind == 1:
            n = glide(R.uniform(3400, 5200) * np.array([1.25, 0.9, 1.05]), R.uniform(0.07, 0.14), over=0.2)
        elif kind == 2:
            n = glide(R.uniform(4200, 6400) * np.array([1.0, 1.04]), R.uniform(0.16, 0.34), 0.07, R.uniform(26, 44))
        else:
            n = np.concatenate([glide(f * np.array([1.12, 0.92]), 0.045, over=0.15) for f in np.linspace(R.uniform(5200, 6400), R.uniform(3000, 3900), R.integers(4, 8))])
        put(x, n, at, R.uniform(0.35, 1.0))
        at += len(n) / SR + R.uniform(0.015, 0.09)
    return x


def pigeon():
    """Coo COO coo, coo-coo."""
    x, at = np.zeros(int(3.0 * SR)), 0.0
    for sec, f, loud, gap in ((0.26, 470, 0.7, 0.07), (0.62, 520, 1.0, 0.10), (0.42, 480, 0.8, 0.22), (0.24, 500, 0.7, 0.05), (0.34, 470, 0.7, 0.0)):
        k = t(sec)
        e = np.minimum(k / 0.05, 1) * np.minimum((sec - k) / 0.09, 1)
        p = 2 * np.pi * np.cumsum(f * (1 + 0.03 * np.sin(np.pi * k / sec))) / SR
        put(x, (np.sin(p) + 0.12 * np.sin(2 * p) + 0.05 * band(noise(sec), 350, 900)) * e, at, loud)
        at += sec + gap
    return x


def crow():
    """Three caws: a rough throat, two formants, a pitch that sinks."""
    x, at = np.zeros(int(2.4 * SR)), 0.0
    for _ in range(R.integers(2, 4)):
        sec = R.uniform(0.26, 0.38)
        k = t(sec)
        f = 520 * (1 - 0.16 * k / sec) * (1 + 0.02 * R.normal(0, 1, len(k)).cumsum() / np.sqrt(len(k)))
        p = 2 * np.pi * np.cumsum(f) / SR
        g = np.tanh(3.0 * np.sin(p) + 1.4 * np.sin(2 * p + 0.8)) * (0.72 + 0.28 * np.sign(np.sin(2 * np.pi * 74 * k)))
        g = band(g, 900, 1500) + 0.6 * band(g, 1900, 2700) + 0.25 * band(noise(sec), 1200, 3000)
        put(x, g * np.minimum(k / 0.03, 1) * np.minimum((sec - k) / 0.07, 1), at)
        at += sec + R.uniform(0.18, 0.3)
    return x


# ---- goes on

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

s = 41.0
x = np.zeros(int(s * SR))
for at, loud in ((1.0, 1.0), (7.4, 0.8), (13.1, 1.0), (24.0, 0.7), (29.6, 1.0), (36.2, 0.8)):
    around(x, robin(), at, 0.55 * loud)
for at, loud in ((4.0, 0.7), (7.3, 0.7), (10.6, 0.6), (31.0, 0.45), (34.3, 0.45)):
    p = pigeon()
    around(x, band(p, 200, 1500), at, 0.42 * loud)
far = np.zeros(int(s * SR))
for at in (16.5, 20.4, 38.9):
    around(far, crow(), at)
x = room_round(x, 0.22, 0.9, 5200, 1.2) + 0.16 * room_round(band_round(far / np.max(np.abs(far)), 500, 2200), 0.6, 1.8, 1800, 2.4)
save("Birds", x, 0.6, True)

s = 17.0
low = circle(s, lambda f: hump(f, 240, 0.7))
x = 0.8 * low / np.std(low) * slow(s, (2, 3, 7), 0.4) + 9.0 * bubbles(s, 26, 240, 900, 0.7, (0.02, 0.09))
save("River", room_round(band_round(x, 60, 2600), 0.12, 0.9, 2400, 1.2), 0.45, True)

s = 14.0
x = circle(s, lambda f: hump(f, 2600, 0.9)) * slow(s, (1, 3, 5), 0.75) ** 1.4
x = x / np.std(x) * 0.5
for _ in range(70):
    around(x, band(noise(0.03), 2500, 9000) * np.exp(-t(0.03) / 0.007), R.uniform(0, s), R.uniform(0.2, 1.1))      # stalks that touch
save("Reeds", x, 0.4, True)

s = 9.0
x = water(s, (3, 5, 11), 7000, 0.16) + 7.0 * bubbles(s, 240, 700, 4200, 0.7, (0.004, 0.018))
low = circle(s, lambda f: hump(f, 420, 0.5))
save("Channel", room_round(x / np.std(x) + 0.5 * low / np.std(low) * slow(s, (2, 5), 0.2), 0.10, 0.5, 4200, 0.7), 0.6, True)

s = 11.0
x = water(s, (4, 7), 5200, 0.14) + 6.0 * bubbles(s, 180, 400, 2400, 0.7, (0.006, 0.03))
low = circle(s, lambda f: hump(f, 190, 0.6))
save("Channel2", x / np.std(x) + 0.9 * low / np.std(low) * slow(s, (3, 5), 0.25), 0.6, True)

s = 12.0
low = circle(s, lambda f: hump(f, 95, 0.8))
x = 0.5 * low / np.std(low) * slow(s, (2, 5, 7), 0.5) * 0.2
for _ in range(120):
    n = R.uniform(0.004, 0.02)
    around(x, band(noise(n), 900, 9000) * np.exp(-t(n) / (0.25 * n)), R.uniform(0, s), R.uniform(0.05, 1.0) ** 2)
for at in (3.3, 9.2):
    around(x, wood(0.3, 640, 0.05, 0.7), at, 0.5)
save("Stove", room_round(x, 0.35, 0.35, 3400, 0.5), 0.5, True)

# ---- once
x = np.zeros(int(1.3 * SR))
for at, g in ((0.0, 0.9), (0.24, 1.0), (0.47, 0.85)):
    put(x, wood(0.35, 210, 0.05, 0.6) + 0.5 * wood(0.35, 95, 0.09, 0.2), at, g)
save("Knock", room(x, 0.3, 0.5, 1500, 0.7), 0.8)

x = np.zeros(int(0.8 * SR))
put(x, ring(0.3, ((1900, 1.0), (3150, 0.6), (5230, 0.35)), 0.018) + 0.3 * band(noise(0.3), 2500, 9000) * np.exp(-t(0.3) / 0.006), 0.02)
put(x, wood(0.35, 240, 0.05, 0.4), 0.16, 0.7)
save("Latch", room(x, 0.2, 0.4, 2600, 0.5), 0.6)


def creak(sec, lo, hi, rate):
    """A hinge: it sticks and slips, quicker and slower."""
    k, x, at = t(sec), np.zeros(int(sec * SR)), 0.0
    while at < sec - 0.02:
        u = at / sec
        f = lo + (hi - lo) * np.sin(np.pi * u) ** 1.5 * (1 + 0.1 * np.sin(17 * u))
        put(x, ring(0.02, ((f, 1.0), (2.1 * f, 0.5), (3.4 * f, 0.25)), 0.006), at, 0.4 + 0.6 * np.sin(np.pi * u))
        at += 1.0 / (rate * (0.6 + 0.8 * np.sin(np.pi * u)))
    return x * np.minimum(k / 0.05, 1)


x = np.zeros(int(2.2 * SR))
put(x, creak(1.2, 420, 980, 170), 0.05, 0.8)
put(x, 0.4 * band(noise(1.1), 120, 700) * np.sin(np.pi * t(1.1) / 1.1), 0.05, 0.5)
put(x, wood(0.5, 120, 0.09, 0.4), 1.35, 1.0)
save("Door", room(x, 0.25, 0.45, 2200, 0.6), 0.7)

k = t(0.5)
x = band(noise(0.5), 1800, 7000) * (np.exp(-((k - 0.10) / 0.05) ** 2) + 0.6 * np.exp(-((k - 0.30) / 0.03) ** 2))
save("Label", x, 0.35)

x = np.zeros(int(1.0 * SR))
put(x, ring(0.5, ((2650, 1.0), (4170, 0.5), (6800, 0.3)), 0.05), 0.04, 0.8)
for i in range(7):
    put(x, ring(0.06, ((5200 + 300 * i, 1.0), (8100, 0.4)), 0.012), 0.12 + 0.045 * i, 0.35)
put(x, wood(0.2, 520, 0.03, 0.5), 0.5, 0.5)
save("Watch", x, 0.5)

x = np.zeros(int(0.25 * SR))
put(x, ring(0.08, ((3400, 1.0), (6100, 0.6), (9300, 0.3)), 0.006) + 0.6 * band(noise(0.08), 2000, 9000) * np.exp(-t(0.08) / 0.002), 0.01)
put(x, ring(0.08, ((2700, 1.0), (5200, 0.5)), 0.007), 0.075, 0.6)
save("Click", x, 0.55)

x = np.zeros(int(1.2 * SR))
put(x, drop(620, 0.09, 1.7), 0.02, 1.0)
put(x, band(noise(0.35), 900, 7000) * np.exp(-t(0.35) / 0.05), 0.03, 0.5)
for i in range(6):
    put(x, drop(R.uniform(900, 2400), R.uniform(0.02, 0.05)), 0.09 + R.uniform(0.0, 0.4), R.uniform(0.1, 0.4))
save("Plop", x, 0.7)

x = np.zeros(int(2.0 * SR))
at = 0.03
for sec in (0.10, 0.07, 0.03, 0.12, 0.0, 0.09, 0.08, 0.0, 0.10, 0.09, 0.03, 0.12):
    if sec > 0:
        k = t(sec)
        put(x, (band(noise(sec), 1500, 5200) * (0.75 + 0.25 * np.sin(2 * np.pi * 190 * k)) * np.sin(np.pi * k / sec) ** 0.5), at, R.uniform(0.6, 1.0))
        put(x, wood(0.08, 900, 0.012, 0.8), at, 0.35)
    at += sec + (0.07 if sec > 0 else 0.16)
save("Chalk", x, 0.45)

x = np.zeros(int(1.6 * SR))
put(x, band(noise(0.9), 700, 5200) * np.exp(-((t(0.9) - 0.25) / 0.16) ** 2), 0.02, 0.8)
for i in range(14):
    put(x, drop(R.uniform(900, 2600), R.uniform(0.02, 0.05)), 0.4 + R.uniform(0, 0.9), R.uniform(0.2, 0.7))
for at in (0.35, 0.52):
    put(x, wood(0.12, 700, 0.02, 0.4), at, 0.6)
save("Net", x, 0.55)

x = np.zeros(int(1.3 * SR))
for at, g in ((0.03, 1.0), (0.17, 0.8), (0.36, 0.9)):
    put(x, ring(0.6, ((310, 1.0), (742, 0.7), (1290, 0.5), (2110, 0.3)), 0.11) + 0.5 * wood(0.6, 650, 0.02, 0.4), at, g)
save("Bucket", room(x, 0.15, 0.4, 2600, 0.5), 0.6)

s = 9.0
k = t(s)
e = np.clip(k / 5.5, 0, 1) ** 2 * np.clip((s - k) / 2.0, 0, 1)
x = (band(noise(s), 40, 260) * 1.2 + 0.7 * band(noise(s), 300, 2600)) * e
x += 0.8 * np.sin(2 * np.pi * np.cumsum(47 + 5 * np.clip(k / 5, 0, 1)) / SR) * e                 # the pipe takes it up
save("Surge", room(x, 0.35, 1.2, 1400, 1.6), 0.7)

x = np.zeros(int(1.0 * SR))
put(x, wood(0.3, 430, 0.05, 0.5), 0.03, 0.9)
put(x, ring(0.2, ((2300, 1.0), (3900, 0.5)), 0.015), 0.10, 0.4)
put(x, wood(0.25, 300, 0.04, 0.3), 0.30, 0.5)
save("Helmet", room(x, 0.2, 0.4, 2600, 0.5), 0.6)

# frozen ground: grass that breaks, a skin of ice here and there
for i in range(1, 7):
    save("Step_%d" % i, crunch(0.42, 150, 900, 5200, R.uniform(0.16, 0.21), 0.50), R.uniform(0.40, 0.52))
