"""THE DROP - the sounds of mission 1.4 "Bus 41", worked out in numpy: export/audio/bus/S_TD_*.wav, 48 kHz, mono, 16 bit.

    python tools/make_bus_sounds.py [out folder]          (needs numpy and scipy; no recordings are used)

Hits are sums of a body's own tones that die away (modes) with a short burst of noise where the two touch. The groans are steel plates that stick and
slip: a saw of small jerks, slow and uneven, drives the modes of a long box. Loud ones peak at -3 dB, quiet ones lower, so the game's volumes stay near 1.
unreal/Python/td_ue_bus_sounds.py brings them in; loops: S_TD_Haul_Scrape, S_TD_Bus_Hum.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 48000


def sec(s):
    return int(s * SR)


def noise(n, rng):
    return rng.standard_normal(n)


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, min(hi, SR * 0.48)], "band", fs=SR, output="sos"), x)


def low(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def high(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def modes(n, tones, rng, wobble=0.0):
    """tones: (Hz, seconds to fall by 60 dB, strength)"""
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, t60, a in tones:
        ph = rng.uniform(0, 2 * np.pi)
        fm = f * (1.0 + wobble * np.sin(2 * np.pi * rng.uniform(3, 7) * t + ph))
        out += a * np.exp(-6.91 * t / t60) * np.sin(2 * np.pi * np.cumsum(fm) / SR + ph)
    return out


def ring(drive, tones):
    """A body driven by a signal: one two-pole filter a tone."""
    out = np.zeros(len(drive))
    for f, t60, a in tones:
        r = np.exp(-6.91 / (t60 * SR))
        w = 2 * np.pi * f / SR
        out += a * lfilter([1.0 - r], [1.0, -2 * r * np.cos(w), r * r], drive) * 2.0 * np.sin(w)
    return out


def fade(x, a=0.002, b=0.03):
    n, m = min(sec(a), len(x) // 2), min(sec(b), len(x) // 2)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[len(x) - m:] *= np.linspace(1, 0, m) ** 2
    return x


def room(x, rng, size=1.0, wet=0.35, tail=1.6, dark=2600):
    """The hole's answer: a few early walls 30 to 60 m off and a dark, long tail."""
    n = sec(tail)
    t = np.arange(n) / SR
    h = low(noise(n, rng) * np.exp(-6.91 * t / tail), dark)
    h[: sec(0.03 * size)] *= 0.15
    for d in (0.09, 0.17, 0.21, 0.33):
        h[sec(d * size)] += 3.0 * rng.uniform(0.5, 1.0)
    h /= np.sqrt((h ** 2).sum())
    y = fftconvolve(x, h)[: len(x) + n]
    dry = np.concatenate([x, np.zeros(len(y) - len(x))])
    return dry + wet * y * (np.sqrt((x ** 2).mean()) / (np.sqrt((y ** 2).mean()) + 1e-9))


def put(out, x, at, gain=1.0):
    i = sec(at)
    n = min(len(x), len(out) - i)
    if n > 0:
        out[i:i + n] += gain * x[:n]


def stone(rng, size):
    """A stone on stone: size 0 (a pebble) to 1 (a block)."""
    f = 3800.0 * (0.10 ** size) * rng.uniform(0.85, 1.2)
    n = sec(0.05 + 0.45 * size)
    x = modes(n, [(f, 0.018 + 0.09 * size, 1.0), (f * 1.52, 0.014 + 0.06 * size, 0.7), (f * 2.31, 0.010 + 0.04 * size, 0.5), (f * 3.4, 0.008, 0.3)], rng)
    c = noise(n, rng) * np.exp(-np.arange(n) / SR / (0.0025 + 0.010 * size))
    x += 0.9 * band(c, 300 + 1500 * (1 - size), 9000 - 4500 * size)
    if size > 0.45:
        x += 1.3 * size * modes(n, [(62 * rng.uniform(0.9, 1.1), 0.30, 1.0), (97, 0.2, 0.5)], rng)
    return x


def gravel(rng, length, rate, lo, hi, env):
    """Stones that patter: rate a second, sizes lo..hi, env(t) how much of it."""
    out = np.zeros(sec(length))
    t = 0.0
    while t < length:
        k = max(env(t), 0.15)
        t += rng.exponential(1.0 / (rate * k))
        k = max(env(min(t, length)), 0.02)
        if t < length:
            s = lo + (hi - lo) * rng.random() ** 2.5
            put(out, stone(rng, s), t, (0.12 + 0.9 * s) * rng.uniform(0.3, 1.0) * (0.4 + 0.6 * k))
    return out


def jerks(rng, n, rate, uneven=0.5):
    """Stick and slip: small steps whose number a second follows rate(t)."""
    out = np.zeros(n)
    i = 0.0
    while i < n:
        r = rate(i / SR)
        i += SR / max(r, 1.0) * (1.0 + uneven * rng.uniform(-1, 1))
        if i < n:
            out[int(i)] = rng.uniform(0.5, 1.0) * (1 if rng.random() < 0.8 else -1)
    return out


BOX = [(58, 0.9, 1.0), (83, 0.8, 0.9), (127, 0.7, 0.8), (171, 0.7, 0.8), (236, 0.55, 0.7), (318, 0.5, 0.55), (447, 0.4, 0.45), (612, 0.35, 0.35), (890, 0.28, 0.25), (1310, 0.2, 0.16), (2050, 0.12, 0.10)]


def groan(seed, length, base, bend):
    rng = np.random.default_rng(seed)
    n = sec(length)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 0.7 * (0.55 + 0.45 * low(noise(n, rng), 2.2) / 0.006 * 0.25).clip(0.1, 1.6)
    path = lambda s: base * (1.0 + bend * np.sin(np.pi * s / length) + 0.10 * np.sin(2 * np.pi * 0.9 * s + seed))
    d = jerks(rng, n, path, 0.10) + 0.35 * jerks(rng, n, lambda s: 2.02 * path(s), 0.25)
    x = ring(d, [(f * rng.uniform(0.96, 1.04), q, a) for f, q, a in BOX])
    x = x * env / np.abs(x).max()
    x += 0.10 * band(noise(n, rng), 900, 5200) * env * (np.abs(low(d, 40)) / (np.abs(low(d, 40)).max() + 1e-9)) ** 0.5
    # a rivet or a panel gives now and then
    for _ in range(rng.integers(2, 5)):
        put(x, modes(sec(0.5), [(410, 0.25, 1), (733, 0.2, 0.8), (1180, 0.15, 0.6), (1930, 0.1, 0.4)], rng), rng.uniform(0.15, 0.8) * length, rng.uniform(0.10, 0.28))
    # and what lies under it moves
    y = gravel(rng, length, 26, 0.02, 0.5, lambda s: np.sin(np.pi * min(max(s / length, 0), 1)) ** 2)
    return room(x + 0.30 * y / (np.abs(y).max() + 1e-9), rng, wet=0.30)


def bell(rng):
    """The bus's bell: a small gong struck once by an electric hammer."""
    n = sec(2.6)
    f = 1568.0
    x = modes(n, [(f, 1.9, 1.0), (f * 1.004, 1.7, 0.6), (f * 2.41, 0.9, 0.55), (f * 3.93, 0.5, 0.35), (f * 5.38, 0.3, 0.22), (f * 0.503, 0.6, 0.18)], rng)
    x[: sec(0.02)] += 0.5 * band(noise(sec(0.02), rng) * np.linspace(1, 0, sec(0.02)) ** 3, 2500, 9000)
    put(x, modes(sec(0.05), [(220, 0.04, 1), (510, 0.03, 0.6)], rng), 0.0, 0.25)
    return x


def crash(rng):
    """From 90 m below: first the thud, then the tearing, then what falls after it. The air has taken the top off."""
    out = np.zeros(sec(7.0))
    boom = modes(sec(2.6), [(31, 1.6, 1.0), (47, 1.3, 0.9), (68, 1.0, 0.7), (104, 0.7, 0.4)], rng) + 0.8 * low(noise(sec(2.6), rng) * np.exp(-np.arange(sec(2.6)) / SR / 0.22), 240)
    put(out, boom, 0.05, 1.0)
    for at, g, pitch in ((0.0, 0.8, 1.0), (0.14, 0.5, 1.3), (0.33, 0.6, 0.8), (0.62, 0.35, 1.1), (1.05, 0.25, 0.9), (1.7, 0.16, 1.2)):
        n = sec(1.5)
        d = noise(n, rng) * np.exp(-np.arange(n) / SR / rng.uniform(0.05, 0.16))
        put(out, ring(d, [(f * pitch, q * 0.9, a) for f, q, a in BOX]) * 9.0, at, g)
        put(out, band(d, 200, 2600) * 0.5, at, g)
    glass = np.zeros(sec(1.6))
    for _ in range(170):
        t = min(rng.exponential(0.28), 1.5)
        f = rng.uniform(2300, 7800)
        put(glass, modes(sec(0.09), [(f, 0.05, 1.0), (f * 1.71, 0.03, 0.5)], rng), t, rng.uniform(0.1, 0.6))
    put(out, glass, 0.08, 0.10)
    put(out, gravel(rng, 5.5, 34, 0.1, 0.9, lambda s: np.exp(-s / 1.4)), 0.7, 0.35)
    return low(room(out, rng, size=1.6, wet=0.9, tail=3.2, dark=900), 1900)


def rope_stroke(seed):
    """Two gloves take rope through a pulley: cloth, the sheave's ticking, the sheath over the wheel."""
    rng = np.random.default_rng(seed)
    n = sec(0.72)
    t = np.arange(n) / SR
    env = np.interp(t, [0, 0.06, 0.30, 0.52, 0.72], [0, 0.7, 1.0, 0.55, 0])
    x = 0.55 * band(noise(n, rng), 700, 4200) * env * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t * (1 + 0.2 * t)))
    for k in range(9):
        put(x, modes(sec(0.05), [(1450, 0.02, 1), (2700, 0.015, 0.7), (520, 0.03, 0.5)], rng), 0.05 + 0.062 * k * rng.uniform(0.92, 1.08), rng.uniform(0.05, 0.14))
    x += 0.35 * band(noise(n, rng), 120, 420) * env ** 2
    creak = ring(jerks(rng, n, lambda s: 70 + 90 * s, 0.15), [(340, 0.05, 1), (690, 0.04, 0.8), (1240, 0.03, 0.5)])
    return x + 0.35 * env * creak / (np.abs(creak).max() + 1e-9)


def clamp(rng):
    """The toothed cam bites and takes the weight."""
    x = np.zeros(sec(0.42))
    put(x, modes(sec(0.2), [(2350, 0.05, 1), (3720, 0.04, 0.8), (5600, 0.03, 0.5), (980, 0.06, 0.5)], rng), 0.0, 0.7)
    put(x, modes(sec(0.2), [(1900, 0.07, 1), (3100, 0.05, 0.7), (640, 0.09, 0.6)], rng), 0.055, 0.55)
    put(x, 0.4 * band(noise(sec(0.16), rng) * np.linspace(1, 0, sec(0.16)) ** 2, 300, 1500), 0.07)
    return x


def slip(rng):
    n = sec(0.55)
    t = np.arange(n) / SR
    env = np.interp(t, [0, 0.03, 0.28, 0.33, 0.55], [0, 1, 0.8, 0.1, 0])
    x = band(noise(n, rng), 1200, 6800) * env * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * (95 - 60 * t) * t)))
    put(x, clamp(rng), 0.29, 1.1)
    return x


def caught(rng):
    """The stretcher's rail against something that stands fast."""
    x = np.zeros(sec(0.9))
    put(x, modes(sec(0.8), [(142, 0.25, 1), (268, 0.22, 0.8), (517, 0.3, 0.6), (904, 0.28, 0.4), (1630, 0.2, 0.25)], rng), 0.0, 1.0)
    put(x, low(noise(sec(0.1), rng) * np.linspace(1, 0, sec(0.1)) ** 2, 900), 0.0, 1.2)
    n = sec(0.4)
    put(x, 0.4 * ring(jerks(rng, n, lambda s: 48, 0.3), [(230, 0.09, 1), (610, 0.07, 0.8), (1130, 0.05, 0.5)]) * 20 * np.linspace(1, 0, n), 0.12)
    return x


def loop(x, over=0.35):
    """Closes a sound on itself: its end is laid under its beginning."""
    k = sec(over)
    y = x[:-k].copy()
    w = np.linspace(0, 1, k)
    y[:k] = x[:k] * np.sqrt(w) + x[-k:] * np.sqrt(1 - w)
    return y


def scrape(rng):
    """A plastic stretcher over rubber floor and grit, for as long as it moves."""
    n = sec(3.4)
    x = 0.6 * band(noise(n, rng), 260, 2600) * (0.75 + 0.5 * low(noise(n, rng), 9) / 0.013).clip(0.2, 1.7)
    x += 0.35 * low(noise(n, rng), 170)
    d = jerks(rng, n, lambda s: 105 + 30 * np.sin(2 * np.pi * s / 1.525), 0.5)
    x += 6.0 * ring(d, [(410, 0.05, 1), (760, 0.04, 0.7), (1290, 0.03, 0.5)])
    x += 0.5 * gravel(rng, 3.4, 30, 0.0, 0.25, lambda s: 1.0)
    return loop(x)


def hum(rng):
    """Old tubes: the choke at 100 Hz and its overtones, one of them ticking, and steel that cools."""
    n = sec(6.4)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * 100 * k * t + k) for k, a in ((1, 1.0), (2, 0.55), (3, 0.30), (4, 0.30), (6, 0.12), (8, 0.06)))
    x = x * (1 + 0.05 * low(noise(n, rng), 3) / 0.007) * 0.10
    x += 0.02 * band(noise(n, rng), 3000, 9000)
    for at in np.cumsum(rng.uniform(0.35, 1.3, 7)):
        put(x, modes(sec(0.12), [(2900, 0.03, 1), (4700, 0.02, 0.6)], rng), min(at, 5.6), rng.uniform(0.02, 0.06))
    y = loop(x, 0.4)
    return y


def squeeze(rng):
    """A jacket and a harness over a sill with glass in it."""
    n = sec(2.2)
    t = np.arange(n) / SR
    env = np.interp(t, [0, 0.2, 0.7, 1.1, 1.6, 2.2], [0, 0.8, 0.35, 1.0, 0.4, 0])
    x = 0.5 * band(noise(n, rng), 500, 5200) * env * (0.6 + 0.8 * np.abs(low(noise(n, rng), 12)) / 0.016).clip(0.2, 1.8)
    for _ in range(46):
        at = abs(rng.normal(0.95, 0.45))
        f = rng.uniform(2600, 7600)
        put(x, modes(sec(0.07), [(f, 0.03, 1), (f * 1.63, 0.02, 0.6)], rng), min(at, 2.0), rng.uniform(0.02, 0.13))
    for at in (0.42, 0.98, 1.52):
        put(x, modes(sec(0.2), [(1850, 0.09, 1), (3240, 0.07, 0.7), (5100, 0.05, 0.4)], rng), at, 0.10)
    put(x, low(noise(sec(0.25), rng) * np.linspace(1, 0, sec(0.25)) ** 2, 260), 1.55, 1.6)
    return x


def whoosh(rng):
    """A block that falls past one's head a metre away, from the moment it is level: air, no tone. The high part goes first, the dull one stays behind."""
    n = sec(1.1)
    t = np.arange(n) / SR
    v, miss, level = 19.0, 1.1, 0.06
    d = np.sqrt(miss ** 2 + (v * (t - level)) ** 2)
    near = miss / d
    turn = 1.0 + 0.30 * np.sin(2 * np.pi * 11.0 * t + 0.7) + 0.16 * np.sin(2 * np.pi * 26.0 * t)      # it tumbles
    x = np.zeros(n)
    for f, gain in ((95, 1.2), (190, 1.1), (360, 1.0), (680, 0.72), (1250, 0.42), (2400, 0.20), (4600, 0.07)):
        behind = np.where(t > level, np.exp(-(t - level) * (f / 420.0) ** 0.8), 1.0)
        x += gain * band(noise(n, rng), f / 1.45, f * 1.45) * near ** (1.1 + 0.25 * (f / 700.0) ** 0.5) * behind
    x = x * turn.clip(0.3, 1.6)
    return room(x, rng, size=1.3, wet=0.16, tail=1.4, dark=1700)


def write(folder, name, x, peak=-3.0):
    x = high(x, 24)
    x = fade(x) if name not in ("S_TD_Haul_Scrape", "S_TD_Bus_Hum") else x
    x = x / np.abs(x).max() * 10 ** (peak / 20.0)
    with wave.open(os.path.join(folder, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    return name, len(x) / SR, 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "export", "audio", "bus")
    os.makedirs(folder, exist_ok=True)
    g = np.random.default_rng
    done = []
    for i in range(3):
        done.append(write(folder, "S_TD_Haul_Stroke_%02d" % (i + 1), rope_stroke(11 + i), -9))
    done.append(write(folder, "S_TD_Haul_Clamp", clamp(g(21)), -8))
    done.append(write(folder, "S_TD_Haul_Slip", slip(g(22)), -5))
    done.append(write(folder, "S_TD_Haul_Caught", caught(g(23)), -4))
    done.append(write(folder, "S_TD_Haul_Scrape", scrape(g(24)), -9))
    for i, (ln, rate) in enumerate(((2.4, 15), (3.1, 20), (2.7, 27))):
        r = g(31 + i)
        done.append(write(folder, "S_TD_Rock_Trickle_%02d" % (i + 1), room(gravel(r, ln, rate, 0.0, 0.30, lambda s, L=ln: np.exp(-((s - 0.35 * L) / (0.33 * L)) ** 2)), r, wet=0.25), -8))
    for i, s in enumerate((0.42, 0.62, 0.80, 1.0)):
        r = g(41 + i)
        x = np.zeros(sec(1.3))
        put(x, stone(r, s), 0.0, 1.0)
        put(x, stone(r, s * 0.8), 0.11 + 0.05 * i, 0.35)
        put(x, gravel(r, 1.1, 40, 0.0, 0.3, lambda q: np.exp(-q / 0.3)), 0.03, 0.30)
        done.append(write(folder, "S_TD_Rock_Knock_%02d" % (i + 1), room(x, r, wet=0.45), -3))
    for i, (ln, base, bend) in enumerate(((2.3, 46, 0.55), (3.2, 33, 0.9), (2.7, 64, -0.35))):
        done.append(write(folder, "S_TD_Bus_Groan_%02d" % (i + 1), groan(51 + i, ln, base, bend), -3))
    done.append(write(folder, "S_TD_Bus_Bell", bell(g(61)), -9))
    done.append(write(folder, "S_TD_Bus_Crash", crash(g(62)), -2))
    done.append(write(folder, "S_TD_Bus_Hum", hum(g(63)), -16))
    done.append(write(folder, "S_TD_Squeeze", squeeze(g(64)), -9))
    done.append(write(folder, "S_TD_Rock_Whoosh", whoosh(g(65)), -4))
    for n, s, r in done:
        print("%-26s %5.2f s  %6.1f dB rms" % (n, s, r))


if __name__ == "__main__":
    main()
