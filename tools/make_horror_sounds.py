"""THE DROP - the hanging block isn't empty and isn't finished falling. Synthesised: no recordings, nothing downloaded.

    python tools/make_horror_sounds.py   -> export/audio/S_TD_Knock_01..04.wav, S_TD_PhoneRing_01..02.wav,
                                            S_TD_Groan_01..04.wav (48 kHz, 16-bit mono; numpy only)

Grounded dread, the way the design doc wants it ("deeper is stranger, never fake", "people, not bodies"):
  knocks   someone inside tapping on a pipe in threes, the way trapped people are taught to signal: a knuckle or a
           tool on steel (the pipe rings at its own inharmonic partials), a dull thud of the wall, muffled through
           plaster and brick, ringing a little in a small room. Sometimes a second set; sometimes weaker, as if tired.
  phone    an old landline with a bell ringer in somebody's flat: a clapper hammering two gongs twenty times a second,
           two seconds on, four off, five or six rings and then nothing. Nobody picks up.
  groans   the block settling under its own weight: steel and concrete sticking and slipping (low creaks with a
           pulse in them), now and then a sharp crack as something gives, all of it ringing in the hole.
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


def lp(hi, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))


def reverb(x, rng, rt60, lo, hi, predelay, wet):
    """A diffuse tail: exponentially decaying noise, band-limited, convolved in."""
    m = int((rt60 + 0.2) * RATE)
    t = np.arange(m) / RATE
    ir = spectral(rng.standard_normal(m) * np.exp(-t * 6.9 / rt60), bp(lo, hi))
    ir[: int(predelay * RATE)] = 0.0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
    n = len(x)
    y = np.fft.irfft(np.fft.rfft(x, n + m) * np.fft.rfft(ir, n + m), n + m)[:n]
    y *= np.std(x) / (np.std(y) + 1e-12)
    return x * (1.0 - 0.5 * wet) + y * wet


def finish(x, peak_db=-3.0):
    fade = int(0.3 * RATE)
    x = spectral(x, bp(30.0, 14000.0))
    x[-fade:] *= np.linspace(1.0, 0.0, fade) ** 2
    return x / (np.max(np.abs(x)) + 1e-12) * 10 ** (peak_db / 20.0)


def ring(n, at, freqs, decays, amps):
    t = np.arange(n) / RATE - at
    on = t >= 0.0
    tt = np.where(on, t, 0.0)
    y = np.zeros(n)
    for f, d, a in zip(freqs, decays, amps):
        y += np.where(on, a * np.exp(-tt / d) * np.sin(2 * np.pi * f * tt), 0.0)
    return y


def knocks(rng, sets, tired):
    n = int((1.8 * sets + 4.0) * RATE)
    x = np.zeros(n)
    pipe = rng.uniform(560.0, 720.0)
    t = 0.3
    for s in range(sets):
        level = 1.0 if not tired else 1.0 - 0.3 * s
        for k in range(3):
            a = level * rng.uniform(0.75, 1.0)
            x += ring(n, t, [pipe, pipe * 2.76, pipe * 5.40, rng.uniform(130.0, 170.0)],
                      [0.09, 0.05, 0.025, 0.035], [0.5 * a, 0.3 * a, 0.15 * a, 0.8 * a])
            t += rng.uniform(0.33, 0.45) * (1.15 if tired else 1.0)
        t += rng.uniform(1.2, 1.8)
    x = spectral(x, lp(1700.0, 2))                       # through plaster and brick
    x = reverb(x, rng, 0.5, 120.0, 3000.0, 0.008, 0.35)  # a small room
    x = reverb(x, rng, 2.4, 80.0, 1500.0, 0.05, 0.2)     # the hole outside
    return finish(x)


def phone(rng, rings):
    n = int((6.0 * rings + 3.0) * RATE)
    x = np.zeros(n)
    gongs = (rng.uniform(1180.0, 1260.0), rng.uniform(1300.0, 1380.0))
    t0 = 0.2
    for r in range(rings):
        k = 0
        while k * 0.025 < 2.0:   # the clapper: 20 Hz, a gong each half cycle
            g = gongs[k % 2]
            at = t0 + k * 0.025 + rng.normal(0.0, 0.0008)
            x += ring(n, at, [g, g * 2.13, g * 3.47], [0.18, 0.09, 0.05], [0.5, 0.25, 0.12]) * rng.uniform(0.85, 1.0)
            k += 1
        t0 += 6.0
    x = spectral(x, lp(2500.0, 2))                       # in a flat, behind a door
    x = reverb(x, rng, 0.6, 150.0, 4000.0, 0.01, 0.4)
    x = reverb(x, rng, 2.4, 80.0, 1500.0, 0.05, 0.15)
    return finish(x, -4.0)


def groan(rng):
    secs = rng.uniform(5.0, 8.0)
    n = int(secs * RATE)
    t = np.arange(n) / RATE
    # stick-slip: a pulse train whose rate wanders 8-40 Hz, swelling and dying away
    rate = 8.0 + 32.0 * np.clip(np.cumsum(rng.standard_normal(n)) / np.sqrt(n) * 0.8 + 0.5, 0.0, 1.0)
    phase = np.cumsum(rate / RATE)
    pulses = (np.diff(np.floor(phase), prepend=0.0) > 0).astype(float) * rng.uniform(0.4, 1.0, n)
    swell = np.sin(np.pi * np.clip(t / secs, 0.0, 1.0)) ** 1.5
    body = spectral(pulses * swell, lambda f: bp(60.0, 420.0)(f) * (1.0 + 2.0 * np.exp(-0.5 * ((f - rng.uniform(90.0, 160.0)) / 18.0) ** 2)))
    rumble = spectral(rng.standard_normal(n), bp(22.0, 60.0, 3)) * swell * 0.6
    x = body / (np.max(np.abs(body)) + 1e-12) + rumble / (np.max(np.abs(rumble)) + 1e-12) * 0.5
    for _ in range(rng.integers(0, 3)):   # something giving
        at = rng.uniform(0.3, 0.8) * secs
        crack = np.where(t >= at, np.exp(-(t - at) / 0.02), 0.0) * rng.standard_normal(n)
        x += spectral(crack, bp(300.0, 5000.0)) * 3.0 + ring(n, at, [rng.uniform(70.0, 110.0)], [0.12], [0.8])
    x = reverb(x, rng, 3.0, 50.0, 1200.0, 0.04, 0.45)    # the hole
    return finish(x)


def save(name, y):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(y, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
    print(path)


def main():
    for i, (sets, tired) in enumerate(((1, False), (2, False), (2, True), (3, True))):
        save("S_TD_Knock_%02d" % (i + 1), knocks(np.random.default_rng(4400 + i), sets, tired))
    for i, rings in enumerate((5, 6)):
        save("S_TD_PhoneRing_%02d" % (i + 1), phone(np.random.default_rng(5500 + i), rings))
    for i in range(4):
        save("S_TD_Groan_%02d" % (i + 1), groan(np.random.default_rng(6600 + i)))


if __name__ == "__main__":
    main()
