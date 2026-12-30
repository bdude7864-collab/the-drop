"""THE DROP - mission 3.7: the core that was drilled out of the white ring in 3.5. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

It lies along +x, its middle is the origin; 26 thick, 112 long. +z has been sawn off and rubbed smooth, 24 wide. What matters is the last 30 mm of that flat side: lines across it, a millimetre and a half from
each other. They are in the normal map alone, neither in the colour nor in the shade, and their sides lean by six degrees: a lamp that comes in at ten degrees fills half of each with shadow, at
forty-five there is next to nothing to be seen."""
import math

import numpy as np

from td_below22_kit import F, fbm, sm
from td_garage_lib import cells
from td_pool28_notes import pencil
from td_under24_paper import read

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Story37_Core"
RAD, HALF, FLAT = 13.0, 56.0, 5.0                                    # the flat side lies five above the middle: 24 wide
LEAN = math.tan(math.radians(6.4))


def lines_at():
    """Where the lines are, from the outer end inwards: one for every year."""
    r = rng(35)
    d = 1.5 * (1 + 0.15 * np.clip(r.normal(size=20), -1.6, 1.6))
    return HALF - 1.1 - np.cumsum(d) + d[0]


def broken(y, z):
    """The end that broke off in the rock: how far it reaches at a place, steps and facets of gypsum."""
    P = np.stack([0 * y, y, z], -1).reshape(-1, 3).astype(F)
    a = fbm(P, 16, 3, 3).reshape(y.shape) * 5.0 + fbm(P, 4.0, 4, 3).reshape(y.shape) * 1.6
    c = cells(P, 5.0, 5)[2].reshape(y.shape)
    return -HALF + 3.0 + 0.28 * y + a + 1.7 * (np.mod(c * 7.7, 1.0) - 0.5)


def front(y, z):
    """The other end is the skin of the wall as the lake has left it: small knobs."""
    P = np.stack([0 * y, y, z], -1).reshape(-1, 3).astype(F)
    return HALF - 0.9 + 0.8 * fbm(P, 7, 8, 3).reshape(y.shape) + 0.5 * np.abs(fbm(P, 2.4, 9, 2)).reshape(y.shape)


def core(m):
    k = dict(obj=O)
    a0 = math.acos(FLAT / RAD)                                       # from the top round to where the flat side begins
    e = 0.45                                                         # its two long edges have been taken off
    def end(x, y, z):
        lo, hi = broken(y, z), front(y, z)
        return np.where(x < 0, np.maximum(x, lo + (x + HALF) * 0.02), np.minimum(x, hi))
    # the flat side, all of it one island: it gets most of the picture
    u, v = np.meshgrid(np.linspace(-HALF - 6, HALF, 150), np.linspace(-12.0 + e, 12.0 - e, 25), indexing="ij")
    X = end(u, v, 0 * u + FLAT)
    P = np.stack([X, v, 0 * u + FLAT], -1)
    m.grid("flat", P, np.stack([X, v], -1), P, flip=False, dens=1.0, smooth=60, **k)
    # the round side
    th = np.linspace(a0 + 0.02, TAU - a0 - 0.02, 73)
    w, t = np.meshgrid(np.linspace(-HALF - 6, HALF, 113), th, indexing="ij")
    y, z = -RAD * np.sin(t), RAD * np.cos(t)
    X = end(w, y, z)
    wob = 0.07 * np.sin(X * TAU / 23.0 + 1.0) + 0.05 * np.sin(2 * t + X * 0.13)
    P = np.stack([X, y * (1 + wob / RAD), z * (1 + wob / RAD)], -1)
    m.grid("round", P, np.stack([X, t * RAD], -1), np.stack([X, t * RAD, 0 * X], -1), flip=True, dens=0.62, smooth=60, **k)
    for s in (-1, 1):                                                # the two edges between them
        i = 0 if s < 0 else -1
        A_, B_ = P[:, i], None
        u1 = np.linspace(-HALF - 6, HALF, 113)
        yy = np.full(113, s * (12.0 - e))
        B_ = np.stack([end(u1, yy, 0 * yy + FLAT), yy, 0 * yy + FLAT], -1)
        q = np.stack([A_, 0.5 * (A_ + B_) + np.stack([0 * u1, 0 * u1 + s * 0.05, 0 * u1 + 0.05], -1), B_], 1)
        m.grid("edge", q, np.stack([q[..., 0], np.broadcast_to(np.array([0, 0.6, 1.2]) * s, q.shape[:2])], -1), q, flip=s > 0, dens=0.8, smooth=60, **k)
    # both ends: rings of the outline drawn together, laid on the rough of the break
    ang = np.linspace(0, TAU, 97)[:-1]
    out = np.stack([-RAD * np.sin(ang), RAD * np.cos(ang)], 1)
    out[:, 1] = np.minimum(out[:, 1], FLAT)
    inside = np.abs(ang - PI) > PI - a0
    out[inside, 0] = -FLAT * np.tan(np.where(ang[inside] > PI, ang[inside] - TAU, ang[inside]))
    out = np.concatenate([out, out[:1]])
    f = np.linspace(1, 0, 22)[:, None, None]
    Y, Z = (f * out[None])[..., 0], (f * out[None])[..., 1]
    for part, fn, flip in (("break", broken, False), ("skin", front, True)):
        P = np.stack([fn(Y, Z), Y, Z], -1)
        m.grid(part, P, np.stack([Y * (1 if part == "skin" else -1), Z], -1), P, flip=flip, dens=0.75, smooth=38 if part == "break" else 60, **k)


def paint(A):
    p, l, q = A.p, A.l, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 42, 1, 4), fbm(p, 9, 2, 4), fbm(p, 0.7, 3, 3)
    flat, rnd, brk, skin, edge = q("flat"), q("round"), q("break"), q("skin"), q("edge")
    # eleven hundred years of bands: they lean a little and wave, all of them faint. Where the lines are the stone is plain
    s = x + 0.030 * y + 0.05 * z + 0.35 * fbm(np.stack([x * 0.10, y, z], 1).astype(F), 14, 11, 3)
    S = np.stack([s, 0 * s, 0 * s], 1).astype(F)
    old = sm(HALF - 30.5, HALF - 33.0, x)
    band = 0.55 * fbm(S, 5.0, 12, 3) + 0.50 * fbm(S, 1.3, 13, 3) + 0.42 * fbm(S, 0.42, 14, 2)
    A.lay(np.ones(A.k), np.array([0.560, 0.535, 0.470], F) * (1 + 0.035 * n1 + 0.025 * n2)[:, None], 0.60)
    A.lay(old * sm(0.0, 0.55, band) * 0.42, (0.470, 0.405, 0.290), 0.60)
    A.lay(old * sm(0.0, 0.55, -band) * 0.35, (0.625, 0.610, 0.560), 0.60)
    for c, w, a in ((-31.0, 0.7, 0.32), (-8.5, 0.35, 0.28), (9.0, 1.0, 0.24)):                                                          # three years that were not like the others
        A.lay(np.exp(-((s - c) / w) ** 2) * a, (0.330, 0.260, 0.165), 0.62)
    A.lay((1 - old) * 0.55, np.array([0.590, 0.570, 0.515], F) * (1 + 0.03 * n2 + 0.02 * n1)[:, None], 0.60)
    glass = sm(0.30, 0.46, fbm(p, 2.6, 21, 3) + 0.25 * n2)                                                                              # clear crystals in it
    A.lay(glass * 0.30, (0.420, 0.390, 0.320), 0.34)
    # the flat side: sawn, then rubbed on paper; a few scratches go along it
    A.r = np.where(flat, 0.52 + 0.05 * n2 + 0.03 * n3, A.r)
    A.h += flat * 0.0022 * fbm(np.stack([x * 0.05, y * 3, z], 1).astype(F), 0.5, 22, 2)
    A.lay(flat * A.lines(5, 60, (6, 40), 1.0, 0.1, ang=0.0, spread=0.12, bright=(0.15, 0.6)) * 0.22, (0.66, 0.645, 0.60), 0.66)
    # the lines
    g = np.zeros(A.k, F)
    for i, c in enumerate(lines_at()):
        wave = 0.16 * fbm(np.stack([0 * x + 40 * i, y, 0 * x], 1).astype(F), 9, 31 + i, 3) + 0.34 * fbm(np.stack([0 * x, y, 0 * x + 0.8 * i], 1).astype(F), 17, 61, 2) + 0.028 * y
        half = 0.50 * (1 + 0.16 * math.sin(2.3 * i)) * (1 + 0.35 * fbm(np.stack([0 * x + 40 * i, y, 0 * x], 1).astype(F), 6, 90 + i, 2))
        g = np.maximum(g, np.clip(1 - np.abs(x - c - wave) / half, 0, 1) * half)
    g = np.where(g > 0, np.sqrt(g * g + 0.010) - 0.10, 0)                                                                                # their bottoms are a little round
    A.h -= flat * LEAN * g
    # the round side: matt, the crown has gone round and round
    turn = l[:, 1] / RAD
    pitch = np.mod((x - 2.2 * turn / TAU) / 2.2, 1.0)
    spiral = np.exp(-((pitch - 0.5) / 0.10) ** 2) * np.clip(0.55 + n2 + 0.6 * n1, 0, 1) + 0.5 * np.exp(-((np.mod(pitch * 3.0, 1.0) - 0.5) / 0.16) ** 2) * np.clip(0.4 + n1, 0, 1)
    A.r = np.where(rnd | edge, 0.80 + 0.05 * n2, A.r)
    A.h -= rnd * (0.085 * spiral + 0.022 * n3)
    A.lay(rnd * spiral * 0.50, (0.360, 0.325, 0.260), 0.85)
    A.lay(rnd * np.clip(0.55 + 0.6 * n2 + 0.5 * n3, 0, 1) * 0.42, (0.640, 0.625, 0.585), 0.90)                                          # rock flour
    A.lay(rnd * sm(0.12, 0.5, n1 + 0.4 * n2) * 0.40, (0.330, 0.285, 0.215), 0.86)                                                       # where wet gloves had it
    chip = (rnd | edge) * sm(0.36, 0.62, fbm(p, 2.6, 41, 5) + 0.06 * n3 + 0.36 * sm(1.6, 0.0, np.abs(z - FLAT)))
    A.lay(chip * 0.6, (0.660, 0.645, 0.600), 0.76)
    A.h -= chip * (0.16 + 0.10 * n3)
    # the ends
    A.lay(brk * 1.0, np.array([0.600, 0.580, 0.525], F) * (1 + 0.05 * n2 + 0.05 * n3)[:, None], 0.48 + 0.12 * n2)
    f = cells(p, 1.7, 43)
    A.h += (brk * 0.30 + skin * 0.10) * np.mod(f[2] * 5.3, 1.0) + brk * 0.04 * n3
    A.lay(brk * sm(0.15, 0.5, n2) * 0.4, (0.450, 0.400, 0.300), 0.6)
    A.lay(skin * 1.0, np.array([0.500, 0.480, 0.420], F) * (1 + 0.08 * n2 + 0.05 * n3)[:, None], 0.72)
    A.lay(skin * sm(0.05, 0.4, n2 + 0.4 * n1) * 0.5, (0.260, 0.225, 0.170), 0.8)
    # pencil: which way was up, which hole it came out of
    px = 24.0
    im = np.zeros((int(14 * px), int(40 * px)), F)
    pencil(im, px, "R4", 3.0, 10.2, 6.2, 5, 0.42, 0.85, gap=0.12)
    for a, b in (((17.5, 7.4), (33.5, 6.9)), ((33.5, 6.9), (29.6, 4.6)), ((33.5, 6.9), (29.9, 9.6))):
        t = np.linspace(0, 1, 14)
        k = np.stack([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 0.15 * np.sin(5 * t)], 1)
        import cv2
        cv2.polylines(im, [(k * px * 16).astype(np.int32)], False, 0.85, int(0.42 * px), cv2.LINE_AA, 4)
    k = np.where(rnd)[0]                                             # on the round side, a hand's turn away from the flat one
    w = np.zeros(A.k, F)
    w[k] = read(im, px, x[k] + 44.0, l[k, 1] - RAD * math.radians(100))
    A.lay(w * np.clip(0.75 + 0.9 * n3 + 0.4 * n2 - 0.4 * spiral, 0.1, 0.95), (0.090, 0.088, 0.086), 0.55)
    A.h -= w * 0.02
    A.lay(sm(0.10, 0.5, n1 + 0.5 * n2 + 0.3 * n3) * flat * old * 0.10, (0.45, 0.42, 0.35), 0.62)
    A.ao = np.where(flat, 1.0, np.clip(A.ao, 0.7, 1)).astype(F)
    A.r = np.clip(A.r, 0.32, 0.95)


GROUPS = {"Core": (core, paint, 2048, 2048, 12.0, 1e9)}
