"""THE DROP - the radio's own sounds, synthesised (no recordings, nothing downloaded).

    python tools/make_radio_sounds.py     -> export/audio/S_TD_Radio_Key.wav, S_TD_Radio_Static.wav (48 kHz, 16-bit mono)

  Radio_Key   the press-to-talk key on a handheld: the switch's click, then a short burst of band-limited static as the
              carrier opens, cut off clean (played as a line starts and ends; the voices are recorded clean and
              the radio band is added in the engine, Radio/TDRadioComponent)
  Radio_Static  four seconds of the open channel, made to loop without a seam: hiss in the radio band that breathes a
              little, with a few crackles. Played under a voice, louder as the signal weakens.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_craft_sounds import RATE, bandpass, click, env, noise, place, ring, save   # noqa: E402


def key():
    x = np.zeros(int(0.32 * RATE))
    place(x, click(0.012, 1200, 8000, 0.002), 0.0)                       # the switch
    place(x, 0.15 * ring(0.03, [2300, 3900], 0.006), 0.0)
    n = int(0.22 * RATE)
    hiss = bandpass(noise(0.22), 500, 3600)[:n] * env(n, 0.01, 0.04)    # the carrier opening: static in the radio band
    place(x, 0.55 * hiss, 0.03)
    return x


def static():
    sec = 4.0
    n = int(sec * RATE)
    x = bandpass(noise(sec), 450, 3800)[:n]            # FFT-masked noise repeats exactly over its own length
    t = np.arange(n) / sec / RATE
    x = x * (1.0 + 0.22 * np.sin(2 * np.pi * 3 * t) + 0.12 * np.sin(2 * np.pi * 7 * t + 1.3))   # whole cycles: still loops
    for at, gain in ((0.61, 0.9), (1.47, 0.6), (1.52, 0.8), (2.9, 1.0), (3.3, 0.5)):               # crackles, clear of the ends
        place(x, gain * 2.2 * click(0.006, 900, 5000, 0.0015), at)
    return x


def main():
    print("[radio sounds] " + save("S_TD_Radio_Key", key(), -6.0))
    print("[radio sounds] " + save("S_TD_Radio_Static", static(), -9.0, fade=0.0))


if __name__ == "__main__":
    main()
