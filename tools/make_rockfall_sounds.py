"""THE DROP - placeholder rock falls into the sinkhole, synthesised: no recordings, nothing downloaded.

    python tools/make_rockfall_sounds.py   -> export/audio/S_TD_Rockfall_01..05.wav (48 kHz, 16-bit mono)

A piece of the rim letting go, the way it sounds from up on the street:
  crack     sometimes a sharp snap as the block breaks away, with a low thump
  crumble   a burst of grit and small stones running off the edge, dying away over a second
  rocks     a handful of stones bouncing down the wall: each hit a knock (the stone's body ringing, 90-300 Hz) and a
            crack, further apart and fainter and duller as they fall away from you into the hole
  trickle   loose grit still sliding for a few seconds after
  the hole  everything rings in the shaft: a long dark reverb (about 3.5 s), so the falls sound deep
UTDRandomSoundEmitter plays them at random times and places along the rim, at random pitch and volume.
Replace with field recordings when there are some; the names stay.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
VARIANTS = 5


def spectral(x, gain):
    """Zero-phase FFT filter with magnitude gain(f) (fine for offline synthesis)."""
    f = np.fft.rfftfreq(len(x), 1.0 / RATE)
    return np.fft.irfft(np.fft.rfft(x) * gain(np.maximum(f, 1e-3)), len(x))


def bp(lo, hi, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order)) / np.sqrt(1.0 + (f / hi) ** (2 * order))


def lp(hi, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))


def grains(n, times, amps, rng):
    """Tiny sharp clicks (grit and pebbles) at the given times."""
    y = np.zeros(n)
    m = int(0.006 * RATE)
    tt = np.arange(m) / RATE
    for t, a in zip(times, amps):
        i = int(t * RATE)
        if 0 <= i < n - m:
            y[i:i + m] += a * rng.choice([-1.0, 1.0]) * np.exp(-tt / rng.uniform(0.0003, 0.0015))
    return y


def stream(n, start, rate0, tau, length, rng):
    """Grain times for a stream starting at rate0 grains/s and dying away with time constant tau."""
    times, t = [], start
    while t < start + length:
        rate = rate0 * np.exp(-(t - start) / tau)
        if rate < 2.0:
            break
        t += rng.exponential(1.0 / rate)
        times.append(t)
    return np.array(times)


def knock(n, at, amp, body_hz, crack_amp, rng):
    """One stone hitting rock: the body rings, the contact cracks."""
    t = np.arange(n) / RATE - at
    on = t >= 0.0
    tt = np.where(on, t, 0.0)
    body = np.where(on, np.exp(-tt / rng.uniform(0.04, 0.09)) * np.sin(2 * np.pi * body_hz * tt), 0.0)
    burst = np.where(on, np.exp(-tt / rng.uniform(0.005, 0.012)), 0.0) * rng.standard_normal(n)
    return amp * (body + crack_amp * spectral(burst, bp(800.0, 4000.0)) * 3.0)


def rockfall(rng):
    n = int(9.0 * RATE)
    dry = np.zeros(n)
    t0 = 0.05
    if rng.random() < 0.6:   # the block snapping off
        dry += knock(n, t0, 0.9, rng.uniform(55.0, 75.0), 1.6, rng)
    # the crumble off the edge
    tc = stream(n, t0, rng.uniform(300.0, 500.0), rng.uniform(0.35, 0.6), 1.5, rng)
    dry += spectral(grains(n, tc, np.exp(rng.uniform(np.log(0.05), np.log(0.6), len(tc))), rng), bp(1500.0, 8000.0)) * 0.7
    # stones bouncing down the wall, away from you: fainter and duller each time
    t, amp, cutoff = t0 + rng.uniform(0.2, 0.6), 1.0, 8000.0
    rocks = np.zeros(n)
    for _ in range(rng.integers(5, 10)):
        hit = knock(n, t, amp, rng.uniform(90.0, 300.0), rng.uniform(0.4, 1.0), rng)
        debris = grains(n, t + stream(n, 0.0, 200.0, 0.12, 0.4, rng), np.full(80, 0.15 * amp), rng)
        rocks += spectral(hit + spectral(debris, bp(1200.0, 7000.0)), lp(cutoff))
        t += rng.uniform(0.25, 0.9) * (1.0 + 0.15 * _)
        amp *= rng.uniform(0.62, 0.85)
        cutoff = max(1200.0, cutoff * 0.72)
    dry += rocks
    # grit still sliding
    tt = stream(n, t0 + 0.8, rng.uniform(60.0, 110.0), rng.uniform(1.2, 2.2), 5.0, rng)
    dry += spectral(grains(n, tt, np.exp(rng.uniform(np.log(0.03), np.log(0.25), len(tt))), rng), bp(1000.0, 5000.0)) * 0.5
    # the shaft: a long, dark, diffuse tail
    m = int(4.0 * RATE)
    ir_t = np.arange(m) / RATE
    ir = spectral(rng.standard_normal(m) * np.exp(-ir_t * 6.9 / 3.5), bp(80.0, 1600.0))
    ir[: int(0.04 * RATE)] = 0.0
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = np.fft.irfft(np.fft.rfft(dry, 2 * n) * np.fft.rfft(ir, 2 * n), 2 * n)[:n]
    wet *= np.std(dry) / (np.std(wet) + 1e-12)
    y = spectral(0.8 * dry + 0.55 * wet, bp(40.0, 12000.0))
    fade = int(0.5 * RATE)
    y[-fade:] *= np.linspace(1.0, 0.0, fade) ** 2
    return y / (np.max(np.abs(y)) + 1e-12) * 10 ** (-3.0 / 20.0)


def main():
    os.makedirs(OUT, exist_ok=True)
    for i in range(VARIANTS):
        y = rockfall(np.random.default_rng(3300 + i))
        path = os.path.join(OUT, "S_TD_Rockfall_%02d.wav" % (i + 1))
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((np.clip(y, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
        print(path)


if __name__ == "__main__":
    main()
