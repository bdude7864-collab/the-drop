"""THE DROP - the blower of mission 2.5, its blades, and two metres of its duct, once lying flat and once blown up. td_under25_gear.py runs it. Millimetres; the air goes to -y here, Unreal's +y."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells
from td_under24_paper import read, words

rng = np.random.default_rng
TAU = math.tau
BLOW = rot((1, 0, 0), 90)                                            # what is turned about z then lies along the axle and looks the way the air goes
AXLE = 260.0
BOLD = FIRA % "Bold"
MUD = np.array([0.050, 0.038, 0.026], F)                             # the drift's floor: black with a little iron ore in it
OCHRE = np.array([0.135, 0.066, 0.026], F)
ROCKDUST = np.array([0.185, 0.155, 0.120], F)

# ------------------------------------------------------------------ the duct
LONG, ROUND, PITCH = 2000.0, TAU * 150.0, 80.0                       # one length, once round, the wire's pitch: twenty-five turns, so the next length goes on where this one stops


def per(P, cell, seed, oct=4, gain=0.5):
    """Noise that begins again after two metres. P: (n, 3), its first the way along."""
    P = np.asarray(P, F).reshape(-1, 3)
    a = fbm(P, cell, seed, oct, gain)
    w = sm(LONG - 340, LONG, P[:, 0])
    k = np.where(w > 0)[0]
    if len(k):
        b, v = fbm(P[k] - np.array([LONG, 0, 0], F), cell, seed, oct, gain), w[k]
        a[k] = (a[k] * (1 - v) + b * v) / np.sqrt(v * v + (1 - v) ** 2)
    return a


def facets(P, size, seed):
    """0 on the creases of crumpled cloth, more the further off: straight creases, that begin again after two metres."""
    P = np.asarray(P, F).reshape(-1, 3)
    f = lambda Q: (lambda c: (c[1] - c[0]) * size)(cells(Q, size, seed))                                                            # noqa: E731
    a = f(P)
    w = sm(LONG - 340, LONG, P[:, 0])
    k = np.where(w > 0)[0]
    if len(k):
        a[k] = a[k] * (1 - w[k]) + f(P[k] - np.array([LONG, 0, 0], F)) * w[k]
    return a


def full(q, y, zc=142.0, sag=1.0):
    """The section of the blown-up duct: q from 0 to 1 round it, beginning at the floor; y along. Returns x, z."""
    a = -math.pi / 2 + TAU * q
    f = np.mod(y / PITCH - q, 1.0)
    d = np.minimum(f, 1 - f) * PITCH
    r = 150.0 - sag * 4.2 * np.sin(np.clip(d / 40.0, 0, 1) * math.pi / 2) ** 0.8
    P = np.stack([y, 150 * np.cos(a), 150 * np.sin(a)], -1).reshape(-1, 3)
    r = r + sag * (2.6 * per(P, 420, 4, 3) + 1.5 * per(P * np.array([0.55, 1, 1], F), 60, 5, 3) * sm(2, 16, d).reshape(-1)).reshape(r.shape)
    x, z = r * np.cos(a), zc + r * np.sin(a)
    low = z < 14
    z = np.where(low, 14 * np.exp((np.minimum(z, 14) - 14) / 14.0) * 0.9 + 1.4 * 0 + 0.0, z)                                        # it lies on the floor with a hand's breadth
    x = x + 26 * sm(60, 0, z) * np.sign(x) * np.abs(np.cos(a)) ** 0.7 * 0.6
    return x, z


HALF, FOLD = 214.0, 19.0                                             # half of the flat width without its folds, the folds' radius


def flat(q, y):
    """The section of the duct that lies flat: along the floor from the middle to the right, round the fold, back over the top, round the other fold. The wire holds the folds open."""
    s = np.mod(q, 1.0) * (4 * HALF + TAU * FOLD)
    a, b, c, d = HALF, HALF + math.pi * FOLD, 3 * HALF + math.pi * FOLD, 3 * HALF + TAU * FOLD
    x = np.select([s < a, s < b, s < c, s < d], [s, HALF + FOLD * np.sin((s - a) / FOLD), HALF - (s - b), -HALF - FOLD * np.sin((s - c) / FOLD)], s - d - HALF)
    z = np.select([s < a, s < b, s < c, s < d], [0 * s, FOLD - FOLD * np.cos((s - a) / FOLD), 0 * s + 2 * FOLD, FOLD + FOLD * np.cos((s - c) / FOLD)], 0 * s)
    top = z / (2 * FOLD)
    f = np.mod(y / PITCH - q, 1.0)
    e = np.minimum(f, 1 - f) * PITCH
    P = np.stack([y, x, 0 * x], -1).reshape(-1, 3)
    sh = np.shape(x)
    side = sm(120, 214, np.abs(x))
    big, mid = per(P, 520, 11, 3).reshape(sh), per(P * np.array([1, 0.6, 1], F), 170, 12, 3).reshape(sh)
    crease = facets(P, 250, 13).reshape(sh)
    pleat = per(P * np.array([1, 0.28, 1], F), 52, 14, 3).reshape(sh)
    h = 34 + 9 * big + 7 * mid + 14 * side * (1 + 0.6 * per(P, 260, 15, 2).reshape(sh)) - 11 * sm(34, 0, crease) + 5 * sm(20, 90, crease) + (3.0 + 5 * side) * pleat
    h = h + 4.5 * sm(9, 0, e) - 5.0 * sm(8, 40, e) * (1 - 0.3 * side)
    z = np.where(top > 0.02, top * np.clip(h, 16, 66), 1.2 + 1.2 * per(P, 130, 16, 3).reshape(sh) + 1.0 * sm(9, 0, e))
    x = x * (1 + 0.018 * per(P * np.array([1, 0, 0], F), 460, 17, 3).reshape(sh)) + 9 * per(P * np.array([1, 0, 0], F), 700, 18, 3).reshape(sh)
    return x, np.maximum(z, 0.4)


ROWS = (0.0, 0.055, 0.17, 0.40, 0.60, 0.83, 0.945)


def skin(m, o, kind, section, long, n, dens=1.0, under=0.45, inner=0.16):
    """The cloth from y = 0 on, outside and inside. Its rows lean with the wire, so that a rib is a line of points; its own coordinates: along, round in millimetres, the kind."""
    v = np.array([k + r for k in range(-1, int(long / PITCH) + 1) for r in ROWS]) * PITCH
    q = np.linspace(0, 1, n + 1)
    Y = np.clip(v[:, None] + q[None, :] * PITCH, 0, long)
    Q = np.broadcast_to(q[None, :], Y.shape)
    x, z = section(Q, Y)
    P = np.stack([x, -Y, z], -1)
    N = unit(np.cross(np.gradient(P + 1e-9, axis=1), np.stack([0 * x, 0 * x - 1, 0 * x], -1)))                                      # out of the duct
    c = np.array([0.0, 0.0, float(z.mean())])
    if np.einsum("ijk,ijk->ij", N, P * [1, 0, 1] - c).mean() < 0:
        N = -N
    L = np.stack([Y, Q * ROUND, np.full(Y.shape, float(kind))], -1)
    UV = np.stack([Y, Q * ROUND], -1)
    parts = 4 if n >= 32 else 2
    e = np.linspace(0, n, parts + 1).astype(int)
    for a, b in zip(e[:-1], e[1:]):                                  # quarters, for the sheet's sake; the floor's quarters get fewer texels
        s = slice(a, b + 1)
        low = z[:, s].mean() < z.mean() * (0.5 if kind == 1 else 0.75)
        m.grid("skin", P[:, s], UV[:, s], L[:, s], flip=True, obj=o, dens=dens * (under if low else 1.0), smooth=70)
    I = P - 1.6 * N
    m.grid("inside", I, UV, L, obj=o, dens=dens * inner, smooth=70)


def end_section(lying):
    def f(q, y):
        """Goes over from the length before it to the steel ring, that is round whatever happens."""
        a = -math.pi / 2 + TAU * q
        ring = np.stack([150.5 * np.cos(a), 156 + 150.5 * np.sin(a)], -1)
        x, z = (flat if lying else full)(q, y)
        w = sm(120, 520, y) if lying else sm(300, 560, y)
        bulge = 26 * np.sin(math.pi * w) * lying
        return x * (1 - w) + ring[..., 0] * w, z * (1 - w) + ring[..., 1] * w + bulge * np.sin(a).clip(0, 1) * 0.5
    return f


def duct_end(m, o, lying):
    """0.6 m: it goes on where a length stops and ends in a steel ring; a strap to carry it by."""
    skin(m, o, 2 + lying, end_section(lying), 584.0, 48, 1.15)
    band = [(150.0, 6), (151.0, 0), (155.0, -3), (157.8, 0), (157.8, 5), (154.4, 9), (154.0, 27), (157.8, 31), (157.8, 36), (155.0, 39), (151.0, 36), (149.2, 30), (149.0, 6), (150.0, 6)]
    m.lathe("steel", band, 72, BLOW, (0, -562, 156), obj=o, dens=1.4, smooth=40)
    M = rot((0, 1, 0), -38)                                          # the bolt that draws it tight
    for s in (-1, 1):
        m.box("steel", (0, 0, 0), (5, 26, 22), 1.5, M, at=V3(0, -580, 156) + M @ V3(s * 13, 0, 168), obj=o, dens=1.4)
    m.tube("steel", [V3(0, -580, 156) + M @ V3(k, 0, 170) for k in (-30, 0, 34)], 3.6, 10, obj=o, dens=1.4)
    m.lathe("steel", [(0.01, 0), (7.4, 0), (7.4, 6), (0.01, 6)], 6, M @ rot((0, 1, 0), 90), V3(0, -580, 156) + M @ V3(17, 0, 170), obj=o, dens=1.4, smooth=20)
    f = end_section(lying)
    y = np.linspace(262, 530, 34)
    x0, z0 = f(np.full(34, 0.5), y)
    k = np.clip((y - 300) / 190, 0, 1)
    up = np.sin(math.pi * k) ** 0.8 * 46
    x, z = x0 + 34 * np.sin(math.pi * k) ** 1.2, z0 + 2.6 + up
    path = np.stack([x, -y, z], -1)
    strap(m, o, "web", path, np.stack([np.cos(0.7 * np.sin(math.pi * k)), 0 * k, -np.sin(0.7 * np.sin(math.pi * k))], -1), 26.0, 2.4, 1.6)


def going(q, y):
    """The length that is just filling: blown up where it begins, flat where it ends."""
    w = sm(260, 1500, y)[..., None]
    a, b = np.stack(full(q, y), -1), np.stack(flat(q, y), -1)
    c = a * (1 - w) + b * w
    c[..., 1] += (30 * np.sin(math.pi * w[..., 0]) * np.sin(TAU * np.mod(q, 1) - math.pi / 2).clip(0, 1))
    return c[..., 0], c[..., 1]


NECK = 445.0                                                         # from the blower's collar down to the floor, where the first length begins


def neck_section(lying):
    def f(q, y):
        """y: 0 at the collar, NECK where the first length begins."""
        a = -math.pi / 2 + TAU * q
        x, z = (flat if lying else full)(q, y + LONG - NECK)
        w = sm(26, 400, y) if lying else sm(20, 430, y)
        fall = sm(10, 420, y)
        ring = np.stack([150.5 * np.cos(a), AXLE - 118 * fall + 150.5 * np.sin(a)], -1)
        if lying:
            ring[..., 1] -= 24 * np.sin(math.pi * w) * np.sin(a).clip(0, 1)
        return ring[..., 0] * (1 - w) + x * w, np.maximum(ring[..., 1] * (1 - w) + z * w, 0.4)
    return f


def neck(m, o, lying):
    """Its pivot is the blower's: it grips the collar at y 155 and lies on the floor at y 600."""
    n = G.Mesh(m.cut)
    skin(n, o, 4 + lying, neck_section(lying), NECK, 48, 1.0)
    for i in n.isl:
        i["P"] = i["P"] - V3(0, 155, 0)
        if i["part"] in ("skin", "inside"):
            i["L"] = i["L"] + V3(LONG - NECK, 0, 0)
    m += n
    m.lathe("steel", [(150.6, 0), (152.6, 0.5), (153.4, 1.2), (153.4, 11.8), (152.6, 12.5), (150.6, 13)], 72, BLOW, (0, -166, AXLE), obj=o, dens=1.4, smooth=40)
    M = rot((0, 1, 0), 34)
    m.box("steel", (0, 0, 0), (34, 15, 13), 2, M, at=V3(0, -172.5, AXLE) + M @ V3(0, 0, 159), obj=o, dens=1.4)
    m.tube("steel", [V3(0, -172.5, AXLE) + M @ V3(k, 0, 160) for k in (-30, -22, 26)], 5.0, 12, obj=o, dens=1.4)


def ducts(m):
    skin(m, "SM_Under25_DuctFull", 0, full, LONG, 48)
    skin(m, "SM_Under25_DuctFlat", 1, flat, LONG, 64)
    skin(m, "SM_Under25_DuctGoing", 1, going, LONG, 48, 0.62)
    neck(m, "SM_Under25_DuctNeck", False)
    neck(m, "SM_Under25_DuctNeckFlat", True)
    duct_end(m, "SM_Under25_DuctEnd", False)
    duct_end(m, "SM_Under25_DuctEndFlat", True)


def paint_ducts(A):
    q, l = A.on, A.l
    A.lay(np.ones(A.k), (0.02, 0.018, 0.015), 0.8)
    y, s, kind = l[:, 0], l[:, 1], np.round(l[:, 2])
    x, z = A.p[:, 0], A.p[:, 2]
    sk, ins = q("skin"), q("inside")
    a = s / ROUND * TAU
    U = np.stack([y, 150 * np.cos(a), 150 * np.sin(a)], 1).astype(F)    # places on the round duct, whatever it does now: no seam anywhere
    n1, n2, n3 = per(U, 460, 21, 4), per(U, 90, 22, 5), per(U, 11, 23, 4)
    f = np.mod(y / PITCH - s / ROUND, 1.0)
    side = np.where(f < 0.5, f, f - 1) * PITCH                       # how far from the wire, before it or behind it
    d = np.abs(side)
    lies = (kind == 1) | (kind == 3) | (kind == 5)
    c = sk | ins
    A.lay(c * 1.0, np.array([0.255, 0.142, 0.019], F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.66 + 0.05 * n2)
    A.lay(c * np.clip(0.42 + 0.5 * n1, 0, 1) * 0.55, (0.190, 0.118, 0.030), 0.70)                                                  # years of sun in a yard
    # the rib: a wire welded into a doubled strip
    A.h += c * (1.9 * np.exp(-(d / 3.4) ** 2) + 0.55 * sm(11.5, 10, d))
    A.lay(c * sm(11.5, 10, d) * 0.35, (0.165, 0.090, 0.014), 0.66)
    A.lay(c * np.exp(-((d - 11.6) / 1.1) ** 2) * np.clip(0.55 + 0.5 * n2, 0, 1) * 0.75, (0.040, 0.030, 0.018), 0.75)
    # small folds that run off from the rib
    U2 = np.stack([y * 0.30, U[:, 1], U[:, 2]], 1)
    pl = per(U2 * np.array([1, 1, 1], F), 17, 24, 3) * np.exp(-((d - 16) / 14.0) ** 2)
    A.h += c * (0.75 * pl + 0.30 * per(U, 34, 25, 4))
    A.lay(c * sm(0.10, 0.5, pl) * 0.18, (0.300, 0.185, 0.045), 0.68)
    # what the ground has rubbed off the ribs, and what stuck there instead
    low = np.where(lies, 0.55, sm(210, 30, z))
    rub = np.exp(-(d / 3.0) ** 2) * sm(-0.25, 0.25, n2 + 0.5 * n3 + 0.55 * low - 0.15)
    A.lay(sk * rub * 0.85, np.array([0.075, 0.062, 0.046], F) * (1 + 0.35 * n3)[:, None], 0.72)
    A.lay(sk * np.exp(-(d / 1.3) ** 2) * sm(0.12, 0.45, fbm(U, 26, 26, 4) + 0.4 * low) * 0.7, (0.205, 0.190, 0.160), 0.84)          # down to the threads
    # crumpled: every crease has gone pale and a little rough
    k = np.where(lies & c)[0]
    if len(k):
        P = np.stack([y[k], x[k], 0 * x[k]], 1)
        e = facets(P, 250, 13)
        e2 = facets(P, 74, 19) + 6 * n3[k]
        w = np.zeros(A.k, F)
        w[k] = np.exp(-(e / 3.2) ** 2)
        w2 = np.zeros(A.k, F)
        w2[k] = np.exp(-(e2 / 2.2) ** 2) * sm(-0.15, 0.3, n1[k])
        A.lay(np.maximum(w, 0.55 * w2) * np.clip(0.5 + 0.8 * n3 + 0.4 * n2, 0, 1) * 0.58, (0.285, 0.200, 0.085), 0.78)
        A.h += 0.9 * w2 * np.where(n2 > 0, 1, -1) - 1.0 * w
        A.h[k] += 0.5 * per(P * np.array([1, 0.4, 1], F), 26, 27, 4)
    # dirt. In the hollows, then rock dust on whatever faces up, then the mud it was dragged through
    up = A.n[:, 2]
    A.lay(c * sm(4, 9, d) * sm(20, 10, d) * np.clip(0.42 + 0.7 * n2 + 0.3 * n3, 0, 1) * 0.55, (0.055, 0.042, 0.026), 0.8)
    A.lay(c * sm(0.75, 0.25, A.ao + 0.1 * n2) * 0.55, (0.040, 0.031, 0.020), 0.85)
    A.lay(sk * sm(0.25, 0.95, up) * np.clip(0.34 + 0.45 * n2 + 0.30 * n3 + 0.25 * n1, 0, 1) * 0.60, ROCKDUST * (0.62 + 0.16 * n3)[:, None], 0.90)
    drag = fbm(np.stack([y / 9, U[:, 1], U[:, 2]], 1), 24, 28, 4)
    A.lay(sk * sm(0.10, 0.5, drag + 0.35 * low - 0.1) * 0.45, (0.115, 0.078, 0.036), 0.8)
    smear = per(U * np.array([0.35, 1, 1], F), 130, 33, 5, 0.6)      # hands, knees, boots
    A.lay(sk * sm(0.12, 0.42, smear + 0.24 * low + 0.02) * np.clip(0.6 + 0.6 * n3, 0, 1) * 0.65, MUD * 1.9 + OCHRE * 0.15, 0.74)
    line = np.where(lies, 17.0, 46.0) + np.where(lies, 10.0, 40.0) * n1 + np.where(lies, 7.0, 26.0) * n2 + 5 * n3
    m = c * sm(6, -8, z - line) * np.clip(0.75 + 0.6 * n2, 0.25, 1)
    A.lay(m, MUD * (1 + 0.35 * n3 + 0.3 * n2)[:, None], 0.60)
    A.h += m * (0.7 + 0.8 * n2 + 0.5 * n3)
    A.lay(c * np.exp(-((z - line - 2) / 5.0) ** 2) * 0.5, OCHRE * (0.9 + 0.3 * n2)[:, None], 0.8)
    for size, seed, reach in ((21.0, 29, 0.30), (9.0, 31, 0.36)):    # splashes, in swarms, small ones round the big ones
        b = cells(U * np.array([0.8, 1, 1], F) + (n3 * size * 0.22)[:, None], size, seed)
        r_ = np.clip(per(U, 240, 30, 3) * 1.3 + 0.55 * low - 0.10, 0, 1) * reach * (0.45 + 1.1 * np.mod(b[2] * 7.31, 1.0))
        A.lay(sk * sm(r_, r_ * 0.55, b[0]) * (r_ > 0.05) * 0.85, MUD * (1.2 + 0.3 * n3)[:, None], 0.66)
    pool = np.zeros(A.k, F)                                          # and in the hollows of the flat one there stands what dripped from the roof
    if len(k):
        deep = z[k] + 6 * n2[k] + 3 * n3[k]
        dry = sm(0.3, 0.8, up[k]) * (z[k] > 9)
        pool[k] = sm(27.5, 26, deep) * dry
        ring = np.zeros(A.k, F)
        ring[k] = (np.exp(-((deep - 28.2) / 0.8) ** 2) + 0.55 * np.exp(-((deep - 31.5) / 0.7) ** 2)) * dry
        A.lay(sk * ring * np.clip(0.6 + 0.6 * n3, 0, 1) * 0.75, ROCKDUST * 1.1, 0.9)
        film = np.zeros(A.k, F)
        film[k] = sm(33, 27, deep) * dry
        A.lay(sk * film * 0.40, OCHRE * 0.8, 0.7)
        A.lay(sk * pool * np.clip(0.72 + 0.5 * n2 + 0.3 * n3, 0.35, 0.95), MUD * (1.15 + 0.35 * n3)[:, None], 0.42)
        A.h[k] *= 1 - 0.75 * pool[k]
    sc = A.lines(3, 900, (12, 160), 1.0, 0.25)
    A.lay(sk * sc * np.clip(0.4 + n1, 0, 1) * 0.40, (0.120, 0.086, 0.040), 0.75)
    A.lay(ins * 0.45, (0.090, 0.055, 0.016), 0.8)
    # VENT 2, cut out of a sheet of tin and sprayed
    im = np.zeros((int(90 * 4), int(330 * 4)), F)
    words(im, 4, "VENT 2", 165, 74, 84, BOLD, gap=5)
    for g in (52, 133, 187, 262):
        im[:, int(g * 4):int((g + 3.4) * 4)] *= 0.0
    for kk in (2, 3):
        t = np.where(sk & (kind == kk) & (np.abs(y - 420) < 48))[0]
        w = np.zeros(A.k, F)
        w[t] = read(im, 4, 165 + ROUND * 0.60 - s[t], y[t] - 420 + 45)
        A.lay(w * np.clip(0.80 + 0.5 * n3, 0, 1) * sm(-0.55, -0.1, n2) * 0.85, (0.022, 0.021, 0.020), 0.62)
    # the ring and the strap
    st = q("steel")
    A.lay(st * 1.0, np.array([0.190, 0.188, 0.180], F) * (1 + 0.12 * n2)[:, None], 0.56, 0.5)
    A.lay(st * sm(0.0, 0.35, n2 + 0.35 * n3 + 0.3 * n1) * 0.85, np.array([0.110, 0.052, 0.024], F) * (1 + 0.4 * n3)[:, None], 0.78, 0.1)
    A.lay(st * sm(0.7, 0.3, A.ao) * 0.6, (0.030, 0.022, 0.014), 0.85, 0.0)
    A.lay(st * sm(60, 6, z + 16 * n2) * 0.85, MUD, 0.62, 0.0)
    A.h += st * 0.25 * n3
    w = q("web")
    A.lay(w * 1.0, np.array([0.020, 0.020, 0.019], F) * (1 + 0.2 * n3)[:, None], 0.86)
    A.h += w * 0.28 * np.sin(l[:, 0] * TAU / 2.6) * np.sin(l[:, 1] * TAU / 3.2)
    A.lay(w * np.clip(0.28 + 0.6 * n2 + 0.4 * n3, 0, 1) * 0.6, ROCKDUST * 0.7, 0.92)
    st_ = w & (np.abs(np.abs(l[:, 1]) - 10) < 0.7) & (np.mod(l[:, 0], 5) < 3) & ((l[:, 0] < 38) | (l[:, 0] > l[:, 0].max() - 44))
    A.lay(st_ * 0.9, (0.200, 0.190, 0.160), 0.85)
    A.r = np.clip(A.r, 0.38, 1)


# ------------------------------------------------------------------ the blower
PLACE = lambda a, r, y: V3(r * math.cos(a), -y, AXLE + r * math.sin(a))                                                             # noqa: E731


def ring_path(r, n=48, y=0.0):
    a = np.linspace(0, TAU, n + 1)
    return np.stack([r * np.cos(a), np.full(n + 1, -y), AXLE + r * np.sin(a)], 1)


def grille(m, o, dome, y, r1, n=8):
    f = lambda r: y - dome * (1 - (r / r1) ** 2)                      # noqa: E731
    for r in np.arange(r1, 24, -19.5):
        m.tube("wire", ring_path(r, 48 if r > 60 else 28, f(r)), 1.7, 6, caps=False, obj=o, dens=0.8)
    for k in range(n):
        a = k * TAU / n + 0.2
        r = np.linspace(8, r1 + 3, 7)
        m.tube("wire", [PLACE(a, q, f(min(q, r1)) - 3.0) for q in r], 2.1, 6, obj=o, dens=0.8)
    m.lathe("wire", [(0.01, 5), (15, 4.5), (17, 2.5), (17, 0), (0.01, -0.5)], 20, BLOW @ rot((1, 0, 0), 180), PLACE(0, 0, f(0) - 4), obj=o, dens=0.8)


DENTS = [(3.62, -58, 52, 9.0), (5.95, 62, 44, 7.0), (1.75, 96, 34, 5.0), (0.15, -20, 30, 4.0), (2.75, 40, 26, 3.5)]                 # where on the drum (angle, along), how wide, how deep


def dented(P):
    """Somebody has let it fall, more than once."""
    q = P.reshape(-1, 3) - V3(0, 0, AXLE)
    a, r = np.arctan2(q[:, 2], q[:, 0]), np.hypot(q[:, 0], q[:, 2])
    s = np.zeros(len(q))
    for a0, y0, wide, deep in DENTS:
        d = np.hypot(np.mod(a - a0 + math.pi, TAU) * 160 - math.pi * 160, -q[:, 1] - y0)
        s += deep * np.exp(-(d / wide) ** 2) - 0.12 * deep * np.exp(-((d - 1.35 * wide) / (0.4 * wide)) ** 2)
    s += 0.8 * fbm(q, 140, 3, 3)
    k = (1 - s * sm(120, 150, r) / np.maximum(r, 1))[:, None]
    return (np.column_stack([q[:, 0], q[:, 1], q[:, 2]]) * np.concatenate([k, np.ones_like(k), k], 1) + V3(0, 0, AXLE)).reshape(P.shape)


def fan(m, o="SM_Under25_Fan"):
    n = G.Mesh(m.cut)
    k = dict(obj=o, smooth=42)
    rows = lambda r, a, b, c: [(r, v) for v in np.linspace(a, b, c)]  # noqa: E731
    out = [(150, -150), (157, -156), (167, -155), (172, -149), (171.5, -142), (164, -138.5), (160.5, -135)] + rows(160, -130, -95, 3) + [(162.6, -91), (163.8, -87), (162.6, -83)] + rows(160, -79, 79, 11) \
        + [(162.6, 83), (163.8, 87), (162.6, 91)] + rows(160, 95, 130, 3) + [(160.5, 135), (164, 138.5), (171.5, 142), (172, 149), (167, 154), (156, 155), (149, 155.5), (147.4, 158)]
    n.lathe("shell", out, 72, BLOW, (0, 0, AXLE), dens=1.15, **k)
    n.lathe("collar", [(147.4, 157), (147.4, 196), (149.6, 199), (149.6, 203), (147.4, 206), (146.2, 209.5), (144.4, 209), (144.0, 204)], 72, BLOW, (0, 0, AXLE), dens=1.0, **k)
    n.lathe("inner", [(144.0, 204), (144.0, 154), (152, 148), (152, 60), (152, -20), (152, -100), (150, -150)], 48, BLOW, (0, 0, AXLE), dens=0.45, **k)
    for i in n.isl:
        i["P"] = dented(i["P"])
    m += n
    grille(m, o, -26.0, -152, 148)
    grille(m, o, 0.0, 165, 143.5, 6)
    # the motor behind the blades, on three arms
    m.lathe("motor", [(0.01, -30), (14, -31), (44, -36), (47, -40), (47, -116), (43, -122), (24, -126), (22, -132), (0.01, -133)][::-1], 32, BLOW, (0, 0, AXLE), obj=o, dens=0.7)
    for a in np.arange(12) * TAU / 12:
        m.box("motor", (0, 0, 0), (4, 66, 7), 1.0, rot((0, 1, 0), 90 - math.degrees(a)), at=PLACE(a, 49, -78), obj=o, dens=0.5)
    for a in (0.5, 0.5 + TAU / 3, 0.5 + 2 * TAU / 3):
        m.box("motor", (0, 0, 0), (24, 5, 106), 1.0, rot((0, 1, 0), 90 - math.degrees(a)), at=PLACE(a, 99.5, -92), obj=o, dens=0.5)
    # the frame: two hoops at the sides, bars across
    X, Y0, Z0, Z1, C, t = 217.5, 197.0, 12.5, 467.0, 62.0, 12.5
    pts = []
    for cy, cz, a0 in ((Y0 - C, Z0 + C, -90), (Y0 - C, Z1 - C, 0), (-Y0 + C, Z1 - C, 90), (-Y0 + C, Z0 + C, 180)):
        for a in np.radians(np.linspace(a0, a0 + 90, 8)):
            pts.append((cy + C * math.cos(a), cz + C * math.sin(a)))
    pts = np.array([(0, Z0)] + pts + [(0, Z0)])
    s_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    u = np.unique(np.concatenate([s_, np.linspace(0, s_[-1], 26)]))
    hoop = np.stack([np.interp(u, s_, pts[:, 0]), np.interp(u, s_, pts[:, 1])], 1)
    r = rng(4)
    for sx in (-1, 1):
        bend = 5.0 * np.exp(-(((hoop - [150, 380]) ** 2).sum(1)) / 80 ** 2) if sx > 0 else 0
        m.tube("frame", np.stack([np.full(len(hoop), sx * X) - bend, -hoop[:, 0], hoop[:, 1]], 1), t, 14, caps=False, obj=o, dens=0.95)
        for y in (-108, 108):
            m.tube("rubber", [[sx * X, -y - 34, 16], [sx * X, -y - 33, 16], [sx * X, -y + 33, 16], [sx * X, -y + 34, 16]], [13.2, 16.2, 16.2, 13.2], 12, obj=o, dens=0.8)
    for y in (-118, 118):
        for z in (Z0 + 2, Z1):
            m.tube("frame", np.linspace((-X + 6, -y, z), (X - 6, -y, z), 7), t - 1.2, 12, caps=False, obj=o, dens=0.95)
            for sx in (-1, 1):                                       # a bead of weld round each joint
                m.tube("frame", [[sx * (X - 13.5) + 0.0, -y + 12.5 * math.cos(a), z + 12.5 * math.sin(a)] for a in np.linspace(0, TAU, 13)], 2.4 + r.uniform(-0.3, 0.3), 5, caps=False, obj=o, dens=0.8)
        m.box("frame", (0, -y, 62), (150, 5, 84), 1.2, obj=o, dens=0.8)
        for sx in (-1, 1):
            m.box("frame", (sx * 60, -y, 430), (26, 5, 64), 1.2, obj=o, dens=0.8)
            m.lathe("bolt", [(0.01, 6), (6.5, 5.6), (7.4, 4.6), (7.4, 0)], 6, BLOW, (sx * 52, -y - 2.5, 88), obj=o, dens=1.0, smooth=20)
    m.tube("frame", np.linspace((0, -118, Z1 + 0.6), (0, 118, Z1 + 0.6), 7), t - 1.5, 12, caps=False, obj=o, dens=0.95)
    grip = np.linspace(-62, 62, 13)
    m.tube("rubber", np.stack([0 * grip, grip, 0 * grip + Z1 + 0.6], 1), 14.0 + 0.9 * np.cos(np.arange(13) * math.pi) * (np.abs(grip) < 60), 14, obj=o, dens=1.0)
    # the switch box on its right shoulder (seen from in front), the battery on its left
    for sx, part in ((1, "box"), (-1, "dock")):
        M = rot((0, 1, 0), sx * 45)                                  # its z looks away from the axle
        c = V3(0, 0, AXLE)
        put = lambda p: c + M @ V3(*p)                                # noqa: E731
        m.box("frame", (0, 0, 0), (118, 96, 4), 1.2, M, at=put((0, 0, 163)), obj=o, dens=0.7, skip=("-z",))
        if sx > 0:
            m.box("box", (0, 0, 0), (100, 112, 54), 5, M, at=put((0, 0, 192)), seg=3, obj=o, dens=1.5)
            m.box("plate", (0, 0, 0), (74, 78, 1.6), 0.4, M, at=put((0, 0, 219.6)), obj=o, dens=3.2, skip=("-z",))
            m.lathe("chrome", [(9.5, 0), (9.5, 3), (8.5, 4), (6, 4)], 6, M, put((0, -14, 220)), obj=o, dens=1.6, smooth=20)
            m.lathe("rubber", [(7.4, 3), (7.0, 8), (4.6, 13), (3.4, 15)], 14, M, put((0, -14, 220)), obj=o, dens=1.4)
            m.tube("chrome", [put(p) for p in ((0, -14, 232), (0, -17.0, 240), (0, -20, 249), (0, -20.6, 251))], [2.6, 3.0, 4.2, 3.0], 10, obj=o, dens=1.6)
            m.lathe("lens", [(5.2, 0), (5.2, 2.5), (3.6, 4.6), (0.01, 5.4)], 14, M, put((23, -14, 220)), obj=o, dens=1.6)
            for a, b in ((-42, -48), (42, -48), (-42, 48), (42, 48)):
                m.lathe("bolt", [(0.01, 2), (3.4, 2), (4.2, 0)], 10, M, put((a, b, 218.8)), obj=o, dens=1.4)
            m.lathe("rubber", [(11, 0), (11, 9), (8, 12), (7, 22), (5, 24)], 12, M @ rot((0, 1, 0), -90), put((-50, 30, 186)), obj=o, dens=1.0)
            P = [put((-74, 30, 186)), put((-92, 30, 187)), V3(8, 24, AXLE + 176), V3(-38, 10, AXLE + 178), V3(-74, 0, AXLE + 178), c + rot((0, 1, 0), -45) @ V3(66, 0, 177), c + rot((0, 1, 0), -45) @ V3(47, 0, 177)]
            m.tube("cable", spline(P, 22), 4.6, 9, obj=o, dens=0.9)
        else:
            m.box("box", (0, 0, 0), (92, 128, 17), 3, M, at=put((0, 0, 173)), seg=2, obj=o, dens=1.4)
            m.box("cell", (0, 0, 0), (74, 118, 14), 3, M, at=put((0, -2, 188.5)), seg=2, obj=o, dens=1.5)
            m.box("cell", (0, 0, 0), (80, 122, 44), 9, M, at=put((0, -2, 217)), seg=3, obj=o, dens=2.0)
            m.box("latch", (0, 0, 0), (30, 6, 13), 1.5, M, at=put((0, -64.4, 206)), obj=o, dens=1.8)
            for a in (-26, 26):                                       # a rubber strap goes over it: they shake loose
                q = [(-50, 178), (-47, 212), (-41, 236), (-30, 241), (0, 241.8), (30, 241), (41, 236), (47, 212), (50, 178)]
                strap(m, o, "rubber", np.array([put((x, a, z)) for x, z in spline(q, 26)]), M @ V3(0, 1, 0), 11.0, 2.6, 1.0)


def blades(m, o="SM_Under25_FanBlades"):
    """Six blades on a hub, the axle through the origin and along y. It drives the air to Unreal's +y when it is turned by a positive pitch."""
    m.lathe("hub", [(43, -24), (44, -20), (44, 14), (40, 22), (26, 27), (9, 28), (9, 31), (0.01, 32)], 36, BLOW, (0, 0, 0), obj=o, dens=0.9)
    m.lathe("hub", [(0.01, -20), (40, -20), (43, -24)], 36, BLOW, (0, 0, 0), obj=o, dens=0.4)
    for k in range(6):
        a0 = k * TAU / 6
        r = np.linspace(38, 146.5, 9)
        t = np.linspace(-0.5, 0.5, 8)
        chord = np.interp(r, [38, 100, 138, 146.5], [54, 78, 84, 70])
        turn = np.radians(np.interp(r, [38, 146.5], [44, 24]))
        A_, B_ = [], []
        for i in range(9):
            e = np.array([math.cos(a0 + 0.10 * (r[i] / 146) ** 2), 0, math.sin(a0 + 0.10 * (r[i] / 146) ** 2)])
            g = np.array([-e[2], 0, e[0]])                            # the way it turns
            c = math.cos(turn[i]) * g - math.sin(turn[i]) * np.array([0, -1.0, 0])
            nn = math.cos(turn[i]) * np.array([0, -1.0, 0]) + math.sin(turn[i]) * g
            mid = e * r[i] - nn * (0.10 * chord[i] * (4 * t[:, None] ** 2 - 1)) * -1 + c * (t[:, None] * chord[i])
            thick = 1.4 * np.sqrt(np.clip(1 - (2 * t) ** 6, 0.05, 1))[:, None]
            A_.append(mid + nn * thick)
            B_.append(mid - nn * thick)
        A_, B_ = np.array(A_), np.array(B_)
        L = np.stack([np.repeat(r[:, None], 8, 1), np.repeat(t[None, :], 9, 0), np.full((9, 8), float(k))], -1)
        UV = np.stack([np.repeat(r[:, None], 8, 1), t[None, :] * chord[:, None]], -1)
        s = np.sign(np.dot(np.cross(A_[4, 3] - A_[3, 3], A_[3, 4] - A_[3, 3]), A_[3, 3] - B_[3, 3]))
        m.grid("blade", A_, UV, L, flip=s < 0, obj=o, dens=1.0)
        m.grid("blade", B_, UV, L, flip=s > 0, obj=o, dens=0.8)
        for a, b, w in ((A_[-1], B_[-1], 0), (A_[:, 0], B_[:, 0], 1), (A_[:, -1], B_[:, -1], 2)):
            u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
            Q = np.stack([a, b], 1)
            l0 = np.stack([[L[-1], L[:, 0], L[:, -1]][w]] * 2, 1)
            want = [np.array(A_[-1, 4] - A_[-2, 4]), A_[4, 0] - A_[4, 1], A_[4, -1] - A_[4, -2]][w]
            h = len(a) // 2
            s = np.dot(np.cross(Q[h + 1, 0] - Q[h, 0], Q[h, 1] - Q[h, 0]), want)
            m.grid("blade", Q, np.stack([np.stack([u, 0 * u], 1), np.stack([u, 0 * u + 2.8], 1)], 1), l0, flip=s < 0, obj=o, dens=0.8)


def paint_fan(A):
    p, l, q = A.p, A.l, A.on
    of = A.of("SM_Under25_Fan")
    n1, n2, n3 = fbm(p, 150, 41, 4), fbm(p, 30, 42, 5), fbm(p, 4.5, 43, 4)
    x, y, z = p[:, 0], -p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.028, 0.026), 0.6)
    # yellow enamel over grey primer over steel
    ye, fr = q("shell", "collar"), q("frame")
    A.lay(ye * 1.0, np.array([0.262, 0.134, 0.010], F) * (1 + 0.07 * n1 + 0.06 * n2)[:, None], 0.60 + 0.05 * n2)
    A.lay(ye * np.clip(0.35 + 0.5 * n1, 0, 1) * 0.5, (0.205, 0.116, 0.023), 0.66)
    A.lay(q("inner") * 1.0, np.array([0.225, 0.120, 0.014], F) * (1 + 0.1 * n2)[:, None], 0.60)
    A.lay(fr * 1.0, np.array([0.024, 0.024, 0.024], F) * (1 + 0.15 * n2)[:, None], 0.50)
    edge = 1 - A.rays(24, 7.0, inner=True)                           # how near an outer edge is
    a = np.arctan2(z - AXLE, x)
    hit = np.zeros(A.k, F)
    for a0, y0, wide, deep in DENTS:
        d = np.hypot(np.mod(a - a0 + math.pi, TAU) * 160 - math.pi * 160, y - y0)
        hit = np.maximum(hit, np.exp(-(d / (wide * 0.55)) ** 2) * min(1.0, deep / 8))
    worn = sm(0.42, 0.62, 0.62 * edge + 0.40 * hit + 0.42 * n2 + 0.30 * n3 + 0.12 * n1)
    prim = sm(0.36, 0.50, 0.62 * edge + 0.40 * hit + 0.42 * n2 + 0.30 * n3 + 0.12 * n1)
    A.lay(ye * prim, (0.150, 0.150, 0.142), 0.70)
    A.h -= (ye | fr) * 0.16 * prim
    w = (ye | fr) * worn
    A.lay(w, np.array([0.150, 0.145, 0.138], F) * (1 + 0.2 * n3)[:, None], 0.48, 0.75)
    ru = w * sm(-0.25, 0.30, fbm(p, 16, 44, 4) + 0.4 * n1)
    A.lay(ru * 0.9, np.array([0.092, 0.040, 0.018], F) * (1 + 0.45 * n3)[:, None], 0.80, 0.05)
    A.h += ru * 0.12 * n3
    run = fbm(np.stack([x, y, z / 9], 1), 13, 45, 4)                 # rust that has run down from it
    A.lay(ye * A.blur(ru, 9) * sm(-0.1, 0.4, run) * 0.7, (0.120, 0.055, 0.020), 0.7)
    sc = A.lines(6, 700, (5, 70), 1.0, 0.2)
    A.lay((ye | fr) * sc * np.clip(0.5 + n1, 0, 1) * 0.55, (0.210, 0.200, 0.180), 0.6)
    A.h -= (ye | fr) * sc * 0.05
    # galvanised wire, the motor, rubber, plastic
    g = q("wire")
    A.lay(g * 1.0, np.array([0.260, 0.262, 0.255], F) * (1 + 0.15 * n2)[:, None], 0.50, 0.75)
    A.lay(g * sm(0.02, 0.35, n2 + 0.4 * n3) * 0.8, np.array([0.105, 0.050, 0.024], F) * (1 + 0.4 * n3)[:, None], 0.80, 0.05)
    A.lay(q("motor") * 1.0, np.array([0.050, 0.052, 0.054], F) * (1 + 0.2 * n2)[:, None], 0.60, 0.1)
    A.lay(q("rubber", "cable") * 1.0, np.array([0.017, 0.017, 0.017], F) * (1 + 0.2 * n2)[:, None], 0.84)
    A.lay(q("box") * 1.0, np.array([0.030, 0.031, 0.033], F) * (1 + 0.1 * n2)[:, None], 0.60)
    A.lay(q("cell") * 1.0, np.array([0.020, 0.020, 0.021], F) * (1 + 0.1 * n2)[:, None], 0.56)
    A.h += q("box", "cell") * 0.05 * fbm(p, 1.6, 46, 2)
    A.lay(q("latch") * 1.0, (0.170, 0.026, 0.013), 0.55)
    A.lay(q("chrome", "bolt") * 1.0, np.array([0.340, 0.335, 0.320], F) * (1 + 0.1 * n2)[:, None], 0.38, 0.85)
    A.lay(q("bolt") * sm(-0.1, 0.4, n2 + 0.3 * n3) * 0.7, (0.100, 0.048, 0.022), 0.78, 0.1)
    A.lay(q("lens") * 1.0, (0.070, 0.012, 0.008), 0.36)                # out
    # the blades: grey plastic, nicked in front, brown with dust where the air has left it
    b = q("blade", "hub")
    A.lay(b * 1.0, np.array([0.105, 0.108, 0.108], F) * (1 + 0.08 * n2)[:, None], 0.55)
    lead = q("blade") * sm(0.30, 0.5, l[:, 1])
    A.lay(lead * np.clip(0.65 + 0.7 * n2 + 0.4 * n3, 0, 1) * 0.75, np.array([0.105, 0.080, 0.054], F) * (1 + 0.3 * n3)[:, None], 0.9)
    A.lay(b * np.clip(0.30 + 0.7 * n2 + 0.3 * n1, 0, 1) * 0.55, (0.090, 0.068, 0.046), 0.88)
    # plate
    im = np.zeros((int(78 * 14), int(74 * 14)), F)
    for t, u, v, s in (("VENT 2", 37, 17.5, 13.0), ("ON", 37, 35.0, 8.0), ("OFF", 37, 74.0, 8.0), ("LOW", 60, 63.0, 5.0)):
        words(im, 14, t, u, v, s, BOLD)
    pl = q("plate")
    A.lay(pl * 1.0, np.array([0.300, 0.300, 0.290], F) * (1 + 0.05 * n2)[:, None], 0.45, 0.6)
    A.lay(pl * read(im, 14, l[:, 0] + 37, 39 - l[:, 1]) * np.clip(0.95 + 0.4 * n3, 0, 1), (0.018, 0.018, 0.018), 0.6, 0.0)
    fra = np.maximum(np.abs(l[:, 0]) / 37, np.abs(l[:, 1]) / 39)
    A.lay(pl * np.exp(-((fra - 0.94) / 0.012) ** 2), (0.018, 0.018, 0.018), 0.6, 0.0)
    # on the drum: the name in black spray, and an arrow that says which way it blows
    im = np.zeros((int(120 * 5), int(240 * 5)), F)
    words(im, 5, "VENT 2", 120, 78, 62, BOLD, gap=4)
    import cv2
    cv2.fillPoly(im, [np.int32(np.array([[60, 98], [150, 98], [150, 90], [180, 102], [150, 114], [150, 106], [60, 106]]) * 5)], 1.0)
    for u in (43, 95.5, 146, 192):
        im[:int(84 * 5), int(u * 5):int((u + 2.6) * 5)] = 0
    sh = q("shell")
    for a0, sign in ((math.radians(14), 1), (math.radians(166), -1)):
        d = np.mod(a - a0 + math.pi, TAU) - math.pi
        k = np.where(sh & (np.abs(d) < 0.5) & (np.abs(y) < 120))[0]
        w_ = np.zeros(A.k, F)
        v = 62 - sign * d[k] * 160
        w_[k] = np.where(v < 84, read(im, 5, 120 - sign * y[k], np.minimum(v, 84)), read(im, 5, 120 + y[k], np.maximum(v, 85)))    # the words for whoever stands there, the arrow for the air
        A.lay(w_ * np.clip(0.9 + 0.5 * n3, 0, 1) * (1 - 0.9 * prim) * 0.92, (0.016, 0.016, 0.016), 0.6)
    im = np.zeros((int(44 * 10), int(118 * 10)), F)                  # the battery: volts, ampere-hours, four small windows
    words(im, 10, "18 V", 32, 19, 15, BOLD)
    words(im, 10, "5.0 Ah", 86, 18, 9, BOLD)
    for i in range(4):
        cv2.rectangle(im, (int((22 + 20 * i) * 10), 290), (int((34 + 20 * i) * 10), 340), 0.8, -1)
    c = q("cell") & (A.n[:, 0] * -0.707 + A.n[:, 2] * 0.707 > 0.8)
    A.lay(c * read(im, 10, 59 + l[:, 1], 22 + l[:, 0]) * 0.9, (0.420, 0.420, 0.400), 0.6)
    st = q("cell") & (np.abs(l[:, 2] - 4) < 3) & (np.abs(A.n[:, 0] * -0.707 + A.n[:, 2] * 0.707) < 0.3)
    A.lay(st * 0.9, (0.170, 0.026, 0.013), 0.58)
    # a yard, a van, a mine: dust on top, mud from below, dark in the corners
    up = A.n[:, 2]
    smear = fbm(p * np.array([1, 0.45, 1], F), 90, 49, 5, 0.6)          # it has been carried and dragged by dirty hands
    A.lay(ye * sm(0.05, 0.42, smear + 0.16 * sm(360, 90, z) + 0.03) * np.clip(0.6 + 0.6 * n3, 0, 1) * 0.60, MUD * 1.8 + OCHRE * 0.15, 0.76, 0.0)
    A.lay(sm(0.70, 0.25, A.ao + 0.14 * n2) * 0.75, (0.030, 0.024, 0.017), 0.9, 0.0)
    A.lay(sm(0.35, 0.95, up) * np.clip(0.30 + 0.5 * n2 + 0.35 * n3, 0, 1) * 0.55 * of, ROCKDUST * (0.60 + 0.16 * n3)[:, None], 0.92, 0.0)
    line = 78 + 46 * n1 + 24 * n2 + 6 * n3
    m = of * sm(5, -7, z - line) * np.clip(0.72 + 0.6 * n2 + 0.3 * sm(80, 0, z), 0, 1)
    A.lay(m, MUD * (1.15 + 0.35 * n3 + 0.25 * n2)[:, None], 0.62, 0.0)
    A.h += m * (0.35 + 0.5 * n2 + 0.4 * n3)
    A.lay(of * np.exp(-((z - line - 2) / 4.0) ** 2) * 0.55, OCHRE * 0.9, 0.85, 0.0)
    for size, seed, reach in ((17.0, 47, 0.30), (7.0, 48, 0.36)):
        c = cells(p + (n3 * size * 0.22)[:, None], size, seed)
        r_ = np.clip(n1 * 1.0 + 0.8 * sm(330, 60, z) - 0.15, 0, 1) * reach * (0.45 + 1.1 * np.mod(c[2] * 7.31, 1.0))
        A.lay(of * sm(r_, r_ * 0.55, c[0]) * (r_ > 0.05) * 0.85, MUD * (1.25 + 0.3 * n3)[:, None], 0.68, 0.0)
    A.r = np.clip(A.r, 0.34, 1)


GROUPS = {"Duct": (ducts, paint_ducts, 4096, 2048, 60.0, 1005), "Fan": (lambda m: (fan(m), blades(m)), paint_fan, 2048, 2048, 60.0, 620)}
