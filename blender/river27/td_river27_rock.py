"""THE DROP - the rock of mission 2.7 "The River": natural limestone, washed out by water. Gallery, camp, pitch, gap and shell passage, the spike, boulders.

  python3 blender/river27/td_river27_rock.py Tile Gallery Camp Pitch Passage Stones       writes export/river27; unreal/Python/td_ue_river27_rock.py brings it into the engine

Metres in the mission's own frame (unreal/Setup/SPEC_M27_TheRiver.md): x downstream, y to the far bank, z up from the water; Gap and ShellPassage in the frame of mission 2.6. Everything hollow is one
field (how far a place is from the rock, positive in the open) out of which the surface is cut: fine where he walks and climbs, coarse elsewhere. Where a fine piece lies in a coarse one, the coarse one
goes on a little under it, sunk into the rock. The helpers come from blender/under26/td_under26_flood.py and what stands behind it.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_RIVER27_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "river27")))
os.environ["TD_UNDER26_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "under26")]

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import td_under26_flood as W  # noqa: E402
from td_under26_flood import F, G, H, R, V3, f_, rot, sm, unit  # noqa: E402,F401

rng = np.random.default_rng
TAU = 2 * math.pi

NEAR, HIGHER = -6.37, -6.97                                          # the near wall below and above its old shelf line at z 6
SHELF, LEDGE = (-12.2, -0.9, -1.03, 0.90), (-9.3, 5.9, 9.60, 1.40)   # from x to x, the water's edge, how high
COLUMN = (-5.0, -2.0)
RIB = (-3.18, -2.11, 0.70)                                           # its axis and radius: bolt (-2.6, -1.72) and tag 24 (-2.95, -1.45) lie on it
SHAFT = (0.15, 0.0, 1.62, 1.16)                                      # middle and half axes
HEAD = (-16.4, -1.5, 1.12, 53.0)                                     # the last passage: from x to x, half its width, its floor
STEPS = np.array([(4.25, 12.4), (5.0, 13.9), (5.45, 15.2), (7.4, 15.9)])      # the way up from the ledge
CAMP = (5.7, 15.35, 13.95, 20.35, 6.0, 9.0)
WINDOW = (14.0, 1.02, 6.72, 8.42)                                    # middle, half its width, sill, top
# places on the rock where something sits: nothing uneven there. x, y, z, how far round it
PINS = [(-3.2, -6.35, 2.4, 0.35), (-2.6, -1.72, 14.6, 0.35), (-2.95, -1.45, 14.9, 0.3), (-4.62, -2.0, 2.2, 0.3), (-5.0, -1.65, 3.3, 0.4), (-8.0, -6.45, 3.6, 0.5), (-6.2, 12.9, 3.0, 0.35), (-4.1, 12.9, 3.1, 0.35),
        (-3.4, 12.92, 2.6, 0.35), (-2.6, 12.7, 2.7, 0.45), (3.2, 13.15, 3.4, 0.35), (-8.0, 1.12, 54.5, 0.35)]


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def dish(P, cell, seed, aniso=(1.0, 1.0, 1.0)):
    """What running water leaves: hollows side by side with sharp edges between them, 1 in the middle of each, about 0 at the edges."""
    P = np.asarray(P)
    a = G.cells((P * np.asarray(aniso)).reshape(-1, 3).astype(F), cell, seed)[0].reshape(P.shape[:-1])
    return np.clip(1 - (a / 0.72) ** 2, -0.35, 1)


def steps_at(x, y):
    """Along the way up to the camp: how far (m), how far beside it (to the right positive)."""
    best, at, side = np.full(np.shape(x), 99.0), np.zeros(np.shape(x)), np.zeros(np.shape(x))
    s0 = 0.0
    for a, b in zip(STEPS[:-1], STEPS[1:]):
        L = np.linalg.norm(b - a)
        t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / L ** 2, 0, 1)
        u, v = x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]
        d = np.hypot(u, v)
        at = np.where(d < best, s0 + t * L, at)
        side = np.where(d < best, np.where(v * (b - a)[0] - u * (b - a)[1] > 0, 1.0, -1.0) * d, side)
        best = np.minimum(best, d)
        s0 += L
    return at, side


LONG = float(np.linalg.norm(np.diff(STEPS, axis=0), axis=1).sum())
# nobody cut them: where on the line a ledge begins, how high it is, how it slants (degrees), on which side it crumbles into a slope and how far from the line
LEDGES = np.array([(0.02, 0.22, -8, 1, 0.52), (0.34, 0.36, 7, -1, 0.46), (0.60, 0.17, 19, -1, 0.40), (0.88, 0.38, 28, 1, 0.55), (1.24, 0.33, 20, -1, 0.44), (1.50, 0.18, 7, 1, 0.42), (1.82, 0.40, -7, -1, 0.50),
                   (2.08, 0.37, -19, 1, 0.46), (2.48, 0.30, -29, 1, 0.52), (2.82, 0.33, -20, -1, 0.42), (3.55, 0.38, -9, 1, 0.50), (3.82, 0.24, 6, -1, 0.44), (4.12, 0.37, 21, -1, 0.52), (4.46, 0.16, 28, 1, 0.42),
                   (4.74, 0.30, 14, -1, 0.48), (5.05, 0.11, 0, 1, 0.60)])
BOULDERS = [((3.90, 13.60, 2.55), (0.40, 0.36, 0.42)), ((6.16, 14.56, 4.60), (0.36, 0.38, 0.56)), ((6.02, 16.46, 5.44), (0.46, 0.36, 0.38)), ((5.46, 12.52, 1.72), (0.36, 0.30, 0.34))]      # what fell there long ago and has grown in: middle, half its size
NICHE = (6.12, 14.62, 5.25, 0.78)                                    # the corner is wide enough for a boulder; one goes round it


def stair(x, y):
    """The floor of the way up: ledges of every depth and height, none higher than 0.40 m, that slant and do not reach from wall to wall."""
    s, t = steps_at(x, y)
    s = s + 0.030 * np.sin(5.1 * x + 3.0 * y) + 0.022 * np.sin(11.0 * y - 7.0 * x + 1.0)
    z = np.full(np.shape(s), float(LEDGE[3]))
    for at, high, slant, side, wide in LEDGES:
        soft = 0.055 + 0.50 * sm(wide - 0.04, wide + 0.26, side * t)
        z = z + high * sm(-0.5 * soft, 0.5 * soft, s - at - math.tan(math.radians(slant)) * np.clip(t, -0.7, 0.7) - 0.25 * (soft - 0.055))
    return z + 0.018 * np.sin(3.3 * x + 2.1 * y + 0.7) * sm(0.0, 0.4, s) * sm(LONG, LONG - 0.4, s)


def slope(x, y):
    """The even slope that walls and roof of the way up follow."""
    return np.interp(steps_at(x, y)[0], [0, 1.677, 3.053, LONG], [1.45, 2.95, 4.35, 6.0])


def grown(x, y, z):
    """How far from the boulders on the way up: blocks that broke along their beds and were worn since, none of them round."""
    out = np.full(np.shape(x), 9.0)
    for k, (c, r) in enumerate(BOULDERS):
        near = (np.abs(x - c[0]) < 1.1) & (np.abs(y - c[1]) < 1.1) & (np.abs(z - c[2]) < 1.1)
        if not near.any():
            continue
        P = np.stack([x[near], y[near], z[near]], -1).astype(float)
        g = rng(930 + k)
        A = rot((0, 0, 1), g.uniform(-60, 60)) @ rot((1, 0, 0), g.uniform(-24, 24)) @ rot((0, 1, 0), g.uniform(-24, 24))
        q = (P - np.array(c)) @ A
        v = ((np.abs(q / np.array(r)) ** 3.4).sum(-1) ** (1 / 3.4) - 1) * min(r)
        for _ in range(4):                                           # corners that went
            m = unit(g.normal(size=3))
            v = smax(v, q @ m - 0.86 * float(np.sqrt((np.array(r) ** 2 * m ** 2).sum())), 0.05)
        out[near] = np.minimum(out[near], v + 0.060 * f_(P, 0.45, 931 + k, 3) + 0.045 * dish(P, 0.33, 935 + k))
    return out


def bridge(x, y, z, v):
    """The hole through the rock over the ledge: a rib of the wall, and out of it a hollow on either side; what is left between the two is a bridge as thick as an arm."""
    q = (np.abs(x + 2.6) < 1.9) & (np.abs(y - 12.8) < 1.1) & (np.abs(z - 2.9) < 2.3)
    if not q.any():
        return v
    X, Y, Z = x[q], y[q], z[q]
    P = np.stack([X, Y, Z], -1).astype(float)
    u = X + 2.6 + 0.07 * np.sin(2.6 * Z + 0.4) + 0.05 * f_(P, 0.6, 941, 2)
    out = 0.40 * np.exp(-np.abs(u / (0.40 + 0.10 * sm(2.4, 1.5, Z))) ** 2.4) * sm(4.7, 3.2, Z) - 0.035 * f_(P, 0.40, 942, 3) - 0.012 * f_(P, 0.11, 943, 2)
    w = v[q] - out * sm(1.25, 1.7, Z)
    for (a, b, c), r in (((-2.98, 12.63, 2.64), (0.265, 0.30, 0.42)), ((-2.23, 12.67, 2.78), (0.235, 0.28, 0.33))):
        w = smax(w, (1 - np.sqrt(((X - a) / r[0]) ** 2 + ((Y - b) / r[1]) ** 2 + ((Z - c - 0.3 * (X - a)) / r[2]) ** 2)) * r[0] + 0.012 * f_(P, 0.15, 944, 2), 0.07)
    w = smax(w, 0.064 + 1.1 * (X + 2.6) ** 2 - np.hypot(Y - 12.665, (Z - 2.70) * 0.85) - 9 * np.maximum(np.abs(X + 2.6) - 0.30, 0), 0.03)
    v[q] = w
    return v


# the column is the foot of an arch that leans back to the wall: places on its axis, radius
ARCH = np.array([(-5.0, -2.0, 0.55, 0.72), (-5.0, -2.0, 0.95, 0.50), (-5.0, -2.0, 1.5, 0.385), (-5.0, -2.0, 2.2, 0.375), (-5.0, -2.0, 3.3, 0.345), (-4.98, -2.10, 4.1, 0.40), (-4.88, -2.55, 5.1, 0.50),
                 (-4.70, -3.45, 6.05, 0.62), (-4.50, -4.75, 6.85, 0.80), (-4.30, -6.40, 7.45, 1.05), (-4.2, -8.2, 7.9, 1.35)])


def trunk(x, y, z):
    out = np.full(np.shape(x), 9.0)
    q = (np.abs(x + 4.7) < 3.4) & (y < 0.2) & (z < 10.5)
    if q.any():
        P, best = np.stack([x[q], y[q], z[q]], -1), np.full(int(q.sum()), 9.0)
        for a, b in zip(ARCH[:-1], ARCH[1:]):
            e = b[:3] - a[:3]
            t = np.clip(((P - a[:3]) @ e) / (e @ e), 0, 1)
            best = np.minimum(best, np.linalg.norm(P - a[:3] - t[:, None] * e, axis=1) - (a[3] + (b[3] - a[3]) * t))
        out[q] = best
    return out


def gallery(x, y, z):
    """The big hollow with what stands in it, without any roughness: how far from walls and roof, how far from what lies below (banks, shelf, ledge, bed)."""
    low = sm(6.4, 5.7, z)
    yn = HIGHER + (NEAR - HIGHER) * low - 1.6 * sm(16, 30, z)
    yn = yn + 5.05 * sm(-12.2, -13.4, x) * sm(8.6, 5.6, z)           # upstream the wall steps up to the water
    yn = yn + 0.210 * np.clip(-24 - x, 0, 99) ** 2                   # and there the river comes round a bend: from nowhere does one see an end
    ledge = sm(LEDGE[0] - 0.5, LEDGE[0] + 0.2, x) * sm(LEDGE[1] + 0.5, LEDGE[1] - 0.2, x)
    yf = 13.55 - (0.62 - 0.24 * sm(1.5, 3.0, x)) * ledge * sm(6.6, 5.2, z) + 1.2 * sm(16, 30, z)
    bank = 9.75 + 3.8 * sm(1.6, 6.2, z) + 0.75 * np.exp(-((z - 0.75) / 0.75) ** 2)      # elsewhere it comes down to the water, undercut above it
    yf = np.where(z < 7, np.minimum(yf, bank + 9 * sm(0.35, 1.0, ledge)), yf)
    yf = yf - 0.150 * np.clip(x - 35, 0, 99) ** 2 + 0.03 * np.clip(-24 - x, 0, 99) ** 2      # and goes round another
    roof = 44.6 + 1.6 * np.sin(x / 7.5 + 0.6) + 0.9 * np.sin(y / 4.1 + x / 11.0) - 4.3 * np.exp(-(x * x + (y - 0.5) ** 2) / 7.5 ** 2) - z      # it comes down to the shaft
    v = smin(smin(y - yn, yf - y, 1.5), roof, 6.0)
    # the near side: shelf, the noses that shut it in up and down the river, the low bank below them
    up = np.clip(-1.0 - y, 0, 5.5)                                   # they rise towards the wall
    a, b = SHELF[0] + 0.45 + 0.32 * np.sin(1.9 * y + 0.6) + 0.14 * np.sin(4.7 * y), SHELF[1] - 0.12 + 0.24 * np.sin(2.1 * y + 4.7) + 0.09 * np.sin(5.3 * y + 3.3)      # where they begin to rise: no straight line
    top = SHELF[3] + (3.6 + 0.62 * up + 0.5 * np.sin(1.3 * y + 0.9 * x)) * sm(a, SHELF[0] - 1.25, x) + (1.35 + 0.40 * up + 0.3 * np.sin(1.9 * y + 1.1)) * sm(b, SHELF[1] + 0.85, x)
    top = top + (0.32 + 0.23 * up - 0.9 - (1.35 + 0.40 * up + 0.3 * np.sin(1.9 * y + 1.1))) * sm(0.9, 2.6, x)
    edge = SHELF[2] - 0.30 * sm(-0.9, 1.0, x) + 0.12 * np.sin(1.7 * x) * (np.abs(x + 9.0) > 0.5) * sm(-0.9, 1.0, x)
    soft = 0.45 + 0.30 * np.sin(1.3 * x + 0.8) * np.sin(0.47 * x)      # their edges are worn round, here more, there less
    a, b = LEDGE[0] + 0.45 + 0.28 * np.sin(2.3 * y) + 0.10 * np.sin(5.1 * y + 1.0), LEDGE[1] + 0.05 + 0.16 * np.sin(2.0 * y + 1.0)
    far = LEDGE[3] + 2.4 * sm(a, LEDGE[0] - 0.8, x) + 1.9 * sm(b, LEDGE[1] + 0.95, x)
    low_ = np.minimum(smax(y - edge, z - top, soft), smax(LEDGE[2] + 0.03 - y, z - np.where(ledge > 0.02, far, -9), soft))
    d = np.abs(steps_at(x, y)[1])                                     # the first steps up to the camp stand out onto the ledge
    low_ = np.minimum(low_, smax(d - 1.05, z - stair(x, y), 0.12))
    low_ = np.where((x > 2.8) & (x < 7.2) & (y > 11.0) & (y < 14.4) & (z < 4), smin(low_, grown(x, y, z), 0.10), low_)
    low_ = np.minimum(low_, z + 3.2)
    # column, bulge, rib
    v = smin(v, trunk(x, y, z), 0.20 + 0.55 * sm(4.3, 6.0, z))
    a = ((x + 0.4) / 2.75) ** 4 * 1.5 + np.where(z < 18, ((z - 18.0) / 5.6) ** 4 * 1.4, ((z - 18.0) / 7.5) ** 4 * 1.2)
    v = smin(v, 0.72 * (y + 1.0 + np.clip(a, 0, 12)), 0.9)
    q = np.abs((z - 14.5) / np.where(z < 14.5, 2.3, 4.0))
    v = smin(v, np.hypot(x - RIB[0], y - RIB[1]) - RIB[2] * np.sqrt(np.clip(1 - np.clip(q, 0, 1) ** 4, 0, 1)) + 3.0 * np.clip(q - 1, 0, 3), 0.18)
    v = bridge(x, y, z, v)
    # the crack at the shelf's edge that holds the staff
    low_ = np.maximum(low_, np.minimum(np.minimum(0.085 - np.abs(x + 9.0) * 1.1, y + 1.30), np.minimum(z + 0.55, 1.4 - z)))
    return v, low_


def camp(x, y, z):
    """The way up, the dry room, its window over the river: walls and floor of each."""
    d = np.abs(steps_at(x, y)[1])
    h, g = smin(z - stair(x, y), grown(x, y, z), 0.10), z - slope(x, y)      # the steps are in the floor only: walls and roof follow the slope
    way = np.minimum(0.88 - 0.10 * np.abs(g - 1.0) ** 2 - d, 2.52 - 0.55 * (d / 0.8) ** 2 - g)
    way = smax(way, NICHE[3] - np.sqrt((x - NICHE[0]) ** 2 + (y - NICHE[1]) ** 2 + (0.8 * (z - NICHE[2])) ** 2), 0.25)
    way = np.minimum(way, 1.4 * (y - 11.9))
    cx, cy = 0.5 * (CAMP[0] + CAMP[1]), 0.5 * (CAMP[2] + CAMP[3])
    q = (np.abs((x - cx) / (cx - CAMP[0])) ** 3.2 + np.abs((y - cy) / (cy - CAMP[2])) ** 3.2) ** (1 / 3.2)
    room = np.minimum((1 - q) * 3.0, CAMP[5] + 0.25 - 1.1 * np.clip(q, 0, 1.2) ** 5 - z)
    u = np.minimum(x + 1.70 * np.clip(14.25 - y, 0, 1.7), np.maximum(x, WINDOW[0]))      # splayed upstream: from it one sees the staff on the other bank
    w = np.minimum(1 - np.sqrt(((u - WINDOW[0]) / WINDOW[1]) ** 2 + (np.minimum(z - 7.62, 0) / (7.62 - WINDOW[2]) + np.maximum(z - 7.62, 0) / (WINDOW[3] - 7.62)) ** 2), 1.0) * 0.95
    w = np.minimum(w, np.minimum(y - 12.4, 15.0 - y))
    return (way, h), (room, z - CAMP[4]), (w, np.full(np.shape(x), 9.0))


def pitch(x, y, z):
    """The last passage, the place over the drop with the shaft: walls and floor of each."""
    h = z - HEAD[3]
    p = np.minimum(HEAD[2] + 0.04 - 0.05 * (h - 1.5) ** 2 * (h > 1.5) - np.abs(y), 2.75 - 0.42 * np.abs(y) ** 2.2 - h)
    p = np.minimum(p, np.minimum(x - HEAD[0], -1.2 - x))
    q = np.hypot((x - SHAFT[0]) / SHAFT[2], (y - SHAFT[1]) / SHAFT[3])
    s = np.minimum((1 - q) * 1.25, np.minimum(3.0 - 0.5 * q ** 3 - h, z - 39.5))
    bridge = np.hypot((x + 0.35) * 0.9, z - 55.50) - 0.31              # a stone that stuck over the drop: her two bolts sit under it
    return (p, h), (np.minimum(s, bridge), np.full(np.shape(x), 9.0))


def pinned(P, k=1.0):
    out = np.zeros(P.shape[:-1])
    for x, y, z, r in PINS:
        out = np.maximum(out, np.exp(-(((P - [x, y, z]) ** 2).sum(-1) / (r * k) ** 2) ** 2))
    return out


def within(v, a, b, soft):
    """1 between a and b, falling to 0 over soft on both sides."""
    return sm(a - soft, a, v) * sm(b + soft, b, v)


def rough(P, fine=0.0):
    """Metres deeper into the rock. fine (0 to 1): how much of the small forms."""
    x, y, z = P.T
    warp = P + 0.35 * np.stack([f_(P, 1.6, 703, 2), f_(P, 1.6, 704, 2), f_(P, 1.6, 705, 2)], -1)
    n = 0.40 * f_(P, 7.5, 701, 3) + 0.15 * f_(P, 2.3, 702, 3) + 0.17 * dish(warp, 1.35, 706, (0.60, 1.0, 1.0)) - 0.05
    high = sm(6.0, 9.0, z) * (1 - sm(12.6, 13.6, y) * sm(11.0, 10.0, z))      # not in the dry room
    if high.any():                                                   # flutes: water came down here
        u = (x + 0.6 * y) / 0.95 + 1.5 * f_(P * [1, 1, 0.12], 3.1, 707, 3)
        n = n + high * 0.26 * (np.abs(np.sin(math.pi * u)) - 0.55) * sm(-0.10, 0.45, f_(P * [1, 1, 0.3], 6.0, 708, 2))
    if np.any(fine):
        n = n + fine * (0.080 * dish(warp, 0.50, 709, (0.62, 1.0, 1.0)) - 0.03 + 0.020 * f_(P, 0.40, 710, 3) + 0.007 * f_(P, 0.13, 711, 2))
    for w, a, lo, hi in ((sm(0.2, 1.6, x) * sm(-4.4, -5.6, y) * sm(16.5, 14.5, z), 1.0, -0.04, 0.32),      # the wall with the forty-four tags: never in front of them
                         (sm(11.0, 12.2, y) * sm(6.8, 4.6, z) * within(x, -8.8, 5.4, 1.4), 0.8, -0.12, 0.28),      # the far ledge's wall
                         (sm(1.3, 0.8, np.hypot(x + 5.0, y + 2.0)) * sm(5.6, 5.0, z), 0.62, -0.10, 0.13),      # the column
                         (within(x, -4.2, 2.4, 0.8) * within(y, -3.2, 0.5, 0.8) * within(z, 12.0, 24.0, 1.5), 0.6, -0.14, 0.25)):      # what he pushes off from
        n = n + (np.clip(a * n, lo, hi) - n) * w
    return n * (1 - pinned(P))


def bent(P):
    """Nothing here is straight: where a place is looked up, a little aside from where it is."""
    x, y, z = P.T
    k = (1 - pinned(P, 1.8)) * np.where(z > 38, 0.6, 1.0)
    k = k * (1 - 0.55 * sm(1.4, 0.8, np.hypot(x + 5.0, y + 2.0)) * sm(5.4, 4.8, z))
    d = np.stack([0.55 * f_(P, 3.6, 721, 3) + 0.16 * f_(P, 1.1, 722, 2), 0.42 * f_(P, 3.1, 723, 3) + 0.14 * f_(P, 1.0, 724, 2), 0.40 * f_(P, 3.4, 725, 3) * sm(1.8, 3.5, z)], -1)
    d[:, 1] *= 1 - 0.75 * within(x, -4.4, 2.6, 0.8) * within(z, 11.5, 25.0, 1.0) * (y < 1)      # the bulge stays a metre from the rope
    tags = sm(0.2, 1.6, x) * sm(-4.0, -5.4, y) * sm(16.5, 14.5, z)
    d[:, 1] = d[:, 1] + (np.clip(d[:, 1], -0.03, 0.25) - d[:, 1]) * tags
    return P + d * k[:, None]


def part2(x, y, z, fine=None):
    """The whole of part 2. fine: how much of the small forms (0 to 1), None for the plain shape."""
    rooms = [gallery(x, y, z), *camp(x, y, z), *pitch(x, y, z)]
    v = np.max([np.minimum(w, f) for w, f in rooms], axis=0)
    if fine is None:
        return v
    q = np.abs(v) < 1.6
    P = np.stack([x[q], y[q], z[q]], -1).astype(float)
    X, Y, Z = P.T
    n = rough(P, fine[q] if np.ndim(fine) else np.full(len(P), float(fine)))
    even = 0.035 * f_(P * [1, 1, 0], 0.9, 713, 3) + 0.014 * f_(P * [1, 1, 0], 0.25, 714, 2)      # floors stay where feet expect them
    B = bent(P)
    gw, gl = gallery(*B.T)
    tread = within(X, SHELF[0] + 0.3, SHELF[1] - 0.1, 0.5) * sm(0.2, -0.4, Y) + within(X, LEDGE[0] + 0.3, LEDGE[1] - 0.2, 0.5) * sm(9.0, 9.5, Y)
    on = tread * sm(0.60, 0.15, np.abs(Z - np.where(Y < 5, SHELF[3], LEDGE[3])))
    out = smin(gw + n, gl + 0.55 * n * (1 - on) + even * on, 0.10 + 0.55 * (1 - pinned(P)) * sm(3.0, 1.6, np.abs(Z)))      # no corner is sharp where rock meets rock
    inner = np.clip(0.55 * n, -0.10, 0.24)
    for k, (w, f) in enumerate(rooms[1:]):
        a = w[q] + inner
        if k == 4:                                                   # the shaft is fluted
            a = w[q] + np.clip(0.42 * n, -0.08, 0.25) + 0.13 * (np.abs(np.sin(3.5 * np.arctan2(Y - SHAFT[1], X - SHAFT[0]) + 1.2 * f_(P * [1, 1, 0.1], 2.5, 712, 2))) - 0.5) * sm(54.2, 53.0, Z)
        a = smin(a, f[q] + 0.7 * even, 0.30) if k == 1 else np.minimum(a, f[q] + 0.7 * even)
        out = smax(out, a, 0.42) if k == 2 else np.maximum(out, a)      # the window's edge is worn round
    v[q] = out
    return v


def cut(box, step, field):
    """The surface of field(x, y, z) in this box; it looks into the open."""
    from skimage import measure
    ax = [np.arange(math.floor(a / step), math.ceil(b / step) + 1) * step for a, b in (box[:2], box[2:4], box[4:])]
    g = np.empty([len(a) for a in ax], F)
    for i in range(0, len(ax[0]), 12):
        X, Y, Z = np.meshgrid(ax[0][i:i + 12], ax[1], ax[2], indexing="ij")
        g[i:i + 12] = field(X, Y, Z)
    V, T, _, _ = measure.marching_cubes(g, 0.0)
    e = [np.take(V[:, k].astype(int), T[:4000, 0]) for k in range(3)]
    V = V * step + [a[0] for a in ax]
    n = np.cross(V[T[:4000, 1]] - V[T[:4000, 0]], V[T[:4000, 2]] - V[T[:4000, 0]])      # which way do they look? asked of the grid itself
    c = np.stack(e, 1)
    lim = np.array(g.shape) - 2
    c = np.clip(c, 1, lim)
    d = np.stack([g[tuple((c + o).T)] - g[tuple((c - o).T)] for o in np.eye(3, dtype=int)], 1)
    if ((n * d).sum(1) > 0).mean() < 0.5:
        T = T[:, ::-1]
    return V, T


def only(V, T, keep):
    T = T[keep]
    used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3)


FINE = {"near": ((-14.6, 4.0, -9.0, 0.3, -1.6, 8.2), 0.080), "bulge": ((-6.0, 4.6, -9.0, 0.6, 10.2, 26.0), 0.100), "far": ((-11.6, 17.0, 8.9, 21.2, -1.6, 10.2), 0.080)}
PANE = ((10.0, 15.9, 12.3, 15.5, 6.25, 9.2), 0.045)                    # round the window, where one stands with one's nose at the rock
EYE = ((-4.3, -0.9, 12.0, 13.7, 1.62, 4.9), 0.032)                     # round the hole through the rock
REST = ((-36.0, 48.0, -10.5, 18.5, -3.6, 48.6), 0.25)


def inside(P, box, by=0.0):
    x0, x1, y0, y1, z0, z1 = box
    return np.minimum(np.minimum(np.minimum(P[..., 0] - x0, x1 - P[..., 0]), np.minimum(P[..., 1] - y0, y1 - P[..., 1])), np.minimum(P[..., 2] - z0, z1 - P[..., 2])) - by


def fade(box):
    """The small forms of a fine piece fade out towards its edge, so that it lies on the coarse one there."""
    return lambda x, y, z: sm(0.05, 0.75, inside(np.stack([x, y, z], -1), box))


def normals(V, T):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n = np.stack([np.bincount(T.ravel(), np.repeat(fn[:, k], 3), len(V)) for k in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def hollowness(V, T, n, turns=3):
    """0 in a hollow, 1 on an edge, about 0.55 on what is flat: how the points round it lie, looked at along its normal."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    c = np.maximum(np.bincount(i, minlength=len(V)), 1)
    mean = lambda q: np.stack([np.bincount(i, q[j, k], len(V)) for k in range(q.shape[1])], 1) / c[:, None]      # noqa: E731
    m = V
    for _ in range(turns):
        m = mean(m)
    size = np.sqrt(np.bincount(i, ((V[i] - V[j]) ** 2).sum(1), len(V)) / c)
    h = ((V - m) * n).sum(1) / np.maximum(size, 1e-6)
    h = 0.6 * h[:, None] + 0.4 * mean(h[:, None])
    return np.clip(0.55 + 0.95 * h[:, 0], 0, 1)


def surface_part(V, T, kind=1.0, clay=0.0, wet=0.0, dark=0.0, smooth=62.0, mat="Rock"):
    """A part for H.write: kind 1 rock, 2 clay, 3 sand, 4 pebbles; colour: edge or hollow, water that runs down, clay on it, darkness."""
    n = normals(V, T)
    full = lambda v: np.broadcast_to(np.asarray(v, float), (len(V),))      # noqa: E731
    d = W.part(V, T, mat=mat, smooth=smooth, kind=full(kind), cav=hollowness(V, T, n), wet=np.clip(full(wet), 0, 1), mud=np.clip(full(clay), 0, 1), soot=np.clip(full(dark), 0, 1))
    return d


def looks(V, T, sand=None):
    """What lies where, by the place and by how it looks up."""
    x, y, z = V.T
    up = normals(V, T)[:, 2]
    m, k = f_(V, 1.9, 731, 3), f_(V, 0.45, 732, 3)
    level = sm(0.55, 0.88, up)
    clay = level * np.clip(0.75 + 0.7 * m, 0, 1) * sm(5.2, 3.6, z) + 0.35 * sm(0.2, 0.55, up) * sm(4.6, 3.9, z)
    run = sm(0.18, 0.55, f_(V * [1, 1, 0.10], 0.75, 733, 4)) * sm(0.6, 0.2, up)      # where water comes down the wall
    kind = np.ones(len(V))
    if sand is not None:
        s_ = level * sand
        kind, clay = 1 + 2 * s_, clay * (1 - s_)
    kind = np.where(z < -2.0, 1 + 3 * sm(0.3, 0.7, up), kind)
    return dict(kind=kind, clay=np.clip(clay + 0.12 * k * clay, 0, 1), wet=run)


def tucked(V, T, boxes, deep=0.12, keep=0.45):
    """A coarse piece round fine ones: what lies well inside a fine box goes, the rim of it sinks into the rock."""
    n, d = normals(V, T), np.full(len(V), -9.0)
    for b in boxes:
        d = np.maximum(d, inside(V, b))
    V = V - n * (deep * sm(0.04, 0.30, d))[:, None]
    return only(V, T, d[T].min(1) < keep)


def write(name, parts, walk=0):
    """walk: so many triangles for the plain shape that one bumps into."""
    H.OUT = OUT
    H.write("SM_River27_" + name, parts)
    if os.environ.get("TD_RIVER27_KEEP"):                            # for a look at it without the engine
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        np.savez(os.path.join(os.environ["TD_RIVER27_KEEP"], "r27_%s.npz" % name), V=np.concatenate([p["V"] for p in parts]), T=np.concatenate([p["T"] + k for p, k in zip(parts, o)]),
                 N=np.concatenate([p["N"] for p in parts]), C=np.concatenate([p["col"] for p in parts]), K=np.concatenate([p["uv"][1][..., 0] for p in parts]), F=np.concatenate([p["uv"][2][..., 0] for p in parts]))
    if not walk:
        return
    blocks = []
    for p in parts:
        used, inv = np.unique(p["T"], return_inverse=True)
        blocks.append((p["V"][used] / 1000.0, inv.reshape(-1, 3)))
    if walk > 100:                                                   # the parts as one skin with so many triangles
        o = np.cumsum([0] + [len(v) for v, _ in blocks])
        blocks = [skin(np.concatenate([v for v, _ in blocks]), np.concatenate([t + k for (_, t), k in zip(blocks, o)]))]
    out = []
    for v, t in blocks:
        n = len(t) / walk if walk > 100 else walk                      # so many seen triangles become one
        w, u = (v, t) if len(t) < 700 or n <= 1 else near_enough(v, t, n)
        out.append((w, u))
    o = np.cumsum([0] + [len(v) for v, _ in out])
    V, T = np.concatenate([v for v, _ in out]), np.concatenate([t + k for (_, t), k in zip(out, o)])
    z = np.zeros((len(T), 3, 2))
    H.write("SM_River27_%s_Walk" % name, [dict(V=V * 1000.0, T=T, N=H.corner(V * 1000.0, T, 30.0), uv=[z, z + [1.0, 0.0], z], col=np.tile([0.6, 0, 0, 0], (len(V), 1)), mat="Rock")])


def plain_walk(name, V, T):
    z = np.zeros((len(T), 3, 2))
    H.write("SM_River27_%s_Walk" % name, [dict(V=np.asarray(V, float) * [1000.0, -1000.0, 1000.0], T=T[:, ::-1], N=H.corner(np.asarray(V, float) * [1000.0, -1000.0, 1000.0], T[:, ::-1], 30.0), uv=[z, z + [1.0, 0.0], z],
                                               col=np.tile([0.6, 0, 0, 0], (len(V), 1)), mat="Rock")])


def skin(V, T):
    """Corners that lie on one another become one."""
    key = np.round(V * 2000).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V, T = V[first], inv.ravel()[T]
    return V, T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]


def near_enough(V, T, n):
    """The same surface with a triangle for every n, more of them when it strays from what one sees: a foot must not stand on air."""
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in T])
    for turn in range(5):
        w, u = W.flat(V, T, faces=int(len(T) / n))
        P = np.concatenate([w[u].mean(1)] + [w[u][:, [i, (i + 1) % 3]].mean(1) for i in range(3)])
        off = np.array([b.find_nearest(p)[3] for p in P])
        if off.max() < 0.16 and (off > 0.08).mean() < 0.01 or n < 2:
            break
        n /= 1.35
    print("   walk: %d of %d triangles, strays %.3f m at most" % (len(u), len(T), off.max()), flush=True)
    return w, u


def gallery_all():
    """The gallery in four pieces and the camp, which is cut out of the same block as the far bank."""
    q = {}
    for k in ("near", "bulge", "far"):
        b, st = FINE[k]
        fa = fade(b)
        q[k] = cut(b, st, lambda x, y, z: part2(x, y, z, fa(x, y, z)))
        print("   %s: %d triangles" % (k, len(q[k][1])), flush=True)
    V, T = cut(REST[0], REST[1], lambda x, y, z: part2(x, y, z, 0.0))
    c = V[T].mean(1)
    p = np.max([np.minimum(w, f) for w, f in pitch(*c.T)], axis=0) - np.minimum(*gallery(*c.T))
    e = np.hypot((c[:, 0] - SHAFT[0]) / SHAFT[2], (c[:, 1] - SHAFT[1]) / SHAFT[3])
    away = (c[:, 2] > 39.0) & ((e < 1.55) | (p > 0) & (c[:, 2] > 46)) | (c[:, 2] > 49.5)      # the shaft belongs to the pitch
    inn = np.max([np.minimum(w, f) for w, f in camp(*c.T)], axis=0) > np.minimum(*gallery(*c.T))
    V, T = only(V, T, ~away & ~(inn & (c[:, 1] > 13.0) & (c[:, 2] < 11)))
    V, T = tucked(V, T, [FINE[k][0] for k in FINE])
    c, n = V[T].mean(1), normals(V, T)[T].mean(1)
    roof, bed = c[:, 2] > 36, (c[:, 2] < -2.3) | (c[:, 2] < -1.2) & (n[:, 2] > 0.6)
    near = ~roof & ~bed & (c[:, 1] < 4.3)
    far = ~roof & ~bed & ~near
    out = {"Gallery": [only(V, T, near), q["near"], q["bulge"]], "Gallery_Far": [only(V, T, far)], "Gallery_Roof": [only(V, T, roof)], "Gallery_Bed": [only(V, T, bed)]}
    out["Camp3"] = []
    fa = fade(FINE["far"][0])
    for V, T in [tucked(*q["far"], [PANE[0], EYE[0]])] + [cut(*k, lambda x, y, z: part2(x, y, z, fa(x, y, z))) for k in (PANE, EYE)]:
        c = V[T].mean(1)
        rooms = np.max([np.minimum(w, f) for w, f in camp(*c.T)], axis=0) - np.minimum(*gallery(*c.T))
        a = (rooms > 0) & (c[:, 1] > 12.75)
        out["Gallery_Far"].append(only(V, T, ~a))
        out["Camp3"].append(only(V, T, a))
    for k, l_ in out.items():
        parts = []
        for v, t in l_:
            sand = sm(6.0, 7.0, v[:, 0]) * (v[:, 2] < 6.5) * (v[:, 2] > 5.4) if k == "Camp3" else None
            parts.append(surface_part(v, t, **looks(v, t, sand)))
        write(k, parts, {"Gallery_Roof": 8, "Gallery_Bed": 4}.get(k, 5))


def pitch_piece():
    """The last passage, the ledge over the drop, the shaft down to the gallery's roof and a rim of that roof round it."""
    b = (-17.3, 3.6, -3.0, 3.0, 38.6, 57.2)
    V, T = cut(b, 0.085, lambda x, y, z: part2(x, y, z, sm(40.5, 43.0, z)))
    c = V[T].mean(1)
    p = np.max([np.minimum(w, f) for w, f in pitch(*c.T)], axis=0) - np.minimum(*gallery(*c.T))
    e = np.hypot((c[:, 0] - SHAFT[0]) / SHAFT[2], (c[:, 1] - SHAFT[1]) / SHAFT[3])
    V, T = only(V, T, (p > 0) & (c[:, 2] > 41) | (c[:, 2] > 46.5) | (e < 2.1))
    q = np.hypot((V[:, 0] - SHAFT[0]) / SHAFT[2], (V[:, 1] - SHAFT[1]) / SHAFT[3])
    V = V - normals(V, T) * (0.10 * sm(1.7, 2.1, q) * (V[:, 2] < 46.5))[:, None]
    k = looks(V, T)
    up = normals(V, T)[:, 2]
    k["clay"] = np.clip(sm(0.6, 0.9, up) * (V[:, 2] > 52.5) * (0.75 + 0.8 * f_(V, 1.3, 751, 3)), 0, 1)
    k["wet"] = np.clip(k["wet"] + 0.5 * (V[:, 2] < 53.0) * sm(0.0, 0.5, f_(V * [1, 1, 0.15], 0.9, 752, 3)), 0, 1)
    write("PitchHead", [surface_part(V, T, **k)], 26000)


# ------------------------------------------------------------------ part 1, in the frame of mission 2.6
WAY = np.array([(13.4, 0.42), (15.2, 0.43), (16.5, 0.45), (17.1, 0.60), (17.9, 0.93), (21.5, 1.05), (25.5, 0.57), (29.0, 1.45), (33.0, 2.53), (37.0, 2.75), (40.5, 2.47), (43.0, 2.85), (46.5, 3.0)])
PASS_PINS = [(17.9, -1.05, 0.05, 0.4), (25.5, 2.55, -2.6, 0.4), (33.0, 0.55, -5.2, 0.4), (40.5, 4.45, -7.5, 0.4)]


MOUTH = 13.75


def way_y(x):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(WAY[:, 0], WAY[:, 1])(np.clip(x, WAY[0, 0], WAY[-1, 0]))


def way_floor(x):
    a = np.where(x < 17, -1.2 - 0.3 * np.clip((x - 13.5) / 3.5, 0, 1), -1.5 - 7.6 * np.clip((x - 17) / 24.0, 0, 1))
    q = np.clip((x - 41.0) / 5.0, 0, 1) * 8                           # steps down in the rift
    return a - 1.9 / 8 * (np.floor(q) + sm(0.0, 0.25, q - np.floor(q))) * (x > 41)


def part1(x, y, z, fine=None, more=0.0):
    h, d = z - way_floor(x), y - way_y(x)
    # the gap: his shoulders touch, but a man goes through upright
    wide = 0.450 + 0.6 * sm(16.4, 17.2, x) + np.where(d > 0, 0.20 * np.exp(-((x - 14.9) / 0.45) ** 2), 0.24 * np.exp(-((x - 15.95) / 0.42) ** 2))      # straight on for his shoulders, but one wall after the other falls back
    gap = smin(wide * (1 - 0.13 * np.clip((h - 1.15) / 0.95, -1.2, 1) ** 2) - np.abs(d), 2.13 + 0.5 * sm(16.5, 17.2, x) - 2.8 * np.clip(d, -0.6, 0.6) ** 2 - h, 0.14)
    k = sm(14.0, 14.9, x)                                             # it begins with the outline of the hole in the heading's end, a hand wider
    gap = (W.hole(y, z + 1.2) + 0.10) * (1 - k) + gap * k
    gap = np.minimum(gap, np.minimum(17.6 - x, x - MOUTH))
    k = sm(17.0, 18.0, x) * sm(41.6, 40.6, x)
    a, up = 0.9 + 1.1 * k, 1.75 + 0.30 * sm(41, 42, x) - 0.25 * k
    tube = (1 - np.sqrt((d / a) ** 2 + ((h - up + 0.05) / (2.1 - 0.55 * k)) ** 2)) * np.minimum(a, 1.5)
    tube = np.minimum(tube, np.minimum(x - 16.7, 46.4 - x))
    v = np.maximum(gap, tube)
    if fine is None:                                                 # the plain shape, in the gap a little wider than one sees it: nothing there may catch a shoulder
        return np.minimum(v + more * sm(17.4, 16.6, x), h)
    q = np.abs(np.minimum(v, h)) < 0.7
    P = np.stack([x[q], y[q], z[q]], -1).astype(float)
    pin = np.zeros(len(P))
    for a_, b_, c_, r_ in PASS_PINS:
        pin = np.maximum(pin, np.exp(-(((P - [a_, b_, c_]) ** 2).sum(-1) / r_ ** 2) ** 2))
    warp = P + 0.12 * np.stack([f_(P, 0.8, 761, 2), f_(P, 0.8, 762, 2), f_(P, 0.8, 763, 2)], -1)
    n = 0.22 * f_(P, 3.4, 764, 3) + 0.08 * f_(P, 1.0, 765, 3) + 0.105 * dish(warp, 0.55, 766, (0.62, 1.0, 1.0)) + 0.030 * dish(warp, 0.21, 767, (0.62, 1.0, 1.0)) - 0.03
    tight = sm(17.4, 16.6, P[:, 0])
    n = (n + (np.clip(0.85 * n, -0.015, 0.32) - n) * tight) * sm(13.9, 14.7, P[:, 0])
    even = 0.045 * f_(P * [1, 1, 0], 1.1, 768, 3) + 0.014 * f_(P * [1, 1, 0], 0.25, 769, 2)
    out = np.minimum(v, h)
    out[q] = smin(v[q] + np.clip(n, -0.16, 0.34) * (1 - pin), h[q] + even * (1 - 0.6 * tight), 0.05 + 0.28 * (1 - tight))
    return out


def passage():
    V, T = cut((13.5, 46.8, -2.2, 6.0, -11.8, 3.2), 0.070, lambda x, y, z: part1(x, y, z, 1.0))
    c = V[T].mean(1)
    for n, a in (("Gap", (c[:, 0] < 17.05) & ((c[:, 0] > MOUTH + 0.03) | (W.hole(c[:, 1], c[:, 2] + 1.2) < 0.05))), ("ShellPassage", c[:, 0] >= 17.05)):
        v, t = only(V, T, a)
        x, y, z = v.T
        up = normals(v, t)[:, 2]
        h = z - way_floor(x)
        clay = sm(0.55, 0.9, up) * np.clip(0.8 + 0.8 * f_(v, 1.2, 771, 3), 0, 1) + 0.5 * sm(0.55, 0.15, h + 0.25 * f_(v, 0.6, 772, 3)) * (up < 0.7)      # last winter's mud, and how high it stood
        dark = sm(43.0, 46.2, x) if n == "ShellPassage" else 0.0
        if n == "Gap":                                               # what one bumps into in the gap has a shape of its own: smooth, and without the ring that closes it towards the heading
            a, b = cut((13.5, 17.6, -0.9, 2.1, -1.9, 3.0), 0.06, lambda x, y, z: part1(x, y, z, None, 0.035))
            e = a[b].mean(1)[:, 0]
            a, b = only(a, b, (e > MOUTH + 0.05) & (e < 17.08))
            plain_walk(n, a, b)
        write(n, [surface_part(v, t, kind=1.0 + (0.0 if n == "Gap" else 0.55), clay=clay, wet=0.25 * sm(0.2, 0.6, f_(v * [1, 1, 0.15], 0.8, 773, 3)), dark=dark)], 0 if n == "Gap" else 30000)


# ------------------------------------------------------------------ stones
HORN = np.array([(-0.40, -0.66, 0.60, 0.60), (0.0, -0.52, 0.50, 0.48), (0.25, -0.41, 0.44, 0.39), (0.80, -0.30, 0.385, 0.31), (1.25, -0.225, 0.355, 0.245), (1.46, -0.245, 0.345, 0.255), (1.70, -0.200, 0.325, 0.215),
                 (1.90, -0.155, 0.300, 0.165), (2.05, -0.055, 0.265, 0.105), (2.17, 0.125, 0.165, 0.015)])      # height, its side to the river, its side to the wall, half its width


def horn(x, y, z):
    """The spike: a horn of stone that leans back from the river, m from its skin. A loop holds at 1.70, and on the stump at 1.25."""
    from scipy.interpolate import PchipInterpolator
    a, b, w = (PchipInterpolator(HORN[:, 0], HORN[:, i])(np.clip(z, -0.4, 2.17)) for i in (1, 2, 3))
    m, r = 0.5 * (a + b), 0.5 * (b - a)
    t = np.arctan2((y - m) / r, (x - 0.04 * np.sin(1.7 * z)) / w)
    keel = 1 + 0.07 * np.cos(2 * t + 0.9 + 0.8 * z) + 0.045 * np.cos(5 * t + 2.0 - 0.7 * z)
    v = (np.hypot((x - 0.04 * np.sin(1.7 * z)) / w, (y - m) / r) / keel - 1) * np.minimum(w, r)
    return np.where(z > 2.17, np.sqrt(x ** 2 + (y - 0.145) ** 2 + (z - 2.17) ** 2), v), t


def broken(P):
    """The break: over it (positive) the piece that goes, under it the stump."""
    return P[..., 2] - 1.40 - 0.20 * P[..., 0] - 0.32 * P[..., 1] - 0.050 * f_(P, 0.16, 781, 3) - 0.020 * f_(P, 0.05, 782, 2) - 0.035 * np.abs(f_(P, 0.10, 783, 2))


def stones():
    def spike(x, y, z, side):
        P = np.stack([x, y, z], -1)
        v, t = horn(x, y, z)
        calm = 1 - 0.7 * np.exp(-((z - 1.70) / 0.10) ** 2) - 0.7 * np.exp(-((z - 1.25) / 0.08) ** 2)
        flute = np.abs(np.sin(3.5 * t + 1.6 * f_(P * [1, 1, 0.35], 0.6, 787, 2))) - 0.6
        v = v + calm * (0.055 * f_(P, 0.42, 784, 3) + 0.018 * dish(P, 0.24, 785) + 0.022 * flute * sm(0.3, 0.8, z) + 0.008 * f_(P, 0.09, 786, 2))
        if side:
            v = np.maximum(v, side * broken(P))
        return np.maximum(v, -0.35 - z)
    for n, side in (("Spike", 0), ("Stump", 1), ("SpikeTop", -1)):
        V, T = cut((-0.85, 0.85, -0.85, 0.85, -0.42, 2.32), 0.024, lambda x, y, z: spike(x, y, z, side))
        fresh = np.zeros(len(V)) if not side else sm(0.018, 0.004, np.abs(broken(V)))
        d = surface_part(V, T, kind=1.0, clay=0.25 * sm(0.6, 0.9, normals(V, T)[:, 2]) * (V[:, 2] < 0.6), smooth=48.0)
        d["uv"][2] = np.stack([fresh, 0 * fresh], -1)[T[:, ::-1]]    # UV2.x: a face that broke today, white and dry
        write(n, [d], 1500)
    for k, (a, seed) in enumerate((((0.80, 0.62, 0.56), 1), ((0.70, 0.66, 0.60), 2), ((0.88, 0.55, 0.50), 3))):
        def stone(x, y, z):
            P = np.stack([x, y, z], -1) + 7.3 * seed
            q = np.sqrt((np.abs(x / a[0]) ** 2.5 + np.abs(y / a[1]) ** 2.5 + np.abs(z / a[2]) ** 2.5)) ** (2 / 2.5)
            return (q - 1) * 0.55 + 0.11 * f_(P, 0.80, 790 + seed, 3) + 0.035 * dish(P, 0.42, 793 + seed) + 0.010 * f_(P, 0.13, 796, 2)
        V, T = cut((-1.15, 1.15, -1.0, 1.0, -0.95, 0.95), 0.040, stone)
        write("Boulder_" + "ABC"[k], [surface_part(V, T, kind=1.0, wet=0.8)], 1200)


def tile():
    """T_River27_Shell: scallops as running water leaves them, 2.56 m that come round again; the picture's right is downstream. RG normal, B height, A how open."""
    from scipy.spatial import cKDTree
    N, L = 2048, 2.56
    u = (np.arange(N) + 0.5) / N * L
    X, Y = np.meshgrid(u, u)

    def wave(cell, seed, o=4):
        """Noise that comes round again on all four sides: the square laid round two circles would need a fourth dimension, so its edges are blended instead."""
        P = np.stack([X, Y, 0 * X + seed], -1)
        a = f_(P, cell, 802 + seed, o)
        for ax, s_ in ((0, [0, L, 0]), (1, [L, 0, 0])):
            b = f_(P + s_, cell, 802 + seed, o)
            if ax == 1:
                w0 = sm(0, 1, np.clip(u / 0.35, 0, 1))[:, None]
                c = f_(P + [0, L, 0] + np.array(s_), cell, 802 + seed, o)
                b = b * w0 + c * (1 - w0)
            w = sm(0, 1, np.clip(u / 0.35, 0, 1))
            w = w[:, None] if ax == 0 else w[None]
            a = a * w + b * (1 - w)
        return a
    q = np.stack([(X + 0.030 * wave(0.30, 1, 3)) % L, (Y + 0.030 * wave(0.30, 2, 3)) % L], -1).reshape(-1, 2)

    def hollows(n, seed, deep, lean):
        g = rng(seed)
        c = (np.stack(np.meshgrid(np.arange(n), np.arange(int(n * 1.45))), -1).reshape(-1, 2) + 0.5 + g.uniform(-0.46, 0.46, (n * int(n * 1.45), 2))) / [n, int(n * 1.45)] * L
        k = np.array([1.0, 1.45])                                    # longer with the stream than across it
        d, i = cKDTree(c * k % (L * k), boxsize=L * k).query(q * k % (L * k), k=4, workers=2)
        off = g.uniform(0.0, 0.35, len(c))
        s_ = d ** 2 / (L / n) ** 2 * 1.25 + off[i]                    # where two of them meet stands an edge
        j = s_.argmin(1)
        a = np.arange(len(q))
        dx = (q[:, 0] - c[i[a, j], 0] + 0.5 * L) % L - 0.5 * L
        return ((s_[a, j] - 0.62) * deep * (1 - lean * np.clip(dx / (L / n), -0.7, 0.7))).reshape(N, N)
    h = hollows(15, 803, 22.0, 0.55)
    small = hollows(44, 804, 5.0, 0.45)
    m = sm(-0.10, 0.35, wave(0.75, 3, 3))
    h = h * (0.75 + 0.35 * m) + small * (0.45 + 0.55 * (1 - m)) + 1.5 * wave(0.09, 4, 4) + 0.55 * wave(0.018, 5, 3)
    pits = wave(0.045, 6, 3)
    h -= 3.0 * sm(0.42, 0.62, pits)
    mm = L * 1000 / N
    g = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)), -(np.roll(h, -1, 0) - np.roll(h, 1, 0))], -1) / (2 * mm)
    n = g / np.sqrt(1 + (g ** 2).sum(-1, keepdims=True))
    ao = np.ones_like(h)
    for s_, k, d in ((4, 0.40, 2.5), (18, 0.45, 9.0)):
        b = cv2.GaussianBlur(np.pad(h.astype(np.float32), 80, mode="wrap"), (0, 0), s_)[80:-80, 80:-80]
        ao *= 1 - k * sm(0.0, 1.0, (b - h) / d)
    lo, hi = np.percentile(h, 0.5), np.percentile(h, 99.5)
    im = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, np.clip((h - lo) / (hi - lo), 0, 1), np.clip(ao, 0, 1)], -1)
    cv2.imwrite(os.path.join(OUT, "T_River27_Shell.png"), (im[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))
    print("   scallops: %.0f to %.0f mm" % (lo, hi), flush=True)


def mud():
    """T_River27_Mud: R, G the relief of wet clay where nobody has walked (a tile of 3.3 m: soft lumps, grain, craters under a few drips), B its height, A a noise without any shape in it for what changes from place to place."""
    N, L = 2048, 3300.0                                              # pixels, mm
    fx, fy = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.rfftfreq(N) * N, indexing="ij")
    fr = np.hypot(fx, fy)

    def noise(slope, lo, hi, seed):
        g = rng(seed)
        a = np.where((fr >= lo) & (fr <= hi), np.maximum(fr, 1.0) ** -slope, 0.0) * np.exp(2j * np.pi * g.random(fr.shape))
        n = np.fft.irfft2(a, s=(N, N))
        return n / n.std()
    h = 5.5 * noise(2.3, 3, 60, 851) + 0.75 * noise(1.9, 40, 300, 852) + 0.20 * noise(1.0, 250, 900, 853)
    g = rng(854)
    X, Y = np.meshgrid((np.arange(N) + 0.5) / N * L, (np.arange(N) + 0.5) / N * L)
    for k in range(9):                                               # where water drips from the roof
        c = g.random(2) * L
        for _ in range(int(g.integers(8, 26))):
            p, r = c + g.normal(0, 95.0, 2), g.uniform(5.0, 12.0)
            d = np.hypot((X - p[0] + 0.5 * L) % L - 0.5 * L, (Y - p[1] + 0.5 * L) % L - 0.5 * L) / r
            h = h - np.exp(-d ** 2) * 0.55 * r + 0.22 * r * np.exp(-((d - 1.7) / 0.45) ** 2)
    mm = L / N
    g2 = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)), -(np.roll(h, -1, 0) - np.roll(h, 1, 0))], -1) / (2 * mm)
    n = g2 / np.sqrt(1 + (g2 ** 2).sum(-1, keepdims=True))
    lo, hi = np.percentile(h, 0.5), np.percentile(h, 99.5)
    m = noise(1.75, 3, 240, 855)
    rank = np.empty(N * N)
    rank[np.argsort(m.ravel())] = np.linspace(0, 1, N * N)
    m = np.interp(rank, [0, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1], [0, 0.086, 0.329, 0.537, 0.639, 0.733, 0.871, 0.965, 1]).reshape(N, N)      # spread like the mask the shader was tuned with
    im = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, np.clip((h - lo) / (hi - lo), 0, 1), m], -1)
    cv2.imwrite(os.path.join(OUT, "T_River27_Mud.png"), (im[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))
    print("   clay: %.0f to %.0f mm, slopes up to %.2f" % (lo, hi, np.percentile(np.abs(g2), 99.5)), flush=True)


if __name__ == "__main__":
    import time
    os.makedirs(OUT, exist_ok=True)
    todo = dict(Tile=tile, Mud=mud, Gallery=gallery_all, Pitch=pitch_piece, Passage=passage, Stones=stones)
    for what in sys.argv[1:]:
        t0 = time.time()
        todo[what]()
        print(what, "done in %.0f s" % (time.time() - t0), flush=True)
