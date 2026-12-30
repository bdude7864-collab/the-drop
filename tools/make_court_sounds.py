"""THE DROP - stand-in sounds for mission 1.3 "Halloran Court", made from scratch: no recordings, no samples.

  python tools/make_court_sounds.py [out_dir]        -> export/audio/court/S_TD_*.wav (48 kHz, 16 bit, mono: they are 3D sounds)

  S_TD_Knock_Pipe        three knocks and three again on a radiator pipe, through the building
  S_TD_Arc_01..03        a torn cable popping: a snap, a buzz at twice the mains frequency, a sizzle that dies
  S_TD_Gas_Hiss          mains gas out of a torn pipe, an 8 s loop without a seam
  S_TD_Block_Groan_01..02  the block creeping: concrete and steel sticking and slipping, a crack or two, grit running down
  S_TD_Wood_Bang         a wardrobe coming down 12 cm onto a wooden block
  S_TD_Stretcher_Knock   an alloy stretcher against brick

Every sound is a set of struck resonances (modes) and filtered noise. Peak -1 dBFS for the short ones; the hiss sits at
-24 LUFS-ish (RMS) and is meant to be turned down in the engine.
"""
import os
import sys
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "court")


def t_(sec):
    return np.arange(int(sec * SR)) / SR


def band(x, lo, hi, slope=1.0):
    """Zero-phase band-pass with soft shoulders (slope in octaves)."""
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    f[0] = 1e-3
    g = np.ones_like(f)
    if lo:
        g *= 1.0 / (1.0 + (lo / f) ** (4.0 / slope))
    if hi:
        g *= 1.0 / (1.0 + (f / hi) ** (4.0 / slope))
    y = np.fft.irfft(np.fft.rfft(x) * g, len(x))
    j = min(len(y) // 5, SR // 20)
    y[-j:] *= np.linspace(1, 0, j)
    return y


def modes(sec, parts, seed=0):
    """Sum of decaying partials: (Hz, seconds to fall 60 dB, level)."""
    r = np.random.default_rng(seed)
    t = t_(sec)
    y = np.zeros_like(t)
    for f, t60, a in parts:
        y += a * np.exp(-6.91 * t / t60) * np.sin(2 * np.pi * f * t + r.uniform(0, 2 * np.pi))
    i, j = int(0.0006 * SR), len(y) // 5
    y[:i] *= np.linspace(0, 1, i)
    y[-j:] *= np.linspace(1, 0, j)
    return y


def add(y, x, at, g=1.0):
    i = int(at * SR)
    n = min(len(x), len(y) - i)
    if n > 0:
        y[i:i + n] += g * x[:n]
    return y


def room(y, sec, lo, hi, wet, seed=1):
    """A short, dull tail: noise that decays, band-limited."""
    r = np.random.default_rng(seed)
    n = int(sec * SR)
    ir = band(r.normal(size=n) * np.exp(-6.91 * np.arange(n) / n), lo, hi)
    ir /= np.sqrt(np.sum(ir ** 2))
    size = len(y) + n
    out = np.fft.irfft(np.fft.rfft(y, size) * np.fft.rfft(ir, size), size)
    return np.concatenate([y, np.zeros(n)]) * (1 - wet) + out * wet


def fade(y, a=0.002, b=0.05):
    y = y.copy()
    i, j = int(a * SR), int(b * SR)
    y[:i] *= np.linspace(0, 1, i)
    y[-j:] *= np.linspace(1, 0, j) ** 2
    return y


def save(name, y, peak=-1.0, rms=None):
    y = y - np.mean(y)
    y *= 10 ** (rms / 20.0) / (np.sqrt(np.mean(y ** 2)) + 1e-12) if rms is not None else 10 ** (peak / 20.0) / np.max(np.abs(y))
    y = np.clip(y, -0.98, 0.98)
    os.makedirs(OUT, exist_ok=True)
    r = np.random.default_rng(7)
    d = (y * 32767 + r.uniform(-0.5, 0.5, len(y)) + r.uniform(-0.5, 0.5, len(y))).astype(np.int16)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.tobytes())
    print("%-24s %5.2f s  peak %5.1f dB  rms %5.1f dB" % (name, len(y) / SR, 20 * np.log10(np.max(np.abs(y))), 20 * np.log10(np.sqrt(np.mean(y ** 2)))))


def knocks():
    # a 15 mm steel heating pipe fixed every metre or so: bending modes of a clamped bar go as 1, 2.76, 5.40, 8.93
    r = np.random.default_rng(3)
    y = np.zeros(int(5.2 * SR))
    at = 0.15
    for k in range(6):
        hard = r.uniform(0.75, 1.0) * (1.0 if k % 3 else 1.12)
        f0 = 412 * r.uniform(0.997, 1.003)
        parts = [(f0 * m, d, a * hard ** (0.4 * i)) for i, (m, d, a) in enumerate(
            ((1.0, 0.85, 1.0), (2.76, 0.55, 0.75), (5.40, 0.32, 0.42), (8.93, 0.18, 0.2), (13.3, 0.09, 0.1), (0.31, 0.25, 0.35)))]
        hit = modes(1.0, parts, seed=20 + k)
        hit += 0.5 * band(r.normal(size=len(hit)) * np.exp(-t_(1.0) / 0.004), 900, 6000)
        add(y, hit, at, hard)
        at += r.uniform(0.43, 0.50) + (0.95 if k == 2 else 0.0)
    y = room(y, 0.9, 180, 2400, 0.45)
    save("S_TD_Knock_Pipe", fade(band(y, 120, 5200), b=0.3), peak=-3.0)


def arcs():
    for n, (sec, seed, buzz) in enumerate(((0.42, 11, 0.16), (0.75, 12, 0.34), (0.30, 13, 0.07)), 1):
        r = np.random.default_rng(seed)
        t = t_(sec)
        noise = r.normal(size=len(t))
        snap = band(noise, 1500, 16000) * np.exp(-t / 0.0035)
        gate = np.maximum(0.0, np.abs(np.sin(2 * np.pi * 50.0 * t)) - 0.45) ** 1.5 * (t < buzz) * r.uniform(0.6, 1.0, 1 + int(sec * 100)).repeat(SR // 100)[: len(t)]
        fizz = band(r.normal(size=len(t)), 2500, 14000) * gate * 1.6
        hum = band(np.sign(np.sin(2 * np.pi * 100.0 * t)), 90, 2200) * (t < buzz) * 0.25
        spit = np.zeros_like(t)
        for _ in range(int(16 * sec / 0.4)):
            add(spit, modes(0.02, ((r.uniform(3000, 9000), 0.012, 1.0),), seed=int(r.integers(1e6))), r.uniform(0.02, sec * 0.8), 0.35 * r.uniform(0.2, 1.0))
        spit *= np.exp(-t / (sec * 0.35))
        y = 1.4 * snap + fizz + hum + spit
        save("S_TD_Arc_%02d" % n, fade(room(y, 0.18, 300, 7000, 0.22, seed), b=0.08))


def hiss():
    n = int(8.0 * SR)
    r = np.random.default_rng(31)
    # built in the frequency domain on the loop's own length, so it has no seam
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f[0] = 1.0
    shape = 1.0 / (1.0 + (900.0 / f) ** 3) / (1.0 + (f / 9000.0) ** 3) * (1.0 + 1.6 * np.exp(-((np.log2(f / 3100.0)) / 0.22) ** 2) + 0.9 * np.exp(-((np.log2(f / 5600.0)) / 0.15) ** 2))
    y = np.fft.irfft(shape * np.exp(2j * np.pi * r.uniform(size=len(f))), n)
    t = t_(8.0)
    wob = sum(a * np.sin(2 * np.pi * k * t / 8.0 + p) for k, a, p in ((3, 0.05, 0.3), (7, 0.06, 1.9), (17, 0.04, 4.0), (29, 0.03, 2.2)))
    save("S_TD_Gas_Hiss", y / np.std(y) * (1.0 + wob), rms=-24.0)


def groans():
    for n, (sec, seed, f0) in enumerate(((6.5, 41, 46.0), (5.0, 42, 61.0)), 1):
        r = np.random.default_rng(seed)
        t = t_(sec)
        env = np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 1.4 * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * t + r.uniform(0, 6)))
        # stick-slip: a saw-like pull whose pitch sags as the load moves, irregular from pull to pull
        glide = f0 * (1.0 + 0.22 * np.sin(2 * np.pi * t / sec * 0.8 + 0.6) - 0.10 * t / sec)
        jitter = np.cumsum(r.normal(size=len(t))) / np.sqrt(SR) * 0.9
        ph = 2 * np.pi * np.cumsum(glide) / SR + jitter
        saw = ((ph / (2 * np.pi)) % 1.0) * 2 - 1
        body = np.zeros_like(t)
        for f, q, a in ((92, 9, 1.0), (147, 12, 0.7), (233, 15, 0.5), (318, 18, 0.3), (520, 22, 0.16), (790, 25, 0.08)):
            body += a * band(saw, f * (1 - 0.6 / q), f * (1 + 0.6 / q), slope=0.5)
        rumble = band(r.normal(size=len(t)), 22, 75) * 1.1
        y = (body / np.std(body) * 0.7 + rumble / np.std(rumble) * 0.5) * env
        for at in sorted(r.uniform(0.25 * sec, 0.8 * sec, 3 if n == 1 else 2)):       # a crack in the concrete
            c = band(r.normal(size=int(0.6 * SR)) * np.exp(-t_(0.6) / 0.018), 140, 5200) * 2.6 + modes(0.6, ((118, 0.4, 1.0), (205, 0.3, 0.7), (377, 0.2, 0.4)), int(at * 1000))
            add(y, c, at, r.uniform(0.6, 1.2))
        grit = np.zeros_like(t)                                                       # and what it lets go of
        for _ in range(220):
            at = sec * r.beta(3.5, 2.2)
            f = r.uniform(700, 4200)
            add(grit, modes(0.05, ((f, r.uniform(0.012, 0.05), 1.0), (f * 1.83, 0.02, 0.5)), int(r.integers(1e6))), min(at, sec - 0.06), 0.09 * r.uniform(0.15, 1.0))
        y = room(y + grit, 1.6, 40, 1600, 0.35, seed)
        save("S_TD_Block_Groan_%02d" % n, fade(band(y, 26, 7000), a=0.05, b=1.0), peak=-1.5)


def bangs():
    r = np.random.default_rng(51)
    wood = ((74, 0.22, 1.0), (128, 0.20, 0.9), (211, 0.16, 0.7), (346, 0.12, 0.45), (540, 0.08, 0.3), (905, 0.05, 0.18))
    y = np.zeros(int(1.1 * SR))
    for at, g in ((0.02, 1.0), (0.115, 0.28), (0.17, 0.12)):
        add(y, modes(0.8, [(f * r.uniform(0.98, 1.02), d, a) for f, d, a in wood], int(at * 1e4)) + 0.9 * band(r.normal(size=int(0.8 * SR)) * np.exp(-t_(0.8) / 0.009), 90, 3800), at, g)
    for k in range(9):       # doors, hangers and a drawer jump
        add(y, modes(0.12, ((r.uniform(900, 3600), 0.06, 1.0), (r.uniform(1800, 5200), 0.03, 0.5)), k + 60), r.uniform(0.03, 0.35), 0.10 * r.uniform(0.3, 1.0))
    save("S_TD_Wood_Bang", fade(room(y, 0.45, 80, 3000, 0.25, 5), b=0.2))
    y = np.zeros(int(1.3 * SR))
    tube = ((188, 0.5, 0.9), (517, 0.45, 1.0), (1013, 0.35, 0.6), (1672, 0.25, 0.35), (2480, 0.15, 0.2))
    for at, g in ((0.02, 1.0), (0.21, 0.35), (0.37, 0.15)):
        add(y, modes(0.9, [(f * r.uniform(0.99, 1.01), d, a) for f, d, a in tube], int(at * 1e4) + 9) + 1.1 * band(r.normal(size=int(0.9 * SR)) * np.exp(-t_(0.9) / 0.012), 120, 2600), at, g)
    save("S_TD_Stretcher_Knock", fade(room(y, 0.5, 100, 3500, 0.25, 6), b=0.2), peak=-2.0)


for job in (knocks, arcs, hiss, groans, bangs):
    job()
