"""THE DROP - the pistol's sounds, synthesised (no recordings, nothing downloaded).

    python tools/make_pistol_sounds.py     -> export/audio/S_TD_Pistol_*.wav (48 kHz, 16-bit mono)

What each one is, physically:
  Pistol_Shot     a 9 mm in a rock shaft: the crack (a few milliseconds of everything at once), the thump of the gas
                  behind it, the slide slamming back and home, then the shaft answering: a long uneven tail
  Pistol_Dry      the hammer falling on an empty chamber: one small hard click
  Pistol_MagOut   the magazine catch pressed and the steel sliding down out of the well
  Pistol_MagStart the fresh magazine's lips finding the mouth of the well, then sliding up
  Pistol_MagIn    struck home with the heel of the hand: flesh, steel on steel, the catch
  Pistol_Slide    the slide stop let go and the slide running home on its spring
  Pistol_MagDrop  an empty sheet steel magazine landing on tarmac, and its first small bounce
  Pistol_Draw     out of the holster: a rasp of webbing and the steel settling in the hand
Replace with recordings when there are some; the names and the Unreal hooks (Gear/TDPistolComponent) stay.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_craft_sounds import RATE, RNG, bandpass, click, env, mix, noise, place, ring, save   # noqa: E402


def decay(sec, lo, hi, tau):
    n = int(sec * RATE)
    return bandpass(noise(sec), lo, hi)[:n] * np.exp(-np.arange(n) / RATE / tau)


def shot():
    x = np.zeros(int(1.9 * RATE))
    place(x, 1.0 * decay(0.03, 800, 16000, 0.004), 0.0)          # the crack
    place(x, 0.9 * decay(0.25, 60, 700, 0.045), 0.001)           # the thump
    place(x, 0.35 * mix(click(0.012, 1500, 9000, 0.002), 0.3 * ring(0.05, [2100, 3700, 5200], 0.012)), 0.045)   # the slide
    tail = decay(1.8, 150, 2600, 0.42)                           # the shaft answering
    for at, amp in ((0.09, 0.5), (0.21, 0.32), (0.37, 0.22), (0.58, 0.14)):   # slaps off the far walls
        place(tail, amp * decay(0.2, 200, 3000, 0.05), at)
    place(x, 0.4 * tail, 0.02)
    return x


def dry():
    x = np.zeros(int(0.15 * RATE))
    place(x, mix(click(0.01, 1800, 9000, 0.0018), 0.35 * ring(0.05, [2600, 4100], 0.01)), 0.0)
    return x


def scrape(sec, lo, hi, grit=0.5):
    """Steel sliding in steel: a band of noise that comes and goes with the unevenness of both."""
    n = int(sec * RATE)
    rough = np.abs(bandpass(noise(sec), 25, 160)[:n])
    return bandpass(noise(sec), lo, hi)[:n] * (1 - grit + grit * rough / (rough.max() + 1e-9)) * env(n, 0.015, 0.03)


def mag_out():
    x = np.zeros(int(0.42 * RATE))
    place(x, 0.8 * mix(click(0.01, 1500, 8000, 0.0016), 0.25 * ring(0.05, [2300, 4100], 0.009)), 0.0)   # the catch
    place(x, 0.42 * scrape(0.16, 900, 5200), 0.012)
    place(x, 0.30 * mix(click(0.012, 700, 4500, 0.003), 0.3 * ring(0.06, [1250, 2650], 0.016)), 0.165)   # clear of the lips
    return x


def mag_start():
    x = np.zeros(int(0.46 * RATE))
    place(x, 0.55 * mix(click(0.012, 900, 5000, 0.0026), 0.3 * ring(0.05, [1350, 2800], 0.012)), 0.0)    # lips on the mouth of the well
    place(x, 0.30 * click(0.010, 1100, 6000, 0.002), 0.055)
    place(x, 0.34 * scrape(0.24, 700, 4200, 0.7), 0.07)
    return x


def mag_in():
    x = np.zeros(int(0.34 * RATE))
    place(x, 0.75 * decay(0.10, 70, 420, 0.018), 0.0)                                                     # the heel of the hand
    place(x, 1.0 * mix(click(0.014, 800, 7000, 0.0030), 0.35 * ring(0.08, [1150, 2050, 3300], 0.017)), 0.003)
    place(x, 0.55 * mix(click(0.008, 2200, 9500, 0.0014), 0.25 * ring(0.05, [3100, 4700], 0.008)), 0.021)   # the catch snaps in
    return x


def slide():
    x = np.zeros(int(0.40 * RATE))
    place(x, 0.45 * click(0.008, 1800, 9000, 0.0014), 0.0)                                                # the stop goes down
    place(x, 0.28 * scrape(0.055, 1500, 7500, 0.4), 0.006)
    place(x, 1.0 * mix(click(0.016, 900, 9500, 0.0028), 0.4 * ring(0.10, [1700, 2900, 4600, 6200], 0.018)), 0.062)   # home
    place(x, 0.55 * decay(0.08, 90, 520, 0.014), 0.062)
    place(x, 0.10 * ring(0.22, [480, 960], 0.06), 0.065)                                                  # the recoil spring
    return x


def mag_drop():
    x = np.zeros(int(0.55 * RATE))
    for at, amp, bright in ((0.0, 1.0, 1.0), (0.105, 0.42, 1.15), (0.170, 0.20, 1.25)):
        place(x, amp * mix(click(0.014, 500, 6500 * bright, 0.0034), 0.45 * ring(0.12, [760 * bright, 1480 * bright, 2620 * bright, 3900 * bright], 0.024)), at)
        place(x, 0.5 * amp * decay(0.05, 80, 500, 0.010), at)
    return x


def draw():
    x = np.zeros(int(0.6 * RATE))
    n = int(0.28 * RATE)
    place(x, 0.6 * bandpass(noise(0.28), 900, 6000)[:n] * env(n, 0.08, 0.12), 0.0)         # webbing
    place(x, 0.5 * mix(click(0.01, 1500, 8000, 0.002), 0.25 * ring(0.05, [2400, 4000], 0.012)), 0.33)
    return x


def main():
    made = [save("S_TD_Pistol_Shot", shot(), -1.0, 0.0005), save("S_TD_Pistol_Dry", dry(), -8.0, 0.0003),
            save("S_TD_Pistol_MagOut", mag_out(), -9.0, 0.0004), save("S_TD_Pistol_MagStart", mag_start(), -11.0, 0.0004),
            save("S_TD_Pistol_MagIn", mag_in(), -5.0, 0.0004), save("S_TD_Pistol_Slide", slide(), -4.0, 0.0004),
            save("S_TD_Pistol_MagDrop", mag_drop(), -6.0, 0.0004), save("S_TD_Pistol_Draw", draw(), -9.0)]
    print("[pistol sounds] " + ", ".join(made))


if __name__ == "__main__":
    main()
