"""THE DROP - mission 3.3 "Finding Lena": the surfaces of the cabin and of the drain, tiles that fit against themselves. Wood, Tar and Paint (1.2 m across the grain, 2.4 m along it), Zinc, Rust, Concrete, Gravel (2.4 m square).
td_cabin33_gear.py runs it. The third channel of the ORM is no metal here: in Tar, Paint, Zinc and Concrete it says how early a place comes off (what is low goes first)."""
import math

import numpy as np

from td_below22_kit import F, fbm, sm
from td_garage_lib import cells

rng = np.random.default_rng
TAU = math.tau


def tiled(x, z, SX, SZ):
    """Noise that meets itself again after one tile. cell: one number or (across, across, along)."""
    x, z = np.mod(x, SX).astype(F), np.mod(z, SZ).astype(F)
    wx, wz = sm(0, 1, x / SX).astype(F), sm(0, 1, z / SZ).astype(F)

    def t(cell, seed, oct_=4, gain=0.5, at=None):
        u, o = (x if at is None else at), 0
        for i, w in ((0, 1 - wx), (1, wx)):
            for j, v in ((0, 1 - wz), (1, wz)):
                o = o + w * v * fbm(np.stack([u - i * SX, 0 * x, z - j * SZ], 1), cell, seed, oct_, gain)
        return o * (1 + 0.30 * np.sin(np.pi * wx) * np.sin(np.pi * wz))
    return x, z, t


KNOTS = [(110, 260, 13), (335, 1490, 18), (420, 610, 9), (560, 2050, 15), (640, 1010, 21), (815, 330, 11), (905, 1720, 14), (1010, 820, 17), (1100, 2210, 10), (230, 2010, 8), (730, 1490, 7)]


def grain(A):
    """The yearly rings on a sawn board: how far one is in them (0 to 1, dark at the end), how near a knot."""
    x, z, t = tiled(A.l[:, 0], A.l[:, 1], 1200.0, 2400.0)
    push, knot, inner = np.zeros(len(x), F), np.zeros(len(x), F), np.zeros(len(x), F)
    for kx, kz, r in KNOTS:
        dx, dz = np.mod(x - kx + 600, 1200) - 600, np.mod(z - kz + 1200, 2400) - 1200
        push += np.sign(dx) * r * 1.5 * np.exp(-(dz / (r * 3.4)) ** 2) * np.exp(-np.abs(dx) / (r * 2.4)) * sm(0, r * 0.4, np.abs(dx))
        q = np.hypot(dx, dz * 0.80)
        knot = np.maximum(knot, sm(r * 1.12, r * 0.92, q))
        inner = np.where(q < r * 1.2, q / r, inner)
    g = x - push + 5.0 * t((160, 160, 1500), 5, 2)
    w = TAU * g / 1200.0                                             # good years and bad ones: the rings lie from 3 to 15 mm apart
    phase = g / 6.0 + 4.2 * np.sin(3 * w + 1.0) + 2.1 * np.sin(8 * w + 2.2) + 0.9 * np.sin(17 * w + 0.4) + 4.2 * t((105, 105, 1050), 1, 3) + 1.4 * t((40, 40, 520), 2, 3)
    p = np.mod(phase, 1.0)
    late = sm(0.30, 0.90, p) * sm(1.0, 0.93, p)
    late = late * np.clip(0.55 + 0.75 * t((75, 75, 700), 4, 3), 0.12, 1)
    late = np.where(knot > 0.5, 0.5 + 0.5 * np.sin(inner * 16), late)
    fibre = t((2.2, 2.2, 110), 3, 3, 0.6, g)
    split = sm(0.022, 0.006, np.abs(t((30, 30, 900), 6, 3, 0.45, g))) * sm(0.05, 0.30, t((90, 90, 420), 7, 3))                      # it has opened along the grain
    split = np.maximum(split, sm(0.030, 0.008, np.abs(t((9, 9, 260), 8, 2, 0.45, g))) * sm(0.12, 0.40, t((60, 60, 300), 9, 3)) * 0.7)
    return x, z, t, g, late, fibre, split * (1 - knot), knot, inner


def paint_wood(A):
    """Softwood after forty years of sun and rain: silver, the hard lines of the rings proud, split along the grain."""
    x, z, t, g, late, fibre, split, knot, inner = grain(A)
    n1, n2, n3 = t((260, 260, 900), 11), t(60, 12, 5), t(3.0, 13, 3)
    tone = (1 + 0.16 * n1 + 0.10 * n2 + 0.20 * fibre + 0.05 * n3)[:, None]
    A.lay(np.ones(A.k), np.array([0.262, 0.250, 0.226], F) * tone, 0.86)
    A.lay(late * 0.62, np.array([0.150, 0.137, 0.118], F) * tone, 0.80)
    A.lay(sm(0.10, 0.55, n1 + 0.35 * n2) * 0.40, np.array([0.205, 0.165, 0.118], F) * tone, 0.86)                                        # here it is still a little brown
    A.lay(sm(0.24, 0.52, t((22, 22, 150), 14, 4, 0.6)) * 0.45, np.array([0.118, 0.110, 0.098], F), 0.9)                                    # streaks of grey mould
    A.lay(knot * 0.85, np.array([0.092, 0.060, 0.037], F) * (1 + 0.5 * np.sin(inner * 16) + 0.2 * n3)[:, None], 0.72)
    A.lay(sm(0.86, 1.02, inner) * (inner > 0) * knot * 0.8, (0.030, 0.022, 0.016), 0.9)
    A.lay(split * 0.93, (0.026, 0.022, 0.018), 0.95)
    A.h += 0.42 * late + 0.24 * fibre + 0.6 * n2 - 1.9 * split + 0.8 * knot * (1 - sm(0.8, 1.0, inner)) + 0.10 * n3
    A.me[:] = np.clip(0.5 + 0.4 * n2, 0, 1)
    A.ao = np.clip(1 - 0.6 * split - 0.12 * (1 - late), 0, 1).astype(F)


def paint_tar(A):
    """Wood tar, put on every few summers and then no more: brown-black, crazed where it lies thick. The same boards as in paint_wood, so that the grain runs on under it."""
    x, z, t, g, late, fibre, split, knot, inner = grain(A)
    n1, n2, n3 = t((300, 300, 700), 21), t(75, 22, 5), t(4.0, 23, 4)
    thick = sm(-0.05, 0.45, t((140, 140, 420), 24, 4) + 0.3 * n2)
    A.lay(np.ones(A.k), np.array([0.0300, 0.0240, 0.0190], F) * (1 + 0.25 * n1 + 0.20 * n2 + 0.25 * fibre + 0.12 * n3)[:, None], 0.74)
    A.lay(thick * 0.8, np.array([0.0165, 0.0142, 0.0128], F) * (1 + 0.15 * n3)[:, None], 0.60)
    q = np.stack([x + 5 * n2, 0 * x, z * 0.55 + 5 * n1], 1).astype(F)
    a, b, _ = cells(q, 15.0, 5)
    craze = sm(0.10, 0.02, b - a) * thick * (x > 20) * (x < 1180) * (z > 30) * (z < 2370)
    A.lay(craze * 0.75, (0.048, 0.036, 0.026), 0.9)
    A.lay(split * 0.9, (0.010, 0.009, 0.008), 0.95)
    A.lay(sm(0.25, 0.6, t((24, 24, 330), 25, 4, 0.6)) * 0.35, (0.060, 0.050, 0.040), 0.85)                                                # washed thin
    A.h += (0.28 * late + 0.2 * fibre) * (1 - 0.65 * thick) + 0.35 * thick + 0.4 * n2 - 0.55 * craze - 1.5 * split
    A.me[:] = np.clip(0.52 + 0.36 * t((46, 46, 760), 26, 5, 0.6) + 0.20 * t((8, 8, 190), 27, 4, 0.6) + 0.14 * n2 + 0.10 * thick - 0.13 * (late - 0.4) - 0.2 * split + 0.05 * n3, 0.02, 0.98)
    A.ao = np.clip(1 - 0.5 * split - 0.3 * craze, 0, 1).astype(F)


def paint_paint(A):
    """Oil paint, green gone grey, two coats a long time apart: it has chalked, and cracked along the grain. The same boards once more."""
    x, z, t, g, late, fibre, split, knot, inner = grain(A)
    n1, n2, n3 = t((300, 300, 700), 71), t(70, 72, 5), t(3.5, 73, 4)
    brush = t((3.0, 3.0, 240), 74, 3, 0.6)
    A.lay(np.ones(A.k), np.array([0.148, 0.172, 0.140], F) * (1 + 0.10 * n1 + 0.08 * n2 + 0.08 * brush + 0.04 * n3)[:, None], 0.72)
    A.lay(sm(0.0, 0.5, n1 + 0.4 * n2) * 0.45, (0.205, 0.215, 0.185), 0.84)                                                                 # chalk
    old = sm(0.22, 0.26, t((60, 60, 260), 75, 5, 0.6))
    A.lay(old * 0.85, np.array([0.118, 0.100, 0.066], F) * (1 + 0.1 * n2)[:, None], 0.70)                                                  # the coat before it was brown
    fine = sm(0.030, 0.008, np.abs(t((7, 7, 150), 76, 3, 0.45, g))) * sm(-0.1, 0.25, n2)
    A.lay(np.maximum(fine * 0.8, split * 0.9), (0.040, 0.038, 0.030), 0.9)
    A.lay(sm(0.25, 0.55, t((26, 26, 240), 77, 4, 0.6)) * 0.35, (0.090, 0.092, 0.076), 0.85)
    A.h += 0.16 * late + 0.14 * brush + 0.35 * n2 - 0.20 * old - 0.5 * fine - 1.4 * split
    A.me[:] = np.clip(0.52 + 0.30 * t((34, 34, 420), 78, 6, 0.62) + 0.26 * t((7, 7, 90), 79, 4, 0.6) - 0.22 * fine - 0.25 * split - 0.08 * late + 0.05 * n3, 0.02, 0.98)
    A.ao = np.clip(1 - 0.5 * split - 0.3 * fine, 0, 1).astype(F)


def square(A):
    x, z, t = tiled(A.l[:, 0], A.l[:, 1], 2400.0, 2400.0)
    return x, z, t


def torus_cells(x, z, cell, seed, S=2400.0):
    """Cells that fit against themselves: the plane is laid round two rings; good enough for stones and crystals of a few centimetres."""
    n = max(3, int(round(S / cell)))
    P = rng(seed).uniform(0, 1, (n * n, 2)) * 0.86 + 0.07
    i, j = np.floor(x / S * n).astype(int), np.floor(z / S * n).astype(int)
    u, v = x / S * n, z / S * n
    d1, d2, who = np.full(len(x), 9.0, F), np.full(len(x), 9.0, F), np.zeros(len(x), np.int32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            k = np.mod(i + a, n) * n + np.mod(j + b, n)
            d = np.hypot(i + a + P[k, 0] - u, j + b + P[k, 1] - v).astype(F)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            who = np.where(near, k, who)
            d1 = np.where(near, d, d1)
    return d1, d2, rng(seed + 1).uniform(0, 1, n * n)[who].astype(F)


def paint_zinc(A):
    """Galvanised sheet gone dull: the flowers of the zinc, white bloom, rain has run down it (along the second axis)."""
    x, z, t = square(A)
    n1, n2, n3 = t(700, 31), t(80, 32, 5), t(4, 33, 4)
    a, b, w = torus_cells(np.mod(x + 5 * n2, 2400), np.mod(z + 5 * n1, 2400), 17.0, 3)
    run = t((22, 22, 800), 34, 5, 0.6)
    A.lay(np.ones(A.k), np.array([0.270, 0.278, 0.284], F) * (1 + 0.16 * (w - 0.5) + 0.12 * n1 + 0.10 * n2 + 0.16 * run)[:, None], 0.50)
    A.r += 0.12 * (w - 0.5) + 0.06 * n2
    A.lay(sm(0.05, 0.45, n2 + 0.5 * n1) * 0.40, (0.345, 0.350, 0.345), 0.80)                                                               # white bloom
    A.lay(sm(0.12, 0.5, run) * 0.45, (0.150, 0.146, 0.136), 0.78)
    A.lay(sm(0.35, 0.5, t(12, 35, 4, 0.6)) * 0.35, (0.185, 0.120, 0.072), 0.85)
    A.h += 0.12 * n3 + 0.9 * n2
    A.me[:] = np.clip(0.54 + 0.34 * t((160, 160, 420), 36, 6, 0.6) + 0.22 * t(24, 37, 5, 0.62) - 0.14 * run + 0.06 * n3, 0.02, 0.98)
    A.ao = np.ones(A.k, F)


def paint_rust(A):
    x, z, t = square(A)
    n1, n2, n3 = t(420, 41), t(46, 42, 5), t(4.2, 43, 4, 0.6)
    run = t((26, 26, 600), 44, 5, 0.6)
    A.lay(np.ones(A.k), np.array([0.135, 0.058, 0.026], F) * (1 + 0.25 * n1 + 0.30 * n2 + 0.30 * n3 + 0.2 * run)[:, None], 0.90)
    A.lay(sm(0.0, 0.5, n1 + 0.5 * n2) * 0.6, np.array([0.070, 0.036, 0.022], F) * (1 + 0.3 * n3)[:, None], 0.86)
    A.lay(sm(0.18, 0.5, run + 0.4 * n2) * 0.5, np.array([0.205, 0.092, 0.036], F) * (1 + 0.3 * n3)[:, None], 0.93)
    scale = sm(0.0, 0.03, t(60, 45, 6, 0.58) - 0.06)
    A.lay(scale * 0.35, (0.048, 0.027, 0.019), 0.82)
    A.h += 0.55 * scale + 0.35 * n3 + 0.4 * n2
    A.me[:] = np.clip(0.5 + 0.4 * n2, 0, 1)
    A.ao = np.clip(1 - 0.25 * sm(0.1, -0.3, n3), 0, 1).astype(F)


def paint_concrete(A):
    """Poured behind boards of 15 cm that lay level: their grain, the fins between them, where one ended, a few nails, the pores."""
    x, z, t = square(A)
    n1, n2, n3 = t(650, 51), t(70, 52, 5), t(4.0, 53, 4)
    row = np.floor(z / 150.0).astype(int)
    r = rng(5)
    who, off, out = r.uniform(0, 1, 16).astype(F), r.uniform(0, 2400, 16).astype(F), r.normal(0, 0.8, 16).astype(F)
    v = z - row * 150.0
    fin = np.minimum(v, 150.0 - v)
    end = np.mod(x - off[row], 2400.0)
    end = np.minimum(end, 2400.0 - end)
    gr = t((420, 420, 5.0), 54, 4, 0.6) + 0.8 * t((700, 700, 13.0), 55, 3)
    A.lay(np.ones(A.k), np.array([0.232, 0.222, 0.198], F) * (1 + 0.14 * (who[row] - 0.5) * 2 + 0.12 * n1 + 0.10 * n2 + 0.07 * gr + 0.05 * n3)[:, None], 0.86)
    A.lay(sm(0.05, 0.5, n1 + 0.5 * n2) * 0.4, (0.165, 0.158, 0.140), 0.88)
    lip = sm(2.6, 0.4, fin + 0.8 * n2) + 0.8 * sm(2.0, 0.4, end)
    A.h += 0.55 * gr + out[row] + 1.7 * lip * (0.6 + 0.8 * n2) + 0.25 * n3 + 0.7 * n2
    A.lay(lip * 0.35, (0.150, 0.143, 0.126), 0.9)
    d, _, w = torus_cells(x, z, 26.0, 7)
    pore = sm(0.13, 0.07, d / (0.35 + 1.3 * w)) * (w > 0.45)
    A.h -= 2.2 * pore
    A.lay(pore * 0.75, (0.052, 0.047, 0.038), 0.95)
    A.lay(sm(0.0065, 0.0015, np.abs(t(420, 56, 5, 0.46))) * sm(0.0, 0.25, t(500, 57, 2)) * 0.7, (0.062, 0.055, 0.043), 0.95)
    A.lay(sm(0.16, 0.5, t((40, 40, 500), 58, 4, 0.6)) * 0.35, (0.112, 0.108, 0.094), 0.9)                                                   # rain has drawn grey lines down it
    A.me[:] = np.clip(0.52 + 0.40 * t(170, 59, 6, 0.6) + 0.18 * t(18, 60, 4, 0.6) + 0.05 * n3, 0.02, 0.98)
    A.ao = np.clip(1 - 0.6 * pore, 0, 1).astype(F)


def paint_gravel(A):
    """What is under the skin of the concrete: river gravel in grey paste."""
    x, z, t = square(A)
    n1, n2, n3 = t(300, 61), t(40, 62, 5), t(3.5, 63, 4)
    A.lay(np.ones(A.k), np.array([0.165, 0.155, 0.134], F) * (1 + 0.15 * n1 + 0.2 * n2 + 0.2 * n3)[:, None], 0.94)
    for cell, seed, k in ((34.0, 11, 7.0), (17.0, 13, 3.5)):
        a, b, w = torus_cells(np.mod(x + 3 * n2, 2400), np.mod(z + 3 * n1, 2400), cell, seed)
        s = sm(0.10, 0.22, b - a) * (w > 0.35)
        c = np.stack([0.150 + 0.110 * w, 0.138 + 0.085 * w, 0.120 + 0.050 * np.mod(w * 7, 1)], 1).astype(F)
        A.lay(s * 0.92, c * (1 + 0.1 * n3)[:, None], 0.72)
        A.h += k * s * np.sqrt(np.clip(1 - (a / 0.75) ** 2, 0, 1))
        A.ao = np.clip(A.ao - 0.35 * sm(0.14, 0.02, b - a), 0, 1).astype(F)
    A.h += 0.8 * n2 + 0.4 * n3
    A.me[:] = 0.5


def tile_mesh(SX, SZ):
    def make(m):
        P = np.array([[0, 0], [SX, 0], [SX, SZ], [0, SZ]], float)
        T = np.array([[0, 1, 2], [0, 2, 3]])
        V = np.column_stack([P[:, 0], 0 * P[:, 0], P[:, 1]])
        m.isl.append(dict(part="b", obj="_tile", P=V[T], UV=P[T], L=np.column_stack([P, 0 * P[:, 0]])[T], dens=1.0, keep=True, smooth=50.0))
    return make


BOARD, SQUARE = tile_mesh(1200.0, 2400.0), tile_mesh(2400.0, 2400.0)
GROUPS = {"Wood": (BOARD, paint_wood, 2048, 4096, 0, (1200.0, 2400.0)), "Tar": (BOARD, paint_tar, 2048, 4096, 0, (1200.0, 2400.0)), "Paint": (BOARD, paint_paint, 2048, 4096, 0, (1200.0, 2400.0)), "Zinc": (SQUARE, paint_zinc, 2048, 2048, 0, (2400.0, 2400.0)),
          "Rust": (SQUARE, paint_rust, 2048, 2048, 0, (2400.0, 2400.0)), "Concrete": (SQUARE, paint_concrete, 2048, 2048, 0, (2400.0, 2400.0)), "Gravel": (SQUARE, paint_gravel, 1024, 1024, 0, (2400.0, 2400.0))}
