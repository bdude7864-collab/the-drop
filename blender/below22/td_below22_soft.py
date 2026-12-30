"""THE DROP - the soft things of mission 2.2: the tarpaulin with its cords and mats, two sleeping bags, and four things that people left. td_below22_props.py runs it."""
import math

import numpy as np

from td_below22_kit import DUST, F, G, V3, bx, coat, dirt, fbm, noises, rot, sheet, sm, spline, strap, tint, unit

rng = np.random.default_rng
TAU = math.tau

# ------------------------------------------------------------------ 3. the tarpaulin
# where it is tied, millimetres: two eyes in the wall behind, a sack of rubble and the foot of a lamp post in front. Whoever places it puts a wall, a post there
WALL = [V3(-1190, -1160, 1010), V3(-1190, 1160, 985)]
POLES = [(V3(925, -1175, 0), V3(948, -1150, 1712)), (V3(960, 1185, 0), V3(944, 1152, 1705))]
SACK, POST = V3(1880, -1420, 235), V3(1935, 1330, 310)               # the post is thought to be 140 mm thick; its middle stands at x 2005, y 1330
MATS = [(-470, -8.0, 1.5), (118, 14.0, -2.0)]                        # middle in x, in y, turned by so many degrees


def cloth():
    """The sheet as it hangs: a net of points under its own weight, held at four corners. Returns its places and its flat places (both nu, nv, .): u across the front, v from the wall forwards."""
    nu, nv, W, D = 61, 53, 2336.0, 2142.0
    u, v = np.linspace(-W / 2, W / 2, nu), np.linspace(0, D, nv)
    U, V = np.meshgrid(u, v, indexing="ij")
    t = V / D
    P = np.stack([-955 + 1900 * t, U * 0.985, 792 + 905 * t - 60 * np.sin(math.pi * t)], -1)
    pin = {(0, 0): V3(-962, -1152, 800), (-1, 0): V3(-958, 1153, 782), (0, -1): POLES[0][1] + [0, 14, -8], (-1, -1): POLES[1][1] + [0, -14, -8]}
    r = rng(3)
    P[..., 2] += 6 * fbm(np.stack([U, V, 0 * U], -1).reshape(-1, 3), 320, 5, 3).reshape(U.shape)
    X, Q = P.reshape(-1, 3).copy(), P.reshape(-1, 3).copy()
    R = np.stack([U, V], -1).reshape(-1, 2)
    I = np.arange(nu * nv).reshape(nu, nv)
    sets = []
    for a, b, k in ((I[:-1], I[1:], 1.0), (I[:, :-1], I[:, 1:], 1.0), (I[:-1, :-1], I[1:, 1:], 0.35), (I[1:, :-1], I[:-1, 1:], 0.35), (I[:-2], I[2:], 0.10), (I[:, :-2], I[:, 2:], 0.10)):
        for i in (0, 1):
            for j in (0, 1):
                s = (slice(i, None, 2), slice(j, None, 2))
                p, q = a[s].ravel(), b[s].ravel()
                sets.append((p, q, np.linalg.norm(R[p] - R[q], axis=1), k))
    ids = np.array([I[k] for k in pin])
    to = np.array(list(pin.values()))
    for step in range(460):
        N = 2 * X - Q if step else X.copy()
        Q = X.copy()
        X = X + (N - X) * 0.955 + V3(0, 0, -0.045)
        for _ in range(14):
            for p, q, L, k in sets:
                d = X[q] - X[p]
                n = np.linalg.norm(d, axis=1)
                e = (n - L) / np.maximum(n, 1e-6) * 0.5 * k
                e = np.where((n < L) & (k == 1.0), e * 0.35, e)      # it gives way when pushed together
                np.add.at(X, p, d * e[:, None])
                np.subtract.at(X, q, d * e[:, None])
            X[ids] = to
    del r
    return X.reshape(nu, nv, 3), np.stack([U, V], -1)


def finer(P, k):
    """More points between the ones there are, on smooth lines."""
    from scipy.interpolate import RectBivariateSpline
    n, m = P.shape[:2]
    a, b = np.linspace(0, n - 1, (n - 1) * k + 1), np.linspace(0, m - 1, (m - 1) * k + 1)
    return np.stack([RectBivariateSpline(np.arange(n), np.arange(m), P[..., i], s=0)(a, b) for i in range(P.shape[2])], -1)


def cord(m, o, a, b, slack, r=1.9, seed=0, turns=True):
    """A line from a to b with a little belly, a hitch at either end."""
    t = np.linspace(0, 1, 30)[:, None]
    P = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
    P[:, 2] -= slack * (4 * t * (1 - t))[:, 0]
    m.tube("cord", P, r, 8, obj=o, dens=1.6)
    d = unit(np.asarray(b, float) - a)
    x = unit(np.cross(d, [0, 0, 1.0]))
    y = np.cross(d, x)
    q = np.linspace(0, 1, 40)
    for e, s in ((np.asarray(a, float), 1), (np.asarray(b, float), -1)):
        th = q * TAU * 3.2 + seed
        H = e + d * s * (16 + 26 * q[:, None]) + (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y) * (r + 2.4)
        m.tube("cord", H, r, 7, obj=o, dens=1.6)
    if turns:                                                        # its loose end
        e = np.asarray(b, float) - d * 40
        m.tube("cord", spline(np.array([e, e + x * 18 + V3(0, 0, -30), e + x * 26 + V3(0, 0, -95), e + x * 12 + V3(0, 0, -150)]), 16), r, 7, obj=o, dens=1.6)


def tarp(m, o="SM_Below22_Tarp"):
    P0, R0 = cloth()
    P, R = finer(P0, 2), finer(R0, 2)
    # nu runs to the reader's right, nv towards him: du x dv looks down, so the sheet's outside is its second face
    sheet(m, o, P[::-1], 0.8, ("green", "greenb"), rest=R[::-1], dens=0.62, rim="hem")
    for line in (P[0], P[-1], P[:, 0], P[:, -1]):                    # the seam round it, folded over a cord
        m.tube("hem", line, 3.0, 6, caps=False, obj=o, dens=0.8)
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = -unit(np.cross(du, dv))
    nu, nv = P.shape[:2]
    for i, j in [(2, 2), (nu - 3, 2), (2, nv - 3), (nu - 3, nv - 3)] + [(int(k), 2) for k in np.linspace(2, nu - 3, 5)[1:-1]] + [(int(k), nv - 3) for k in np.linspace(2, nu - 3, 5)[1:-1]] \
            + [(2, int(k)) for k in np.linspace(2, nv - 3, 5)[1:-1]] + [(nu - 3, int(k)) for k in np.linspace(2, nv - 3, 5)[1:-1]]:
        z = N[i, j]
        x = unit(np.cross([0, 1.0, 0.1], z))
        M = np.stack([x, np.cross(z, x), z], 1)
        m.lathe("eye", [(12, 0.4), (11.5, 1.6), (8.5, 2.2), (6.8, 1.2), (6.5, -0.2)], 22, M, P[i, j], obj=o, dens=1.8)
        m.lathe("eyeh", [(6.6, 0.75), (0.01, 0.75)], 16, M, P[i, j], obj=o, dens=1.0)
    c = [P[2, 2], P[nu - 3, 2], P[2, nv - 3], P[nu - 3, nv - 3]]
    cord(m, o, c[0], WALL[0], 14, seed=1)
    cord(m, o, c[1], WALL[1], 20, seed=2)
    cord(m, o, POLES[0][1] + [0, 0, 4], SACK + [0, 0, 62], 26, seed=3)
    cord(m, o, POLES[1][1] + [0, 0, 6], POST, 34, seed=4)
    th = np.linspace(0.6, TAU * 1.9, 60)                             # two turns round a post that stands there
    m.tube("cord", np.stack([2005 + 72 * np.cos(th + math.pi), 1330 + 72 * np.sin(th + math.pi), 306 + 7 * th / TAU], 1), 1.9, 7, obj=o, dens=1.2)
    for w in WALL:                                                   # an eye of bent steel in the wall
        a = np.linspace(-2.6, 2.6, 24)
        m.tube("steel", np.concatenate([[w + [-34, 0, 0]], [w + [-14, 0, 0]], np.stack([w[0] + 2 - 15 * np.cos(a), w[1] + 0 * a, w[2] + 15 * np.sin(a)], 1)]), 3.2, 8, obj=o, dens=1.2)
    # what holds the front up: a pole of thin tube in two lengths, and a roof batten somebody found
    a, b = POLES[0]
    m.tube("pole", np.stack([a + (b - a) * t for t in np.linspace(0.012, 0.56, 8)]), 12.5, 20, obj=o, dens=0.9)
    m.tube("pole", np.stack([a + (b - a) * t for t in np.linspace(0.55, 1.0, 8)]), 10.5, 20, obj=o, dens=0.9)
    m.tube("rubber", [a, a + (b - a) * 0.022], 16, 18, obj=o, dens=0.9)
    m.tube("rubber", np.stack([a + (b - a) * t for t in (0.545, 0.565)]), 15, 18, obj=o, dens=0.9)
    a, b = POLES[1]
    z = unit(b - a)
    x = unit(np.cross([0, 1.0, 0], z))
    bx(m, o, "batten", (-12.5, -19, 0), (12.5, 19, np.linalg.norm(b - a) + 22), 1.6, np.stack([x, np.cross(z, x), z], 1), a, dens=0.8, n=(1, 1, 6))

    # the sack: a builder's bag, two thirds full of what lay about, its neck tied with the cord
    def bag(X):
        q = X - SACK * [1, 1, 0]
        n = fbm(X, 150, 41, 3) * 22 + fbm(X, 55, 42, 3) * 7
        body = np.linalg.norm((q - [0, 0, 118]) / [235, 180, 128], axis=1)
        body = (body - 1) * 128 - n
        an = np.arctan2(q[:, 1], q[:, 0])
        neck = np.hypot(q[:, 0] + 0.30 * (q[:, 2] - 270), q[:, 1]) - 34 - 0.42 * np.abs(q[:, 2] - 288) - (3 + 0.10 * np.clip(q[:, 2] - 288, 0, 90)) * (np.sin(an * 7) + 0.6 * np.sin(an * 11 + 1))
        neck = np.maximum(neck, np.abs(q[:, 2] - 278 - 10 * np.sin(an * 3 + 0.7) - 8 * np.sin(an * 5)) - 74)
        h = np.clip(0.5 + 0.5 * (neck - body) / 46, 0, 1)
        return np.maximum(neck + (body - neck) * h - 46 * h * (1 - h), 1.0 - X[:, 2])
    m.soft("sack", bag, (1610, -1640, -10), (2150, -1200, 375), 9.0, 5200, obj=o, dens=0.6)
    # the mats: foam with foil on its back, foil side up, corners that remember the roll
    for i, (cx, cy, deg) in enumerate(MATS):
        u, v = np.meshgrid(np.linspace(-280, 280, 15), np.linspace(-925, 925, 45), indexing="ij")
        curl = 46 * sm(690, 925, v * (1 if i else -1)) ** 2 * (0.4 + 0.6 * sm(0, 280, np.abs(u)))
        zz = 5.0 + curl + 2.4 * np.abs(fbm(np.stack([u, v, 0 * u + i * 900], -1).reshape(-1, 3), 260, 7, 3).reshape(u.shape)) + 2.0
        M = rot((0, 0, 1), deg)
        X = np.stack([u, v, zz], -1) @ M.T + [cx, cy, 0]
        sheet(m, o, X, 6.0, ("foil", "foam"), rest=np.stack([u, v], -1), dens=0.42, rim="foamr")


# ------------------------------------------------------------------ 4. two sleeping bags
def sleeper(m, o, part, cx, cy, deg, L, wide, foot, high, seed, baffle, open_=0.0):
    """A bag from its foot (v = 0) to its hood: round the section one goes over the top and back under it. Seams every `baffle` millimetres pull it in."""
    r = rng(seed)
    nv, na = int(L / 13), 64
    v = np.linspace(0, 1, nv)
    a = np.linspace(0, TAU, na + 1)
    w = foot + (wide - foot) * sm(0.02, 0.62, v)
    w = w * np.sqrt(np.clip(1 - np.clip((v - 0.86) / 0.142, 0, 1) ** 2.4, 0.02, 1)) * np.sqrt(np.clip(1 - np.clip((0.055 - v) / 0.056, 0, 1) ** 2, 0.02, 1))
    h = high * (0.55 + 0.45 * sm(0.0, 0.22, v)) * (1 - 0.25 * sm(0.55, 0.95, v)) * np.clip(w / (0.55 * wide), 0.12, 1) ** 0.6
    s = np.abs(np.sin(v * L / baffle * math.pi)) ** 0.42                            # full between two seams, thin at them
    ca, sa = np.cos(a), np.sin(a)
    X = np.sign(ca) * np.abs(ca) ** 0.80 * w[:, None] / 2 * (0.975 + 0.025 * s[:, None])
    top = np.clip(sa, 0, 1) ** 0.62
    Z = h[:, None] * top * (0.72 + 0.28 * s[:, None]) + 4.0 * (sa < 0)
    q = np.stack([X * 1.0, (v[:, None] * L) * np.ones_like(X), Z * 0 + seed * 50], -1).reshape(-1, 3)
    n = fbm(q, 190, seed, 4, 0.55).reshape(X.shape)
    n2 = fbm(q * V3(1, 2.2, 1).astype(F), 70, seed + 1, 3).reshape(X.shape)
    Z = Z * (1 + 0.30 * n * (0.5 + 0.5 * top)) + 5.0 * n2 * top
    X = X + 9 * n2 * (np.abs(ca) > 0.6)
    Y = v[:, None] * L + 8 * fbm(q, 240, seed + 2, 2).reshape(X.shape)
    side = 38 * np.sin(v * 3.4 + seed)                                              # nobody lays it down straight
    mark = np.zeros_like(X)
    if open_:
        # the zip is down to the elbow and the corner of the upper layer turned back: there one sees the lining of the lower one
        k = sm(0.56, 0.74, v) * sm(0.985, 0.93, v)
        xf = w / 2 * (1 - 1.02 * k)
        away = np.clip((X - xf[:, None]) / 26, 0, 1) * (sa > 0.02) * (k[:, None] > 0.02)
        Z = Z * (1 - 0.56 * away)
        mark = (away > 0.5) * 10.0
    X = X + side[:, None]
    Z = np.maximum(Z, 0.0) + 14.0 + 0 * r.random()
    P = np.stack([X, Y - L / 2, Z], -1)
    M = rot((0, 0, 1), deg)
    rest = np.stack([v[:, None] * L * np.ones_like(X), a[None] * w.mean() / math.pi * np.ones_like(X), 0 * X], -1)
    m.grid(part, P @ M.T + [cx, cy, 0], rest[..., :2], np.stack([rest[..., 0], a[None] * np.ones_like(X), s[:, None] + mark], -1), obj=o, dens=0.75)
    if open_:
        u, t = np.meshgrid(np.linspace(0, 1, 20), np.linspace(0.565, 0.975, 44), indexing="ij")
        wt, kt, ht = np.interp(t, v, w) / 2, sm(0.56, 0.74, t) * sm(0.985, 0.93, t), np.interp(t, v, h)
        xl = wt * (1 - 1.02 * kt)
        x = xl - u * (wt - xl) * 0.94
        c = np.clip(np.abs(x) / wt, 0, 1) ** (1 / 0.80)
        zs = ht * np.clip(1 - c * c, 0, 1) ** 0.31 * (0.72 + 0.28 * np.interp(t, v, s))
        zs = zs * 1.10 + 14 + 26 * np.sqrt(np.clip(u * 7, 0, 1)) * kt + 6 * fbm(np.stack([u * 300, t * L, 0 * u], -1).reshape(-1, 3), 90, 9, 3).reshape(u.shape)
        Q = np.stack([x + np.interp(t, v, side), t * L - L / 2, zs], -1)
        sheet(m, o, Q[::-1] @ M.T + [cx, cy, 0], 11.0, (part + "in", part + "in"), dens=0.6, rim=part + "in")
    z = np.linspace(0.30, 0.90, 60)                                                 # the zip along its side
    wz = np.interp(z, v, w) / 2 * 0.985 + 38 * np.sin(z * 3.4 + seed)
    Zp = np.stack([wz, z * L - L / 2, 0 * z + 34 + 6 * np.sin(z * 30)], 1) @ M.T + [cx, cy, 0]
    strap(m, o, "zip", Zp, V3(0.25, 0, 1), 20, 2.0, dens=0.8)


def bags(m, o="SM_Below22_Bags"):
    (x0, y0, d0), (x1, y1, d1) = MATS
    sleeper(m, o, "navy", x1, y1 + 10, d1 + 1.0, 1985, 700, 440, 185, 7, 172, 1.0)
    sleeper(m, o, "olive", x0, y0 - 14, d0 - 2.0, 1960, 690, 470, 112, 12, 236)


def worn_bags(A, n):
    """Knees and boots at the foot end, wool on the cloth, threads that caught somewhere, a lining somebody has slept in."""
    n1, n2, n3 = n
    p, l, q = A.p, A.l, A.on
    top = A.n[:, 2] > 0.1
    for part, how in (("olive", 1.0), ("navy", 0.72)):
        m = q(part) & top
        s, c = l[:, 0], (l[:, 1] - math.pi / 2) * 220                 # from the foot end up, and from the middle to either side
        A.lay(m * np.clip(sm(560, 70, s + 150 * n1 + 60 * n2) * (0.62 + 0.45 * n2 + 0.25 * n3), 0, 1) * 0.78 * how, np.array([0.165, 0.150, 0.122], F) * (1 + 0.2 * n3)[:, None], 0.94)
        for sx, cx, deg in ((205, -70, 14), (330, 62, -22), (118, 40, 70)):                                    # half a print of a boot here and there
            a = math.radians(deg)
            u, v = (s - sx) * math.cos(a) + (c - cx) * math.sin(a), -(s - sx) * math.sin(a) + (c - cx) * math.cos(a)
            sole = sm(1.0, 0.92, np.hypot(u / 138, v / (47 - 0.05 * u)))
            bars = sm(-0.15, 0.25, np.sin(u * TAU / 17 + 0.9 * np.sign(v) * np.abs(v) * 0.09)) * (np.abs(v) > 3.0)
            A.lay(m * sole * bars * np.clip(0.55 + 1.1 * fbm(p, 70, 91, 4), 0, 1) * 0.62 * how, (0.225, 0.205, 0.165), 0.95)
        for sx, cx, rr in ((610, -55, 74), (655, 70, 66)):            # and two knees
            A.lay(m * sm(1.1, 0.35, np.hypot((s - sx) / rr, (c - cx) / (rr * 0.8)) + 0.35 * n2) * 0.45 * how, (0.120, 0.105, 0.080), 0.93)
        # pilling: little knots of its own fluff, thick where it is rubbed
        f1, _, a = G.cells(p, 5.2, 92)
        a = a % 1.0
        rub = np.clip(0.30 + 0.9 * fbm(p, 210, 93, 3), 0, 1) * (1.0 if part == "olive" else 0.55)
        pill = m * sm(0.30, 0.16, f1) * (a < 0.42 * rub)
        A.lay(pill * 0.65, (0.20, 0.20, 0.16) if part == "olive" else (0.080, 0.095, 0.150), 0.95)
        A.h += pill * 0.75
    # threads pulled out: a light hair, bent, and the cloth gathered along it
    im = np.zeros((A.H, A.W), np.uint8)
    r = rng(94)
    k = np.where(q("olive", "navy") & top)[0]
    import cv2
    for i in r.choice(k, 46, replace=False):
        y0, x0 = divmod(int(A.i[i]), A.W)
        a, le = r.uniform(0, TAU), r.uniform(14, 52) * A.scale
        t = np.linspace(0, 1, 14)
        d = a + r.normal(0, 1.3) * t + 0.5 * np.sin(t * 9 + a)
        q_ = np.stack([x0 + np.cumsum(np.cos(d)) * le / 14, y0 + np.cumsum(np.sin(d)) * le / 14], 1)
        cv2.polylines(im, [(q_ * 16).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4)
    th = A.get(im.astype(F) / 255) * (q("olive", "navy") & top)
    A.lay(th * 0.9, np.where(q("navy")[:, None], (0.16, 0.19, 0.30), (0.33, 0.32, 0.23)), 0.85)
    A.h += th * 0.5
    # the lining: grey where a neck and two hands go, and a tea stain with its rim
    li = q("navyin") | (q("navy") & (A.c[:, 0] > 1.6 * A.c[:, 2]))
    A.lay(li * np.clip(0.52 + 0.55 * n1 + 0.50 * n2, 0, 1) * 0.68, (0.120, 0.080, 0.056), 0.86)
    A.lay(li * sm(-0.05, 0.40, fbm(p, 90, 95, 5, 0.6)) * 0.52, (0.080, 0.063, 0.050), 0.9)
    P0 = p[np.where(q("navyin"))[0]].mean(0) if q("navyin").any() else V3(0, 0, 0)
    r_ = np.linalg.norm((p - P0 - V3(-40, 30, 0)) * [1, 1, 0], axis=1) + 14 * fbm(p, 60, 96, 4)
    A.lay(li * (np.exp(-((r_ - 62) / 4.0) ** 2) * 0.55 + sm(62, 40, r_) * 0.22), (0.070, 0.036, 0.018), 0.85)


def worn_tarp(A, g, x, y, n, fold, cr):
    """What fifteen summers on building sites did to the sheet. x across it, y from the wall (its low edge) to the front."""
    n1, n2, n3 = n
    p = A.p
    pl = np.stack([x, y, 0 * x], 1)
    wide = fbm(pl, 520, 81, 4)
    # bleached: in broad patches, most of all along the ridges of the old folds, where the sun got at it first
    near = np.zeros(A.k, F)
    for d, size in ((x + 1240, 413.3), (y, 372.5)):
        e = (d + 6 * n1) / size
        near = np.maximum(near, np.exp(-(((e - np.round(e)) * size) / (30 + 16 * n2)) ** 2) * ((np.round(e) > 0.5) & (np.round(e) < 5.5)))
    A.lay(g * np.clip(0.30 * near + 0.16 * sm(-0.1, 0.6, wide) + 0.10 * near * n2, 0, 0.6), (0.170, 0.205, 0.165), 0.72)
    gutter = g * np.clip(-fold / 2.6, 0, 1) * np.clip(0.55 + 0.7 * n2, 0, 1)                                   # the other folds are gutters: dirt has stayed in them
    A.lay(gutter * 0.40, (0.060, 0.055, 0.040), 0.85)
    A.lay(g * np.clip(0.12 + 0.55 * n1 + 0.4 * wide, 0, 1) * 0.30, (0.075, 0.072, 0.052), 0.80)                 # and a grey film over all of it
    # where rain stood in the belly: three shore lines, one for each time it dried
    k = np.where(g & (y > 420) & (y < 1750) & (np.abs(x) < 800))[0]
    if len(k):
        c = k[np.argmin(p[k, 2])]
        r = np.hypot((x - x[c]) * 0.8, y - y[c]) + 70 * fbm(pl, 260, 82, 4) + 9 * fbm(pl, 40, 83, 3)
        for R0, how in ((210, 0.34), (322, 0.50), (430, 0.30)):
            A.lay(g * np.exp(-((r - R0) / 5.5) ** 2) * how * np.clip(0.7 + 0.6 * n2, 0, 1), (0.30, 0.28, 0.215), 0.9)
            A.lay(g * sm(R0, R0 - 60, r) * sm(R0 - 130, R0 - 20, r) * 0.13, (0.21, 0.195, 0.150), 0.88)
        A.lay(g * sm(215, 60, r) * np.clip(0.6 + 0.6 * n2, 0, 1) * 0.32, (0.125, 0.108, 0.076), 0.92)            # what sank to the bottom
    for cx, cy, R0 in ((-820, 1560, 96), (610, 480, 128), (-300, 1880, 70), (930, 1380, 84), (-640, 620, 110)):
        r = np.hypot(x - cx, (y - cy) * 1.25) + 26 * fbm(pl, 110, 84, 4)
        A.lay(g * np.exp(-((r - R0) / 3.6) ** 2) * 0.42, (0.29, 0.27, 0.21), 0.9)
        A.lay(g * sm(R0, R0 * 0.6, r) * 0.10, (0.20, 0.185, 0.14), 0.88)
    # mud thrown up along its low edge, grit in it
    f1, _, a = G.cells(pl, 46.0, 85)
    a = a % 1.0
    high = 330 + 150 * wide + 60 * n1
    fall = sm(high, 20, y)
    drop = sm(0.10 + 0.24 * a, 0.05 + 0.18 * a, f1 + 0.05 * n3) * (a < 0.25 + 0.75 * fall) * sm(high * 1.8, high * 0.5, y)
    b1, _, b = G.cells(pl, 13.0, 86)
    b = b % 1.0
    drop = np.maximum(drop, sm(0.32, 0.22, b1) * (b < 0.10 + 0.55 * fall) * sm(high * 2.2, high * 0.4, y))
    mud = g * np.clip(np.maximum(drop * 0.85, sm(95, 10, y + 40 * n1 + 26 * n2) * 0.80), 0, 1)
    A.lay(mud, np.array([0.150, 0.122, 0.086], F) * (1 + 0.25 * n3 + 0.15 * n2)[:, None], 0.96)
    A.h += mud * (0.35 + 0.35 * n3)
    s1, _, s = G.cells(pl, 5.0, 87)
    grit = g * sm(0.34, 0.24, s1) * ((s % 1.0) < 0.55 * sm(170, 15, y + 40 * n1))
    A.lay(grit * 0.9, np.array([0.27, 0.25, 0.21], F) * (0.5 + 0.8 * (s * 3.3 % 1.0))[:, None], 0.9)
    A.h += grit * 0.7
    # a tear, and a square of duct tape over it from either side
    deg = math.radians(11)
    u, v = (x - 395) * math.cos(deg) + (y - 1385) * math.sin(deg), -(x - 395) * math.sin(deg) + (y - 1385) * math.cos(deg)
    slit = g * (np.abs(v + 6 + 2.4 * np.sin(u * 0.21) + 2 * n2) < 1.5) * (u > -78) * (u < 40)
    fray = g * sm(6.5, 1.5, np.abs(v + 6 + 2.4 * np.sin(u * 0.21) + 2 * n2)) * (u > -82) * (u < 40)
    A.lay(fray * 0.55, (0.24, 0.27, 0.23), 0.8)
    A.lay(slit * 1.0, (0.006, 0.007, 0.006), 0.95)
    t = g * (np.abs(u) < 49 + 0.8 * np.sin(v * 1.9)) * (np.abs(v) < 47)
    wr = fbm(np.stack([u * 0.5, v * 1.6, 0 * u], 1), 24, 88, 4, 0.55, 1)
    A.lay(t * 1.0, np.array([0.265, 0.270, 0.275], F) * (1 + 0.16 * wr + 0.07 * np.sin(v * 2.4) * np.sin(u * 2.4))[:, None], 0.40 + 0.16 * n2, 0.30)
    A.h += t * (0.6 + 0.5 * wr)
    A.lay(t * sm(38, 48, np.maximum(np.abs(u), np.abs(v)) + 3 * n2) * 0.75, (0.045, 0.040, 0.032), 0.9, 0.0)     # glue has crept out and gone black
    # two eyelets of its front edge have rusted, and it ran
    for cx, cy, how in ((0.0, 2101.0, 1.0), (1129.0, 2101.0, 0.85)):
        dx, dy = x - cx, y - cy
        r = np.hypot(dx, dy)
        A.lay(g * sm(34, 11, r + 7 * n2) * 0.80 * how, (0.150, 0.058, 0.022), 0.92)
        run = np.exp(-((dx + 5 * np.sin(dy * 0.03) + 3 * n2) / (6.5 + 0.03 * np.abs(dy))) ** 2) * sm(-190, -8, dy) * (dy < 4)
        A.lay(g * run * 0.62 * how * np.clip(0.75 + 0.6 * n3, 0, 1), (0.175, 0.076, 0.032), 0.9)


def paint_camp(A):
    p, l, q = A.p, A.l, A.on
    n = n1, n2, n3 = noises(A, 260)
    coat(A, np.ones(A.k), (0.3, 0.3, 0.3), 0.7, n=n)
    # polythene cloth: a weave of bands two and a half millimetres wide under a film, and the grid of every time it was folded
    g = q("green", "greenb")
    x, y = l[:, 0], l[:, 1]
    we = np.where(((np.floor(x / 2.5) + np.floor(y / 2.5)) % 2) == 0, np.abs(np.sin(x / 2.5 * math.pi)), np.abs(np.sin(y / 2.5 * math.pi)))
    base = tint(34, 84, 52)
    base = base * 0.40 + 0.60 * (base @ np.array([0.2126, 0.7152, 0.0722], F)) * np.array([1.08, 1.0, 0.88], F)      # years of sun have taken half the green
    A.lay(g * 1.0, base * (1 + 0.07 * n1 + 0.10 * (we - 0.5) + 0.04 * n3)[:, None], 0.42 + 0.06 * n2, 0.0)
    A.lay(q("greenb") * 0.5, tint(58, 104, 74), 0.5)
    fold = np.zeros(A.k, F)
    white = np.zeros(A.k, F)
    for d, size, off in ((x + 1240, 413.3, 0), (y, 372.5, 0)):
        e = (d + 6 * n1) / size
        k = np.round(e)
        dist = (e - k) * size
        sign = np.where((k.astype(int) + off) % 2 == 0, 1.0, -1.0)
        in_ = (k > 0.5) & (k < (6 if size > 400 else 6) - 0.5 + 0.0 * off)
        fold += in_ * sign * 2.6 * np.exp(-np.abs(dist) / 9.0)
        white = np.maximum(white, in_ * np.exp(-(dist / 1.3) ** 2) * (0.6 + 0.7 * n2))
    cr = fbm(np.stack([x, y, 0 * x], 1), (150, 60, 100), 21, 4, 0.55, 1) + 0.6 * fbm(np.stack([x, y, 0 * x], 1), (40, 90, 100), 22, 4, 0.55, 1)
    A.h += g * (fold + 1.5 * cr + 0.05 * we) * np.where(q("greenb"), -1, 1)
    A.lay(g * np.clip(white, 0, 1) * 0.65, (0.30, 0.38, 0.32), 0.66)                # the film has cracked white along the folds
    A.lay(g * sm(0.50, 1.10, cr) * 0.05, (0.20, 0.30, 0.24), 0.52)
    worn_tarp(A, g, x, y, n, fold, cr)
    coat(A, q("hem"), tint(44, 58, 47), 0.60, n=n)
    coat(A, q("eye"), (0.44, 0.33, 0.15), 0.42, 0.9, n=n)
    A.lay(q("eyeh") * 1.0, (0.004, 0.004, 0.004), 0.95)
    twist = np.sin(l[:, 0] * 1.5 + l[:, 1] * 2)
    A.lay(q("cord") * 1.0, np.where((twist > 0.55)[:, None], tint(190, 60, 34), tint(206, 200, 184)) * (1 + 0.2 * n2)[:, None], 0.80)
    A.h += q("cord") * 0.25 * twist
    coat(A, q("steel"), (0.25, 0.245, 0.24), 0.5, 0.8, n=n)
    A.lay(q("steel") * sm(-0.2, 0.3, n2) * 0.8, (0.13, 0.06, 0.028), 0.9, 0.05)
    coat(A, q("pole"), (0.42, 0.425, 0.42), 0.40, 0.9, n=n)
    A.lay(q("pole") * A.lines(4, 500, (10, 140), 1, 0.2) * 0.6, (0.2, 0.2, 0.2), 0.6, 0.6)
    coat(A, q("rubber"), (0.022, 0.022, 0.023), 0.75, n=n)
    b = q("batten")                                                                  # sawn softwood, grey, two nail holes with rust round them
    gr = fbm(l * V3(1, 1, 0.03).astype(F), 6, 31, 5, 0.6)
    A.lay(b * 1.0, np.array([0.30, 0.235, 0.160], F) * (1 + 0.45 * gr + 0.15 * n3)[:, None], 0.85)
    A.lay(b * sm(0.0, 0.4, n1 + 0.4 * gr) * 0.7, np.array([0.22, 0.205, 0.180], F) * (1 + 0.4 * gr)[:, None], 0.9)
    A.h += b * 0.22 * gr
    for zz in (-520, 40, 585):
        d = np.hypot(l[:, 1] - 4, l[:, 2] - zz)
        A.lay(b * sm(16, 2, d + 5 * n2) * 0.7, (0.10, 0.045, 0.02), 0.9)
        A.lay(b * sm(2.4, 1.6, d), (0.01, 0.008, 0.006), 0.9)
    s = q("sack")                                                                    # woven white plastic, grey with cement
    ws = np.sin(p[:, 2] * 1.6) * np.sin((p[:, 0] + p[:, 1]) * 1.15)
    A.lay(s * 1.0, np.array([0.50, 0.49, 0.455], F) * (1 + 0.14 * ws + 0.18 * n1)[:, None], 0.72)
    A.h += s * 0.22 * ws
    A.lay(s * np.clip(0.55 + 0.9 * n2 + 0.4 * n1, 0, 1) * 0.75, DUST * (0.62 + 0.3 * n3)[:, None], 0.95)
    # the mats
    f = q("foil")
    dim = np.sin(l[:, 0] * TAU / 11) * np.sin(l[:, 1] * TAU / 11)
    w2 = fbm(l, 46, 51, 5, 0.6, 1)
    A.lay(f * 1.0, np.array([0.60, 0.605, 0.60], F) * (1 + 0.10 * w2)[:, None], 0.26 + 0.12 * w2, 0.95)
    A.h += f * (0.45 * dim + 0.55 * w2)
    A.lay(f * sm(0.30, 0.55, fbm(l, 60, 52, 5) + 0.3 * w2) * 0.8, tint(62, 92, 132), 0.8, 0.0)             # where the foil has rubbed off the foam
    coat(A, q("foam", "foamr"), tint(58, 88, 130), 0.88, n=n)
    # sleeping bags
    for part, col, seed, rough in (("navy", (24, 36, 72), 61, 0.52), ("olive", (84, 86, 52), 62, 0.80)):
        m = q(part)
        fine = fbm(l * V3(1, 160, 1).astype(F), 34, seed, 4, 0.55, 1)
        rip = ((l[:, 0] % 6) < 0.5) | (((l[:, 1] * 220) % 6) < 0.5)
        A.lay(m * 1.0, tint(*col) * (1 + 0.20 * n1 + 0.22 * fine + 0.07 * rip)[:, None], rough + 0.08 * n2)
        A.h += m * (1.5 * fine + 0.04 * rip)
        vv, ca = l[:, 0] / 1985.0, np.cos(l[:, 1])
        ca = np.sign(ca) * np.abs(ca) ** 0.80
        kk = sm(0.56, 0.74, vv) * sm(0.985, 0.93, vv)
        lay_ = (part == "navy") & (np.sin(l[:, 1]) > 0.0) & (kk > 0.01) & (ca > 1 - 1.02 * kk - 0.06)
        seam = m * sm(0.44, 0.20, l[:, 2] % 10)
        A.lay(seam * 0.55, tint(*col) * 0.45, 0.85)
        A.h -= seam * 1.0
        A.lay(m * ((l[:, 2] % 10) < 0.16) * (np.sin(l[:, 1] * 220 * 1.7) > 0) * 0.5, tint(*[min(255, c + 70) for c in col]), 0.8)
        A.lay(m * lay_ * 1.0, tint(150, 74, 40) * (1 + 0.22 * fine + 0.12 * n1)[:, None], 0.68)
    A.lay(q("navyin") * 1.0, tint(150, 74, 40) * (1 + 0.25 * n2)[:, None], 0.68)
    A.h += q("navyin") * 1.6 * fbm(l, 60, 66, 4, 0.55, 1)
    ol = q("olive")
    A.lay(ol * np.clip(0.15 + 1.1 * n1 + 0.5 * n2, 0, 1) * 0.40, (0.055, 0.050, 0.036), 0.9)
    A.lay(ol * sm(0.25, 0.5, fbm(p, 120, 71, 4)) * 0.35, (0.24, 0.22, 0.15), 0.9)                          # washed out where it was scrubbed
    for cx, cy, wx, wy, deg in ((520, 1.10, 74, 60, 8), (1130, 1.9, 120, 52, -24), (1220, 1.86, 110, 52, 38), (1540, 0.8, 60, 60, 3)):       # tape, silver once
        a = math.radians(deg)
        dx, dy = l[:, 0] - cx, (l[:, 1] - cy) * 220
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        t = ol & (np.abs(u) < wx + 1.5 * np.sin(v * 1.1)) & (np.abs(v) < wy / 2)
        A.lay(t * 1.0, np.array([0.30, 0.305, 0.31], F) * (1 + 0.25 * n2 + 0.06 * np.sin(u * 2.4))[:, None], 0.45 + 0.15 * n2, 0.35)
        A.h += t * 0.7
        A.lay(t * sm(wy / 2 - 7, wy / 2, np.abs(v) + 3 * n2) * 0.8, (0.05, 0.045, 0.036), 0.85, 0.0)
    worn_bags(A, n)
    zi = q("zip")
    A.lay(zi * 1.0, (0.020, 0.021, 0.026), 0.75)
    teeth = zi & (np.abs(l[:, 1]) < 3.4) & (l[:, 2] < 0.5)
    A.lay(teeth * 1.0, np.where(((l[:, 0] % 3) < 1.7)[:, None], (0.16, 0.15, 0.13), (0.01, 0.01, 0.01)), 0.45, 0.3)
    A.h += teeth * ((l[:, 0] % 3) < 1.7) * 0.8
    new = q("navy", "navyin", "green", "greenb")
    dirt(A, n, 130, corners=0.7, up=0.30, thick=0.55, but=q("eyeh") | new)
    dirt(A, n, 90, corners=0.6, up=0.16, thick=0.45, but=~new)


# ------------------------------------------------------------------ 7. what people left
def outline(f, lo, hi, step, space):
    return G.contour(f, lo, hi, step, space)


def glasses(m, o="SM_Below22_Glasses"):
    """Folded, lying on its arms, the front looking up. x of the drawing: along the front; y: up the nose."""
    def eye(x, y, s, grow=0.0):
        qx, qy = np.abs(x - s * 34.5) - (14.5 + grow), np.abs(y + 1.5 * s * 0) - (9.5 + grow)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 10.5

    def frame(x, y):
        d = np.minimum(eye(x, y, -1, 4.0), eye(x, y, 1, 4.0))
        br = np.maximum(np.abs(x) - 14, np.abs(y - 9.5 + 0.018 * x * x) - 3.4)
        ear = np.maximum(np.abs(np.abs(x) - 62) - 7.5, np.abs(y - 12.5) - 4.2)
        k = 3.0
        for b in (br, ear):
            h = np.clip(0.5 + 0.5 * (b - d) / k, 0, 1)
            d = b + (d - b) * h - k * h * (1 - h)
        return d
    out = outline(frame, (-80, -32), (80, 32), 0.25, 1.1)
    holes = [outline(lambda x, y, s=s: eye(x, y, s), (-80, -32), (80, 32), 0.25, 1.2)[::-1] for s in (-1, 1)]
    tilt = rot((0, 1, 0), -7.0)                                       # the lower rims touch the ground, the hinges lie on the arms
    up = V3(2, 0, 9.5)

    def put(P):
        """front coordinates (along, up the nose, out) into the world: out is up, up the nose is away from the reader."""
        P = np.asarray(P, float)
        return np.stack([-P[..., 1], P[..., 0], P[..., 2] - 0.0016 * P[..., 0] ** 2], -1) @ tilt.T + up
    m.slab("shell", out, holes, 4.0, 1.1, lambda q, h: put(np.column_stack([q, h])), step=2.4, obj=o, dens=7.0)
    for s, h in zip((-1, 1), holes):
        c = h[::-1]
        mid = c.mean(0)
        rings = [mid + (c - mid) * k for k in (0.0, 0.35, 0.7, 1.012)]
        n = len(c)
        for sg in (1, -1):
            V = np.concatenate([[put([*mid, 0.6 + sg * 0.8 + 1.4])]] + [put(np.column_stack([r_, np.full(n, 0.6 + sg * 0.8 + 1.4 * (1 - k * k))])) for r_, k in zip(rings[1:], (0.35, 0.7, 1.0))])
            j = np.arange(n)
            T = [np.stack([0 * j, 1 + j, 1 + (j + 1) % n], 1)]
            for a in range(2):
                b0, b1 = 1 + a * n, 1 + (a + 1) * n
                T += [np.stack([b0 + j, b1 + j, b1 + (j + 1) % n], 1), np.stack([b0 + j, b1 + (j + 1) % n, b0 + (j + 1) % n], 1)]
            T = np.concatenate(T)
            uv = np.concatenate([[mid], rings[1], rings[2], rings[3]])
            m.add("lensg", V, T if sg > 0 else T[:, ::-1], uv, obj=o, dens=3.0)
    for s, deep in ((-1, -7.0), (1, -12.5)):                         # the arms, one over the other behind the front
        t = np.array([0, 6, 20, 60, 95, 112, 126, 138.0])
        along = s * 66 - s * t * 0.985
        y = np.array([12.5, 12.5, 12.3, 11.4, 9.0, 3.5, -8.0, -21.0]) + (s > 0) * 1.5
        z = np.array([-2.0, deep * 0.8, deep, deep, deep, deep, deep, deep])
        P = put(np.stack([along, y, z], 1))
        P = spline(P, 44)
        strap(m, o, "shell", P, put(V3(0, 1, 0)) - put(V3(0, 0, 0)), np.interp(np.linspace(0, 1, 44), [0, 0.1, 0.6, 0.85, 1.0], [7.5, 6.5, 4.6, 6.0, 5.0]), 2.8, dens=7.0)
        if s < 0:
            m.tube("hinge", put(np.array([[s * 63.5, 9, -2.4], [s * 63.5, 16, -2.4]])), 1.5, 10, obj=o, dens=7.0)
        else:                                                        # this one broke at the hinge and has tape round it, three turns and a corner that will not stay down
            q = np.linspace(0, 1, 9)
            m.tube("tape", put(np.stack([s * (70.5 - 17 * q), 12.6 + 0 * q, -2.2 - 6.2 * q * q], 1)), np.array([3.6, 4.7, 5.1, 5.3, 5.2, 5.3, 5.0, 4.6, 3.4]), 14, obj=o, dens=7.0)
            strap(m, o, "tape", put(np.array([[s * 60, 9.0, 1.8], [s * 59.5, 6.5, 3.4], [s * 59, 4.5, 6.6], [s * 58.2, 4.0, 9.0]])), put(V3(1, 0, 0)) - put(V3(0, 0, 0)), 7.5, 0.35, dens=6.0)


def key(m, o="SM_Below22_Key"):
    """A door key lying flat, the ribbon through its eye in a loose loop with a knot in it."""
    def shape(x, y):
        head = np.maximum(np.hypot(x, y) - 12.2, np.abs(y) - 11.2)
        blade = np.maximum(np.maximum(np.abs(x - 24) - 16, y - 4.1), -4.1 - y)
        cut = 9.0
        for i, d in enumerate((2.4, 1.0, 2.9, 1.7, 2.6)):
            u = np.abs(x - (18.5 + 4.0 * i))
            cut = np.minimum(cut, y - (-4.1 + d) + np.maximum(u - 0.7, 0) * 1.05)
        tip = (x - 40) * 0.75 + np.abs(y - 0.8) * 0.75 + 1.0
        neck = np.maximum(np.abs(x - 11.5) - 3.0, np.abs(y) - 4.9)
        return np.minimum(np.minimum(head, neck), np.maximum(np.maximum(blade, -cut), tip))
    out = outline(shape, (-16, -16), (46, 16), 0.12, 0.7)
    a = np.linspace(0, TAU, 26)[:-1]
    hole = np.stack([-6.2 + 3.1 * np.cos(-a), 3.1 * np.sin(-a)], 1)
    M = rot((0, 0, 1), 24.0)
    m.slab("brass", out, [hole], 2.1, 0.35, lambda q, h: np.column_stack([q, h + 1.5]) @ M.T + V3(8, -30, 0), step=1.4, obj=o, dens=5.0)
    e = V3(-6.2, 0, 1.5) @ M.T + V3(8, -30, 0)
    r = rng(4)
    knot = e + V3(-30, 24, 4.0)
    for i, pts in enumerate(([e + V3(6, -5, -0.6), e + V3(0, 0, 0.5), e + V3(-9, 7, 3.6), e + V3(-20, 15, 3.0), knot],
                             [e + V3(6, -5, -0.6), e + V3(1, -2, 4.6), e + V3(-8, 3, 6.0), e + V3(-19, 12, 6.0), knot],
                             [knot, knot + V3(-34, 20, -2.4), knot + V3(-92, 14, -2.6), knot + V3(-128, 52, -1.0), knot + V3(-104, 104, 3.0), knot + V3(-44, 128, -2.0), knot + V3(16, 104, -2.4), knot + V3(34, 58, 1.0), knot + V3(18, 20, 1.6), knot],
                             [knot, knot + V3(10, -16, -1.0), knot + V3(8, -38, -2.8), knot + V3(16, -56, -2.8)], [knot, knot + V3(24, -8, 0.4), knot + V3(46, -4, -2.6), knot + V3(58, 6, -2.4)])):
        n = 90 if i == 2 else 26
        P = spline(np.array(pts), n)
        T = unit(np.gradient(P, axis=0))
        flat = np.cross([0, 0, 1.0], T)
        roll = (0.55 * np.sin(np.linspace(0, 9, n) + 1) + 1.5 * np.exp(-((np.linspace(0, 1, n) - 0.55) / 0.07) ** 2)) if i == 2 else 0.35 * np.sin(np.linspace(0, 4, n) + i)
        S = flat * np.cos(roll)[:, None] + V3(0, 0, 1) * np.sin(roll)[:, None]
        P[:, 2] = np.maximum(P[:, 2], 0.5 + 4.6 * np.abs(np.sin(roll)))
        strap(m, o, "ribbon", P, S, 9.5, 0.28, dens=4.0)
    m.soft("ribbon", lambda X: np.linalg.norm((X - knot) / [7.5, 5.6, 4.2], axis=1) * 5 - 5 + 0.9 * np.sin(X[:, 0] * 1.1 + X[:, 1] * 0.8) + 0 * r.random(), knot - [10, 8, 7], knot + [10, 8, 7], 0.6, 900, obj=o, dens=4.0)


def satchel(m, o="SM_Below22_Satchel"):
    """A child's bag that stands by itself, a little sunk together; the strap on the reader's right hangs open and lifts the flap's corner."""
    W, H, D = 300.0, 226.0, 88.0

    def slump(P):
        q = P.copy()
        t = np.clip(q[..., 2] / H, 0, 1)
        q[..., 0] += 9 * np.sin(t * math.pi) * np.cos(q[..., 1] / W * math.pi) * np.sign(q[..., 0] + 1e-6) - 14 * t * t
        q[..., 1] += 7 * t * np.sin(t * 2.2)
        q[..., 2] -= 7 * t * np.cos(q[..., 1] / W * math.pi * 1.0)
        return q
    m.box("body", (0, 0, H / 2), (D, W, H), 7.0, n=(4, 14, 11), deform=slump, obj=o, dens=0.8)
    # the flap: from the back's upper edge over the top and down the front; its corner on the right stands off
    nu, nv = 34, 30
    y = np.linspace(-W / 2 - 3, W / 2 + 3, nu)
    path = np.array([[-D / 2 - 2, H - 34], [-D / 2 - 3, H - 8], [-D / 2 + 8, H + 4], [0, H + 5], [D / 2 - 6, H + 4], [D / 2 + 6, H - 8], [D / 2 + 9, H - 40], [D / 2 + 10, H - 90], [D / 2 + 9, H - 150]])
    c = spline(path, nv)
    Y, _ = np.meshgrid(y, np.arange(nv), indexing="ij")
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    s0 = np.interp(1.0, [0, 1], [s[13], s[13]])
    X = np.broadcast_to(c[:, 0], (nu, nv)).copy()
    Z = np.broadcast_to(c[:, 1], (nu, nv)).copy()
    lift = np.radians(124.0) * sm(-95, 128, y)[:, None] ** 1.25 * sm(s0 - 8, s0 + 34, s)[None]
    px, pz = c[13]
    dx, dz = X - px, Z - pz
    X, Z = px + dx * np.cos(lift) - dz * np.sin(lift), pz + dx * np.sin(lift) + dz * np.cos(lift)
    r = np.clip((s - (s[-1] - 34)) / 34, 0, 1)                        # its lower corners are round
    y2 = Y * (1 - 0.085 * (1 - np.sqrt(np.clip(1 - r * r, 0, 1)))[None] * (np.abs(Y) / (W / 2)) ** 4)
    q = slump(np.stack([0 * X, y2, np.minimum(Z, H)], -1)) - np.stack([0 * X, y2, np.minimum(Z, H)], -1)
    P = np.stack([X, y2, Z], -1) + q
    rest = np.stack(np.meshgrid(y, s, indexing="ij"), -1)
    sheet(m, o, P, 2.6, ("flapin", "flap"), rest=rest, dens=1.0, rim="flaprim")
    # two straps with their buckles: the left one is done up, the right one hangs out of the flap
    for sg in (-1, 1):
        i = int(np.argmin(np.abs(y - sg * 82)))
        line = P[i, 10:].copy()
        N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))[i, 10:]
        line -= N * 2.6
        if sg < 0:
            e = line[-1]
            tail = np.array([e + V3(0.5, 0, -14), e + V3(-1, 0, -34), e + V3(-1, 0, -52)])
        else:
            e = line[-1]
            d = unit(line[-1] - line[-3])
            tail = np.array([e + d * 16 + V3(0, 0, -3), e + d * 34 + V3(2, 2, -13), e + d * 48 + V3(0, 5, -31)])
        L = spline(np.concatenate([line, tail]), 46)
        strap(m, o, "strap", L, V3(0, 1, 0), 21, 2.2, dens=1.1)
        b = np.array([D / 2 + 9.5, sg * 82 + 1, H - 176]) if sg < 0 else np.array([D / 2 + 4.5, sg * 82 + 2, H - 176])
        for y0, y1, z0, z1 in ((-15, 15, -13, -10), (-15, 15, 10, 13), (-15, -12, -13, 13), (12, 15, -13, 13)):
            bx(m, o, "buckle", (0, y0, z0), (3.2, y1, z1), 1.0, None, None, dens=1.6) if False else m.box("buckle", b + V3(1.6, (y0 + y1) / 2, (z0 + z1) / 2), (3.2, y1 - y0, z1 - z0), 1.0, obj=o, dens=1.6)
        m.tube("buckle", [b + V3(2.4, -12, 0), b + V3(4.4, 0.0, 0.5), b + V3(3.6, 12.5, 0)] if sg < 0 else [b + V3(2.4, -12, 0), b + V3(8, -6, 5), b + V3(14, -1, 9)], 1.1, 7, obj=o, dens=1.6)
        strap(m, o, "strap", np.array([b + V3(-1.2, 0, 16), b + V3(-0.4, 0, 0), b + V3(-0.8, 0, -24), b + V3(-3.0, 0, -44)]), V3(0, 1, 0), 21, 2.0, dens=1.1)
    # the handle, and the long strap that lies behind it on the ground
    h = spline(np.array([[-10, -52, H - 2], [-12, -46, H + 16], [-14, -20, H + 27], [-14, 20, H + 27], [-12, 46, H + 14], [-10, 52, H - 4]]), 30)
    strap(m, o, "strap", h, V3(1, 0, 0), 17, 4.5, dens=1.1)
    t = spline(np.array([[-D / 2 + 6, -W / 2 - 4, H - 30], [-D / 2 - 6, -W / 2 - 14, H - 90], [-D / 2 - 26, -W / 2 - 26, 60], [-D / 2 - 50, -W / 2 - 30, 7], [-D / 2 - 92, -W / 2 + 40, 3], [-D / 2 - 104, 0, 3.4], [-D / 2 - 74, W / 2 - 50, 3],
                         [-D / 2 - 46, W / 2 + 34, 7], [-D / 2 - 14, W / 2 + 24, 74], [-D / 2 + 6, W / 2 + 4, H - 40]]), 110)
    T = unit(np.gradient(t, axis=0))
    up = sm(70, 12, t[:, 2])[:, None]
    S = unit(np.cross([0, 0, 1.0], T) + 1e-6) * up + V3(1, 0, 0) * (1 - up)
    strap(m, o, "strap", t, S, 24, 2.0, dens=0.9)
    for y0 in (-W / 2 - 3, W / 2 + 3):
        m.tube("buckle", np.array([[-9, y0, H - 34], [-9, y0 * 1.02, H - 44], [9, y0 * 1.02, H - 44], [9, y0, H - 34]]) + V3(-D / 2 + 10, 0, 6), 1.5, 8, obj=o, dens=1.4)


def hearing(m, o="SM_Below22_HearingAid"):
    """A case like a powder box, open; grey foam with two beds, one empty."""
    R, z0 = 36.0, 15.0
    m.lathe("case", [(0.01, 0.6), (30, 0.4), (33.4, 1.6), (R, 5.0), (R, z0 - 1.4), (R - 0.6, z0), (R - 2.2, z0), (R - 2.4, z0 - 3.0)], 72, obj=o, dens=4.0, cuts=(2,))
    # the foam: a round of it, its beds pressed in as the things lie
    r, a = np.linspace(0, R - 2.3, 34), np.linspace(0, TAU, 97)
    A_, R_ = np.meshgrid(a, r, indexing="ij")
    x, y = R_ * np.cos(A_), R_ * np.sin(A_)

    def bed(x, y, s):
        t = np.clip((x + 15) / 30, 0, 1)
        cy = s * 13.5 + s * 5.0 * np.sin(t * math.pi) - s * 2
        return np.hypot(np.maximum(np.abs(x) - 11.5, 0), y - cy) - 6.8
    z = z0 - 2.0 - 7.6 * sm(1.2, -1.4, np.minimum(bed(x, y, -1), bed(x, y, 1))) + 0.35 * fbm(np.stack([x, y, 0 * x], -1).reshape(-1, 3), 9, 3, 3).reshape(x.shape) - 1.4 * sm(R - 5, R - 2.3, R_)
    m.grid("foam2", np.stack([x, y, z], -1), np.stack([x, y], -1), np.stack([x, y, z], -1), flip=True, obj=o, dens=4.0)
    # the lid stands open behind it
    M, h = rot((0, 1, 0), -104.0), V3(-R + 0.6, 0, z0 + 0.6)

    def lid(P):
        return (np.asarray(P, float) - V3(-R, 0, 0)) @ M.T + h
    prof = [(R - 2.4, 0.4), (R - 2.2, 0.0), (R - 0.4, 0.0), (R, 1.2), (R, 8.0), (33.2, 11.4), (29, 12.8), (0.01, 13.4)]
    m.lathe("case", prof, 72, M, h - V3(-R, 0, 0) @ M.T, obj=o, dens=4.0, cuts=(5,))
    m.lathe("caseb", [(0.01, 11.2), (28, 10.8), (32.4, 8.6), (R - 2.4, 0.4)], 72, M, h - V3(-R, 0, 0) @ M.T, obj=o, dens=2.6)
    u, v = np.meshgrid(np.linspace(0, TAU, 97), np.linspace(0, 30.5, 28), indexing="ij")
    lx, ly = v * np.cos(u), v * np.sin(u)
    egg = 6.4 - 2.0 * (np.sin(lx * TAU / 9.5) * np.sin(ly * TAU / 9.5)) + 1.6 * sm(27, 30.5, v)
    m.grid("foam2", lid(np.stack([lx, ly, egg], -1)), np.stack([lx, ly], -1), np.stack([lx, ly, egg + 100], -1), flip=False, obj=o, dens=2.6)
    m.tube("case", [[-R - 0.6, -9, z0 + 0.4], [-R - 0.6, 9, z0 + 0.4]], 2.0, 12, obj=o, dens=4.0)
    bx(m, o, "case", (R - 1.0, -6.5, z0 - 6.0), (R + 2.4, 6.5, z0 - 0.6), 1.0, dens=4.0)

    # the one aid: a curved body, its hook, a clear tube, a mould that fits one ear in the world
    def body(X):
        q = X - V3(0, 13.5, 10.2)
        t = np.clip((q[:, 0] + 14) / 28, 0, 1)
        c = np.stack([-14 + 28 * t, 5.0 * np.sin(t * math.pi) - 2, 0.6 + 0 * t], 1)
        w = 3.1 + 1.7 * np.sin(np.clip(t * 1.05, 0, 1) * math.pi) ** 0.7
        return np.linalg.norm((q - c) * [1, 1, 0.80], axis=1) - w
    m.soft("aid", body, (-22, 4, 3), (22, 26, 18), 0.55, 2600, obj=o, dens=5.0)
    P = spline(np.array([[13.5, 12.6, 11.4], [18.0, 11.4, 13.0], [21.0, 7.5, 14.4], [20.5, 2.0, 14.6], [17.0, -1.6, 13.6], [12.5, -1.5, 13.0]]), 26)
    m.tube("clear", P, 1.15, 9, obj=o, dens=5.0)
    m.soft("mould", lambda X: np.minimum(np.linalg.norm((X - V3(9.5, -1.6, 12.6)) / [4.6, 5.2, 3.6], axis=1) - 1, np.linalg.norm((X - V3(5.6, -4.4, 13.4)) / [2.6, 2.4, 4.4], axis=1) - 1) * 3 - 0.35 * np.sin(X[:, 0] * 1.3) * np.sin(X[:, 1] * 1.1),
           (1, -10, 6), (17, 6, 20), 0.55, 1500, obj=o, dens=5.0)
    m.tube("button2", [[-4, 15.8, 14.4], [-4, 15.9, 15.3]], 1.5, 14, obj=o, dens=5.0)


def left(m):
    glasses(m)
    key(m)
    satchel(m)
    hearing(m)
    for o in dict.fromkeys(i["obj"] for i in m.isl):                  # everything stands on the ground, not in it
        z = min(i["P"][..., 2].min() for i in m.isl if i["obj"] == o)
        for i in m.isl:
            if i["obj"] == o:
                i["P"] = i["P"] - V3(0, 0, z)


LABEL = (108.0, 186.0)                                                 # middle of the name label inside the flap: along the bag, and how far down the flap from its back edge


def paint_left(A):
    p, l, q = A.p, A.l, A.on
    n = n1, n2, n3 = noises(A, 60)
    edge = sm(0.25, 0.8, 1 - A.rays(20, 3.0, inner=True, bias=0.06))
    coat(A, np.ones(A.k), (0.3, 0.3, 0.3), 0.6, n=n)
    # glasses: brown horn that never saw a cow, dull where fingers and an ear have been
    s = q("shell")
    tort = fbm(p, 9, 11, 4, 0.55)
    A.lay(s * 1.0, np.where((tort > 0.02)[:, None], (0.105, 0.044, 0.014), (0.022, 0.011, 0.006)) * (1 + 0.4 * n3)[:, None], 0.24 + 0.12 * n2)
    A.lay(s * np.clip(edge + 0.5 * n2 - 0.35, 0, 1) * 0.35, (0.16, 0.10, 0.06), 0.55)
    A.lay(q("hinge") * 1.0, (0.40, 0.33, 0.18), 0.4, 0.9)
    t = q("tape")
    we = np.sin(p[:, 0] * 9) * np.sin(p[:, 1] * 9)
    A.lay(t * 1.0, np.array([0.56, 0.53, 0.46], F) * (1 + 0.12 * we + 0.15 * n2)[:, None], 0.85)
    A.h += t * (0.05 * we + 0.10 * (np.sin(l[:, 0] * 1.1) > 0.7))
    A.lay(t * np.clip(0.35 + 1.2 * n2, 0, 1) * 0.55, (0.17, 0.135, 0.09), 0.85)
    # key: brass, worn bright on the bow's edges, brown in the cuts; the number of its blank and nothing else
    b = q("brass")
    A.lay(b * 1.0, np.array([0.50, 0.36, 0.13], F) * (1 + 0.15 * n1)[:, None], 0.36 + 0.10 * n2, 1.0)
    A.lay(b * np.clip(0.60 + 0.9 * fbm(p, 14, 21, 4) - 1.1 * edge, 0, 1) * 0.8, (0.145, 0.092, 0.040), 0.58, 0.5)
    kx = l[:, 0]
    gr = b & (np.abs(l[:, 1] - 1.2) < 0.75) & (kx > 11) & (kx < 38)
    A.lay(gr * 1.0, (0.06, 0.040, 0.02), 0.7, 0.4)
    A.h -= gr * 0.5
    ring = b & (np.abs(np.hypot(l[:, 0], l[:, 1]) - 10.0) < 0.25)
    A.h -= ring * 0.10
    rb = q("ribbon")
    ln = np.sin(l[:, 0] * 7.0)
    A.lay(rb * 1.0, tint(24, 104, 58) * (1 + 0.10 * ln + 0.22 * n1)[:, None], 0.34 + 0.12 * n2)              # satin, creased, faded along the middle
    A.h += rb * (0.03 * ln + 0.16 * fbm(l, 14, 23, 3, 0.55, 1))
    A.lay(rb * np.clip(0.2 + 1.1 * n2, 0, 1) * 0.40, (0.12, 0.115, 0.085), 0.8)
    A.lay(rb * sm(4.0, 4.7, np.abs(l[:, 1])) * 0.35, tint(120, 170, 130), 0.6)
    # satchel: red coated cloth, cracked where it bends, scuffed to the weave at the corners
    red = q("body", "flap", "flaprim")
    grain = fbm(p, 2.6, 31, 3, 0.6, 1)
    A.lay(red * 1.0, tint(128, 26, 28) * (1 + 0.14 * n1 + 0.10 * grain)[:, None], 0.46 + 0.08 * n2)
    A.h += red * 0.10 * grain
    A.lay(red * np.clip(0.15 + 0.5 * n1, 0, 1) * 0.22, tint(150, 58, 52), 0.56)
    A.lay(q("flapin") * 1.0, np.array([0.33, 0.30, 0.25], F) * (1 + 0.16 * n2 + 0.10 * np.sin(p[:, 1] * 4) * np.sin(p[:, 2] * 4))[:, None], 0.9)
    A.h += q("flapin") * 0.08 * np.sin(p[:, 1] * 4) * np.sin(p[:, 2] * 4)
    w = edge * 0.62 + 0.62 * fbm(p, 26, 33, 6, 0.6) + 0.10 * n3
    sc = red * sm(0.52, 0.60, w + 0.10 * sm(40, 5, p[:, 2]))
    A.lay(sc, np.array([0.34, 0.27, 0.22], F) * (1 + 0.3 * n3)[:, None], 0.92)
    A.h -= sc * 0.12
    bend_ = q("flap") * np.exp(-((l[:, 1] - 78) / 14) ** 2) + q("flap") * np.exp(-((l[:, 1] - 36) / 10) ** 2)
    ck = fbm(l * V3(0.12, 1, 1).astype(F), 5, 35, 4, 0.6, 1)
    A.lay(bend_ * sm(0.30, 0.55, ck) * 0.8, (0.30, 0.20, 0.17), 0.85)
    st = np.zeros(A.k, bool)
    fl = q("flap", "flapin")
    st |= fl & (np.abs(np.abs(l[:, 0]) - 146.5) < 0.8) & (np.sin(l[:, 1] * 1.5) > -0.3)
    st |= fl & (np.abs(l[:, 1] - (l[:, 1].max() * 0 + 262)) < 0.8) & (np.sin(l[:, 0] * 1.5) > -0.3)
    A.lay(st * 1.0, (0.55, 0.50, 0.42), 0.8)
    A.h += st * 0.25
    # a strip across the flap that shines back at a lamp: silver, honeycombed, cracked in the middle
    rs = q("flap") & (np.abs(l[:, 1] - 196) < 12.5)
    f1, f2, _ = G.cells(np.stack([l[:, 0], l[:, 1] * 1.0, 0 * p[:, 2]], 1), 3.4, 5, 0.12)
    hc = sm(0.10, 0.02, f2 - f1)
    A.lay(rs * 1.0, np.array([0.70, 0.72, 0.70], F) * (1 - 0.35 * hc + 0.06 * n2)[:, None], 0.26, 0.35)
    A.h += rs * (0.35 - 0.12 * hc)
    A.lay(rs * sm(0.30, 0.5, fbm(l * V3(1, 0.3, 1).astype(F), 16, 37, 5, 0.6, 1)) * 0.75, (0.20, 0.17, 0.15), 0.8, 0.0)
    A.lay(q("flap") * (np.abs(np.abs(l[:, 1] - 196) - 13.6) < 1.2) * 0.8, tint(210, 190, 40), 0.5)
    # the name label inside: white woven tape sewn on with blue thread, a strawberry stitched at its left end; the rest is left free for a name
    fi = q("flapin")
    lx, ly = l[:, 0] - LABEL[0], l[:, 1] - LABEL[1]
    lab = fi & (np.abs(lx) < 32) & (np.abs(ly) < 11)
    A.lay(lab * 1.0, np.array([0.66, 0.645, 0.59], F) * (1 + 0.05 * np.sin(lx * 6) * np.sin(ly * 6) + 0.08 * n2)[:, None], 0.85)
    A.h += lab * 0.35
    hem = lab & ((np.abs(np.abs(lx) - 30) < 0.5) | (np.abs(np.abs(ly) - 9.2) < 0.5)) & (np.sin((lx + ly) * 2.2) > -0.2)
    A.lay(hem * 1.0, tint(40, 70, 150), 0.7)
    bx_, by_ = -(lx - 21.0), -ly                                      # seen from inside the flap hangs the other way round
    berry = lab & (np.hypot(bx_ * (1.0 + 0.10 * np.clip(-by_, 0, 9) * 0.6), by_ + 0.6) < 5.4)
    A.lay(berry * 1.0, tint(186, 30, 40), 0.7)
    A.lay(berry * (np.sin(bx_ * 2.1) * np.sin(by_ * 2.1) > 0.75) * 1.0, tint(236, 214, 120), 0.7)
    leaf = lab & (np.abs(by_ - 5.6) < 1.8) & (np.abs(bx_) < 4.2 - 0.6 * np.abs(np.sin(bx_ * 2.4)))
    A.lay(leaf * 1.0, tint(40, 110, 50), 0.7)
    A.h += (berry | leaf) * 0.3
    x = q("strap")
    A.lay(x * 1.0, np.array([0.150, 0.068, 0.028], F) * (1 + 0.3 * n2 + 0.2 * grain)[:, None], 0.52)
    A.lay(x * np.exp(-((np.abs(l[:, 1]) - 8.2) / 0.4) ** 2) * (np.sin(l[:, 0] * 1.8) > -0.3) * 0.7, (0.46, 0.38, 0.26), 0.8)
    A.lay(x * sm(0.45, 0.7, w) * 0.7, (0.27, 0.17, 0.10), 0.75)
    coat(A, q("buckle"), (0.42, 0.41, 0.38), 0.36, 0.95, n=n)
    A.lay(q("buckle") * sm(0.0, 0.4, n2) * 0.6, (0.13, 0.095, 0.06), 0.7, 0.3)
    # the little case: ivory plastic, its hinge grey with fingers; foam; the aid
    c = q("case", "caseb")
    A.lay(c * 1.0, tint(206, 200, 184) * (1 + 0.05 * n1 + 0.04 * n3)[:, None], 0.36 + 0.06 * n2)
    sc2 = A.lines(6, 1300, (2, 16), 1.0, 0.4)
    A.lay(c * sc2 * 0.35, (0.30, 0.28, 0.24), 0.55)
    A.h += q("case") * (np.abs(p[:, 2] - 10.5) < 0.35) * (p[:, 0] > -36) * -0.25
    A.lay(c * np.clip(0.2 + 0.9 * n2, 0, 1) * 0.30, (0.22, 0.19, 0.145), 0.7)
    fo = q("foam2")
    por = fbm(p, 1.1, 41, 3, 0.6)
    A.lay(fo * 1.0, np.array([0.085, 0.088, 0.094], F) * (1 + 0.35 * por + 0.2 * n1)[:, None], 0.97)
    A.h += fo * 0.10 * por
    A.lay(fo * sm(0.2, 0.6, n2) * 0.25, (0.22, 0.21, 0.19), 0.97)
    A.lay(q("aid", "button2") * 1.0, tint(188, 158, 128) * (1 + 0.06 * n1)[:, None], 0.34)
    A.lay(q("aid") * (np.abs(p[:, 0] + 9.0) < 0.22) * 0.9, (0.05, 0.04, 0.03), 0.7)
    A.h -= q("aid") * (np.abs(p[:, 0] + 9.0) < 0.22) * 0.12
    A.lay(q("aid") * (np.hypot(p[:, 0] - 5, (p[:, 1] - 16.4)) < 0.7) * (p[:, 2] > 12) * 1.0, (0.02, 0.015, 0.012), 0.8)
    A.lay(q("button2") * 1.0, tint(120, 92, 70), 0.4)
    A.lay(q("clear") * 1.0, (0.52, 0.50, 0.42), 0.16)
    A.lay(q("mould") * 1.0, tint(214, 176, 158) * (1 + 0.08 * n2)[:, None], 0.20)
    A.lay(q("aid", "mould") * np.clip(0.1 + 0.9 * n2, 0, 1) * 0.25, (0.25, 0.19, 0.13), 0.6)
    # four days of dust: thin on the small things, thick at the bag's foot
    small = ~q("body", "flap", "flapin", "flaprim", "strap", "buckle")
    glass = q("lensg")
    A.lay(glass * 1.0, (0.30, 0.31, 0.31), 0.10)
    dirt(A, n, 105, corners=0.7, up=0.0, but=small, thick=0.60)
    A.lay(small * (~glass) * sm(0.35, 0.95, A.n[:, 2]) * np.clip(0.55 + 0.30 * n2 + 0.45 * n3, 0, 1) * 0.30, DUST * (0.95 + 0.2 * n3)[:, None], 0.95, 0.0)
    A.lay((~small) * sm(0.35, 0.95, A.n[:, 2]) * np.clip(0.60 + 0.35 * n2 + 0.45 * n3, 0, 1) * 0.42, DUST * (0.95 + 0.2 * n3)[:, None], 0.95, 0.0)


GROUPS = {"Camp": (lambda m: (tarp(m), bags(m)), paint_camp, 4096, 2048, 420.0), "Left": (left, paint_left, 2048, 2048, 40.0, 330)}
