"""THE DROP - the sounds of mission 2.5 "Bad Air", all of them made here (no recordings).

    python tools/make_badair_sounds.py [out_dir]          -> export/audio/badair/S_TD_BadAir_*.wav, 48 kHz mono, 16 bit

A door in a wall and its wedge, somebody who falls and is pulled over sleepers, a held breath and the gasp after it, a heart, a lighter, a candle that goes out by itself,
a fan with its duct, a case with two latches, and a stone that takes almost four seconds to the water.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "badair")
R = np.random.default_rng(2500)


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


def chapel(x, wet=0.26, rt=1.9, tail=2.0, bright=3000):
    """Six metres of rock, cut by hand: nothing in it is flat, so it blurs instead of echoing."""
    n = int(tail * SR)
    k = np.arange(n) / SR
    ir = R.normal(0, 1, n) * np.exp(-6.9 * k / rt)
    ir[: int(0.013 * SR)] = 0
    ir = band(ir, 110, bright, 1)
    ir /= np.sqrt(np.sum(ir ** 2))
    y = np.concatenate([x, np.zeros(n)])
    w = fftconvolve(x, ir)[: len(y)]
    return y * (1 - wet) + wet * np.pad(w, (0, len(y) - len(w)))


def save(name, x, peak=0.7, loop=False):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    if not loop:
        n = int(0.012 * SR)
        x[-n:] *= np.linspace(1, 0, n)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, "S_TD_BadAir_%s.wav" % name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-10s %.2f s" % (name, len(x) / SR))


def drift(x, wet=0.16, rt=0.55, tail=0.7, bright=2600):
    """A low passage of rock and wet timber: short, dull, near."""
    return chapel(x, wet, rt, tail, bright)


def env(sec, points):
    """points: (time, level) pairs, straight lines between them."""
    k = t(sec)
    return np.interp(k, [p[0] for p in points], [p[1] for p in points])


def circle(sec, shape):
    """Noise that begins where it ends: shape(frequency) gives its spectrum."""
    n = int(sec * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(shape(f) * np.exp(2j * np.pi * R.random(len(f))), n)


def thud(sec, f0, f1, decay):
    k = t(sec)
    f = f1 + (f0 - f1) * np.exp(-k / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-k / decay)


def wood(sec, f, decay, hard=0.4):
    x = ring(sec, [(f, 1.0), (f * 2.3, 0.5), (f * 3.9, 0.3), (f * 6.1, 0.16)], decay)
    c = noise(0.012) * np.exp(-t(0.012) / 0.003)
    put(x, band(c, 600, 6000), 0.0, hard)
    return x


def click():
    x = np.zeros(int(0.25 * SR))
    put(x, band(noise(0.006), 1500, 9000) * np.exp(-t(0.006) / 0.0012), 0.0, 1.0)
    put(x, ring(0.08, [(2900, 1.0), (4700, 0.5)], 0.010), 0.001, 0.4)
    put(x, band(noise(0.005), 900, 6000) * np.exp(-t(0.005) / 0.0012), 0.065, 0.6)
    return x


def wedge():
    x = np.zeros(int(1.5 * SR))
    for at, g, f in ((0.0, 0.7, 210), (0.42, 1.0, 196), (0.80, 0.9, 188)):
        put(x, wood(0.3, f, 0.045, 0.7), at, g)
        put(x, thud(0.25, 120, 70, 0.05), at, 0.8 * g)
    for n in range(14):                                                     # the chain it hangs on
        f = R.uniform(2300, 5200)
        put(x, ring(0.12, [(f, 1.0), (f * 1.51, 0.6)], 0.018), 0.86 + 0.42 * R.random() ** 1.4, 0.10 * R.uniform(0.3, 1.0))
    return drift(x)


def door():
    sec = 1.9
    k = t(sec)
    scrape = band(noise(sec), 180, 1500) * env(sec, [(0, 0), (0.05, 1.0), (0.5, 0.55), (1.2, 0.3), (1.6, 0)]) * (0.75 + 0.25 * np.sin(2 * np.pi * 11 * k))
    f = 172 + 60 * np.sin(2 * np.pi * 0.37 * k) + 14 * np.sin(2 * np.pi * 3.1 * k)
    pulses = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (R.random(len(k)) * 0.5 + 0.5)
    creak = band(pulses, 420, 2600) * env(sec, [(0, 0), (0.25, 0.1), (0.6, 0.8), (1.1, 0.5), (1.5, 0.15), (1.75, 0)])
    x = 0.55 * scrape / np.abs(scrape).max() + 0.5 * creak / np.abs(creak).max()
    put(x, thud(0.4, 90, 46, 0.09), 0.02, 0.8)
    return drift(x)


def fall():
    x = np.zeros(int(1.6 * SR))
    put(x, band(noise(0.35), 90, 700) * np.exp(-t(0.35) / 0.07), 0.0, 0.8)              # cloth, a pack
    put(x, thud(0.5, 86, 42, 0.10), 0.01, 1.2)
    put(x, thud(0.4, 74, 40, 0.09), 0.21, 0.9)
    put(x, wood(0.25, 640, 0.022, 0.9), 0.27, 0.65)                                     # the helmet on a stone
    put(x, wood(0.2, 700, 0.016, 0.5), 0.36, 0.22)
    put(x, band(noise(0.5), 500, 3500) * env(0.5, [(0, 0.5), (0.1, 1), (0.5, 0)]) ** 2, 0.30, 0.16)
    return drift(x)


def drag():
    sec = 1.05
    g = env(sec, [(0, 0), (0.10, 0.7), (0.34, 1.0), (0.62, 0.45), (0.92, 0.05), (sec, 0)])
    x = band(noise(sec), 160, 900) * g + 0.35 * band(noise(sec), 900, 3600) * g ** 2
    x = x / np.abs(x).max()
    for n in range(16):
        put(x, band(noise(0.018), 700, 4200) * np.exp(-t(0.018) / 0.004), 0.08 + 0.62 * R.random(), 0.5 * R.random())
    put(x, thud(0.2, 100, 60, 0.05), 0.36, 0.5)                                         # over a sleeper
    return drift(x)


def air(sec, lo, hi, points, throat):
    x = band(noise(sec), lo, hi) * env(sec, points)
    return x / np.abs(x).max() + throat * band(noise(sec), 2200, 5200, 1) * env(sec, points) ** 2 / 4


def gasp():
    x = np.zeros(int(1.7 * SR))
    put(x, air(0.85, 380, 2300, [(0, 0), (0.10, 0.5), (0.42, 1.0), (0.70, 0.6), (0.85, 0)], 0.5), 0.0, 1.0)
    k = t(0.62)
    v = sum(np.sin(2 * np.pi * np.cumsum(118 + 34 * np.exp(-k / 0.18)) / SR * h) / h for h in (1, 2, 3, 4, 5))
    put(x, band(v, 250, 1500) * env(0.62, [(0, 0), (0.08, 0.3), (0.3, 0.18), (0.62, 0)]), 0.10, 0.35)
    put(x, air(0.55, 260, 1500, [(0, 0), (0.08, 1.0), (0.55, 0)], 0.2), 1.05, 0.6)
    return x


def breath():
    x = np.zeros(int(2.3 * SR))
    put(x, air(0.86, 420, 1900, [(0, 0), (0.22, 0.5), (0.58, 1.0), (0.86, 0)], 0.3), 0.06, 0.75)
    put(x, air(1.02, 260, 1300, [(0, 0), (0.12, 1.0), (0.5, 0.5), (1.02, 0)], 0.15), 1.10, 1.0)
    return x


def heart():
    x = np.zeros(int(0.66 * SR))
    put(x, thud(0.20, 74, 44, 0.045), 0.02, 1.0)
    put(x, thud(0.17, 84, 52, 0.032), 0.235, 0.62)
    x = band(x, None, 180)
    for at, g in ((0.02, 0.16), (0.235, 0.10)):                             # what a small loudspeaker still gives of it
        put(x, band(noise(0.05), 180, 420) * np.exp(-t(0.05) / 0.014), at, g)
    return x


def light():
    x = np.zeros(int(1.0 * SR))
    put(x, band(noise(0.07), 1800, 9000) * env(0.07, [(0, 0.2), (0.03, 1.0), (0.07, 0)]), 0.0, 0.8)
    put(x, band(noise(0.6), 120, 900) * env(0.6, [(0, 0), (0.05, 1.0), (0.2, 0.35), (0.6, 0)]), 0.06, 0.45)
    put(x, band(noise(0.006), 1500, 8000), 0.62, 0.3)
    return x


def pinch():
    return band(noise(0.45), 500, 3200) * env(0.45, [(0, 0), (0.012, 1.0), (0.06, 0.25), (0.45, 0)])


def set_down():
    x = np.zeros(int(0.9 * SR))
    for at, g in ((0.0, 1.0), (0.085, 0.55)):
        put(x, ring(0.5, [(410, 1.0), (1130, 0.7), (1870, 0.45), (3010, 0.25)], 0.055), at, 0.5 * g)
        put(x, thud(0.25, 130, 72, 0.05), at, 0.9 * g)
        put(x, band(noise(0.03), 800, 6000) * np.exp(-t(0.03) / 0.006), at, 0.5 * g)
    return drift(x)


def duct():
    sec = 1.6
    x = 0.12 * band(noise(sec), 900, 5000) * env(sec, [(0, 0), (0.2, 1), (1.1, 0.7), (sec, 0)])
    for n in range(46):
        a = R.random() ** 0.9 * 1.35
        put(x, band(noise(0.02), R.uniform(700, 1600), R.uniform(3000, 7500)) * np.exp(-t(0.02) / R.uniform(0.002, 0.006)), a, R.uniform(0.15, 0.9))
    for n in range(9):
        f = R.uniform(900, 1700)
        put(x, ring(0.10, [(f, 1.0), (f * 1.9, 0.4)], 0.014), 0.1 + 0.16 * n, 0.25)
    return drift(x)


def fan():
    sec = 4.0
    k = t(sec)
    x = circle(sec, lambda f: np.where(f > 40, (f / 300.0) ** 0.4 / (1 + (f / 900.0) ** 2.0), 0.0))
    x = x / np.abs(x).max() * 0.55
    for f, a in ((49.75, 0.30), (99.5, 0.22), (248.75, 0.34), (497.5, 0.17), (746.25, 0.08), (1243.75, 0.03)):   # the motor, and five blades
        x += a * np.sin(2 * np.pi * f * k + R.uniform(0, 6.28)) * (1 + 0.10 * np.sin(2 * np.pi * 0.75 * k + f))
    rattle = circle(sec, lambda f: np.exp(-((f - 2300) / 500.0) ** 2))
    return x + 0.10 * rattle / np.abs(rattle).max() * (0.5 + 0.5 * np.sin(2 * np.pi * 49.75 * k)) ** 6


def box():
    x = np.zeros(int(1.9 * SR))
    for at in (0.0, 0.34):
        put(x, click(), at, 0.9)
        put(x, ring(0.12, [(1500, 1.0), (2600, 0.6), (3900, 0.3)], 0.016), at, 0.45)
    put(x, band(noise(0.5), 500, 2600) * env(0.5, [(0, 0), (0.1, 0.6), (0.4, 0.3), (0.5, 0)]), 0.72, 0.16)
    put(x, wood(0.3, 330, 0.03, 0.5), 1.22, 0.5)
    for n in range(12):                                                     # paper, and sweets in it
        put(x, band(noise(0.015), 1500, 8000) * np.exp(-t(0.015) / 0.003), 1.30 + 0.35 * R.random(), 0.25 * R.random())
    return drift(x)


def splash():
    """Seventy metres down: what arrives is mostly the shaft."""
    x = np.zeros(int(1.4 * SR))
    put(x, thud(0.3, 210, 80, 0.05), 0.0, 1.0)
    put(x, band(noise(0.8), 300, 2400) * env(0.8, [(0, 0), (0.02, 1.0), (0.2, 0.4), (0.8, 0)]), 0.01, 0.8)
    for n in range(10):
        f = R.uniform(500, 1500)
        put(x, np.sin(2 * np.pi * (f * t(0.05) + 0.5 * f * 6 * t(0.05) ** 2)) * np.exp(-t(0.05) / 0.012), 0.15 + 0.5 * R.random(), 0.2)
    return chapel(x, 0.72, 3.2, 3.2, 1300)


for name, make, peak, loop in (("Click", click, 0.5, False), ("Wedge", wedge, 0.75, False), ("Door", door, 0.7, False), ("Fall", fall, 0.8, False), ("Drag", drag, 0.6, False), ("Gasp", gasp, 0.75, False),
                               ("Breath", breath, 0.5, True), ("Heart", heart, 0.7, True), ("Light", light, 0.45, False), ("Pinch", pinch, 0.35, False), ("Set", set_down, 0.7, False), ("Duct", duct, 0.55, False),
                               ("Fan", fan, 0.6, True), ("Box", box, 0.6, False), ("Splash", splash, 0.6, False)):
    save(name, make(), peak, loop)
