"""THE DROP - the sounds of mission 2.1 in the half-collapsed car park, all of them made here (no recordings).

    python tools/make_permit_sounds.py [out_dir]          -> export/audio/permit/S_TD_Permit_*.wav, 48 kHz mono, 16 bit

Plugs, strip lights that start and one that does not, rope through gloves, a knife through rope, a clamp, the vane, a box of odds and ends, a kettle, a pencil, drips in a
concrete hall, and the air that goes down into the cave.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "permit")
R = np.random.default_rng(2100)


def t(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec):
    return R.normal(0, 1, int(sec * SR))


def band(x, lo, hi, order=2):
    if lo is None:
        return sosfilt(butter(order, hi, "low", fs=SR, output="sos"), x)
    if hi is None:
        return sosfilt(butter(order, lo, "high", fs=SR, output="sos"), x)
    return sosfilt(butter(order, (lo, hi), "band", fs=SR, output="sos"), x)


def ring(sec, partials, decay):
    """A struck thing: partials (Hz, loudness), each dying away the faster the higher it is."""
    x = t(sec)
    return sum(a * np.sin(2 * np.pi * f * x + R.uniform(0, 6.28)) * np.exp(-x / (decay * (partials[0][0] / f) ** 0.6)) for f, a in partials)


def put(into, x, at, gain=1.0):
    i = int(at * SR)
    n = min(len(x), len(into) - i)
    if n > 0:
        into[i:i + n] += gain * x[:n]


def hall(x, wet=0.20, rt=1.7, tail=1.6, bright=3800):
    """Concrete on five sides and nothing on the sixth."""
    n = int(tail * SR)
    k = np.arange(n) / SR
    ir = R.normal(0, 1, n) * np.exp(-6.9 * k / rt)
    ir[: int(0.009 * SR)] = 0
    ir = band(ir, 140, bright, 1)
    for d, g in ((0.011, 0.55), (0.019, 0.42), (0.031, 0.34), (0.047, 0.22)):
        ir[int(d * SR)] += g * 9
    ir /= np.sqrt(np.sum(ir ** 2))
    y = np.concatenate([x, np.zeros(n)])
    return y + wet * fftconvolve(y, ir)[: len(y)]


def click(hi=5200, lo=900, ms=6, body=((420, 1.0), (910, 0.5))):
    x = band(noise(0.06), lo, hi) * np.exp(-t(0.06) / (ms / 1000.0))
    return x * 0.5 + 0.35 * ring(0.06, body, 0.010)


def save(name, x, peak=0.8, fade=0.01):
    x = np.asarray(x, float)
    x = x - np.mean(x)
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)
    m = int(0.0015 * SR)
    x[:m] *= np.linspace(0, 1, m)
    x = x / max(1e-9, np.max(np.abs(x))) * peak
    with wave.open(os.path.join(OUT, "S_TD_Permit_%s.wav" % name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-14s %5.2f s  peak %.2f  rms %.3f" % (name, len(x) / SR, np.max(np.abs(x)), np.sqrt(np.mean(x ** 2))))


def loop(x, cross=0.5):
    """The end faded into the beginning, so that it can go on for ever."""
    n = int(cross * SR)
    a, b = x[:n], x[-n:]
    k = np.linspace(0, np.pi / 2, n)
    y = x[:-n].copy()
    y[:n] = a * np.sin(k) + b * np.cos(k)
    return y


def plug():
    x = np.zeros(int(0.5 * SR))
    put(x, band(noise(0.10), 700, 4200) * np.hanning(int(0.10 * SR)), 0.0, 0.10)      # the pins find their slots
    put(x, click(4200, 500, 9, ((260, 1.0), (610, 0.6), (1240, 0.3))), 0.105, 1.0)
    put(x, click(7000, 1500, 3, ((1450, 1.0), (2900, 0.4))), 0.30, 0.7)               # and the switch
    save("Plug", hall(x, 0.12), 0.7)


def tube(n, tries):
    """The starter: tink, tink, and a choke that takes the load."""
    x = np.zeros(int((0.55 * tries + 1.4) * SR))
    at = 0.03
    for i in range(tries):
        put(x, ring(0.5, ((2140 * R.uniform(0.96, 1.04), 1.0), (3370, 0.7), (5480, 0.35), (890, 0.3)), 0.055), at, 0.55 * R.uniform(0.7, 1.0))
        put(x, click(9000, 2500, 2, ((3100, 1.0), (5200, 0.5))), at, 0.35)
        b = t(R.uniform(0.07, 0.16))
        put(x, np.sign(np.sin(2 * np.pi * 50 * b)) * np.sin(2 * np.pi * 100 * b) * np.exp(-b / 0.05), at, 0.12)
        at += R.uniform(0.22, 0.55)
    y = t(len(x) / SR - at)
    hum = sum(a * np.sin(2 * np.pi * 100 * k * y + k) for k, a in ((1, 1.0), (2, 0.45), (3, 0.30), (5, 0.16), (8, 0.07)))
    put(x, hum * np.clip(y / 0.05, 0, 1) * np.exp(-y / 0.7), at, 0.075)
    save("Tube_%02d" % n, hall(x, 0.24), 0.6)


def hum():
    y = t(4.5)
    x = sum(a * np.sin(2 * np.pi * 100 * k * y + 1.3 * k) for k, a in ((1, 1.0), (2, 0.5), (3, 0.32), (4, 0.12), (6, 0.09), (9, 0.05)))
    x += 0.10 * band(noise(4.5), 2500, 7000) * (0.5 + 0.5 * np.sin(2 * np.pi * 100 * y))
    save("Hum", loop(x), 0.35, 0.0001)


def hands(sec=4.4):
    """Rope through gloves, an arm's length at a time."""
    y = t(sec)
    x = np.zeros(len(y))
    at = 0.05
    while at < sec - 0.5:
        d = R.uniform(0.36, 0.46)
        s = noise(d)
        weave = 0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(np.interp(t(d), (0, d * 0.4, d), (90, 210, 120))) / SR)
        put(x, (band(s, 1100, 5200) * weave + 0.5 * band(s, 250, 900)) * np.hanning(len(s)) ** 0.7, at, R.uniform(0.7, 1.0))
        put(x, band(noise(0.05), 200, 1100) * np.exp(-t(0.05) / 0.012), at + d, 0.6)
        at += d + R.uniform(0.05, 0.10)
    save("Hands", hall(x, 0.10), 0.5)


def knife():
    x = np.zeros(int(1.9 * SR))
    at = 0.04
    for i in range(6):
        d = R.uniform(0.13, 0.19)
        s = noise(d)
        teeth = 0.4 + 0.6 * np.abs(np.sin(2 * np.pi * R.uniform(80, 120) * t(d)))
        put(x, band(s, 1500, 7500) * teeth * np.hanning(len(s)) ** 0.6, at, 0.55 + 0.07 * i)
        at += d + R.uniform(0.04, 0.08)
    put(x, click(8000, 900, 5, ((520, 1.0), (1320, 0.6))), at, 1.2)
    put(x, band(noise(0.25), 300, 2600) * np.exp(-t(0.25) / 0.06), at + 0.18, 0.35)      # the end falls on the floor
    save("Knife", hall(x, 0.12), 0.6)


def peg():
    x = np.zeros(int(0.8 * SR))
    put(x, band(noise(0.30), 400, 3600) * np.hanning(int(0.30 * SR)), 0.0, 0.35)
    put(x, band(noise(0.12), 60, 420) * np.exp(-t(0.12) / 0.03), 0.22, 1.6)
    put(x, ring(0.3, ((310, 1.0), (742, 0.4)), 0.03), 0.22, 0.25)
    put(x, band(noise(0.22), 600, 3000) * np.exp(-t(0.22) / 0.07), 0.27, 0.25)
    save("Peg", hall(x, 0.14), 0.6)


def clamp():
    x = np.zeros(int(1.7 * SR))
    put(x, ring(0.5, ((640, 1.0), (1710, 0.7), (2930, 0.5), (4400, 0.25)), 0.10), 0.0, 0.8)
    for i in range(4):
        d = 0.20
        y = t(d)
        f = 1250 + 60 * i + 260 * np.sin(np.pi * y / d)
        sq = np.sin(2 * np.pi * np.cumsum(f) / SR + 3.0 * np.sin(2 * np.pi * 71 * y))
        put(x, (0.35 * sq + 0.3 * band(noise(d), 1800, 6000)) * np.hanning(len(y)), 0.32 + 0.27 * i, 0.30)
    put(x, click(3000, 300, 12, ((380, 1.0), (930, 0.8), (2100, 0.4))), 1.45, 0.9)
    save("Clamp", hall(x, 0.16), 0.65)


def vane():
    x = np.zeros(int(0.9 * SR))
    for at, base in ((0.0, 780), (0.34, 860)):
        d = 0.30
        y = t(d)
        f = base * (1.0 + 0.10 * np.sin(np.pi * y / d))
        put(x, (np.sin(2 * np.pi * np.cumsum(f) / SR + 5.0 * np.sin(2 * np.pi * 47 * y)) + 0.35 * np.sin(2 * np.pi * np.cumsum(2.76 * f) / SR)) * np.hanning(len(y)) ** 1.4, at, 0.5)
    save("Vane", hall(x, 0.10), 0.35)


def box():
    x = np.zeros(int(1.1 * SR))
    put(x, band(noise(0.20), 50, 380) * np.exp(-t(0.20) / 0.035), 0.0, 1.8)
    put(x, band(noise(0.16), 500, 2400) * np.exp(-t(0.16) / 0.03), 0.0, 0.6)
    for i in range(9):                                        # keys, glasses, a tin
        f = R.uniform(1800, 5200)
        put(x, ring(0.4, ((f, 1.0), (f * 1.47, 0.6), (f * 2.13, 0.3)), R.uniform(0.02, 0.07)), 0.02 + R.exponential(0.07), R.uniform(0.05, 0.20))
    save("Box", hall(x, 0.15), 0.65)


def kettle():
    """An old one on a gas ring: it mutters, it roars, it sings."""
    sec = 15.0
    y = t(sec)
    k = np.clip(y / 9.0, 0, 1)
    low = band(noise(sec), 90, 420) * (0.10 + 0.55 * k)
    mid = band(noise(sec), 500, 1900) * (0.02 + 0.42 * k ** 2)
    pops = np.zeros(len(y))
    for i in range(420):
        at = 1.0 + 13.5 * R.beta(2.0, 1.2)
        f = R.uniform(260, 900)
        z = t(0.05)
        put(pops, np.sin(2 * np.pi * (f * z + 2200 * z ** 2)) * np.exp(-z / 0.010), at, R.uniform(0.05, 0.30))
    s = np.clip((y - 8.6) / 3.2, 0, 1) ** 1.6
    f = 1630 + 420 * s + 9 * np.sin(2 * np.pi * 5.1 * y) + np.cumsum(R.normal(0, 0.05, len(y)))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sing = s * (0.42 * np.sin(ph) + 0.16 * np.sin(1.498 * ph + 1.0) + 0.05 * np.sin(2 * ph)) * (0.86 + 0.14 * np.sin(2 * np.pi * 11.3 * y)) + 0.13 * s * band(noise(sec), 1500, 5200)
    x = low + mid + pops + sing
    x *= np.interp(y, (0, 0.8, 13.2, 13.9, sec), (0, 1, 1, 0.25, 0.0))                 # taken off the ring
    save("Kettle", hall(x, 0.18, tail=1.2), 0.42)


def pencil(n, strokes):
    x = np.zeros(int((0.16 * strokes + 0.12) * SR))
    at = 0.005
    for i in range(strokes):
        d = R.uniform(0.07, 0.15)
        s = noise(d)
        put(x, (band(s, 2300, 7800) + 0.6 * band(s, 500, 1400)) * np.hanning(len(s)) ** 0.5 * (0.8 + 0.2 * np.sin(2 * np.pi * R.uniform(130, 220) * t(d))), at, R.uniform(0.6, 1.0))
        put(x, band(noise(0.02), 200, 1200) * np.exp(-t(0.02) / 0.004), at, 0.5)
        at += d + R.uniform(0.02, 0.05)
    save("Pencil_%02d" % n, x, 0.40)


def drip(n):
    x = np.zeros(int(0.5 * SR))
    f0 = R.uniform(620, 1150)
    z = t(0.09)
    put(x, np.sin(2 * np.pi * (f0 * z + 0.5 * f0 * 7.0 * z ** 2)) * np.exp(-z / 0.020), 0.028, 1.0)
    put(x, band(noise(0.02), 1800, 8000) * np.exp(-t(0.02) / 0.002), 0.0, 0.5)
    save("Drip_%02d" % n, hall(x, 0.45, rt=2.1, tail=1.9), 0.45)


def breath():
    """The cave takes a breath: ten seconds of air that goes past the torn edge and down."""
    sec = 11.0
    y = t(sec)
    k = np.sin(np.pi * np.clip(y / sec, 0, 1)) ** 1.6
    n = noise(sec)
    x = band(n, 38, 130) * 1.7 * k + band(n, 130, 420) * 0.8 * k ** 1.5
    whistle = np.zeros(len(y))
    for f0, g in ((212, 0.5), (318, 0.32), (147, 0.6)):       # the note of a big opening, hardly one
        w = band(noise(sec), f0 * 0.965, f0 * 1.035, 2)
        whistle += g * w / np.std(w)
    x = x / np.std(x) + 0.42 * whistle * k ** 2.2
    save("Breath", hall(x * k, 0.35, rt=3.2, tail=2.6, bright=1400), 0.60, 0.4)


os.makedirs(OUT, exist_ok=True)
plug()
for i, tries in enumerate((2, 3, 1), 1):
    tube(i, tries)
hum()
hands()
knife()
peg()
clamp()
vane()
box()
kettle()
for i, strokes in enumerate((2, 3, 4), 1):
    pencil(i, strokes)
for i in range(1, 4):
    drip(i)
breath()
