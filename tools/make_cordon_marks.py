"""THE DROP - mission 1.8: what somebody sprayed on the rock round the old bolts, a ring and a number each, years ago (needs numpy, cv2).

    python3 make_cordon_marks.py <folder>        writes T_Cordon_Mark_01.png to _06.png, 512 x 512, one channel: how much paint is left

The bolt that Eli finds first says SB-07. The ones below it count down, 06, 05, 04: whoever set them began at the bottom. Nobody in the game says so.
A picture is 64 cm wide. The ring's middle, where the bolt sits, is at (256, 150).
"""
import math
import os
import sys

import cv2
import numpy as np

N, CM = 512, 8.0
RING = (256.0, 150.0)


def arc(cx, cy, rx, ry, a, b, n=26):
    t = np.radians(np.linspace(a, b, n))
    return [(cx + rx * math.cos(q), cy - ry * math.sin(q)) for q in t]


# digits as a hand sprays them, in a box one wide and two high, y down
DIGIT = {"0": [arc(0.5, 1.0, 0.40, 0.92, 70, 452, 40)], "1": [[(0.22, 0.42), (0.55, 0.06), (0.55, 1.95)]],
         "2": [arc(0.5, 0.52, 0.40, 0.46, 165, -35, 24) + [(0.10, 1.92), (0.94, 1.90)]],
         "3": [arc(0.45, 0.50, 0.38, 0.45, 140, -80, 22) + arc(0.45, 1.42, 0.44, 0.50, 80, -145, 26)],
         "4": [[(0.62, 0.05), (0.06, 1.32), (0.98, 1.28)], [(0.70, 0.72), (0.68, 1.96)]],
         "5": [[(0.88, 0.08), (0.20, 0.10), (0.14, 0.88)] + arc(0.46, 1.34, 0.44, 0.58, 120, -150, 28)],
         "6": [[(0.78, 0.06)] + arc(0.52, 1.10, 0.44, 0.98, 110, 200, 16) + arc(0.50, 1.44, 0.42, 0.50, 190, 540, 34)]}


def noise(rng, cell, octaves=4):
    out, amp, total = np.zeros((N, N), np.float32), 1.0, 0.0
    for _ in range(octaves):
        k = max(2, int(math.ceil(N / cell)) + 2)
        out += amp * cv2.resize(rng.random((k, k)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC)
        total, amp, cell = total + amp, amp * 0.55, max(1.5, cell / 2.1)
    return out / total


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def spray(im, pts, wide, rng):
    """One pull at the can: thick where the hand is slow, a haze beside it."""
    p = np.array(pts, float)
    d = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = max(8, int(d[-1] / 1.5))
    s = np.linspace(0.0, d[-1], n)
    q = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)
    q += 1.6 * np.stack([np.interp(s, np.linspace(0, d[-1], 9), rng.normal(size=9)) for _ in range(2)], 1)
    w = wide * (1.0 + 0.16 * np.interp(s, np.linspace(0, d[-1], 7), rng.normal(size=7)))
    core = np.zeros((N, N), np.uint8)
    for (x, y), r in zip(q, w):
        cv2.circle(core, (int(round(x * 16)), int(round(y * 16))), int(round(r * 8)), 255, -1, cv2.LINE_AA, 4)
    core = core.astype(np.float32) / 255.0
    core = cv2.GaussianBlur(core, (0, 0), wide * 0.10)
    haze = cv2.GaussianBlur(core, (0, 0), wide * 0.55) * (rng.random((N, N)).astype(np.float32) ** 1.6) * 0.55
    return 1.0 - (1.0 - im) * (1.0 - np.maximum(core, haze)), q


def mark(number, seed):
    rng = np.random.default_rng(seed)
    im = np.zeros((N, N), np.float32)
    a = rng.uniform(60, 120)
    im, _ = spray(im, arc(RING[0] + rng.uniform(-5, 5), RING[1] + rng.uniform(-5, 5), 13.0 * CM * rng.uniform(0.94, 1.05), 13.0 * CM * rng.uniform(0.92, 1.02), a, a + rng.uniform(338, 372), 60), 2.3 * CM, rng)
    high, lean, ends = 19.0 * CM, rng.uniform(-0.07, 0.05), []
    x0 = 256.0 - high * 0.62 + rng.uniform(-10, 10)
    for k, c in enumerate(number):
        for line in DIGIT[c]:
            pts = [(x0 + (k * 1.26 + x) * high / 2.0 - lean * (y * high / 2.0), 296.0 + rng.uniform(-3, 3) + y * high / 2.0 + 5.0 * k * rng.uniform(-1, 1)) for x, y in line]
            im, q = spray(im, pts, 2.5 * CM, rng)
            ends.append(q[np.argmax(q[:, 1])])
    for x, y in ends:                                                        # where the can stood still the paint ran
        for _ in range(rng.integers(1, 3)):
            u, long_ = x + rng.uniform(-9, 9), rng.uniform(3.0, 9.0) * CM
            im, _ = spray(im, [(u, y), (u + rng.uniform(-2, 2), min(N - 14.0, y + long_))], 0.55 * CM, rng)
    # years of water: it came off in flakes, more along the runs from the bolt, and a little is left in every hollow
    flakes, broad = noise(rng, 15.0, 4), noise(rng, 120.0, 3)
    x = np.arange(N, dtype=np.float32)[None, :]
    y = np.arange(N, dtype=np.float32)[:, None]
    run = np.exp(-((x - RING[0] - 9.0 * np.sin(y / 61.0 + seed)) / (15.0 + 0.03 * y)) ** 2) * step(RING[1], RING[1] + 40.0, y)
    left = step(0.30, 0.50, flakes + 0.42 * (broad - 0.5) + 0.06 - 0.17 * run)
    grain = noise(rng, 3.0, 2)
    im = im * (0.10 + 0.90 * left) * (0.74 + 0.40 * grain) * (1.0 - 0.45 * run)
    edge = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y))
    return np.clip(im * step(2.0, 16.0, edge), 0.0, 1.0)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for i in range(1, 7):
        cv2.imwrite(os.path.join(out, "T_Cordon_Mark_%02d.png" % i), (mark("%02d" % i, 40 + i) * 255.0 + 0.5).astype(np.uint8))
    print("6 marks in", out)
