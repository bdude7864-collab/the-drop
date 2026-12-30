"""THE DROP - mission 3.7: what lies on Mr Okafor's stall in winter, wet from the rain. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

SM_Story37_Veg_Savoy, _White, _Red: one cabbage each, it stands on its stump, the origin under it. _Leaves: four torn outer leaves that have come off. _Crate: leeks and carrots with the earth on them.
_Oranges: a tray. _Card_Cabbage, _Card_Leeks, _Card_Oranges: a card on a stick, the stick's point is the origin, the writing looks along +x."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, unit
from td_garage_lib import cells
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Story37_Veg_"
KINDS = {"savoy": (96.0, 0.92), "white": (84.0, 0.96), "red": (76.0, 1.02)}           # how large the head is, how tall for its width


# ------------------------------------------------------------------ cabbages
def blade(R, tall, phi, th0, th1, half, open_, ruffle, seed, torn=0.0, nu=15, nv=19):
    """A leaf that lies on a ball of radius R from below (th0) up to th1, half as wide as `half` says (radians); open_: how far it stands off at its end."""
    r = rng(seed)
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    th = th0 + (th1 - th0) * v
    wide = half * np.where(v < 0.55, 0.30 + 0.70 * np.sin(PI / 2 * np.clip(v / 0.55, 0, 1)) ** 1.2, np.sqrt(np.clip(1 - ((v - 0.55) / 0.475) ** 2, 0.02, 1)))
    if torn:                                                         # bites and tears from its margin
        for _ in range(int(3 + 4 * torn)):
            c, w, a, s = r.uniform(0.25, 0.98), r.uniform(0.035, 0.085), r.uniform(0.2, 0.6) * torn, r.choice([-1, 1])
            wide = wide * (1 - a * np.exp(-((v - c) / w) ** 2) * (u * s > 0))
    a = u * wide
    c, s = math.cos(phi), math.sin(phi)
    d = np.stack([np.sin(th) * c, np.sin(th) * s, -np.cos(th)], -1)
    e = V3(-s, c, 0)
    n = np.cos(a)[..., None] * d + np.sin(a)[..., None] * e
    k = np.stack([u * 2.2 + 11 * r.random(), v * 3.0, 0 * u + seed], -1).reshape(-1, 3)
    wave = fbm(k * 100, 60, seed, 3).reshape(u.shape)
    edge = sm(0.45, 1.0, np.maximum(np.abs(u), 1.05 * v - 0.05))
    lift = open_ * (0.95 * v ** 2.3 + 0.22 * u ** 2 * v) + 0.012 * np.abs(u) ** 3
    P = n * (R * (1 + lift))[..., None]
    P = P * [1, 1, tall]
    P[..., 2] -= open_ * R * 0.60 * v ** 3.2
    curl = ruffle * R * edge * (0.085 * np.sin(7.5 * v * PI + 3 * wave + seed) * np.sign(u + 1e-9) * (np.abs(u) > 0.3) + 0.075 * np.sin(4.5 * u * PI + seed) * sm(0.7, 1, v) + 0.14 * wave)
    nrm = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    nrm = nrm * np.sign(np.sum(nrm * n, -1))[..., None]
    P = P + nrm * curl[..., None] + nrm * (0.030 * R * np.exp(-(u / 0.09) ** 2) * (1 - 0.8 * v))[..., None]
    return u, v, wide * R, P, nrm


def lay_leaf(m, part, o, L_, dens, both, k_):
    u, v, w, P, nrm = L_
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[len(P) // 2], axis=0), axis=1))])
    uv = np.stack([u * w.max(), np.broadcast_to(s[None], u.shape)], -1)
    L = np.stack([u * w, np.broadcast_to(s[None], u.shape), np.full(u.shape, float(k_))], -1)
    m.grid(part, P + nrm * 0.5, uv, L, flip=False, obj=o, dens=dens, smooth=80)
    if both:
        m.grid(part + "in", P - nrm * 0.5, uv * [-1, 1], L, flip=True, obj=o, dens=dens * 0.8, smooth=80)


def cabbage(m, kind):
    o = N_ + kind.capitalize()
    R, tall = KINDS[kind]
    r = rng({"savoy": 5, "white": 6, "red": 7}[kind])
    n0 = len(m.isl)
    a, t = np.meshgrid(np.linspace(0, TAU, 25), np.linspace(0.05, PI, 13), indexing="ij")                                              # the heart, seen only where the leaves leave a gap
    P = 0.955 * R * np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), -np.cos(t) * tall], -1)
    m.grid(kind + "heart", P, np.stack([a * R * 0.5, t * R], -1), np.stack([a * 60, t * R, 0 * a], -1), obj=o, dens=0.35, smooth=80)
    for i in range(9):                                               # the leaves of the head: each lies over the edge of the one before it
        phi = i * 2.399 + r.normal(0, 0.12)
        lay_leaf(m, kind, o, blade(R * (0.965 + 0.010 * i), tall, phi, 0.35, PI * (0.97 - 0.012 * i) + 0.30, 0.98 + 0.06 * r.normal(), 0.010, 0.22 if kind != "savoy" else 0.45, 100 + i), 1.0, False, i)
    loose = {"savoy": 7, "white": 5, "red": 4}[kind]
    for i in range(loose):                                           # and those that stand off
        phi = i * TAU / loose + 0.4 + r.normal(0, 0.25)
        op = r.uniform(0.16, 0.42) if kind != "savoy" else r.uniform(0.26, 0.62)
        lay_leaf(m, kind + "loose", o, blade(R * 1.06, tall, phi, 0.30, PI * r.uniform(0.60, 0.80), r.uniform(0.80, 1.0), op, 1.0 if kind == "savoy" else 0.7, 200 + i, torn=r.uniform(0.2, 1.0), nu=19, nv=27), 1.0, True, 20 + i)
    m.lathe("stump", [(17, -R * tall - 6), (18, -R * tall + 12)], 18, obj=o, dens=1.0)
    m.lathe("stumpcut", [(0.01, -R * tall - 6.4), (17, -R * tall - 6)], 18, obj=o, dens=1.4)
    low = min(i["P"][..., 2].min() for i in m.isl[n0:])
    lean = rot((0, 1, 0), 7.0)
    for i in m.isl[n0:]:                                             # it has rolled over a little and lies on its lowest leaves
        i["P"] = i["P"] @ lean.T
    low = np.percentile(np.concatenate([i["P"].reshape(-1, 3)[:, 2] for i in m.isl[n0:]]), 0.4)
    for i in m.isl[n0:]:
        i["P"] = i["P"] - V3(0, 0, low)
        i["P"][..., 2] = np.maximum(i["P"][..., 2], 0.0)


def fallen(m):
    o = N_ + "Leaves"
    r = rng(15)
    for i, (kind, x, y, turn, tip) in enumerate((("savoy", 0, 0, 20, 14), ("white", 40, 210, 130, -10), ("savoy", -30, -230, 250, 172), ("red", 95, 95, 310, 8))):
        R = KINDS[kind][0]
        u, v, w, P, nrm = blade(R * 1.35, 1.0, 0.0, PI * 0.18, PI * 0.72, 0.80, 0.30, 1.0 if kind == "savoy" else 0.7, 300 + i, torn=1.0, nu=21, nv=29)
        c = P[10, 14]
        M = rot((0, 0, 1), turn) @ rot((1, 0, 0), tip) @ rot((0, 1, 0), 92 if abs(tip) < 90 else 88)
        P, nrm = (P - c) @ M.T, nrm @ M.T
        P[..., 2] -= P[..., 2].min()
        P[..., 2] = 26.0 * (P[..., 2] / 26.0) / (1 + P[..., 2] / 70.0)                                                                   # it lies: the weight of the wet has pressed it down
        lay_leaf(m, kind + "loose", o, (u, v, w, P + V3(x, y, 0.8 + r.uniform(0, 1.0)), nrm), 1.0, True, 40 + i)


def paint_greens(A):
    A.ao = A.rays(36, 60.0, bias=1.0)
    p, l, q = A.p, A.l, A.on
    x, s, who = l[:, 0], l[:, 1], l[:, 2]
    Q = np.stack([x, s, who * 97.0], 1).astype(F)
    n1, n2, n3 = fbm(Q, 60, 1, 4), fbm(Q, 14, 2, 4), fbm(Q, 1.6, 3, 4)
    # the net of veins: one strong one, branches that leave it upwards and bend, and a net between them
    ax = np.abs(x)
    rib = np.exp(-(ax / (4.2 * np.clip(1.15 - s / 230.0, 0.15, 1.2))) ** 2)
    w = s - 0.62 * ax - 0.0016 * ax ** 2 + 5 * n1
    side = np.sign(x)
    c = np.mod(w / 26.0 + 0.23 * side + 0.31 * who, 1.0) - 0.5
    branch = np.exp(-(c * 26.0 / (1.9 * np.clip(1.1 - ax / 90.0, 0.25, 1))) ** 2) * sm(0, 6, ax)
    w2 = s + 0.55 * ax + 4 * n1
    c2 = np.mod(w2 / 11.0, 1.0) - 0.5
    twig = np.exp(-(c2 * 11.0 / 0.8) ** 2) * sm(3, 12, ax) * 0.55
    net = cells(np.stack([x, s, who * 50], 1).astype(F), 7.5, 9)
    fine = sm(0.22, 0.02, net[1] - net[0]) * 0.40
    vein = np.clip(np.maximum(np.maximum(rib, 0.85 * branch), np.maximum(twig, fine)), 0, 1)
    for kind, deep, light, veins, outer in (("savoy", (0.115, 0.180, 0.052), (0.190, 0.255, 0.085), (0.300, 0.350, 0.170), (0.036, 0.082, 0.024)), ("white", (0.300, 0.365, 0.165), (0.395, 0.440, 0.230), (0.470, 0.500, 0.330), (0.120, 0.205, 0.062)),
                                            ("red", (0.052, 0.011, 0.034), (0.085, 0.022, 0.058), (0.235, 0.120, 0.175), (0.042, 0.013, 0.036))):
        k = q(kind, kind + "heart", kind + "loose", kind + "loosein")
        lo = q(kind + "loose", kind + "loosein")
        A.lay(k * 1.0, np.array(deep, F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.46)
        A.lay(k * sm(-0.1, 0.4, n1 - 0.3 * (who / 9.0) * (who < 10) + 0.12) * 0.5, light, 0.46)
        A.lay(lo * np.clip(0.75 + 0.5 * n1, 0, 1), np.array(outer, F) * (1 + 0.16 * n2 + 0.08 * n3)[:, None], 0.44)
        A.lay(k * (who > 5) * (who < 10) * 0.45, np.array(outer, F) * 1.35, 0.44)
        A.lay(k * vein * (0.85 if kind != "savoy" else 0.70), np.array(veins, F) * (1 + 0.06 * n2)[:, None], 0.48)
        A.lay(q(kind + "loosein") * 0.30, np.array(light, F), 0.5)
        if kind == "savoy":                                          # blistered between the veins
            blister = np.clip(net[0] / 0.75, 0, 1)
            A.h += k * 2.6 * (1 - blister ** 2) * (1 - vein)
            A.lay(k * sm(0.30, 0.75, blister) * (1 - vein) * 0.45, np.array(outer, F) * 0.55, 0.5)
        else:
            A.h += k * (0.9 * vein + 0.35 * n2)
        bloom = k * np.clip(0.35 + 0.7 * n1 + 0.4 * n2, 0, 1) * (0.32 if kind == "red" else 0.16)                                       # the wax that clouds it
        A.lay(bloom, (0.180, 0.150, 0.200) if kind == "red" else (0.320, 0.380, 0.280), 0.62)
    leaf = q(*[a + b for a in KINDS for b in ("", "loose", "loosein")])
    lo = q(*[a + b for a in KINDS for b in ("loose", "loosein")])
    # torn margins go brown, holes of slugs, bruises
    margin = sm(0.80, 0.99, A.blur((1 - vein) * 0 + 1.0, 1)) * 0
    del margin
    hole = lo * sm(0.33, 0.42, fbm(Q, 9, 31, 3) + 0.2 * n1)
    A.lay(hole * 0.75, (0.060, 0.042, 0.018), 0.7)
    A.h -= hole * 0.5
    rot_ = leaf * sm(0.30, 0.62, fbm(Q, 34, 33, 4) + 0.35 * (lo * 1.0) - 0.05)
    A.lay(rot_ * 0.50, (0.115, 0.082, 0.034), 0.6)
    A.lay(q("stump") * 1.0, (0.300, 0.310, 0.170), 0.6)
    rr = np.hypot(p[:, 0], p[:, 1])
    A.lay(q("stumpcut") * 1.0, np.array([0.430, 0.390, 0.260], F) * (1 + 0.15 * np.sin(rr * 2) + 0.2 * n3)[:, None], 0.7)
    # earth in the folds, water on what faces up: beads and films
    A.lay(leaf * sm(0.55, 0.20, A.ao + 0.1 * n2) * 0.55, (0.030, 0.034, 0.014), 0.75)
    A.lay(leaf * sm(0.34, 0.5, fbm(Q, 6, 35, 4) + 0.35 * sm(0.5, 0.2, A.ao)) * 0.5, (0.070, 0.052, 0.033), 0.9)
    P3 = p.astype(F)
    wet = np.zeros(A.k, F)
    for cell, seed, lot in ((9.0, 41, 0.45), (5.0, 42, 0.55), (3.0, 43, 0.5)):
        d, _, num = cells(P3, cell, seed)[:3]
        big = np.mod(num * 7.31, 1.0)
        size = cell * (0.10 + 0.20 * big)
        bead = np.clip(1 - (d * cell / size) ** 2, 0, 1) * (np.mod(num * 3.77, 1.0) < lot)
        A.h += leaf * 0.55 * np.sqrt(bead) * size * 0.45
        wet = np.maximum(wet, sm(0.0, 0.15, bead))
    film = sm(0.05, 0.45, n1 + 0.4 * n2 + 0.35 * A.n[:, 2])
    A.lay(leaf * film * 0.8, None, 0.20)
    A.c *= (1 - 0.22 * (leaf * film))[:, None]
    A.lay(leaf * wet, None, 0.07)
    A.c *= (1 - 0.12 * (leaf * wet))[:, None]
    A.r = np.clip(A.r, 0.06, 1)


def shelf(make, n, x):
    """n things that are laid down many times over: each is built by itself, far from the others, or they would throw their shadows on each other."""
    out = []
    for i in range(n):
        li = G.Mesh()
        make(li, i)
        li.seat = V3(x, 700.0 * i, 0)
        for k in li.isl:
            k["P"] = k["P"] + li.seat
            k["obj"] = "_lib"
        out.append(li)
    return out


# ------------------------------------------------------------------ the crate with leeks and carrots
def leek(m, o, i, at, turn, lift):
    r = rng(60 + i)
    M = rot((0, 0, 1), turn) @ rot((0, 1, 0), -lift)
    P0 = np.asarray(at, float)
    R, long = r.uniform(13.5, 17.5), r.uniform(165, 205)
    put = lambda P: P @ M.T + P0                                     # noqa: E731
    x = np.array([-6, 0, 6, 14, 40, 90, 140, long])
    rad = R * np.array([0.35, 0.95, 1.12, 1.10, 1.0, 0.98, 1.0, 1.10])
    bow = r.normal(0, 7)
    path = np.stack([x, bow * np.sin(np.clip(x, 0, None) / long * PI), 0 * x], 1)
    n0 = len(m.isl)
    m.tube("leek", path, rad, 16, obj=o, dens=1.5, smooth=70)
    for i_ in m.isl[n0:]:
        i_["L"] = i_["L"] * [1, 1, 1] + [0, 0, 0]
        i_["P"] = put(i_["P"])
    for j in range(16):                                              # the beard of its root
        a = r.uniform(0, TAU)
        d = unit(V3(-1.0, 0.9 * math.cos(a), 0.9 * math.sin(a)))
        s = V3(-3, 0.5 * R * math.cos(a), 0.5 * R * math.sin(a))
        le = r.uniform(12, 30)
        q = np.array([s, s + d * le * 0.5 + r.normal(0, 2, 3), s + d * le + r.normal(0, 5, 3) - V3(0, 0, 3)])
        m.tube("root", put(q), [0.9, 0.7, 0.3], 4, obj=o, dens=0.6)
    for j in range(6):                                               # leaves, folded along the middle, two rows of them, cut off by the grower
        side = 1 if j % 2 else -1
        le = r.uniform(150, 235)
        t = np.linspace(0, 1, 15)
        w = np.linspace(-1, 1, 7)
        T_, W_ = np.meshgrid(t, w, indexing="ij")
        spread = side * (0.10 + 0.10 * (j // 2)) + r.normal(0, 0.04)
        half = (R * 0.95 + (R * 0.35) * np.sin(T_ * PI * 0.9)) * (1 - 0.25 * T_)
        X = long - 24 - 6 * j + le * T_
        Y = bow * 0 + (X - long + 24) * np.sin(spread * 2.2) * T_ ** 0.6 + W_ * half * np.cos(0.6) + side * 1.2 * j
        Z = np.abs(W_) * half * 0.62 * (1 - 0.65 * T_) + 2.0 * j - 9 - (28 + 14 * r.random()) * T_ ** 2.3 + 5 * np.sin(5 * T_ + j) * T_
        P = np.stack([X, Y, Z], -1)
        uv = np.stack([le * T_, W_ * half], -1)
        L = np.stack([long + le * T_, W_ * half, 0 * T_ + j], -1)
        nn = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        nn = nn * np.sign(nn[..., 2].mean())
        m.grid("leaf", put(P + nn * 0.6), uv, L, flip=False, obj=o, dens=1.2, smooth=60)
        m.grid("leaf", put(P - nn * 0.6), uv * [1, -1], L, flip=True, obj=o, dens=0.8, smooth=60)


def carrot(m, i):
    r = rng(80 + i)
    long, R = r.uniform(125, 185), r.uniform(12.5, 17)
    x = np.linspace(0, 1, 15)
    rad = R * (np.clip(x / 0.06, 0, 1) ** 0.5) * (1 - 0.62 * x ** 1.5) * np.where(x > 0.93, np.clip((1 - x) / 0.07, 0.10, 1), 1) * (1 + 0.05 * np.sin(17 * x + i))
    bow = np.stack([x * long, 7 * np.sin(x * 3 + i) * x, 5 * np.sin(x * 2.2 + 2 * i) * x], 1)
    m.tube("carrot%d" % i, bow, np.maximum(rad, 0.6), 14, obj="_lib", dens=2.0, smooth=70)
    for j in range(7):
        a = j * 0.9
        q = np.array([[2, 3 * math.cos(a), 3 * math.sin(a)], [-8, 5 * math.cos(a), 5 * math.sin(a)], [-8 - r.uniform(5, 26), 9 * math.cos(a), 9 * math.sin(a)]])
        m.tube("stalk", q, [2.1, 1.7, 1.2], 6, obj="_lib%d" % i, dens=1.0)


CR = (330.0, 470.0, 165.0)


def crate(m):
    o = N_ + "Crate"
    k = dict(obj=o)
    D, W, H = CR
    r = rng(17)
    for s in (-1, 1):
        for j, z in enumerate((38, 122)):                            # long sides: two boards; short sides too
            m.box("wood", (s * (D / 2 - 4), r.normal(0, 2), z + r.normal(0, 1.5)), (7, W, 66), 1.2, n=(1, 6, 1), dens=1.3, **k)
            m.box("wood", (r.normal(0, 2), s * (W / 2 - 13), z + r.normal(0, 1.5)), (D - 18, 9, 66), 1.2, n=(4, 1, 1), dens=1.3, **k)
        for t in (-1, 1):
            m.box("wood", (s * (D / 2 - 19), t * (W / 2 - 28), H / 2 + 6), (22, 22, H + 16), 2.0, dens=1.0, **k)
    for y in np.linspace(-W / 2 + 34, W / 2 - 34, 6):
        m.box("wood", (0, y + r.normal(0, 3), 5), (D - 4, 62, 7), 1.2, dens=0.7, **k)
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 35), indexing="ij")                                                   # the paper and the earth they lie on
    X, Y = u * (D / 2 - 9), v * (W / 2 - 18)
    Z = 78 + 9 * fbm(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), 60, 4, 4).reshape(X.shape) + 24 * sm(0.75, 1.0, np.maximum(np.abs(u), np.abs(v)))
    m.grid("bed", np.stack([X, Y, Z], -1), np.stack([X, Y], -1), np.stack([X, Y, Z], -1), dens=0.7, smooth=70, **k)
    for i in range(6):                                               # the leeks lie along it, their leaves hang over the end
        leek(m, o, i, (-118 + 27.5 * i + r.normal(0, 3), -196 + r.uniform(-6, 14), 103 + (18 if i in (2, 4) else 0) + r.normal(0, 2)), 90 + r.normal(0, 3.5), 5 + r.uniform(0, 3))
    libs = shelf(carrot, 5, 9000.0)
    for li in libs:
        m += li
    n = 0
    for layer, z, count in ((0, 94, 8), (1, 114, 7), (2, 134, 4)):
        for j in range(count):
            a = r.normal(90, 8) + (180 if r.random() < 0.35 else 0)
            y0 = r.uniform(-120, 20) + 60
            x0 = 62 + (j - count / 2 + 0.5) * 13.5 + r.normal(0, 2) + 34
            M = rot((0, 0, 1), a) @ rot((0, 1, 0), r.normal(0, 5)) @ rot((1, 0, 0), r.uniform(0, 360))
            at = V3(min(x0, 128), y0 - 70 * math.sin(math.radians(a)), z + r.normal(0, 3))
            m.copies(libs[n % 5], M, at, o)
            n += 1


# ------------------------------------------------------------------ oranges
def orange(m, i):
    r = rng(90 + i)
    a, t = np.meshgrid(np.linspace(0, TAU, 23), np.linspace(0, PI, 13), indexing="ij")
    R = 36.5 + r.normal(0, 1.0)
    d = np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)], -1)
    P = d * R * (1 + 0.02 * np.sin(2 * a + i) * np.sin(t) - 0.05 * np.exp(-(t / 0.22) ** 2) - 0.02 * np.exp(-((PI - t) / 0.2) ** 2))[..., None] * [1, 1, 0.95]
    P[-1] = P[0]
    m.grid("orange%d" % i, P, np.stack([a * R * 0.75, t * R], -1), np.stack([a, t, 0 * a + i], -1), obj="_olib", dens=1.7, smooth=80)


TR = (300.0, 400.0, 70.0)


def oranges(m):
    o = N_ + "Oranges"
    k = dict(obj=o)
    D, W, H = TR
    for s in (-1, 1):
        m.box("carton", (s * D / 2, 0, H / 2), (4, W, H), 1.0, n=(1, 6, 1), dens=1.2, deform=lambda P: P + np.stack([5 * np.sign(P[..., 0]) * (P[..., 2] / H) * np.cos(P[..., 1] / W * PI), 0 * P[..., 0], 0 * P[..., 0]], -1), **k)
        m.box("carton", (0, s * W / 2, H / 2 + 8), (D, 4, H + 16), 1.0, n=(5, 1, 1), dens=1.2, **k)
        m.box("carton", (0, s * (W / 2 - 24), H + 1), (D - 6, 46, 3.5), 1.0, dens=1.0, **k)
    m.box("carton", (0, 0, 2), (D, W, 4), 1.0, dens=0.4, **k)
    u, v = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 27), indexing="ij")
    X, Y = u * (D / 2 - 3), v * (W / 2 - 3)
    Z = 20 + 14 * np.abs(fbm(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), 45, 6, 3).reshape(X.shape)) + 34 * sm(0.80, 1.0, np.maximum(np.abs(u), np.abs(v)))
    m.grid("tissue", np.stack([X, Y, Z], -1), np.stack([X, Y], -1), np.stack([X, Y, Z], -1), dens=0.9, smooth=50, **k)
    libs = shelf(orange, 4, 12000.0)
    for li in libs:
        m += li
    r = rng(18)
    spots = []
    for row in range(5):
        for j in range(4 if row % 2 else 3):
            spots.append(((j - (1.5 if row % 2 else 1.0)) * 73.5, (row - 2) * 66.5, 52.0))
    for x, y in ((-37, -32), (36, -30), (-1, 34), (72, 36), (-73, 35), (0, -98)):
        spots.append((x, y, 109.0))
    for n, (x, y, z) in enumerate(spots):
        if n == 4:                                                   # one is gone
            continue
        a = r.normal(size=(3, 3))
        q, _ = np.linalg.qr(a)
        q = q * np.sign(np.linalg.det(q))
        m.copies(libs[n % 4], q, V3(x + r.normal(0, 2), y + r.normal(0, 2), z + r.normal(0, 1.5)), o)


# ------------------------------------------------------------------ the cards
CARDS = {"Cabbage": (("CABBAGES", 15.5, 0), ("60p", 34.0, 1), ("SAVOYS 80", 13.0, 0)), "Leeks": (("LEEKS", 19.0, 0), ("45p a lb", 23.0, 1), ("CARROTS 30", 13.5, 0)), "Oranges": (("ORANGES", 17.5, 0), ("5 for", 19.0, 1), ("1 POUND", 21.0, 1))}
CW, CH = 168.0, 118.0


def card(m, name):
    o = N_ + "Card_" + name
    j = list(CARDS).index(name)
    u, v = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 11), indexing="ij")
    bend = 5.0 * u ** 2 + 6.0 * sm(0.5, 1, u) * sm(0.2, 1, -v) + 1.5 * np.sin(3 * u + j)
    P = np.stack([bend + 2.0, u * CW / 2, 205 + v * CH / 2], -1)
    L = np.stack([u * CW / 2, v * CH / 2, 0 * u + j], -1)
    m.grid("card%d" % j, P + [0.5, 0, 0], L[..., :2], L, flip=False, obj=o, dens=2.2, smooth=70)
    m.grid("cardback", P - [0.5, 0, 0], L[..., :2] * [-1, 1], L, flip=True, obj=o, dens=0.5, smooth=70)
    m.tube("stick", [[-1.5, 2, 0], [-1.5, 1, 9], [-1.5, 0, 130], [-1.5, -2, 246]], [0.6, 2.4, 2.6, 2.6], 8, obj=o, dens=1.2)


def market(m):
    crate(m)
    oranges(m)
    for n in CARDS:
        card(m, n)


def paint_market(A):
    A.ao = A.rays(36, 50.0, bias=0.8)
    p, l, q, n = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 70, 1, 4), fbm(p, 16, 2, 5), fbm(p, 1.8, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    # wood: rough sawn, grey from the wet, the grower's name in stencil
    wd = q("wood")
    long = np.where(np.abs(n[:, 0]) > 0.6, p[:, 1], np.where(np.abs(p[:, 1]) > CR[1] / 2 - 22, p[:, 0], p[:, 1]))
    g = fbm(np.stack([long * 0.05, p[:, 2] * 1.0, p[:, 0] * 0.3 + p[:, 1] * 0.02], 1).astype(F), 5, 7, 4)
    A.lay(wd * 1.0, np.array([0.215, 0.165, 0.108], F) * (1 + 0.22 * g + 0.12 * n1)[:, None], 0.84)
    A.lay(wd * sm(-0.1, 0.45, n1 + 0.4 * n2) * 0.45, (0.150, 0.138, 0.118), 0.86)
    A.h += wd * (0.5 * g + 0.08 * n3)
    im = np.zeros((520, 4700), F)
    words(im, 10, "MARSH END GROWERS", 235, 37, 33.0, FIRA % "Bold", "ms", gap=1.6)
    k = np.where(wd & (n[:, 0] > 0.8) & (p[:, 2] > 92) & (p[:, 2] < 156))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, p[k, 1] + 235, 26 - (p[k, 2] - 122))
    A.lay(w * np.clip(0.55 + 1.3 * n2 + 0.6 * g, 0, 0.95), (0.030, 0.045, 0.080), 0.8)
    EARTH = np.array([0.058, 0.041, 0.027], F)
    A.lay(wd * sm(60, 0, p[:, 2] + 25 * n2) * 0.6, EARTH * 1.4, 0.92)
    A.lay(q("bed") * 1.0, EARTH * (1 + 0.35 * n3 + 0.2 * n2)[:, None], 0.94)
    A.lay(q("bed") * sm(0.0, 0.25, n1) * 0.8, np.array([0.300, 0.290, 0.260], F) * (1 + 0.1 * n2)[:, None], 0.85)                       # yesterday's paper
    # leeks: white below, pale green, then dark blue-green blades with lines along them
    lk, lf = q("leek"), q("leaf")
    x = l[:, 0]
    th = l[:, 1]
    lines = np.sin(th * 34 + 3 * n2) * 0.5 + 0.5
    A.lay(lk * 1.0, np.array([0.560, 0.560, 0.470], F) * (1 + 0.05 * n2)[:, None], 0.42)
    A.lay(lk * sm(60, 190, x + 14 * n1) * 0.9, (0.330, 0.410, 0.180), 0.42)
    A.lay(lk * lines * 0.16, (0.40, 0.42, 0.28), 0.42)
    A.h += lk * 0.12 * lines
    ln = np.sin(l[:, 1] * TAU / 2.6) * 0.5 + 0.5
    A.lay(lf * 1.0, np.array([0.062, 0.118, 0.050], F) * (1 + 0.16 * n1 + 0.10 * n2)[:, None], 0.44)
    A.lay(lf * sm(215, 165, x + 12 * n2) * 0.8, (0.240, 0.320, 0.120), 0.44)
    A.lay(lf * ln * 0.25, (0.120, 0.185, 0.095), 0.46)
    A.lay(lf * np.exp(-(l[:, 1] / 1.6) ** 2) * 0.5, (0.170, 0.235, 0.120), 0.46)
    A.lay(lf * np.clip(0.2 + n1, 0, 1) * 0.35, (0.160, 0.205, 0.190), 0.6)                                                               # wax
    A.lay(lf * sm(0.25, 0.55, n2 + 0.6 * n1) * 0.6, (0.190, 0.150, 0.060), 0.7)
    A.h += lf * 0.16 * ln
    A.lay(q("root") * 1.0, (0.340, 0.310, 0.230), 0.85)
    # carrots
    ca = q(*["carrot%d" % i for i in range(5)])
    ring = fbm(np.stack([x * 1.0, 0 * x + p[:, 1] * 0.03, 0 * x], 1).astype(F), 5.5, 21, 3)
    A.lay(ca * 1.0, np.array([0.520, 0.155, 0.022], F) * (1 + 0.10 * n1 + 0.08 * n2)[:, None], 0.50)
    A.lay(ca * sm(16, 4, x) * 0.6, (0.190, 0.150, 0.035), 0.6)
    A.lay(ca * sm(0.14, 0.30, ring) * 0.55, (0.300, 0.110, 0.030), 0.7)
    A.h -= ca * 0.5 * sm(0.14, 0.30, ring)
    A.lay(q("stalk") * 1.0, np.array([0.130, 0.190, 0.055], F) * (1 + 0.2 * n2)[:, None], 0.5)
    mud = q("leek", "leaf", "root", "stalk") | ca
    soil = sm(0.0, 0.34, fbm(p, 24, 23, 4) + 0.35 * n2 + 0.25 * sm(95, 0, x) * lk + 0.20 * ca)
    A.lay(mud * soil * np.clip(0.75 + 0.5 * n3, 0, 1) * 0.92, EARTH * (1 + 0.4 * n3)[:, None], 0.93)
    A.h += mud * soil * (0.55 + 0.55 * n3)
    A.lay(mud * sm(0.55, 0.2, A.ao) * 0.6, EARTH * 0.55, 0.9)
    # oranges: pores, a stalk's scar, the sticker of somebody's grove, some bruised
    og = q(*["orange%d" % i for i in range(4)])
    pores = cells(p, 1.9, 31)
    A.lay(og * 1.0, np.array([0.560, 0.180, 0.012], F) * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.40)
    A.lay(og * sm(0.1, 0.5, n1 + 0.4 * n2) * 0.4, (0.480, 0.235, 0.020), 0.42)
    pit = np.clip(1 - pores[0] / 0.42, 0, 1)
    A.h -= og * 0.16 * pit
    A.lay(og * pit * 0.22, (0.420, 0.110, 0.008), 0.46)
    t = l[:, 1]
    A.lay(og * np.exp(-(t / 0.075) ** 2), (0.120, 0.130, 0.045), 0.8)
    A.lay(og * np.exp(-((t - 0.13) / 0.05) ** 2) * 0.35, (0.330, 0.190, 0.040), 0.6)
    A.lay(og * np.exp(-((PI - t) / 0.05) ** 2) * 0.8, (0.190, 0.110, 0.030), 0.8)
    st = og * sm(1.0, 0.9, np.hypot((l[:, 0] - 2.0) * 36 * np.sin(t) / 9.0, (t - 1.15) * 36 / 6.6))
    st = st * (l[:, 2] < 2.5)
    A.lay(st, (0.040, 0.070, 0.190), 0.35)
    im = np.zeros((320, 420), F)
    words(im, 20, "SOLANA", 10.5, 9.4, 4.4, FIRA % "Bold", "ms")
    k = np.where(st > 0.3)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 20, (l[k, 0] - 2.0) * 36 * np.sin(t[k]) + 10.5, (t[k] - 1.15) * 36 + 8)
    A.lay(w, (0.62, 0.60, 0.55), 0.35)
    A.h += st * 0.06
    A.lay(q("carton") * 1.0, np.array([0.255, 0.185, 0.118], F) * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.86)
    face = q("carton") * (n[:, 0] > 0.8) * (p[:, 0] > TR[0] / 2 - 10)
    im = np.zeros((700, 4000), F)
    words(im, 10, "ORANGES", 200, 46, 40.0, FIRA % "Bold", "ms", gap=6.0)
    words(im, 10, "Class 2      Keep dry      24", 200, 62, 11.0, FIRA % "Regular", "ms")
    k = np.where(face > 0.5)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, p[k, 1] + 200, 70 - p[k, 2])
    A.lay(w * np.clip(0.8 + 0.8 * n2, 0, 0.95), (0.330, 0.070, 0.015), 0.82)
    A.lay(q("carton") * sm(26, 0, p[:, 2] + 12 * n2) * 0.55, (0.120, 0.085, 0.052), 0.8)                                                 # it stands in the wet
    A.lay(q("carton") * sm(0.6, 0.2, A.ao) * 0.5, (0.090, 0.062, 0.038), 0.9)
    A.lay(q("tissue") * 1.0, np.array([0.150, 0.060, 0.165], F) * (1 + 0.15 * n2)[:, None], 0.72)
    A.h += q("tissue") * 1.6 * np.abs(fbm(p, 11, 33, 3))
    # cards: marker on white card, the rain has got at them
    for j, name in enumerate(CARDS):
        c = q("card%d" % j)
        A.lay(c * 1.0, np.array([0.640, 0.625, 0.570], F) * (1 + 0.03 * n2)[:, None], 0.62)
        im, im2 = np.zeros((int(CH * 8), int(CW * 8)), F), np.zeros((int(CH * 8), int(CW * 8)), F)
        y0 = 0.0
        for (text, high, red), y0 in zip(CARDS[name], (30.0, 74.0, 104.0)):
            blank = np.zeros((400, 3000), F)
            wide = pencil(blank, 2, text, 2, 120, high, 400 + 10 * j, 1.0, 1.0, gap=0.13, fours=0.0) - 2
            size = high * min(1.0, 146.0 / wide)
            wide *= size / high
            pencil(im2 if red else im, 8, text, CW / 2 - wide / 2, y0, size, 400 + 10 * j, 4.6 if red else 3.4, 0.95, gap=0.13, fours=0.0)
        k = np.where(c)[0]
        for img, col in ((im, (0.014, 0.014, 0.018)), (im2, (0.360, 0.022, 0.020))):
            w = np.zeros(A.k, F)
            w[k] = read(img, 8, l[k, 0] + CW / 2, CH / 2 - l[k, 1])
            blur = np.zeros(A.k, F)
            import cv2
            blur[k] = read(cv2.GaussianBlur(img, (0, 0), 14), 8, l[k, 0] + CW / 2, CH / 2 - l[k, 1] - 5)
            A.lay(c * np.clip(blur * 1.6, 0, 1) * sm(0.0, 0.35, n1 + 0.4 * n2) * 0.45, np.array(col, F) * 0.6 + np.array([0.16, 0.15, 0.17], F), 0.6)                                # it runs
            A.lay(w * 0.95, col, 0.5)
        A.lay(c * sm(0.05, 0.5, n1 + 0.5 * n2) * 0.30, (0.420, 0.395, 0.330), 0.5)
    A.lay(q("cardback") * 1.0, (0.330, 0.285, 0.215), 0.85)
    A.lay(q("stick") * 1.0, np.array([0.330, 0.250, 0.150], F) * (1 + 0.15 * n3)[:, None], 0.8)
    # rain on all of it
    P3 = p.astype(F)
    for cell, seed, lot in ((8.0, 41, 0.35), (4.5, 42, 0.45)):
        d, _, num = cells(P3, cell, seed)[:3]
        size = cell * (0.10 + 0.18 * np.mod(num * 7.31, 1.0))
        bead = np.clip(1 - (d * cell / size) ** 2, 0, 1) * (np.mod(num * 3.77, 1.0) < lot) * (og | lf | lk | q("card0", "card1", "card2"))
        A.h += 0.45 * np.sqrt(bead) * size * 0.45
        A.lay(sm(0.0, 0.15, bead), None, 0.08)
    film = sm(0.0, 0.5, n1 + 0.4 * n2 + 0.4 * n[:, 2]) * (og | lf | lk | ca | wd | q("carton"))
    A.lay(film * 0.6, None, 0.26)
    A.c *= (1 - 0.18 * film)[:, None]
    A.r = np.clip(A.r, 0.07, 1)


def greens(m):
    for k in KINDS:
        cabbage(m, k)
    fallen(m)


GROUPS = {"Greens": (greens, paint_greens, 2048, 2048, 60.0, 420), "Market": (market, paint_market, 2048, 2048, 50.0, 480)}
