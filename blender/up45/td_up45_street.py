"""THE DROP - mission 4.5: what drifts in the drowned street: the pram and the board that came off a shop.

  python3 blender/up45/td_up45_street.py [Pram,Sign]            writes export/up45/SM_Up45_<name>.fbx, T_Up45_<name>_*

Pram: its length along x, its nose at +x and a little up, for it drifts on its back wheels; origin at its middle on the water's line, 12 cm under the rim. Sign: it lies flat, its writing up, x the way one
reads; origin at its middle. Millimetres here, y the other way round than in Unreal."""
import sys

from td_up45_kit import F, G, PI, TAU, V3, bake, cells, coat, edges, fbm, math, np, places, read, rng, rot, sm, spline, strap, torn, unit, words, write

AY, AX = rot((1, 0, 0), 90), rot((0, 1, 0), 90)
TILT = rot((0, 1, 0), -6)
CREAM, IRON = (0.330, 0.285, 0.190), (0.092, 0.046, 0.024)
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"


# ------------------------------------------------------------------ the pram
def half(u):
    return 215 * np.sqrt(np.clip(1 - np.abs(u) ** 3, 0, 1))


def rim(u):
    return 120 + 45 * np.abs(u) ** 2.6


def deep(u):
    return 330 * np.clip(1 - np.abs(u) ** 2.2, 0, 1) ** 0.62


def hull(u, f, t=0.0):
    """u: from its back (-1) to its nose (1); f: from the left rim (0) through the keel to the right one (pi); t: that much further in."""
    c, s = np.cos(f), np.sin(f)
    return np.stack([(500 - t) * u, np.maximum(half(u) - t, 0) * np.sign(c) * np.abs(c) ** 0.62, rim(u) - np.maximum(deep(u) - t, 0) * np.abs(s) ** 0.72], -1)


PIV, HOOP, TURN = V3(-150, 0, 136), 440.0, (4.0, 26.0, 52.0, 79.0)


def hoop(a, v):
    """A bow of the hood that stands a degrees up from lying backwards; v from its left foot (0) to its right one (1)."""
    c, s, a = np.cos(PI * v), np.sin(PI * v), np.radians(a)
    r = HOOP * np.abs(s) ** 0.55
    return PIV + np.stack([-r * np.cos(a), 219 * np.sign(c) * np.abs(c) ** 0.55, r * np.sin(a)], -1)


def wheel(m, at, seed, lost, wob=0.0, gap=0.0):
    k = dict(obj="Pram", dens=0.8)
    g = rng(seed)
    M = rot((1, 0, 0), g.uniform(-2, 2)) @ AY
    turn = g.uniform(0, 360)
    M = M @ rot((0, 0, 1), turn)
    bent = (lambda a: wob / 290 * np.sin(a * 2 + 1)) if wob else None
    m.lathe("ironwheel", [(284, 0), (283, -8), (291, -10), (295, -8), (294, 0), (295, 8), (291, 10), (283, 8), (284, 0)], 64, M, at, wob=bent, smooth=50, **k)
    q = np.linspace(0, TAU, 9) + PI / 2
    m.lathe("tyre", [(300 + 8.6 * math.cos(-a), 8.6 * math.sin(-a)) for a in q[::-1]], 64, M, at, arc=(gap, TAU), smooth=70, **k)
    m.lathe("ironwheel", [(0.01, -34), (12, -34), (14, -31), (14, -25), (27, -24), (27, -20), (16, -18), (16, 18), (27, 20), (27, 24), (14, 25), (14, 32), (11, 38), (0.01, 40)], 20, M, at, smooth=35, **k)
    for i in range(28):
        s = 1 if i % 2 else -1
        a = TAU * i / 28
        b = a + (0.42 if i % 4 < 2 else -0.42)
        P0, P1 = V3(25 * math.cos(b), 25 * math.sin(b), 22 * s), V3(285 * math.cos(a), 285 * math.sin(a), 2 * s)
        if i in lost:
            if lost[i]:                                                # broken off and bent aside
                P1 = P0 + (P1 - P0) * lost[i]
                P1 = P1 + g.normal(0, 26, 3)
            else:
                continue
        m.tube("spoke", np.array([P0, P0 + (P1 - P0) * 0.5 + (g.normal(0, 7, 3) if i in lost else 0), P1]) @ M.T + at, 1.7, 5, obj="Pram", dens=0.45)


def pram(m):
    k = dict(obj="Pram", dens=1.0)
    g = rng(8)
    # the body: thin boards bent over ribs, outside and inside, a moulding on its rim and one below it
    u, f = np.sin(np.linspace(-1, 1, 81) * PI / 2), np.linspace(0, PI, 45)
    U, W = np.meshgrid(u, f, indexing="ij")
    for name, t, flip in (("hull", 0.0, False), ("hullin", 10.0, True)):
        P = hull(U, W, t)
        L = np.stack([500 * U, rim(U) - P[..., 2], W], -1)
        a = np.concatenate([np.zeros((1, 45)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)])
        b = np.concatenate([np.zeros((81, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
        b = b - b[:, 22:23]
        a = np.where(np.abs(a - a[40:41]) > 0, (a - a[40:41]), 0)
        for i, j in ((0, 23), (22, 45)):                               # two halves that meet along the keel
            m.grid(name, P[:, i:j], np.stack([a, b], -1)[:, i:j], L[:, i:j], flip=flip, dens=1.0 if t == 0 else 0.7, smooth=60, **{"obj": "Pram"})
    t = np.linspace(-1, 1, 70)
    a = np.sin(t * PI / 2)
    ring = np.concatenate([np.stack([500 * a, half(a), rim(a) + 3], 1), np.stack([500 * a, -half(a), rim(a) + 3], 1)[::-1][1:]])
    ring = ring * [0.992, 0.978, 1]
    m.tube("rim", ring, 11.5, 12, caps=False, **k)
    for s in (0, 1):
        a = np.linspace(-0.955, 0.955, 60)
        P = hull(a, np.full(60, 0.175))
        m.tube("bead", P * [1, 1 - 2 * s, 1], 4.6, 8, **k)
    # silt in it, what lies in the silt
    x = np.linspace(-1, 1, 64)
    X = 396 * np.sin(x * PI / 2)
    top = lambda x, y: -52 + 30 * fbm(np.stack([x, y, 0 * x], -1), 190, 4, 3).reshape(np.shape(x)) + 7 * fbm(np.stack([x, y, 0 * x], -1), 40, 5, 3).reshape(np.shape(x)) - 24 * x / 390 + 18 * (y / 170) ** 2      # noqa: E731
    v = X / 490
    s = np.clip((rim(v) + 52 + 24 * X / 390) / np.maximum(deep(v) - 10, 1), 0, 1) ** (1 / 0.72)
    wide = (half(v) - 10) * np.sqrt(np.clip(1 - s * s, 0, 1)) ** 0.62 + 2
    Y = wide[:, None] * np.linspace(1, -1, 34)[None]
    X = np.repeat(X[:, None], 34, 1)
    m.grid("silt", np.stack([X, Y, top(X, Y)], -1), np.stack([X, Y], -1), flip=True, dens=1.1, smooth=80, **{"obj": "Pram"})
    for i in range(13):
        x, y = g.uniform(-300, 250), g.uniform(-110, 110)
        z = float(top(np.array([x]), np.array([y]))[0])
        m.box("stone", (0, 0, 0), (g.uniform(18, 66), g.uniform(14, 44), g.uniform(5, 13)), 2.5, M=rot(g.normal(0, 1, 3), g.uniform(0, 34)) @ rot((0, 0, 1), g.uniform(0, 180)), at=(x, y, z + 1), seg=1, **k)
    m.lathe("tin", [(0.01, 0), (36, 0), (39, 3), (40, 66), (42, 69), (40, 71), (38, 68), (37, 6), (0.01, 4)], 28, rot((0.3, 1, 0), 74), (150, 40, float(top(np.array([150.0]), np.array([40.0]))[0]) + 24), smooth=35, **k)
    a = spline(np.array([(-260, -60, -20), (-150, -20, -32), (-40, 40, -22), (60, 70, 6), (120, 84, 44)], float), 30)
    m.tube("twig", a, np.linspace(9, 4, 30), 8, **k)
    # the hood: four bows, cloth that hangs in folds between them, torn
    v = np.linspace(0, 1, 60)
    for i, d in enumerate(TURN):
        m.tube("bow", hoop(d + 1.6 * np.sin(PI * v) * (-1) ** i, v), 5.0, 8, **k)
    nu, nv = 28, 88
    S, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    for i in range(3):
        A, B = hoop(TURN[i], W[0]), hoop(TURN[i + 1], W[0])
        chord = np.linalg.norm(A - B, axis=1)
        P = A[None] * (1 - S[..., None]) + B[None] * S[..., None]
        mid = math.radians((TURN[i] + TURN[i + 1]) / 2)
        roof = np.sin(PI * W) ** 1.4
        down = roof[..., None] * (V3(0.55 * math.cos(mid), 0, -0.55 * math.sin(mid) - 0.60)) + (1 - roof)[..., None] * np.stack([0 * W, -np.sign(0.5 - W) * (0.55 if i != 1 else -0.35), 0 * W], -1)
        Q = np.stack([W * 1000 + 377 * i, S * 160, 0 * W], -1)
        fold = 0.15 * np.sin(S * TAU * 1.5 + 2 * i + 2.2 * fbm(Q, 260, 20 + i, 2).reshape(S.shape)) * np.sin(PI * S) + 0.30 * fbm(Q * [1, 0.35, 1], 120, 30 + i, 3).reshape(S.shape) * np.sin(PI * S)
        sag = chord[None] * (0.40 * 4 * S * (1 - S) + fold)
        P = P + down * sag[..., None]
        rest = np.stack([W * 1180, S * 262.0], -1)
        n = fbm(np.concatenate([rest, 0 * rest[..., :1] + 500 * i], -1), 70, 40 + i, 4).reshape(S.shape) * 0.55
        hole = lambda s0, v0, a, b: np.hypot((S - s0) / a, (W - v0) / b) - 1 + n * 1.3          # noqa: E731
        f = np.minimum.reduce({0: [hole(0.62, 0.30, 0.20, 0.055), hole(0.35, 0.83, 0.14, 0.030)],
                               1: [hole(0.55, 0.42, 0.42, 0.115), hole(0.93, 0.70, 0.15, 0.13), hole(0.30, 0.13, 0.12, 0.022)],
                               2: [hole(0.95, 0.24, 0.40, 0.10), hole(0.60, 0.66, 0.26, 0.060), hole(1.02, 0.52, 0.17, 0.09), hole(0.15, 0.90, 0.10, 0.018)]}[i])
        f = np.minimum(f, 1.0) + 0.02 * n
        # what is torn loose hangs lower, the nearer to the tear the more
        P[..., 2] -= 46 * roof * np.sin(PI * np.clip(S, 0, 1)) ** 0.5 * sm(0.7, 0.0, f)
        e = np.minimum(S, 1 - S)
        torn(m, "Pram", P[:, ::-1], rest[:, ::-1] * [-1, 1], f[:, ::-1], 1.6, ("cloth", "lining", "fray"), lambda q: (q[:, 0] < 0.02) | (q[:, 0] > 0.98), 1.0, e[:, ::-1])
    for i, (d, v0, long, w) in enumerate(((52, 0.40, 150, 34), (52, 0.45, 96, 22), (79, 0.27, 190, 40), (79, 0.55, 120, 26), (26, 0.36, 70, 24), (79, 0.21, 88, 18))):      # strips that hang from the bows
        p = hoop(d, np.array([v0]))[0]
        s = np.linspace(0, 1, 14)
        P = p + np.stack([12 * np.sin(s * 3 + i) - 8, 10 * np.sin(s * 2.3 + 2 * i), 4 - long * s], 1)
        a = i * 0.9 + 1.3 * s
        strap(m, "Pram", "strip", P, np.stack([np.cos(a), np.sin(a), 0 * a], 1), w * (1 - 0.65 * s ** 2 + 0.10 * np.sin(9 * s + i)), 1.6, 1.0)
    for s in (-1, 1):                                                  # the irons at its sides that held it up
        y = s * 232
        a, b = PIV + V3(6, 0, -34), hoop(TURN[3], np.array([0.16]))[0]
        c = (a + b) / 2 + V3(66, 0, 6)
        for p, q in ((a, c), (c, b)):
            P = np.stack([p + (q - p) * t for t in np.linspace(0, 1, 6)]) + V3(9, 0, 0) * np.sin(np.linspace(0, PI, 6))[:, None]
            P[:, 1] = y
            strap(m, "Pram", "iron", P, np.cross(unit(np.gradient(P, axis=0)), V3(0, 1, 0)), 13.0, 4.0, 0.9)
        for p in (a, b, c):
            m.lathe("iron", [(0.01, -9), (9, -9), (11, -6), (11, 5), (7, 9), (0.01, 10)], 14, rot((1, 0, 0), -90 * s), (p[0], y, p[2]), smooth=40, **k)
        m.box("iron", (PIV[0], s * 222, 92), (46, 6, 96), 2, **k)
        # the handle's bars go round the outside of the hood
        P = spline(np.array([(-255, s * 208, 10), (-330, s * 236, 46), (-460, s * 249, 96), (-610, s * 243, 205), (-712, s * 208, 318), (-742, s * 188, 352)], float), 34)
        m.tube("iron", P, 7.2, 10, **k)
        m.box("iron", (-262, s * 206, 12), (62, 9, 34), 3, **k)
        # what carried the body: rails, springs like the letter C, straps of leather
        P = spline(np.array([(-352, s * 150, -236), (-180, s * 150, -252), (0, s * 150, -258), (180, s * 150, -252), (352, s * 150, -236)], float), 24)
        strap(m, "Pram", "iron", P, V3(0, 1, 0), 24.0, 9.0, 0.6)
        for e in (-1, 1):
            q = np.linspace(-PI / 2, PI * 0.80, 26)
            r = 66 - 9 * np.linspace(0, 1, 26)
            P = np.stack([e * (352 + r * np.cos(q)), 0 * q + s * 150, -166 + r * np.sin(q)], 1)
            strap(m, "Pram", "iron", P, V3(0, 1, 0), 27.0, 7.0, 0.7)
            b = P[-1]
            u0 = e * 0.42
            under = hull(np.array([u0]), np.array([PI / 2 - s * 0.62]))[0]
            strap(m, "Pram", "leather", spline(np.array([b + V3(0, 0, 3), (b + under) / 2 + V3(0, 0, -20), under + V3(0, 0, -4)]), 12), V3(0, 1, 0), 24.0, 5.0, 0.7)
    grip = np.linspace(-186, 186, 24)
    m.tube("iron", [(-742, y, 352) for y in (-196, -100, 0, 100, 196)], 6.0, 10, **k)
    m.tube("china", np.stack([0 * grip - 742, grip, 0 * grip + 352], 1), 12.5 + 2.6 * np.cos(grip / 186 * PI / 2) ** 2, 18, smooth=60, **k)
    for s in (-1, 1):
        m.lathe("brass", [(0.01, 182), (15, 182), (17, 185), (17, 194), (12, 202), (0.01, 206)], 18, AY @ rot((1, 0, 0), 180 * (s > 0)), (-742, 0, 352), smooth=40, **k)
    for x, bend in ((-330, 0), (330, 1)):
        P = np.array([(x, y, -236 - (14 * max(0, y - 120) / 140 if bend else 0)) for y in np.linspace(-262, 262, 14)], float)
        m.tube("iron", P, 9.5, 10, **k)
    wheel(m, V3(-330, 258, -236), 3, {3: 0.0, 4: 0.55, 11: 0.0, 12: 0.0, 20: 0.4}, 7.0, 0.9)
    wheel(m, V3(-330, -258, -236), 5, {8: 0.0, 17: 0.7, 18: 0.0}, 3.0)
    for i in m.isl:                                                    # its back lies lower than its nose
        i["P"] = i["P"] @ TILT.T


def paint_pram(A):
    p, n, l = A.p, A.n, A.l
    q = (p @ TILT.astype(F)).astype(F)                                 # its own place, before it was turned
    e = edges(A)
    n1, n2, n3 = fbm(q, 210, 1), fbm(q, 36, 2), fbm(q, 5, 3, 3)
    A.lay(np.ones(A.k, F), (0.06, 0.055, 0.05), 0.85, 0.0)
    # ---- the body: coach paint in many coats, dark green, gone dull and cracked like dry mud, two cream lines round it
    out = A.on("hull", "rim", "bead")
    side = A.on("hull")
    grain = fbm(np.stack([q[:, 0] * 0.06, l[:, 1], q[:, 1] * 0.3], 1).astype(F), 7, 5, 3)
    wood = (0.105, 0.082, 0.058)
    split = np.zeros(A.k, F)
    for z0, x0, x1, s in ((118, -460, -40, 1), (176, 40, 420, 1), (150, -300, 260, -1), (212, -120, 330, -1)):       # boards that have sprung
        d = np.abs(l[:, 1] - z0 - 7 * fbm(q * np.array([0.35, 0.2, 0.2], F), 30, 7 + z0, 3))
        split = np.maximum(split, side * (np.sign(q[:, 1]) == s) * sm(2.0, 0.7, d / (0.15 + 0.85 * sm(0, 90, np.minimum(q[:, 0] - x0, x1 - q[:, 0])))) * (q[:, 0] > x0) * (q[:, 0] < x1))
    loose = 0.055 + 0.10 * sm(0.05, 0.35, n1)
    bare = coat(A, out, (0.024, 0.047, 0.031), 11, np.maximum(e, 0.75 * sm(12, 2, np.abs(l[:, 1] - 150) * 0 + 9)) * A.on("rim", "bead") * 0.45 + 0.8 * sm(0.4, 0.9, split) * side, 0.09, None, 0.66, 0.42, 0.0, (0.215, 0.180, 0.130), 17.0, (wood, 0.92, 0.0))
    more = side * sm(0.0, 0.05, loose * 1.9 - cells(q + 3 * n3[:, None], 24, 77)[2])
    A.lay(more * (1 - bare), (0.215, 0.180, 0.130), 0.88)
    A.lay(more * sm(-0.05, 0.12, n2 + 0.5 * n3), wood, 0.92)
    bare = np.maximum(bare, more)
    a, b, _ = cells(q * np.array([0.8, 1, 1], F), 11.0, 21)
    crack = out * (1 - bare) * sm(0.075, 0.020, b - a) * sm(-0.25, 0.15, n1 + 0.4 * n2)
    A.lay(crack * 0.75, (0.014, 0.017, 0.013), 0.90)
    A.h -= 0.16 * crack + 1.6 * split
    A.lay(split, (0.018, 0.015, 0.012), 0.95)
    A.lay(bare * out * sm(0.05, 0.45, grain), (0.062, 0.049, 0.036), 0.94)
    A.h += bare * out * 0.22 * grain
    f = np.minimum(l[:, 2], PI - l[:, 2])
    for f0, w in ((0.232, 0.0070), (0.262, 0.0036)):
        A.lay(side * (1 - bare) * (1 - 0.7 * crack) * sm(w + 0.002, w - 0.001, np.abs(f - f0)) * sm(-0.55, -0.20, n2 + 0.6 * n3), CREAM, 0.72)
    A.lay(A.on("bead", "rim") * (1 - bare) * sm(-0.1, 0.25, n2 + 0.5 * n3) * 0.35, (0.110, 0.105, 0.085), 0.85)
    # ---- inside: cream oilcloth, brown with a hundred years of water
    i_ = A.on("hullin")
    A.lay(i_, (0.225, 0.198, 0.140), 0.86)
    A.lay(i_ * np.clip(0.45 + 1.0 * n1 + 0.7 * n2, 0, 0.9), (0.110, 0.085, 0.052), 0.90)
    A.lay(i_ * sm(150, 60, q[:, 2] + 60 * n1 + 30) * 0.7, (0.068, 0.054, 0.037), 0.92)
    a, b, c = cells(q, 26, 31)
    A.lay(i_ * sm(0.30, 0.18, a + 0.35 * n3) * (c < 0.30) * 0.8, (0.040, 0.040, 0.034), 0.95)
    peel = i_ * (cells(q + 4 * n3[:, None], 30, 33)[2] < 0.06 + 0.30 * places(q, 34, 150, 0.12))
    A.lay(peel, wood, 0.94)
    A.h -= 0.25 * peel
    # ---- silt, stones, the mug, the twig
    s = A.on("silt")
    A.lay(s, np.array([0.082, 0.066, 0.046], F) * (1 + 0.45 * n2 + 0.35 * n3)[:, None], 0.72)
    A.lay(s * sm(-60, -20, q[:, 2] + 40 * n2) * 0.55, (0.128, 0.108, 0.080), 0.90)
    A.h += s * (0.9 * n3 + 1.6 * n2)
    A.lay(A.on("stone"), np.array([0.075, 0.074, 0.072], F) * (1 + 0.5 * n2 + 0.3 * n3)[:, None], 0.88)
    A.lay(A.on("stone") * np.clip(0.4 + 1.4 * n2, 0, 0.9), (0.090, 0.073, 0.050), 0.92)
    t = A.on("tin")
    A.lay(t, (0.290, 0.285, 0.265), 0.55)
    chip = t * np.maximum(sm(0.05, 0.30, n2 + 0.8 * n3 + 0.55 * e - 0.10), sm(4, 1, np.abs(l[:, 1] - 1e5)))
    A.lay(chip, (0.030, 0.022, 0.018), 0.85, 0.1)
    A.lay(chip * sm(0.0, 0.3, n3), (0.095, 0.044, 0.022), 0.92)
    A.lay(t * np.clip(0.35 + 1.2 * n1 + 0.8 * n2, 0, 0.8), (0.090, 0.073, 0.050), 0.90)
    A.lay(A.on("twig"), np.array([0.050, 0.038, 0.027], F) * (1 + 0.5 * n3)[:, None], 0.93)
    # ---- the hood: black oilcloth, its skin broken in the folds and where the bows rub, canvas under it
    c = A.on("cloth", "strip")
    A.lay(c, (0.021, 0.020, 0.020), 0.74)
    A.lay(c * np.clip(0.25 + 0.9 * n1 + 0.8 * n2, 0, 0.75), (0.052, 0.049, 0.044), 0.88)
    a, b, _ = cells(np.stack([l[:, 0], l[:, 1], 0 * l[:, 0]], 1).astype(F), 6.5, 51)
    skin = c * sm(0.10, 0.02, b - a) * sm(-0.10, 0.25, n2 + 0.4 * n1)
    A.lay(skin * 0.7, (0.105, 0.092, 0.070), 0.92)
    A.h -= 0.10 * skin
    rub = A.on("cloth") * sm(0.055, 0.012, l[:, 2]) * sm(-0.15, 0.20, n2 + 0.7 * n3)
    fold = A.on("cloth") * sm(0.12, 0.30, fbm(np.stack([l[:, 0] * 0.12, l[:, 1], 0 * l[:, 0]], 1).astype(F), 26, 53, 3) + 0.4 * n3)
    A.lay(np.maximum(rub, 0.8 * fold), (0.128, 0.112, 0.082), 0.93)
    A.h -= 0.12 * np.maximum(rub, fold)
    i_ = A.on("lining")
    A.lay(i_, np.array([0.074, 0.076, 0.078], F) * (1 + 0.10 * np.sin(l[:, 0] * TAU / 2.2) * np.sin(l[:, 1] * TAU / 2.2))[:, None], 0.93)
    A.lay(i_ * np.clip(0.35 + 1.1 * n1 + 0.7 * n2, 0, 0.85), (0.070, 0.056, 0.038), 0.94)
    a, b, w = cells(q, 17, 55)
    A.lay(i_ * sm(0.34, 0.16, a + 0.4 * n3) * (w < 0.22) * 0.55, (0.170, 0.172, 0.150), 0.96)
    A.lay(A.on("fray"), np.array([0.165, 0.142, 0.100], F) * (1 + 0.5 * n3)[:, None], 0.95)
    # ---- iron: some black enamel left, scale and rust
    ir = A.on("iron", "bow", "ironwheel", "spoke")
    A.lay(ir, IRON, 0.92, 0.05)
    A.lay(ir * sm(-0.05, 0.35, n2 + 0.6 * n3), (0.112, 0.057, 0.029), 0.94)
    A.lay(ir * sm(0.05, 0.30, -n2 + 0.4 * n1) * 0.85, (0.040, 0.026, 0.020), 0.90, 0.05)
    enamel = A.on("iron", "ironwheel") * sm(0.10, 0.16, 0.6 * n1 + 0.9 * n2 + 0.25 * n3)
    A.lay(enamel, (0.022, 0.021, 0.021), 0.66)
    A.h += ir * (0.55 * n3 + 0.35 * n2) + 0.25 * enamel
    A.lay(A.on("leather"), np.array([0.040, 0.028, 0.020], F) * (1 + 0.5 * n2)[:, None], 0.88)
    t = A.on("tyre")
    A.lay(t, (0.050, 0.047, 0.043), 0.92)
    a, b, _ = cells(q, 8, 61)
    A.lay(t * sm(0.12, 0.03, b - a) * 0.8, (0.014, 0.013, 0.012), 0.95)
    A.h -= 0.35 * t * sm(0.12, 0.03, b - a)
    c = A.on("china")
    A.lay(c, (0.300, 0.288, 0.250), 0.42)
    a, b, _ = cells(q, 19, 63)
    A.lay(c * sm(0.030, 0.008, b - a) * 0.85, (0.085, 0.060, 0.036), 0.70)
    A.lay(c * np.clip(0.18 + 0.9 * n1 + 0.9 * n2, 0, 0.6), (0.150, 0.122, 0.080), 0.72)
    b = A.on("brass")
    A.lay(b, (0.160, 0.112, 0.042), 0.55, 0.7)
    A.lay(b * sm(-0.1, 0.2, n2 + 0.5 * n3), (0.052, 0.062, 0.042), 0.88, 0.1)
    # ---- the water: what is under it wears a coat of silt, a line of scum where it ends, wet above it
    z = p[:, 2] + 5 * n2
    dry = ~A.on("silt")
    A.lay(dry * sm(6, -10, z) * np.clip(0.55 + 0.7 * n2 + 0.4 * n1, 0.2, 0.85), (0.066, 0.058, 0.040), 0.90)
    A.lay(dry * sm(0, 5, z) * sm(17, 9, z) * np.clip(0.5 + 1.0 * n3 + 0.6 * n2, 0, 0.8), (0.150, 0.130, 0.095), 0.94)
    A.c *= (1 - 0.30 * dry * sm(75, 15, z + 30 * n1) * (z > 5))[:, None]
    A.lay(np.clip(sm(0.5, 0.95, n[:, 2]) * (0.25 + 0.6 * n1), 0, 0.5) * (z > 20) * dry, (0.100, 0.085, 0.062), 0.94)
    A.lay(sm(0.55, 0.12, A.ao) * 0.65, (0.030, 0.025, 0.019), 0.94)
    A.h += 0.05 * n3


# ------------------------------------------------------------------ the shop's board
BOARD = (1500.0, 320.0)


def lie(x, y):
    """How the board has warped: it cups, and one end stands up."""
    return 5.0 * (y / 160) ** 2 + 9.0 * np.clip((x - 250) / 500, 0, 1) ** 2 - 2.0 * np.sin(x / 210)


def ragged(P, seed, much, step=11.0):
    """An outline with a point every step millimetres. P: (x, y, does the stretch that begins here splinter)."""
    g = rng(seed)
    out = []
    for a, b in zip(P, P[1:] + P[:1]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for t in np.arange(n) / n:
            j = g.uniform(-1, 1) * much if (a[2] and t > 0) else 0.0
            out.append((a[0] + (b[0] - a[0]) * t + j, a[1] + (b[1] - a[1]) * t))
    return np.array(out, float)


def sign(m):
    k = dict(obj="Sign", dens=1.0)
    lay = lambda p, h, z=0.0: np.column_stack([p[:, 0], p[:, 1], h + lie(p[:, 0], p[:, 1]) + z])          # noqa: E731
    # two boards; the upper one is split from its left end, a corner of the lower one is gone
    up = ragged([(-750, 2, 0), (0, 3, 0), (750, 1, 0), (750, 160, 0), (-750, 160, 0), (-750, 86, 0), (-420, 76, 0), (-96, 67, 0), (-420, 71.5, 0), (-750, 79, 0)], 1, 0)
    up[:, 1] += (np.abs(up[:, 1] - 77) < 14) * (up[:, 0] < -90) * (up[:, 0] > -749) * (4.0 * np.sin(up[:, 0] / 41) + 2.2 * np.sin(up[:, 0] / 17 + 1)) * sm(-90, -160, up[:, 0])
    m.slab("face", up, [], 21, 1.2, lambda p, h: lay(p, h), step=26, dens_back=0.35, **k)
    low = ragged([(-750, -160, 0), (560, -160, 1), (606, -112, 1), (668, -74, 1), (750, -58, 0), (750, -5, 0), (0, -2.5, 0), (-750, -1, 0)], 5, 11.0)
    m.slab("face", low, [], 21, 2.0, lambda p, h: lay(p, h, -2.4), step=26, dens_back=0.35, **k)
    # what is left of the moulding round it
    for c, s, turn in (((-250, 149, 17), (1000, 22, 15), 0), ((-739, 30, 17), (22, 232, 15), 0), ((-430, -149, 14.6), (560, 22, 15), 0)):
        m.box("mould", c, s, 5.0, M=rot((0, 0, 1), turn), seg=2, n=(12, 2, 1) if s[0] > s[1] else (1, 6, 1), deform=lambda q: q + np.stack([0 * q[..., 0], 0 * q[..., 0], lie(q[..., 0], q[..., 1])], -1), **k)
    for x, y in ((420, 151), (560, 147), (690, 150), (739, 90), (738, -20), (20, -150), (170, -148)):                # nails that held the rest
        m.lathe("nail", [(1.6, 8), (1.6, 17), (3.6, 17.4), (3.4, 18.6), (0.01, 19)], 8, rot((g_(x) * 2, 1, 0), 14 * g_(y)), (x, y, float(lie(x, y))), smooth=40, **k)
    for x in (-470, 505):
        m.box("back", (x, 0, -20 + float(lie(x, 0))), (64, 282, 19), 2.5, seg=1, **k)
    # the iron that held it: a flat bar behind the board, that comes up over its edge and ends in a curl; the heads of its bolts are in front
    q = np.linspace(0, 1.5 * PI, 22)
    r = 27 - 11 * q / q[-1]
    curl = np.stack([0 * q, 268 + r * np.sin(q), -14 + 27 - r * np.cos(q)], 1)
    P = np.concatenate([[(0, -150, -15), (0, -60, -15), (0, 40, -15), (0, 120, -14.5), (0, 165, -14), (0, 205, -14), (0, 240, -14)], curl])
    P[:, 0] = -560
    P[:, 2] += np.interp(P[:, 1], [-150, 160], [lie(-560, -150.0), lie(-560, 160.0)])
    strap(m, "Sign", "iron", P, V3(1, 0, 0), 34.0, 6.5, 0.9)
    for y in (-126, 126):
        m.lathe("iron", [(0.01, 17.5), (6, 17.2), (9.5, 15), (11, 11.5), (11, 9)][::-1], 14, at=(-560, y, float(lie(-560, y))), smooth=50, **k)


def g_(v):
    return math.sin(v * 12.9898) * 0.9


def paint_sign(A):
    p, n = A.p, A.n
    x, y = p[:, 0], p[:, 1]
    e = edges(A)
    n1, n2, n3 = fbm(p, 190, 1), fbm(p, 32, 2), fbm(p, 4.5, 3, 3)
    grain = fbm(np.stack([x * 0.045, y, p[:, 2]], 1).astype(F), 6.5, 5, 4)
    year = fbm(np.stack([x * 0.012, y + 5 * n1, p[:, 2]], 1).astype(F), 15, 6, 3)
    A.lay(np.ones(A.k, F), (0.06, 0.055, 0.05), 0.85, 0.0)
    w = A.on("face", "mould", "back")
    A.lay(w, np.array([0.128, 0.106, 0.080], F) * (1 + 0.55 * grain + 0.5 * year)[:, None], 0.93)
    A.lay(w * sm(0.12, 0.42, grain + 0.6 * year), (0.056, 0.045, 0.034), 0.95)
    A.h += w * (0.40 * grain + 0.35 * year)
    front = A.on("face") & (n[:, 2] > 0.55)
    # blue ground, cream letters with a red side, a thin line round it, as a sign writer did it
    px = 2.6
    size = (int((BOARD[1] + 40) * px), int((BOARD[0] + 40) * px))
    ink, side, frame = (np.zeros(size, F) for _ in range(3))
    words(ink, px, "TRIPE & COWHEEL", BOARD[0] / 2 + 16, 20 + 244, 198, ANTON, gap=5.5)
    for d in np.arange(1, 12, 0.6):
        words(side, px, "TRIPE & COWHEEL", BOARD[0] / 2 + 16 + d, 20 + 244 + d * 0.8, 198, ANTON, gap=5.5)
    for off, wide in ((26, 3.4), (33, 1.3)):
        a, b = int((20 + off) * px), int((20 + off + wide) * px)
        frame[a:b, a:-a] = frame[-b:-a, a:-a] = frame[a:-a, a:b] = frame[a:-a, -b:-a] = 1
    u, v = x + BOARD[0] / 2 + 20, 20 + BOARD[1] / 2 - y
    ink, side, frame = (read(k, px, u, v) for k in (ink, side, frame))
    # the paint has gone where the wood swelled: along the grain, at the ends, round the nails; the letters, laid on thicker, hold better
    a, b, i = cells(np.stack([x * 0.32, y, 0 * x], 1).astype(F) + 2.5 * n3[:, None], 9.0, 11)
    end = np.maximum(sm(120, 0, 750 - np.abs(x)), 0.8 * sm(40, 0, 160 - np.abs(y)))
    gone = 0.10 + 0.55 * end + 0.95 * n1 + 0.75 * year + 0.5 * n2 + 0.35 * sm(60, 10, np.hypot(np.abs(x) - 560, np.abs(y) - 126)) - 0.16 * np.maximum(ink, side)
    keep = front * (1 - sm(-0.03, 0.03, gone * 0.62 - i))
    A.lay(keep, (0.150, 0.140, 0.118), 0.85)
    keep = front * (1 - sm(-0.03, 0.03, gone * 0.86 - i))
    A.lay(keep, (0.016, 0.034, 0.062), 0.72)
    A.lay(keep * np.clip(0.42 + 1.1 * n1 + 0.5 * n2, 0, 0.85), (0.046, 0.066, 0.084), 0.84)
    thin = sm(-0.42, -0.12, n2 + 0.6 * n3 - 0.5 * year + 0.1)
    A.lay(keep * side * thin, (0.135, 0.022, 0.015), 0.74)
    A.lay(keep * frame * thin * 0.9, (0.250, 0.185, 0.070), 0.72)
    A.lay(keep * ink * thin, (0.300, 0.262, 0.180), 0.74)
    A.lay(keep * ink * thin * np.clip(0.2 + 1.2 * n1 + 0.8 * n2, 0, 0.6), (0.200, 0.165, 0.105), 0.82)
    A.h += 0.22 * keep + 0.05 * keep * ink
    crackle = keep * sm(0.060, 0.012, b - a)
    A.lay(crackle * 0.8, (0.020, 0.020, 0.019), 0.92)
    A.h -= 0.14 * crackle
    mo = A.on("mould")
    left = mo * (1 - sm(-0.03, 0.03, 0.42 + 0.8 * n1 + 0.8 * n2 + 0.5 * e - cells(p + 2 * n3[:, None], 9, 13)[2]))
    A.lay(left, (0.155, 0.110, 0.045), 0.78)
    A.h += 0.2 * left
    # iron, and the rust that ran from it into the wood; two holes and a brown ghost where the other one sat
    ir = A.on("iron", "nail")
    A.lay(ir, IRON, 0.92, 0.05)
    A.lay(ir * sm(-0.05, 0.35, n2 + 0.6 * n3), (0.112, 0.057, 0.029), 0.94)
    A.lay(ir * sm(0.05, 0.30, -n2 + 0.4 * n1) * 0.85, (0.038, 0.025, 0.019), 0.90, 0.05)
    A.h += ir * (0.6 * n3 + 0.4 * n2)
    fr = A.on("face")
    for x0, y0 in ((-560, 126), (-560, -126), (560, 126), (560, -126)):
        d = np.hypot((x - x0), (y - y0))
        A.lay(fr * sm(44, 10, d + 16 * n2 + 10 * grain) * 0.7, (0.090, 0.046, 0.024), 0.94)
        A.lay(front * sm(15, 11, np.abs(x - x0) + 4 * n2) * sm(0, -12, y - y0) * sm(-86, -30, y - y0 + 30 * n1) * 0.5, (0.090, 0.046, 0.024), 0.94)
        if x0 > 0:
            hole = front * sm(6.5, 5.2, d)
            A.lay(hole, (0.008, 0.007, 0.006), 0.96)
            A.h -= 3.0 * hole
    for x0, y0 in ((420, 151), (560, 147), (690, 150), (739, 90), (738, -20), (20, -150), (170, -148)):
        A.lay(fr * sm(16, 3, np.hypot((x - x0) * 0.6, y - y0) + 5 * n2) * 0.8, (0.080, 0.042, 0.023), 0.94)
    # it lay in the mud for a hundred years: silt in the grain, a film over all of it, green at one end
    A.lay(np.clip(0.10 + 0.55 * n1 + 0.5 * n2 + 0.35 * sm(0.1, 0.5, grain), 0, 0.55) * (n[:, 2] > 0.2), (0.098, 0.083, 0.058), 0.94)
    A.lay(np.clip(sm(-330, -760, x + 240 * n1) * (0.35 + 1.2 * n2), 0, 0.55) * w, (0.046, 0.054, 0.030), 0.94)
    A.lay(sm(0.55, 0.12, A.ao) * 0.7, (0.028, 0.023, 0.018), 0.95)
    A.h += 0.05 * n3


def build(names):
    if "Pram" in names:
        m = G.Mesh()
        m.cut = 760.0
        pram(m)
        A = bake("Pram", m, paint_pram, 4096, 2048, rays=28, far=140.0)
        write("Pram", [(A, "Pram", "Pram")], [((0, 0, -20), (900, 380, 300))])
    if "Sign" in names:
        m = G.Mesh()
        m.cut = 700.0
        sign(m)
        A = bake("Sign", m, paint_sign, 4096, 1024, rays=28, far=30.0)
        write("Sign", [(A, "Sign", "Sign")], [((0, 0, 0), (1500, 320, 40))])


if __name__ == "__main__":
    build(sys.argv[1].split(",") if len(sys.argv) > 1 else ["Pram", "Sign"])
