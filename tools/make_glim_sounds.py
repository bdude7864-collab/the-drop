"""THE DROP - the Glim's sounds, synthesised (no recordings, nothing downloaded).

    python tools/make_glim_sounds.py     -> export/audio/S_TD_Glim_*.wav (48 kHz, 16-bit mono)

Glims hunt by sight, but you hear them first ("heard and not seen", design doc). What each one is, physically:
  Glim_Breath    it breathes the whole time, slow and wet through a narrow throat: a rasping draw in with a faint
                 whistle, a longer breath out with spit crackling in it, a low purr in the chest under both; a seamless
                 4.4 s loop, played quietly so it carries only a few metres in the dark
  Glim_Chitter   it has seen a light: the jaw and tongue clicking fast in two bursts, ringing in the mouth, pitch
                 rising with interest
  Glim_Rush      the charge: claws skittering on rock faster and faster, grit kicked loose, and a hiss rising in the
                 throat
  Glim_Skitter   it goes off into the dark after a catch: the claws again, quick, then slowing and fading away
Replace with recordings when there are some; the names and the Unreal hooks (Creature/TDGlim) stay.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_craft_sounds import RATE, RNG, bandpass, click, env, mix, noise, place, ring, save   # noqa: E402


def resonate(x, freq, q_hz):
    """A narrow throat or mouth resonance: boost a band around freq."""
    return x + 1.6 * bandpass(x, freq - q_hz, freq + q_hz)


def wet(sec, rate, lo=2000, hi=7000):
    """Spit crackling: sparse small clicks."""
    n = int(sec * RATE)
    imp = (RNG.random(n) < rate / RATE).astype(float) * RNG.uniform(0.2, 1.0, n)
    return bandpass(imp, lo, hi)


def breath_cycle():
    """One breath, 4.4 s: in (1.5 s), a held beat, out (2.2 s)."""
    x = np.zeros(int(4.4 * RATE))
    n_in = int(1.5 * RATE)
    draw = resonate(bandpass(noise(1.5), 350, 2600), 1150, 90) * env(n_in, 0.55, 0.35)
    place(x, 0.8 * draw, 0.0)
    place(x, 0.35 * wet(1.5, 18) * env(n_in, 0.4, 0.3), 0.0)
    n_out = int(2.2 * RATE)
    out = resonate(bandpass(noise(2.2), 180, 1500), 520, 70) * env(n_out, 0.25, 0.9)
    place(x, out, 1.8)
    place(x, 0.5 * wet(2.2, 30, 1800, 6000) * env(n_out, 0.2, 0.9), 1.8)
    # the purr: chest noise pulsing about 24 times a second, felt more than heard
    t = np.arange(len(x)) / RATE
    purr = bandpass(noise(len(x) / RATE), 40, 160)[: len(x)]
    purr = purr * (0.5 + 0.5 * np.sin(2 * np.pi * 24 * t[: len(purr)])) ** 2
    return mix(x, 0.45 * purr)


def breath_loop():
    """Seamless: two breaths a little longer than the loop, the tail crossfaded into the head."""
    over = 0.3
    x = np.concatenate([breath_cycle(), 0.9 * breath_cycle()])[: int((4.4 + over) * RATE)]
    n, k = int(4.4 * RATE), int(over * RATE)
    fade = np.linspace(0, 1, k)
    head = x[:k] * fade + x[n:n + k] * (1 - fade)
    return np.concatenate([head, x[k:n]])


def clicks(sec, rate_from, rate_to, lo, hi, mouth):
    """A train of jaw clicks whose rate sweeps, each ringing briefly in the mouth."""
    x = np.zeros(int(sec * RATE) + int(0.05 * RATE))
    t = 0.0
    while t < sec:
        f = t / sec
        rate = rate_from + (rate_to - rate_from) * f
        place(x, RNG.uniform(0.5, 1.0) * mix(click(0.01, lo, hi, 0.0018), 0.3 * ring(0.03, mouth, 0.006)), t)
        t += RNG.uniform(0.75, 1.25) / rate
    return x


def chitter():
    x = np.zeros(int(1.0 * RATE))
    place(x, clicks(0.32, 22, 34, 1500, 7000, [1800, 3100]), 0.0)
    place(x, 0.8 * clicks(0.38, 26, 40, 1700, 8000, [2000, 3400]), 0.46)
    return x


def claws(sec, rate_from, rate_to, fade_out=False):
    """Claws on rock: hard little ticks at an uneven gallop, with grit."""
    x = np.zeros(int(sec * RATE) + int(0.05 * RATE))
    t = 0.0
    while t < sec:
        f = t / sec
        rate = rate_from + (rate_to - rate_from) * f
        amp = (1.0 - f) ** 1.5 if fade_out else 1.0
        tick = mix(click(0.006, 3000, 12000, 0.001), 0.4 * click(0.02, 600, 3000, 0.004))
        place(x, amp * RNG.uniform(0.4, 1.0) * tick, t)
        if RNG.random() < 0.3:   # a foot lands as a pair
            place(x, amp * 0.6 * tick, t + RNG.uniform(0.012, 0.03))
        t += RNG.uniform(0.6, 1.4) / rate
    grit = bandpass(noise(len(x) / RATE), 2500, 9000)
    grit = grit[: len(x)] * (RNG.random(len(grit[: len(x)])) < 0.002)
    return mix(x, 0.6 * grit)


def rush():
    sec = 1.6
    x = claws(sec, 9, 22)
    n = int(sec * RATE)
    t = np.arange(n) / RATE
    hiss = np.zeros(n)
    for i, (lo, hi) in enumerate(((800, 1600), (1200, 2400), (1800, 3200), (2400, 4000))):
        part = bandpass(noise(sec), lo, hi) * np.clip(1.0 - np.abs(t / sec * 4 - i - 0.5), 0, 1)
        hiss += part
    place(x, 0.7 * hiss * env(n, 0.5, 0.15), 0.0)
    return x


def skitter():
    return claws(2.0, 18, 7, fade_out=True)


def main():
    made = [save("S_TD_Glim_Breath", breath_loop(), -9.0, 0.0),
            save("S_TD_Glim_Chitter", chitter(), -4.0),
            save("S_TD_Glim_Rush", rush(), -2.0),
            save("S_TD_Glim_Skitter", skitter(), -5.0)]
    print("[glim sounds] " + ", ".join(made))


if __name__ == "__main__":
    main()
