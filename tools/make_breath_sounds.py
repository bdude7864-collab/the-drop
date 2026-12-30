"""THE DROP - Eli's own breath when he is frightened, as he hears it himself: fast, through the open mouth, unsteady. Made of noise that is
shaped like a throat and a mouth shape it (there are no recordings yet; a real one takes this file's place under the same name).

    python tools/make_breath_sounds.py [folder]      writes S_TD_Eli_BreathScared.wav (mono, 44.1 kHz, loops) into export/audio
"""
import os
import sys
import wave

import numpy as np

RATE, SIZE, HOP = 44100, 1024, 256
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
rng = np.random.default_rng(12)


def bump(f, at, wide, high):
    return high * np.exp(-((f - at) / wide) ** 2)


def mouth(f, out, tight):
    """How strongly each frequency comes through: breathing in is thinner and higher, breathing out opens lower and darker."""
    if out:
        s = bump(f, 430 + 60 * tight, 210, 1.0) + bump(f, 1180 + 160 * tight, 330, 0.72) + bump(f, 2450, 520, 0.34) + bump(f, 3600, 800, 0.16)
        s += 0.10 * np.exp(-f / 2600.0)
    else:
        s = bump(f, 620 + 80 * tight, 240, 0.42) + bump(f, 1720 + 220 * tight, 430, 0.80) + bump(f, 2900 + 200 * tight, 620, 0.62) + bump(f, 4700, 1100, 0.30)
        s += 0.06 * np.exp(-f / 5200.0)
    return s * (1 - np.exp(-(f / 170.0) ** 2))


def swell(u, rise, fall):
    """The loudness of one breath, u from 0 to 1."""
    a = np.clip(u / rise, 0, 1)
    b = np.clip((1 - u) / fall, 0, 1)
    return (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))


def shaped(seconds, spectrum):
    """Noise through a filter that changes from moment to moment: spectrum(t, f)."""
    n = int(seconds * RATE) + SIZE
    x = rng.normal(size=n)
    win = np.hanning(SIZE + 1)[:-1]
    f = np.fft.rfftfreq(SIZE, 1 / RATE)
    y, norm = np.zeros(n), np.zeros(n)
    for i in range(0, n - SIZE, HOP):
        y[i:i + SIZE] += np.fft.irfft(np.fft.rfft(x[i:i + SIZE] * win) * spectrum((i + SIZE / 2) / RATE, f)) * win
        norm[i:i + SIZE] += win * win
    return (y / np.maximum(norm, 0.05))[:int(seconds * RATE)]


def main():
    # five breaths, none like the other: in, a catch, out, and a moment before the next. One swallow in the middle of it all.
    plan, t = [], 0.06
    for i in range(5):
        q = rng.uniform(-1, 1, 6)
        into, hold, out, rest = 0.50 + 0.06 * q[0], 0.05 + 0.02 * q[1], 0.56 + 0.08 * q[2], 0.17 + 0.05 * q[3]
        if i == 3:                                      # he catches himself, holds it for a moment and lets it go with a shudder
            into, hold, out, rest = 0.62, 0.34, 0.86, 0.22
        plan.append((t, into, False, 0.62 + 0.10 * q[4], q[5]))
        plan.append((t + into + hold, out, True, (0.92 if i != 3 else 1.0) + 0.10 * q[5], q[4]))
        t += into + hold + out + rest
    total = t + 0.05

    def spectrum(s, f):
        v = np.zeros_like(f)
        for at, last, out, loud, tight in plan:
            u = (s - at) / last
            if 0 < u < 1:
                e = swell(u, 0.30, 0.42) if not out else swell(u, 0.13, 0.62)
                shudder = 1 - (0.30 if out else 0.16) * (0.5 + 0.5 * np.sin(2 * np.pi * (6.8 + 0.6 * tight) * s + 3 * tight)) * min(1.0, 1.6 * u)
                v += loud * e * shudder * mouth(f, out, tight + 0.5 * (u - 0.5))
        return v
    y = shaped(total, spectrum)
    y += 0.0012 * rng.normal(size=len(y))               # the room round it, so that the pauses are not dead
    # a little voice in the way out: the throat is tight
    s = np.arange(len(y)) / RATE
    for at, last, out, loud, tight in plan:
        if out:
            u = (s - at) / last
            e = np.where((u > 0) & (u < 1), swell(np.clip(u, 0, 1), 0.10, 0.80), 0) * np.exp(-3.2 * np.clip(u, 0, 1))
            pitch = 128 * (1 + 0.05 * tight) * (1 - 0.10 * np.clip(u, 0, 1)) * (1 + 0.012 * np.sin(2 * np.pi * 7.1 * s))
            ph = 2 * np.pi * np.cumsum(pitch) / RATE
            y += 0.020 * loud * e * sum(np.sin(k * ph + k) * a for k, a in ((1, 0.5), (2, 0.8), (3, 1.0), (4, 0.6), (5, 0.35), (7, 0.2)))
    k = int(0.03 * RATE)                                # the two ends meet
    y[:k] = y[:k] * np.linspace(0, 1, k) + y[-k:] * np.linspace(1, 0, k)
    y = y[:-k]
    y = np.tanh(y / np.percentile(np.abs(y), 99.5) * 0.8)
    y *= 0.70 / np.abs(y).max()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "S_TD_Eli_BreathScared.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print("%s %.2f s, five breaths, loudness %.3f" % (path, len(y) / RATE, float(np.sqrt((y ** 2).mean()))))


if __name__ == "__main__":
    main()
