"""THE DROP - the rock of mission 3.2 "Night Work": the shelf in the wall of the hole, the level that comes out on it, the second heading.

  python blender/night32/td_night32.py Shelf_A Shelf_B Shelf_C Shelf_D Level Heading      (any of them)

Metres. Origin: where the level comes out into the hole, on the shelf's floor; x along the shelf, y out into the hole, z up (Unreal's directions). The shelf follows a circle:
s metres along it and o metres out from the foot of the wall is x = (60 - o) sin(s / 60), y = 60 - (60 - o) cos(s / 60). The wall is worked out in s, o, z and bent at the end.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_NIGHT32_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "night32")))
sys.path[:0] = [os.path.join(HERE, "..", "shaft31")]

import numpy as np  # noqa: E402

import td_shaft31 as S  # noqa: E402
from td_shaft31 import C, F, H, cut, f_, hash_, hollowness, made, normals, only, rot, sm, smax, smin, solid, stones, unit  # noqa: E402,F401

rng = np.random.default_rng
BENDS, WIDE = 60.0, 1.75                                             # the shelf's circle, how wide it is
GAP = (34.0, 37.5)                                                   # here it has fallen away
NICHE = (48.6, 50.4, 1.2, 1.9)                                       # from, to, how deep, how high
HEAD = 72.0                                                          # the second heading's mouth
MOUTH = (1.10, 2.10)                                                 # half the width and the height of a level
PIECES = {"A": (-14.0, 11.5), "B": (11.5, 33.0), "C": (33.0, 58.0), "D": (58.0, 86.0)}
DOWN, UP = -15.0, 30.0
# seams of ironstone: how high their middle lies over the shelf, how thick they are; td_ue_night32.py knows the same list
SEAMS = [(-13.1, 0.35), (-9.4, 0.60), (-5.2, 0.25), (-2.3, 0.18), (1.42, 0.16), (3.55, 0.42), (6.9, 0.22), (10.3, 0.75), (14.6, 0.28), (18.2, 0.50), (22.7, 0.24), (26.4, 0.65)]


def bent(P):
    """From along, out, up to x, y, z."""
    a, r = P[:, 0] / BENDS, BENDS - P[:, 1]
    return np.stack([r * np.sin(a), BENDS - r * np.cos(a), P[:, 2]], -1)


def write(name, parts):
    H.OUT = OUT
    H.write("SM_Night32_" + name, parts)
    if os.environ.get("TD_SHAFT31_KEEP"):                            # for a look at it without the engine
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        mats = list(dict.fromkeys(p["mat"] for p in parts))
        np.savez(os.path.join(os.environ["TD_SHAFT31_KEEP"], "n32_%s.npz" % name), V=np.concatenate([p["V"] for p in parts]), T=np.concatenate([p["T"] + k for p, k in zip(parts, o)]), N=np.concatenate([p["N"] for p in parts]),
                 C=np.concatenate([p["col"] for p in parts]), U0=np.concatenate([p["uv"][0] for p in parts]), U1=np.concatenate([p["uv"][1] for p in parts]), U2=np.concatenate([p["uv"][2] for p in parts]),
                 M=np.concatenate([np.full(len(p["T"]), mats.index(p["mat"])) for p in parts]), mats=np.array(mats))


# ------------------------------------------------------------------ the wall: how far out the rock stands at a place along and up
def _beds(seed, a, b, wa, wb):
    g = rng(seed)
    e = DOWN - 6.0 + np.cumsum(g.uniform(a, b, int(60 / a)))
    e = e[e < UP + 8]
    return e, g.uniform(wa, wb, len(e) + 1), g.uniform(0, 90, len(e) + 1)


BIG, MID, SMALL = _beds(3301, 2.0, 5.2, 3.2, 8.5), _beds(3302, 0.55, 1.7, 1.1, 3.6), _beds(3303, 0.10, 0.46, 0.28, 1.15)


def two(s, z):
    return np.stack([s, 0 * s, z], -1)


def blocks(s, z, beds, seed, tilt=0.5, wob=0.0):
    """Beds and joints: every block stands a little further out or back than its neighbours, and askew; about -0.5 to 0.5."""
    e, wide, off = beds
    i = np.searchsorted(e, z)
    c = (s + off[i]) / wide[i]
    j = np.floor(c)
    lo, hi = e[np.maximum(i - 1, 0)], e[np.minimum(i, len(e) - 1)]
    t = np.clip((z - lo) / np.maximum(hi - lo, 0.05), 0, 1) - 0.5
    return (hash_(i, j, seed) - 0.5) + tilt * (c - j - 0.5) * (hash_(i, j, seed + 1.0) - 0.5) * 2 + tilt * t * (hash_(i, j, seed + 2.0) - 0.35)


CLEFTS = [(-7.6, 0.55, 1.5), (13.6, 0.42, 1.1), (27.2, 0.70, 1.8), (43.6, 0.45, 1.3), (57.6, 0.60, 1.6), (79.6, 0.75, 1.9)]      # chimneys: where, how wide, how deep


def clefts(s, z):
    d = np.zeros(np.shape(s))
    for k, (s0, w, deep) in enumerate(CLEFTS):
        c = s0 + 0.9 * np.sin(0.17 * z + 1.7 * k) + 0.25 * np.sin(0.9 * z + k) + 0.03 * z * (-1) ** k
        w_ = w * (0.75 + 0.35 * np.sin(0.31 * z + 2.1 * k))
        d = np.maximum(d, deep * np.clip(1 - np.abs(s - c) / w_, 0, 1) ** 0.65)
    return d


def lens(s, a):
    """A seam of ironstone is no band: it swells and pinches out along the wall. The shader asks the same."""
    return np.clip(0.55 + 0.60 * np.sin(s * 0.27 + 5.1 * a) + 0.35 * np.sin(s * 0.71 + 2.3 * a), 0.0, 1.25)


def shape_of(s, z):
    """Where the rock's face stands: over the shelf, and under it (metres out); and how much of it was cut by hand."""
    P = two(s, z)
    dip = z + 0.018 * s + 0.22 * f_(P, 17.0, 3311, 2)                # the beds are not quite level
    zz, ss = dip + 0.06 * f_(P, 0.9, 3312, 3), s + 0.06 * z + 0.10 * f_(P, 1.3, 3313, 3)
    big, mid, small = blocks(ss + 0.25 * f_(P, 3.0, 3314, 2), zz + 0.12 * f_(P, 2.2, 3315, 2), BIG, 1.0), blocks(ss, zz, MID, 11.0), blocks(ss, zz, SMALL, 21.0)
    seam = np.max([sm(0.05, -0.05, np.abs(dip - a + 0.05 * f_(P, 1.1, 3316, 2)) - b * lens(s, a) / 2) for a, b in SEAMS], axis=0)
    form = 1.30 * big + 0.38 * mid + 0.95 * f_(P, 13.0, 3317, 2) + 0.18 * f_(P, 3.4, 3318, 2)
    fine = 0.115 * small + seam * (0.045 + 0.05 * f_(P, 0.35, 3319, 2))
    cl = clefts(s, z)
    # over the shelf
    lean = np.where(z < 12.0, -0.10 - 0.105 * (z - 2.2), -1.13 + 0.070 * (z - 12.0))
    most = np.where(z < 12.0, -0.03 - 0.02 * np.maximum(z - 2.6, 0), -0.22 + 0.050 * (z - 12.0))      # nothing hangs over the shelf up to 12 m
    natural = smin(lean + form, most, 0.10) + fine - cl
    natural = np.minimum(natural, most + 0.08)
    brow = 2.45 + 0.65 * f_(P * [1, 1, 0], 4.6, 3320, 3) + 0.55 * (hash_(np.floor(ss / 1.7), 0.0, 5.0) - 0.5)      # so high they cut it back for the tubs
    hewn = -0.085 + 0.055 * small + 0.10 * np.clip(mid, -0.5, 0.3) + 0.045 * f_(P, 1.7, 3321, 2) + 0.4 * seam * 0.05
    hewn = np.clip(hewn, -0.42, 0.0) - 0.55 * cl * sm(1.0, 2.2, z)
    by_hand = sm(0.10, -0.10, z - brow)
    out_there = sm(-2.6, -5.0, s) + sm(HEAD + 2.6, HEAD + 5.0, s)    # beyond the two mouths nobody cut anything
    by_hand = by_hand * (1 - out_there)
    over = hewn * by_hand + natural * (1 - by_hand)
    over = over - 0.24 * sm(0.35, 0.80, z) * sm(2.9, 2.3, z) * sm(GAP[0] - 1.0, GAP[0] - 0.2, s) * sm(GAP[1] + 1.0, GAP[1] + 0.2, s)      # by the gap it leans back: there he has to go past with his chest at the rock
    # under it
    w = np.abs(s - np.round(s / 3.1) * 3.1 - 0.9 * (hash_(np.round(s / 3.1), 3.0, 1.0) - 0.5))
    bite = (0.10 + 0.26 * hash_(np.round(s / 3.1), 1.0, 1.0)) * (hash_(np.round(s / 3.1), 2.0, 1.0) > 0.42) * sm(0.75, 0.40, w + 0.10 * f_(P * [1, 1, 0], 0.4, 3322, 2))
    edge = WIDE - 0.01 + 0.055 * f_(P * [1, 1, 0], 0.55, 3323, 3) - bite + 0.05 * small
    edge = np.where(out_there > 0, edge * (1 - out_there) + out_there * (0.75 + 0.5 * big + 0.2 * mid), edge)
    z_ = np.maximum(-z, 0.0)
    below = 2.05 + 0.105 * z_ + 1.10 * big + 0.38 * mid + 0.80 * f_(P, 13.0, 3317, 2) + fine - cl
    below = np.maximum(below, 1.42 + 0.03 * z_ - cl)
    k = sm(0.10, 1.3, z_ + 0.25 * f_(P, 0.8, 3324, 2))
    under = edge * (1 - k) + below * k
    # the scar of the fall: two joints that meet far down, and between them fresh rock
    a, b = GAP[0] + 0.105 * z_ + 0.05 * small, GAP[1] - 0.075 * z_ + 0.05 * small
    aside = np.maximum(np.maximum(a - s, s - b), 0.0)
    i = np.searchsorted(MID[0], zz) + 0.5 * (s > 35.7)               # its flanks broke in steps, every bed at another joint
    h1, h2, h3 = hash_(i, 4.0, 71.0), hash_(i, 4.0, 72.0), hash_(i, 4.0, 73.0)
    flank = (0.40 + 0.45 * h1) * sm(0.0, 0.05, aside - 0.10 * h2) + (0.35 + 0.4 * h3) * sm(0.0, 0.06, aside - 0.20 - 0.22 * h1) + 3.0 * np.maximum(aside - 0.45, 0)
    scar = 0.40 + 0.035 * f_(P * [1, 1, 0], 0.6, 3325, 2) + (0.13 * z_ + 0.42 * (mid + 0.35) * sm(0.35, 1.2, z_) + 0.6 * fine * sm(0.05, 0.4, z_)) + flank
    fresh = sm(0.10, -0.10, scar - under) * sm(0.5, 0.0, aside)
    under = np.minimum(under, scar)
    return over, under, by_hand, fresh


def tunnel(s, o, z, fine):
    """A level that goes back into the rock at right angles to the shelf (s from its middle): positive in the open."""
    half, high = MOUTH
    arch = high + 0.03 - 0.42 * np.abs(s / half) ** 3.2
    return np.minimum(half + 0.02 - 0.07 * np.clip(z - 0.9, 0, 2) - np.abs(s), arch - z), arch


def wall(x, y, z, fine=1.0):
    """The hole's wall with the shelf in it, in s, o, z: metres, positive in the open."""
    shape = np.shape(x)
    if len(shape) == 3:                                              # a block of places: what depends on along and up only is worked out once
        s2, z2 = np.asarray(x[:, 0, :], float), np.asarray(z[:, 0, :], float)
        q = [np.broadcast_to(v[:, None, :], shape).ravel() for v in shape_of(s2, z2)[:2]]
    s, o, z = (np.asarray(v, float).ravel() for v in np.broadcast_arrays(x, y, z))
    if len(shape) != 3:
        q = shape_of(s, z)[:2]
    over, under = q
    v = np.minimum(o - over, np.maximum(z, o - under))
    near = np.abs(v) < 0.8
    near |= (z > -0.7) & (z < 2.9) & (o < 0.4) & (o > -1.9) & ((np.abs(s) < 1.8) | (np.abs(s - HEAD) < 1.8) | (s > NICHE[0] - 0.6) & (s < NICHE[1] + 0.6))
    s, o, z, over, under = s[near], o[near], z[near], over[near], under[near]
    P = np.stack([s, o, z], -1)
    if not len(P):
        return v.reshape(shape)
    j = 0.040 * f_(P, 1.6, 3331, 3) + fine * (0.021 * f_(P, 0.42, 3332, 3) + 0.008 * f_(P, 0.13, 3333, 2))
    tame = sm(0.0, 0.5, z) * sm(2.6, 2.2, z)
    j = np.where(z > 0, np.where(j > 0, j * (1 - 0.7 * tame), j), j)
    # the floor: trodden mud and grit, a little lower towards its edge, rubble in the corner
    fl = 0.016 * f_(P * [1, 1, 0], 0.9, 3334, 3) + fine * 0.007 * f_(P * [1, 1, 0], 0.21, 3335, 2) - 0.03 * sm(1.25, 1.70, o) - 0.05 * sm(0.16, 0.02, under - o) * (1 + f_(P * [1, 1, 0], 0.3, 3336, 2))
    fl = fl + 0.085 * np.exp(-np.maximum(o - over, 0) / 0.085) * np.clip(0.6 + 1.1 * f_(P * [1, 1, 0], 0.8, 3337, 3), 0, 1.3)
    w = smin(o - over - j, smax(z - fl, o - under - j, 0.025), 0.02)
    rough = 0.05 * f_(P, 0.75, 3341, 3) + fine * (0.024 * f_(P, 0.26, 3342, 3) + 0.007 * f_(P, 0.09, 3343, 2))
    for c in (0.0, HEAD):                                            # the two mouths
        k = (np.abs(s - c) < 1.8) & (z < 2.9) & (z > -0.7)
        if k.any():
            t, _ = tunnel(s[k] - c, o[k], z[k], fine)
            t = np.minimum(t + np.clip(rough[k], -0.05, 0.12) + 0.10 * sm(-0.55, 0.0, o[k]) , z[k] - fl[k])
            w[k] = smax(w[k], np.where(o[k] < 0.5, t, -9.0), 0.03)
    a, b, deep, high = NICHE
    k = (s > a - 0.6) & (s < b + 0.6) & (z < 2.6) & (z > -0.7)
    if k.any():
        m = 0.5 * (a + b)
        t = np.minimum(np.minimum(0.5 * (b - a) - np.abs(s[k] - m), o[k] + deep), high + 0.02 - 0.28 * np.abs((s[k] - m) / (0.5 * (b - a))) ** 2.6 - z[k])
        w[k] = smax(w[k], np.where(o[k] < 0.5, np.minimum(t + np.clip(rough[k], -0.03, 0.08), z[k] - fl[k]), -9.0), 0.03)
    v[near] = w
    return v.reshape(shape)


NEAR = (-1.25, 3.05)                                                 # between these heights it is fine: there he walks


def shelf(k):
    s0, s1 = PIECES[k]
    parts = []
    for (z0, z1), (o0, o1), step in ((NEAR, (-2.6, 3.4), 0.060), ((NEAR[1] - 0.25, UP), (-5.0, 2.6), 0.14), ((DOWN, NEAR[0] + 0.25), (-1.6, 7.0), 0.14)):
        V, T = cut((s0 - 0.5, s1 + 0.5, o0, o1, z0 - 0.5 * (z0 != DOWN), z1 + 0.5 * (z1 != UP)), step, wall)
        c = V[T].mean(1)
        V, T = only(V, T, (c[:, 2] > z0 - 0.3) & (c[:, 2] < z1 + 0.3) & (c[:, 1] > (-1.35 if z0 == NEAR[0] else o0 + 0.1)) & (c[:, 1] < o1 - 0.15) | (c[:, 1] <= -1.0) & (c[:, 0] > NICHE[0] - 0.3) & (c[:, 0] < NICHE[1] + 0.3) & (np.abs(c[:, 2] - 1) < 1.3))
        B = bent(V)
        n = normals(B, T)
        cav = hollowness(B, T, n)
        s, o, z = V.T
        _, _, by_hand, fresh = shape_of(s, z)
        in_there = np.maximum((o < -0.35) * ((np.abs(s) < 1.5) | (np.abs(s - HEAD) < 1.5) | (s > NICHE[0] - 0.2) & (s < NICHE[1] + 0.2)) * (z < 2.4) * (z > -0.5), by_hand * (z > 0.02) * (z < 3.0) * (o < 0.4))
        pick = in_there * np.clip(0.75 + 0.6 * f_(V, 1.1, 3351, 3), 0, 1)
        ledge = sm(0.40, 0.78, n[:, 2])
        c = V[T].mean(1)
        keep = (c[:, 0] > s0) & (c[:, 0] < s1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        used, inv = np.unique(T[keep], return_inverse=True)
        d = made(B[used], inv.reshape(-1, 3), "Rock", uv1=np.stack([1 + pick, 0 * s + 0.5], -1)[used], uv2=np.stack([fresh, 0 * s], -1)[used], col=np.stack([cav, 0 * s, ledge, 0 * s], -1)[used], smooth=48.0)
        parts.append(d)
        print("   %s, %.1f to %.1f m: %d triangles" % (k, z0, z1, len(d["T"])), flush=True)
    g = rng(3360 + ord(k))
    put = []
    for s in np.arange(max(s0, -3.0), min(s1, HEAD + 3.0), 0.33):    # loose stones: at the wall's foot, at the edge, a few small ones between
        s = s + g.uniform(-0.15, 0.15)
        gone = GAP[0] - 0.25 < s < GAP[1] + 0.25
        way = min(abs(s), abs(s - HEAD)) < 1.3
        if not way and not gone:
            put.append((s, g.uniform(0.04, 0.22), g.uniform(0.03, 0.12) * (1 + 0.8 * (g.random() < 0.08))))
        if not gone:
            put.append((s, g.uniform(1.18, 1.62), g.uniform(0.03, 0.15)))
            put.append((s + 0.1, g.uniform(1.0, 1.55), g.uniform(0.02, 0.07)))
        if g.random() < 0.45:
            put.append((s, g.uniform(0.25, 1.0) if not gone else g.uniform(0.05, 0.3), g.uniform(0.012, 0.035)))
    if put:
        put = np.array(put)
        at = bent(np.stack([put[:, 0], put[:, 1], 0 * put[:, 0]], -1))
        for few, fine in ((put[:, 2] < 0.06, 0), (put[:, 2] >= 0.06, 1)):
            v, t = stones(3370 + ord(k) + 40 * fine, [(x, y, z, r) for (x, y, z), r in zip(at[few], put[few, 2])], turns=fine)
            parts.append(made(v, t, "Rock", uv1=(1.0, 0.5), col=(0.62, 0, 0.25, 0), smooth=44.0))
    write("Shelf_" + k, parts)
    walk(k)


def walk(k):
    """What a foot, a hand and a falling stone meet."""
    s0, s1 = PIECES[k]
    out = []
    for (z0, z1), (o0, o1), step, n in (((-0.9, 2.7), (-2.6, 3.4), 0.10, 5.0), ((2.7, UP), (-5.0, 2.6), 0.40, 3.0), ((DOWN, -0.9), (-1.6, 7.0), 0.30, 3.0)):
        V, T = cut((s0 - 0.5, s1 + 0.5, o0, o1, z0 - 0.45, z1 + 0.45), step, lambda x, y, z: wall(x, y, z, 0.0))
        c = V[T].mean(1)
        V, T = only(V, T, (c[:, 2] > z0 - 0.02) & (c[:, 2] < z1 + 0.02) & (c[:, 1] > (-1.35 if step < 0.2 else o0 + 0.1)) & (c[:, 1] < o1 - 0.15) & (c[:, 0] > s0) & (c[:, 0] < s1))
        out.append((bent(V), T))
    H.OUT = OUT
    H.write("SM_Night32_Shelf_%s_Walk" % k, [made(V, T, "Rock", smooth=30.0) for V, T in out])


# ------------------------------------------------------------------ the level: 61 m straight back from the mouth (x across, y along, z up), then round to the west where nobody goes
END, ROUND, BEYOND = -61.0, 5.2, 10.2                                # where it bends, how sharply, how far its rock goes on
DRAIN = (-0.86, 0.17, -0.24, -0.075)                                 # its middle, half its width, its bottom, the water in it
THROUGH = (0.0, -30.0, 0.076)                                        # here the drill comes out of the roof
_g = rng(3401)
SHOTS = -1.6 - np.concatenate([[0], np.cumsum(_g.uniform(1.05, 1.65, 70))])      # the rounds: drilled, charged, fired, mucked out


def along(x, y):
    """How far beside the level's middle a place lies, how far along it (m, negative into the rock)."""
    u, v = END - y, x + ROUND
    a = np.arctan2(np.maximum(u, 0), v)
    r = np.hypot(u, v)
    return np.where(u > 0, r - ROUND, x), np.where(u > 0, END - a * ROUND, y)


def driven(s, t, z, fine):
    """How much deeper the rock lies there than the level's even wall: rounds that flare, beds, joints, half drill holes."""
    P = np.stack([s, t, z], -1)
    k = np.clip(np.searchsorted(-SHOTS, -(t + 0.12 * f_(P, 1.1, 3402, 3)), side="right") - 1, 0, len(SHOTS) - 2)
    u = np.clip((SHOTS[k] - t) / (SHOTS[k] - SHOTS[k + 1]), 0, 1)
    amp = np.clip(0.75 + 0.75 * f_(np.stack([s, k * 9.7, z], -1), 1.6, 3403, 2), 0.1, 1.5)
    n = (0.005 + 0.105 * u) * amp
    return n + S.broken_rock(np.stack([s, t, z - 57.45], -1), t + 0.7 * s + 0.3 * z, fine, 0.0)


def bored(field):
    """Wraps a field that takes s, t, z as points of any shape."""
    def f(x, y, z, fine=1.0):
        shape = np.shape(x)
        return field(*(np.asarray(v, float).ravel() for v in np.broadcast_arrays(x, y, z)), fine).reshape(shape)
    return f


def floor_of(s, t, fine):
    Q = np.stack([s, t, 0 * s], -1)
    return 0.020 * f_(Q, 1.1, 3411, 3) + fine * 0.008 * f_(Q, 0.22, 3412, 2) - 0.022 * sm(0.3, -0.6, s) + 0.075 * np.exp(-np.maximum(1.10 - np.abs(s), 0) / 0.10) * np.clip(0.55 + 1.0 * f_(Q, 0.8, 3413, 3), 0, 1.3)


@bored
def level_rock(x, y, z, fine):
    s, t = along(x, y)
    base, _ = tunnel(s, t, z, fine)
    v = np.minimum(base, t + 70.0 + 9.0)
    near = (v > -0.7) | (np.hypot(x - THROUGH[0], y - THROUGH[1]) < 0.8)                                                  # the floor and its drain lie far from every wall
    s, t, z, x, y, b = s[near], t[near], z[near], x[near], y[near], v[near]
    if not len(s):
        return v
    P = np.stack([s, t, z], -1)
    rough = np.clip(0.05 * f_(P, 0.75, 3341, 3) + fine * (0.024 * f_(P, 0.26, 3342, 3) + 0.007 * f_(P, 0.09, 3343, 2)), -0.05, 0.12)      # at the mouth as the shelf's piece has it
    k = sm(-1.3, -2.6, t)
    w = b + (1 - k) * rough + k * np.clip(driven(s, t, z, fine), -0.06, 0.26)
    # the old crack in the roof, and the hole the drill makes through it
    X, Y = x - THROUGH[0], y - THROUGH[1]
    run = X * 0.93 - Y * 0.37 + 0.10 * f_(np.stack([X, Y, 0 * X], -1), 0.7, 3421, 3)
    length = np.abs(X * 0.37 + Y * 0.93)
    crack = np.minimum(0.034 * sm(2.3, 0.5, length) + 0.012 * f_(P, 0.25, 3422, 2) - np.abs(run), np.minimum(2.75 - z, z - 1.6)) - 0.02 * sm(1.4, 2.4, length)
    w = smax(w, crack, 0.01)
    q = np.hypot(X, Y)
    lip = 0.055 * sm(0.13, 0.0, z - 2.10) * np.clip(0.5 + f_(P, 0.12, 3423, 2), 0, 1.4)      # it broke out round the edge
    w = np.maximum(w, np.minimum(THROUGH[2] + lip - q, np.minimum(3.05 - z, z - 1.7)))
    fl = floor_of(s, t, fine)
    w = np.minimum(w, z - fl)
    m, half, deep, _ = DRAIN
    gone = 0.035 * f_(np.stack([0 * s, t, 0 * z], -1), 0.9, 3431, 3)
    ditch = np.minimum(np.minimum(half + gone + 0.25 * np.clip(z + 0.10, -0.2, 0.2) - np.abs(s - m - 0.4 * gone), z - deep - 0.02 * f_(P, 0.3, 3432, 2)), 0.25 - z)
    w = np.where(t < -1.75, smax(w, ditch, 0.02), w)
    v[near] = w
    return v


def looked_at(V, T, pick, fresh=0.0):
    """A part of rock with what the shader wants to know, in x, y, z."""
    n = normals(V, T)
    z0 = 0 * V[:, 0]
    return dict(uv1=np.stack([1 + np.clip(pick, 0, 1), z0 + 0.5], -1), uv2=np.stack([z0 + fresh, z0], -1), col=np.stack([hollowness(V, T, n), z0, sm(0.40, 0.78, n[:, 2]), z0], -1), smooth=48.0)


def set_of_timber():
    """One set of the landing's level (T_Shaft31_Pit), as it stands: points in metres round its foot, x along the level."""
    with np.load(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit31_landing.npz")) as q:
        V, T, N, uv = q["V"] / 1000.0 * [1, -1, 1], q["T"], q["N"].reshape(-1, 3, 3) * [1, -1, 1], q["uv"].reshape(-1, 3, 2)
    c = V[T]
    k = ((c[..., 0] > 7.24) & (c[..., 0] < 7.62) & (np.abs(c[..., 1]) < 1.08)).all(1)
    used, inv = np.unique(T[k], return_inverse=True)
    return V[used] - [7.41, 0, S.ROOM[3]], inv.reshape(-1, 3), N[k], uv[k]


def rails_to(T0, T1):
    """The rails of mission 2.6 once more, laid along the level between two places; u runs along, v across."""
    with np.load(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_rails.npz")) as q:
        V, T, N, uv = q["V"] / 1000.0 * [1, -1, 1], q["T"], q["N"].reshape(-1, 3, 3) * [1, -1, 1], q["uv"].reshape(-1, 3, 2)
    u, v, h = V[:, 0] - V[:, 0].min(), V[:, 1] - 0.6, V[:, 2] - S.W.level_floor(V[:, 0])
    long = u.max() - 0.02
    out, t = [], T0
    while t < T1 - 0.3:
        k = (u[T].max(1) + t) < T1
        used, inv = np.unique(T[k], return_inverse=True)
        out.append((np.stack([u[used] + t, v[used], h[used]], -1), inv.reshape(-1, 3), N[k], uv[k]))
        t += long
    return out


def ready(V, T, N, uv, mat):
    """A part whose normals and pictures are given (metres, Unreal's directions)."""
    if np.linalg.det(np.stack([V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]], N[0, 0]])) < 0:
        T, N, uv = T[:, ::-1], N[:, ::-1], uv[:, ::-1]
    return dict(V=V * [1000.0, -1000.0, 1000.0], T=T[:, ::-1], N=(N * [1, -1, 1])[:, ::-1], uv=[uv[:, ::-1], 0 * uv, 0 * uv], col=np.tile([1.0, 0, 0, 0], (len(V), 1)), mat=mat)


def turned(P, a, at=(0, 0, 0)):
    c, s_ = math.cos(a), math.sin(a)
    return np.stack([P[..., 0] * c - P[..., 1] * s_, P[..., 0] * s_ + P[..., 1] * c, P[..., 2]], -1) + at


STOOD = (-57.4, -46.2, -38.8, -25.6, -16.9, -7.4)                    # where the level's timber sets stand


def level():
    parts = []
    x, y = THROUGH[:2]
    near = lambda c, r: (np.maximum(np.abs(c[:, 0] - x), np.abs(c[:, 1] - y)) < r) & (c[:, 2] > 1.4)      # noqa: E731    round the hole that the drill makes it is four times as fine
    for box, keep, st in (((-1.9, 1.9, END - 0.6, -0.4, -0.6, 3.7), lambda c: (c[:, 1] > END) & (c[:, 1] < -0.95) & ~near(c, 0.40), 0.080), ((x - 0.7, x + 0.7, y - 0.7, y + 0.7, 1.2, 3.2), lambda c: near(c, 0.44), 0.020), ((-10.4, 1.9, END - 8.6, END + 0.6, -0.6, 3.0), lambda c: (c[:, 1] <= END) & (along(c[:, 0], c[:, 1])[1] > END - BEYOND), 0.080)):
        V, T = cut(box, st, level_rock)
        pick = 0.35 + 0.9 * f_(V, 1.3, 3441, 3)
        k = looked_at(V, T, pick)
        q = keep(V[T].mean(1))
        used, inv = np.unique(T[q], return_inverse=True)
        parts.append(made(V[used], inv.reshape(-1, 3), "Rock", **{n: (v[used] if isinstance(v, np.ndarray) else v) for n, v in k.items()}))
        print("   level: %d triangles" % q.sum(), flush=True)
    # the water in the drain, a plate of iron at the mouth on which they turned the tubs
    y = np.append(np.linspace(-1.80, END, 60), [END - 1.0])
    a, b = np.meshgrid(np.linspace(DRAIN[0] - 0.26, DRAIN[0] + 0.26, 3), y, indexing="ij")
    w = np.stack([a, b, 0 * a + DRAIN[3]], -1)
    parts.append(up_facing(w, "Brick", 6.0))
    p, t = S.solid(plate(1.24, 1.24, 0.012))
    parts.append(made(turned(p, 0.03, (0.05, -1.75, 0.012)), t, "Brick", uv1=(4.0, 0.5), col=(0.8, 0, 0, 0), smooth=30.0))
    V, T, N, uv = set_of_timber()
    g = rng(3451)
    for i, y in enumerate(STOOD):
        f = -1 if i % 2 else 1
        a = 0.5 * math.pi + math.pi * (i % 3 == 1) + g.normal(0, 0.02)
        P, M = V * [1, 1.115 * f, 1.0], N * [1, f, 1]
        parts.append(ready(turned(P, a, (g.normal(0, 0.015), y, -0.012)), T, turned(M, a), uv, "Pit"))
    for P, T_, N_, uv_ in rails_to(END + 0.2, -2.55):
        parts.append(ready(np.stack([-P[:, 1] + 0.16, P[:, 0], P[:, 2] - 0.012], -1), T_, np.stack([-N_[..., 1], N_[..., 0], N_[..., 2]], -1), uv_, "Rails"))
    put = [(e * g.uniform(0.80, 1.02) if e > 0 else -g.uniform(0.52, 0.62), y, 0.0, g.uniform(0.03, 0.12)) for y in np.arange(-60.5, -2.4, 0.42) for e in ((1,) if g.random() < 0.72 else (1, -1))]
    put += [(g.uniform(-0.35, 0.45), g.uniform(-60, -3), 0.0, g.uniform(0.012, 0.035)) for _ in range(60)]
    v, t = stones(3452, put, turns=0)
    parts.append(made(v, t, "Rock", uv1=(1.0, 0.5), col=(0.62, 0, 0.35, 0), smooth=44.0))
    write("Level", parts)
    out = []
    for box, keep in (((-1.9, 1.9, END - 0.6, -0.4, -0.6, 2.9), lambda c: (c[:, 1] > END + 0.02) & (c[:, 1] < -0.95)),):
        V, T = cut(box, 0.12, lambda x, y, z: level_rock(x, y, z, 0.0))
        out.append(only(V, T, keep(V[T].mean(1))))
    out.append(S.solid(np.stack(np.meshgrid([-1.6, 1.6], [END - 0.2, END + 0.05], [-0.5, 2.8], indexing="ij"), -1)))      # and here he can go no further
    for y in STOOD:
        for e in (-1, 1):
            out.append(S.solid(np.stack(np.meshgrid([e * 0.93 - 0.09, e * 0.93 + 0.09], [y - 0.09, y + 0.09], [-0.1, 2.05], indexing="ij"), -1)))
    H.OUT = OUT
    H.write("SM_Night32_Level_Walk", [made(V, T, "Rock", smooth=30.0) for V, T in out])


def plate(a, b, h):
    return np.stack(np.meshgrid([-a / 2, a / 2], [-b / 2, b / 2], [-h, h], indexing="ij"), -1)


def up_facing(w, mat, kind):
    """A sheet (i, j, 3) that looks up."""
    v, t = w.reshape(-1, 3), H.lattice(np.zeros(w.shape))
    fn = np.cross(v[t[0, 1]] - v[t[0, 0]], v[t[0, 2]] - v[t[0, 0]])
    return made(v, t if fn[2] > 0 else t[:, ::-1], mat, uv1=(kind, 0.5), col=(1, 0, 0, 0), smooth=60.0)


# ------------------------------------------------------------------ the second heading: 11 m, then a fall of rock (x along the shelf, y out of the wall, z up, from its mouth's middle)
def fallen(y):
    """How high the rubble lies there."""
    return np.interp(-y, [8.05, 8.5, 9.2, 10.1, 11.0, 12.0], [0.0, 0.16, 0.72, 1.55, 2.35, 3.2])


@bored
def heading_rock(x, y, z, fine):
    base, _ = tunnel(x, y, z, fine)
    up = 0.95 * np.exp(-((y + 10.3) / 1.3) ** 2) * sm(1.2, 0.5, np.abs(x))      # there the roof came down
    base = np.where(z > 1.0, np.minimum(base + up, np.maximum(base, 1.12 - np.abs(x) + 0.10)), base)
    v = np.minimum(base, y + 12.6)
    near = v > -0.7
    x, y, z, b = x[near], y[near], z[near], v[near]
    if not len(x):
        return v
    P = np.stack([x, y, z], -1)
    rough = np.clip(0.05 * f_(P + [HEAD, 0, 0], 0.75, 3341, 3) + fine * (0.024 * f_(P + [HEAD, 0, 0], 0.26, 3342, 3) + 0.007 * f_(P + [HEAD, 0, 0], 0.09, 3343, 2)), -0.05, 0.12)
    k = sm(-1.3, -2.6, y)
    w = b + (1 - k) * rough + k * np.clip(driven(x, y + 0.7, z, fine) + sm(-8.6, -9.6, y) * 0.16 * f_(P, 0.7, 3501, 3), -0.08, 0.34)
    fl = floor_of(x, y - 90.0, fine)
    heap = fallen(y + 0.35 * f_(P * [1, 1, 0], 0.9, 3502, 3)) + (0.10 * f_(P, 0.55, 3503, 3) + 0.05 * fine * f_(P, 0.18, 3504, 2)) * sm(-8.1, -8.9, y)
    v[near] = np.minimum(w, z - np.maximum(fl, heap))
    return v


def heading():
    a = HEAD / BENDS
    at = (BENDS * math.sin(a), BENDS - BENDS * math.cos(a), 0.0)
    V, T = cut((-1.9, 1.9, -12.2, -0.4, -0.6, 3.6), 0.070, heading_rock)
    pick = (0.35 + 0.9 * f_(V + [40, 0, 0], 1.3, 3441, 3)) * sm(-9.6, -8.4, V[:, 1])
    k = looked_at(turned(V, a, at), T, pick)
    k["uv2"][:, 0] = sm(-8.0, -9.4, V[:, 1])
    k["col"][:, 2] *= sm(-8.9, -8.2, V[:, 1])                        # no trodden mud on the rubble
    q = V[T].mean(1)[:, 1] < -0.95
    used, inv = np.unique(T[q], return_inverse=True)
    parts = [made(turned(V[used], a, at), inv.reshape(-1, 3), "Rock", **{n: (v[used] if isinstance(v, np.ndarray) else v) for n, v in k.items()})]
    g = rng(3511)
    put = []
    for _ in range(190):                                             # the blocks of the fall, the large ones below
        y = -g.uniform(8.0, 11.2)
        r = g.uniform(0.07, 0.20) + 0.30 * g.random() ** 3
        put.append((g.uniform(-0.95, 0.95), y, float(fallen(y)) - 0.25 * r, r))
    put += [(g.uniform(-1.0, 1.0), -g.uniform(6.9, 8.2), 0.0, g.uniform(0.02, 0.09)) for _ in range(26)]
    put += [(e * g.uniform(0.82, 1.02), -g.uniform(1.4, 7.5), 0.0, g.uniform(0.03, 0.10)) for e in (-1, 1) for _ in range(11)]
    v, t = stones(3512, put, 34.0, turns=1)
    parts.append(made(turned(v, a, at), t, "Rock", uv1=(1.0, 0.5), uv2=(0.7, 0.0), col=(0.66, 0, 0.0, 0), smooth=44.0))
    V, T, N, uv = set_of_timber()
    for i, y in enumerate((-2.9, -6.7)):
        f = 1 if i else -1
        P, M = V * [1, 1.115 * f, 1.0], N * [1, f, 1]
        P, M = turned(P, 0.5 * math.pi + 0.02 * f, (0.0, y, -0.012)), turned(M, 0.5 * math.pi + 0.02 * f)
        parts.append(ready(turned(P, a, at), T, turned(M, a), uv, "Pit"))
    write("Heading", parts)
    V, T = cut((-1.9, 1.9, -12.2, -0.4, -0.6, 3.6), 0.12, lambda x, y, z: heading_rock(x, y, z, 0.0))
    V, T = only(V, T, V[T].mean(1)[:, 1] < -0.95)
    out = [(turned(V, a, at), T)]
    for y in (-2.9, -6.7):
        for e in (-1, 1):
            v, t = S.solid(np.stack(np.meshgrid([e * 0.93 - 0.09, e * 0.93 + 0.09], [y - 0.09, y + 0.09], [-0.1, 2.05], indexing="ij"), -1))
            out.append((turned(v, a, at), t))
    H.OUT = OUT
    H.write("SM_Night32_Heading_Walk", [made(V, T, "Rock", smooth=30.0) for V, T in out])


if __name__ == "__main__":
    import time
    os.makedirs(OUT, exist_ok=True)
    todo = {"Shelf_" + k: (lambda k=k: shelf(k)) for k in PIECES}
    todo.update(Level=level, Heading=heading)
    for what in sys.argv[1:]:
        t0 = time.time()
        todo[what]()
        print(what, "done in %.0f s" % (time.time() - t0), flush=True)
