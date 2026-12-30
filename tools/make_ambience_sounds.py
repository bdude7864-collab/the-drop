"""THE DROP - placeholder outdoor ambience for Halloran Court, synthesised: no recordings, nothing downloaded.

    python tools/make_ambience_sounds.py   -> export/audio/S_TD_Amb_HalloranCourt.wav (60 s seamless loop,
                                              48 kHz, 16-bit stereo; numpy only)

What's in it, physically:
  wind     moving air around the blocks: broadband rush that gets louder and brighter in the gusts (a gust is a
           few seconds of stronger, more turbulent flow), and a faint tonal whistle off railings and edges that only
           sounds in the strongest gusts. Left and right are separate noise, the gusts reaching one side a moment
           before the other, so it's wide and never sits in the middle of the head.
  city     an evacuated city around the cordon: a low, steady rumble (distant traffic, plant, the sea of sources a
           city makes), slowly breathing, and now and then a far-off vehicle swelling and fading.
Everything is built in the frequency domain over exactly the loop length, so every component is periodic and the
loop has no seam to hear. Replace with field recordings when there are some; the name and the actor stay.
"""
import os
import wave

import numpy as np

RATE = 48000
SECONDS = 60
N = RATE * SECONDS
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")


def shaped_noise(rng, gain):
    """Periodic noise (length N) with the amplitude spectrum gain(f): random phase, so it loops perfectly."""
    f = np.fft.rfftfreq(N, 1.0 / RATE)
    spec = gain(f) * np.exp(2j * np.pi * rng.random(len(f))) * (rng.standard_normal(len(f)) * 0.25 + 1.0)
    spec[0] = 0.0
    x = np.fft.irfft(spec, N)
    return x / (np.std(x) + 1e-12)


def slow(rng, lo_hz, hi_hz):
    """A slow random control signal, periodic over the loop, scaled to 0..1."""
    x = shaped_noise(rng, lambda f: ((f >= lo_hz) & (f <= hi_hz)).astype(float) / np.maximum(f, lo_hz))
    return (x - x.min()) / (x.max() - x.min() + 1e-12)


def band(f, lo, hi, order=2):
    """Smooth band-pass magnitude (Butterworth-like skirts)."""
    f = np.maximum(f, 1e-3)
    return 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order)) / np.sqrt(1.0 + (f / hi) ** (2 * order))


def shift(x, seconds):
    return np.roll(x, int(seconds * RATE))


def wind(rng, gust):
    dark = shaped_noise(rng, lambda f: band(f, 35.0, 320.0) / np.sqrt(np.maximum(f, 35.0) / 35.0))
    bright = shaped_noise(rng, lambda f: band(f, 300.0, 2600.0) / np.sqrt(np.maximum(f, 300.0) / 300.0))
    whistle = shaped_noise(rng, lambda f: np.exp(-0.5 * ((f - 640.0) / 9.0) ** 2) + 0.6 * np.exp(-0.5 * ((f - 935.0) / 12.0) ** 2))
    body = gust ** 1.6 * ((1.0 - 0.55 * gust) * dark + 0.55 * gust * bright)
    tone = np.clip(gust - 0.72, 0.0, None) ** 2 * 6.0 * whistle * 0.12
    return body + tone


def city(rng, breathe, swells):
    rumble = shaped_noise(rng, lambda f: band(f, 22.0, 140.0, 3))
    traffic = shaped_noise(rng, lambda f: band(f, 70.0, 650.0) / np.maximum(f, 70.0) * 70.0)
    return 0.42 * (0.8 + 0.2 * breathe) * rumble + 0.22 * swells * traffic


def main():
    rng = np.random.default_rng(1207)
    # gusts: a few seconds each, a stronger spell every 15-30 s
    gust = 0.25 + 0.75 * (0.6 * slow(rng, 1 / 30.0, 0.25) + 0.4 * slow(rng, 1 / 60.0, 1 / 12.0))
    breathe = slow(rng, 1 / 60.0, 1 / 15.0)
    t = np.arange(N) / RATE
    swells = np.zeros(N)
    for at, width in ((9.0, 3.5), (31.0, 4.5), (48.0, 3.0)):   # far-off vehicles, wrapped around the loop
        d = (t - at + SECONDS / 2) % SECONDS - SECONDS / 2
        swells += np.exp(-0.5 * (d / width) ** 2)
    left = wind(rng, gust) + city(rng, breathe, swells)
    right = wind(rng, shift(gust, 0.35)) + city(rng, shift(breathe, 0.2), swells)
    stereo = np.stack([left, right], axis=1)
    stereo *= 10 ** (-26.0 / 20.0) / np.sqrt(np.mean(stereo ** 2))      # about -26 dBFS RMS
    peak = np.max(np.abs(stereo))
    if peak > 10 ** (-3.0 / 20.0):
        stereo *= 10 ** (-3.0 / 20.0) / peak
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "S_TD_Amb_HalloranCourt.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(stereo, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
    print(path)


if __name__ == "__main__":
    main()
