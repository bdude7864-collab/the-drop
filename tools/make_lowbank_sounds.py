"""THE DROP - the sounds of mission 2.4 in Old Low Bank, all of them made here (no recordings).

    python tools/make_lowbank_sounds.py [out_dir]          -> export/audio/lowbank/S_TD_LowBank_*.wav, 48 kHz mono, 16 bit

Three keys of a harmonium that has not been played for 130 years and a fourth that has no reed left (F, E, D and the A below: the drop), what knocks under the chapel's
floor, a small camera, chalk on a tarred wall, boards that come off their nails, and a door that the damp has held shut.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "lowbank")
R = np.random.default_rng(2400)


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


def save(name, x, peak=0.7):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    n = int(0.012 * SR)
    x[-n:] *= np.linspace(1, 0, n)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, "S_TD_LowBank_%s.wav" % name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-10s %.2f s" % (name, len(x) / SR))


def key_thump(sec=0.25):
    return band(noise(sec), 90, 900) * np.exp(-t(sec) / 0.018) + 0.7 * ring(sec, ((132, 1.0), (241, 0.5), (410, 0.25)), 0.035)


def reed(f, sec=2.3, flat=-14.0, sick=1.0):
    """Two free reeds that are no longer quite the same, a bellows that needs a moment, and air that goes past them."""
    x = t(sec)
    air = np.clip(x / 0.16, 0, 1) ** 1.6 * np.clip((sec - x) / 0.55, 0, 1) ** 1.3
    # the pitch comes up from below as the reed begins to speak, sags as the bellows empties, and shivers a little
    cents = flat - 55 * np.exp(-x / 0.055) - 38 * np.clip((x - sec + 0.7) / 0.7, 0, 1) ** 2 + sick * (3.5 * np.sin(2 * np.pi * 4.7 * x) + 2.5 * np.sin(2 * np.pi * 1.3 * x + 1))
    out = np.zeros_like(x)
    for detune, loud in ((0.0, 1.0), (9.0, 0.55)):
        ph = 2 * np.pi * np.cumsum(f * 2 ** ((cents + detune) / 1200)) / SR
        for h in range(1, 19):
            a = 1.0 / h ** 0.85 * (1.0 if h % 2 else 0.62) * np.exp(-((h * f) / 3400) ** 2)
            speaks = np.clip((x - 0.012 * h) / 0.12, 0, 1)
            out += loud * a * speaks * np.sin(h * ph + 0.7 * h)
    out *= air * (1 + 0.05 * band(noise(sec), None, 9) * 12)
    wind = band(noise(sec), 700, 5200) * air * 0.10 + band(noise(sec), 180, 600) * air * 0.10
    y = out / (np.max(np.abs(out)) + 1e-9) + wind
    put(y, key_thump(), 0.0, 0.16)
    return y


def harmonium():
    for i, f in enumerate((349.23, 329.63, 293.66), 1):
        save("Note_%d" % i, chapel(reed(f, 2.2 if i < 3 else 3.0)), 0.52)
    # the low A: the key goes down, the pallet opens, and there is only breath
    sec = 2.0
    x = t(sec)
    air = np.clip(x / 0.12, 0, 1) * np.exp(-x / 0.75)
    y = (band(noise(sec), 260, 1500) * 0.8 + band(noise(sec), 2500, 7000) * 0.25) * air * (1 + 0.35 * np.sin(2 * np.pi * 11 * x) * np.exp(-x / 0.4))
    y += 0.16 * air * band(np.sign(np.sin(2 * np.pi * 211 * x)) * R.uniform(0, 1, len(x)), 150, 900)
    put(y, key_thump(), 0.0, 2.6)
    save("Dead", chapel(y), 0.34)


def knock():
    """Through ten metres of ground: no top, a body one feels, and the dust that comes loose."""
    sec = 1.5
    y = ring(sec, ((47, 1.0), (71, 0.8), (113, 0.45), (168, 0.18)), 0.16)
    y[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    put(y, band(noise(0.2), 60, 420) * np.exp(-t(0.2) / 0.016), 0.0, 0.9)
    put(y, band(noise(0.9), 1500, 6000) * np.exp(-t(0.9) / 0.25) * (R.uniform(0, 1, int(0.9 * SR)) > 0.985), 0.12, 0.35)
    save("Knock", chapel(y, wet=0.34, rt=2.4, tail=2.2, bright=900), 0.86)


def shutter():
    sec = 0.34
    y = np.zeros(int(sec * SR))
    for at, g in ((0.0, 1.0), (0.085, 0.75)):
        put(y, band(noise(0.03), 2400, 9500) * np.exp(-t(0.03) / 0.0024), at, g)
        put(y, ring(0.05, ((2900, 0.5), (4700, 0.3), (7300, 0.15)), 0.006), at + 0.001, 0.6 * g)
    x = t(0.16)
    put(y, band(np.sign(np.sin(2 * np.pi * (310 + 900 * x) * x)), 500, 4200) * np.sin(np.pi * x / 0.16), 0.11, 0.10)
    save("Shutter", y, 0.42)


def chalk():
    for i in range(1, 4):
        sec = R.uniform(0.17, 0.24)
        x = t(sec)
        grain = np.interp(x, np.arange(0, sec + 0.004, 0.0035), R.uniform(0.15, 1.0, len(np.arange(0, sec + 0.004, 0.0035))))
        y = band(noise(sec), 1300, 6800) * grain * np.sin(np.pi * np.clip(x / sec, 0, 1)) ** 0.5
        y = np.concatenate([y, np.zeros(int(0.1 * SR))])
        put(y, ring(0.08, ((620, 1.0), (1240, 0.4)), 0.012), 0.0, 1.0)
        save("Chalk_%d" % i, chapel(y, wet=0.08, rt=0.5, tail=0.4), 0.42)


def board():
    """Three nails let go, one after the other, and the plank is off."""
    sec = 1.25
    y = np.zeros(int(sec * SR))
    for at, f in ((0.02, 640), (0.26, 820), (0.47, 560)):
        n = 0.24
        x = t(n)
        # wood that lets go of iron squeals in jerks
        jerk = (np.sin(2 * np.pi * R.uniform(38, 60) * x) > R.uniform(-0.4, 0.2, len(x)) * 0 - 0.1).astype(float)
        s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * x / n) + 60 * R.normal(0, 1, len(x)).cumsum() / np.sqrt(len(x))) / SR)
        s = band(np.tanh(2.5 * s) * band(jerk, None, 900), 400, 7000)
        put(y, s * np.sin(np.pi * x / n) ** 0.7, at, 0.55)
        put(y, band(noise(0.09), 300, 5000) * np.exp(-t(0.09) / 0.012), at + 0.2, 0.9)
    put(y, ring(0.5, ((118, 1.0), (203, 0.7), (331, 0.45), (547, 0.2)), 0.09), 0.70, 1.5)
    put(y, band(noise(0.2), 200, 3500) * np.exp(-t(0.2) / 0.02), 0.70, 1.1)
    save("Board", chapel(y, wet=0.14, rt=0.9, tail=0.8), 0.66)


def door():
    """A bar in the gap, the frame lets go of the wood, and it drags over grit."""
    sec = 2.5
    y = np.zeros(int(sec * SR))
    x = t(0.75)
    creak = np.zeros_like(x)
    p = 0.0
    while p < 0.7:
        put(creak, ring(0.05, ((R.uniform(260, 330), 1.0), (R.uniform(610, 700), 0.6), (1450, 0.2)), 0.010), p, 0.3 + p)
        p += R.uniform(0.012, 0.03) * (1.25 - p)
    put(y, creak, 0.0, 0.8)
    put(y, band(noise(0.35), 120, 5200) * np.exp(-t(0.35) / 0.03), 0.74, 2.0)
    put(y, ring(0.7, ((74, 1.0), (127, 0.8), (246, 0.5), (420, 0.2)), 0.13), 0.74, 2.2)
    g = 1.25
    x = t(g)
    drag = band(noise(g), 250, 2600) * (0.35 + 0.65 * np.interp(x, np.arange(0, g + 0.05, 0.04), R.uniform(0, 1, len(np.arange(0, g + 0.05, 0.04))))) * np.sin(np.pi * x / g) ** 0.8
    put(y, drag, 0.95, 0.55)
    save("Door", chapel(y, wet=0.18, rt=0.9, tail=0.9), 0.7)


if __name__ == "__main__":
    harmonium()
    knock()
    shutter()
    chalk()
    board()
    door()
