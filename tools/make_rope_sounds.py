"""THE DROP - placeholder rope sounds, synthesised (no recordings, nothing downloaded).

    python tools/make_rope_sounds.py            -> export/audio/S_TD_Karabiner.wav, S_TD_AscenderClick.wav,
                                                   S_TD_DescenderLoop.wav, S_TD_RopeCreak_01.wav to _05.wav
                                                   (48 kHz, 16-bit mono); a file is only written if it changed

What each one is, physically:
  karabiner        an aluminium karabiner's gate snapping shut on a rope or hanger: a hard click, then the body
                   rings at a handful of inharmonic bending modes (aluminium: bright, 3-10 kHz, ~0.1 s), a softer
                   second click as the gate settles, and a dull thud of the rope against it
  ascender click   pushing a hand or chest ascender up the rope: the sheath rasps through it (filtered noise), then
                   the steel toothed cam snaps back onto the rope (shorter, harder ring than aluminium)
  descender loop   rope running through a descender's bobbins under load: broadband friction hiss shaped by the
                   sheath weave going by, with a faint metal whine; a seamless 3 s loop that Unreal fades and pitches
                   with the rope's speed
  creak            a kernmantle rope taking a load over an edge (mission 1.2, leaning on the new anchor): the sheath
                   sticks and slips, over a hundred little slips a second as the load comes on (a groan) and single
                   knocks as it settles; nylon damps itself, so each slip is a dull, leathery knock at 180-2000 Hz
                   that is over in some ten milliseconds; single fibres tick above it and the knot seats with a soft thump. Quiet on
                   purpose (peaks at -15 dB): it should make the player hold his breath and listen
Replace with field recordings when there are some; the names and the Unreal hooks stay.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.environ.get("TD_AUDIO_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")


def bandpass(x, lo, hi):
    """Zero-phase band-pass by FFT masking with soft edges (fine for synthesis, not for real-time)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    X = np.fft.rfft(x)
    w = 1.0 / (1.0 + (lo / np.maximum(f, 1e-3)) ** 4) * 1.0 / (1.0 + (f / hi) ** 4)
    return np.fft.irfft(X * w, n)


def ring(t, modes, rng):
    """Damped inharmonic modes: list of (freq Hz, amplitude, decay s)."""
    y = np.zeros_like(t)
    for f, a, d in modes:
        f = f * rng.uniform(0.985, 1.015)
        y += a * np.exp(-t / d) * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi))
    return y


def click(n, rng, hi=12000.0):
    c = np.zeros(n)
    k = int(0.0006 * RATE)
    c[:k] = rng.standard_normal(k) * np.hanning(2 * k)[k:]
    return bandpass(c, 1500.0, hi)


def normalise(x, peak_db):
    return x / np.max(np.abs(x)) * 10 ** (peak_db / 20.0)


def fade(x, ms_in=1.0, ms_out=20.0):
    a, b = int(ms_in * RATE / 1000), int(ms_out * RATE / 1000)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    return x


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    if os.path.exists(path):                                    # unchanged: leave it, its asset is up to date
        with wave.open(path, "rb") as w:
            if w.readframes(w.getnframes()) == data.tobytes():
                return path + " (unchanged)"
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    return path


def karabiner(rng):
    n = int(0.45 * RATE)
    t = np.arange(n) / RATE
    alu = [(2950, 1.0, 0.11), (4620, 0.75, 0.08), (6840, 0.5, 0.055), (9310, 0.3, 0.035), (11800, 0.15, 0.02)]
    y = click(n, rng) * 2.5 + ring(t, alu, rng) * 0.35
    # the gate settling 35 ms later: smaller click, quieter ring
    s = int(0.035 * RATE)
    t2 = np.arange(n - s) / RATE
    y[s:] += click(n - s, rng) * 1.2 + ring(t2, alu, rng) * 0.12
    # the rope / hanger against the body: a dull thud
    y += 0.25 * np.exp(-t / 0.025) * np.sin(2 * np.pi * 170 * t)
    return fade(normalise(y, -4.0), 0.2, 60)


def ascender_click(rng):
    n = int(0.3 * RATE)
    t = np.arange(n) / RATE
    # the sheath rasping up through the ascender for ~70 ms, then the cam snaps shut
    rasp_n = int(0.07 * RATE)
    rasp = bandpass(rng.standard_normal(rasp_n), 900.0, 5000.0) * np.hanning(rasp_n)
    y = np.zeros(n)
    y[:rasp_n] += rasp * 0.35
    steel = [(3400, 1.0, 0.05), (5530, 0.6, 0.035), (8120, 0.35, 0.022), (10900, 0.2, 0.015)]
    s = rasp_n
    t2 = np.arange(n - s) / RATE
    y[s:] += click(n - s, rng, 14000.0) * 2.2 + ring(t2, steel, rng) * 0.3
    return fade(normalise(y, -5.0), 1.0, 40)


def descender_loop(rng):
    seconds = 3.0
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    hiss = bandpass(rng.standard_normal(n), 1200.0, 7500.0)
    # the sheath weave going by: amplitude flutter in the 18-45 Hz band
    weave = bandpass(rng.standard_normal(n), 18.0, 45.0)
    weave = 0.65 + 0.35 * weave / np.max(np.abs(weave))
    body = bandpass(rng.standard_normal(n), 150.0, 900.0) * 0.25
    # a faint metal whine (8 % of the hiss) wandering a little in pitch
    whine = 0.08 * np.std(hiss) * np.sin(2 * np.pi * (880 * t + 6.0 * np.sin(2 * np.pi * 0.7 * t)))
    y = hiss * weave + body + whine
    # seamless: crossfade the last 0.3 s into the start
    k = int(0.3 * RATE)
    ramp = np.linspace(0, 1, k)
    y[:k] = y[:k] * ramp + y[-k:] * (1 - ramp)
    y = y[:-k]
    return normalise(y, -9.0)


def damped(x, modes):
    """x through a few heavily damped resonances, (Hz, gain, Q) each, by a causal filter in the frequency domain."""
    n = len(x)
    f = np.fft.rfftfreq(2 * n, 1.0 / RATE)
    f[0] = 1e-3
    h = sum(a / (1.0 + 1j * q * (f / f0 - f0 / f)) for f0, a, q in modes)
    return np.fft.irfft(np.fft.rfft(x, 2 * n) * h, 2 * n)[:n]


# each variation: its length in seconds, its pitch, and its creaks (start s, length s, slips a second at the start and at the
# end, loudness), then when the knot seats
CREAKS = [
    (1.95, 1.00, [(0.02, 0.95, 128, 19, 1.00), (1.12, 0.38, 46, 15, 0.42)], 1.03),
    (2.25, 0.88, [(0.02, 0.42, 72, 26, 0.50), (0.55, 1.15, 112, 14, 1.00)], 1.74),
    (1.55, 1.12, [(0.02, 0.70, 146, 24, 1.00), (0.92, 0.24, 38, 17, 0.32)], 0.78),
    (2.20, 0.94, [(0.02, 1.35, 84, 16, 0.90), (1.52, 0.30, 52, 16, 0.45)], 1.44),
    (2.00, 1.05, [(0.02, 0.26, 58, 24, 0.45), (0.38, 0.24, 70, 25, 0.60), (0.74, 0.72, 135, 18, 1.00)], 1.50),
]


def creak(rng, seconds, pitch, parts, seat):
    n = int(seconds * RATE)
    hit, soft = np.zeros(n), np.zeros(n)
    k = int(0.0052 * RATE)
    u = np.arange(k) / RATE
    slip = (1.0 - np.exp(-u / 0.00028)) * (np.exp(-u / 0.00085) - 0.42 * np.exp(-u / 0.0021))     # one slip: a jerk and its recoil, never a click
    slip *= np.hanning(2 * k)[k:]
    slip /= np.max(np.abs(slip))
    for start, length, r0, r1, loud in parts:
        t, drift, size = start, 0.0, 0.8
        while t < start + length:
            v = (t - start) / length
            drift = 0.90 * drift + rng.normal(0.0, 0.040)
            rate = r1 + (r0 - r1) * (1.0 - v) ** 2.6            # it cries out as the load comes on, then lets go knock by knock
            rate *= np.exp(drift)
            free = min(1.0, 45.0 / rate)                        # close slips are alike, single ones each different
            size = 0.55 * size + 0.45 * rng.uniform(1.0 - 0.55 * free, 1.0)
            env = min(1.0, v / 0.14) ** 0.8 * (1.0 - v) ** 0.5 * (0.62 + 0.38 * free)
            if rng.random() > 0.10 * free:                      # now and then it holds a moment longer
                i = int(t * RATE)
                a = loud * env * size * (0.35 if rng.random() < 0.16 * free else 1.0)
                m = min(k, n - i)
                if m > 0:
                    hit[i:i + m] += a * (slip[:m] + 0.10 * rng.standard_normal(m) * slip[:m])
                    j = min(int(0.016 * RATE), n - i)
                    soft[i:i + j] += a * np.exp(-np.arange(j) / (0.0060 * RATE))
            t += 1.0 / rate
    p = pitch
    leather = [(182 * p, 0.55, 4.5), (305 * p, 1.00, 7.0), (476 * p, 0.90, 8.0), (760 * p, 0.60, 8.5), (1240 * p, 0.42, 9.0), (2050 * p, 0.22, 9.0)]
    y = damped(hit, leather)
    y /= np.max(np.abs(y))
    rub = bandpass(rng.standard_normal(n), 380.0, 1900.0)       # the sheath's weave rubbing while it moves
    y += 0.050 * rub / np.std(rub) * np.clip(soft, 0, 1.2)
    ticks = np.zeros(n)                                         # single filaments letting go
    first, last = parts[0][0], parts[-1][0] + parts[-1][1]
    for t in np.sort(rng.uniform(first, last, rng.poisson(8.0 * (last - first)))):
        i, m = int(t * RATE), int(0.0013 * RATE)
        if i + m < n:
            ticks[i:i + m] += np.exp(rng.normal(-1.2, 0.6)) * rng.standard_normal(m) * np.hanning(m)
    y += 0.16 * bandpass(ticks, 1900.0, 5200.0)
    i = int(seat * RATE)                                        # the knot seats
    t = np.arange(n - i) / RATE
    y[i:] += 0.26 * (np.exp(-t / 0.038) - np.exp(-t / 0.007)) * np.sin(2 * np.pi * (112 * p * t - 60.0 * t * t * np.exp(-t / 0.1)))
    y = bandpass(y, 95.0, 4800.0)
    return fade(normalise(y, -15.0), 4.0, 220.0)


def main():
    rng = np.random.default_rng(1987)
    out = [write("S_TD_Karabiner", karabiner(rng)), write("S_TD_AscenderClick", ascender_click(rng)),
           write("S_TD_DescenderLoop", descender_loop(rng))]
    for i, c in enumerate(CREAKS):
        out.append(write("S_TD_RopeCreak_%02d" % (i + 1), creak(np.random.default_rng(140 + i), *c)))
    for p in out:
        print(p)


if __name__ == "__main__":
    main()
