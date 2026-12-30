"""THE DROP - mission 2.8 "Lena's Notes": the river as it falls eleven metres into the round pool, the pool's face, and the spray. unreal/Python/td_ue_pool28_fall.py brings them in and writes their materials.
python3 blender/pool28/td_pool28_fall.py          writes SM_Pool28_FallWater, SM_Pool28_PoolWater, SM_Pool28_Spray and the pictures T_Pool28G_FallNoise and T_Pool28G_Foam into export/pool28

Metres in the mission's own frame, which is Unreal's (unreal/Setup/SPEC_M28_LenasNotes.md): x downstream along the wall, y towards it, z up from the river before it falls; the pool stands at -11.
The meshes hold no holes: the tearing is done by the materials. They speak to them through their UVs:
  FallWater   first set: y in metres, and how long the water has been falling, seconds; so the picture on it falls exactly as water does. Second: how much of it there is at this place, and which curtain it is
  PoolWater   first set: x and y in metres. Second: how far from where the water comes down, metres, and the way along that line, metres
  Spray       every corner of a card lies at the card's middle (but for a centimetre), the first set says which corner it is. Second: how large it gets, metres (negative: a drop, as long as it falls in a
              sixtieth of a second), and a number of its own
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "pool28"))
os.environ["TD_BELOW22_OUT"] = OUT
os.environ["TD_KIT_PREFIX"] = "Pool28G"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "crypt31", "cabin33"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
sys.path.insert(0, HERE)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import td_crypt31_build as B  # noqa: E402
from td_below22_kit import F, fbm, sm  # noqa: E402
from td_cabin33_tiles import tiled, torus_cells  # noqa: E402

B.OUT = OUT
rng = np.random.default_rng
TAU, PI = math.tau, math.pi
Y0, Y1, DEEP, LONG = -11.25, -0.70, -11.0, 1.52                      # the lip from one end to the other, the pool, how long the way down takes
HIT = 3.05                                                           # x of the line where most of it comes down


def noise(P, cell, seed, oct_=3):
    return fbm((np.asarray(P, float).reshape(-1, 3) * 1000).astype(F), cell * 1000, seed, oct_).reshape(np.shape(P)[:-1]).astype(float)


def sheet(P, uv, sky, out, mat):
    V = P.reshape(-1, 3)
    one = B.part(V, B.facing(V, B.lattice(*P.shape[:2]), ("dir", out)), np.asarray(uv).reshape(-1, 2), np.ones((len(V), 4)), mat, 180.0)
    one["sky"] = np.asarray(sky, float).reshape(-1, 2)
    return one


# ------------------------------------------------------------------ the fall
def plenty(y):
    """How much water goes over the lip at a place: the rock parts it into tongues."""
    q = np.stack([y, 0 * y, 0 * y], -1)
    k = 0.62 + 0.55 * noise(q, 1.9, 5, 3) + 0.22 * noise(q, 0.6, 6, 2)
    for a, w in ((-9.35, 0.30), (-6.55, 0.22), (-3.2, 0.34)):        # three teeth of rock stand in it
        k = k - 0.95 * np.exp(-((y - a) / w) ** 2)
    return np.clip(k * sm(Y0, Y0 + 0.5, y) * sm(Y1, Y1 - 0.45, y), 0, 1)


def fall():
    """The river's own face ends at x = 0.55, in a straight line: the four curtains begin a hand's breadth before that, a little below it, so that none of them shows through its waves."""
    parts = []
    for k, (out, v0, more) in enumerate(((0.47, 1.30, 0.20), (0.50, 1.75, 0.0), (0.53, 2.25, -0.16), (0.55, 2.85, -0.36))):
        y, t = np.meshgrid(np.linspace(Y0, Y1, 150), np.concatenate([np.linspace(0, 0.22, 14), np.linspace(0.24, LONG, 74)]), indexing="ij")
        S = np.stack([y, 0 * y, 0 * y + 7.3 * k], -1)
        v = v0 * (1 + 0.20 * noise(S, 1.3, 41 + k, 3) + 0.07 * noise(S, 0.4, 51 + k, 2))
        x = out + v * t + 0.07 * t * noise(np.stack([y, 0.8 * t, 0 * t + 3 * k], -1), 0.7, 61 + k, 2)
        z = -0.018 - 0.010 * k - 4.905 * t ** 2 - 0.10 * noise(S, 1.1, 71 + k, 2) * sm(0, 0.1, t)
        P = np.stack([x, y + 0.10 * t * noise(np.stack([y, 0.7 * t, 0 * t + 5 * k], -1), 0.9, 81 + k, 2), z], -1)
        parts.append(sheet(P, np.stack([y, t], -1), np.stack([np.clip(plenty(y + 0.25 * k) + more, 0, 1), np.full(y.shape, k / 3.0)], -1), (1.0, 0, 0.2), "Fall"))
    B.write("SM_Pool28_FallWater", parts)


# ------------------------------------------------------------------ the pool's face
def pool():
    r, a = np.concatenate([np.linspace(0, 8.4, 120), np.linspace(8.5, 9.7, 8)]), np.linspace(0, TAU, 221)
    R, A = np.meshgrid(r, a, indexing="ij")
    x, y = 7.9 + R * np.cos(A), -5.6 + R * np.sin(A)
    c = np.clip(y, Y0 + 0.5, Y1 - 0.5)
    d = np.hypot(x - HIT, y - c)
    side = np.arctan2(y - c, np.abs(x - HIT) + 1e-6)
    P = np.stack([x, y, 0 * x], -1)
    B.write("SM_Pool28_PoolWater", [sheet(P, np.stack([x, y], -1), np.stack([d, c + 1.4 * side + np.where(x < HIT, 23.0, 0.0)], -1), (0, 0, 1), "Pool")])


# ------------------------------------------------------------------ the spray
def cards(at, size, seed, mat):
    n = len(at)
    c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    V = (np.asarray(at, float)[:, None] + np.stack([0 * c[:, 0], 0.01 * c[:, 0], 0.01 * c[:, 1]], -1)[None]).reshape(-1, 3)
    i = np.arange(n)[:, None] * 4
    T = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])
    one = B.part(V, T, np.tile((c + 1) / 2, (n, 1)), np.ones((len(V), 4)), mat, 180.0)
    one["sky"] = np.stack([np.repeat(size, 4), np.repeat(seed, 4)], -1)
    return one


def spray():
    r = rng(28)
    at, size = [], []
    for _ in range(58):                                              # clouds that rise from where it strikes, and drift out over the pool
        at.append((HIT + r.normal(0.9, 0.9), r.uniform(Y0 + 0.4, Y1 - 0.4), DEEP + r.uniform(0.2, 1.8)))
        size.append(r.uniform(1.5, 3.2))
    for _ in range(26):                                              # and thinner ones that hang on the fall itself
        t = r.uniform(0.55, 1.35)
        at.append((0.5 + 2.1 * t + r.normal(0.2, 0.25), r.uniform(Y0 + 0.6, Y1 - 0.6), -4.9 * t ** 2 + 0.4))
        size.append(r.uniform(0.9, 1.9))
    puffs = cards(np.array(at), np.array(size), r.uniform(0, 1, len(at)), "Mist")
    at = []
    for _ in range(1500):                                            # drops: thrown off the strings, or up from the pool
        if r.random() < 0.62:
            t = r.uniform(0.25, 1.4)
            at.append((0.45 + (1.9 + abs(r.normal(0, 0.9))) * t, r.uniform(Y0, Y1 + 0.3), -4.9 * t ** 2))
        else:
            d = abs(r.normal(0, 1.6))
            at.append((HIT + 0.3 + d * r.choice([-0.6, 1.0]), r.uniform(Y0 + 0.2, Y1), DEEP + 0.1 + 2.2 * r.random() ** 2 * math.exp(-d / 2.5)))
    drops = cards(np.array(at), -r.uniform(0.6, 1.6, len(at)), r.uniform(0, 1, len(at)), "Drops")
    B.write("SM_Pool28_Spray", [puffs, drops])


# ------------------------------------------------------------------ the pictures
def level(a):
    """From nought to one, as much of it above a half as below."""
    lo, m, hi = np.percentile(a, (0.5, 50, 99.5))
    return np.clip(np.where(a < m, 0.5 * (a - lo) / (m - lo), 0.5 + 0.5 * (a - m) / (hi - m)), 0, 1)


def pictures():
    n = 1024
    j, i = np.mgrid[0:n, 0:n].astype(F) / n                          # to the right: 4 m along the lip; down: 1.6 s of falling
    _, _, t = tiled((i * 4000).ravel(), (j * 1600).ravel(), 4000.0, 1600.0)
    g = lambda c, s, o=4, k=0.5: t(c, s, o, k).reshape(n, n)         # noqa: E731
    lump = g((230, 230, 95), 1, 4, 0.55) + 0.35 * g((70, 70, 40), 2, 3)
    head = np.clip(lump - 0.02, 0, None) ** 0.8
    tail, run = np.zeros_like(head), head[-1].copy()
    for _ in range(2):                                               # each clump of water draws its tail behind it: upwards
        for q in range(n - 1, -1, -1):
            run = np.maximum(head[q], run * 0.982)
            tail[q] = run
    tail = 0.62 * tail + 0.38 * head + 0.10 * g((40, 40, 160), 3, 3)
    strings = g((62, 62, 620), 4, 4, 0.6) + 0.55 * g((24, 24, 260), 5, 3, 0.6) + 0.25 * g((110, 110, 80), 6, 3)
    surge = g((1300, 1300, 420), 7, 3) + 0.4 * g((420, 420, 170), 8, 3)
    im = np.stack([level(tail), level(strings), level(surge)], -1)
    cv2.imwrite(os.path.join(OUT, "T_Pool28G_FallNoise.png"), (im[..., ::-1] * 255 + 0.5).astype(np.uint8))
    x, z = (i * 2400).ravel(), (j * 2400).ravel()
    _, _, t = tiled(x, z, 2400.0, 2400.0)
    w1, w2 = t(300, 21, 4), t(300, 22, 4)
    lace = np.zeros(n * n, F)
    for cell, seed, k in ((150.0, 31, 1.0), (72.0, 33, 0.8), (34.0, 35, 0.55)):                                                             # foam: a net of threads with holes of every size
        a, b, _ = torus_cells(np.mod(x + 70 * w1, 2400), np.mod(z + 70 * w2, 2400), cell, seed)
        lace = np.maximum(lace, k * sm(0.30, 0.02, b - a))
    lace = lace * np.clip(0.75 + 0.6 * t(170, 23, 4), 0.1, 1.2)
    puff = t(700, 24, 6, 0.58)
    small = t(90, 25, 5, 0.6)
    im = np.stack([np.clip(lace, 0, 1).reshape(n, n), level(puff.reshape(n, n)), level(small.reshape(n, n))], -1)
    cv2.imwrite(os.path.join(OUT, "T_Pool28G_Foam.png"), (im[..., ::-1] * 255 + 0.5).astype(np.uint8))
    print("pictures written", flush=True)


if __name__ == "__main__":
    for w in sys.argv[1:] or ("fall", "pool", "spray", "pictures"):
        {"fall": fall, "pool": pool, "spray": spray, "pictures": pictures}[w]()
