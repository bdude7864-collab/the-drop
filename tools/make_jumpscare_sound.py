"""THE DROP - the sound when a Glim catches you. Synthesised: no recordings, nothing downloaded.

    python tools/make_jumpscare_sound.py   -> export/audio/S_TD_Glim_Jumpscare.wav (48 kHz, 16-bit stereo; numpy only)

It has to land in the first 50 ms and be wrong for a second after that:
  hit      a body slamming into you at the lens: a low thump, a broadband crack and a wet click of jaws.
  shriek   an animal voice pushed past breaking. A glottal pulse train gliding up then collapsing, with a subharmonic
           (the voice splitting, the way real screams do), shaped by moving vowel formants ("aah" opening wide),
           a raw hiss of breath on top and a distorted growl under it; jitter and slightly different voices in each ear.
  after    teeth chattering and a rattling inhale in the dark, all of it in a short cave reverb.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")


def spectral(x, gain):
    f = np.fft.rfftfreq(len(x), 1.0 / RATE)
    return np.fft.irfft(np.fft.rfft(x) * gain(np.maximum(f, 1e-3)), len(x))


def bp(lo, hi, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order)) / np.sqrt(1.0 + (f / hi) ** (2 * order))


def resonator(x, freq, bw):
    """Two-pole resonance whose centre can move (per-sample freq array): a formant."""
    y = np.zeros_like(x)
    r = np.exp(-np.pi * bw / RATE)
    y1 = y2 = 0.0
    c = 2 * r * np.cos(2 * np.pi * freq / RATE)
    g = (1 - r) * 2.0
    for i in range(len(x)):
        v = g * x[i] + c[i] * y1 - r * r * y2
        y2, y1 = y1, v
        y[i] = v
    return y


def reverb(x, rng, rt60, wet):
    m = int((rt60 + 0.15) * RATE)
    t = np.arange(m) / RATE
    ir = rng.standard_normal(m) * np.exp(-6.91 * t / rt60)
    ir = spectral(ir, bp(120.0, 5000.0))
    ir[: int(0.012 * RATE)] = 0.0
    tail = np.fft.irfft(np.fft.rfft(x, len(x) + m) * np.fft.rfft(ir, len(x) + m), len(x) + m)[: len(x)]
    return x + tail / (np.max(np.abs(tail)) + 1e-12) * np.max(np.abs(x)) * wet


def voice(rng, n, t):
    """Glottal pulse train with jitter, vibrato and a subharmonic, through moving 'aah' formants."""
    f0 = np.interp(t, [0.0, 0.08, 0.35, 0.75, 1.15, 1.4], [420, 690, 760, 640, 380, 300])
    f0 *= 1 + 0.035 * np.sin(2 * np.pi * 8.5 * t + rng.uniform(0, 6)) + 0.02 * np.cumsum(rng.standard_normal(n)) / np.sqrt(n) * 4
    ph = np.cumsum(f0 / RATE)
    saw = 2 * (ph % 1.0) - 1
    pulse = np.sign(np.sin(2 * np.pi * ph)) * 0.4 + saw * 0.6
    sub = np.sign(np.sin(np.pi * ph + 0.3)) * np.clip((t - 0.12) / 0.2, 0, 1) * 0.55        # the voice splitting
    shimmer = 1 + 0.25 * np.sin(2 * np.pi * 41 * t + rng.uniform(0, 6)) * np.clip((t - 0.4) / 0.4, 0, 1)
    src = (pulse + sub) * shimmer
    f1 = np.interp(t, [0, 0.1, 0.6, 1.2, 1.5], [700, 1050, 1150, 900, 650])
    f2 = np.interp(t, [0, 0.1, 0.6, 1.2, 1.5], [1600, 2300, 2500, 2000, 1500])
    f3 = np.interp(t, [0, 0.6, 1.5], [3200, 3700, 3000])
    v = resonator(src, f1, 160) + 1.1 * resonator(src, f2, 220) + 0.8 * resonator(src, f3, 320)
    return v / (np.max(np.abs(v)) + 1e-12)


def jumpscare(seed):
    rng = np.random.default_rng(seed)
    secs = 1.9
    n = int(secs * RATE)
    t = np.arange(n) / RATE
    env = np.clip(t / 0.012, 0, 1) * np.interp(t, [0, 0.05, 0.55, 1.25, 1.5, secs], [1.0, 1.0, 0.85, 0.35, 0.05, 0.0])
    chans = []
    for side in range(2):
        r = np.random.default_rng(seed * 7 + side)
        v = voice(r, n, t) * env
        breath = spectral(r.standard_normal(n), bp(2500.0, 9000.0)) * env * (0.6 + 0.4 * np.sin(2 * np.pi * 70 * t) ** 2)
        breath /= np.max(np.abs(breath)) + 1e-12
        gph = np.cumsum((85 + 15 * np.sin(2 * np.pi * 3 * t)) / RATE)
        growl = np.tanh(3.5 * (2 * (gph % 1.0) - 1)) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t)) * env
        growl = spectral(growl, bp(60.0, 700.0))
        growl /= np.max(np.abs(growl)) + 1e-12
        x = v * 1.0 + breath * 0.12 + growl * 0.25
        hit = np.zeros(n)                                                    # the slam at the lens
        k = int(0.18 * RATE)
        tt = t[:k]
        hit[:k] += np.sin(2 * np.pi * (48 + 30 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.07) * 1.6
        crack = r.standard_normal(int(0.03 * RATE)) * np.exp(-np.arange(int(0.03 * RATE)) / (0.006 * RATE))
        hit[: len(crack)] += spectral(np.pad(crack, (0, n - len(crack))), bp(400.0, 9000.0))[: len(crack)] * 1.4
        for at in (0.004, 0.011):                                              # jaws
            i0 = int(at * RATE)
            m = int(0.004 * RATE)
            hit[i0:i0 + m] += r.standard_normal(m) * np.exp(-np.arange(m) / (0.0008 * RATE)) * 0.9
        x += hit
        chat = np.zeros(n)                                                    # teeth chattering after
        for at in np.cumsum(r.uniform(0.028, 0.06, 22)) + 1.15:
            if at < secs - 0.02:
                i0 = int(at * RATE)
                m = int(0.003 * RATE)
                chat[i0:i0 + m] += r.standard_normal(m) * np.exp(-np.arange(m) / (0.0006 * RATE)) * r.uniform(0.2, 0.5)
        inhale = spectral(r.standard_normal(n), bp(500.0, 4000.0)) * np.clip((t - 1.3) / 0.3, 0, 1) * np.clip((secs - t) / 0.15, 0, 1)
        x += chat + inhale / (np.max(np.abs(inhale)) + 1e-12) * 0.12
        if side:
            x = np.concatenate([np.zeros(int(0.0006 * RATE)), x[: -int(0.0006 * RATE)]])
        chans.append(x)
    y = np.stack(chans, 1)
    y = np.tanh(1.8 * y / (np.max(np.abs(y)) + 1e-12))
    for c in range(2):
        y[:, c] = reverb(y[:, c], np.random.default_rng(seed + 50 + c), 0.7, 0.14)
    y *= 0.89 / (np.max(np.abs(y)) + 1e-12)                                    # -1 dBFS
    return y


def save(name, y):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(y.shape[1])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(y, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
    print(path)


def main():
    save("S_TD_Glim_Jumpscare", jumpscare(6600))


if __name__ == "__main__":
    main()
