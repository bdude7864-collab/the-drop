"""THE DROP - mission 3.1: the rotten windlass over the shaft, the strip of carpet over its edge, and the rope round the tomb. td_crypt31_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import F, V3, fbm, rot, sheet, sm, spline, strap, unit
from td_crypt31_hand import bar
from td_garage_lib import cells
from td_pool28_things import RR, lay_rope, paint_ropes, rope_books
from td_river27_camp import krab

rng = np.random.default_rng
TAU, PI = math.tau, math.pi


# ------------------------------------------------------------------ the windlass
def timber(m, o, a, b, w, d, seed, up=(0, 0, 1), rot_at=(), part="oak", grooves=(), dens=1.0):
    """A beam from a to b, w across `side` = up x along, d along up, long gone soft: its edges have been eaten, cracks run along it. rot_at: (how far along, how long, how deep) where it has crumbled away."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    s = np.linspace(0, L, max(8, int(L / 17)))
    P = a + (b - a) * (s / L)[:, None]
    r = rng(seed)
    cracks = [(r.uniform(0, TAU), r.uniform(0.10, 0.22) * r.choice([-1, 1]), r.uniform(9, 24), r.uniform(0.0, 0.5) * L, r.uniform(0.5, 1.0) * L) for _ in range(5)]

    def soft(X, th, R, T):
        Q = X - P[:, None]
        n = unit(Q)
        S = np.stack([Q @ unit(np.cross(np.asarray(up, float), T[0])), Q @ np.asarray(up, float), np.broadcast_to(s[:, None], R.shape)], -1).reshape(-1, 3)      # across, up, along: the grain runs along
        g = fbm(S * np.array([1, 1, 0.10]) + seed * 700, 34, seed, 4, 0.6).reshape(R.shape)
        big = fbm(S * np.array([1, 1, 0.45]) + seed * 900, 170, seed + 1, 4).reshape(R.shape)
        edge = sm(0.40, 0.95, np.abs(np.sin(2 * th)))[None]
        away = 5.0 * g + 7.0 * big - 15.0 * edge * sm(-0.05, 0.45, big + 0.4 * g) - 3.0
        for q, bend, deep, e0, e1 in cracks:
            c = np.mod(th[None] - q - bend * np.sin(s / 330.0 + q)[:, None] + PI, TAU) - PI
            along = (sm(e0 - 60, e0 + 120, s) * sm(e1 + 60, e1 - 120, s))[:, None]
            away = away - deep * along * np.exp(-(c * R / 6.5) ** 2)
        for at, long, deep in rot_at:
            k = np.exp(-((s - at) / long) ** 2)[:, None]
            away = away - deep * k * np.clip(0.75 + 1.6 * g + 0.9 * big, 0, 1.7)
        for at, wide, deep, face in grooves:                         # what ropes have cut
            away = away - deep * np.exp(-((s[:, None] - at) / wide) ** 2) * np.exp(-((np.mod(th[None] - face + PI, TAU) - PI) / 0.75) ** 2)
        return X + n * np.maximum(away, -0.72 * R)[..., None]
    bar(m, part, o, P, lambda i: [(0.0, w / 2), (PI / 2, d / 2), (PI, w / 2), (1.5 * PI, d / 2)], 96, up=up, p=44, more=soft, swell=-9.0, dens=dens, smooth=60)


def windlass(m, o="SM_Crypt31_Windlass"):
    """Two posts and a beam over the shaft, along y. The middle of the shaft's mouth on the floor is the origin."""
    r = rng(12)
    for s in (-1, 1):                                                # s = -1: Unreal's +y, where it is worst
        timber(m, o, (0, s * 1250, 0), (0, s * 1250, 1842), 205, 200, 20 + s, up=(1, 0, 0), rot_at=((60, 120, 34), (1500, 90, 20)) if s < 0 else ((40, 90, 22),))
        m.box("stone", (0, s * 1250, 12), (330, 330, 34), 7.0, obj=o, n=(5, 5, 1), dens=0.8, skip=("-z",), deform=lambda P: P + 2.5 * fbm(P.reshape(-1, 3), 60, 4, 3).reshape(P.shape[:-1])[..., None])
        if s > 0:                                                    # a brace; the other post has lost its own
            timber(m, o, (0, s * 1160, 1395), (0, s * 780, 1842), 96, 88, 43, up=(1, 0, 0), dens=0.8)
    timber(m, o, (0, 1475, 1950), (0, -1475, 1950), 232, 238, 31, up=(0, 0, 1), rot_at=((2905, 170, 78), (1650, 130, 30), (400, 120, 16)), grooves=((1430, 13, 17, PI / 2), (1522, 11, 12, PI / 2)), dens=1.1)
    for s in (-1, 1):                                                # iron straps over the joints
        y = s * 1250
        for x in (-1, 1):
            q = np.array([[x * 119, y, 1560], [x * 121, y, 1700], [x * 124, y, 1850], [x * 126, y, 1950], [x * 125, y, 2040], [x * 119, y, 2069], [x * 104, y, 2078], [x * 50, y, 2081], [0, y, 2081]], float) + r.normal(0, 1.2, (9, 3)) * [1, 1, 0]
            strap(m, o, "iron", spline(q, 40), (0, 1, 0), 52.0, 6.0, 1.0)
            for z in (1590, 1690, 1905, 2010):
                m.lathe("iron", [(11, 0), (11.5, 3), (7, 7), (0.01, 8.5)], 12, rot((0, 1, 0), 90 * x), V3(x * 126, y + r.normal(0, 7), z), obj=o, dens=1.4)
    q = np.linspace(0, PI, 20)                                       # an eye bolt under the middle, with an old hook in it
    m.tube("iron", [[0, 24, 2085], [0, 24, 1822]], 9.5, 14, obj=o, dens=1.0)
    m.lathe("iron", [(24, 2078), (24, 2086), (15, 2090), (15, 2102), (0.01, 2104)], 6, np.eye(3), V3(0, 24, 0), obj=o, dens=1.2)
    a = np.linspace(0, TAU, 41)
    m.tube("iron", np.stack([0 * a, 24 + 27 * np.sin(a), 1797 + 27 * np.cos(a)], 1), 8.0, 14, caps=False, obj=o, dens=1.2)
    hook = spline(np.array([[0, 24, 1772], [26, 24, 1748], [22, 24, 1716], [2, 24, 1698], [0, 24, 1660], [30, 24, 1632], [38, 24, 1590], [8, 24, 1560], [-28, 24, 1580], [-34, 24, 1612]], float), 60)
    m.tube("iron", hook, np.interp(np.linspace(0, 1, 60), [0, 0.3, 0.7, 0.92, 1], [7, 8, 11, 7, 2.5]), 14, obj=o, dens=1.2)
    # a white fungus where the beam is rotten through
    for k in range(16):
        c = V3(r.choice([-1, 1]) * r.uniform(88, 104), -r.uniform(1290, 1455), 1950 + r.uniform(-85, 85))
        wide, thick = r.uniform(18, 52), r.uniform(5, 10)
        d = V3(np.sign(c[0]), 0, 0)

        def shelf(P, c=c, wide=wide, thick=thick, d=d):
            Q = (P - c) @ np.stack([d, [0, 1, 0], [0, 0, 1]], 1)
            n = fbm(P * np.array([1, 1, 0.4], F), 21, 7, 4, 0.6)
            e = np.sqrt((Q[:, 0] / (0.72 * wide)) ** 2 + (Q[:, 1] / wide) ** 2 + ((Q[:, 2] + 0.10 * np.abs(Q[:, 0])) / thick) ** 2)
            return (e - 1 + 0.62 * n) * thick
        m.soft("fungus", shelf, c - [wide + 8, wide + 10, thick + 12], c + [wide + 8, wide + 10, thick + 12], 3.2, 420, obj=o, dens=1.0)


def paint_oak(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 420, 1, 4), fbm(p, 60, 2, 5), fbm(p, 6.0, 3, 4)
    w = q("oak", "oak_a", "oak_z")
    beam = np.abs(p[:, 2] - 1950) < 135
    al = np.where(beam & (np.abs(p[:, 0]) < 135), p[:, 1], p[:, 2])  # the grain runs along
    ac = np.stack([p[:, 0], np.where(al == p[:, 1], p[:, 2], p[:, 1]), al * 0.035], 1).astype(F)
    g1, g2 = fbm(ac, 22, 11, 4, 0.6), fbm(ac, 5.5, 12, 4, 0.6)
    A.lay(np.ones(A.k), (0.03, 0.025, 0.02), 0.85)
    A.lay(w * 1.0, np.array([0.058, 0.043, 0.030], F) * (1 + 0.30 * g1 + 0.34 * g2 + 0.18 * n1)[:, None], 0.84)
    A.h += w * (1.3 * g1 + 1.5 * g2 + 0.3 * n3)
    ck = w * sm(0.40, 0.62, fbm(ac, 13, 13, 4, 0.6, 1))
    A.lay(ck * 0.85, (0.008, 0.006, 0.005), 0.95)
    A.h -= 3.2 * ck
    rotten = w * sm(0.0, 0.5, n2 + 0.5 * n1 + 0.55 * np.exp(-((p[:, 1] + 1380) / 260) ** 2) * beam + 0.35 * sm(260, 40, p[:, 2]))
    cube = cells(ac * np.array([1, 1, 14.0], F) + 300, 24.0, 5)      # brown rot breaks across the grain into dice
    A.lay(rotten * 0.75, np.array([0.042, 0.024, 0.015], F) * (1 + 0.35 * n3 + 0.3 * (cube[2] - 0.5))[:, None], 0.93)
    A.h -= rotten * 3.4 * sm(0.14, 0.0, cube[1] - cube[0])
    A.lay(rotten * sm(0.10, 0.0, cube[1] - cube[0]) * 0.8, (0.009, 0.006, 0.005), 0.95)
    worm = w * sm(1.15, 0.85, cells(p, 11.0, 9)[0] * 11.0) * sm(-0.05, 0.25, fbm(p, 120, 14, 4))
    A.lay(worm * 0.95, (0.006, 0.005, 0.004), 0.95)
    A.h -= worm * 2.0
    end = q("oak_a", "oak_z")
    ring = np.sin(np.hypot(l[:, 0] - 40, l[:, 1] + 30) * TAU / 7.5 + 3 * n2)
    A.lay(end * sm(-0.2, 0.8, ring) * 0.35, (0.022, 0.016, 0.012), 0.9)
    A.h += end * 0.8 * ring
    top = w * sm(0.45, 0.9, A.n[:, 2])
    A.lay(top * np.clip(0.5 + 0.6 * n2, 0, 1) * 0.6, np.array([0.070, 0.062, 0.050], F), 0.95)
    A.lay(w * sm(1750, 2050, p[:, 2]) * np.clip(0.55 + 0.7 * n1 + 0.3 * n2, 0, 1) * 0.6, (0.0125, 0.0115, 0.010), 0.92)                 # soot
    A.lay(w * sm(420, 20, p[:, 2] + 160 * n1) * 0.55, (0.024, 0.021, 0.015), 0.58)                                                      # it stands in the wet
    # the threads of the fungus, where it has not come out yet
    web = np.abs(fbm(p * np.array([1, 0.6, 1], F), 46, 21, 6, 0.62))
    near = w * beam * sm(330, 60, np.abs(p[:, 1] + 1390)) * np.clip(0.8 + 1.2 * n2, 0, 1)
    A.lay(near * np.maximum(sm(0.055, 0.010, web), 0.55 * sm(0.10, 0.45, n2 + 0.3 * n1)) * 0.88, np.array([0.350, 0.330, 0.280], F) * (1 + 0.15 * n3)[:, None], 0.92)
    A.h += near * sm(0.055, 0.010, web) * 1.1
    f = q("fungus")
    A.lay(f * 1.0, np.array([0.285, 0.262, 0.212], F) * (1 + 0.20 * n2 + 0.16 * n3)[:, None], 0.78)
    A.lay(f * sm(0.1, 0.9, A.n[:, 2]) * 0.35, (0.230, 0.180, 0.120), 0.70)
    A.lay(f * sm(0.2, -0.6, A.n[:, 2]) * 0.35, (0.300, 0.260, 0.190), 0.85)
    ir = q("iron")
    A.lay(ir * 1.0, np.array([0.062, 0.035, 0.021], F) * (1 + 0.2 * n2 + 0.35 * n3)[:, None], 0.86, 0.05)
    A.lay(ir * sm(0.0, 0.4, n2) * 0.6, (0.028, 0.018, 0.013), 0.82, 0.08)
    A.h += ir * (0.8 * n3 + 0.5 * n2)
    st = q("stone")
    A.lay(st * 1.0, np.array([0.120, 0.110, 0.092], F) * (1 + 0.15 * n2 + 0.15 * n3)[:, None], 0.88)
    A.h += st * (1.2 * n2 + 0.6 * n3)
    A.lay(sm(0.60, 0.15, A.ao) * 0.75, (0.010, 0.008, 0.006), 0.92, 0.0)
    A.c *= np.where(f, 0.55, 0.68)[:, None]                          # it is looked at by lamplight, from a step away
    A.r = np.clip(A.r, 0.45, 1)


# ------------------------------------------------------------------ the carpet over the edge
def carpet(m, o="SM_Crypt31_Carpet"):
    """A piece of a church's runner. Its origin is the lip of the ring, its own x points into the shaft: 0.8 m of it lie behind, half a metre hangs down."""
    line = np.array([(-805, -127), (-660, -131), (-520, -132), (-410, -129), (-352, -112), (-300, -58), (-268, -22), (-232, -9), (-150, -11), (-70, -12), (-22, -11), (6, -20), (26, -52), (34, -110), (38, -200), (47, -330), (40, -440), (52, -505)], float)
    c = spline(line, 150)
    v = np.linspace(-1, 1, 61)
    T = unit(np.gradient(c, axis=0))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    S_, V_ = np.meshgrid(s, v, indexing="ij")
    Q = np.stack([S_, V_ * 275, 0 * S_], -1).reshape(-1, 3)
    n1, n2 = fbm(Q, 230, 3, 3).reshape(S_.shape), fbm(Q, 70, 4, 3).reshape(S_.shape)
    hang = sm(840, 1000, S_)
    lift = 7 * np.clip(n1, 0, 1) + 3.0 * n2 + 16 * hang * np.sin(V_ * 4.4 + S_ / 190.0) * sm(880, 1250, S_) + 15 * sm(60, 0, S_) * np.clip(0.2 + n1 + 0.7 * V_, 0, 1) + 7 * np.abs(V_) ** 8 * np.clip(0.4 + n1, 0, 1)
    skew = 6 * n1 + (S_ - 700) * 0.012
    P = np.stack([c[:, None, 0] - T[:, None, 1] * lift, V_ * (275 - 14 * hang * np.abs(np.sin(S_ / 210))) + skew, c[:, None, 1] + T[:, None, 0] * lift], -1)
    P[-1, :, 2] += rng(3).normal(0, 3.0, 61)
    # its ends were cut with a knife, and fray
    sheet(m, o, P, 8.0, ("pile", "jute"), rest=np.stack([S_, V_ * 275], -1), dens=1.0, rim="edge")
    r = rng(5)
    for e, sg in ((0, -1), (-1, 1)):
        for _ in range(95):
            j = int(r.integers(0, 61))
            a = P[e, j] + r.normal(0, 1.5, 3)
            d = unit(sg * np.array([T[e, 0], 0, T[e, 1]]) + r.normal(0, 0.45, 3))
            long = r.uniform(8, 34)
            m.tube("thread", np.stack([a, a + d * long * 0.5, a + d * long + r.normal(0, 4, 3) - [0, 0, 3 if e == 0 else 5]]), 0.8, 4, obj=o, dens=0.8)


def paint_carpet(A):
    l, q = A.l, A.on
    s, t = l[:, 0], l[:, 1]
    Q = np.stack([s, t, 0 * s], 1).astype(F)
    n1, n2, n3 = fbm(Q, 260, 1, 4), fbm(Q, 45, 2, 5), fbm(Q, 2.4, 3, 4)
    A.lay(np.ones(A.k), np.array([0.135, 0.105, 0.066], F) * (1 + 0.2 * n3)[:, None], 0.95)
    pile = q("pile")
    red, blue, gold = np.array([0.108, 0.017, 0.015], F), np.array([0.020, 0.026, 0.052], F), np.array([0.190, 0.130, 0.055], F)
    row = 1 + 0.16 * n3 + 0.10 * np.sin(s * TAU / 4.2)
    A.lay(pile * 1.0, red * (1 + 0.12 * n1 + 0.10 * n2)[:, None] * row[:, None], 0.94)
    e = 275 - np.abs(t)
    A.lay(pile * sm(0.8, -0.8, np.abs(e - 34) - 22), blue * row[:, None], 0.94)
    for a, w in ((9.5, 2.6), (59.5, 2.6)):
        A.lay(pile * sm(0.8, -0.8, np.abs(e - a) - w), gold * row[:, None], 0.94)
    u = np.mod(s, 74) - 37                                           # small flowers in the border
    d = np.hypot(u, e - 34)
    A.lay(pile * sm(0.8, -0.8, d - 9 - 4 * np.cos(5 * np.arctan2(e - 34, u))) * 0.9, gold * 0.9 * row[:, None], 0.94)
    A.lay(pile * sm(0.8, -0.8, d - 4.5), red * row[:, None], 0.94)
    a, b = np.mod(s + 60, 240) - 120, t                              # and big ones down the middle
    for sx, sy in ((0, 0), (120, 118), (120, -118), (-120, 118), (-120, -118)):
        x, y = a - sx, b - sy
        R, th = np.hypot(x, y), np.arctan2(y, x)
        A.lay(pile * sm(1, -1, R - 46 - 15 * np.cos(8 * th)) * (np.abs(t) < 205), gold * 0.85 * row[:, None], 0.94)
        A.lay(pile * sm(1, -1, R - 36 - 12 * np.cos(8 * th)) * (np.abs(t) < 205), blue * row[:, None], 0.94)
        A.lay(pile * sm(1, -1, R - 15 - 4 * np.cos(8 * th)) * (np.abs(t) < 205), gold * row[:, None], 0.94)
    A.h += pile * (0.6 * n3 + 0.28 * np.sin(s * TAU / 4.2) * np.sin(t * TAU / 3.4))
    walk = np.exp(-(t / 150) ** 2)                                   # ninety years of Sundays went down its middle
    bare = pile * sm(0.30, 0.62, 0.55 * walk + 0.55 * n1 + 0.40 * n2)
    A.lay(bare * 0.85, np.array([0.150, 0.118, 0.076], F) * (1 + 0.30 * np.sign(np.sin(s * TAU / 4.2) * np.sin(t * TAU / 3.4)) * 0.6 + 0.15 * n3)[:, None], 0.95)
    A.h -= bare * 1.4
    A.lay(pile * np.clip(0.55 + 0.5 * n1 + 0.4 * n2, 0, 1) * 0.55, (0.060, 0.050, 0.039), 0.95)
    j = q("jute", "edge", "thread")
    A.h += j * 0.5 * np.sin(s * TAU / 4.2) * np.sin(t * TAU / 3.4)
    A.lay(j * sm(0.0, 0.5, n2 + n1) * 0.5, (0.050, 0.040, 0.028), 0.95)
    A.lay(sm(0.5, 0.1, A.ao) * 0.5, (0.015, 0.011, 0.009), 0.95)
    grey = A.c.mean(1, keepdims=True)
    A.c[:] = (A.c * 0.72 + grey * 0.28) * 0.66                       # faded, and trodden on for ninety years
    A.r = np.clip(A.r, 0.7, 1)


# ------------------------------------------------------------------ the rope round the tomb
def tomb_sling(m, o="SM_Crypt31_TombSling"):
    """Once round the chest, close under the lid. Both ends meet in the middle of its east end, at (-5420, 3950, 620) here, and hang a krab there. The origin is the shaft's."""
    c, z = V3(-6500, 3950, 0), 632.0
    hx, hy, R = 1063.0, 488.0, 34.0
    pts = [[hx, 62], [hx, hy - R], [hx - R * 0.3, hy - R * 0.3], [hx - R, hy], [350, hy + 1], [-350, hy + 1], [-hx + R, hy], [-hx + R * 0.3, hy - R * 0.3], [-hx, hy - R], [-hx, 0], [-hx, -hy + R], [-hx + R * 0.3, -hy + R * 0.3], [-hx + R, -hy], [-350, -hy - 1], [350, -hy - 1],
           [hx - R, -hy], [hx - R * 0.3, -hy + R * 0.3], [hx, -hy + R], [hx, -62]]
    P = []
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(2, int(math.dist(a, b) / 14))
        P += [np.array(a) + (np.array(b) - a) * t for t in np.linspace(0, 1, k, endpoint=False)]
    P = np.array(P + [np.array(pts[-1], float)])
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
    P = np.stack([np.convolve(np.pad(P[:, i], 4, mode="edge"), k / k.sum(), "valid") for i in range(2)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    sag = -5.0 * np.sin(s / 430.0) - 7.0 * np.exp(-((s - s[-1] / 2) / 700) ** 2)
    X = np.column_stack([P, z + sag]) + c
    books = rope_books(m)
    lay_rope(m, o, books, X, 4)
    end = X[0] + [0, 0, 0]
    for y, sg in ((62.0, 1), (-62.0, -1)):                           # each end: a barrel of turns, then a loop that takes the krab
        a = np.linspace(0, TAU * 4.2, 110)
        w = np.linspace(0, 1, 110)
        B = np.stack([hx + 1 + 11.2 * np.cos(a), y - sg * (2 + 40 * w), z + 11.2 * np.sin(a)], 1) + c
        m.tube("rope", B, RR * 0.96, 10, obj=o, dens=0.7, smooth=70)
        q = np.linspace(0, 1, 40)
        e = spline(np.array([[hx + 2, y + sg * 4, z + 4], [hx + 3, y - sg * 24, z + 5], [hx + 8, y - sg * 46, z + 3], [hx + 16, y - sg * 62, z - 12], [hx + 17, y - sg * 66, z - 26], [hx + 12, y - sg * 58, z - 31], [hx + 8, y - sg * 44, z - 18], [hx + 4, y - sg * 22, z - 5], [hx + 2, y + sg * 6, z - 6]], float), 40)
        m.tube("rope", e + c, RR * 0.96, 10, obj=o, dens=0.7, smooth=70)
        t = spline(np.array([[hx + 3, y + sg * 6, z - 5], [hx + 8, y + sg * 26, z - 12], [hx + 6, y + sg * 40, z - 38], [hx + 9, y + sg * 44, z - 74]], float), 16)      # the tail
        m.tube("rope", t + c, RR * 0.96, 10, obj=o, dens=0.7, smooth=70)
    del end, q
    krab(m, o, rot((0, 0, 1), 78) @ rot((1, 0, 0), 180), c + [hx + 17, 0, z - 32 - 46])


GROUPS = {"Oak": (windlass, paint_oak, 4096, 2048, 160.0, 1500), "Carpet": (carpet, paint_carpet, 2048, 1024, 60.0, 700), "Sling": (tomb_sling, paint_ropes, 2048, 1024, 26.0, 520)}
