"""THE DROP - mission 2.7, Camp 3: the ground sheet on the sand, a small gas stove with its pan, the washing line, the lantern; and for the river the loop that is thrown and the pulley with its slings.
td_river27_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells
from td_under24_paper import read, words
from td_under26_small import crumple

rng = np.random.default_rng
TAU = math.tau
SAND = np.array([0.330, 0.265, 0.175], F)
NORTH = rot((1, 0, 0), 90)


# ------------------------------------------------------------------ the ground sheet
def ground_sheet(m, o="SM_River27_GroundSheet"):
    """2200 by 1600, its origin in the middle of it on the sand; the orange side is up, one corner has turned over."""
    nx, ny = 190, 138
    x, y = np.linspace(-1100, 1100, nx), np.linspace(-800, 800, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    sh = X.shape
    rim = np.minimum(1100 - np.abs(X), 800 - np.abs(Y))
    base = 9 + 7 * fbm(P, 520, 3, 3).reshape(sh)                     # the sand under it
    c1 = crumple(P + 9 * np.stack([fbm(P, 60, 4, 2)] * 3, 1), 190, 5).reshape(sh)
    c2 = crumple(P, 66, 6).reshape(sh)
    ridge = (1 - np.abs(fbm(P * np.array([1, 0.55, 1], F), 420, 7, 2))).reshape(sh) ** 16 * 26                                         # where it was pulled and slid together
    Z = base + 9 * c1 + 4.5 * c2 + ridge * (0.6 + c1) + 9 * sm(60, 0, rim) * np.clip(fbm(P, 210, 8, 3).reshape(sh) + 0.35, 0, 1.4) * 2.2
    wx, wy = 26 * fbm(P, 380, 9, 3).reshape(sh), 26 * fbm(P, 380, 10, 3).reshape(sh)
    # the corner at +x, -y: everything beyond the fold lies back over the sheet, with its grey side up
    a = np.array([1.0, -0.84]) / math.hypot(1.0, 0.84)
    d = X * a[0] + Y * a[1] - (1100 * a[0] + 800 * -a[1] - 330)
    over = d > 0
    r = 13.0
    t = np.clip(d / r, 0, math.pi)
    beyond = np.clip(d - math.pi * r, 0, None)
    along = np.where(over, r * np.sin(t) - beyond - d, 0)
    up = np.where(over, r * (1 - np.cos(t)) + 3.5 * np.abs(c2) + 2, 0)
    Q = np.stack([X + wx + along * a[0], Y + wy + along * a[1], np.maximum(Z + up, 1.0)], -1)
    UV = np.stack([X, Y], -1)
    e = np.linspace(0, nx - 1, 3).astype(int)
    for i, j in zip(e[:-1], e[1:]):
        m.grid("foil", Q[i:j + 1], UV[i:j + 1], np.stack([X, Y, np.where(d > r * 1.4, 1.0, 0.0)], -1)[i:j + 1], obj=o, smooth=30)


def paint_sheet(A):
    l = A.l
    P = np.stack([l[:, 0], l[:, 1], 0 * l[:, 0]], 1).astype(F)
    n1, n2, n3 = fbm(P, 330, 21, 4), fbm(P, 52, 22, 5), fbm(P, 6, 23, 4)
    back = l[:, 2] > 0.5
    f, g = crumple(P, 27, 24), crumple(P + 2 * np.stack([n2, n3, n2], 1), 10.5, 25)
    A.h += 4.6 * f + 1.6 * g + 0.2 * n3
    fold = np.zeros(A.k, F)
    for w, size in ((l[:, 0], 275.0), (l[:, 1], 200.0)):
        e = np.mod(w + size / 2, size) - size / 2
        i = np.floor((w + size / 2) / size)
        fold = np.maximum(fold, np.exp(-(e / 1.2) ** 2))
        A.h += np.where(np.mod(i, 2) < 1, 1, -1) * 3.4 * np.exp(-np.abs(e) / 6.5)
    col = np.where(back[:, None], np.array([0.330, 0.330, 0.322], F), np.array([0.560, 0.150, 0.018], F))
    A.lay(np.ones(A.k), col * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.42 + 0.03 * n2)
    ab = cells(P, 66.0, 6)
    ab2 = cells(P, 27.0, 24)
    crease = np.maximum(np.exp(-((ab[1] - ab[0]) * 66 / 1.6) ** 2), 0.8 * np.exp(-((ab2[1] - ab2[0]) * 27 / 0.9) ** 2))
    A.lay(np.maximum(crease * np.clip(0.5 + n2, 0, 1), 0.85 * fold) * 0.50, col * 0.6 + 0.22, 0.55)
    A.lay(sm(0.85, 0.5, A.ao) * 0.35, col * 0.35, 0.6)
    # sand: blown over its edges, caught in the hollows, scuffed about by knees and boots
    rim = np.minimum(1100 - np.abs(l[:, 0]), 800 - np.abs(l[:, 1]))
    low = sm(0.3, -0.35, f + 0.6 * crumple(P, 66, 6))
    grains = np.clip(0.55 + 0.9 * n3, 0, 1)
    s = sm(0.10, 0.55, 0.50 * low + 0.40 * n1 + 0.30 * n2 + 0.25 * n3 + 0.70 * sm(150, 10, rim + 90 * n2) - 0.46)
    A.lay(s * (0.25 + 0.75 * grains) * 0.80, SAND * (1 + 0.16 * n3 + 0.10 * n2)[:, None], 0.95)
    A.h += s * (0.7 + 0.8 * n3)
    for cx, cy, a in ((-420, 210, 0.5), (-160, 330, 0.62), (380, -190, 2.4), (560, 60, 2.2)):                                             # where somebody stood
        u, v = (l[:, 0] - cx) * math.cos(a) + (l[:, 1] - cy) * math.sin(a), -(l[:, 0] - cx) * math.sin(a) + (l[:, 1] - cy) * math.cos(a)
        sole = np.maximum(np.abs(v) - 46 + 10 * sm(-20, 40, u) - 8 * sm(60, 120, u), np.abs(u) - 142)
        tread = np.sin(u * TAU / 24 + 1.6 * np.sin(v / 14)) > -0.1
        A.lay(sm(5, -5, sole) * tread * np.clip(0.55 + 0.8 * n2 + 0.4 * n3, 0, 1) * 0.55, SAND * 0.8, 0.93)
    dots = cells(P, 11.0, 26)
    A.lay(sm(0.20, 0.12, dots[0]) * (np.mod(dots[2] * 7.7, 1) < 0.22 + 0.3 * n1) * 0.8, SAND * 0.75, 0.95)
    A.r = np.clip(A.r, 0.40, 1)


# ------------------------------------------------------------------ the stove
def dent(P, at, wide, deep, to):
    d = np.linalg.norm(P - np.asarray(at, float), axis=-1)
    return P + np.asarray(to, float) * (deep * np.exp(-(d / wide) ** 2))[..., None]


def stove(m, o="SM_River27_Stove"):
    """A burner screwed on its cartridge, a pan on three arms: 190 high, its origin on the ground."""
    k = dict(obj=o)
    n0 = len(m.isl)
    m.lathe("can", [(30, 3), (41, 1.5), (44, 0), (45.6, 1.5), (45.6, 4.5), (44.4, 6), (44.4, 40), (45.6, 41.5), (45.6, 44.5), (44.2, 46.5), (41, 52), (33, 59), (22, 63.5), (14, 65)], 56, dens=1.3, smooth=45, **k)
    m.lathe("can", [(0.01, 6), (26, 6), (30, 3)][::-1], 32, rot((1, 0, 0), 180), (0, 0, 9), dens=0.3, **k)
    m.lathe("steel", [(14, 64), (14, 71), (12.8, 72.5), (9.5, 73), (9.5, 76)], 28, dens=1.3, **k)
    m.lathe("brass", [(9.5, 75), (12.5, 76), (12.5, 86), (11, 88), (8, 89), (8, 101)], 24, dens=1.4, **k)
    m.lathe("steel", [(8, 99), (15, 102), (24.5, 108), (26, 111), (26, 115), (24, 116.4), (18, 117), (17, 115.8), (0.01, 115.4)], 36, dens=1.5, smooth=35, **k)
    m.tube("brass", [[0, 11, 81], [0, 25, 81]], 5.0, 14, dens=1.3, **k)                                                             # the valve, with a folding wire for a handle
    w = np.array([[0, 23, 81], [0, 31, 84.5], [0, 47, 86], [0, 63, 82], [0, 66, 74], [0, 57, 69.5], [0, 40, 71], [0, 29, 77], [0, 23, 81]], float)
    m.tube("steel", spline(w, 40), 1.25, 8, caps=False, dens=1.3, **k)
    for i in range(3):                                               # three arms, serrated on top
        a = i * TAU / 3 + 0.5
        d = np.array([math.cos(a), math.sin(a), 0])
        s = np.array([-d[1], d[0], 0])
        M = np.stack([d, s, V3(0, 0, 1)], 1)
        m.box("steel", (0, 0, 0), (13, 2.0, 24), 0.6, M @ rot((0, 1, 0), 24), at=d * 19 + V3(0, 0, 108), dens=1.3, **k)
        m.box("steel", (0, 0, 0), (40, 2.0, 7), 0.6, M, at=d * 41 + V3(0, 0, 119), dens=1.3, **k)
        for j in range(5):
            m.box("steel", (0, 0, 0), (3, 2.0, 3), 0.4, M @ rot((0, 1, 0), 45), at=d * (26 + 7.5 * j) + V3(0, 0, 122.3), dens=0.9, **k)
    # the pan: thin aluminium, somebody has sat on it
    z = 124.0
    n1 = len(m.isl)
    out = [(48, z), (54, z + 1.0), (59, z + 5), (61, z + 12), (61.6, z + 24), (62, z + 36), (62.4, z + 48), (62.8, z + 60), (64.4, z + 62), (65, z + 63.6), (64, z + 65), (62.6, z + 64.6)]
    m.lathe("pan", [(0.01, z)] + out[:1], 48, rot((1, 0, 0), 180), (0, 0, 2 * z), dens=1.0, **k)
    m.lathe("pan", out, 72, dens=1.3, smooth=40, **k)
    m.lathe("panin", [(62.6, z + 64.6), (61.4, z + 60), (60.8, z + 48), (60.4, z + 36), (60, z + 24), (59.4, z + 12), (56, z + 5), (50, z + 2), (0.01, z + 1.6)], 60, dens=1.0, smooth=40, **k)
    m.lathe("water", [(60.9, z + 40.6), (59.8, z + 40), (0.01, z + 40)], 40, dens=0.5, **k)
    for i in m.isl[n1:]:
        P = i["P"]
        for at, wide, deep, to in (((52, 34, z + 30), 28, 17, (-0.84, -0.54, 0)), ((-44, 45, z + 58), 24, 12, (0.7, -0.7, -0.45)), ((-30, -54, z + 14), 20, 9, (0.5, 0.86, 0.1)), ((10, -62, z + 62), 20, 9, (-0.1, 0.8, -0.5)), ((20, 0, z), 26, 2.0, (0, 0, 1))):
            P = dent(P, at, wide, deep, to)
        i["P"] = P
    M = rot((0, 0, 1), -118)                                         # its handle: a loop of wire on a riveted clip, a sleeve of red rubber
    m.box("steel", (0, 0, 0), (3, 26, 24), 1.0, M, at=M @ V3(63.5, 0, z + 47), dens=1.2, **k)
    for y in (-8, 8):
        m.lathe("steel", [(2.8, 0), (2.3, 1.2), (0.01, 1.9)], 12, M @ rot((0, 1, 0), 90), M @ V3(65, y, z + 53), dens=1.4, **k)
    for y in (-1, 1):
        q = np.array([[64, y * 10, z + 42], [78, y * 10.5, z + 41], [100, y * 9, z + 38], [128, y * 8, z + 35], [150, y * 7.5, z + 33]], float)
        m.tube("steel", spline(q, 18) @ M.T, 1.8, 8, dens=1.2, **k)
    q = np.array([[96, 0, z + 38.5], [112, 0, z + 36.8], [134, 0, z + 34.3], [156, 0, z + 32.4], [160, 0, z + 32]], float)
    m.tube("rubber", spline(q, 14) @ M.T, np.concatenate([[9.0, 11.2], np.full(10, 11.8), [11.0, 8.5]]), 16, dens=1.2, **k)
    del n0


# ------------------------------------------------------------------ the lantern
def lantern(m, o="SM_River27_Lantern"):
    """It hangs by its loop, whose top is the origin; 200 down to its foot. Its window is a part with a material of its own."""
    k = dict(obj=o)
    q = np.linspace(-0.62, math.pi + 0.62, 30)
    m.tube("steel", np.stack([31 * np.cos(q), 0 * q, -34.6 + 32 * np.sin(q)], 1), 2.4, 10, dens=1.2, **k)
    for s in (-1, 1):
        m.box("body", (s * 25, 0, -57), (12, 14, 14), 3, dens=1.2, seg=2, **k)
        m.tube("steel", [[s * 25, -9, -54], [s * 25, 9, -54]], 2.6, 10, dens=1.2, **k)
    m.lathe("body", [(37, -92), (43, -91), (45, -88), (45.4, -76), (44, -70), (38, -64), (26, -60), (10, -58.5), (0.01, -58)], 48, dens=1.2, smooth=40, **k)
    m.lathe("glow", [(36, -154), (37, -152), (37, -94), (36, -92)], 48, dens=0.8, **k)
    for i in range(4):
        a = i * TAU / 4 + 0.4
        m.tube("body", [[41.5 * math.cos(a), 41.5 * math.sin(a), -152], [41.5 * math.cos(a), 41.5 * math.sin(a), -90]], 3.0, 10, dens=1.0, **k)
    m.lathe("body", [(0.01, -199), (38, -199), (43.5, -198), (46, -195), (46.4, -190), (46.4, -160), (45, -156), (43, -154), (37, -153)], 48, dens=1.2, smooth=40, **k)
    for i in range(16):                                              # a ribbed grip round its foot
        a = i * TAU / 16
        if abs(math.sin(a) + 1) > 0.12:
            m.box("rubber", (0, 0, 0), (3.2, 7.5, 27), 1.2, rot((0, 0, 1), math.degrees(a)), at=(47.2 * math.cos(a), 47.2 * math.sin(a), -175), dens=1.0, **k)
    m.lathe("rubber", [(9, 0), (9, 2.4), (7.8, 3.4), (0.01, 3.8)], 22, NORTH, (0, -46, -174), dens=1.6, **k)
    m.lathe("rubber", [(33, 0), (33, 1.6), (0.01, 1.6)][::-1], 32, rot((1, 0, 0), 180) @ rot((1, 0, 0), 180), (0, 0, -200.4), dens=0.3, **k)


def paint_camp(A):
    p, q = A.p, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    st, la = A.of("SM_River27_Stove"), A.of("SM_River27_Lantern")
    n1, n2, n3 = fbm(p, 60, 41, 4), fbm(p, 12, 42, 5), fbm(p, 2.2, 43, 4)
    A.lay(np.ones(A.k), (0.05, 0.045, 0.04), 0.7)
    edge = 1 - A.rays(24, 5.0, inner=True)
    sc = A.lines(5, 700, (3, 40), 1.0, 0.25)
    s = q("steel")
    A.lay(s * 1.0, np.array([0.230, 0.226, 0.215], F) * (1 + 0.1 * n2)[:, None], 0.46, 0.45)
    A.lay(s * sm(0.05, 0.4, n2 + 0.3 * n1) * 0.5, (0.105, 0.070, 0.045), 0.7, 0.15)
    b = q("brass")
    A.lay(b * 1.0, np.array([0.210, 0.140, 0.052], F) * (1 + 0.12 * n2)[:, None], 0.46, 0.45)
    A.lay(b * sm(0.0, 0.45, n2) * 0.6, (0.085, 0.060, 0.030), 0.62, 0.2)
    A.lay(q("rubber") * 1.0, np.where(la[:, None], np.array([0.022, 0.022, 0.022], F), np.array([0.088, 0.016, 0.012], F)) * (1 + 0.12 * n2)[:, None], 0.82)
    A.lay(st * q("rubber") * sm(0.0, 0.45, n2 + 0.5 * n1 + 0.4 * n3) * 0.6, (0.040, 0.030, 0.022), 0.85)
    # the cartridge: blue enamel, a white band, a name nobody sells
    c = q("can")
    A.lay(c * 1.0, np.array([0.030, 0.085, 0.165], F) * (1 + 0.05 * n1)[:, None], 0.50)
    A.lay(c * (z > 46) * 1.0, np.array([0.230, 0.230, 0.222], F) * (1 + 0.06 * n2)[:, None], 0.46, 0.35)
    band = c * sm(0.6, -0.6, np.abs(z - 23) - 13.5)
    A.lay(band, np.array([0.420, 0.410, 0.380], F), 0.52)
    im = np.zeros((int(27 * 16), int(280 * 16)), F)
    for u0 in (70, 210):
        words(im, 16, "TARN GAS", u0, 13.2, 12.6, FIRA % "Bold", gap=0.8)
        words(im, 16, "110 g  BUTANE / PROPANE  -  DO NOT PIERCE OR BURN", u0, 21.0, 4.1, FIRA % "Medium", gap=0.1)
    k = np.where(band > 0.5)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 16, (np.arctan2(y[k], x[k]) + math.pi) * 44.5, 36.5 - z[k])
    A.lay(w * 0.95, (0.030, 0.070, 0.140), 0.5)
    # aluminium: grey, scoured, brown rings of tea in it, black below
    pa, pi = q("pan"), q("panin")
    A.lay((pa | pi) * 1.0, np.array([0.255, 0.253, 0.246], F) * (1 + 0.06 * n1 + 0.05 * n2)[:, None], 0.48, 0.4)
    ring = fbm(np.stack([np.arctan2(y, x) * 8, z * 3, 0 * z], 1), 9, 44, 4)
    A.lay((pa | pi) * np.clip(0.3 + 0.6 * ring, 0, 1) * 0.3, (0.170, 0.165, 0.155), 0.6, 0.3)
    A.lay(pa * sm(32, 4, z - 124 + 12 * n1 + 6 * n2) * 0.92, np.array([0.012, 0.011, 0.010], F) * (1 + 0.5 * n3)[:, None], 0.90, 0.0)
    A.lay(pi * np.exp(-((z - 166 - 1.2 * n2) / 1.4) ** 2) * 0.7, (0.085, 0.060, 0.036), 0.7, 0.0)
    A.lay(q("water") * 1.0, (0.020, 0.018, 0.014), 0.10, 0.0)
    burn = st * s * sm(98, 112, z)                                   # blued and browned by the flame
    A.lay(burn * np.clip(0.5 + 0.7 * n2, 0, 1) * 0.6, (0.066, 0.052, 0.050), 0.6, 0.25)
    # the lantern: grey-green plastic, corners rubbed white
    o = q("body")
    A.lay(o * 1.0, np.array([0.060, 0.074, 0.062], F) * (1 + 0.08 * n1 + 0.05 * n2)[:, None], 0.62)
    A.h += o * 0.05 * fbm(p, 1.0, 45, 2)
    A.lay((o | c) * sm(0.44, 0.66, 0.75 * edge + 0.36 * n2 + 0.28 * n3) * 0.75, np.array([0.215, 0.212, 0.200], F) * (1 + 0.1 * n3)[:, None], 0.70)
    A.lay((o | c | pa | pi) * sc * np.clip(0.5 + n1, 0, 1) * 0.55, (0.270, 0.265, 0.250), 0.62)
    A.h -= (o | c | pa) * sc * 0.03
    k = np.where(la & q("rubber") & (y < -44) & (np.abs(x) < 9))[0]  # the sign on its switch
    w = np.zeros(A.k, F)
    d = np.hypot(x[k], z[k] + 174)
    w[k] = np.maximum(np.exp(-((d - 4.6) / 0.55) ** 2) * ((z[k] + 174 < 2.6) | (np.abs(x[k]) > 1.7)), (np.abs(x[k]) < 0.5) * (np.abs(z[k] + 170) < 2.6))
    A.lay(w * 0.8, (0.300, 0.296, 0.280), 0.7)
    A.lay(sm(0.70, 0.30, A.ao + 0.1 * n2) * 0.6, SAND * 0.22, 0.88, 0.0)
    up = A.n[:, 2]
    A.lay((sm(0.4, 0.95, up) * 0.4 + st * sm(26, 2, z) * 0.7) * np.clip(0.4 + 0.6 * n2 + 0.4 * n3, 0, 1) * ~q("water"), SAND * (0.9 + 0.2 * n3)[:, None], 0.93, 0.0)
    A.r = np.clip(A.r, 0.10, 1)
    A.r = np.where(q("water"), A.r, np.maximum(A.r, 0.40))


# ------------------------------------------------------------------ the washing line
def cord_z(x):
    """How low the cord hangs: 3 m, heavy with wet things."""
    x = np.asarray(x, float)
    return -96 * (1 - (x / 1500) ** 2) - 16 * np.exp(-((x - 420) / 300) ** 2)


def washing(m, o="SM_River27_WashingLine"):
    """3 m of cord along x, tied at its ends at z 0; a jacket with the cord drawn through its sleeves, two pairs of socks thrown over."""
    k = dict(obj=o)
    x = np.linspace(-1500, 1500, 61)
    m.tube("cord", np.stack([x, 1.5 * np.sin(x / 90), cord_z(x)], 1), 1.6, 7, dens=1.0, **k)
    for s in (-1, 1):                                                # the knots at its ends, and a tail
        q = np.linspace(0, 2.6 * TAU, 34)
        m.tube("cord", np.stack([s * (1488 - 14 * q / q[-1] * 1.0), 3.2 * np.cos(q), cord_z(s * 1480) + 3.2 * np.sin(q)], 1), 1.6, 6, dens=0.9, **k)
        m.tube("cord", spline(np.array([[s * 1474, 3, cord_z(1474)], [s * 1466, 8, cord_z(1474) - 18], [s * 1470, 10, cord_z(1474) - 66], [s * 1462, 8, cord_z(1474) - 104]], float), 14), 1.6, 6, dens=0.9, **k)
    # ---- socks, each a flat tube over the cord: the leg behind, the foot in front, bent at the heel
    r = rng(8)
    for i, cx in enumerate((-1120, -1000, -790, -676)):
        pair = i // 2
        z0 = float(cord_z(cx))
        turn = 1 if i % 2 else -1
        g = 9.0
        leg, foot = 168 + r.uniform(-14, 14), 176 + r.uniform(-10, 10)
        path = np.array([[0, -g - 3, -leg], [2, -g - 1, -leg * 0.6], [0, -g, -34], [0, 0, 5.5], [0, g, -34], [-3 * turn, g + 2, -foot * 0.52], [10 * turn, g + 4, -foot * 0.86], [52 * turn, g + 3, -foot * 1.10], [84 * turn, g + 1, -foot * 1.20]], float)
        P = spline(path, 50) + V3(cx, 0, z0)
        t = unit(np.gradient(P, axis=0))
        side = np.where((np.arange(50) < 34)[:, None], V3(1, 0, 0), V3(1, 0, 0))
        side = unit(side - t * np.einsum("ij,ij->i", side, t)[:, None])
        out = np.cross(side, t)
        v = np.linspace(0, 1, 50)
        wide = np.interp(v, [0, 0.05, 0.5, 0.70, 0.80, 0.93, 0.98, 1], [41, 43, 40, 43, 50, 42, 27, 4])
        thick = np.interp(v, [0, 0.5, 0.75, 0.95, 1], [6.5, 4.5, 8, 7, 2])
        a = np.linspace(0, TAU, 25)
        Q3 = np.stack([v[:, None] * 300 + 0 * a[None], np.cos(a)[None] * 40 + 0 * v[:, None], np.sin(a)[None] * 40 + 0 * v[:, None] + 900 * i], -1).reshape(-1, 3)
        w = fbm(Q3, 46, 51, 3).reshape(50, 25)
        X = P[:, None] + side[:, None] * (np.cos(a)[None] * wide[:, None])[..., None] + out[:, None] * (np.sign(np.sin(a))[None] * np.abs(np.sin(a))[None] ** 0.7 * thick[:, None] * (1 + 0.6 * w))[..., None]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        m.grid("sock%d" % pair, X, np.stack([np.repeat(s[:, None], 25, 1), np.repeat(a[None] * 27, 50, 0)], -1), np.stack([np.repeat(v[:, None], 25, 1), np.repeat(a[None], 50, 0), np.full((50, 25), float(i))], -1), flip=True, dens=1.0, smooth=70, **k)
    # ---- the jacket
    cx = 420.0
    zc = float(cord_z(cx))
    na, nv = 96, 56
    a, v = np.linspace(0, TAU, na + 1), np.linspace(0, 1, nv)
    A_, Vv = np.meshgrid(a, v, indexing="ij")
    high = 655.0
    hx = np.interp(Vv, [0, 0.05, 0.13, 0.24, 0.36, 0.8, 1], [92, 160, 214, 236, 250, 266, 262])
    hy = np.interp(Vv, [0, 0.05, 0.14, 0.4, 0.8, 1], [26, 38, 44, 46, 52, 50])
    c, s = np.cos(A_), np.sin(A_)
    X, Y = np.sign(c) * np.abs(c) ** 0.75 * hx, np.sign(s) * np.abs(s) ** 0.75 * hy
    top = 46 - 74 * (np.abs(X) / 250) ** 1.6                          # its shoulders fall away from the collar
    Z = top * (1 - Vv) ** 1.5 - high * Vv + 26 * Vv
    Q3 = np.stack([X, Y, Z], -1).reshape(-1, 3)
    # wet cloth: long folds that run down from the cord, and swags between the shoulders
    folds = np.sin(X / 23 + 1.3 * np.sin(X / 71) + 0.8 * fbm(Q3 * np.array([0.6, 1, 0.12], F), 120, 52, 3).reshape(X.shape) * 3 + np.where(s > 0, 0, 1.7))
    amp = 17 * sm(0.08, 0.55, Vv) * (0.6 + 0.5 * fbm(Q3 * np.array([1, 1, 0.2], F), 190, 53, 2).reshape(X.shape))
    swag = 8 * np.sin(Z / 34 - np.abs(X) / 46) * np.exp(-((Vv - 0.24) / 0.13) ** 2)
    sg = np.sign(s) * np.abs(s) ** 0.4
    Y = Y + sg * (folds * amp + swag) + 10 * fbm(Q3, 260, 54, 2).reshape(X.shape)
    Z = Z + 13 * np.sin(X / 90 + 1) * Vv + 4 * folds * Vv
    P = np.stack([X + cx, Y, Z + zc], -1)
    vs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[na // 4], axis=0), axis=1))])
    us = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, nv // 2], axis=0), axis=1))])
    UV = np.stack(np.meshgrid(us, vs, indexing="ij"), -1)
    L = np.stack([X, Z, np.sign(s) * 1.0], -1)
    e = np.linspace(0, na, 5).astype(int)
    for i, j in zip(e[:-1], e[1:]):
        m.grid("cloth", P[i:j + 1], UV[i:j + 1], L[i:j + 1], flip=True, dens=0.9, smooth=65, **k)
        m.grid("lining", (P * [1, 1, 1] - np.stack([c * 4, s * 4, 0 * s], -1))[i:j + 1], UV[i:j + 1], L[i:j + 1], dens=0.25, smooth=65, **k)
    for sx in (-1, 1):                                               # sleeves, the cord inside them; they hang from it like curtains
        t = np.linspace(0, 1, 34)
        T, B = np.meshgrid(t, np.linspace(0, TAU, 33), indexing="ij")
        xs = cx + sx * (130 + 490 * T)
        drop = np.interp(T, [0, 0.12, 0.26, 0.42, 0.78, 1], [128, 122, 104, 84, 64, 54])
        thick = np.interp(T, [0, 0.14, 0.30, 0.78, 1], [40, 46, 38, 25, 22])
        Q3 = np.stack([xs, 60 * np.cos(B), 60 * np.sin(B)], -1).reshape(-1, 3)
        f1 = np.sin(xs / 17 + 1.6 * np.sin(xs / 47) + sx) * (0.5 - 0.5 * np.sin(B)) * 10
        yy = np.cos(B) * (thick + f1) + 4 * fbm(Q3, 90, 55, 2).reshape(T.shape)
        zz = cord_z(xs) + 6 - drop + np.sin(B) * drop + 5 * np.sin(xs / 31) * (0.5 - 0.5 * np.sin(B))
        S = np.stack([xs, yy, zz], -1)
        su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[:, 0], axis=0), axis=1))])
        m.grid("sleeve", S, np.stack([np.repeat(su[:, None], 33, 1), B * 62], -1), np.stack([T, B, 0 * T + sx], -1), flip=sx > 0, dens=0.9, smooth=65, **k)
        m.grid("lining", S * [1, 0.92, 1] + [0, 0, 0], np.stack([np.repeat(su[:, None], 33, 1), B * 62], -1), None, flip=sx < 0, dens=0.2, smooth=65, **k)
    # collar with its hood rolled away
    q = np.linspace(0, TAU, 45)
    ring = np.stack([cx + 88 * np.cos(q), 34 * np.sin(q) - 6, zc + 54 + 9 * np.sin(q) - 20 * np.cos(q) ** 2], 1)
    m.tube("cloth", ring, 17 + 3 * np.sin(5 * q) + 3 * np.sin(q), 14, caps=False, dens=0.9, **k)


def paint_wash(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 150, 61, 4), fbm(p, 30, 62, 5), fbm(p, 3.4, 63, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.85)
    c = q("cord")
    tw = np.sin(l[:, 0] * TAU / 6.5 + l[:, 1] * 2)
    A.lay(c * 1.0, np.array([0.330, 0.300, 0.080], F) * (1 + 0.15 * tw + 0.1 * n2)[:, None], 0.80)
    A.h += c * 0.25 * tw
    for i, (col, tip) in enumerate((((0.130, 0.128, 0.122), (0.150, 0.030, 0.022)), ((0.055, 0.062, 0.085), (0.170, 0.160, 0.130)))):
        s = q("sock%d" % i)
        A.lay(s * 1.0, np.array(col, F) * (1 + 0.12 * n1 + 0.10 * n3)[:, None], 0.92)
        v = l[:, 0]
        A.lay(s * np.maximum(sm(0.905, 0.925, v), sm(0.055, 0.045, np.abs(v - 0.775)) * sm(-0.2, 0.2, np.cos(l[:, 1] + (0 if i else math.pi)) * 1.0)) * 0.95, np.array(tip, F) * (1 + 0.1 * n3)[:, None], 0.92)
        rib = np.sin(l[:, 1] * 27 * TAU / 3.4)
        A.h += s * np.where(v < 0.30, 0.55 * rib, 0.30 * np.sin(l[:, 1] * 27 * TAU / 2.6) * np.sin(v * 420 * TAU / 3.2))
        A.lay(s * sm(0.05, 0.4, n2) * 0.4, np.array(col, F) * 0.55, 0.88)
        wet = sm(0.62, 0.95, v + 0.10 * n2) + sm(0.22, 0.0, v + 0.05 * n2)
        A.lay(s * np.clip(wet, 0, 1) * 0.65, np.array(col, F) * 0.30, 0.52)
    # teal shell cloth, dark where the water still sits in it
    j = q("cloth", "sleeve")
    A.lay(j * 1.0, np.array([0.020, 0.112, 0.112], F) * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.62)
    A.lay(j * np.clip(0.25 + 0.6 * n1, 0, 1) * 0.4, (0.034, 0.130, 0.126), 0.66)
    b = q("cloth")
    X, Z = l[:, 0], l[:, 1]
    front = l[:, 2] > 0
    A.h += j * (0.6 * n2 + 0.05 * np.sin(p[:, 0] * TAU / 1.1) * np.sin(p[:, 2] * TAU / 1.1))
    yoke = b * (np.abs(l[:, 2]) > 0.5)
    A.lay(yoke * sm(-108, -100, Z + 0.10 * np.abs(X)) * 0.95, np.array([0.030, 0.034, 0.036], F) * (1 + 0.1 * n2)[:, None], 0.72)      # black over the shoulders
    for z0 in (-104.0,):
        A.lay(yoke * np.exp(-((Z + 0.10 * np.abs(X) - z0) / 1.4) ** 2) * 0.6, (0.010, 0.030, 0.030), 0.8)
    zipp = yoke * front * (np.abs(X) < 7)
    A.lay(zipp * 1.0, (0.022, 0.024, 0.025), 0.7)
    A.h += zipp * (np.abs(X) < 3.2) * 0.8 * np.sin(Z * TAU / 3.0)
    for sx in (-1, 1):                                               # two pockets, a grey stripe that shone once
        d = np.abs((X - sx * 150) + 0.30 * (Z + 430)) - 3.2
        A.lay(yoke * front * sm(1.0, -1.0, d) * (np.abs(Z + 430) < 74), (0.012, 0.014, 0.015), 0.75)
    A.lay(yoke * (np.abs(Z + 292) < 11) * 0.85, np.array([0.270, 0.272, 0.266], F) * (1 + 0.1 * n2)[:, None], 0.60)
    sl = q("sleeve")
    A.lay(sl * (np.abs(l[:, 0] - 0.46) < 0.026) * 0.85, np.array([0.270, 0.272, 0.266], F), 0.60)
    A.lay(sl * sm(0.945, 0.955, l[:, 0]) * 0.95, (0.024, 0.026, 0.027), 0.78)
    A.lay(q("lining") * 1.0, (0.018, 0.022, 0.024), 0.85)
    wet = np.clip(sm(-330, -640, Z + 60 * n1 + 30 * n2) * b + sl * sm(0.35, 0.95, 0.5 - 0.5 * np.sin(l[:, 1]) + 0.3 * n2), 0, 1)
    A.lay(wet * 0.60, (0.006, 0.036, 0.037), 0.46)
    # clay that did not come out
    crease = (1 - np.abs(fbm(p * np.array([1, 1, 0.35], F), 64, 65, 4))) ** 10
    A.h += j * 2.2 * crease
    A.lay(j * crease * np.clip(0.3 + n3, 0, 1) * 0.35, (0.048, 0.165, 0.160), 0.7)
    A.lay(j * sm(0.20, 0.50, fbm(p, 42, 64, 6, 0.65) + 0.16 * sm(-300, -640, Z) * b + 0.10 * n1) * 0.50, np.array([0.082, 0.068, 0.050], F) * (1 + 0.2 * n3)[:, None], 0.84)
    A.lay(sm(0.60, 0.25, A.ao) * 0.55, (0.010, 0.013, 0.014), 0.88)
    A.r = np.clip(A.r, 0.42, 1)


# ------------------------------------------------------------------ the loop that is thrown, and the pulley
def rounded(m, o, part, P, r, dens=1.0, n=10, closed=True):
    m.tube(part, P, r, n, caps=not closed, obj=o, dens=dens)


def krab(m, o, M, at, dens=1.0, gate=True):
    """A karabiner of dull alloy, 108 by 62, its long axis along z, its middle at the origin before it is turned."""
    q = np.array([[20, 50], [2, 54], [-16, 49], [-25, 34], [-26, 0], [-26, -34], [-17, -49], [2, -54], [21, -48], [29, -33]], float)
    c = spline(q, 60)
    P = np.stack([c[:, 0], 0 * c[:, 0], c[:, 1]], 1)
    m.tube("alloy", P @ M.T + at, 5.2 + 0.7 * np.sin(np.linspace(0, math.pi, 60)), 12, obj=o, dens=dens)
    m.tube("alloy", np.array([[20, 0, 50], [23, 0, 42], [28, 0, -26], [29, 0, -33]], float) @ M.T + at, [5.0, 4.2, 4.2, 5.0], 12, obj=o, dens=dens)
    if gate:                                                         # its sleeve
        m.tube("sleevering", np.array([[24.4, 0, 20], [24.6, 0, 19], [27, 0, -13], [27.2, 0, -14]], float) @ M.T + at, [6.0, 7.0, 7.0, 6.0], 14, obj=o, dens=dens)


def loop(m, o="SM_River27_Loop"):
    """The end of the rope for the throw: a big loop tied with a figure of eight, a krab in it, and a stuff bag with a few stones for its weight. Its origin is the knot; the rope leaves it along +x, the bag
    hangs at -z."""
    R_ = 5.0
    e8 = np.array([[150, 0, 0], [70, 0, 2], [34, 7, 12], [6, 9, 18], [-20, 2, 10], [-26, -8, -4], [-10, -11, -15], [14, -4, -16], [28, 7, -4], [16, 11, 10], [-8, 6, 17], [-36, 0, 6], [-92, 0, 26], [-170, 4, 40], [-250, 6, 6], [-262, 4, -60],
                   [-214, 0, -104], [-130, -4, -78], [-60, -2, -22], [-28, 4, -2], [-4, 14, 4], [18, 13, -6], [22, 0, -20], [0, -13, -22], [-22, -14, -6], [-14, -4, 14], [10, 2, 22], [34, -6, 14], [58, -12, 4], [84, -14, -8]], float)
    rounded(m, o, "rope", spline(e8, 260), R_, 1.0, 10, False)
    krab(m, o, rot((0, 1, 0), 24) @ rot((0, 0, 1), 62), V3(-206, 0, -146))
    z0 = -205.0                                                      # the bag: tough cloth, drawn shut with a cord
    a, v = np.linspace(0, TAU, 57), np.linspace(0, 1, 34)
    A_, T = np.meshgrid(a, v, indexing="ij")
    prof = np.interp(T, [0, 0.05, 0.16, 0.45, 0.72, 0.84, 0.90, 1.0], [14, 38, 54, 59, 47, 20, 16, 27])
    Q = np.stack([prof * np.cos(A_), prof * np.sin(A_), 170 * T], -1).reshape(-1, 3)
    c = cells(Q, 52.0, 71)
    lump = (13 * sm(0.75, 0.1, c[0]).reshape(T.shape) - 5) * np.sin(np.clip(T / 0.8, 0, 1) * math.pi) ** 0.6 + 2.6 * np.sin(A_ * 9 + 3 * T) * sm(0.55, 0.85, T)
    P = np.stack([(prof + lump) * np.cos(A_) - 206, (prof + lump) * np.sin(A_), z0 - 170 * (1 - T) + 12 * np.sin(A_ * 2) * (T > 0.93) * (T - 0.93) * 10], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[4], axis=0), axis=1))])
    m.grid("sack", P, np.stack([A_ * 48, np.broadcast_to(s[None], T.shape)], -1), np.stack([A_, T, 0 * T], -1), obj=o, dens=1.0, smooth=70)
    q = np.linspace(0, 2 * TAU, 50)
    m.tube("cord", np.stack([-206 + 19 * np.cos(q), 19 * np.sin(q), z0 - 170 * 0.12 + 2.4 * q / TAU], 1), 1.7, 7, obj=o, dens=1.0)
    m.tube("cord", spline(np.array([[-187, 0, z0 - 16], [-184, 6, z0 + 6], [-200, 5, z0 + 22], [-216, 0, z0 + 6], [-222, -4, z0 - 16]], float), 24), 1.7, 7, obj=o, dens=1.0)
    m.tube("cord", spline(np.array([[-222, -6, z0 - 17], [-238, -14, z0 - 36], [-240, -18, z0 - 74], [-234, -20, z0 - 112]], float), 20), 1.7, 7, obj=o, dens=1.0)


def pulley(m, o="SM_River27_Pulley"):
    """A pulley with fixed cheeks that rolls on a rope along x, whose middle is the origin; a krab below it, two slings of tape in the krab, 600 long, that hang down."""
    k = dict(obj=o)
    m.lathe("wheel", [(5, -8), (20, -8), (21, -7), (16.6, -3), (15.6, 0), (16.6, 3), (21, 7), (20, 8), (5, 8)], 40, rot((1, 0, 0), 90), (0, 0, 21), dens=1.2, smooth=40, **k)
    f = lambda X, Y: np.minimum(np.hypot(X, Y - 21) - 25.5, (lambda t: np.hypot(X, Y + 38 - 40 * t) - 18.0)(np.clip((Y + 38) / 40, 0, 1)))                                                       # noqa: E731
    out = G.contour(f, (-32, -62), (32, 52), 0.25, 2.2)
    hole = G.contour(lambda X, Y: np.hypot(X, Y + 40) - 9.5, (-12, -54), (12, -26), 0.12, 1.5)[::-1]
    for sy in (-1, 1):
        def cheek(q, h, sy=sy):
            z = q[:, 1]
            return np.column_stack([q[:, 0], sy * (11.6 - 6.6 * sm(-4, -28, z)) + h, z])
        m.slab("alloy", out, [hole], 3.0, 0.7, cheek, step=3.4, dens=1.0, smooth=40, **k)
        m.lathe("steel", [(8, 0), (8, 2.6), (6.4, 4.0), (0.01, 4.4)], 20, rot((1, 0, 0), 90 * -sy), (0, sy * 13.0, 21), dens=1.3, **k)
    krab(m, o, rot((0, 0, 1), 90), V3(0, 0, -92))
    r = rng(9)
    for i, sx in enumerate((-1, 1)):                                 # sewn slings, doubled, twisted a little, one end of each through the krab
        long = 600 + 26 * i
        t = np.linspace(0, 1, 46)
        for side in (-1, 1):
            x = sx * (6 + 30 * np.sin(t * math.pi * 0.62) + 5 * np.sin(t * 7 + i)) + side * (3 + 9 * np.sin(math.pi * t) ** 0.8)
            y = side * 5.0 * np.sin(math.pi * np.clip(t * 1.02, 0, 1)) ** 0.5 + 4 * np.sin(t * 5 + 2 * i) + sx * 4
            z = -141 - long * t + r.uniform(-1, 1)
            turn = 0.7 * np.sin(t * 3.4 + i * 1.8) + i * 0.8
            strap(m, o, "sling%d" % i, np.stack([x, y, z], 1), np.stack([np.sin(turn), np.cos(turn), 0 * t], 1), 15.0, 2.2, 1.0)
        for z0, up in ((-141.0, 1), (-141.0 - long, -1)):            # its bends, above and below
            q = np.linspace(0, math.pi, 13)
            xe = sx * (6 + (30 * math.sin(math.pi * 0.62) + 5 * math.sin(7 + i) if up < 0 else 5 * math.sin(i)))
            tn = (0.7 * math.sin(3.4 + i * 1.8) if up < 0 else 0.7 * math.sin(i * 1.8)) + i * 0.8
            ye = 4 * math.sin((5 if up < 0 else 0) + 2 * i) + sx * 4
            strap(m, o, "sling%d" % i, np.stack([xe + 3.2 * np.cos(q), np.full(13, ye), z0 + up * 5 * np.sin(q)], 1), V3(math.sin(tn), math.cos(tn), 0), 15.0, 2.2, 1.0)


def paint_rope(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 70, 81, 4), fbm(p, 14, 82, 5), fbm(p, 2.4, 83, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    r_ = q("rope")
    tw, along = l[:, 1], l[:, 0]
    br = np.sin(along * TAU / 4.2 + tw * 5) * np.sin(along * TAU / 4.2 - tw * 5)
    A.lay(r_ * 1.0, np.array([0.300, 0.285, 0.245], F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.16 * br)[:, None], 0.88)
    A.lay(r_ * (np.abs(np.mod(along / 34 + tw / TAU, 1) - 0.5) < 0.06) * (br > -0.4) * 0.9, (0.030, 0.090, 0.170), 0.88)
    A.lay(r_ * np.clip(0.35 + 0.6 * n2 + 0.4 * n1, 0, 1) * 0.55, (0.130, 0.106, 0.076), 0.9)
    A.h += r_ * 0.35 * br
    sc = A.lines(5, 500, (3, 26), 1.0, 0.3)
    al = q("alloy", "wheel")
    A.lay(al * 1.0, np.array([0.200, 0.202, 0.205], F) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.48, 0.45)
    A.lay(al * sc * 0.6, (0.330, 0.330, 0.325), 0.42, 0.5)
    A.lay(q("steel") * 1.0, np.array([0.230, 0.226, 0.215], F), 0.46, 0.45)
    A.lay(q("sleevering") * 1.0, np.array([0.150, 0.030, 0.018], F) * (1 + 0.1 * n2)[:, None], 0.55, 0.2)
    A.lay(q("sleevering") * np.maximum(sc, sm(0.2, 0.5, n2)) * 0.6, (0.250, 0.245, 0.235), 0.5, 0.4)
    s = q("sack")
    A.lay(s * 1.0, np.array([0.062, 0.070, 0.052], F) * (1 + 0.10 * n1 + 0.08 * n2)[:, None], 0.82)
    A.h += s * (0.5 * np.sin(l[:, 0] * 48 * TAU / 2.2) * np.sin(p[:, 2] * TAU / 2.2) * 0.3 + 0.8 * n2)
    A.lay(s * sm(0.10, 0.5, n1 + 0.5 * n2 + 0.3 * sm(0.4, 0.0, l[:, 1])) * 0.6, SAND * 0.55, 0.92)
    A.lay(q("cord") * 1.0, np.array([0.260, 0.240, 0.190], F) * (1 + 0.2 * np.sin(l[:, 0] * 2 + l[:, 1] * 2))[:, None], 0.88)
    for i, col in enumerate(((0.200, 0.030, 0.020), (0.040, 0.065, 0.130))):
        w = q("sling%d" % i)
        A.lay(w * 1.0, np.array(col, F) * (1 + 0.12 * n3)[:, None], 0.84)
        A.lay(w * (np.abs(np.abs(l[:, 1]) - 5.2) < 0.9) * 0.8, (0.330, 0.320, 0.290), 0.84)
        A.h += w * 0.25 * np.sin(l[:, 0] * TAU / 2.4) * np.sin(l[:, 1] * TAU / 2.8)
        A.lay(w * np.clip(0.25 + 0.6 * n2 + 0.3 * n1, 0, 1) * 0.5, (0.110, 0.088, 0.060), 0.9)
    A.lay(sm(0.65, 0.25, A.ao) * 0.6, (0.030, 0.025, 0.018), 0.9, 0.0)
    A.r = np.clip(A.r, 0.38, 1)


SLOTS = {"glow": "Glow"}
GROUPS = {"Sheet": (ground_sheet, paint_sheet, 2048, 2048, 120.0, 1200), "Camp": (lambda m: (stove(m), lantern(m)), paint_camp, 2048, 2048, 30.0, 420), "Wash": (washing, paint_wash, 2048, 2048, 90.0, 1100),
          "Rope": (lambda m: (loop(m), pulley(m)), paint_rope, 1024, 1024, 30.0, 420)}
