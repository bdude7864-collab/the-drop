"""THE DROP - mission 4.1: what lies on the floor of the crypt besides the cylinders: Lime, Reel, Lamps, Mask, Tin, the brown Sheet under them, and the Set that somebody has built himself.
td_supplies41_gear.py runs it. Millimetres; Unreal's +y is -y here. The origin of each lies on the floor under its middle; what is long lies along x, its handle or its glass at +x."""
import math

import numpy as np

from td_below22_kit import F, V3, fbm, rot, sm, spline, strap, unit
from td_pool28_notes import pencil
from td_supplies41_gas import snap
from td_under24_paper import read

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Supplies41_"
CLAY = np.array([0.165, 0.135, 0.096], F)
CHALK = np.array([0.420, 0.405, 0.365], F)
AXIS = {"+y": rot((1, 0, 0), -90), "-y": rot((1, 0, 0), 90), "+x": rot((0, 1, 0), 90), "-x": rot((0, 1, 0), -90)}


def ring(hx, hy, r, sides=8):
    """A rectangle with round corners, against the clock, closed."""
    out = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        a = np.radians(np.linspace(a0, a0 + 90, 8))
        out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
    q = []
    for i in range(4):
        a, b = out[i], out[(i + 1) % 4]
        q += [a, a[-1] + (b[0] - a[-1]) * (np.arange(1, sides) / sides)[:, None]]
    q = np.concatenate(q)
    return np.concatenate([q, q[:1]])


def stack(m, o, part, rows, dens=1.0, lids=("lo", "hi"), bend=None, smooth=45, sides=8):
    """A skin over round-cornered rectangles, one above the other: height, half sizes, corner."""
    P = np.stack([np.column_stack([ring(hx, hy, r, sides), np.full(4 * 8 + 4 * (sides - 1) + 1, z)]) for z, hx, hy, r in rows])
    if bend is not None:
        P = bend(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[len(P) // 2], axis=0), axis=1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    U = np.broadcast_to(s[None], P.shape[:2])
    m.grid(part, P, np.stack([U, np.broadcast_to(t[:, None], P.shape[:2])], -1), np.stack([U, P[..., 2], 0 * U], -1), flip=True, obj=o, dens=dens, smooth=smooth)
    for e, name, up in ((0, "lo", False), (-1, "hi", True)):
        if name in lids:
            q = np.linspace(1, 0, 8)[:, None, None]
            c = P[e][:-1].mean(0)
            D = c + (P[e][None] - c) * q
            m.grid(part, D, np.stack([D[..., 0] * (1 if up else -1), D[..., 1]], -1), D, flip=up, obj=o, dens=dens * (1 if up else 0.4), smooth=smooth)


# ------------------------------------------------------------------ the tub of lime
def lime(m):
    o = N_ + "Lime"
    soft = lambda P: P + np.stack([2.2 * np.sin(P[..., 2] / 226 * PI) * np.sign(P[..., 0]) * (np.abs(P[..., 0]) > 60), 2.2 * np.sin(P[..., 2] / 226 * PI) * np.sign(P[..., 1]) * (np.abs(P[..., 1]) > 60), 0 * P[..., 0]], -1)      # noqa: E731
    rows = [(0, 82, 82, 24), (2.5, 88, 88, 27), (9, 91, 91, 29)] + [(z, 91.5 + 1.4 * z / 215, 91.5 + 1.4 * z / 215, 30) for z in (22, 60, 100, 140, 180, 206)] + [(214, 92, 92, 31), (222, 87, 87, 34), (227, 80, 80, 40)]
    stack(m, o, "tub", rows, 1.2, bend=soft)
    m.lathe("tub", [(72, 222), (72, 236)], 48, obj=o, dens=0.6)
    a = np.linspace(0, TAU, 241)
    prof = [(76, 229.5), (77.5, 231), (77.5, 262), (75.5, 266), (72, 268), (66, 268.2), (64, 266.4), (0.01, 266)]
    R_ = np.stack([np.stack([(r + (0.9 * (np.cos(60 * a) > 0) if 77 < r else 0)) * np.cos(a), (r + (0.9 * (np.cos(60 * a) > 0) if 77 < r else 0)) * np.sin(a), 0 * a + z], 1) for r, z in prof])
    R_[:, -1] = R_[:, 0]
    w = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))])
    m.grid("lid", R_, np.stack([np.broadcast_to(a[None] * 60, R_.shape[:2]), np.broadcast_to(w[:, None], R_.shape[:2])], -1), R_, flip=True, obj=o, dens=1.2, smooth=40)
    q = spline(np.array([[0, -95, 205], [30, -97, 190], [78, -92, 158], [103, -60, 137], [108, 0, 130], [103, 60, 137], [78, 92, 158], [30, 97, 190], [0, 95, 205]], float), 60)
    m.tube("wire", q, 1.9, 8, obj=o, dens=1.4)                       # its bail has fallen forward
    m.tube("grip", q[22:39], [6, 7] + [7.4] * 13 + [7, 6], 12, obj=o, dens=1.4)
    for s in (-1, 1):
        m.lathe("tub", [(0.01, 7), (8, 6), (9, 0)][::-1], 18, AXIS["+y" if s > 0 else "-y"], V3(0, s * 92, 205), obj=o, dens=1.4)
    y, z = np.meshgrid(np.linspace(-62, 62, 17), np.linspace(-36, 36, 9), indexing="ij")
    x = 93.6 + 2.2 * np.sin((82 + z) / 226 * PI) + 5 * sm(40, 62, y) * sm(12, 36, z)
    m.grid("label", np.stack([x, y, 82 + z + 0.03 * y], -1), np.stack([y, z], -1), np.stack([y, z, 0 * y], -1), flip=False, obj=o, dens=2.0, smooth=70)


# ------------------------------------------------------------------ the reel
def reel(m):
    o, k = N_ + "Reel", dict(obj=N_ + "Reel")
    circ = lambda r, n, c=(0, 0), cw=False: np.array(c) + r * np.stack([np.cos(np.linspace(0, TAU, n + 1)[:-1] * (-1 if cw else 1)), np.sin(np.linspace(0, TAU, n + 1)[:-1] * (-1 if cw else 1))], 1)      # noqa: E731
    shift = np.array([-46.0, 0])
    holes = [circ(12.5, 22, (47 * math.cos(a), 47 * math.sin(a)), True) for a in np.linspace(0, TAU, 7)[:-1] + 0.3]
    for z in (10.0, 53.0):
        m.slab("spool", circ(80, 80), holes, 3.4, 1.0, lambda p, h, z=z: np.column_stack([p + shift, z + h + 0.6 * np.sin(np.arctan2(p[:, 1], p[:, 0]) * 2) * np.hypot(p[:, 0], p[:, 1]) / 80]), step=9, dens=1.6, dens_back=0.7, **k)
    r = rng(12)
    z = np.linspace(12, 51, 27)
    m.lathe("line", np.stack([66 + 1.8 * np.sin(z / 5) + r.normal(0, 0.7, 27), z], 1), 64, at=V3(*shift, 0), dens=1.8, smooth=70, **k)
    plate = np.array([(-22, -13), (-12, -20), (16, -20), (74, -46), (112, -60), (126, -60), (132, -54), (132, 54), (126, 60), (112, 60), (74, 46), (16, 20), (-12, 20), (-22, 13)], float)
    fine = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 9)))[:-1, None] for a, b in zip(plate, np.roll(plate, -1, 0))])
    gap = np.array([(112, -40), (76, -26), (40, -10), (40, 10), (76, 26), (112, 40)], float)
    gapf = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 9)))[:-1, None] for a, b in zip(gap, np.roll(gap, -1, 0))])
    if np.sum(gapf[:, 0] * np.roll(gapf[:, 1], -1) - np.roll(gapf[:, 0], -1) * gapf[:, 1]) > 0:
        gapf = gapf[::-1]
    for zz in (4.0, 60.0):
        m.slab("frame", fine, [gapf], 4.0, 1.0, lambda p, h, zz=zz: np.column_stack([p + shift, zz + h]), step=9, dens=1.6, dens_back=0.6, **k)
    c = V3(*shift, 0)
    m.lathe("steel", [(0.01, 1.4), (9, 1.4), (9, 64)], 20, at=c, dens=0.8, **k)
    m.lathe("steel", [(13, 61.8), (13, 63.4), (10, 63.6), (10, 70), (8, 71.4), (0.01, 71.6)], 6, at=c, dens=1.6, smooth=25, **k)
    for s in (-1, 1):
        m.lathe("steel", [(0.01, 1), (8, 1), (8, 63), (6.5, 64.5), (0.01, 65)], 18, at=c + V3(120, 52 * s, 0), dens=1.2, smooth=35, **k)
    q = spline(np.array([[120, -52, 32], [146, -52, 32], [160, -46, 32], [166, -30, 32], [166.5, 0, 32], [166, 30, 32], [160, 46, 32], [146, 52, 32], [120, 52, 32]], float), 70) + c
    m.tube("frame", q, 6.4, 14, dens=1.4, **k)
    m.tube("grip", q[21:49], np.concatenate([[9], np.full(26, 11.6) + 0.5 * np.sin(np.arange(26) * 1.9), [9]]), 18, dens=1.6, **k)
    kn = c + V3(-52, 34, 0)
    m.lathe("steel", [(3.4, 53), (3.4, 60)], 12, at=kn, dens=1.0, **k)
    m.lathe("knob", [(0.01, 59), (9, 59), (11.5, 62), (12.5, 72), (12, 82), (9, 86), (0.01, 87)], 26, at=kn, dens=1.6, smooth=45, **k)
    # the line's end, clipped to the frame; tags that stick out between the turns
    e = spline(np.array([c + V3(56, -36, 34), c + V3(76, -58, 33), c + V3(98, -76, 20), c + V3(124, -80, 7), c + V3(146, -72, 4), c + V3(158, -62, 6)], float), 40)
    m.tube("cord", e, 1.6, 7, dens=1.8, **k)
    d = unit(V3(-0.90, 0.30, 0.05))
    zv = unit(np.cross(np.cross(d, V3(0, 0, 1)), d))
    S_ = np.stack([d, np.cross(zv, d), zv], 1)
    snap(m, o, lambda P: (np.asarray(P, float) * 0.72) @ (S_ @ rot((1, 0, 0), 84)).T + c + V3(166, -59, 9))
    for i in range(7):
        a = i * 0.93 + 0.5
        if i == 2:
            a = 2.9
        u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 3), indexing="ij")
        lg = r.uniform(20, 27)
        n = V3(math.cos(a), math.sin(a), 0)
        t = V3(-n[1], n[0], 0)
        z0 = r.uniform(20, 42)
        P = c + n * (66 + lg * u)[..., None] + t * (5 * np.sin(2.6 * u + i) * r.choice([-1, 1]))[..., None] + V3(0, 0, 1) * (z0 + 6.5 * v - 5 * u ** 2)[..., None]
        for sg in (1, -1):
            m.grid("tag", P + t * 0.35 * sg, np.stack([u * lg, v * 6.5], -1), np.stack([u * lg, v * 6.5, 0 * u + i], -1), flip=sg > 0, dens=1.8, smooth=60, **k)


# ------------------------------------------------------------------ two hand lamps
def lamps(m):
    o = N_ + "Lamps"
    for s, x0, turn in ((1, 0.0, 10), (-1, -7.0, 200)):
        at = V3(x0, s * 23.4, 24.4)
        k = dict(obj=o, dens=1.7)
        M = AXIS["+x"] @ rot((0, 0, 1), turn)
        m.lathe("lamp", [(0.01, -120), (13, -120), (16, -117), (16.5, -100), (15.2, -98.5), (15.2, -97), (17, -96), (17, -88)], 40, M, at, smooth=32, **k)
        m.lathe("knurl", [(17, -88), (17, 26)], 40, M, at, smooth=32, **k)
        m.lathe("lamp", [(17, 26), (17, 34), (15.6, 35), (15.6, 38), (17.5, 39.5), (20, 46), (23.6, 56), (23.8, 74), (22.4, 75), (22.4, 78), (23.8, 79), (23.8, 86), (22.4, 87), (22.4, 90), (24, 91), (24, 112), (22.8, 114), (21, 114), (20.6, 110.5)], 48, M, at, smooth=32, cuts=(9,), **k)
        m.lathe("glass", [(20.8, 110.6), (12, 111.0), (0.01, 111.0)], 32, M, at, obj=o, dens=1.4)
        m.box("button", at + V3(48, 0, 19.5), (17, 11, 7), 3.0, seg=2, **k)
    y = np.linspace(0, TAU, 73)
    for x, wd, r in ((-58, 13.0, 17.2), (8, 15.0, 17.2)):
        P = np.stack([0 * y + x, np.where(np.abs(np.cos(y)) > 1e-9, np.sign(np.cos(y)) * 23.4, 0) + (r + 1.6) * np.cos(y), 24.4 + (r + 1.6) * np.sin(y)], 1)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        q = np.linspace(0, s[-1], 90)
        P = np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1)
        strap(m, o, "rubber", P, (1, 0, 0), wd, 3.0, 1.6)


# ------------------------------------------------------------------ the mask
def mask(m):
    o, k = N_ + "Mask", dict(obj=N_ + "Mask")
    half = np.array([(0, 21), (18, 29), (42, 36), (66, 34), (80, 22), (84, 3), (76, -17), (58, -31), (38, -33), (24, -22), (15, -5), (0, 2)], float)
    rim = spline(np.concatenate([half, (half * [-1, 1])[::-1][1:]]), 121)[:-1][::-1]                                                     # u across, v up, against the clock
    lens = spline(np.array([(9, 17), (22, 22), (43, 28), (62, 26.5), (73, 17), (76, 3), (69, -12), (55, -24), (41, -25.5), (30, -18), (19, 0), (9, 11), (9, 17)], float), 56)[:-1]
    area = lambda P: 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])                                       # noqa: E731
    lens = lens if area(lens) < 0 else lens[::-1]
    left = (lens * [-1, 1])[::-1]
    rim = rim if area(rim) > 0 else rim[::-1]
    lean = rot((0, 1, 0), 9)
    curve = lambda u: -9.0 * (np.abs(u) / 84) ** 2                   # noqa: E731  the frame follows a face
    put = lambda u, v, h: (np.stack([-np.asarray(v, float), np.asarray(u, float), h + curve(u)], -1) + V3(0, 0, -38)) @ lean.T + V3(6, 0, 40)      # noqa: E731  nose towards +x
    m.slab("frame", rim, [lens, left], 11.0, 2.6, lambda p, h: put(p[:, 0], p[:, 1], 41 + h), step=7, dens=2.0, dens_back=0.5, **k)
    for L_ in (lens[::-1], left[::-1]):
        c = L_.mean(0)
        m.slab("glass", c + (L_ - c) * 1.05, [], 3.0, 0.4, lambda p, h: put(p[:, 0], p[:, 1], 40.5 + h), step=8, dens=1.8, dens_back=0.2, **k)
    n = np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    n = unit(np.stack([n[:, 1], -n[:, 0]], 1))
    ring_ = np.concatenate([rim, rim[:1]])
    n = np.concatenate([n, n[:1]])
    nose = np.exp(-(ring_[:, 0] / 20) ** 2) * (ring_[:, 1] < 10)
    wide = [(37, -2.5), (32, -4.5), (24, -4.0), (15, 0.5), (8, 6.5), (3.5, 10.5), (1.2, 11.0), (0.9, 6.0), (2.5, -3.0)]
    P = np.stack([put(ring_[:, 0] + n[:, 0] * w * (1 - 0.6 * nose), ring_[:, 1] + n[:, 1] * w * (1 - 0.6 * nose) - nose * 30 * sm(37, 22, h), h + 0 * nose) for h, w in wide])
    P[..., 2] = np.maximum(P[..., 2], 0.6 + 0.02 * np.arange(len(wide))[:, None])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring_, axis=0), axis=1))])
    t = np.array([0, 5, 13, 23, 32, 38, 41, 46, 55.0])
    m.grid("skirt", P, np.stack([np.broadcast_to(s[None], P.shape[:2]), -np.broadcast_to(t[:, None], P.shape[:2])], -1), None, flip=False, dens=1.5, smooth=60, **k)
    a, b = np.meshgrid(np.linspace(0, TAU, 25), np.linspace(0, PI, 13), indexing="ij")                                                   # where the nose goes
    N = np.stack([(16.5 - 5.0 * np.sin(a) * np.sin(b)) * np.sin(b) * np.cos(a), -15 + 29 * np.sin(b) * np.sin(a), 25 + 19.5 * np.cos(b) - 3.0 * np.exp(-(np.sin(b) * np.cos(a) / 0.22) ** 2) * (np.sin(a) < 0) * np.sin(b)], -1)
    m.grid("skirt", put(N[..., 0], N[..., 1], N[..., 2]), np.stack([a * 16, b * 18], -1), None, flip=False, dens=1.5, smooth=70, **k)
    for sg in (-1, 1):                                               # buckles
        e = put(np.array(86.0 * sg), np.array(4.0), np.array(37.0))
        m.box("frame", e + V3(0, 2 * sg, -3), (30, 14, 9), 3.0, seg=2, dens=1.8, **k)
        m.box("frame", e + V3(0, 9 * sg, -8), (26, 6, 17), 2.2, seg=2, dens=1.8, **k)
    w = np.linspace(0, 1, 80)
    loop = spline(np.array([[2, -97, 24], [-12, -112, 23], [-48, -118, 22], [-92, -92, 17], [-116, -44, 8], [-121, 0, 4], [-113, 48, 9], [-88, 92, 19], [-46, 114, 23], [-12, 110, 24], [2, 97, 24]], float), 80)
    flat = np.exp(-((w - 0.5) / 0.17) ** 2)
    c = V3(-30, 0, 0)
    rad = unit((loop - c) * [1, 1, 0])
    side = V3(0, 0, 1) * (1 - flat)[:, None] + rad * (flat * 1.0)[:, None]
    width = 22 + 26 * np.exp(-((w - 0.5) / 0.27) ** 4)
    loop[:, 2] = np.maximum(loop[:, 2], width / 2 * np.abs(unit(side)[:, 2]) + 2.2)
    strap(m, o, "strap", loop, side, width, 3.6, 1.6)


# ------------------------------------------------------------------ the tin
def tin(m):
    o, k = N_ + "Tin", dict(obj=N_ + "Tin", dens=1.35)
    dent = lambda P: P + np.stack([0 * P[..., 0], 0 * P[..., 0], -3.2 * np.exp(-(((P[..., 0] - 45) / 26) ** 2 + ((P[..., 1] + 62) / 20) ** 2)) * (P[..., 2] > 70)], -1) - (P * [1, 1, 0]) * (0.030 * np.exp(-((np.arctan2(P[..., 1], P[..., 0]) - 0.6) / 0.10) ** 2 - ((P[..., 2] - 30) / 16) ** 2))[..., None]      # noqa: E731
    n0 = len(m.isl)
    m.lathe("tin", [(0.01, 2.2), (108, 2.0), (112, 0.2), (117, 0.3), (118.6, 2.4), (118.6, 30), (118.6, 58)], 90, smooth=35, cuts=(4,), **k)
    m.lathe("tinlid", [(119.0, 54.6), (121.2, 54.0), (121.4, 56), (121.0, 57.5), (121.2, 74), (119.5, 78.2), (115, 79.8), (110, 79.6), (107, 78.4), (60, 79.2), (0.01, 79.6)], 90, smooth=35, cuts=(7,), **k)
    for i in m.isl[n0:]:
        i["P"] = dent(i["P"])
    y, x = np.meshgrid(np.linspace(-117, 117, 40), np.linspace(-24, 24, 9), indexing="ij")
    z = 79.9 + 0.8 * np.sin(y / 30) ** 2 * 0.4 + 1.2 * sm(104, 112, np.abs(y)) - 5 * sm(114, 118, np.abs(y))
    a = math.radians(3)
    P = np.stack([-x * math.cos(a) - y * math.sin(a) + 4, y * math.cos(a) - x * math.sin(a), z], -1)
    m.grid("tape", dent(P), np.stack([y, x], -1), np.stack([y, x, 0 * y], -1), flip=False, obj=o, dens=2.2, smooth=60)


def kit(m):
    lime(m)
    reel(m)
    lamps(m)
    mask(m)
    tin(m)


def fit(text, wide, high, seed, bold, px=10, size=(50, 235)):
    """A line of felt pen, as wide as it may be but no taller than this."""
    im = np.zeros((int(size[0] * px), int(size[1] * px)), F)
    w = pencil(np.zeros((900, 9000), F), 2, text, 2, 300, high, seed, 1.0, 1.0, gap=0.12, fours=0.0) - 2
    s = high * min(1.0, wide / w)
    return im, s, w * s / high, bold


def paint_kit(A):
    A.ao = A.rays(40, 40.0, bias=0.9)
    p, l, q, nn = A.p, A.l, A.on, A.n
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 100, 1, 4), fbm(p, 20, 2, 5), fbm(p, 1.9, 3, 4)
    s1, s2, s3 = A.lines(5, 900, (4, 70), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(6, 260, (4, 30), 2.0, 0.5), A.lines(7, 900, (2, 12), 1.0, 0.8)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    A.lay(np.ones(A.k), (0.03, 0.03, 0.031), 0.65)
    # ---- lime
    t = q("tub", "lid", "grip") & A.of(N_ + "Lime")
    A.lay(t * 1.0, np.array([0.500, 0.488, 0.440], F) * (1 + 0.03 * n1 + 0.02 * n2)[:, None], 0.52 + 0.04 * n2)
    A.lay(t * sm(-0.05, 0.45, n1 + 0.4 * n2) * 0.35, (0.440, 0.405, 0.325), 0.56)                                                       # yellowed
    A.h += t * 0.02 * n3
    A.lay(t * s1 * 0.40, (0.330, 0.312, 0.270), 0.7)
    A.lay(t * s2 * 0.35, (0.210, 0.190, 0.155), 0.75)
    A.lay(t * edge * sm(-0.1, 0.3, n2 + 0.4 * n3) * 0.30, (0.285, 0.262, 0.220), 0.75)
    tub = A.of(N_ + "Lime")
    dust = tub * np.clip(sm(20, 85, -y + 22 * n1 + 10 * n2) * 0.9 + 0.75 * sm(0.3, 0.9, nn[:, 2]) + 0.8 * sm(0.75, 0.35, A.ao), 0, 1) * np.clip(0.62 + 0.6 * n2 + 0.5 * n3, 0, 1)
    A.lay(tub * sm(62, 0, z + 22 * n1 + 9 * n2) * 0.55, CLAY * 1.1, 0.9)
    A.lay(dust * 0.75, np.array([0.590, 0.580, 0.545], F) * (1 + 0.06 * n3)[:, None], 0.95)
    A.h += dust * 0.12 * (0.5 + n3)
    lb = q("label")
    A.lay(lb * 1.0, np.array([0.470, 0.430, 0.330], F) * (1 + 0.03 * n2)[:, None], 0.72)
    im, s, w_, b = fit("LIME", 100, 46, 21, 6.2, size=(72, 124))
    pencil(im, 10, "LIME", 62 - w_ / 2, 57, s, 21, b, 0.95, gap=0.12, fours=0.0)
    k = np.where(lb)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, l[k, 0] + 62, 36 - l[k, 1])
    A.lay(sm(0.12, 0.50, w) * np.clip(0.93 + 0.25 * n3, 0, 1), (0.016, 0.018, 0.030), 0.55)
    A.lay(lb * np.clip(sm(0.05, 0.5, n2 + 0.4 * n1) * 0.4 + sm(56, 62, np.abs(l[:, 0])) * 0.4, 0, 1), (0.310, 0.275, 0.210), 0.8)
    A.lay(q("wire") * 1.0, (0.260, 0.255, 0.240), 0.5, 0.8)
    A.lay(q("wire") * sm(0.0, 0.3, n2 + 0.5 * n3) * 0.8, (0.120, 0.056, 0.028), 0.85, 0.1)
    # ---- reel
    rl = A.of(N_ + "Reel")
    an = rl & q("spool", "frame")
    A.lay(an * 1.0, np.array([0.030, 0.031, 0.034], F) * (1 + 0.1 * n2)[:, None], 0.50 + 0.05 * n2, 0.35)                                # black anodised
    bare = an * np.clip(edge * sm(-0.20, 0.15, n2 + 0.4 * n3) + 0.75 * s2 + 0.6 * s1 * np.clip(0.4 + n1, 0, 1) + 0.6 * sm(0.30, 0.45, n2 + 0.3 * n3), 0, 1)
    A.lay(bare * 0.92, np.array([0.360, 0.362, 0.365], F) * (1 + 0.08 * n2)[:, None], 0.42, 0.92)
    ln = q("line")
    turn = np.sin(z * TAU / 3.1 + 0.9 * np.sin(3 * l[:, 0]) + 1.6 * n2)
    cross_ = np.sin((z + 9 * np.sin(l[:, 0] * 2.0 + 1)) * TAU / 3.1)
    pick = np.where(fbm(p, 34, 9, 3) > 0.02, turn, cross_)
    A.lay(ln * 1.0, np.array([0.455, 0.442, 0.395], F) * (0.80 + 0.22 * pick + 0.06 * n2)[:, None], 0.88)
    A.h += ln * (1.05 * np.abs(pick) ** 0.8 * np.sign(pick) + 0.12 * np.sin(l[:, 0] * 160))
    A.lay(ln * sm(0.0, 0.45, n1 + 0.5 * n2) * 0.45, (0.250, 0.215, 0.160), 0.9)
    cd = rl & q("cord")
    A.lay(cd * 1.0, np.array([0.455, 0.442, 0.395], F) * (1 + 0.15 * np.sin(l[:, 0] * TAU / 3.0 + 3 * l[:, 1]))[:, None], 0.88)
    tg = q("tag")
    A.lay(tg * 1.0, np.array([0.500, 0.485, 0.420], F) * (1 + 0.05 * n2)[:, None], 0.8)
    A.lay(tg * (np.mod(l[:, 2], 2) < 0.5) * 0.85, (0.420, 0.110, 0.020), 0.8)
    A.lay(tg * (np.abs(l[:, 0] - 13) < 1.4) * 0.8, (0.02, 0.02, 0.022), 0.7)
    gr = rl & q("grip")
    A.lay(gr * 1.0, np.array([0.026, 0.026, 0.027], F) * (1 + 0.1 * n2)[:, None], 0.8)
    wind = np.mod(l[:, 0] + 2.2 * l[:, 1], 14) / 14
    A.h += gr * 0.5 * sm(0.0, 0.07, wind)
    A.lay(gr * np.exp(-(wind / 0.05) ** 2) * 0.5, (0.090, 0.085, 0.075), 0.9)
    A.lay(q("knob") * 1.0, np.array([0.032, 0.032, 0.034], F) * (1 + 0.1 * n2)[:, None], 0.52)
    A.lay(q("knob") * np.maximum(s1, edge * 0.5) * 0.6, (0.110, 0.108, 0.102), 0.7)
    st = q("steel")
    A.lay(st * 1.0, np.array([0.340, 0.336, 0.325], F) * (1 + 0.08 * n2)[:, None], 0.42 + 0.08 * n2, 0.92)
    A.lay(st * sm(0.08, 0.45, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.6, (0.160, 0.120, 0.075), 0.7, 0.3)
    # ---- lamps
    lp = q("lamp", "knurl", "button")
    A.lay(lp * 1.0, np.array([0.020, 0.020, 0.022], F) * (1 + 0.1 * n2)[:, None], 0.50 + 0.05 * n2, 0.3)
    A.h += q("knurl") * 0.30 * np.maximum(np.sin(l[:, 0] * 44 + x * 1.5), np.sin(l[:, 0] * 44 - x * 1.5))
    bare = lp * np.clip(0.7 * s2 + 0.5 * s3, 0, 1)
    off_ = np.where(y > 0, x, x + 7.0)
    ring_ = lp * np.maximum.reduce([np.exp(-((off_ - e) / 1.0) ** 2) for e in (-119.0, -100.0, -96.0, 26.0, 34.0, 39.5, 56.0, 74.0, 79.0, 86.0, 91.0, 112.5)]) * sm(-0.35, 0.05, n2 + 0.5 * n3)
    ring_ = np.maximum(ring_, lp * sm(0.34, 0.46, n2 + 0.3 * n3 + 0.12 * (off_ > 56)))
    A.lay(np.maximum(bare, ring_) * 0.92, np.array([0.380, 0.375, 0.360], F) * (1 + 0.08 * n2)[:, None], 0.40, 0.92)
    A.lay(q("button") * 1.0, (0.036, 0.030, 0.026), 0.7, 0.0)
    gl = q("glass") & A.of(N_ + "Lamps")
    r = np.hypot(y - 23.4 * np.sign(y), z - 24.4)
    A.lay(gl * 1.0, np.array([0.170, 0.175, 0.180], F) * (0.55 + 0.45 * np.sin(r * 0.9) ** 2)[:, None], 0.16, 0.6)
    A.lay(gl * np.exp(-(r / 4.5) ** 2), (0.33, 0.29, 0.13), 0.2, 0.0)
    A.lay(gl * sm(0.0, 0.5, n2 + 0.6 * n3) * 0.35, (0.150, 0.140, 0.120), 0.6, 0.0)
    rb = A.of(N_ + "Lamps") & q("rubber")
    A.lay(rb * 1.0, np.array([0.024, 0.024, 0.025], F) * (1 + 0.1 * n2)[:, None], 0.82)
    # ---- mask
    mk = A.of(N_ + "Mask")
    A.lay((mk & q("frame")) * 1.0, np.array([0.022, 0.022, 0.024], F) * (1 + 0.1 * n2)[:, None], 0.50)
    A.lay((mk & q("frame")) * np.maximum(s1 * 0.8, edge * sm(0.0, 0.3, n2 + 0.4 * n3) * 0.5), (0.105, 0.103, 0.098), 0.68)
    A.lay(q("skirt") * 1.0, np.array([0.017, 0.017, 0.018], F) * (1 + 0.1 * n2)[:, None], 0.68)
    g = mk & q("glass")
    A.lay(g * 1.0, (0.014, 0.018, 0.018), 0.10)
    A.lay(g * np.clip(s1 + s3 * 0.8, 0, 1) * 0.55, (0.120, 0.125, 0.122), 0.45)
    A.lay(g * sm(0.02, 0.45, n2 + 0.4 * n1) * 0.40, (0.100, 0.096, 0.086), 0.62)
    A.lay(q("strap") * 1.0, np.array([0.024, 0.024, 0.026], F) * (1 + 0.12 * n3)[:, None], 0.94)
    A.h += q("strap") * (0.12 * np.sin(l[:, 0] * TAU / 1.7) * np.sin(l[:, 1] * TAU / 1.7) + 0.4 * n2)
    e = np.abs(l[:, 1])
    A.lay(q("strap") * np.clip(sm(8, 24, e) * (0.3 + n2 + 0.5 * n3), 0, 1) * 0.5, (0.090, 0.087, 0.080), 0.95)
    # ---- tin: a tartan that hands and cupboards have worn off
    tn = q("tin", "tinlid")
    top = q("tinlid") & (nn[:, 2] > 0.6)
    th = np.arctan2(y, x)
    u, v = np.where(top, x, th * 121), np.where(top, y, z)

    def bands(t):
        t = np.mod(t, 62)
        c = np.zeros((A.k, 3), F) + np.array([0.230, 0.022, 0.020], F)
        for a, b, col in ((8, 24, (0.018, 0.060, 0.030)), (31, 41, (0.014, 0.022, 0.070)), (15, 16.4, (0.400, 0.290, 0.050)), (50, 51.2, (0.440, 0.430, 0.390)), (54, 55.2, (0.440, 0.430, 0.390))):
            c = np.where(((t > a) & (t < b))[:, None], np.array(col, F), c)
        return c
    d = np.mod(u + v, 3.0) < 1.5
    tart = np.where(d[:, None], bands(u + 7), bands(v + 15)) * 0.65 + 0.35 * 0.5 * (bands(u + 7) + bands(v + 15))
    A.lay(tn * 1.0, tart * (1 + 0.06 * n1)[:, None], 0.52 + 0.04 * n2)
    A.lay(tn * np.clip(0.35 + n1, 0, 1) * 0.35, tart * 0.6 + 0.10, 0.62)
    R = np.hypot(x, y)
    rubbed = 0.42 * np.exp(-((R - 112) / 9) ** 2) * top + 0.34 * edge + 0.22 * np.exp(-((z - 30) / 26) ** 2) * ~top + 0.16 * top
    off = tn * sm(0.36, 0.46, rubbed + 0.75 * fbm(p, 42, 31, 5) + 0.22 * n2 + 0.14 * n3)
    A.lay(off, np.array([0.300, 0.296, 0.280], F) * (1 + 0.10 * n2)[:, None], 0.44 + 0.06 * n2, 0.85)
    A.lay(tn * np.maximum(s1 * 0.6, s2 * 0.75), (0.310, 0.305, 0.288), 0.46, 0.8)
    ru = tn * sm(0.10, 0.42, n2 + 0.5 * n3 + 0.35 * off + 0.45 * sm(8, 0, z) + 0.25 * sm(0.7, 0.35, A.ao) - 0.18)
    A.lay(ru * 0.8, np.array([0.135, 0.062, 0.030], F) * (1 + 0.3 * n3)[:, None], 0.86, 0.05)
    A.h += ru * 0.12 * n3
    tp = q("tape")
    A.lay(tp * 1.0, np.array([0.545, 0.532, 0.480], F) * (1 + 0.03 * n2)[:, None], 0.74)
    A.h += tp * 0.09 * np.sin(l[:, 0] * TAU / 0.95) * np.sin(l[:, 1] * TAU / 0.95)
    lines = []
    for text, base, seed in (("BLUE  WATCH.", 21.5, 31), ("TIN  BACK  PLEASE.", 42.0, 33)):
        im, s, w_, b = fit(text, 205, 14.5, seed, 2.5)
        pencil(im, 10, text, 117 - w_ / 2, base, s, seed, b, 0.95, gap=0.12, fours=0.0)
        lines.append(im)
    k = np.where(tp)[0]
    w = np.zeros(A.k, F)
    w[k] = read(np.maximum(*lines), 10, l[k, 0] + 117.5, 25 - l[k, 1])
    A.lay(sm(0.12, 0.50, w) * np.clip(0.93 + 0.25 * n3, 0, 1), (0.016, 0.016, 0.022), 0.55)
    A.lay(tp * np.clip(sm(0.0, 0.45, n2 + 0.4 * n1) * 0.35 + sm(20, 24, np.abs(l[:, 1])) * 0.4 + sm(100, 116, np.abs(l[:, 0])) * 0.3, 0, 1), (0.290, 0.265, 0.215), 0.82)
    # ---- what the crypt has laid on all of it
    every = 1 - 0.6 * q("glass") - 0.5 * tp
    A.lay(every * sm(0.70, 0.28, A.ao + 0.1 * n2) * 0.60, (0.045, 0.037, 0.028), 0.9, 0.0)
    A.lay(every * sm(0.4, 0.95, nn[:, 2]) * np.clip(0.30 + 0.9 * n2 + 0.5 * n3, 0, 1) * 0.28, CHALK * 0.62, 0.92, 0.0)
    A.lay(every * (rl | mk | A.of(N_ + "Lamps")) * sm(0.15, 0.5, n1 + 0.5 * n2) * 0.35, CLAY, 0.9, 0.0)
    A.r = np.clip(A.r, 0.10, 1)


# ------------------------------------------------------------------ the brown sheet
SX, SY = 1150.0, 850.0


def lie(u, v):
    """Where a point of the sheet comes to lie."""
    P = np.stack([u, v, 0 * u], -1).reshape(-1, 3)
    n = lambda c, s, o=3: fbm(P, c, s, o).reshape(u.shape)           # noqa: E731
    x, y = u + 10 * n(700, 3, 2) * (np.abs(v) / SY), v + 9 * n(600, 4, 2) * (np.abs(u) / SX)
    z = 2.0 + 2.6 * np.clip(n(260, 5) + 0.15, 0, 1) + 1.0 * np.clip(n(60, 6), 0, 1)
    for c, a, w in ((-575, 4.6, 7), (0, 6.0, 8), (575, 4.2, 7)):     # it has lain folded in a locker for years
        z = z + a * np.exp(-np.abs(u - c - 4 * np.sin(v / 210)) / w) * (0.65 + 0.35 * np.sin(v / 90 + c))
    for c, a, w in ((-290, 4.6, 7), (280, 5.2, 7)):
        z = z + a * np.exp(-np.abs(v - c - 4 * np.sin(u / 260)) / w) * (0.65 + 0.35 * np.sin(u / 110 + c))
    for ax, ay, bx, by, a, w, seed in ((-980, -520, -240, -760, 21, 24, 1), (-700, 180, 60, 470, 15, 20, 2), (300, -640, 1010, -210, 24, 26, 3), (520, 300, 930, 760, 17, 22, 4), (-1040, 430, -820, 800, 14, 18, 5)):      # folds that were pushed up when it was laid down
        d = np.array([bx - ax, by - ay], float)
        L = np.linalg.norm(d)
        d = d / L
        t = ((u - ax) * d[0] + (v - ay) * d[1]) / L
        s = -(u - ax) * d[1] + (v - ay) * d[0] - 26 * np.sin(PI * np.clip(t, 0, 1) * 1.3 + seed) - 9 * n(150, 10 + seed)
        end = sm(0.0, 0.22, t) * sm(1.0, 0.72, t)
        z = z + a * end * np.where(s > 0, np.exp(-(s / w) ** 2), np.exp(-(s / (0.45 * w)) ** 2))
        x, y = x - d[1] * -6 * end * np.exp(-(s / w) ** 2), y + d[0] * -6 * end * np.exp(-(s / w) ** 2)
    # one corner has been turned over
    c, s = math.cos(math.radians(38)), math.sin(math.radians(38))
    q = (u * c + v * s) - (SX * c + SY * s) + 190.0
    r = 7.5
    a = np.clip(q / r, 0, PI)
    out = np.where(q > 0, r * np.sin(a) - np.maximum(q - PI * r, 0), q)
    over = q > 0
    x, y = np.where(over, x + (out - q) * c, x), np.where(over, y + (out - q) * s, y)
    z = np.where(over, 2.0 + r * (1 - np.cos(a)) + 0.35 * np.clip(z - 2, 0, 8) + 6 * np.clip((q - 60) / 130, 0, 1) ** 2, z)
    return np.stack([x, y, z], -1)


def sheet(m):
    k = dict(obj=N_ + "Sheet")
    g = lambda S, n: np.unique(np.concatenate([np.linspace(-S, S, n), [-S + 38, S - 38]]))                                               # noqa: E731
    u, v = np.meshgrid(g(SX, 185), g(SY, 137), indexing="ij")
    P = lie(u, v)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    e = np.minimum(SX - np.abs(u), SY - np.abs(v))
    uv, L = np.stack([u, v], -1), np.stack([u, v, e], -1)
    m.grid("canvas", P + N * 0.9, uv, L, flip=False, dens=1.0, smooth=70, **k)
    m.grid("under", np.where((P + N * -0.9)[..., 2:] < 0.2, (P + N * -0.9) * [1, 1, 0] + V3(0, 0, 0.2), P + N * -0.9), uv * [-1, 1], L, flip=True, dens=0.16, smooth=70, **k)
    for x, y in [(sx * (SX - 24), y) for sx in (-1, 1) for y in np.linspace(-SY + 24, SY - 24, 7)] + [(x, sy * (SY - 24)) for sy in (-1, 1) for x in np.linspace(-SX + 24, SX - 24, 9)[1:-1]]:
        c = lie(np.array([[x, x + 1.0], [x, x]]), np.array([[y, y], [y + 1.0, y]]))
        a, b = unit(c[0, 1] - c[0, 0]), unit(c[1, 0] - c[0, 0])
        n = unit(np.cross(a, b))
        M = np.stack([a, np.cross(n, a), n], 1)
        m.lathe("brass", [(12.5, 0.4), (12.2, 1.8), (9.5, 2.9), (7.0, 2.2), (6.2, 0.6)], 20, M, c[0, 0], dens=2.0, smooth=60, **k)
        m.lathe("hole", [(0.01, 1.15), (6.6, 1.15)][::-1], 14, M, c[0, 0], dens=0.4, **k)


def paint_sheet(A):
    p, l, q = A.p, A.l, A.on
    x, y, e = l[:, 0], l[:, 1], l[:, 2]
    Q = np.stack([x, y, 0 * x + 900 * q("under")], 1).astype(F)
    n1, n2, n3 = fbm(Q, 420, 1, 4), fbm(Q, 70, 2, 5), fbm(Q, 6.0, 3, 4)
    c = q("canvas", "under")
    A.lay(np.ones(A.k), np.array([0.118, 0.079, 0.047], F) * (1 + 0.10 * n1 + 0.08 * n2 + 0.08 * n3)[:, None], 0.92)
    A.h += c * (0.10 * np.sin(x * TAU / 2.6) * np.sin(y * TAU / 2.6) + 0.35 * fbm(Q, 3.2, 5, 2) + 1.0 * fbm(Q, 26, 6, 3))
    A.lay(c * sm(-0.30, 0.55, n1 + 0.25 * n2) * 0.26, (0.170, 0.122, 0.076), 0.94)                                                       # washed out
    for v, cs in ((x - 4 * np.sin(y / 210), (-575, 0, 575)), (y - 4 * np.sin(x / 260), (-290, 280))):                                    # pale where it was folded
        for k in cs:
            A.lay(c * np.exp(-((v - k) / 5.0) ** 2) * np.clip(0.55 + n2 + 0.5 * n3, 0, 1) * 0.50, (0.235, 0.180, 0.120), 0.95)
    r = rng(7)
    for i in range(11):                                              # tide marks of old water and foam
        cx, cy, R = r.uniform(-SX, SX), r.uniform(-SY, SY), r.uniform(70, 260)
        d = np.hypot(x - cx, (y - cy) * r.uniform(0.8, 1.4)) + 0.45 * R * fbm(Q, 0.9 * R, 20 + i, 3)
        A.lay(c * sm(R, R - 14, d) * 0.12, (0.075, 0.052, 0.033) if i % 3 else (0.200, 0.155, 0.105), 0.92)
        A.lay(c * np.exp(-((d - R) / 3.2) ** 2) * 0.26, (0.060, 0.042, 0.028), 0.92)
    for y0 in (-280.0, 285.0):                                       # its three widths are sewn together; hems all round
        A.h += c * 0.9 * sm(13, 11, np.abs(y - y0 - 40))
        for d in (-8, 8):
            A.lay(c * (np.abs(y - y0 - 40 - d) < 1.2) * (np.mod(x, 11) < 7) * 0.7, (0.260, 0.215, 0.145), 0.95)
    A.h += c * 0.9 * sm(41, 39, e)
    for d in (6.0, 35.0):
        A.lay(c * (np.abs(e - d) < 1.2) * (np.mod(x + y, 11) < 7) * 0.7, (0.260, 0.215, 0.145), 0.95)
    fold = np.clip(p[:, 2] - 9, 0, 16) / 16
    A.lay(c * fold * np.clip(0.3 + n2 + 0.5 * n3, 0, 1) * 0.35, (0.215, 0.165, 0.110), 0.94)
    # the dust of the floor on it, thick along its rim, footprints wiped in
    A.lay(c * np.clip(0.34 + 0.35 * n1 + 0.40 * n2 + 0.45 * n3 + 0.45 * sm(140, 0, e), 0, 1) * 0.26, CHALK * 0.70, 0.95)
    A.lay(c * sm(0.70, 0.25, A.ao) * 0.6, (0.030, 0.021, 0.014), 0.95)
    b = q("brass")
    A.lay(b * 1.0, np.array([0.300, 0.205, 0.090], F) * (1 + 0.1 * n3)[:, None], 0.46, 0.85)
    A.lay(b * sm(-0.1, 0.3, n2 + 0.5 * n3) * 0.7, (0.110, 0.095, 0.055), 0.7, 0.3)
    A.lay(b * sm(0.2, 0.5, n3) * 0.5, (0.095, 0.150, 0.110), 0.9, 0.0)
    A.lay(q("hole") * 1.0, (0.010, 0.009, 0.008), 0.95)
    A.r = np.clip(A.r, 0.4, 1)


# ------------------------------------------------------------------ the set
def corrugated(path, r, pitch=6.6):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    q = np.arange(0, s[-1], pitch / 4)
    P = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], 1)
    w = 0.5 + 0.5 * np.cos(q * TAU / pitch)
    return P, r - 3.4 * (1 - w ** 0.6) * sm(6, 16, q) * sm(s[-1] - 6, s[-1] - 16, q)


def rebreather(m):
    o, k = N_ + "Set", dict(obj=N_ + "Set")
    D, W = 85.0, 160.0
    n = lambda P: fbm(np.asarray(P).reshape(-1, 3), 120, 41, 3).reshape(np.shape(P)[:-1])                                                # noqa: E731

    def dents(P):
        c, r = np.array([[88, 60, 400], [-88, -70, 250], [-88, 90, 470], [10, 162, 330]], float), (55, 60, 40, 48)
        d = sum(2.8 * np.exp(-(np.linalg.norm(P - c[i], axis=-1) / r[i]) ** 2) for i in range(4)) + 0.7 * n(P)
        a = unit(P * [1, 1, 0])
        return P - a * d[..., None]
    rows = [(14, D - 9, W - 9, 20), (16, D - 3, W - 3, 25), (22, D, W, 27)] + [(z, D, W, 27) for z in (60, 110, 160, 210, 260, 310, 360, 410, 460, 510, 560)] + [(592, D, W, 27), (603, D - 4, W - 4, 25), (607, D - 12, W - 12, 18)]
    stack(m, o, "case", rows, 1.1, bend=dents, sides=10)
    for z in (30, 588):                                              # hoops of angle iron round foot and head
        P = np.column_stack([ring(D + 1.6, W + 1.6, 28, 6), np.full(4 * 8 + 4 * 5 + 1, float(z))])
        strap(m, o, "hoop", P, (0, 0, 1), 26.0, 2.4, 1.3)
    for s in (-1, 1):                                                # where the lid begins: a rolled edge down both sides
        m.tube("hoop", [[-26, s * (W + 1), 44], [-26, s * (W + 1.4), 310], [-26, s * (W + 1), 574]], 3.4, 8, dens=1.2, **k)
        for z in (130, 480):                                         # two latches a side
            m.box("latch", (-26, s * (W + 5.5), z), (52, 5, 24), 1.4, seg=2, dens=1.6, **k)
            m.box("latch", (-14, s * (W + 9.5), z), (34, 4, 18), 1.6, seg=2, dens=1.6, **k)
            m.tube("steel", [[4, s * (W + 9), z - 12], [4, s * (W + 9), z + 12]], 3.0, 10, dens=1.5, **k)
            for dz in (-7, 7):
                m.tube("steel", [[4, s * (W + 9), z + dz], [-44, s * (W + 6.5), z + dz]], 1.4, 7, dens=1.5, **k)
        c = V3(-10, s * (W - 4), 74)                                 # the wheels of its two cylinders
        m.lathe("rubber", [(9, 0), (9, 10), (17, 11), (19, 14), (19, 34), (17, 38), (0.01, 38.5)], 26, AXIS["+y" if s > 0 else "-y"], c, dens=1.5, smooth=35, **k)
    for x in (-58, 58):
        for yy in (-120, 120):
            m.lathe("rubber", [(0.01, 0), (15, 0), (17, 2), (17, 16)], 20, at=V3(x, yy, 0), dens=0.8, **k)
    r = rng(5)
    for z in (30, 588):                                              # rivets
        for yy in np.linspace(-120, 120, 7):
            for sx in (-1, 1):
                m.lathe("rivet", [(0.01, 2.4), (2.6, 2.0), (4.2, 0.0)][::-1], 10, AXIS["+x" if sx > 0 else "-x"], V3(sx * (D + 2.6), yy + r.normal(0, 1), z + r.normal(0, 0.8)), dens=1.5, smooth=60, **k)
    # the top: two ports, a small wheel, a cable gland
    for s in (-1, 1):
        m.lathe("rubber", [(30, 604), (30, 612), (27, 615), (25, 616), (25, 634), (23, 636)], 36, at=V3(22, s * 98, 0), dens=1.4, smooth=35, **k)
    m.lathe("steel", [(13, 604), (13, 612), (9, 614), (9, 622), (0.01, 623)], 6, at=V3(-30, 20, 0), dens=1.4, smooth=25, **k)
    m.lathe("rubber", [(8, 604), (8, 620), (5, 626), (3.2, 634)], 16, at=V3(-34, -40, 0), dens=1.4, **k)
    # hoses over the shoulders, the mouthpiece between them
    mp = V3(192, 0, 398)
    for s in (-1, 1):
        path = spline(np.array([[22, s * 98, 628], [26, s * 100, 660], [52, s * 106, 692], [98, s * 112, 690], [142, s * 112, 646], [172, s * 104, 570], [188, s * 88, 480], [191, s * 70, 420], mp + V3(0, s * 46, 2)], float), 160)
        P, rad = corrugated(path, 19.5)
        m.tube("hose", P, rad, 20, dens=1.15, smooth=70, **k)
        for i in (3, len(P) - 5):
            t = unit(P[i + 1] - P[i - 1])
            u = unit(np.cross(t, V3(0.2, 0.1, 1.0)))
            M = np.stack([u, np.cross(t, u), t], 1)
            m.lathe("steel", [(20.0, -5), (21.4, -5), (21.4, 5), (20.0, 5)], 32, M, P[i], dens=1.4, smooth=30, **k)
            m.box("steel", P[i] + M @ V3(23.5, 0, 0), (7, 14, 9), 1.5, M=M, seg=1, dens=1.4, **k)
    m.lathe("plastic", [(20, -48), (22.5, -46), (22.5, -30), (25, -28), (25, 28), (22.5, 30), (22.5, 46), (20, 48)], 40, AXIS["+y"], mp, dens=1.6, smooth=35, **k)
    m.box("plastic", mp + V3(0, 0, 27), (17, 34, 11), 3.5, seg=3, dens=1.6, **k)                                                        # its lever: shut
    m.box("plastic", mp + V3(4, 13, 36), (13, 9, 17), 3.0, seg=2, dens=1.6, **k)
    m.lathe("rubber", [(14, 20), (14, 30), (16, 34), (15, 40)], 24, AXIS["-x"], mp, dens=1.4, **k)
    m.box("rubber", mp + V3(-44, 0, 0), (13, 52, 26), 6.0, seg=3, dens=1.5, **k)
    # what tells him how much oxygen there is: a black tube on a cable, laid over the top
    q = spline(np.array([[-34, -40, 632], [-34, -44, 652], [-14, -58, 668], [30, -62, 664], [78, -58, 640], [98, -52, 596], [102, -48, 540], [102, -46, 470]], float), 60)
    m.tube("lead", q, 3.3, 9, dens=1.2, **k)
    m.lathe("plastic", [(4, 40), (11, 36), (14.5, 32), (14.5, -36), (12.5, -39), (0.01, -39.5)], 26, at=V3(102, -46, 430), dens=1.5, smooth=35, **k)
    m.box("dial", (115.5, -46, 426), (4, 21, 34), 1.4, seg=2, dens=2.0, **k)
    # the plate on the side of the back, webbing through it
    circ = lambda r, c: np.array(c) + r * np.stack([np.cos(-np.linspace(0, TAU, 19)[:-1]), np.sin(-np.linspace(0, TAU, 19)[:-1])], 1)      # noqa: E731
    a = np.array([(-62, 520), (-98, 470), (-110, 380), (-112, 220), (-100, 150), (100, 150), (112, 220), (110, 380), (98, 470), (62, 520)], float)
    a = np.concatenate([p + (t - p) * np.linspace(0, 1, max(2, int(np.linalg.norm(t - p) / 12)))[:-1, None] for p, t in zip(a, np.roll(a, -1, 0))])
    m.slab("plate", a, [circ(9, (0, z)) for z in (250, 335, 420)] + [circ(6, (sx * 60, z)) for sx in (-1, 1) for z in (190, 300)], 3.0, 0.9, lambda p, h: np.column_stack([D + 4.5 + h + 0.7 * np.sin(p[:, 1] / 70), p]), step=11, dens=1.3, dens_back=0.1, **k)
    for z in (292, 378):
        m.lathe("steel", [(16, 0), (16, 2.4), (9, 3.0), (9, 9), (7, 10), (0.01, 10.2)], 6, AXIS["+x"], V3(D + 6, 0, z), dens=1.5, smooth=25, **k)
    for s in (-1, 1):                                                # shoulder straps, slack; the belt's two ends
        q = spline(np.array([[D + 9, s * 44, 498], [D + 16, s * 48, 524], [D + 46, s * 62, 536], [D + 78, s * 84, 492], [D + 88, s * 104, 400], [D + 74, s * 118, 290], [D + 44, s * 118, 205], [D + 16, s * 106, 172], [D + 8, s * 98, 166]], float), 90)
        side = unit(np.stack([0.15 * np.sin(np.linspace(0, PI, 90)), np.ones(90), 0.35 * s * np.sin(np.linspace(0, PI, 90))], 1))
        strap(m, o, "web", q, side, 50.0, 2.6, 1.2)
        strap(m, o, "pad", q[26:54] + V3(5.0, 0, 0), side[26:54], 62.0, 8.0, 1.2)
        i = 64
        t, w = unit(q[i + 1] - q[i - 1]), side[i]
        nr = unit(np.cross(w, t)) * (1 if np.cross(w, t)[0] > 0 else -1)
        a_ = np.linspace(0, TAU, 25)
        m.tube("steel", q[i] + nr * 5 + (np.cos(a_) * 27)[:, None] * w + ((np.sin(a_) * 21 - 16) * np.where(np.sin(a_) > 0, 0.25, 1))[:, None] * -t, 2.7, 9, caps=False, dens=1.5, **k)
        q = spline(np.array([[D + 8, s * 96, 176], [D + 12, s * 132, 172], [D + 34, s * 168, 142], [D + 48, s * 172, 86], [D + 46, s * 160, 30], [D + 62, s * 138, 5], [D + 104, s * 96, 3.5], [D + 134, s * 62, 3.5]], float), 80)
        v = np.linspace(0, 1, 80)
        flat = sm(0.52, 0.70, v)
        side = unit(np.stack([0.60 * flat, 0.80 * flat * s, (1 - flat) + 1e-3], 1))
        strap(m, o, "web", q, side, 50.0, 2.6, 1.2)
        if s > 0:
            e, d = q[-1], unit(q[-1] - q[-6])
            M = np.stack([d, np.cross(V3(0, 0, 1), d), V3(0, 0, 1)], 1)
            m.box("steel", e + d * 16 + V3(0, 0, 5), (52, 64, 6), 2.0, M=M, seg=2, dens=1.5, **k)
            m.box("steel", e + d * 18 + V3(0, 0, 11), (34, 58, 4), 1.6, M=M, seg=2, dens=1.5, **k)


def paint_set(A):
    A.ao = A.rays(40, 60.0, bias=1.2)
    p, l, q, nn = A.p, A.l, A.on, A.n
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 150, 1, 4), fbm(p, 26, 2, 5), fbm(p, 2.0, 3, 4)
    s1, s2 = A.lines(5, 1700, (6, 120), 1.0, 0.35, bright=(0.15, 0.9)), A.lines(6, 420, (5, 50), 2.0, 0.5)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    A.lay(np.ones(A.k), (0.026, 0.026, 0.027), 0.66)
    # aluminium that has been cleaned, dropped and cleaned again
    al = q("case", "hoop", "plate", "latch", "rivet")
    grain = fbm(np.stack([x * 0.6, y * 0.6, z * 0.03], 1).astype(F), 1.6, 5, 3)
    A.lay(al * 1.0, np.array([0.262, 0.265, 0.268], F) * (1 + 0.07 * n1 + 0.05 * n2 + 0.10 * grain)[:, None], 0.50 + 0.05 * n2, 0.70)
    A.h += q("case", "plate") * 0.020 * grain
    A.lay(al * sm(-0.05, 0.4, n1 + 0.5 * n2) * 0.45, (0.215, 0.216, 0.212), 0.66, 0.35)                                                  # white bloom, dull
    A.lay(al * s1 * np.clip(0.55 + n1, 0, 1) * 0.70, (0.420, 0.422, 0.425), 0.40, 0.9)
    A.lay(al * s2 * np.clip(0.4 + n2, 0, 1) * 0.75, (0.080, 0.079, 0.076), 0.72, 0.3)
    A.h -= al * (0.04 * s1 + 0.12 * s2)
    A.lay(al * edge * sm(-0.1, 0.3, n2 + 0.4 * n3) * 0.6, (0.440, 0.440, 0.440), 0.38, 0.92)
    A.lay(q("hoop", "latch") * 0.45, (0.190, 0.192, 0.196), 0.55, 0.7)
    d = np.minimum(np.abs(z - 30), np.abs(z - 588))
    A.lay(q("case") * np.exp(-((d - 14) / 2.2) ** 2) * 0.7, (0.050, 0.046, 0.040), 0.88, 0.0)
    pit = al * sm(0.30, 0.42, fbm(p, 6.5, 9, 4) + 0.35 * n1)
    A.lay(pit * 0.5, (0.330, 0.330, 0.318), 0.85, 0.1)
    st = q("steel")
    A.lay(st * 1.0, np.array([0.350, 0.346, 0.335], F) * (1 + 0.08 * n2)[:, None], 0.40 + 0.08 * n2, 0.92)
    A.lay(st * sm(0.08, 0.45, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.55, (0.160, 0.120, 0.078), 0.7, 0.3)
    # rubber, plastic, webbing
    ho = q("hose")
    A.lay(ho * 1.0, np.array([0.022, 0.022, 0.023], F) * (1 + 0.12 * n2)[:, None], 0.72 + 0.04 * n2)
    ridge = 0.5 + 0.5 * np.cos(l[:, 0] * TAU / 6.6)
    A.lay(ho * ridge * sm(-0.05, 0.4, n2 + 0.4 * n3) * 0.40, (0.075, 0.073, 0.068), 0.84)
    A.lay(ho * (1 - ridge) * 0.5, (0.050, 0.044, 0.035), 0.92)
    A.lay(q("rubber") * sm(0.0, 0.45, n1 + 0.5 * n2) * 0.45, (0.066, 0.064, 0.060), 0.86)
    A.lay(q("plastic") * 1.0, np.array([0.030, 0.030, 0.032], F) * (1 + 0.1 * n2)[:, None], 0.54 + 0.05 * n2)
    A.lay(q("plastic") * np.maximum(s1 * 0.7, edge * 0.4), (0.110, 0.108, 0.103), 0.68)
    di = q("dial")
    A.lay(di * 1.0, (0.055, 0.062, 0.050), 0.22)
    A.lay(di * sm(0.0, 0.5, n2 + 0.5 * n3) * 0.4, (0.110, 0.105, 0.092), 0.6)
    wb = q("web")
    A.lay(wb * 1.0, np.array([0.036, 0.037, 0.040], F) * (1 + 0.15 * n2)[:, None], 0.90)
    A.h += wb * 0.24 * np.sin(l[:, 0] * TAU / 2.6)
    A.lay(wb * sm(19, 25, np.abs(l[:, 1])) * np.clip(0.4 + n2 + 0.5 * n3, 0, 1) * 0.55, (0.130, 0.128, 0.118), 0.94)
    A.lay(wb * (np.abs(np.abs(l[:, 1]) - 20) < 0.9) * (np.mod(l[:, 0], 7) < 4.6) * 0.55, (0.190, 0.186, 0.165), 0.92)
    pd = q("pad")
    A.lay(pd * 1.0, np.array([0.024, 0.024, 0.026], F) * (1 + 0.15 * n3)[:, None], 0.95)
    A.lay(pd * (np.abs(np.abs(l[:, 1]) - 26) < 1.0) * (np.mod(l[:, 0], 6) < 4) * 0.7, (0.200, 0.195, 0.170), 0.92)
    A.h += pd * 0.10 * np.sin(l[:, 0] * TAU / 1.8) * np.sin(l[:, 1] * TAU / 1.8)
    # somebody wipes it, but not in the corners
    A.lay(sm(0.70, 0.26, A.ao + 0.08 * n2) * 0.70, (0.042, 0.035, 0.027), 0.9, 0.0)
    A.lay(sm(0.35, 0.95, nn[:, 2]) * np.clip(0.30 + 0.9 * n2 + 0.4 * n3, 0, 1) * 0.30, CHALK * 0.65, 0.92, 0.0)
    A.lay(sm(90, 0, z + 30 * n1 + 14 * n2) * np.clip(0.5 + n2 + 0.4 * n3, 0, 1) * 0.5, CLAY * 1.05, 0.92, 0.0)
    A.lay((wb | pd | ho) * sm(0.12, 0.5, n1 + 0.5 * n2) * 0.35, CLAY, 0.92)
    A.r = np.clip(A.r, 0.18, 1)


SLOTS = {}
GROUPS = {"Kit": (kit, paint_kit, 2048, 2048, 40.0, 700), "Sheet": (sheet, paint_sheet, 4096, 2048, 60.0, 1e9), "Set": (rebreather, paint_set, 2048, 2048, 60.0, 700)}
