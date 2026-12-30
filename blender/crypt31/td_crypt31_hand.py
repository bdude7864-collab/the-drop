"""THE DROP - mission 3.1: what is held in the hand, 40 cm from the eye: the strip of tissue, the club hammer, the cordless drill, the bolt with its hanger, the crowbar.
td_crypt31_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm, unit
from td_garage_lib import cells, smin
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
DUST = np.array([0.300, 0.275, 0.230], F)                            # what comes out of the holes: rock flour
GRIME = np.array([0.060, 0.050, 0.038], F)


# ------------------------------------------------------------------ tissue
def tissue(m, o="SM_Crypt31_Paper"):
    """15 x 140, standing on the origin along +z, its flat sides along x. One sheet: the material lights it from both sides and bends it."""
    u, v = np.linspace(-1, 1, 11), np.linspace(0, 1, 71)
    U, V = np.meshgrid(u, v, indexing="ij")
    S = np.stack([U * 7.5, 0 * U, V * 140], -1).reshape(-1, 3)
    n = lambda c, s: fbm(S, c, s, 3).reshape(U.shape)                # noqa: E731
    crease = 1.5 * (1 - np.abs(n(16, 3))) ** 5 + 1.3 * n(26, 4) + 0.35 * n(6, 5)
    P = np.stack([crease - crease.mean() + 0.9 * np.sin(V * 5.0) * U, U * (7.5 + 0.35 * n(9, 6)), V * 140 + (V > 0.99) * (1.6 * n(5, 7) - 0.8)], -1)
    P[..., 0] -= P[5, 0, 0] * np.exp(-V * 9)
    m.grid("paper", P, np.stack([U * 7.5, V * 140], -1), np.stack([U * 7.5, V * 140, 0 * U], -1), obj=o)


def paint_tissue(A):
    l = A.l
    x, y = l[:, 0], l[:, 1]
    Q = np.stack([x, y, 0 * x], 1).astype(F)
    n1, n2, n3 = fbm(Q, 30, 1, 4), fbm(Q, 7, 2, 4), fbm(Q * np.array([1, 0.25, 1], F), 0.7, 3, 3)
    A.lay(np.ones(A.k), np.array([0.118, 0.110, 0.094], F) * (1 + 0.07 * n1 + 0.09 * n2 + 0.12 * n3)[:, None], 0.86)
    crease = sm(0.055, 0.0, np.abs(fbm(Q, 15, 4, 4))) + 0.6 * sm(0.045, 0.0, np.abs(fbm(Q, 7, 5, 3)))
    A.lay(crease * 0.40, (0.074, 0.068, 0.056), 0.86)
    A.h += 0.22 * crease + 0.03 * n3
    A.lay(sm(0.05, 0.5, n1 + 0.5 * n2) * 0.30, (0.080, 0.071, 0.055), 0.86)                               # it has been in a pocket
    A.lay(sm(46, 0, y + 9 * n1) * np.clip(0.55 + 0.9 * n2, 0, 1) * 0.60, (0.062, 0.052, 0.037), 0.86)      # where fingers held it, again and again
    for cx, cy, a, b, turn, much, seed in ((-0.8, 13.0, 6.6, 9.4, 6, 0.95, 3), (3.6, 30.0, 5.6, 8.4, -14, 0.70, 5), (-4.6, 40.0, 5.0, 7.6, 20, 0.50, 7)):
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        u, v = (c * (x - cx) + q * (y - cy)) / a, (-q * (x - cx) + c * (y - cy)) / b
        d = np.hypot(u, v)
        w = fbm(Q, 9, 10 + seed, 3)
        ridge = 0.5 + 0.5 * np.sin(TAU * np.hypot(u * a + 1.6 * w, (v + 0.55) * b * 0.62) / 0.60 + 9.0 * w)
        A.lay(sm(1.05, 0.70, d + 0.22 * n2 + 0.12 * w) * (0.55 + 0.45 * ridge) * np.clip(0.55 + 1.5 * fbm(Q, 4, 20 + seed, 3) + 0.5 * n3, 0, 1) * much, (0.030, 0.024, 0.016), 0.86)


# ------------------------------------------------------------------ shapes
def ring_of(th, faces, p=26.0):
    """How far a many-sided bar reaches in each direction. faces: (its direction, how far it lies from the middle), each by row or one number."""
    inv = 0
    for a, h in faces:
        inv = inv + (np.clip(np.cos(th - a), 0, None) / np.maximum(h, 1e-3)) ** p
    return inv ** (-1 / p)


def bar(m, part, o, path, faces, n=48, up=(0, 0, 1), p=26.0, more=None, ends=(True, True), swell=1.5, **k):
    """A bar along a path whose section changes. faces: function of the row -> [(angle, distance)], the angle counted from `side` = up x along towards up."""
    P = np.asarray(path, float)
    T = unit(np.gradient(P, axis=0))
    U = np.broadcast_to(np.asarray(up, float), P.shape)
    S = unit(np.cross(U, T))
    U = np.cross(T, S)
    th = np.linspace(0, TAU, n + 1)
    R = np.stack([ring_of(th, faces(i), p) for i in range(len(P))])
    X = P[:, None] + R[..., None] * (np.cos(th)[None, :, None] * S[:, None] + np.sin(th)[None, :, None] * U[:, None])
    if more is not None:
        X = more(X, th, R, T)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X[len(P) // 2], axis=0), axis=1))])
    L = np.stack([np.broadcast_to(s[:, None], R.shape), np.broadcast_to(th[None], R.shape), R], -1)
    m.grid(part, X, np.stack([np.broadcast_to(s[:, None], R.shape), np.broadcast_to(around[None], R.shape)], -1), L, flip=False, obj=o, **k)
    for e, sg in ((0, -1), (-1, 1)):
        if not ends[e]:
            continue
        c = X[e][:-1].mean(0)
        q = np.linspace(1, 0, 6)
        D = c + (X[e][None] - c) * q[:, None, None] + T[e] * sg * swell * (1 - q[:, None, None] ** 2)
        uv = np.stack([((D - c) @ S[e]) * sg, (D - c) @ U[e]], -1)
        m.grid(part + ("_a" if e == 0 else "_z"), D, uv, np.stack([(D - c) @ S[e], (D - c) @ U[e], 0 * D[..., 0]], -1), flip=sg < 0, obj=o, **k)


def block(P, c, h, r):
    """How far from a box with round edges."""
    q = np.abs(P - np.asarray(c, F)) - np.asarray(h, F) + r
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


# ------------------------------------------------------------------ the club hammer
def handle_x(z):
    return 6.0 * np.clip(z / 220.0, 0, 1.2) ** 2


def hammer(m, o="SM_Crypt31_Hammer"):
    """The fist is the origin, the handle stands along z, the middle of the striking face is at x = 70, z = 220. A head of 1.8 kg, an ash handle, the grip wound with cloth tape."""
    x = np.concatenate([[-57.0, -56.4, -55.0, -52.5, -48], np.linspace(-41, -26, 5), np.linspace(-20, 32, 14), np.linspace(38, 54, 5), [61, 65.6, 68.2, 69.4, 70.0]])
    d = np.minimum(x + 57.0, 70.0 - x)                               # how far from the nearer face
    h = np.interp(d, [0, 0.8, 2.4, 6, 14, 30], [19.6, 20.9, 22.0, 22.8, 23.2, 23.4])
    c = np.interp(d, [0, 0.8, 2.4, 6, 14, 24, 33], [20.6, 22.0, 23.2, 24.0, 24.8, 27.5, 31.0])
    path = np.stack([x, 0 * x, 220 + 0 * x], 1)

    def beaten(X, th, R, T):
        Q = X.reshape(-1, 3)
        n = fbm(Q, 9, 5, 3).reshape(R.shape)
        e = np.exp(-(d / 5.0) ** 2)[:, None]
        X = X + (X - path[:, None]) * (0.045 * e * np.clip(n + 0.25, 0, 1) - 0.10 * e * sm(0.25, 0.6, fbm(Q, 7, 6, 3).reshape(R.shape)))[..., None]             # its edges are mushroomed, and in places they have chipped off
        return X + 0.35 * n[..., None] * unit(X - path[:, None])
    bar(m, "steel", o, path, lambda i: [(a * PI / 2, h[i]) for a in range(4)] + [((a + 0.5) * PI / 2, c[i]) for a in range(4)], 64, more=beaten, p=30, swell=1.4, dens=1.25)
    z = np.concatenate([np.linspace(-66, -40, 8), np.linspace(-34, 190, 44), [194, 197, 200, 243, 246.5, 247.5]])
    a = np.interp(z, [-66, -60, -48, -30, 10, 55, 100, 150, 197, 248], [17.5, 21.5, 20.5, 17.8, 18.6, 17.0, 15.0, 14.5, 15.6, 14.8])
    b = np.interp(z, [-66, -60, -48, -30, 10, 55, 100, 150, 197, 248], [14.0, 17.0, 16.0, 13.8, 14.6, 13.6, 12.0, 11.6, 12.0, 11.0])
    path2 = np.stack([handle_x(z), 0 * z, z], 1)

    def worn(X, th, R, T):
        Q = X.reshape(-1, 3)
        return X + (0.35 * fbm(Q, 26, 8, 3).reshape(R.shape) - 1.3 * np.exp(-((z - 186) / 9.0) ** 2)[:, None] * sm(0.0, 0.7, np.cos(th))[None] * (0.7 + fbm(Q, 5, 9, 3).reshape(R.shape)))[..., None] * unit(X - path2[:, None])      # where he missed
    bar(m, "ash", o, path2, lambda i: [(j * TAU / 16, a[i] * b[i] / math.hypot(b[i] * math.cos(j * TAU / 16), a[i] * math.sin(j * TAU / 16))) for j in range(16)], 48, up=(0, 1, 0), more=worn, p=40, swell=1.8, dens=1.0)
    m.box("wedge", (handle_x(247), 0, 247.0), (24, 2.2, 5.0), 0.5, obj=o, dens=1.5)
    q = np.concatenate([[-47.0, -46.6], np.linspace(-44, 54, 40), [56.6, 57.0]])                                                       # the tape: a coat over the grip, its edges run round it like a thread
    on = np.interp(q, [-47, -46.4, 56.4, 57], [0.1, 1.05, 1.05, 0.1])
    a2, b2 = np.interp(q, z, a) + on, np.interp(q, z, b) + on
    path3 = np.stack([handle_x(q), 0 * q, q], 1)

    def wound(X, th, R, T):
        lap = np.mod(q[:, None] / 13.0 + th[None] / TAU, 1)
        Q = X.reshape(-1, 3)
        return X + (0.55 * lap + 0.30 * fbm(Q, 12, 12, 3).reshape(R.shape))[..., None] * unit(X - path3[:, None])
    bar(m, "tape", o, path3, lambda i: [(j * TAU / 16, a2[i] * b2[i] / math.hypot(b2[i] * math.cos(j * TAU / 16), a2[i] * math.sin(j * TAU / 16))) for j in range(16)], 64, up=(0, 1, 0), more=wound, p=40, ends=(False, False), dens=1.35)


def paint_hammer(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 42, 1, 4), fbm(p, 9, 2, 5), fbm(p, 1.6, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    st = q("steel", "steel_a", "steel_z", "wedge")
    face = q("steel_a", "steel_z") | (q("steel") & (np.minimum(p[:, 0] + 57, 70 - p[:, 0]) < 1.2))
    d = np.minimum(p[:, 0] + 57, 70 - p[:, 0])
    A.lay(st * 1.0, np.array([0.058, 0.052, 0.047], F) * (1 + 0.14 * n1 + 0.16 * n2 + 0.12 * n3)[:, None], 0.58, 0.35)                    # black from the forge
    paint = st * sm(9, 15, d) * sm(0.22, -0.02, n2 + 0.6 * n1 - 0.02) * sm(24.6, 22.0, np.maximum(np.abs(p[:, 1]), np.abs(p[:, 2] - 220)) + 1.5 * n2)
    A.lay(paint * 0.95, np.array([0.150, 0.022, 0.014], F) * (1 + 0.10 * n1 + 0.10 * n3)[:, None], 0.52, 0.0)
    A.h += paint * 0.10
    rust = st * sm(0.12, 0.42, fbm(p, 15, 4, 5, 0.6) + 0.25 * n3 - 0.06 * paint)
    A.lay(rust * 0.8, np.array([0.078, 0.040, 0.022], F) * (1 + 0.35 * n3)[:, None], 0.82, 0.05)
    A.h += rust * 0.12 * n3
    sc = A.lines(5, 500, (3, 30), 1.0, 0.25)
    bright = st * np.clip(np.maximum(face * (0.72 + 0.6 * n2), sm(7, 1.5, d) * (0.55 + 0.9 * n2)), 0, 1)
    A.lay(bright * 0.85, np.array([0.265, 0.262, 0.255], F) * (1 + 0.12 * n3 + 0.10 * n2)[:, None], 0.40, 0.5)
    dent = np.zeros(A.k, F)
    r = rng(7)
    for sx in (-57.0, 70.0):                                         # a thousand blows
        for _ in range(46):
            c, R = r.normal(0, 9.0, 2), r.uniform(1.4, 5.0)
            q_ = face & (np.abs(p[:, 0] - sx) < 3)
            dent += q_ * np.maximum(0, 1 - ((p[:, 1] - c[0]) ** 2 + (p[:, 2] - 220 - c[1]) ** 2) / R ** 2) * r.uniform(0.1, 0.45)
    A.h -= dent
    A.lay(st * sc * 0.5, (0.300, 0.298, 0.290), 0.38, 0.5)
    w = q("ash", "ash_a", "ash_z")
    z = p[:, 2]
    g = fbm(p * np.array([1, 1, 0.045], F), 2.6, 11, 4, 0.6)
    A.lay(w * 1.0, np.array([0.205, 0.130, 0.068], F) * (1 + 0.22 * g + 0.10 * n1)[:, None], 0.62, 0.0)
    A.h += w * 0.10 * g
    A.lay(w * sm(0.25, 0.6, g) * 0.45, (0.090, 0.050, 0.025), 0.66, 0.0)
    A.lay(w * np.clip(0.35 + 0.5 * n1 + 0.45 * sm(110, 50, z) + 0.5 * sm(-44, -58, z), 0, 1) * 0.62, (0.060, 0.038, 0.022), 0.50, 0.0)       # hands
    A.lay(w * sm(168, 194, z) * np.clip(0.4 + 1.2 * n2, 0, 1) * 0.7, (0.052, 0.040, 0.030), 0.8, 0.0)
    t = q("tape")
    lap = np.mod(z / 13.0 + l[:, 1] / TAU, 1)
    torn = np.exp(-((z - 52.0 - 2.2 * n2 - 1.5 * np.sin(l[:, 1])) / 0.5) ** 2) * t             # where its end was torn off
    A.lay(torn * 0.7, DUST * 0.4, 0.9)
    A.h -= torn * 0.3
    weave = np.sin(z * TAU / 0.85) * np.sin(l[:, 1] * 15.0 * TAU / 0.95)
    A.lay(t * 1.0, np.array([0.022, 0.022, 0.023], F) * (1 + 0.25 * weave + 0.15 * n2)[:, None], 0.78, 0.0)
    A.h += t * (0.06 * weave + 0.10 * n2 - 0.35 * np.exp(-(np.minimum(lap, 1 - lap) / 0.035) ** 2))
    A.lay(t * np.exp(-(np.minimum(lap, 1 - lap) / 0.07) ** 2) * (0.5 + 0.8 * n1) * 0.7, DUST * 0.55, 0.9, 0.0)                          # flour has settled along its edges
    A.lay(t * sm(0.05, 0.5, n1 + 0.4 * n2) * 0.45, (0.050, 0.047, 0.042), 0.55, 0.0)
    A.lay((st * 0.45 + w * 1.0) * sm(0.10, 0.55, n1 + 0.5 * n2) * 0.34, DUST * 0.75, 0.88, 0.0)
    A.lay(sm(0.60, 0.20, A.ao) * 0.7, GRIME * 0.6, 0.88, 0.0)
    A.c *= 0.60                                                      # his lamp is an arm's length away from it
    A.r = np.clip(A.r, 0.34, 1)


# ------------------------------------------------------------------ the drill
def housing(P):
    """The body of the machine without battery, trigger and chuck."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    r = np.interp(x, [-345, -322, -260, -214, -200, -182, -178], [30.0, 32.5, 32.5, 31.0, 28.5, 27.0, 25.5])
    barrel = np.maximum(np.hypot(y * 1.03, (z - 1.0) * 0.97) - r, np.maximum(x + 176.0, -340.0 - x))
    barrel = np.where(x < -318, np.hypot(np.maximum(barrel + 14, 0), np.maximum(-326 - x, 0)) - 14, barrel)
    t = np.clip((-z - 20) / 120.0, 0, 1)
    cx = -286.0 - 13.0 * t + 4.0 * np.sin(t * PI)
    grip = block(np.stack([x - cx, y, z], 1), (0, 0, -82), (np.float32(20.5), np.float32(16.5), np.float32(68)), 13.0) + 1.2 * np.sin(t * PI * 1.0) - 1.0
    foot = block(P, (-292, 0, -151), (56, 35, 12), 9.0)
    f = smin(barrel, grip, 16.0)
    f = smin(f, foot, 14.0)
    guard = np.hypot((x + 256) / 1.0, (z + 50) / 1.6) - 15.5         # room for the finger
    f = np.maximum(f, -np.where((z < -30) & (z > -76), np.maximum(guard, np.abs(y) - 60), 9.0))
    return f


def rubber(p):
    """Where the grip is covered with rubber: more than nothing."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    back = -268 - 0.10 * (z + 30) + 12 * np.sin((z + 20) / 38.0) - x
    return np.where(z < -132, -1.0, np.where(z < 14, back, np.minimum(back - 0.9 * (z - 14), 26 - z)))


def drill(m, o="SM_Crypt31_Drill"):
    """A cordless hammer drill nobody sells. The tip of its 10 mm bit is the origin, the bit points along +x, the machine lies behind it, its grip points down."""
    k = dict(obj=o)
    s = np.concatenate([np.linspace(-124, -9, 70), [-7.5, -6]])       # the bit: two flutes that wind back
    th = np.linspace(0, TAU, 41)
    S_, T_ = np.meshgrid(s, th, indexing="ij")
    tw = T_ - S_ * TAU / 27.0
    groove = np.clip(np.cos(2 * tw), 0, 1) ** 0.7 * sm(-112, -100, S_)
    R_ = 4.85 - 1.75 * groove
    P = np.stack([S_, R_ * np.cos(T_), R_ * np.sin(T_)], -1)
    m.grid("bit", P, np.stack([S_, T_ * 4.8], -1), np.stack([S_, T_, groove], -1), obj=o, dens=1.9, smooth=60)
    c = np.array([[-7, -5.15], [-2.2, -5.15], [0, 0], [-2.2, 5.15], [-7, 5.15]])                                                       # its hard-metal edge
    for sg in (-1, 1):
        V = np.column_stack([c[:, 0], c[:, 1], np.full(5, sg * 1.25)])
        T = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])
        m.add("edge", V, T if sg < 0 else T[:, ::-1], c, dens=2.0, **k)
    m.lathe("bit", [(4.6, -6.2), (4.3, -5.2), (0.01, -1.4)], 24, rot((0, 1, 0), 90), (0, 0, 0), dens=1.8, **k)
    for a, b in zip(range(4), range(1, 5)):
        V = np.array([[*c[a], -1.25], [*c[b], -1.25], [*c[b], 1.25], [*c[a], 1.25]])
        m.add("edge", V, np.array([[0, 2, 1], [0, 3, 2]]), np.array([[0, 0], [6, 0], [6, 2.5], [0, 2.5]]), dens=1.6, **k)
    E_ = rot((0, 1, 0), 90)                                          # what is turned: z of the lathe becomes x
    ribs = lambda t: 0.012 * np.clip(np.sin(t * 18), -0.3, 1)         # noqa: E731
    m.lathe("chuck", [(6.2, -103), (10.5, -102.6), (13.5, -104), (18.6, -113), (20.0, -118), (20.6, -124)], 96, E_, (0, 0, 0), dens=1.2, smooth=40, **k)
    m.lathe("chuck", [(20.6, -124), (21.4, -125), (21.6, -128), (21.6, -148), (21.2, -151), (20.2, -152)], 144, E_, (0, 0, 0), wob=ribs, dens=1.2, smooth=40, **k)
    m.lathe("chuck", [(20.2, -152), (18.2, -153), (18.2, -157), (24.6, -157.6)], 72, E_, (0, 0, 0), dens=1.0, smooth=40, **k)
    m.lathe("dial", [(24.6, -157.6), (25.8, -158.6), (26.2, -161), (26.2, -166.5), (25.4, -167.5), (25.4, -169), (26.6, -170), (26.6, -177), (25.8, -178)], 120, E_, (0, 0, 0), wob=lambda t: 0.007 * np.sin(t * 30), dens=1.3, smooth=40, **k)
    m.tube("chuck", [[-106, 0, 0], [-100.5, 0, 0]], 6.6, 24, dens=1.2, **k)
    m.soft("case", housing, (-346, -40, -168), (-172, 40, 40), 1.55, 9000, dens=1.0, whole=True, **k)
    x0, x1 = -352.0, -228.0                                          # the battery, slid on from behind
    m.box("pack", ((x0 + x1) / 2, 0, -188), (x1 - x0, 74, 46), 6.0, seg=3, n=(4, 3, 2), dens=1.0, **k)
    m.box("pack", ((x0 + x1) / 2 + 4, 0, -164.5), (x1 - x0 - 16, 62, 6), 1.5, dens=0.7, skip=("z", "-z"), **k)
    for sg in (-1, 1):
        m.box("latch", (-248, sg * 36.6, -183), (17, 4.5, 13), 1.6, dens=1.2, **k)
        m.box("latch", (-272, sg * 17.0, -24.5), (13, 3.0, 9), 1.4, dens=1.2, **k)                                                    # left or right
        for x, z in ((-196, 14), (-244, 25), (-330, 14), (-290, -112), (-243, -152), (-339, -152)):                                  # screws
            y = 40.0
            while housing(np.array([[x, sg * y, z]], F))[0] > 0 and y > 5:
                y -= 0.25
            if sg < 0:
                m.lathe("screw", [(4.4, -2.0), (4.3, 0.5), (3.6, 0.9), (0.01, 0.9)], 18, rot((1, 0, 0), 90), V3(x, -y, z), obj=o, dens=1.4)
    f = lambda P: np.maximum(block(P, (-268.5, 0, -47), (9, 7.6, 17), 5.0), 6.2 - np.hypot(P[:, 0] + 252.0, (P[:, 2] + 50) * 0.62))      # noqa: E731
    m.soft("trigger", f, (-282, -10, -68), (-254, 10, -28), 0.9, 900, dens=1.3, **k)
    m.box("lamp", (-236.0, 0, -147.0), (4, 13, 5.5), 1.5, rot((0, 1, 0), 24), obj=o, dens=1.4)


def paint_drill(A):
    p, l, q = A.p, A.l, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 60, 1, 4), fbm(p, 12, 2, 5), fbm(p, 1.7, 3, 4)
    A.lay(np.ones(A.k), (0.03, 0.03, 0.03), 0.6)
    c = q("case")
    A.lay(c * 1.0, np.array([0.046, 0.070, 0.082], F) * (1 + 0.05 * n1 + 0.04 * n3)[:, None], 0.56)                                      # a dull blue-green shell
    A.h += c * 0.05 * n3
    gear = c & (x > -214 + 5 * np.sin(z / 16.0))
    A.lay(gear * 1.0, np.array([0.070, 0.070, 0.070], F) * (1 + 0.08 * n2)[:, None], 0.55, 0.15)
    A.lay(c * np.exp(-((x + 214 - 5 * np.sin(z / 16.0)) / 0.55) ** 2) * 0.9, (0.008, 0.008, 0.008), 0.8)
    A.h -= c * 0.7 * np.exp(-((x + 214 - 5 * np.sin(z / 16.0)) / 0.7) ** 2)
    g = rubber(p) * c
    ru = (g > 0) & c
    A.lay(ru * 1.0, np.array([0.018, 0.018, 0.018], F) * (1 + 0.15 * n3)[:, None], 0.84)
    dots = cells(p, 3.4, 5, 0.35)[0]
    A.h += ru * (0.45 * sm(0.42, 0.25, dots) * (z < -20))
    A.lay(c * np.exp(-(g / 0.6) ** 2) * (z > -131) * 0.85, (0.008, 0.008, 0.008), 0.8)
    A.h -= c * 0.7 * np.exp(-(g / 0.8) ** 2) * (z > -131)
    seam = c * np.exp(-(y / 0.35) ** 2)                              # its two halves
    A.lay(seam * 0.8, (0.010, 0.010, 0.010), 0.8)
    A.h -= seam * 0.5
    vent = c & (np.abs(y) > 17) & (x > -334) & (x < -282) & (np.abs(z - 4) < 15) & (np.mod(x + 334, 6.5) < 2.7)
    A.lay(vent * 1.0, (0.004, 0.004, 0.004), 0.9)
    A.h -= vent * 1.6
    k_ = c & (y < -10)                                               # a strip of white tape with somebody's hand on it, on the side one sees
    T = k_ & (x > -276) & (x < -221) & (np.abs(z - 9 - 0.03 * (x + 250)) < 8.0)
    A.lay(T * 0.96, np.array([0.330, 0.315, 0.265], F) * (1 + 0.05 * n2)[:, None], 0.72)
    A.h += T * 0.15
    im = np.zeros((int(18 * 26), int(58 * 26)), F)
    pencil(im, 26, "10 mm  WALL", 4, 12.2, 7.2, 12, 0.75, 1.0, gap=0.10)
    j = np.where(T)[0]
    w = np.zeros(A.k, F)
    w[j] = read(im, 26, x[j] + 277.5, 9 - (z[j] - 9 - 0.03 * (x[j] + 250)))
    A.lay(w * 0.93, (0.020, 0.020, 0.030), 0.6)
    for nm, col, ro in (("pack", (0.020, 0.020, 0.021), 0.60), ("latch", (0.028, 0.028, 0.029), 0.56), ("trigger", (0.022, 0.022, 0.022), 0.60), ("dial", (0.024, 0.024, 0.025), 0.60)):
        A.lay(q(nm) * 1.0, np.array(col, F) * (1 + 0.10 * n2 + 0.08 * n3)[:, None], ro)
    lab = q("pack") & (y < -36.5) & (np.abs(x + 296) < 40) & (np.abs(z + 189) < 13)
    A.lay(lab * 1.0, np.array([0.075, 0.075, 0.074], F) * (1 + 0.04 * n2)[:, None], 0.5)
    im = np.zeros((int(26 * 20), int(80 * 20)), F)
    words(im, 20, "18 V", 23, 17.5, 15.0, FIRA % "Bold")
    words(im, 20, "4.0 Ah", 60, 13.0, 8.0, FIRA % "Medium")
    words(im, 20, "Li-Ion  72 Wh", 60, 20.0, 4.6, FIRA % "Medium")
    j = np.where(lab)[0]
    w = np.zeros(A.k, F)
    w[j] = read(im, 20, x[j] + 336, -176 - z[j])
    A.lay(w * 0.9, (0.360, 0.355, 0.340), 0.5)
    im = np.zeros((int(20 * 10), int(170 * 10)), F)                  # numbers round the dial
    for i in range(20):
        words(im, 10, str(i + 1), 4.2 + 8.23 * i, 9.0, 6.0, FIRA % "Medium")
    j = np.where(q("dial") & (x < -169.8))[0]
    w = np.zeros(A.k, F)
    w[j] = read(im, 10, np.mod(np.arctan2(-y[j], z[j]) / TAU, 1) * 164.6, -169.5 - x[j] + 1.5)
    A.lay(w * 0.85, (0.330, 0.325, 0.310), 0.55)
    ch = q("chuck")
    A.lay(ch * 1.0, np.array([0.030, 0.030, 0.031], F) * (1 + 0.10 * n2)[:, None], 0.50, 0.15)
    nose = ch & (x > -118)
    A.lay(nose * 1.0, np.array([0.150, 0.148, 0.142], F) * (1 + 0.12 * n2)[:, None], 0.48, 0.45)
    jaw = nose & (np.hypot(y, z) < 13) & (np.min([np.abs(np.mod(np.arctan2(y, z) - a + PI, TAU) - PI) for a in (0.4, 0.4 + TAU / 3, 0.4 + 2 * TAU / 3)], 0) * np.hypot(y, z) < 2.4)
    A.lay(jaw * 0.8, (0.045, 0.043, 0.040), 0.6, 0.3)
    A.h -= jaw * 0.6
    b, e = q("bit"), q("edge")
    A.lay(b * 1.0, np.array([0.165, 0.160, 0.150], F) * (1 + 0.10 * n2)[:, None], 0.46, 0.45)
    A.lay(b * l[:, 2] * 0.75, DUST * 0.75, 0.9, 0.0)                 # flour in its flutes
    A.lay(e * 1.0, np.array([0.105, 0.105, 0.108], F) * (1 + 0.10 * n3)[:, None], 0.40, 0.5)
    A.lay(q("lamp") * 1.0, (0.230, 0.235, 0.220), 0.25)
    A.lay(q("screw") * 1.0, (0.060, 0.060, 0.060), 0.45, 0.4)
    st = q("screw") & (np.hypot(l[:, 1] * np.cos(l[:, 0]), l[:, 1] * np.sin(l[:, 0])) < 1.9 + 0.35 * np.cos(6 * l[:, 0]))
    A.lay(st * 0.95, (0.006, 0.006, 0.006), 0.9)
    A.h -= st * 0.8
    sc = A.lines(5, 900, (4, 45), 1.0, 0.25)                         # years in a bag with iron things
    A.lay((c | q("pack", "dial")) * sc * np.clip(0.4 + 1.2 * n1, 0, 1) * 0.55, (0.120, 0.125, 0.125), 0.6)
    A.lay(ch * sc * 0.5, (0.260, 0.258, 0.250), 0.42, 0.45)
    prow = A.rays(14, 7.0, True)                                     # its edges and corners are rubbed pale
    A.lay((c | q("pack", "dial", "latch")) * sm(0.55, 0.25, prow) * np.clip(0.45 + 1.4 * n2, 0, 1) * ~ru * 0.6, (0.135, 0.138, 0.135), 0.62)
    fl = np.clip(sm(-300, -110, x) * 0.50 + 0.40 * sm(0.1, 0.95, A.n[:, 2]) + 0.22 * n1 + 0.12 * n2 + 0.55 * n3 - 0.10, 0, 1) * ~b * ~e       # flour: a thin even veil, thicker in front and on top
    A.lay(fl * 0.42, DUST * 0.80, 0.92, 0.0)
    A.lay(ru * sm(0.0, 0.8, n1 + 0.5 * n3) * 0.22, GRIME * 1.2, 0.62)
    A.lay(sm(0.55, 0.15, A.ao) * 0.7, DUST * 0.35, 0.92, 0.0)
    A.c *= 0.58
    A.r = np.clip(A.r, 0.32, 1)


# ------------------------------------------------------------------ bolt and crowbar
def bolt(m, o="SM_Crypt31_Bolt"):
    """A 10 mm expansion bolt with its hanger. It goes into the rock along -x at the origin; the hanger lies on the rock, its eye hangs below, bent away from the wall."""
    k = dict(obj=o)
    hexa = [(a * TAU / 6, 8.3) for a in range(6)]
    m.lathe("stud", [(3.0, -72), (4.9, -69), (4.9, -56), (3.9, -52), (3.9, -26), (4.9, -23), (4.9, 19.4), (4.3, 20.4), (0.01, 20.6)], 24, rot((0, 1, 0), 90), dens=1.4, smooth=40, **k)
    m.lathe("clip", [(4.1, -53), (5.3, -50), (5.35, -32), (4.6, -30)], 24, rot((0, 1, 0), 90), dens=1.4, **k)
    m.lathe("washer", [(5.3, 3.0), (10.4, 3.0), (10.6, 3.4), (10.6, 4.7), (10.3, 5.0), (5.3, 5.0)], 28, rot((0, 1, 0), 90), dens=1.2, smooth=30, **k)
    x = np.array([5.0, 5.5, 6.4, 11.6, 12.5, 13.0])
    bar(m, "nut", o, np.stack([x, 0 * x, 0 * x], 1), lambda i: [(a, h * (0.955 if i in (0, 5) else 0.985 if i in (1, 4) else 1.0)) for a, h in hexa], 48, p=60, swell=0.0, dens=1.3)
    a = np.linspace(0, TAU, 45)[:-1]
    # the plate, flat: v runs down from the hole of the bolt
    up, low = np.linspace(0, PI, 16), np.linspace(PI, TAU, 22)
    side = np.linspace(0, 1, 26)[1:-1, None]                         # points enough for the bend
    out = np.concatenate([np.stack([15.5 * np.cos(up), 15.5 * np.sin(up)], 1), np.array([-15.5, 0]) * (1 - side) + np.array([-20.5, -45]) * side, np.stack([20.5 * np.cos(low), -45 + 20.5 * np.sin(low)], 1),
                          np.array([20.5, -45]) * (1 - side) + np.array([15.5, 0]) * side])
    holes = [np.stack([5.4 * np.cos(-a), 5.4 * np.sin(-a)], 1), np.stack([11.0 * np.cos(-a), -44 + 11.0 * np.sin(-a)], 1)]

    def bend(q, h):
        v = -q[:, 1]
        R0, turn, start = 9.0, math.radians(52), 15.0
        e = np.clip((v - start) / R0, 0, turn)
        rest = np.maximum(v - start - R0 * turn, 0)
        X = 1.5 + R0 * (1 - np.cos(e)) + rest * math.sin(turn)
        Z = -np.minimum(v, start) - R0 * np.sin(e) - rest * math.cos(turn)
        return np.stack([X + h * np.cos(e), q[:, 0], Z + h * np.sin(e)], 1)
    m.slab("plate", out, holes, 3.0, 0.7, bend, 2.6, 0.8, dens=1.5, **k)


def crowbar(m, o="SM_Crypt31_Crowbar"):
    """A wrecking bar of 78 cm out of six-sided steel, lying along x round the origin: the claw at +x, bent over towards Unreal's +y, the chisel at -x."""
    a = np.linspace(0, math.radians(158), 34)
    hook = np.stack([285 + 44 * np.sin(a), -44 + 44 * np.cos(a), 0 * a], 1)
    tail = hook[-1] + np.outer(np.linspace(3, 34, 9), [math.cos(math.radians(158)), -math.sin(math.radians(158)), 0])
    path = np.concatenate([np.stack([np.linspace(-388, -330, 12), 7.0 * np.linspace(1, 0, 12) ** 2, 0 * np.linspace(0, 1, 12)], 1), np.stack([np.linspace(-322, 278, 60), 0 * np.linspace(0, 1, 60), 0 * np.linspace(0, 1, 60)], 1), hook, tail])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    end = np.maximum(sm(72, 4, s), sm(s[-1] - 66, s[-1] - 5, s))     # where the bar goes over into a blade
    six = [j * TAU / 6 + PI / 6 for j in range(6)]

    def faces(i):
        e = float(end[i])
        thin, wide = 9.6 * (1 - e) + 2.0 * e, 9.6 * (1 - e) + 17.5 * e
        return [(b, 1 / math.hypot(math.cos(b) / thin, math.sin(b) / wide) * (1 + 0.10 * e)) for b in six] + [(0.0, 11.1 * (1 - e) + thin * e), (PI, 11.1 * (1 - e) + thin * e), (PI / 2, 11.1 * (1 - e) + wide * e), (-PI / 2, 11.1 * (1 - e) + wide * e)]

    def claw(X, th, R, T):
        w = R * np.sin(th)[None] / np.maximum(np.abs(R * np.sin(th)[None]).max(1, keepdims=True), 1)
        back = np.clip(1 - np.abs(w) / 0.42, 0, 1) * np.interp(s, [s[-1] - 40, s[-1]], [0, 1])[:, None]
        X = X - T[:, None] * (26 * back)[..., None]                  # the notch that takes a nail
        return X + (0.25 * fbm(X.reshape(-1, 3), 18, 21, 3).reshape(R.shape))[..., None] * unit(X - path[:, None])
    bar(m, "iron", o, path, faces, 48, more=claw, p=34, swell=0.6, dens=0.9)


def paint_iron(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 60, 1, 4), fbm(p, 10, 2, 5), fbm(p, 1.5, 3, 4)
    x = p[:, 0]
    b = A.of("SM_Crypt31_Crowbar")
    A.lay(np.ones(A.k), np.array([0.170, 0.168, 0.162], F) * (1 + 0.08 * n2 + 0.05 * n3)[:, None], 0.44, 0.5)
    A.lay(b * 1.0, np.array([0.060, 0.052, 0.046], F) * (1 + 0.12 * n1 + 0.14 * n2)[:, None], 0.60, 0.3)
    prow = A.rays(14, 5.0, True)
    paint = b * sm(-318, -300, x) * sm(302, 286, x + 0.5 * p[:, 1]) * sm(0.36, 0.14, n2 + 0.55 * n1 + 0.45 * sm(0.60, 0.35, prow) - 0.02)
    A.lay(paint * 0.96, np.array([0.022, 0.038, 0.072], F) * (1 + 0.10 * n1 + 0.08 * n3)[:, None], 0.50, 0.0)
    A.h += paint * 0.12
    rust = b * (1 - 0.85 * paint) * sm(0.0, 0.4, fbm(p, 24, 4, 5, 0.6) + 0.25 * n3)
    A.lay(rust * 0.8, np.array([0.072, 0.038, 0.021], F) * (1 + 0.35 * n3)[:, None], 0.84, 0.05)
    A.h += rust * 0.12 * n3
    ends = b * np.maximum(sm(-352, -386, x), sm(20, 2, np.abs(x - 268) + np.abs(p[:, 1] + 88) * 0.5))
    A.lay(np.clip(ends * (0.7 + 0.8 * n2), 0, 1) * 0.8, (0.250, 0.247, 0.240), 0.38, 0.5)
    sc = A.lines(5, 700, (3, 40), 1.0, 0.25)
    A.lay(sc * 0.5, (0.270, 0.268, 0.260), 0.40, 0.5)
    th = q("stud") & ((x > -14) | (x < -99))
    A.h += th * 0.30 * np.sin(x * TAU / 1.5)
    A.lay(q("clip") * 1.0, np.array([0.200, 0.198, 0.190], F) * (1 + 0.1 * n2)[:, None], 0.42, 0.5)
    pl = q("plate")
    im = np.zeros((int(16 * 30), int(30 * 30)), F)
    words(im, 30, "24 kN", 15, 5.6, 4.6, FIRA % "Medium")
    words(im, 30, "10 mm", 15, 11.2, 4.0, FIRA % "Medium")
    j = np.where(pl & (l[:, 2] > 1.0))[0]
    w = np.zeros(A.k, F)
    w[j] = read(im, 30, 15 + l[j, 0], -14 - l[j, 1])
    A.h -= w * 0.25
    A.lay(w * 0.7, (0.060, 0.058, 0.054), 0.6, 0.2)
    A.lay(~b * sm(0.10, 0.5, n1 + 0.5 * n2) * 0.45, DUST * 0.7, 0.88, 0.0)
    A.lay(b * sm(0.10, 0.5, n1 + 0.5 * n2) * 0.30, DUST * 0.6, 0.88, 0.0)
    A.lay(sm(0.55, 0.15, A.ao) * 0.6, GRIME * 0.7, 0.88, 0.0)
    A.c *= np.where(b, 1.0, 0.62)[:, None]
    A.r = np.clip(A.r, 0.32, 1)


GROUPS = {"Paper": (tissue, paint_tissue, 1024, 256, 30.0, 1e9), "Hammer": (hammer, paint_hammer, 2048, 1024, 40.0, 400), "Drill": (drill, paint_drill, 2048, 2048, 50.0, 400),
          "Iron": (lambda m: (bolt(m), crowbar(m)), paint_iron, 2048, 1024, 30.0, 300)}
