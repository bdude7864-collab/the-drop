"""THE DROP - what the sound makers have in common: noise, bands, rooms, loops without a seam, drops, water, wood. Used by make_river_sounds.py (2.7) and what follows."""
import os
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
R = np.random.default_rng(2700)
OUT = {"dir": ".", "prefix": "S_TD_"}      # a script that uses this sets both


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


def band_round(x, lo, hi, order=2):
    """The same for a loop: its end is what the filter has heard before its beginning."""
    return band(np.concatenate([x, x]), lo, hi, order)[len(x):]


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
    os.makedirs(OUT["dir"], exist_ok=True)
    with wave.open(os.path.join(OUT["dir"], "%s%s.wav" % (OUT["prefix"], name)), "wb") as w:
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
