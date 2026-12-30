"""THE DROP - mission 3.3 "Finding Lena": her firewood. SM_Cabin33_Woodpile, split birch and alder stacked under the jars, and SM_Cabin33_ChoppingBlock with an axe in it and the chips of the last evening round it.
Both are built at their place in the mission's frame (origin 0, 0, 0). td_cabin33_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import F, G, V3, fbm, rot, sm, unit

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Cabin33_"
GROUND = 1300.0
LONG = 330.0                                                         # how long a billet is


# ------------------------------------------------------------------ one billet
def outline(kind, r, seed):
    """The section of a billet: points round it, whether bark lies on them; the heart of the tree was at (0, 0)."""
    k = rng(seed)
    wob = lambda a: 1 + 0.05 * np.sin(2 * a + seed) + 0.03 * np.sin(5 * a + 2 * seed)      # noqa: E731
    if kind == "round":
        a = np.linspace(0, TAU, 60, endpoint=False)
        return np.stack([r * wob(a) * np.cos(a), r * wob(a) * np.sin(a)], 1), np.ones(60)
    w = PI if kind == "half" else math.radians(k.uniform(62, 104))
    a = np.linspace(-w / 2, w / 2, max(14, int(w * r / 7)))
    arc = np.stack([r * wob(a) * np.cos(a), r * wob(a) * np.sin(a)], 1)
    tip = np.array([k.uniform(2, 16) if kind != "half" else 0.0, k.uniform(-6, 6)])
    n = max(5, int(r / 8))
    t = np.linspace(0, 1, n + 1)[1:-1, None]
    if kind == "half":
        side = arc[-1] + (arc[0] - arc[-1]) * np.linspace(0, 1, 2 * n)[1:-1, None]
        side[:, 0] += 5 * np.sin(np.linspace(0, PI, len(side))) * k.choice([-1, 1])
        P = np.concatenate([arc, side])
    else:
        P = np.concatenate([arc, arc[-1] + (tip - arc[-1]) * t, [tip], tip + (arc[0] - tip) * t])
    return P, np.concatenate([np.ones(len(arc)), np.zeros(len(P) - len(arc))])


def billet(m, kind, r, i, at):
    """Its length runs along y, its near end looks to +y (Unreal: to the south). L of its sides: round it, along it, bark; of its ends: the place from the heart."""
    P2, bark = outline(kind, r, 40 + i)
    P2, bark = np.concatenate([P2, P2[:1]]), np.concatenate([bark, bark[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))])
    c = P2[:-1].mean(0)
    L = LONG + rng(i).uniform(-22, 18)
    y = np.linspace(-L / 2, L / 2, 22)
    Y, S = np.meshgrid(y, s, indexing="ij")
    X = np.stack([np.broadcast_to(P2[None, :, 0], Y.shape), Y, np.broadcast_to(P2[None, :, 1], Y.shape)], -1)
    d = unit((X - V3(c[0], 0, c[1])) * [1, 0, 1])
    Q = X.reshape(-1, 3) + i * 517
    fib = fbm(Q * [1, 0.06, 1], 13, 3, 3).reshape(Y.shape)
    rough = fbm(Q * [1, 0.7, 1], 24, 4, 4).reshape(Y.shape)
    bend = fbm(Q * [0.02, 1, 0.02], 210, 5, 2).reshape(Y.shape)
    off = np.where(bark[None] > 0.5, 2.6 * rough, 3.2 * fib + 1.2 * rough)
    P = X + d * off[..., None] + bend[..., None] * [6, 0, 5]
    P[:, -1] = P[:, 0]
    k = dict(obj="_lib", smooth=55)
    seat = np.asarray(at, float)
    m.grid("side%d" % i, P + seat, np.stack([Y, S], -1), np.stack([S, Y, np.broadcast_to(bark[None], Y.shape)], -1), flip=False, dens=0.8, **k)
    for e, sg in ((0, -1), (-1, 1)):
        q = np.linspace(1, 0, 7)
        mid = np.array([P[e][:-1, 0].mean(), P[e][:, 1].mean(), P[e][:-1, 2].mean()])
        D = mid + (P[e][None] - mid) * q[:, None, None]
        D[..., 1] += 2.0 * fbm(D.reshape(-1, 3) + i * 77, 40, 6, 3).reshape(D.shape[:2]) * (q[:, None] < 0.99)
        flat = c + (P2[None] - c) * q[:, None, None]
        m.grid("end%d" % i, D + seat, flat * [-sg, 1], np.concatenate([flat, np.full(flat.shape[:2] + (1,), float(sg))], -1), flip=sg < 0, dens=1.15 if sg > 0 else 0.6, **k)


KINDS = [("quarter", 96), ("quarter", 112), ("quarter", 84), ("half", 72), ("quarter", 104), ("round", 40), ("quarter", 90), ("half", 62), ("quarter", 118), ("quarter", 78), ("round", 33), ("quarter", 100)]
BIRCH = (0, 2, 3, 5, 6, 8, 11)


def pile(m, libs):
    """Drops one billet after the other on to the stack, each where it comes to lie lowest."""
    o, r = N_ + "Woodpile", rng(61)
    x0, x1 = -2700.0, -690.0
    g = 5.0
    sky = np.zeros(int((x1 - x0) / g))
    placed = 0
    for _ in range(420):
        i = int(r.integers(0, len(KINDS)))
        best = None
        for _ in range(26):
            a = r.uniform(0, 360)
            A = math.radians(a)
            Q = libs[i][1] @ np.array([[math.cos(A), math.sin(A)], [-math.sin(A), math.cos(A)]])
            lo, hi = Q[:, 0].min(), Q[:, 0].max()
            x = r.uniform(x0 - lo + 4, x1 - hi - 4)
            c0, c1 = max(0, int((x + lo - x0) / g)), min(len(sky), int((x + hi - x0) / g) + 1)
            col = x0 + (np.arange(c0, c1) + 0.5) * g - x
            under, over = np.full(c1 - c0, np.nan), np.full(c1 - c0, np.nan)
            for p, q in zip(Q, np.roll(Q, -1, 0)):
                if abs(q[0] - p[0]) > 1e-6:
                    t = (col - p[0]) / (q[0] - p[0])
                    z = np.where((t >= 0) & (t <= 1), p[1] + t * (q[1] - p[1]), np.nan)
                    under, over = np.fmin(under, z), np.fmax(over, z)
            ok = ~np.isnan(under)
            z = np.max(sky[c0:c1][ok] - under[ok])
            gap = np.sum(z + under[ok] - sky[c0:c1][ok]) * g / 9000
            s = z + (over[ok].max() + under[ok].min()) / 2 + 26 * gap
            if best is None or s < best[0]:
                best = (s, a, x, z, c0, c1, ok, over)
        _, a, x, z, c0, c1, ok, over = best
        if z + over[ok].max() > 690 - 150 * sm(x1 - 420, x1 - 60, x) - 90 * sm(x0 + 260, x0 + 40, x):
            continue
        sky[c0:c1][ok] = z + over[ok] + 1.5
        M = rot((0, 0, 1), r.normal(0, 1.8)) @ rot((1, 0, 0), r.normal(0, 1.2)) @ rot((0, 1, 0), -a)
        m.copies(libs[i][0], M, V3(x, 7338 + r.normal(0, 14), GROUND + 72 + z), o)
        placed += 1
    for y in (7240, 7440):                                          # two poles keep it off the ground
        t = np.linspace(0, 1, 26)
        m.tube("pole", np.stack([x0 - 60 + (x1 - x0 + 120) * t, y + 8 * np.sin(5 * t + y), GROUND + 36 + 3 * np.sin(9 * t + y)], 1), 33 + 2 * np.sin(12 * t), 16, obj=o, dens=0.5)
    print("%d billets" % placed, flush=True)


# ------------------------------------------------------------------ the block and the axe
SPOT = V3(3350, 8650, GROUND)                                        # Unreal: (3.35, -8.65)


def chopping(m, libs):
    o, r = N_ + "ChoppingBlock", rng(71)
    k = dict(obj=o)
    a = np.linspace(0, TAU, 121)
    z = np.linspace(-40, 430, 34)
    A_, Z = np.meshgrid(a, z, indexing="ij")
    S3 = np.stack([200 * np.cos(A_), 200 * np.sin(A_), 0.5 * Z], -1).reshape(-1, 3)
    R = 196 + 9 * np.sin(2 * A_ + 1) + 5 * np.sin(3 * A_) + 7 * fbm(S3, 60, 4, 4).reshape(A_.shape) + 26 * sm(90, -20, Z) * (0.6 + 0.6 * np.sin(5 * A_ + 1)) - 12 * sm(405, 430, Z) * (0.5 + fbm(S3 * [1, 1, 0], 45, 5, 3).reshape(A_.shape))
    R[-1] = R[0]
    m.grid("trunk", np.stack([R * np.cos(A_), R * np.sin(A_), Z], -1) + SPOT, np.stack([A_ * 200, Z], -1), np.stack([A_ * 200, Z, 0 * Z + 1], -1), flip=False, dens=1.0, smooth=60, **k)
    T, B = np.meshgrid(np.linspace(1, 0, 40), a, indexing="ij")
    X, Y = T * R[:, -1][None] * np.cos(B), T * R[:, -1][None] * np.sin(B)
    cut = np.zeros_like(X)
    for _ in range(46):                                              # years of blows
        c, t, long = r.normal(0, 62, 2), r.uniform(0, PI), r.uniform(35, 80)
        u, v = (X - c[0]) * math.cos(t) + (Y - c[1]) * math.sin(t), -(X - c[0]) * math.sin(t) + (Y - c[1]) * math.cos(t)
        cut = np.maximum(cut, r.uniform(2, 7) * np.exp(-(v / 3.6) ** 2) * sm(long / 2, long / 2 - 12, np.abs(u)))
    H = 430 - 7 * np.exp(-(np.hypot(X, Y) / 95) ** 2) + 2.5 * fbm(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), 60, 6, 3).reshape(X.shape) - cut
    H[0] = 430
    m.grid("top", np.stack([X, Y, H], -1) + SPOT, np.stack([X, Y], -1), np.stack([X, Y, cut], -1), flip=True, dens=1.4, smooth=50, **k)
    # the axe: its edge in the wood, the handle up and to the side. In its own frame x is along the handle, z up from the edge, y its thickness
    M = rot((0, 0, 1), 35) @ rot((0, 1, 0), -34)
    at = SPOT + [12, -18, 424]

    def head(P):
        Q = (P - at) @ M
        x, y, h = Q[:, 0], Q[:, 1], Q[:, 2]
        w = np.interp(h, [-30, 0, 60, 120, 165, 185], [66, 64, 46, 30, 30, 30])
        t = np.interp(h, [-30, 0, 30, 110, 150, 185], [0.8, 2.0, 6, 15, 17, 16])
        return np.maximum(np.maximum(np.abs(x) - w, np.abs(y) - t), np.maximum(h - 182, -30 - h)) + 0.6 * fbm(P, 20, 9, 3)
    c = M @ V3(0, 0, 78) + at
    m.soft("axehead", head, c - 140, c + 140, 2.8, 4200, obj=o, dens=1.5)
    t = np.linspace(0, 1, 60)
    way = np.stack([-34 + 690 * t, 0 * t, 146 - 24 * np.sin(t * PI * 1.1) + 20 * sm(0.86, 1.0, t)], 1) @ M.T + at
    m.tube("handle", way, np.interp(t, [0, 0.05, 0.3, 0.8, 0.93, 1], [12, 14, 13, 13.5, 17, 15]), 18, obj=o, dens=1.3)
    for i, (n, x, y, h, yaw, tilt) in enumerate(((1, -330, 120, 60, 24, 6), (4, -250, -260, 46, 110, 4), (8, 270, 190, 52, 70, -5), (9, 360, -70, 40, 160, 9))):         # what was split last
        m.copies(libs[n][0], rot((0, 0, 1), yaw) @ rot((1, 0, 0), tilt) @ rot((0, 1, 0), 55 + 70 * i), SPOT + [x, y, h], o)
    for i in range(90):                                              # chips
        d, b = 215 + abs(r.normal(0, 170)), r.uniform(0, TAU)
        s = r.uniform(12, 46)
        K_ = rot((0, 0, 1), r.uniform(0, 360)) @ rot((1, 0, 0), r.normal(0, 14)) @ rot((0, 1, 0), r.normal(0, 14))
        m.box("chip", (0, 0, 0), (s, s * r.uniform(0.25, 0.7), r.uniform(1.5, 5)), 0.7, K_, at=SPOT + [d * math.cos(b), d * math.sin(b), r.uniform(2, 9)], dens=0.8, skip=("-z",), **k)


def make(m):
    libs = []
    for i, (kind, r) in enumerate(KINDS):
        lib = G.Mesh()
        lib.seat = V3(20000 + 600 * i, 0, 0)
        billet(lib, kind, r, i, lib.seat)
        m += lib
        libs.append((lib, outline(kind, r, 40 + i)[0]))
    pile(m, libs)
    chopping(m, libs)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 150, 1, 4), fbm(p, 26, 2, 5), fbm(p, 3.0, 3, 4)
    A.lay(np.ones(A.k), np.array([0.190, 0.160, 0.120], F) * (1 + 0.1 * n2)[:, None], 0.85)
    side, end = q(*["side%d" % i for i in range(len(KINDS))]), q(*["end%d" % i for i in range(len(KINDS))])
    birch = q(*["side%d" % i for i in BIRCH])
    wood = side & (l[:, 2] < 0.5)
    fib = fbm(np.stack([l[:, 0], l[:, 1] * 0.035, p[:, 0] * 0.01], 1).astype(F), 3.4, 5, 4, 0.6)
    A.lay(wood * 1.0, np.array([0.245, 0.200, 0.142], F) * (1 + 0.24 * fib + 0.12 * n2 + 0.08 * n1)[:, None], 0.86)
    A.lay(wood * sm(0.15, 0.5, fib) * 0.5, (0.130, 0.100, 0.066), 0.88)
    A.lay(wood * np.clip(0.55 + 0.7 * n1, 0, 1) * 0.65, np.array([0.205, 0.200, 0.184], F) * (1 + 0.2 * fib)[:, None], 0.88)               # it has greyed since last year
    A.h += wood * (0.9 * fib + 0.6 * n2)
    bark = (side & ~wood) | q("trunk", "pole")
    s, y = l[:, 0], l[:, 1]
    split = np.abs(fbm(np.stack([s, y * 0.32, p[:, 0] * 0.01], 1).astype(F), 17, 6, 4, 0.55))
    A.lay(bark * 1.0, np.array([0.082, 0.068, 0.052], F) * (1 + 0.30 * n2 + 0.25 * n3 + 0.12 * n1)[:, None], 0.92)                         # alder: brown-grey, cracked
    A.lay(bark * sm(0.10, 0.02, split) * 0.8, (0.026, 0.021, 0.016), 0.95)
    A.lay(bark * sm(0.1, 0.5, n1 + 0.5 * n2) * 0.4, (0.125, 0.132, 0.098), 0.93)                                                            # lichen
    A.h += bark * (2.2 * sm(0.0, 0.16, split) + 0.7 * n3)
    b = birch & (l[:, 2] > 0.5)
    A.lay(b * 1.0, np.array([0.400, 0.385, 0.345], F) * (1 + 0.07 * n1 + 0.10 * n2)[:, None], 0.70)
    A.lay(b * sm(0.05, 0.5, n2 + 0.6 * n1) * 0.45, (0.270, 0.205, 0.150), 0.75)
    dash = sm(0.26, 0.40, fbm(np.stack([s * 0.16, y, p[:, 0] * 0.01], 1).astype(F), 5.5, 7, 3))                                             # its dark strokes run round the trunk
    A.lay(b * dash * 0.9, (0.040, 0.033, 0.028), 0.9)
    scar = b * sm(0.30, 0.42, fbm(np.stack([s, y * 1.5, p[:, 0] * 0.01], 1).astype(F), 46, 8, 4))
    A.lay(scar * 0.9, np.array([0.034, 0.029, 0.025], F) * (1 + 0.4 * n3)[:, None], 0.93)
    A.h += b * (-1.8 * sm(0.0, 0.16, split) - 0.6 * n3 + 0.35 * dash + 1.6 * scar * (1 + n3))
    # the ends: rings, a dark heart, checks that run in from the rim, the marks of the saw
    e = end | q("top")
    x, z = l[:, 0], l[:, 1]
    rr, an = np.hypot(x, z), np.arctan2(z, x)
    X3 = np.stack([x, z, p[:, 0] * 0.01], 1).astype(F)
    wv = fbm(X3, 60, 9, 3)
    ring = 0.5 + 0.5 * np.sin((rr + 5 * wv) * TAU / 4.2)
    A.lay(e * 1.0, np.array([0.262, 0.215, 0.155], F) * (1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.86)
    A.lay(e * ring ** 3 * 0.45, (0.150, 0.112, 0.074), 0.86)
    A.lay(e * sm(34, 12, rr + 6 * wv) * 0.4, (0.120, 0.078, 0.048), 0.85)
    ck = np.zeros(A.k, F)
    for i in range(9):
        a0 = i * TAU / 9 + 0.35 * math.sin(i * 7.7)
        d = np.abs(np.mod(an - a0 + 0.05 * wv + PI, TAU) - PI) * rr
        ck = np.maximum(ck, sm(1.7, 0.5, d + 0.02 * np.abs(60 - rr)) * sm(6 + 9 * (i % 3), 20 + 9 * (i % 3), rr))
    A.lay(e * ck * 0.9, (0.034, 0.025, 0.018), 0.95)
    A.h -= e * ck * 1.6
    saw = np.sin((x * 0.94 + z * 0.34 + 6 * wv) * TAU / 6.5) * sm(-0.2, 0.3, fbm(X3, 70, 10, 2))
    A.h += e * (0.20 * saw + 0.25 * n3 + 0.12 * ring)
    A.lay(e * np.clip(0.50 + 0.8 * n1 + 0.3 * n2, 0, 1) * 0.65, np.array([0.200, 0.193, 0.176], F) * (1 + 0.08 * saw)[:, None], 0.88)      # grey from the weather
    A.lay(end * sm(0.25, 0.55, fbm(X3, 34, 11, 4)) * 0.45, (0.075, 0.072, 0.064), 0.9)
    tone = rng(9).uniform(0.60, 1.0, len(KINDS))                     # no two trees, no two winters
    for i, t in enumerate(tone):
        a, b_ = q("end%d" % i), q("side%d" % i)
        A.c[a] *= t * np.array([1.0, 0.96 + 0.05 * (i % 2), 0.88 + 0.12 * (i % 3) / 2], F)
        A.c[b_] *= 0.75 + 0.25 * t
    tp = q("top")
    A.lay(tp * sm(0.5, 3.0, l[:, 2]) * 0.8, np.array([0.120, 0.092, 0.062], F), 0.9)
    A.lay(tp * np.exp(-(rr / 90) ** 2) * np.clip(0.6 + n2, 0, 1) * 0.6, np.array([0.290, 0.235, 0.165], F) * (1 + 0.2 * n3)[:, None], 0.86)     # fresh where the axe falls
    c = q("chip")
    A.lay(c * 1.0, np.array([0.330, 0.268, 0.185], F) * (1 + 0.18 * n2 + 0.15 * n3)[:, None], 0.85)
    h = q("axehead")
    A.lay(h * 1.0, np.array([0.105, 0.100, 0.096], F) * (1 + 0.15 * n2 + 0.12 * n3)[:, None], 0.52, 0.35)
    A.lay(h * sm(0.05, 0.4, n2 + 0.4 * n1) * 0.7, np.array([0.092, 0.047, 0.026], F) * (1 + 0.3 * n3)[:, None], 0.86, 0.0)
    A.lay(h * sm(520, 470, p[:, 2] - GROUND + 6 * n2) * 0.85, np.array([0.330, 0.330, 0.325], F) * (1 + 0.06 * n3)[:, None], 0.32, 0.5)     # its edge is bright
    t = q("handle")
    g = fbm(np.stack([l[:, 0] * 0.03, l[:, 1] * 13, 0 * l[:, 0]], 1).astype(F), 3.6, 12, 4)
    A.lay(t * 1.0, np.array([0.230, 0.165, 0.100], F) * (1 + 0.20 * g + 0.08 * n1)[:, None], 0.55)
    A.lay(t * sm(330, 560, l[:, 0]) * 0.55, (0.105, 0.070, 0.043), 0.40)                                                                    # where the hands hold it
    A.lay((q("trunk", "pole") | c) * sm(120, 0, p[:, 2] - GROUND + 30 * n1) * 0.5, (0.050, 0.044, 0.034), 0.93)
    A.lay(sm(0.5, 0.12, A.ao) * 0.6, (0.020, 0.017, 0.013), 0.93, 0.0)
    A.r = np.clip(A.r, 0.26, 1)


GROUPS = {"Logs": (make, paint, 4096, 2048, 60.0, 700)}
