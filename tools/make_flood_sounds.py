"""THE DROP - the sounds of mission 2.6 "Flood Pulse", all of them made here (no recordings).

    python tools/make_flood_sounds.py [out_dir]          -> export/audio/flood/S_TD_Flood_*.wav, 48 kHz mono, 16 bit

A room under a hundred and eighty metres of rock: drops, water on a rope, the air that comes before the water, the note under it, the water itself, a gantry that gives way,
an iron ladder, a foil bag, chalk, a tin over a candle, and a river that was there all the time. What goes on for ever ends where it begins.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "flood")
R = np.random.default_rng(2600)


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
    x = t(sec)
    return sum(a * np.sin(2 * np.pi * f * x + R.uniform(0, 6.28)) * np.exp(-x / (decay * (partials[0][0] / f) ** 0.6)) for f, a in partials)


def put(into, x, at, gain=1.0):
    i = int(at * SR)
    n = min(len(x), len(into) - i)
    if n > 0:
        into[i:i + n] += gain * x[:n]


def around(into, x, at, gain=1.0):
    """Into a loop: what runs over its end goes on at its beginning."""
    i = (int(at * SR) + np.arange(len(x))) % len(into)
    np.add.at(into, i, gain * x)


def tail(rt, bright, long, dark=90):
    n = int(long * SR)
    k = np.arange(n) / SR
    ir = R.normal(0, 1, n) * np.exp(-6.9 * k / rt)
    ir[: int(0.016 * SR)] = 0
    ir = band(ir, dark, bright, 1)
    return ir / np.sqrt(np.sum(ir ** 2))


def room(x, wet=0.32, rt=2.6, bright=2600, long=3.0):
    """The pump house: thirteen metres of rock and limewash."""
    ir = tail(rt, bright, long)
    y = np.concatenate([x, np.zeros(len(ir))])
    w = fftconvolve(x, ir)[: len(y)]
    return y * (1 - wet) + wet * np.pad(w, (0, len(y) - len(w)))


def room_round(x, wet=0.32, rt=2.6, bright=2600, long=3.0):
    """The same for a loop."""
    ir = np.zeros(len(x))
    k = tail(rt, bright, min(long, len(x) / SR))
    ir[: len(k)] = k
    return x * (1 - wet) + wet * np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir), len(x))


def circle(sec, shape):
    n = int(sec * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(shape(f) * np.exp(2j * np.pi * R.random(len(f))), n)


def slow(sec, turns, depth):
    """A swell for a loop: whole turns only."""
    k = t(sec) / sec
    y = sum(np.sin(2 * np.pi * (n * k + R.random())) / (1 + 0.4 * i) for i, n in enumerate(turns))
    return 1 + depth * y / max(np.max(np.abs(y)), 1e-9)


def hump(f, mid, wide):
    return np.exp(-0.5 * (np.log(np.maximum(f, 1) / mid) / wide) ** 2)


def save(name, x, peak=0.7, loop=False):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    if not loop:
        n = int(0.02 * SR)
        x[-n:] *= np.linspace(1, 0, n)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, "S_TD_Flood_%s.wav" % name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-8s %5.2f s  rms %.3f  step at the seam %.4f" % (name, len(x) / SR, np.sqrt(np.mean(x ** 2)), abs(x[0] - x[-1]) if loop else 0))


def drop(f, sec=0.07, up=1.5):
    """A drop: the bubble under it sings, and goes up while it closes."""
    k = t(sec)
    p = f * (1 + (up - 1) * (k / sec) ** 1.6)
    return np.sin(2 * np.pi * np.cumsum(p) / SR) * np.exp(-k / (sec * 0.24)) * np.minimum(k / 0.0015, 1)


def bubbles(sec, many, lo, hi, loud=0.7, short=(0.008, 0.045)):
    x = np.zeros(int(sec * SR))
    for _ in range(int(many * sec)):
        f = np.exp(R.uniform(np.log(lo), np.log(hi)))
        around(x, drop(f, R.uniform(*short) * (900.0 / f) ** 0.35, R.uniform(1.1, 1.7)), R.uniform(0, sec), R.random() ** 2.2 * (600.0 / f) ** loud)
    return x


def wood(sec, f, decay, hard=0.5):
    x = ring(sec, [(f, 1.0), (f * 2.1, 0.6), (f * 3.7, 0.35), (f * 5.9, 0.2)], decay)
    c = noise(0.02) * np.exp(-t(0.02) / 0.004)
    put(x, band(c, 500, 7000), 0.0, hard)
    return x


def water(sec, turns, top, depth=0.35):
    """Water that runs hard over stone and timber."""
    body = circle(sec, lambda f: hump(f, 260, 0.9) * 1.0 + 0.55 * hump(f, 900, 0.8) + 0.35 * hump(f, 2600, 0.6) * (f < top) + 0.8 * hump(f, 70, 0.5))
    body /= np.std(body)
    return body * slow(sec, turns, depth)


# ---- goes on
s = 14.0
x = np.zeros(int(s * SR))
for at in (0.4, 1.9, 2.15, 4.3, 5.8, 7.7, 8.0, 10.6, 12.1, 13.2):
    f = R.uniform(700, 1900)
    around(x, drop(f, R.uniform(0.05, 0.09)), at, R.uniform(0.35, 1.0))
    around(x, band(noise(0.02) * np.exp(-t(0.02) / 0.003), 1500, 8000), at, 0.10)
save("Drip", room_round(x, 0.55, 3.0, 3200), 0.55, True)

s = 9.0
x = bubbles(s, 150, 500, 4200) + 0.05 * water(s, (2, 3, 5), 6000, 0.25)
save("Trickle", room_round(x, 0.22, 1.6, 3800), 0.6, True)

s = 11.0
x = circle(s, lambda f: hump(f, 215, 0.35) + 0.5 * hump(f, 430, 0.3) + 0.22 * hump(f, 1100, 0.5) + 0.5 * hump(f, 90, 0.4))
x = x / np.std(x) * slow(s, (1, 2, 3, 5), 0.5)
save("Wind", x, 0.6, True)

s = 12.0
x = circle(s, lambda f: hump(f, 31, 0.12) + 0.8 * hump(f, 47, 0.10) + 0.45 * hump(f, 70, 0.16) + 0.10 * hump(f, 130, 0.3))
x = x / np.std(x) * slow(s, (1, 2, 4), 0.3)
save("Low", x, 0.75, True)

s = 11.0
x = water(s, (2, 3, 5, 7), 7000, 0.3) + 0.9 * bubbles(s, 260, 160, 1500, 0.9, (0.02, 0.09))
save("Rush", room_round(x, 0.25, 1.9, 3500), 0.75, True)

s = 13.0
x = np.zeros(int(s * SR))
at = 0.2
while at < s - 0.4:
    d = R.uniform(0.25, 0.6)
    k = t(d)
    e = np.minimum(k / (0.35 * d), 1) * np.exp(-np.maximum(k - 0.35 * d, 0) / (0.22 * d))
    around(x, band(noise(d), R.uniform(180, 320), R.uniform(900, 1700)) * e, at, R.uniform(0.25, 0.8))
    for _ in range(R.integers(1, 5)):
        around(x, drop(R.uniform(350, 1100), R.uniform(0.03, 0.09)), at + R.uniform(0.05, d), R.uniform(0.05, 0.35))
    at += R.uniform(0.7, 1.9)
save("Lap", room_round(x, 0.4, 2.8, 2400), 0.55, True)

s = 15.0
x = circle(s, lambda f: hump(f, 140, 0.55) + 0.55 * hump(f, 420, 0.5) + 0.16 * hump(f, 1300, 0.4) + 0.4 * hump(f, 55, 0.3))
x = x / np.std(x) * slow(s, (1, 2, 3), 0.16)
save("River", room_round(x, 0.5, 3.4, 1500), 0.6, True)

# ---- once
s = 7.5
k = t(s)
e = np.interp(k, [0, 0.8, 2.0, 2.7, 3.4, 5.0, s], [0.0, 0.12, 0.5, 1.0, 0.8, 0.35, 0.0])
x = band(noise(s), 40, 160) * e * 2.2 + band(noise(s), 160, 900) * e ** 1.3 * 1.6 + band(noise(s), 900, 6000) * e ** 2.2 * 0.9
for at, f, g in ((2.1, 130, 0.9), (2.5, 95, 1.2), (2.62, 210, 0.7), (3.1, 150, 0.8), (3.9, 110, 0.6)):
    put(x, wood(0.8, f, 0.11), at, 2.2 * g)
save("Front", room(x, 0.3), 0.9)

s = 3.6
x = np.zeros(int(s * SR))
k = t(1.5)
groan = np.sign(np.sin(2 * np.pi * np.cumsum(62 + 40 * (k / 1.5) ** 2 + 6 * np.sin(2 * np.pi * 7 * k)) / SR)) * np.interp(k, [0, 0.3, 1.2, 1.5], [0, 0.5, 1.0, 0.0])
put(x, band(groan, 120, 1100), 0.0, 0.5)
for at, f, g in ((0.55, 340, 0.5), (1.18, 260, 0.8), (1.42, 180, 1.5), (1.5, 420, 1.1), (1.86, 140, 1.2), (2.3, 230, 0.5)):
    put(x, wood(0.9, f, 0.06, 1.6), at, g)
    put(x, band(noise(0.09) * np.exp(-t(0.09) / 0.012), 700, 9000), at, 0.9 * g)
put(x, band(noise(1.4), 150, 3000) * np.interp(t(1.4), [0, 0.1, 1.4], [0, 1, 0]) ** 1.5, 1.9, 0.8)
save("Crack", room(x, 0.34), 0.9)

x = ring(0.6, [(236, 1.0), (611, 0.55), (1370, 0.3), (2280, 0.12)], 0.05)
put(x, band(noise(0.05) * np.exp(-t(0.05) / 0.010), 200, 2600), 0.0, 1.1)
put(x, band(noise(0.16), 900, 4200) * np.interp(t(0.16), [0, 0.05, 0.16], [0, 1, 0]), 0.10, 0.20)
save("Climb", room(x, 0.22, 1.8), 0.6)

s = 1.3
k = t(s)
x = band(noise(s), 420, 2600) * np.interp(k, [0, 0.08, 0.7, 0.95, s], [0, 0.8, 0.6, 0.0, 0.0]) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * k)) + 0.5 * band(noise(s), 2600, 7000) * np.interp(k, [0, 0.1, 0.8, s], [0, 0.5, 0.0, 0.0])
put(x, np.sin(2 * np.pi * np.cumsum(58 + 60 * np.exp(-t(0.35) / 0.03)) / SR) * np.exp(-t(0.35) / 0.07), 0.86, 1.6)
put(x, band(noise(0.12) * np.exp(-t(0.12) / 0.03), 200, 1800), 0.86, 0.9)
save("Haul", room(x, 0.2, 1.8), 0.7)

s = 3.4
x = np.zeros(int(s * SR))
for at in np.sort(np.concatenate([R.uniform(0.05, 1.5, 520), R.uniform(1.2, 3.2, 260)])):
    d = R.uniform(0.0015, 0.006)
    put(x, noise(d) * np.exp(-t(d) / (d * 0.3)), at, R.random() ** 3 * (1.0 if at < 1.6 else 0.6))
save("Foil", room(band(x, 1700, 13000), 0.14, 1.4, 5000), 0.55)

s = 0.75
k = t(s)
stick = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(88 + 30 * R.random(len(k))) / SR))
x = band(noise(s), 2300, 7500) * np.interp(k, [0, 0.03, 0.55, 0.62, s], [0, 1, 0.8, 0, 0]) * (0.35 + 0.65 * stick)
put(x, band(noise(0.01), 800, 5000), 0.0, 1.0)
save("Chalk", room(x, 0.2, 1.6), 0.5)

s = 5.5
x = np.zeros(int(s * SR))
for at in s * R.random(420) ** 0.55:
    if at < s - 0.1:
        put(x, drop(R.uniform(900, 3600), R.uniform(0.008, 0.03), 1.3), at, 0.25 + 0.75 * R.random() ** 2)
x += 0.05 * band(noise(s), 1500, 6000) * np.interp(t(s), [0, s * 0.8, s], [0, 1, 0.4])
save("Boil", room(x, 0.14, 1.4), 0.4)
