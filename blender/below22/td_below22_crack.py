"""THE DROP - the pressure ridge of mission 2.2: road, kerb and footway of Dalton Street have come up along a line, and cold air comes out of it. td_below22_props.py runs it.

It is made for the place where unreal/Python/td_ue_streetbelow.py puts it: ground(12.25, 3.35), turned by 78 degrees. The road, the kerb and the joints of the slabs lie in this mesh where they lie
there (their heights were measured in SM_Dalton_Street): the kerb crosses it half a metre from the middle, and beyond the kerb everything is ten centimetres lower. Millimetres, x along the crack,
from the road (-) to the houses (+); y up the street is negative here; the origin is the top of the footway.

What one can see are plates tilted towards the crack, what lies under them, crumbs, and the mouth: a skin a centimetre above the old ground. The street under it has no hole. The material of the skin
(M_Below22_Deep in td_ue_below22_props.py) follows the look into the crack for 60 cm through three pictures made here: T_Below22_Deep_S, how high the solid stands at every place of the plan, and
T_Below22_Deep_BC and _N, its two walls, side by side.
"""
import math
import os

import cv2
import numpy as np

from td_below22_kit import DUST, F, G, OUT, V3, fbm, noises, rot, sm, tint, unit

rng = np.random.default_rng
T = 0.2126                                                           # the kerb and the joints stand 12 degrees off square to the crack
NT = math.hypot(1, T)
KERB, BACK, Q1, Q2, J1, J2 = -562.3, -434.5, 178.9, 792.3, 102.2, 511.2      # x - T y of the kerb's two faces and two joints; two joints along the street: y = -J1 - T x, y = J2 - T x
# the footway's top every 100 mm, x from -600 to 1400, y from -600 to 600
FOOT = np.array([[-5, -4, -4, -4, -4, -4, -3, -3, -5, -5, -5, -3, -3], [-4, -4, -4, -4, -3, -3, -3, -6, -5, -4, -4, -2, -2], [-4, -3, -3, -3, -3, -2, -3, -5, -4, -3, -3, -2, -1],
                 [-3, -3, -3, -2, -2, -2, -2, -4, -3, -2, -1, -1, -1], [-2, -2, -2, -2, -1, -1, -2, -2, -1, -1, 0, 1, -1], [-1, -1, -1, -1, -1, -1, -1, 0, 0, 1, 2, 2, -10],
                 [-1, -1, 0, 0, 0, 0, 1, 1, 2, 3, 3, 3, -11], [-3, -1, 0, 0, 0, 2, 2, 3, 4, 4, 5, 5, -11], [-3, -3, -2, -1, 0, 6, 3, 4, 5, 6, 6, 6, -12], [-3, -2, -1, -1, 5, 5, 2, -2, -7, -10, 6, -12, -12],
                 [-2, -2, -1, 0, 5, 4, 0, -4, -8, -12, -13, -12, -12], [-2, -1, 0, 1, 4, 2, -2, -6, -10, -14, -11, -10, -10], [-1, 0, 0, 1, 3, 1, -3, -8, -12, -16, -9, -8, -8],
                 [-1, 0, 1, 2, 2, -1, -5, -9, -13, -17, -7, -7, -6], [-10, -11, -13, -8, -7, -5, -8, -11, -15, -7, -5, -5, -5], [-8, -9, -11, -7, -8, -10, -12, -14, -16, 2, 2, 0, -2],
                 [-6, -8, -10, -6, -7, -10, -12, -14, -16, 2, 1, 0, -2], [-5, -6, -8, -6, -7, -9, -11, -14, -16, 1, 0, -1, -3], [-3, -5, -5, -5, -7, -9, -11, -13, -15, 1, -1, -2, -4],
                 [-3, -4, -5, -5, -7, -9, -11, -13, 0, 0, -1, -3, -5], [-4, -5, -4, -6, -7, -9, -11, -13, 0, 0, -2, -4, -6]], F)
CX = [-1300, -1060, -860, -640, -500, -330, -120, 110, 330, 520, 760, 980, 1160, 1300]          # the crack's middle
CY = [35, 6, 46, 2, -10, -22, 24, -10, 38, 4, -30, 18, -12, 12]
GX = [-1300, -1180, -1000, -820, -640, -480, -300, -80, 160, 380, 600, 820, 1020, 1180, 1300]    # half its width between the lips
GH = [7, 32, 46, 62, 54, 74, 98, 122, 108, 92, 100, 72, 50, 36, 8]
MOUTH = 12.0                                                         # height of the skin over the footway; over the road 14 mm above the asphalt
DEEP = (-640.0, 20.0)                                                # black and white of the picture of heights


def road(x, y):
    return -135.2 - 0.0280 * x + 0.0065 * y


def foot(x, y):
    a, b = np.clip((np.asarray(x) + 600) / 100, 0, 19.999), np.clip((np.asarray(y) + 600) / 100, 0, 11.999)
    i, j = a.astype(int), b.astype(int)
    a, b = a - i, b - j
    return (FOOT[i, j] * (1 - b) + FOOT[i, j + 1] * b) * (1 - a) + (FOOT[i + 1, j] * (1 - b) + FOOT[i + 1, j + 1] * b) * a


def ground(x, y):
    return np.where(x - T * y < KERB, road(x, y), foot(x, y))


def crest(x):
    return np.interp(x, CX, CY)


def half(x):
    return np.interp(x, GX, GH)


# kind, side (-1 up the street, 1 down), how thick, edges (a, b, c, broken?): a x + b y < c, its hinge from (x, y) to (x, y), how high its lip stands at two places
PLATES = [
    ("asph", -1, 58, [(-1, 0.30, 1296, 1), (1, 0.42, -1030, 1), (-0.17, -1, 480, 1)], (-1300, -250, -880, -330), (-1300, 34, -900, 84)),
    ("asph", -1, 58, [(-1, -0.42, 1036, 1), (1, -T, KERB - 5.0, 0), (-0.10, -1, 490, 1)], (-900, -396, -560, -432), (-900, 104, -560, 92)),
    ("kerb", -1, 236, [(-1, T, -KERB + 7.5, 0), (1, -T, BACK - 1.5, 0), (0, -1, 415, 1)], (-650, -414, -380, -414), (-650, 66, -380, 74)),
    ("flag", -1, 63, [(-1, T, -BACK - 2.0, 0), (1, 0.55, -185, 1), (0.10, -1, 405, 1)], (-520, -452, -90, -416), (-450, 96, -90, 128)),
    ("flag", -1, 63, [(-1, -0.55, 192, 1), (1, -T, Q1 - 3, 0), (0.06, -1, 412, 1)], (-90, -416, 250, -398), (-90, 112, 180, 104)),
    ("flag", -1, 63, [(-1, T, -Q1 - 3, 0), (1, -T, Q2 - 3, 0), (-T, -1, J1 - 3, 0)], (180, -262, 800, -392), (180, 122, 800, 88)),
    ("flag", -1, 63, [(-1, T, -Q1 - 3, 0), (1, -T, Q2 - 3, 0), (T, 1, -J1 - 3, 0), (-0.04, -1, 440, 1)], (180, -446, 800, -470), (180, 44, 800, 26)),
    ("flag", -1, 63, [(-1, T, -Q2 - 3, 0), (1, 0.10, 1292, 1), (-T, -1, J1 - 3, 0)], (800, -272, 1300, -378), (800, 84, 1300, 44)),
    ("asph", 1, 58, [(-1, -0.25, 1290, 1), (1, 0.30, -838, 1), (-0.40, 1, 726, 1)], (-1300, 206, -880, 374), (-1300, 38, -900, 96)),
    ("asph", 1, 58, [(-1, -0.30, 846, 1), (1, -T, KERB - 5.0, 0), (-0.18, 1, 541, 1)], (-880, 383, -560, 440), (-880, 118, -560, 108)),
    ("kerb", 1, 236, [(-1, T, -KERB + 7.5, 0), (1, -T, BACK - 1.5, 0), (0, 1, 440, 1)], (-650, 440, -330, 440), (-650, 92, -330, 86)),
    ("flag", 1, 63, [(-1, T, -BACK - 2.0, 0), (1, 0.38, -20, 1), (0.02, 1, 432, 1)], (-440, 440, -60, 432), (-440, 118, -60, 146)),
    ("flag", 1, 63, [(-1, -0.38, 28, 1), (1, -T, Q1 - 3, 0), (0.0, 1, 444, 1)], (-60, 446, 260, 446), (-60, 128, 180, 118)),
    ("flag", 1, 63, [(-1, T, -Q1 - 3, 0), (1, -T, Q2 - 3, 0), (T, 1, J2 - 3, 0)], (180, 473, 800, 341), (180, 134, 800, 98)),
    ("flag", 1, 63, [(-1, T, -Q2 - 3, 0), (1, -0.16, 1286, 1), (T, 1, J2 - 3, 0)], (800, 341, 1300, 235), (800, 74, 1300, 40)),
]


def top(p, x, y):
    """How high this plate's upper face is."""
    kind, s, _, _, (x0, y0, x1, y1), (a, ha, b, hb) = p
    g = road if kind == "asph" else foot
    k = (np.asarray(x) - x0) / (x1 - x0)
    yo, gr = y0 + (y1 - y0) * k, g(x0, y0) + (g(x1, y1) - g(x0, y0)) * k
    l0, l1 = (crest(v) + s * half(v) for v in (a, b))
    yl = l0 + (l1 - l0) * (x - a) / (b - a)
    t = (y - yo) / np.where(np.abs(yl - yo) < 60, 60 * s * -1.0, yl - yo)
    return gr + 5.0 + (ha + (hb - ha) * np.clip((x - a) / (b - a), -0.3, 1.3)) * np.sign(t) * np.abs(t) ** 1.06


def within(p, x, y, more=0.0):
    ok = p[1] * (y - crest(x)) > half(x) - more
    for a, b, c, _ in p[3]:
        ok &= (a * x + b * y - c) / math.hypot(a, b) < more
    return ok


def surface(x, y):
    """The highest thing at a place, for what lies about."""
    z = ground(x, y)
    for p in PLATES:
        z = np.where(within(p, x, y), np.maximum(z, top(p, x, y)), z)
    return z


def shape(p, seed):
    kind, s, th, edges = p[:4]
    stony = kind == "asph"

    def field(X):
        x, y, z = X[:, 0], X[:, 1], X[:, 2]
        zt = top(p, x, y)
        under = zt - z
        n = fbm(X, 74 if stony else 120, seed, 4, 0.5)
        f1, _, _ = G.cells(X, 15.0 if stony else 19.0, seed + 3, 0.9)
        plan = X * V3(1, 1, 0.22).astype(F)                          # a break runs down through the slab, so its line is much the same at every depth
        line = 13 * fbm(plan, 190, seed + 8, 4, 0.55) + 7 * fbm(plan, 46, seed + 9, 3, 0.6)
        rough = line + ((5.0 * n + 3.0 * fbm(X, 17, seed + 1, 3) - 5.0 * sm(0.52, 0.16, f1)) if stony else (4.5 * n + 2.6 * fbm(X, 24, seed + 1, 4, 0.6) - 2.0 * sm(0.42, 0.14, f1)))
        chip = (22 if stony else 26) * np.clip(1.9 * fbm(X, 64, seed + 5, 4) - 0.25, 0, 1) * sm(30, -3, under + 6 * n)
        k = 6.0 if stony else 3.4
        d = G.smin(under - 0.7 * fbm(X, 110, seed + 7, 3), th - under + 3.0 * n, 2.0)          # inside is positive until the last line
        for a, b, c, broken in edges:
            q = -(a * x + b * y - c) / math.hypot(a, b)
            d = G.smin(d, q - (rough + chip if broken else 0.5 + 0.45 * n + 0.55 * chip), k)
        q = s * (y - crest(x)) - half(x)
        return -G.smin(d, q - rough - chip + 0.10 * np.clip(under, 0, 80) * (1 + n), k)
    return field


def crack(m, o="SM_Below22_Crack"):
    for i, p in enumerate(PLATES):
        kind, s, th, edges, (x0, y0, x1, y1), (a, ha, b, hb) = p
        X, Y = np.meshgrid(np.arange(-1330, 1331, 10.0), np.arange(-520, 521, 10.0), indexing="ij")
        q = within(p, X, Y, 12)
        zt = top(p, X, Y)[q]
        lo = (X[q].min() - 14, Y[q].min() - 14, min(zt.min(), ground(X, Y)[q].min()) - (30 if kind != "kerb" else 26))
        hi = (X[q].max() + 14, Y[q].max() + 14, zt.max() + 12)
        g = road if kind == "asph" else foot

        def hidden(c, n, p=p, g=g, th=th, kind=kind):
            low = road(c[:, 0], c[:, 1]) - 12 if kind == "kerb" else g(c[:, 0], c[:, 1]) - 16
            return (c[:, 2] < low) | ((n[:, 2] < -0.5) & (top(p, c[:, 0], c[:, 1]) - c[:, 2] > th * 0.7))
        k = len(m.isl)
        m.soft(kind, shape(p, 100 + 17 * i), lo, hi, 4.0, 12000 if kind == "asph" else 9000, angle=60, drop=hidden, whole=True, obj=o, dens=1.0)
        for j in m.isl[k:]:                                          # its own coordinates: how far under its upper face
            P = j["P"].reshape(-1, 3)
            j["L"] = np.stack([P[:, 0], P[:, 1], top(p, P[:, 0], P[:, 1]) - P[:, 2]], 1).reshape(-1, 3, 3)
            j["smooth"] = 42.0
        if kind == "kerb":
            continue
        # what it lay on, a hand's breadth back under it: sand and hardcore
        q = within(p, X, crest(X) + s * (half(X) + 24), 2)[:, 0]
        if q.sum() < 3:
            continue
        xs = np.arange(X[q, 0].min() - 8, X[q, 0].max() + 9, 6.0)
        e = crest(xs) + s * half(xs)
        up_, dn = top(p, xs, e) - th + 9, (road(xs, e) if kind == "asph" else 0 * xs) - 4.0
        up_ = np.maximum(up_, dn + 3)
        v = np.linspace(0, 1, 14)
        Z = up_[:, None] * (1 - v) + dn[:, None] * v
        XX = np.broadcast_to(xs[:, None], Z.shape)
        Q = np.stack([XX, 0 * Z + s * 300, Z], -1)
        f1 = G.cells(Q.reshape(-1, 3), 34.0, 9 + i)[0].reshape(Z.shape)
        back = 15 + 9 * fbm(Q.reshape(-1, 3), 110, 31 + i, 3).reshape(Z.shape) - 13 * sm(0.5, 0.1, f1) - 10 * v
        m.grid("bed", np.stack([XX, e[:, None] + s * back, Z], -1), np.stack([XX, Z], -1), np.stack([XX, 0 * Z, up_[:, None] - Z], -1), flip=s > 0, obj=o, dens=0.8, smooth=70)

    # crumbs: a dozen of them, set down again and again
    r = rng(22)
    lib = []
    for i in range(12):
        L = G.Mesh()
        at = V3(3000 + 120 * i, 0, 400)
        R0 = r.uniform(0.75, 1.0, 3) * 15
        kind = ("cra", "crm")[i % 2]

        def lump(X, at=at, R0=R0, i=i):
            q = X - at
            f = np.linalg.norm(q / R0, axis=1) * 15 - 15.5
            for k in range(11):                                       # broken, so it has faces
                n = unit(rng(100 * i + k).normal(size=3))
                f = np.maximum(f, q @ n - R0.mean() * rng(100 * i + k + 50).uniform(0.26, 0.62))
            return f + 1.1 * fbm(X, 7, 300 + i, 3)
        L.soft(kind, lump, at - 19, at + 19, 1.1, 170, obj="_lib", dens=1.2, whole=True)
        L.seat = at
        m += L
        lib.append((kind, L))
    n = 900
    where = r.random(n)
    x = r.uniform(-1270, 1270, n)
    s = r.choice([-1, 1], n)
    near = crest(x) + s * (half(x) + 5 + np.abs(r.normal(0, 62, n)))
    out = np.zeros(n)
    for k in range(n):                                               # along the outer edges as well
        c = [np.interp(x[k], (p[4][0], p[4][2]), (p[4][1], p[4][3])) for p in PLATES if p[1] == s[k] and min(p[4][0], p[4][2]) - 5 <= x[k] <= max(p[4][0], p[4][2]) + 5]
        out[k] = (max(c, key=abs) if c else s[k] * 300) + s[k] * r.normal(12, 24)
    y = np.where(where < 0.62, near, out)
    size = np.exp(r.normal(math.log(5.4), 0.62, n)).clip(2.2, 30)
    z = surface(x, y)
    for k in range(n):
        on_road = x[k] - T * y[k] < BACK
        kind, L = lib[int(r.integers(0, 6)) * 2 + (0 if on_road == (r.random() < 0.8) else 1)]
        M = rot(r.normal(size=3), r.uniform(0, 360)) * (size[k] / 9.0)
        if abs(y[k] - crest(x[k])) < half(x[k]) + 3:
            continue
        m.copies(L, M, (x[k], y[k], z[k] + size[k] * 0.34), obj=o)

    # the mouth: over the road, up the kerb's face, over the footway
    def skin(x0, x1, z):
        xs = np.linspace(x0, x1, 50)
        v = np.linspace(-1, 1, 9)
        XX, VV = np.meshgrid(xs, v, indexing="ij")
        YY = crest(XX) + VV * (half(XX) + 52)
        XX = XX + T * YY * (sm(-700, KERB, XX) if x1 < 0 else sm(-300, KERB, XX))      # its end follows the kerb
        P = np.stack([XX, YY, z(XX, YY)], -1)
        m.grid("deep", P, P[..., :2], flip=False, obj=o, dens=0.03)
        return P
    a = skin(-1292, KERB - 3.5, lambda x, y: road(x, y) + 14)
    b = skin(KERB - 3.5, 1290, lambda x, y: 0 * x + MOUTH)
    P = np.stack([a[-1], b[0]], 1)
    m.grid("deep", P, np.stack([P[..., 1], P[..., 2]], -1), flip=True, obj=o, dens=0.03)
    walls()


# ------------------------------------------------------------------ inside
def stones(P):
    """What sticks out of the walls: hardcore, and gravel between it. For each: how near its middle (0) one is, a number of its own."""
    Q = P + 13 * np.stack([fbm(P, 38, 91, 4, 0.6), fbm(P, 38, 92, 4, 0.6), fbm(P, 38, 93, 4, 0.6)], 1)
    f1, _, a = G.cells(Q * V3(1, 1, 1.35).astype(F), 62.0, 72, 1.0)
    g1, _, b = G.cells(Q, 17.0, 73, 1.0)
    a, b = a % 1.0, b % 1.0
    return f1 / (0.45 + 0.85 * a), a, g1 / (0.5 + 0.8 * b), b


def walls(W=2048, H=512, D=512):
    x = (np.arange(W) + 0.5) / W * 2600 - 1300
    d = np.arange(0, 640, 2.0)
    z0 = np.where(x < KERB + T * crest(x), road(x, 0 * x) + 14, MOUTH)
    X, DD = np.meshgrid(x, d, indexing="ij")
    Z = z0[:, None] - DD
    lo, hi = np.empty_like(Z), np.empty_like(Z)
    wide = half(x)[:, None] * (1 - 0.66 * sm(0, 560, DD)) + 22
    mid = crest(x)[:, None] + 46 * fbm(np.stack([X, 0 * X, Z], -1).reshape(-1, 3), (420, 1, 330), 71, 3).reshape(X.shape) * sm(0, 160, DD)
    for s, e in ((-1, lo), (1, hi)):
        P = np.stack([X, 0 * X + s * 500, Z], -1).reshape(-1, 3)
        f1, _, g1, _ = (v.reshape(X.shape) for v in stones(P))
        n = 20 * fbm(P, 170, 74, 5, 0.58).reshape(X.shape) + 11 * sm(0.55, 0.1, f1) * sm(20, 70, DD) + 3 * sm(0.5, 0.15, g1)
        e[:] = mid + s * np.maximum(wide - n, 2.0)
    lo, hi = np.maximum.accumulate(lo, 1), np.minimum.accumulate(hi, 1)
    y = (np.arange(H) + 0.5) / H * 650 - 325                         # Unreal's y: the other way round
    S = np.empty((H, W), F)
    for j, v in enumerate(-y):
        open_ = (lo < v) & (v < hi)
        k = np.where(open_.all(1), len(d) - 1, np.argmin(open_, 1))
        S[j] = z0 - d[k]
    S = cv2.GaussianBlur(S, (0, 0), 0.7)
    cv2.imwrite(os.path.join(OUT, "T_Below22_Deep_S.png"), (np.clip((S - DEEP[0]) / (DEEP[1] - DEEP[0]), 0, 1) * 65535 + 0.5).astype(np.uint16))
    # its walls: first the one up the street, then the other. Down: from 12 to -640 mm
    bc, nn = [], []
    for s in (-1, 1):
        z = MOUTH - (np.arange(D) + 0.5) / D * (MOUTH - DEEP[0])
        ZZ, XX = np.meshgrid(z, x, indexing="ij")
        P = np.stack([XX, 0 * XX + s * 500, ZZ], -1).reshape(-1, 3)
        rd = P[:, 0] < KERB
        dep = np.where(rd, road(P[:, 0], 0) + 14 - P[:, 2], MOUTH - P[:, 2])
        n1, n2, n3 = fbm(P, 210, 81, 4), fbm(P, 34, 82, 4), fbm(P, 6, 83, 3)
        f1, ident, g1, gi = stones(P)
        e = dep + 26 * n1 + 9 * n2
        c = np.array([0.072, 0.054, 0.036], F) * (1 + 0.45 * n2 + 0.30 * n3)[:, None]                       # clay
        st = sm(0.56, 0.46, f1) * sm(330, 150, e)
        c += (np.array([0.105, 0.094, 0.079], F) * (0.50 + 0.80 * ident + 0.22 * n2 + 0.22 * n3)[:, None] - c) * (0.85 * st)[:, None]      # hardcore, every stone its own grey, all of them muddy
        brick = st * ((ident * 7.31) % 1.0 > 0.93)
        c += (np.array([0.098, 0.044, 0.029], F) * (1 + 0.25 * n3)[:, None] - c) * (0.8 * brick)[:, None]
        sm_ = sm(0.50, 0.38, g1) * sm(420, 300, e) * (1 - st) * 0.55
        c += (np.array([0.100, 0.088, 0.072], F) * (0.5 + 0.9 * gi)[:, None] - c) * sm_[:, None]
        tar = rd * sm(70, 52, e)
        c += (np.array([0.030, 0.028, 0.027], F) * (1 + 2.2 * sm(0.46, 0.34, g1) * gi)[:, None] - c) * tar[:, None]
        sand = (~rd) * sm(56, 36, e)
        c += (np.array([0.125, 0.098, 0.062], F) * (1 + 0.3 * n2 + 0.2 * n3)[:, None] - c) * (sand * (1 - 0.8 * st))[:, None]
        wet = sm(-0.35, 0.35, n1 + 0.5 * n2 + 0.0012 * dep)
        c *= (1 - 0.42 * wet)[:, None]
        rgh = 0.92 - 0.46 * wet
        h = (5.0 * sm(0.62, 0.12, f1) * sm(330, 150, e) + 2.0 * sm(0.55, 0.12, g1) + 2.4 * n2 + 0.6 * n3).reshape(D, W)
        mm = (2600 / W, (MOUTH - DEEP[0]) / D)
        nx, nz = -np.gradient(h, axis=1) / mm[0], -np.gradient(h, axis=0) / mm[1]
        q = np.stack([nx, nz, np.ones_like(h)], -1)
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
        bc.append(np.concatenate([G.to_srgb(np.clip(c, 0, 1)), rgh[:, None]], 1).reshape(D, W, 4))
        nn.append(q * 0.5 + 0.5)
    bc, nn = np.concatenate(bc), np.concatenate(nn)
    cv2.imwrite(os.path.join(OUT, "T_Below22_Deep_BC.png"), (np.clip(bc, 0.02, 1) * 255 + 0.5).astype(np.uint8)[..., [2, 1, 0, 3]])
    cv2.imwrite(os.path.join(OUT, "T_Below22_Deep_N.png"), (np.clip(nn, 0, 1) * 255 + 0.5).astype(np.uint8)[..., ::-1])


# ------------------------------------------------------------------ paint
def paint_crack(A):
    p, l, q = A.p, A.l, A.on
    n = n1, n2, n3 = noises(A, 300)
    del n
    k1, k2, cid = G.cells(p, 7.5, 11, 0.95)
    pw = p + 3.2 * np.stack([fbm(p, 9, 31, 3), fbm(p, 9, 32, 3), fbm(p, 9, 33, 3)], 1)
    b1, _, bid = G.cells(pw, 17.0, 12, 1.0)
    b2, _, bid2 = G.cells(pw, 7.0, 34, 1.0)
    off = np.abs(p[:, 1] - crest(p[:, 0])) - half(p[:, 0])           # from the lip outwards
    under = l[:, 2]
    A.lay(np.ones(A.k), (0.1, 0.1, 0.1), 0.8)
    a, fl, ke, be = q("asph"), q("flag"), q("kerb"), q("bed")
    face = sm(2.0, 7.0, under + 1.6 * n3)                            # the broken edge, not the worn top
    # asphalt: black where it broke, grey and stony where wheels went
    grain = 0.55 + 0.9 * (cid % 1.0)
    A.lay(a * 1.0, np.array([0.040, 0.038, 0.036], F) * (1 + 0.25 * n2 + 0.2 * n3)[:, None], 0.86)
    A.lay(a * (1 - face) * sm(0.46, 0.34, k1) * 0.92, np.array([0.135, 0.128, 0.118], F) * grain[:, None], 0.72)
    A.h += a * (1 - face) * (0.9 * sm(0.50, 0.28, k1) + 0.35 * n2)
    A.lay(a * face * sm(0.44, 0.34, b1) * ((bid % 1.0) > 0.25), np.array([0.125, 0.112, 0.096], F) * (0.5 + 1.0 * (bid % 1.0))[:, None], 0.60)
    A.h += a * face * (1.5 * sm(0.5, 0.2, b1) + 0.5 * n3)
    # slabs: fifty years of feet on top, clean grey concrete with its gravel inside
    tone = 1 + 0.10 * np.sin(np.floor((p[:, 0] - T * p[:, 1] - Q1) / 613.4) * 2.1 + 1.0) + 0.05 * np.sign(p[:, 1])
    A.lay(fl * 1.0, np.array([0.205, 0.195, 0.172], F) * (tone * (1 + 0.16 * n1 + 0.12 * n2 + 0.10 * n3))[:, None], 0.86)
    A.lay(ke * 1.0, np.array([0.190, 0.185, 0.172], F) * (1 + 0.14 * n1 + 0.14 * n2 + 0.12 * n3)[:, None], 0.84)
    c = fl | ke
    A.lay(c * (1 - face) * sm(0.40, 0.30, k1) * 0.45, np.array([0.17, 0.155, 0.13], F) * grain[:, None], 0.75)             # its sand and gravel, rubbed bare
    A.h += c * (1 - face) * (0.35 * sm(0.46, 0.28, k1) + 0.25 * n2 + 0.12 * n3)
    A.lay(c * (1 - face) * sm(0.05, 0.5, fbm(p, 95, 13, 5, 0.6)) * 0.45, (0.085, 0.080, 0.066), 0.9)                       # old dirt
    g1, _, gid = G.cells(p * V3(1, 1, 0).astype(F), 88.0, 14)
    spot = c * (1 - face) * sm(0.17, 0.14, g1 + 0.03 * n2) * ((gid % 1.0) > 0.55)
    A.lay(spot * 0.75, (0.060, 0.057, 0.052), 0.8)                                                                         # chewing gum, black by now
    li = c * (1 - face) * sm(0.50, 0.56, fbm(p, 30, 15, 5, 0.62) + 0.25 * fbm(p, 210, 16, 2))
    A.lay(li * 0.55, (0.30, 0.31, 0.24), 0.92)                                                                             # lichen
    A.lay(c * face * 0.9, np.array([0.225, 0.212, 0.186], F) * (1 + 0.12 * n2 + 0.12 * n3)[:, None], 0.9)
    A.lay(c * face * sm(0.40, 0.33, b2) * 0.75, np.array([0.195, 0.170, 0.138], F) * (0.62 + 0.75 * (bid2 % 1.0))[:, None], 0.74)
    big = c * face * sm(0.10 + 0.34 * (bid * 3.7 % 1.0), 0.04 + 0.30 * (bid * 3.7 % 1.0), b1)
    A.lay(big * 0.90, np.array([0.185, 0.155, 0.122], F) * (0.55 + 0.85 * (bid % 1.0))[:, None], 0.62)
    A.h += c * face * (0.7 * sm(0.46, 0.22, b1) + 0.4 * sm(0.42, 0.24, b2) + 0.45 * n3 + 0.5 * n2)
    # the bed
    s1, _, sid = G.cells(np.stack([p[:, 0], np.sign(p[:, 1]) * 300, p[:, 2]], 1), 34.0, 21)
    A.lay(be * 1.0, np.where((l[:, 0] < KERB)[:, None], (0.060, 0.050, 0.038), (0.118, 0.094, 0.062)) * (1 + 0.35 * n2 + 0.25 * n3)[:, None], 0.95)
    A.lay(be * sm(0.52, 0.42, s1) * 0.85, np.array([0.110, 0.098, 0.082], F) * (0.5 + 0.9 * (sid % 1.0) + 0.2 * n3)[:, None], 0.85)
    A.h += be * (0.6 * n2 + 0.5 * n3)
    # crumbs
    A.lay(q("cra") * 1.0, np.array([0.040, 0.037, 0.034], F) * (1 + 0.3 * n3)[:, None], 0.85)
    A.lay(q("cra") * sm(0.44, 0.34, k1) * 0.9, np.array([0.13, 0.12, 0.105], F) * grain[:, None], 0.65)
    A.lay(q("crm") * 1.0, np.array([0.225, 0.205, 0.170], F) * (1 + 0.16 * n2 + 0.16 * n3)[:, None], 0.92)
    cr = q("cra", "crm")
    A.lay(cr * sm(0.1, 0.9, A.n[:, 2] + 0.5 * n2) * 0.45, DUST * 0.9, 0.96)
    # hairlines that run on from the break
    f1, f2, _ = G.cells((p + 26 * np.stack([fbm(p, 60, 17, 3), fbm(p, 60, 18, 3), 0 * n1], 1)) * V3(1, 1, 0).astype(F), 170.0, 19)
    hair = (a | fl) * (1 - face) * sm(0.016, 0.004, f2 - f1) * sm(210, 40, off + 60 * n1)
    A.lay(hair * 0.9, (0.020, 0.018, 0.016), 0.95)
    A.h -= hair * 1.2
    # crevices, then the dust that came down, then the breath of the crack: along the lips there is no dust, and it is dark and damp
    top_ = sm(0.55, 0.92, A.n[:, 2])
    A.lay((~cr) * sm(0.62, 0.20, A.ao + 0.15 * n2) * 0.6, (0.030, 0.026, 0.021), 0.95)
    edge_ = off + 34 * n1 + 26 * fbm(p, 60, 35, 5, 0.6)
    damp = np.where(cr, 0.0, np.maximum(sm(46, 24, edge_) * 0.8 + 0.2 * sm(90, 10, edge_), 0.85 * face))
    low = sm(0.35, -0.55, A.blur(A.h, 5) * 0 + n2 + 0.6 * n1)
    dust = (~cr) * (1 - face) * top_ * np.clip(0.50 + 0.34 * n1 + 0.30 * n2 + 0.25 * n3 + 0.30 * low, 0, 1) * (1 - 0.94 * damp)
    dust *= np.where(a, 0.72, 0.60) * (1 - 0.55 * a * sm(0.46, 0.34, k1))                                                  # the stones' heads stay dark
    A.lay(dust, DUST * (0.86 + 0.16 * n3)[:, None], 0.96)
    ledge = (~cr) * face * sm(0.55, 0.85, A.n[:, 2]) * np.clip(0.35 + 0.6 * n2, 0, 1) * 0.5
    A.lay(ledge, DUST * 0.8, 0.95)
    A.c *= (1 - 0.40 * damp)[:, None]
    A.r = A.r + (np.clip(0.44 + 0.12 * n3, 0, 1) - A.r) * damp * 0.72


GROUPS = {"Crack": (crack, paint_crack, 4096, 2048, 200.0)}
