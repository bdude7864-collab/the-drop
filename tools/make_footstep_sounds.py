"""THE DROP - placeholder footsteps on hard, gritty ground (street asphalt, concrete), synthesised: no recordings,
nothing downloaded.

    python tools/make_footstep_sounds.py   -> export/audio/S_TD_Step_Walk_01..06.wav and S_TD_Step_Jog_01..06.wav
                                              (48 kHz, 16-bit mono; numpy only)

Built the way a footstep happens (after Farnell's ground-reaction model, "Designing Sound", ch. 32):
  walk  the boot heel strikes a rigid surface: a short hard tock, the sole's own body resonance and a soft thud of
        the weight going in. The foot rolls, the sole scuffing over the grit, and the forefoot slaps down 85-130 ms
        later, lighter and brighter. Sand and grit crack under both.
  jog   the forefoot lands first and the heel follows almost at once: one harder, brighter strike with more weight
        behind it, then the toe pushes off with a short scrape.
Impacts go through causal filters, so every attack starts on the beat with nothing smeared ahead of it. Each variant
differs in strength, timing, the boot's resonance and the grit; UTDFootstepComponent never plays the same one twice
running and varies the pitch, so a walk never machine-guns. Replace with field recordings when there are some; the
names and the Unreal hooks stay.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
VARIANTS = 6


def biquad(x, kind, f0, q=0.707):
    """Causal RBJ-cookbook biquad: 'lp', 'hp' or 'bp' (constant 0 dB peak)."""
    w = 2 * np.pi * f0 / RATE
    c, s = np.cos(w), np.sin(w)
    alpha = s / (2 * q)
    if kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else:
        b = [alpha, 0.0, -alpha]
    a0, a1, a2 = 1 + alpha, -2 * c, 1 - alpha
    b0, b1, b2 = b[0] / a0, b[1] / a0, b[2] / a0
    a1, a2 = a1 / a0, a2 / a0
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, xi in enumerate(x):
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, xi, y1, yi
        y[i] = yi
    return y


def band(x, lo, hi):
    """Causal band-pass: two high-pass and two low-pass stages (24 dB/octave skirts)."""
    for _ in range(2):
        x = biquad(x, "hp", lo)
    for _ in range(2):
        x = biquad(x, "lp", hi)
    return x


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def tock(n, at, strength, body_hz, lo, hi, decay, rng):
    """One impact: a noise burst through the click band, the sole's body mode, and a low thud of the weight."""
    t = np.arange(n) / RATE - at
    on = t >= 0.0
    tt = np.where(on, t, 0.0)
    env = np.where(on, (1.0 - np.exp(-tt / 0.0005)) * np.exp(-tt / decay), 0.0)
    click = norm(band(rng.standard_normal(n) * env, lo, hi))
    body = np.where(on, np.exp(-tt / rng.uniform(0.016, 0.028)) * np.sin(2 * np.pi * body_hz * tt), 0.0)
    thud = np.where(on, np.exp(-tt / rng.uniform(0.025, 0.04)) * np.sin(2 * np.pi * rng.uniform(70.0, 95.0) * tt), 0.0)
    return strength * (click + rng.uniform(0.28, 0.4) * body + rng.uniform(0.18, 0.28) * thud)


def scuff(n, start, end, amount, rng):
    """The sole rolling and scraping over grit: band-limited noise with a stick-slip flutter, smooth in and out."""
    t = np.arange(n) / RATE
    w = np.clip((t - start) / max(end - start, 1e-3), 0.0, 1.0)
    env = np.sin(np.pi * w) ** 2 * ((t >= start) & (t <= end))
    flutter = norm(band(rng.standard_normal(n), 30.0, 220.0))
    x = band(rng.standard_normal(n), 900.0, 6500.0) * env * (0.65 + 0.35 * flutter)
    return amount * norm(x)


def grit(n, start, length, per_second, level, rng):
    """Sand and grit cracking under the sole: tiny sharp clicks, most of them right after the impact."""
    y = np.zeros(n)
    m = int(0.004 * RATE)
    tt = np.arange(m) / RATE
    for _ in range(rng.poisson(per_second * length)):
        at = start + min(rng.exponential(length / 3.0), length)
        i = int(at * RATE)
        if 0 <= i < n - m:
            y[i:i + m] += rng.uniform(0.15, 1.0) * rng.choice([-1.0, 1.0]) * np.exp(-tt / rng.uniform(0.0002, 0.0007))
    return level * norm(band(y, 2500.0, 11000.0))


def finish(x):
    x = biquad(biquad(x, "hp", 45.0), "lp", 12000.0)   # no rumble or fizz
    fade = int(0.03 * RATE)
    x[-fade:] *= np.linspace(1.0, 0.0, fade) ** 2
    return norm(x) * 10 ** (-3.0 / 20.0)


def walk(rng):
    n = int(0.42 * RATE)
    heel = 0.004
    toe = heel + rng.uniform(0.085, 0.13)
    s = rng.uniform(0.85, 1.0)
    body = rng.uniform(210.0, 320.0)
    x = tock(n, heel, s, body, rng.uniform(350.0, 500.0), rng.uniform(3500.0, 5000.0), rng.uniform(0.004, 0.007), rng)
    x += tock(n, toe, s * rng.uniform(0.45, 0.65), body * rng.uniform(1.2, 1.5), rng.uniform(600.0, 900.0),
              rng.uniform(5000.0, 7500.0), rng.uniform(0.003, 0.005), rng)
    x += scuff(n, heel + 0.012, toe + 0.02, rng.uniform(0.06, 0.12), rng)
    x += grit(n, heel, 0.07, rng.uniform(150.0, 300.0), rng.uniform(0.06, 0.12), rng)
    x += grit(n, toe, 0.05, rng.uniform(120.0, 250.0), rng.uniform(0.05, 0.1), rng)
    return finish(x)


def jog(rng):
    n = int(0.4 * RATE)
    fore = 0.004
    heel = fore + rng.uniform(0.012, 0.025)
    s = rng.uniform(0.9, 1.0)
    body = rng.uniform(190.0, 280.0)
    x = tock(n, fore, s, body, rng.uniform(500.0, 700.0), rng.uniform(5000.0, 7000.0), rng.uniform(0.004, 0.006), rng)
    x += tock(n, heel, s * rng.uniform(0.5, 0.7), body * 0.9, rng.uniform(300.0, 450.0), rng.uniform(3000.0, 4500.0),
              rng.uniform(0.005, 0.008), rng)
    push = fore + rng.uniform(0.17, 0.22)
    x += scuff(n, push - 0.03, push + 0.03, rng.uniform(0.05, 0.1), rng)
    x += grit(n, fore, 0.08, rng.uniform(250.0, 400.0), rng.uniform(0.08, 0.14), rng)
    return finish(x)


def save(name, x):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
    return path


def main():
    made = []
    for i in range(VARIANTS):
        made.append(save("S_TD_Step_Walk_%02d" % (i + 1), walk(np.random.default_rng(1100 + i))))
        made.append(save("S_TD_Step_Jog_%02d" % (i + 1), jog(np.random.default_rng(2100 + i))))
    for p in made:
        print(p)


if __name__ == "__main__":
    main()
