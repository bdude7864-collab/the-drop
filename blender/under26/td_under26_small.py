"""THE DROP - mission 2.6: the foil bag in which two people wait nine hours, a tin over a candle, the chalk line, the gauge board and what the pumpman cut beside it, the tuft behind the pipe.
td_under26_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math
import os

import cv2
import numpy as np

import td_below22_kit as K
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells, smin
from td_under24_paper import OLD, read, words
from td_under25_left import capsules, ell
from td_under26_bags import MUD

rng = np.random.default_rng
TAU = math.tau


# ------------------------------------------------------------------ foil
def crumple(P, size, seed):
    """Plane facets between straight creases, some up and some down, about -0.6 to 0.6."""
    a, b, i = cells(np.asarray(P, F), size, seed)
    return (b - a) * np.where(np.mod(i * 7.13, 1.0) < 0.5, 1.0, -1.0)


def plan(u):
    """The bag's outline on the floor, u from 0 at the front on the left (-x) round the back to 1 at the front on the right. Returns x, y (here -y is the front... in this frame +y is) and which way is out."""
    u = np.asarray(u, float)
    q = np.concatenate([[[-700, 440]], [[-742, 200]], [[-744, -60]], [[-700, -240]], [[-560, -338]], [[-300, -368]], [[0, -362]], [[300, -372]], [[560, -340]], [[700, -240]], [[746, -60]], [[738, 200]], [[690, 440]]]).astype(float)
    c = spline(q, 400)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    x, y = np.interp(u * s[-1], s, c[:, 0]), np.interp(u * s[-1], s, c[:, 1])
    e = 1e-3
    dx, dy = np.interp((u + e) * s[-1], s, c[:, 0]) - np.interp((u - e) * s[-1], s, c[:, 0]), np.interp((u + e) * s[-1], s, c[:, 1]) - np.interp((u - e) * s[-1], s, c[:, 1])
    n = np.hypot(dx, dy)
    return x, y, dy / n, -dx / n, s[-1]


def foil_bag(m, o="SM_Under26_FoilBag"):
    """Two sit in it, he at x -400, she at x +400, their backs to y -y here (Unreal's +y). 750 high behind them, 350 at the sides, open in front and above."""
    nu, nv = 236, 62
    u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    U, V = np.meshgrid(u, v, indexing="ij")
    x, y, ox, oy, long = plan(U)
    s = U * long
    if np.mean(ox * x + oy * (y - 40)) < 0:
        ox, oy = -ox, -oy
    back = sm(0.17, 0.36, U) * sm(0.83, 0.64, U)
    rim = 60 + 290 * sm(0.0, 0.10, U) * sm(1.0, 0.90, U) + 405 * back - 85 * np.exp(-((U - 0.5) / 0.055) ** 2)                        # it sags between the two backs
    rim = rim + 26 * fbm(np.stack([s[:, 0], 0 * u, 0 * u], 1), 310, 5, 3)[:, None] + 12 * fbm(np.stack([s[:, 0], 0 * u, 0 * u], 1), 74, 6, 2)[:, None]
    # v: from under them, up the wall, and over the rim, where it has been turned out
    up = np.clip((V - 0.10) / 0.72, 0, 1)
    turn = np.clip((V - 0.82) / 0.18, 0, 1)
    z = rim * up ** 1.05
    z = z - 74 * np.sin(turn * 1.75) * (0.7 + 0.5 * back) + 16 * np.sin(np.clip(turn * 2, 0, 1) * math.pi)
    lean = 26 * np.sin(up * math.pi * 0.9) + back * (-46 * up ** 2) + 10 * up                                                          # bellied below, drawn in round the shoulders
    out = lean + 46 * np.sin(turn * math.pi * 0.62) - 95 * (1 - np.clip(V / 0.10, 0, 1)) ** 1.0
    P = np.stack([s, z * 0 + V * 900, 0 * s], -1).reshape(-1, 3)
    sh = U.shape
    loose = sm(0.02, 0.22, V)
    big = 34 * fbm(P * np.array([1, 0.55, 1], F), 330, 7, 2).reshape(sh)
    c1 = 40 * crumple(P + 8 * np.stack([fbm(P, 60, 8, 2)] * 3, 1), 150, 9).reshape(sh)
    c2 = 15 * crumple(P, 62, 10).reshape(sh)
    few = np.clip(0.55 + 1.3 * fbm(np.stack([s[:, 0], 0 * u, 0 * u], 1), 240, 17, 2), 0, 1.5)[:, None]
    pull = 15 * few * (np.abs(np.mod(s / 128 + 0.55 * np.sin(s / 210) + 0.25 * np.sin(s / 71) + 0.6 * V, 1) - 0.5) * 4 - 1) * sm(0.35, 0.9, V) * (0.5 + 0.8 * back)      # folds that run up to where hands pulled it tight
    d = loose * (big + c1 + pull) + (0.35 + 0.65 * loose) * c2 * np.where(V < 0.1, 0.45, 1)
    X = np.stack([x + ox * (out + d), y + oy * (out + d), np.maximum(z + 0.30 * loose * c1 + np.where(V < 0.10, 9 + 0.35 * c2, 0), 3.0)], -1)
    X[..., 2] += 6 * np.clip(1 - V / 0.10, 0, 1)
    UV = np.stack([s, V * 930], -1)
    L = np.stack([s, V * 930, 0 * s], -1)
    e = np.linspace(0, nu - 1, 4).astype(int)
    for a, b in zip(e[:-1], e[1:]):
        m.grid("foil", X[a:b + 1], UV[a:b + 1], L[a:b + 1], obj=o, dens=1.0, smooth=28)
    # what they sit on, and the lip of it in front, trodden and folded
    gx, gy = np.linspace(-730, 728, 124), np.linspace(-355, 500, 74)
    A, B = np.meshgrid(gx, gy, indexing="ij")
    k = sm(430, 520, B)
    Q = np.stack([A, B, 0 * A + 700], -1).reshape(-1, 3)
    c1 = crumple(Q + 8 * np.stack([fbm(Q, 60, 12, 2)] * 3, 1), 135, 13).reshape(A.shape)
    c2 = crumple(Q, 52, 14).reshape(A.shape)
    edge = 26 * fbm(np.stack([gx, 0 * gx, 0 * gx], 1), 260, 15, 3)[:, None] + 14 * fbm(np.stack([gx, 0 * gx, 0 * gx], 1), 60, 16, 2)[:, None]
    front = sm(260, 470, B)
    side = sm(560, 700, np.abs(A))
    h = 15 + 14 * c1 + 9 * c2 - front * (5 + 6 * c1) + side * (10 + 14 * c1) + 9 * np.sin(np.clip((B - 395) / 105, 0, 1) * math.pi) * (0.7 + 0.9 * c1)      # its lip lies low: the candle stands before it and has to light them
    Y = B + edge * sm(200, 500, B) - 44 * k
    m.grid("foil", np.stack([A * (1 - 0.05 * sm(300, 500, B)), Y, np.maximum(h, 2.5)], -1), np.stack([A, B], -1), np.stack([A + 5000, B, 0 * A + 1], -1), obj=o, dens=0.8, smooth=28)


def paint_foil(A):
    l = A.l
    s, t = l[:, 0], l[:, 1]
    P = np.stack([s, t, 40 * l[:, 2]], 1).astype(F)
    n1, n2, n3 = fbm(P, 240, 31, 4), fbm(P, 44, 32, 5), fbm(P, 5, 33, 4)
    f = crumple(P, 24, 34)
    g = crumple(P + 2 * np.stack([n2, n3, n2], 1), 9.5, 35)
    ab = cells(P, 62.0, 10)
    ab2 = cells(P, 24.0, 34)
    A.h += 5.2 * f + 1.7 * g + 0.25 * n3
    # as it came out of its bag: folded into a packet, and the folds are still there
    fold = np.zeros(A.k, F)
    for w, size in ((s, 193.0), (t, 121.0)):
        e = np.mod(w + 30, size) - size / 2
        i = np.floor((w + 30) / size)
        fold = np.maximum(fold, np.exp(-(e / 1.1) ** 2))
        A.h += np.where(np.mod(i, 2) < 1, 1, -1) * 2.6 * np.exp(-np.abs(e) / 5.5)
    col = np.array([0.610, 0.160, 0.018], F)
    A.lay(np.ones(A.k), col * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.37 + 0.03 * n2)
    crease = np.maximum(np.exp(-((ab[1] - ab[0]) * 62 / 1.5) ** 2), 0.8 * np.exp(-((ab2[1] - ab2[0]) * 24 / 0.9) ** 2))
    A.lay(np.maximum(crease * np.clip(0.5 + n2, 0, 1), 0.85 * fold) * 0.55, (0.780, 0.310, 0.090), 0.52)
    A.lay(np.abs(f) * 0.25 * (f < 0), col * 0.62, 0.40)
    # what stands on it in black print; from inside one sees it the wrong way round
    im = np.zeros((int(330 * 4), int(560 * 4)), F)
    words(im, 4, "SURVIVAL BAG", 280, 78, 66, FIRA % "Bold", bold=0.3)
    words(im, 4, "FOR TWO PERSONS", 280, 122, 34, FIRA % "Medium")
    for i, q in enumerate(("1  Take off what is wet.  2  Get in, both of you.", "3  Pull it up to your shoulders.  4  Sit on a rope or a sack.", "5  Leave a hole to breathe.  6  Keep awake, keep talking.")):
        words(im, 4, q, 280, 168 + 30 * i, 17.5, FIRA % "Medium")
    cv2.rectangle(im, (int(10 * 4), int(8 * 4)), (int(550 * 4), int(252 * 4)), 1.0, 9, cv2.LINE_AA)
    w = np.zeros(A.k, F)
    for c in (330.0, 1900.0):
        k = np.where((l[:, 2] < 0.5) & (np.abs(s - c) < 280) & (t > 130) & (t < 640))[0]
        w[k] = np.maximum(w[k], read(im, 4, s[k] - c + 280, 560 - t[k]))
    A.lay(w * np.clip(0.92 + 0.3 * n3 - 0.5 * fold - 0.4 * crease, 0, 1) * 0.90, (0.020, 0.014, 0.012), 0.50)
    # nine hours on a ledge: mud from boots, silt in the hollows
    fl = l[:, 2] > 0.5
    A.lay(sm(0.15, 0.55, n1 + 0.5 * n2 + 0.35 * fl - 0.10) * np.clip(0.5 + 0.6 * n3, 0, 1) * np.where(fl, 0.75, 0.35), MUD * 1.6, 0.70)
    A.lay(sm(0.80, 0.45, A.ao) * 0.45, (0.130, 0.030, 0.006), 0.60)
    for size, sd in ((23.0, 36), (9.0, 37)):
        c = cells(P + (n3 * size * 0.2)[:, None], size, sd)
        r_ = np.clip(n1 + 0.35 * sm(420, 60, t) - 0.02, 0, 1) * 0.30 * (0.45 + 1.1 * np.mod(c[2] * 7.31, 1.0))
        A.lay(sm(r_, r_ * 0.55, c[0]) * (r_ > 0.05) * 0.75, MUD * 1.4, 0.7)


# ------------------------------------------------------------------ a tin over a candle
def stone(seed, c, r):
    a = rng(seed).normal(size=(9, 3))
    a = a / np.linalg.norm(a, axis=1, keepdims=True)
    cut = rng(seed + 50).uniform(0.70, 0.92, 9)

    def f(P):
        q = (np.asarray(P, F) - np.array(c, F)) / np.array(r, F)
        d = np.linalg.norm(q, axis=1) - 1
        for n, h in zip(a, cut):
            d = -smin(-d, -(q @ n.astype(F) - h), 0.05)
        return d * min(r) + 1.0 * fbm(P, 17, seed, 4)
    return f


# they stand so that the flame is open to the north, where two people sit, and the tin stands high enough for the light to get up to their faces
STONES = [((0, 58, 46), (31, 27, 54), 3), ((-59, 3, 47), (28, 27, 55), 8), ((59, 1, 46), (29, 26, 54), 14)]
CAN = 33.0


def tin(m, o="SM_Under26_Tin"):
    """Three stones, on them the lower part of a drinks tin, 66 across and 86 high, half full; under it a stub whose wick ends 46 over the ground."""
    for c, r, seed in STONES:
        f = stone(seed, c, r)
        g = lambda P, f=f: np.maximum(np.maximum(f(P), P[:, 2] - 100.0), -P[:, 2])                                                      # noqa: E731
        m.soft("stone", g, (c[0] - 42, c[1] - 42, -2), (c[0] + 42, c[1] + 42, 106), 2.0, 900, obj=o, dens=0.8, drop=lambda c_, n: (c_[:, 2] < 0.6) & (n[:, 2] < -0.8))
    z0, top = 100.0, 186.0
    n = 64
    a = np.linspace(0, TAU, n + 1)

    def wall(rows, inside):
        A_, Z = np.meshgrid(a, np.array([q[1] for q in rows], float), indexing="ij")
        R = np.broadcast_to(np.array([q[0] for q in rows], float)[None], Z.shape) + 0.55 * fbm(np.stack([90 * np.cos(A_), 90 * np.sin(A_), Z * 2], -1).reshape(-1, 3), 46, 41, 3).reshape(Z.shape) * sm(z0 + 8, z0 + 24, Z)
        R = R - 2.4 * np.exp(-((np.mod(A_ - 2.3 + math.pi, TAU) - math.pi) / 0.30) ** 2) * np.exp(-((Z - z0 - 46) / 15) ** 2)         # a dent from a thumb
        cutz = np.where(Z > top - 3, 1.6 * np.sin(3 * A_ + 1) + 1.1 * np.sin(7 * A_) + 0.8 * np.sin(17 * A_), 0)                        # cut with a knife
        P = np.stack([R * np.cos(A_), R * np.sin(A_), Z + cutz], -1)
        q = np.concatenate([[0], np.cumsum(np.hypot(np.diff([k[0] for k in rows]), np.diff([k[1] for k in rows])))])
        S = np.broadcast_to(q[None], Z.shape)
        m.grid("cup" if not inside else "cupin", P, np.stack([A_ * CAN, S], -1), np.stack([A_, Z, R], -1), flip=inside, obj=o, dens=2.6 if not inside else 0.9, smooth=40)
    h = np.linspace(z0 + 15, top - 1, 12)
    wall([(25, z0 + 1.5), (26, z0), (27.5, z0 + 0.4), (29, z0 + 4), (CAN - 0.6, z0 + 10)] + [(CAN, q) for q in h] + [(CAN + 0.4, top)], False)
    wall([(CAN - 0.1, top)] + [(CAN - 0.35, q) for q in h[::-1]] + [(29, z0 + 7), (0.01, z0 + 6)], True)
    m.lathe("cup", [(0.01, z0 + 7), (14, z0 + 5.5), (25, z0 + 1.5)][::-1], n, rot((1, 0, 0), 180), (0, 0, 2 * z0 + 3), obj=o, dens=1.4)
    m.lathe("water", [(CAN - 0.6, z0 + 61), (CAN - 2.2, z0 + 60.2), (0.01, z0 + 60)], n, obj=o, dens=1.0)
    q = np.linspace(-0.12, 1.12, 26) * math.pi                       # a bent wire is its handle
    y = 34 * np.cos(q)
    m.tube("wire", np.stack([0 * q + 1.5 * np.sin(3 * q), y, top - 9 + 34 * np.sin(q)], 1), 1.0, 7, obj=o, dens=1.6)

    def candle(P):
        P = np.asarray(P, F)
        r = np.hypot(P[:, 0], P[:, 1])
        b = np.arctan2(P[:, 1], P[:, 0])
        d = np.maximum(r - 11.2 - 0.3 * np.sin(3 * b), np.maximum(P[:, 2] - 38.5 + 1.4 * np.sin(b + 1), -P[:, 2]))
        d = -smin(-d, ell(P, (0, 0, 42), (9.2, 9.2, 8.5)), 1.2)
        d = smin(d, ell(P, (2, -1, 0), (26, 22, 5.0)) + 1.0 * fbm(P, 12, 43, 2), 3)
        for k, (w, z1) in enumerate(((0.4, 4), (2.2, 14), (3.9, 2), (5.2, 9))):
            path = np.array([[11.2 * math.cos(w), 11.2 * math.sin(w), 37 - k], [12.0 * math.cos(w + 0.05), 12.0 * math.sin(w + 0.05), 22], [12.6 * math.cos(w), 12.6 * math.sin(w), z1]])
            d = smin(d, capsules(P, path, [1.6, 1.9, 2.4]), 1.5)
        return d
    m.soft("wax", candle, (-30, -28, -2), (30, 28, 44), 0.9, 2200, obj=o, dens=1.4, drop=lambda c_, n: c_[:, 2] < 0.5)
    m.tube("wick", spline(np.array([[0.2, 0, 30], [0, 0.2, 38], [-0.7, 0.4, 42.5], [0, 0, 46]], float), 10), np.linspace(1.2, 0.8, 10), 7, obj=o, dens=2.0)


def paint_tin(A):
    p, l, q = A.p, A.l, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 42, 51, 4), fbm(p, 9, 52, 5), fbm(p, 1.7, 53, 4)
    A.lay(np.ones(A.k), (0.03, 0.026, 0.02), 0.8)
    s = q("stone")
    A.lay(s * 1.0, np.array([0.135, 0.115, 0.090], F) * (1 + 0.22 * n1 + 0.16 * n2 + 0.12 * n3)[:, None], 0.90)
    A.h += s * (0.7 * n2 + 0.35 * n3)
    A.lay(s * sm(0.05, 0.4, n1 + 0.4 * n2) * 0.6, np.array([0.105, 0.058, 0.026], F), 0.88)
    A.lay(s * sm(0.70, 0.35, A.ao) * 0.6, MUD * 0.7, 0.9)
    soot = sm(66, 22, np.hypot(x, y)) * sm(30, 86, z + 6 * n2)
    A.lay(s * soot * 0.9, (0.0095, 0.0090, 0.0088), 0.94)
    # the tin: red and cream print, faded, scraped; its own metal where it was cut; black below from the flame
    c = q("cup")
    a, zz = l[:, 0], z - 100.0
    A.lay(c * 1.0, np.array([0.250, 0.028, 0.018], F) * (1 + 0.06 * n1)[:, None], 0.42)
    band = c * sm(1.0, -1.0, np.abs(zz - 48) - 21)
    A.lay(band, np.array([0.480, 0.420, 0.300], F), 0.42)
    for e in (23.5, 72.5):
        A.lay(c * np.exp(-((zz - e) / 0.7) ** 2) * (zz > 14), (0.330, 0.200, 0.050), 0.42)
    im = np.zeros((int(44 * 16), int(104 * 16)), F)
    words(im, 16, "FENWORTH'S", 52, 15.5, 14.5, OLD, bold=0.15)
    words(im, 16, "GINGER BEER", 52, 27.5, 9.0, FIRA % "Bold", gap=0.8)
    words(im, 16, "BREWED IN STONE  -  330 ML", 52, 36.5, 5.0, FIRA % "Medium", gap=0.2)
    w = np.zeros(A.k, F)
    for c0 in (0.5 * math.pi, 1.5 * math.pi):
        d = (np.mod(a - c0 + math.pi, TAU) - math.pi) * CAN
        k = np.where(c & (np.abs(d) < 50) & (zz > 25) & (zz < 71))[0]
        w[k] = np.maximum(w[k], read(im, 16, d[k] + 52, 70 - zz[k]))
    A.lay(w * 0.95, (0.100, 0.016, 0.012), 0.42)
    metal = np.maximum(c * sm(-3.2, -1.0, zz - 86 + 0.6 * n2 + 2.2 * np.sin(3 * a + 1) * 0.6), c * sm(12, 9, zz))
    sc = A.lines(9, 160, (3, 30), 1.0, 0.2)
    metal = np.maximum(metal, c * sm(0.32, 0.52, 0.5 * n2 + 0.5 * n3 + 0.3 * np.abs(n1)) * 0.8)
    metal = np.maximum(metal, c * sc * 0.7)
    A.lay(metal, np.array([0.290, 0.288, 0.280], F) * (1 + 0.1 * n2)[:, None], 0.40, 0.5)
    A.lay(q("cupin") * 1.0, np.array([0.240, 0.236, 0.225], F) * (1 + 0.12 * n2)[:, None], 0.44, 0.5)
    A.lay(c * sm(34, 2, zz + 9 * n1 + 5 * n2) * 0.96, np.array([0.0095, 0.0088, 0.0083], F) * (1 + 0.5 * n3)[:, None], 0.93, 0.0)
    A.h += c * sm(34, 2, zz + 9 * n1 + 5 * n2) * 0.08 * n3
    A.lay(q("wire") * 1.0, np.array([0.160, 0.140, 0.120], F) * (1 + 0.25 * n2)[:, None], 0.55, 0.5)
    A.lay(q("water") * 1.0, (0.020, 0.019, 0.016), 0.10)
    x_ = q("wax")
    A.lay(x_ * 1.0, np.array([0.560, 0.500, 0.385], F) * (1 + 0.05 * n1 + 0.05 * n2)[:, None], 0.42)
    A.lay(x_ * sm(20, 38, z) * 0.4, (0.650, 0.560, 0.400), 0.38)
    A.lay(x_ * sm(0.2, 0.5, n2 + 0.4 * n1) * 0.35, (0.220, 0.170, 0.110), 0.6)
    A.lay(x_ * sm(6, 2, np.hypot(x, y)) * (z > 28) * 0.8, (0.060, 0.040, 0.022), 0.4)
    A.h += x_ * 0.12 * n2
    A.lay(q("wick") * 1.0, (0.012, 0.011, 0.010), 0.95)


# ------------------------------------------------------------------ on the wall
def decal(name, c, a, size, normal=None):
    out = np.concatenate([np.clip(G.to_srgb(c), 0, 1), np.clip(a, 0, 1)[..., None]], -1).astype(F)
    out = (cv2.resize(out, size, interpolation=cv2.INTER_AREA) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(K.OUT, "T_%s_%s_BC.png" % (K.PREFIX, name)), out[..., [2, 1, 0, 3]])
    if normal is not None:
        h, px = normal
        dy, dx = np.gradient(cv2.GaussianBlur(h, (0, 0), 1.2))
        n = np.stack([-dx * px, dy * px, np.ones_like(h)], -1)
        n = cv2.resize((n / np.linalg.norm(n, axis=-1, keepdims=True)).astype(F), size, interpolation=cv2.INTER_AREA)
        cv2.imwrite(os.path.join(K.OUT, "T_%s_%s_N.png" % (K.PREFIX, name)), ((n * 0.5 + 0.5) * 255 + 0.5).clip(0, 255).astype(np.uint8)[..., ::-1])
    print("%s: painted, %d%% covered" % (name, 100 * a.mean()), flush=True)


def chalk():
    """220 x 36 mm: one stroke, pulled from left to right, on rough limewash."""
    W, H, px = 220.0, 36.0, 12.0
    X, Y = np.meshgrid((np.arange(int(W * px)) + 0.5) / px, (np.arange(int(H * px)) + 0.5) / px)
    P = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1).astype(F)
    g1, g2, g3 = (fbm(P, c, s, 4, 0.6).reshape(X.shape) for c, s in ((5.0, 61), (1.3, 62), (34.0, 63)))
    t = (X - 14) / 190
    y = 18.6 - 1.6 * np.sin(np.clip(t, 0, 1) * 2.4) + 0.35 * g3 + 0.5 * np.sin(X / 23)
    half = 2.7 + 0.5 * g3 - 0.9 * sm(0.75, 1.0, t)
    d = np.maximum(np.abs(Y - y) - half, np.maximum(14 - X, X - 204 - 3 * g1))
    a = sm(0.5, -0.8, d + 0.5 * g1) * np.clip(0.80 + 0.9 * g2 + 0.6 * g1 - 0.35 * sm(0.6, 1.0, t), 0, 1)
    a = np.maximum(a, 0.16 * sm(5.5, 0, d) * np.clip(0.4 + g2, 0, 1))  # its dust
    c = np.array([0.620, 0.610, 0.570], F) * (0.92 + 0.12 * g2)[..., None]
    decal("Chalk", c, a, (1024, 128))


KNIFE = {"1": "0,.78 .26,1;.24,1 .24,0", "2": ".02,.80 .30,1;.30,1 .66,.78;.66,.78 .60,.52;.60,.52 0,0;0,0 .70,.02", "9": ".62,.60 .34,.44;.34,.44 .04,.64;.04,.64 .12,.92;.12,.92 .42,1;.42,1 .64,.80;.64,.80 .40,-.02",
         "3": ".04,.96 .60,1;.60,1 .28,.60;.28,.60 .62,.40;.62,.40 .52,.08;.52,.08 .02,.02", "F": "0,1 0,0;0,1 .62,1;0,.52 .48,.54", "T": "0,1 .72,1;.36,1 .36,0", "I": ".04,1 .04,0", "N": "0,0 0,1;0,1 .66,0;.66,0 .66,1", "E": "0,1 0,0;0,1 .60,1;0,.52 .48,.52;0,0 .62,0",
         "B": "0,1 0,0;0,1 .46,.98;.46,.98 .54,.76;.54,.76 .36,.54;0,.53 .40,.53;.40,.53 .62,.30;.62,.30 .48,.02;.48,.02 0,0", "W": "0,1 .24,0;.24,0 .48,.70;.48,.70 .72,0;.72,0 .98,1", ".": ".06,.06 .12,0", "H": "0,1 0,0;.64,1 .64,0;0,.50 .64,.52",
         "D": "0,1 0,0;0,1 .40,.98;.40,.98 .68,.70;.68,.70 .66,.28;.66,.28 .38,.02;.38,.02 0,0"}
WIDE = {"1": 0.34, "I": 0.14, ".": 0.24, "W": 1.0, "T": 0.74, "H": 0.70, "N": 0.70, "D": 0.72}


def scratch():
    """740 x 230 mm (drawn 520 x 160 and set down 1.42 times as large), cut into limewash with a pocket knife: straight cuts through the lime into the dark rock, to be read from the floor, three metres below.
    The long one underneath is where the water stood."""
    W, H, px = 520.0, 160.0, 8.0
    r = rng(93)
    deep = np.zeros((int(H * px), int(W * px)), F)

    def cut(a, b, wide=2.6, how=1.0):
        a, b = np.array(a, float), np.array(b, float)
        for k in range(1 + (r.random() < 0.55)):                     # most of them twice
            o = r.normal(0, 0.55, 2) * (k > 0)
            t = np.linspace(-0.02, 1.03, 24)[:, None]
            bow = (b - a)[::-1] * [1, -1] * min(0.012, 0.7 / max(float(np.hypot(*(b - a))), 1.0)) * r.normal()
            Q = a + (b - a) * t + bow * np.sin(t * math.pi) + o
            for i in range(23):
                q = float(t[i, 0])
                w = wide * (0.55 + 0.6 * math.sin(math.pi * min(1, max(0.06, q)) ** 0.8)) * (0.9 if k else 1)
                cv2.line(deep, tuple(int(c * px * 16) for c in Q[i]), tuple(int(c * px * 16) for c in Q[i + 1]), how * (0.72 + 0.28 * math.sin(math.pi * q)), max(2, int(round(w * px))), cv2.LINE_AA, 4)

    def line(text, x, y, high, gap=0.24):
        for ch in text:
            if ch == " ":
                x += 0.50 * high
                continue
            hh, dy = high * (1 + r.normal(0, 0.03)), r.normal(0, 0.6)
            for st in KNIFE[ch].split(";"):
                a, b = [np.array([float(v) for v in q.split(",")]) for q in st.split(" ")]
                a, b = [np.array([x + c[0] * hh + r.normal(0, 0.45), y + dy - c[1] * hh + r.normal(0, 0.45)]) for c in (a, b)]
                cut(a, b, 0.040 * high + 1.9)
            x += (WIDE.get(ch, 0.66) + gap) * hh
        return x
    line("11 FT 2 IN", 50, 74, 50)
    line("9 FEB 93  W. HEBDEN", 34, 128, 30, 0.21)
    cut((14, 154.4), (508, 153.8), 4.0)
    cut((16, 154.8), (300, 154.4), 3.4)
    X, Y = np.meshgrid((np.arange(deep.shape[1]) + 0.5) / px, (np.arange(deep.shape[0]) + 0.5) / px)
    P = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1).astype(F)
    g1, g2 = fbm(P, 6.0, 71, 4, 0.6).reshape(X.shape), fbm(P, 1.4, 72, 3, 0.6).reshape(X.shape)
    m = (deep > 0.3).astype(np.uint8)
    din, dout = cv2.distanceTransform(m, cv2.DIST_L2, 5) / px, cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / px
    d = din - dout + 0.22 * g1 + 0.14 * g2
    inside = sm(-0.25, 0.20, d)
    broken = sm(-0.22, 0.15, g1 + 0.5 * g2)                          # the lime has jumped off along the cut, here and there, and is white where it broke
    edge = sm(2.0, 0.8, dout + 0.7 * g2) * (1 - inside) * broken
    h = -3.4 * sm(-0.25, 1.5, d) + 0.6 * np.exp(-((dout - 0.6) / 0.45) ** 2) * (1 + g1) - 0.5 * edge
    c = np.zeros(deep.shape + (3,), F) + np.array([0.0105, 0.0090, 0.0078], F)                                                       # bare rock, black with damp
    c = c * (1 + 0.5 * g1 + 0.4 * g2)[..., None]
    c += (np.array([0.040, 0.034, 0.028], F) - c) * (sm(0.55, 0.0, d) * 0.6)[..., None]
    c += (np.array([0.560, 0.530, 0.460], F) - c) * (edge * (1 - inside))[..., None]
    a = np.clip(np.maximum(inside, 0.75 * edge), 0, 1)
    decal("Scratch", c, a, (2048, 640 // 5 * 4), (h.astype(F), px * 1.15))


# ------------------------------------------------------------------ the gauge board
FOOT = 304.8


def gauge_board(m, o="SM_Under26_GaugeBoard"):
    """A tarred plank, 240 by 4100, its back at y = 0; it looks to +y here, Unreal's -y."""
    nz, nx = 60, 9
    z, x = np.linspace(0, 4100, nz + 1), np.linspace(-120, 120, nx)
    X, Z = np.meshgrid(x, z, indexing="ij")
    P = np.stack([X, 0 * X, Z], -1).reshape(-1, 3)
    cup = 3.0 * (X / 120) ** 2 + 1.2 * fbm(P, 300, 81, 3).reshape(X.shape)
    foot = 26 + 24 * fbm(np.stack([x, 0 * x, 0 * x], 1), 60, 82, 3)[:, None]
    Zz = np.where(Z < 1, foot, Z)                                    # its foot has rotted away
    side = 1.6 * fbm(np.stack([0 * z, 0 * z, z], 1), 210, 83, 3)[None, :]
    A_ = np.stack([X + side * np.sign(X) * (np.abs(X) > 119), 40 - cup, Zz], -1)
    m.grid("plank", A_.transpose(1, 0, 2), np.stack([Z, X], -1).transpose(1, 0, 2), np.stack([X, Z, 0 * X], -1).transpose(1, 0, 2), obj=o, dens=1.25, smooth=40)
    for e, sg in ((0, -1), (-1, 1)):
        a, b = A_[e], A_[e] * [1, 0, 1]
        q = np.stack([a, (a + b) / 2, b], 1)
        m.grid("plank", q, np.stack([np.repeat(z[:, None], 3, 1), np.repeat([[0, 20, 40]], nz + 1, 0)], -1), np.stack([np.repeat(z[:, None] * 0 + sg * 120, 3, 1), np.repeat(z[:, None], 3, 1), np.ones((nz + 1, 3))], -1), flip=sg < 0, obj=o, dens=0.8)
    for e, sg in ((0, -1), (-1, 1)):
        a, b = A_[:, e], A_[:, e] * [1, 0, 1]
        q = np.stack([a, b], 1)
        m.grid("plank", q, np.stack([np.repeat(x[:, None], 2, 1), np.repeat([[0, 40]], nx, 0)], -1), np.stack([np.repeat(x[:, None], 2, 1), np.full((nx, 2), 4100.0 if e else 0.0), 2 * np.ones((nx, 2))], -1), flip=sg > 0, obj=o, dens=0.6)
    for h in (212.0, 1370.0, 2590.0, 3810.0):                        # coach screws through square washers
        for sx in (-1, 1):
            c = V3(sx * 62 + 4 * math.sin(h), 38.4, h + 8 * math.cos(h + sx))
            m.box("iron", (0, 0, 0), (40, 4, 40), 1.0, rot((0, 1, 0), 12 * math.sin(h * 2 + sx)), at=c, obj=o, dens=1.2)
            m.lathe("iron", [(12.5, 0), (12.5, 9), (11, 11), (0.01, 11.5)], 4, rot((1, 0, 0), -90) @ rot((0, 0, 1), 40 * math.sin(h)), c + V3(0, 2, 0), obj=o, dens=1.4, smooth=20)


def paint_gauge(A):
    from td_under24_chapel import oak
    p, l, q = A.p, A.l, A.on
    x, z = p[:, 0], p[:, 2]
    n1, n2, n3 = fbm(p, 260, 84, 4), fbm(p, 42, 85, 5), fbm(p, 6, 86, 4)
    A.lay(np.ones(A.k), (0.03, 0.025, 0.02), 0.7)
    t = q("plank")
    oak(A, t, (0.034, 0.026, 0.019), 87, coat=(0.0135, 0.0120, 0.0105), worn=0.58, tide=0, gloss=0.66)
    f = t & (l[:, 2] < 0.5)
    k = np.where(f)[0]
    px, W, H = 4.0, 240.0, 4100.0
    im = np.zeros((int(H * px), int(W * px)), F)
    r = rng(18)
    for i in range(1, 14):                                           # a stroke and its figure for every foot, short strokes for the quarters
        h = H - i * FOOT
        y0 = h + r.normal(0, 0.8)
        cv2.rectangle(im, (int(20 * px), int((y0 - 6.5) * px)), (int((114 + r.normal(0, 3)) * px), int((y0 + 6.5) * px)), 1.0, -1)
        words(im, px, str(i), 175 + r.normal(0, 1.5), y0 + (40 if i < 10 else 34) + r.normal(0, 1), (122 if i < 10 else 96) * (1 + r.normal(0, 0.02)), OLD, bold=2.4)
    for i in range(1, 54):
        h = H - i * FOOT / 4
        if i % 4 and h > 6:
            cv2.rectangle(im, (int(20 * px), int((h - 3.4) * px)), (int(((92 if i % 4 == 2 else 66) + r.normal(0, 2)) * px), int((h + 3.4) * px)), 1.0, -1)
    im = cv2.GaussianBlur(im, (0, 0), 1.0)
    w = np.zeros(A.k, F)
    w[k] = read(im, px, 120 - x[k], H - z[k])
    g = fbm(np.stack([x, p[:, 1], z / 14], 1), 11, 88, 5, 0.6)
    wet = 0.10 * sm(1500, 400, z) + 0.12 * sm(560, 420, z)           # the lower it stands the oftener it was under water
    hold = sm(0.66, 0.46, 0.50 * fbm(p, 52, 89, 6, 0.65) + 0.30 * g + 0.22 * n3 + 0.30 + wet)
    A.lay(w * hold * 0.94, np.array([0.470, 0.445, 0.375], F) * (1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.74)
    A.lay(w * (1 - hold) * 0.30, (0.120, 0.108, 0.088), 0.8)         # where it came off the wood under it is paler
    A.h += w * hold * 0.35
    i_ = q("iron")
    A.lay(i_ * 1.0, np.array([0.050, 0.030, 0.019], F) * (1 + 0.3 * n2 + 0.2 * n3)[:, None], 0.84)
    A.lay(i_ * sm(0.0, 0.4, n3) * 0.6, (0.110, 0.052, 0.022), 0.88)
    A.h += i_ * 0.4 * n3
    for h in (212.0, 1370.0, 2590.0, 3810.0):                        # each screw has wept
        for sx in (-1, 1):
            c = sx * 62 + 4 * math.sin(h)
            d = sm(26, 6, np.abs(x - c + 5 * g)) * (z < h) * sm(h - 420, h - 20, z)
            A.lay(f * d * np.clip(0.45 + 0.7 * g, 0, 1) * 0.75, (0.092, 0.044, 0.019), 0.82)
    for at, how, wide in ((452, 0.60, 13.0), (488, 0.50, 9.0), (520, 0.45, 7.0), (549, 0.50, 5.0), (1346, 0.45, 7.0), (1362, 0.35, 5.0), (3402, 0.42, 5.0)):
        A.lay(np.exp(-((z - at - 9 * n1 - 5 * n2) / wide) ** 2) * how, (0.165, 0.118, 0.072), 0.88)
    A.lay(sm(552, 440, z + 14 * n1) * np.clip(0.40 + 0.5 * n2, 0, 1) * 0.65, MUD * 1.4, 0.86)
    lime = sm(0.30, 0.46, fbm(p, 46, 90, 5, 0.6)) * sm(104, 119, np.abs(x) + 8 * n2)                                                  # the wall was whitewashed round it, not behind it
    A.lay(lime * 0.85, np.array([0.350, 0.330, 0.285], F) * (0.9 + 0.12 * n3)[:, None], 0.92)
    A.lay(np.clip(0.12 + 0.4 * n1 + 0.3 * n2, 0, 1) * 0.35, (0.110, 0.096, 0.076), 0.9)
    A.r = np.clip(A.r, 0.46, 1)


# ------------------------------------------------------------------ what the water left behind the pipe
def tuft(m, o="SM_Under26_Tuft"):
    """500 long, pressed between a pipe and the wall behind it (+y here); its origin is on top of the pipe."""
    r = rng(26)
    lib = []
    for k in range(6):                                               # twigs, each with a few side shoots
        L = G.Mesh()
        long, th = (420, 360, 300, 250, 330, 200)[k], (5.2, 4.2, 3.4, 2.8, 3.8, 2.4)[k]
        c = np.cumsum(np.concatenate([[[0, 0, 0]], np.stack([np.full(6, long / 6), r.normal(0, long / 26, 6), r.normal(0, long / 26, 6)], 1)]), 0) - [long / 2, 0, 0]
        P = spline(c, 16)
        at = V3(6000, 300 * k, 900)
        L.tube("twig", P + at, np.linspace(th, th * 0.35, 16), 7, obj="_lib", dens=1.3)
        for j in range(3):
            i = int(r.integers(4, 13))
            d = unit(r.normal(size=3) * [0.5, 1, 1] + [0.9, 0, 0])
            q = spline(np.array([P[i], P[i] + d * 26, P[i] + d * r.uniform(48, 96) + r.normal(0, 6, 3)]), 7)
            L.tube("twig", q + at, np.linspace(th * 0.5, 0.7, 7), 5, obj="_lib", dens=1.1)
        L.seat = at
        m += L
        lib.append(L)
    straw = []
    for k in range(5):
        L = G.Mesh()
        long = (260, 210, 300, 170, 230)[k]
        a = r.normal(0, 0.16, 5)
        P = np.cumsum(np.concatenate([[[0, 0, 0]], long / 5 * np.stack([np.cos(np.cumsum(a)), np.sin(np.cumsum(a)), r.normal(0, 0.10, 5)], 1)]), 0)
        P = np.concatenate([np.linspace(P[i], P[i + 1], 4)[:-1] for i in range(5)] + [P[-1:]]) - P.mean(0)
        at = V3(6000, 300 * k, 1500)
        L.tube("straw", P + at, r.uniform(1.3, 2.1), 5, obj="_lib", dens=1.1)
        L.seat = at
        m += L
        straw.append(L)
    for i in range(46):
        M = rot((0, 0, 1), r.normal(0, 20)) @ rot((0, 1, 0), r.normal(0, 13)) @ rot((1, 0, 0), r.uniform(0, 360))
        y = r.normal(70, 48)
        m.copies(lib[int(r.integers(0, 6))], M, (r.normal(0, 72), float(np.clip(y, -52, 150)), float(np.clip(26 + r.normal(0, 26) - 0.16 * np.abs(y - 60), -34, 88))), obj=o)
    for i in range(120):
        M = rot((0, 0, 1), r.normal(0, 30)) @ rot((0, 1, 0), r.normal(4, 18)) @ rot((1, 0, 0), r.uniform(0, 360))
        y = r.normal(62, 52)
        m.copies(straw[int(r.integers(0, 5))], M, (r.normal(0, 96), float(np.clip(y, -66, 150)), float(np.clip(30 + r.normal(0, 28) - 0.18 * np.abs(y - 60), -46, 96))), obj=o)
    for i in range(9):                                               # some hang down before the pipe
        M = rot((1, 0, 0), r.uniform(-16, 16)) @ rot((0, 1, 0), 90 + r.normal(0, 22))
        m.copies(straw[i % 5], M, (r.uniform(-190, 170), r.uniform(-142, -112), r.uniform(-60, -10)), obj=o)

    def clot(P):                                                     # silt that dried between them
        P = np.asarray(P, F)
        f = ell(P, (-30, 78, 0), (185, 62, 36))
        f = smin(f, ell(P, (120, 60, 6), (90, 60, 30)), 20)
        return f + 10 * fbm(P, 46, 27, 4) + 4 * fbm(P, 13, 28, 3)
    m.soft("silt", clot, (-240, -10, -46), (230, 156, 52), 4.0, 2600, obj=o, dens=0.8)
    # baler twine, blue
    c = np.array([[-226, 10, 30], [-180, -30, 70], [-120, 40, 84], [-60, 96, 62], [10, 40, 92], [34, -46, 74], [-20, -98, 26], [-46, -134, -44], [-30, -146, -104], [-38, -143, -150]], float)
    m.tube("twine", spline(c, 90), 1.9, 6, obj=o, dens=1.2)
    m.tube("twine", spline(np.array([[10, 40, 92], [60, 70, 84], [120, 30, 80], [170, -36, 40], [186, -90, -10]], float), 40), 1.9, 6, obj=o, dens=1.2)
    # the packet
    W, H = 128.0, 168.0
    nu, nv = 42, 54
    u, v = np.meshgrid(np.linspace(-W / 2, W / 2, nu), np.linspace(-H / 2, H / 2, nv), indexing="ij")
    Q = np.stack([u, v, 0 * u], -1).reshape(-1, 3)
    e = np.clip(np.minimum(W / 2 - np.abs(u), H / 2 - np.abs(v)) / 34, 0, 1) ** 0.6
    c1, c2 = crumple(Q, 58, 29).reshape(u.shape), crumple(Q, 23, 30).reshape(u.shape)
    bend = 11 * np.sin(u / 46 + 0.6) + 9 * np.sin(v / 58 - 0.4) - 0.0022 * u ** 2
    M = rot((0, 0, 1), 9) @ rot((1, 0, 0), 47) @ rot((0, 0, 1), -13)
    at = V3(66, -36, 74)
    for up in (1, -1):
        Z = bend + up * (0.6 + 7.5 * e) + (10 * c1 + 4.5 * c2) * (0.5 + 0.5 * e)
        S = np.stack([u * (1 - 0.03 * e), v + 3 * np.sin(u / 7) * (v > H / 2 - 2), Z], -1)
        m.grid("packet" if up > 0 else "packback", S @ M.T + at, np.stack([u * up, v], -1), np.stack([u, v, 0 * u + up], -1), flip=up < 0, obj=o, dens=4.2 if up > 0 else 1.2, smooth=30)


def paint_tuft(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 90, 91, 4), fbm(p, 16, 92, 5), fbm(p, 2.6, 93, 4)
    A.lay(np.ones(A.k), (0.03, 0.025, 0.02), 0.85)
    t, s = q("twig"), q("straw")
    rnd = fbm(np.stack([0 * p[:, 0], p[:, 1] // 300 * 77, 0 * p[:, 0]], 1), 20, 94, 1)
    A.lay(t * 1.0, np.array([0.062, 0.045, 0.031], F) * (1 + 0.3 * n2 + 0.5 * rnd + 0.25 * n3)[:, None], 0.88)
    A.lay(t * sm(0.1, 0.45, n2 + 0.4 * n3) * 0.7, (0.130, 0.106, 0.078), 0.88)                                                          # its bark is off
    A.h += t * 0.35 * n3
    A.lay(s * 1.0, np.array([0.215, 0.160, 0.085], F) * (1 + 0.25 * n2 + 0.5 * rnd)[:, None], 0.80)
    A.lay(s * sm(0.0, 0.5, n2) * 0.5, (0.105, 0.074, 0.040), 0.85)
    c = q("silt")
    A.lay(c * 1.0, np.array([0.105, 0.082, 0.056], F) * (1 + 0.2 * n1 + 0.16 * n2 + 0.12 * n3)[:, None], 0.93)
    A.h += c * (1.2 * n2 + 0.5 * n3)
    A.lay(c * sm(0.65, 0.3, A.ao) * 0.7, (0.030, 0.023, 0.016), 0.9)
    b = q("twine")
    A.lay(b * 1.0, np.array([0.034, 0.096, 0.190], F) * (1 + 0.25 * np.sin(l[:, 0] * 2.2 + l[:, 1]) + 0.1 * n2)[:, None], 0.70)
    A.lay(b * sm(-0.1, 0.35, n1 + 0.5 * n2) * 0.65, MUD * 2.0, 0.85)
    A.h += b * 0.25 * np.sin(l[:, 0] * 2.2 + l[:, 1])
    # the packet: yellow gone to cream, green gone to grey
    k = np.where(q("packet"))[0]
    if len(k):
        W, H, px = 128.0, 168.0, 16
        im = np.zeros((int(H * px), int(W * px), 3), F) + np.array([0.560, 0.450, 0.170], F)
        g = np.linspace(0, 1, im.shape[0])[:, None, None]
        im = im * (1 - 0.18 * g)

        def lay(mask, col):
            nonlocal im
            im = im * (1 - mask[..., None]) + np.array(col, F) * mask[..., None]

        def blank():
            return np.zeros(im.shape[:2], F)
        a = blank()
        cv2.ellipse(a, (int(64 * px), int(48 * px)), (int(57 * px), int(22 * px)), -7, 0, 360, 1.0, -1, cv2.LINE_AA)
        lay(a, (0.055, 0.170, 0.095))
        a = blank()
        words(a, px, "BECKWITH'S", 64, 54.4, 17.6, OLD, bold=0.5)
        a = cv2.warpAffine(a, cv2.getRotationMatrix2D((64 * px, 48 * px), 7, 1.0), (a.shape[1], a.shape[0]))
        lay(a, (0.640, 0.560, 0.360))
        a = blank()
        words(a, px, "CHEESE AND", 64, 84, 13.5, FIRA % "Bold")
        words(a, px, "ONION", 64, 100, 17.5, FIRA % "Bold", gap=1.2)
        lay(a, (0.055, 0.150, 0.085))
        a = blank()                                                  # an onion and a wedge of cheese
        cv2.ellipse(a, (int(45 * px), int(124 * px)), (int(15 * px), int(13 * px)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        cv2.fillPoly(a, [np.int32(np.array([[40, 113], [45, 101], [50, 113]]) * px)], 1.0, cv2.LINE_AA)
        lay(a, (0.420, 0.190, 0.070))
        a = blank()
        for w_ in (4, 8, 12):
            cv2.ellipse(a, (int(45 * px), int(124 * px)), (int(w_ * px), int(13 * px)), 0, 0, 360, 0.8, 9, cv2.LINE_AA)
        lay(a, (0.250, 0.100, 0.040))
        a = blank()
        cv2.fillPoly(a, [np.int32(np.array([[68, 136], [104, 136], [104, 118], [68, 128]]) * px)], 1.0, cv2.LINE_AA)
        cv2.fillPoly(a, [np.int32(np.array([[68, 126.5], [104, 116.5], [92, 109], [66, 124]]) * px)], 0.7, cv2.LINE_AA)
        lay(a, (0.600, 0.420, 0.060))
        a = blank()
        words(a, px, "POTATO CRISPS   25 g", 64, 148, 6.2, FIRA % "Medium", gap=0.2)
        words(a, px, "BEST BEFORE  14 MAR 2026", 64, 158, 7.4, FIRA % "Medium", gap=0.2)
        lay(a, (0.030, 0.034, 0.030))
        o_ = np.stack([read(im[..., j].copy(), px, l[k, 0] + W / 2, H / 2 - l[k, 1]) for j in range(3)], 1)
        fade = np.clip(0.36 + 0.5 * n1[k] + 0.3 * n2[k], 0.10, 0.75)[:, None]
        grey = o_.mean(1, keepdims=True) * np.array([1.05, 1.0, 0.86], F)
        A.c[k] = o_ * (1 - fade) + (grey * 0.7 + 0.12) * fade
        A.r[k] = 0.46
        ab = cells(np.stack([l[k, 0], l[k, 1], 0 * l[k, 0]], 1), 23.0, 30)
        ab2 = cells(np.stack([l[k, 0], l[k, 1], 0 * l[k, 0]], 1), 9.0, 95)
        cr = np.maximum(np.exp(-((ab[1] - ab[0]) * 23 / 0.7) ** 2), 0.6 * np.exp(-((ab2[1] - ab2[0]) * 9 / 0.4) ** 2))                  # the print has cracked off its creases
        w = np.zeros(A.k, F)
        w[k] = cr * np.clip(0.6 + 0.8 * n2[k], 0, 1)
        A.lay(w * 0.75, (0.420, 0.415, 0.400), 0.42, 0.2)
        A.h[k] += 0.9 * crumple(np.stack([l[k, 0], l[k, 1], 0 * l[k, 0]], 1), 9.0, 95)
        w = np.zeros(A.k, F)
        w[k] = sm(0.10, 0.5, n1[k] + 0.6 * n2[k] - 0.12)
        A.lay(w * 0.62, MUD * 2.0, 0.85)
    g = q("packback")
    A.lay(g * 1.0, np.array([0.260, 0.256, 0.245], F) * (1 + 0.15 * n2)[:, None], 0.42, 0.4)
    A.lay(g * sm(-0.1, 0.4, n2) * 0.6, MUD * 1.8, 0.8, 0.0)
    A.lay(sm(0.35, 0.95, A.n[:, 2]) * (t | s) * np.clip(0.2 + 0.5 * n2, 0, 1) * 0.6, MUD * 2.0, 0.92)
    A.lay(sm(0.45, 0.15, A.ao) * 0.6, (0.020, 0.016, 0.012), 0.92)
    A.r = np.clip(A.r, 0.40, 1)


# ------------------------------------------------------------------ the bag as it comes
def foil_pack(m, o="SM_Under26_FoilPack"):
    """200 x 120 x 50: folded over and over, held by a rubber band."""
    lay = 13
    for k in range(lay):                                             # layer on layer, each a little out of line; every second fold is on the other side
        z0, z1 = 1.5 + 47 * k / lay, 1.5 + 47 * (k + 1) / lay - 0.7
        r = rng(40 + k)
        hx, hy = 99 + r.uniform(-3, 1.5), 59 + r.uniform(-3, 1.5)
        n = 17
        X, Y = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, n), indexing="ij")
        for up in ((1, -1) if k == lay - 1 else (-1,) if k == 0 else ()):
            Q = np.stack([X * hx, Y * hy, 0 * X + 60 * k], -1).reshape(-1, 3)
            puff = 5.5 * (1 - np.abs(X) ** 4) * (1 - np.abs(Y) ** 4) * up + 1.6 * crumple(Q, 30, 41).reshape(X.shape)
            pinch = 5.0 * np.exp(-((X - 0.12) / 0.07) ** 2) * up
            m.grid("foil", np.stack([X * hx, Y * hy, np.maximum((z1 if up > 0 else z0) + puff - pinch, 0.3)], -1), np.stack([X * hx * up, Y * hy], -1), np.stack([X * hx, Y * hy, 0 * X + up], -1), flip=up < 0, obj=o, dens=1.0, smooth=30)
        c = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy], [-hx, -hy]])
        t = np.linspace(0, 4, 121)
        E = np.stack([np.interp(t, np.arange(5), c[:, j]) for j in (0, 1)], 1)
        d = np.stack([np.interp(t, np.arange(5), v) for v in ([-0.7, 0.7, 0.7, -0.7, -0.7], [-0.7, -0.7, 0.7, 0.7, -0.7])], 1)
        P3 = np.stack([E[:, 0], E[:, 1], 0 * t + 60 * k], 1)
        w = 1.3 * fbm(P3, 26, 42, 3)
        round_ = [(0.0, z0), (1.6, z0 + 0.6), (1.9, (z0 + z1) / 2), (1.6, z1 - 0.6), (0.0, z1)]
        S = np.stack([np.concatenate([E + d * (q[0] + w[:, None] * 0.8), (q[1] + 0.9 * w + 1.2 * np.sin(t * 2.1 + k) * (k / lay))[:, None]], 1) for q in round_], 1)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))])
        m.grid("side", S, np.stack([np.repeat(s[:, None], 5, 1), np.repeat(np.array([0, 1.8, 3, 4.2, 6])[None], len(s), 0)], -1), None, obj=o, dens=0.7, smooth=60)
    q = np.linspace(0, TAU, 49)
    x = 12.0
    ring = np.stack([0 * q + x + 1.5 * np.sin(3 * q), np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.28 * 61.5, 25.5 + np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.28 * 24.6], 1)
    strap(m, o, "band", ring, V3(1, 0, 0), 6.0, 1.5, 1.6)


def paint_pack(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 60, 131, 4), fbm(p, 14, 132, 5), fbm(p, 2.6, 133, 4)
    col = np.array([0.610, 0.160, 0.018], F)
    A.lay(np.ones(A.k), col * (1 + 0.06 * n1 + 0.05 * n2)[:, None], 0.38)
    f = q("foil")
    P = np.stack([l[:, 0], l[:, 1], 40 * l[:, 2]], 1).astype(F)
    A.h += f * (1.6 * crumple(P, 13, 134) + 0.6 * crumple(P, 5.5, 135))
    ab = cells(P, 30.0, 41)
    A.lay(f * np.exp(-((ab[1] - ab[0]) * 30 / 1.1) ** 2) * 0.45, (0.780, 0.310, 0.090), 0.52)
    A.lay(q("side") * np.clip(0.3 + 0.6 * n2, 0, 1) * 0.5, col * 0.55, 0.46)
    im = np.zeros((int(120 * 10), int(200 * 10)), F)
    words(im, 10, "SURVIVAL BAG", 100, 48, 22, FIRA % "Bold")
    words(im, 10, "FOR TWO PERSONS", 100, 64, 11.5, FIRA % "Medium")
    words(im, 10, "Keep it dry.  Use it once.", 100, 86, 7.5, FIRA % "Medium")
    cv2.rectangle(im, (180, 200), (1820, 960), 1.0, 11, cv2.LINE_AA)
    k = np.where(f & (l[:, 2] > 0))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, l[k, 0] + 100, 60 - l[k, 1])
    A.lay(w * np.clip(0.95 + 0.4 * n3, 0, 1) * 0.92, (0.020, 0.014, 0.012), 0.5)
    A.lay(q("band") * 1.0, np.array([0.150, 0.095, 0.048], F) * (1 + 0.1 * n2)[:, None], 0.78)
    A.lay(sm(0.7, 0.3, A.ao) * 0.6, (0.110, 0.026, 0.006), 0.6)
    A.lay(sm(0.10, 0.5, n1 + 0.5 * n2) * 0.45, MUD * 1.6, 0.72)


OTHER = {"Chalk": chalk, "Scratch": scratch}
GROUPS = {"Foil": (foil_bag, paint_foil, 2048, 2048, 160.0, 1200), "Tin": (tin, paint_tin, 1024, 1024, 40.0, 400), "Gauge": (gauge_board, paint_gauge, 2048, 2048, 60.0, 1040),
          "Tuft": (tuft, paint_tuft, 2048, 2048, 60.0, 500), "Pack": (foil_pack, paint_pack, 1024, 1024, 30.0, 420)}
