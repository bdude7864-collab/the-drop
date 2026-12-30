"""THE DROP - mission 4.1: the cylinders. Bundle_5, six of them lashed together for the rope, and Large, Small, Oxygen, one of each as they lie on the floor. td_supplies41_gear.py runs it. Millimetres;
Unreal's +y is -y here.

The bundle hangs from its origin, the top of its sling; its foot is at z -1250. Those that lie have their origin on the floor under their middle, the valve is at +x. Every cylinder is painted once and set
down as often as it is needed."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Supplies41_"
CLAY = np.array([0.165, 0.135, 0.096], F)
# radius, where its wall ends above, how high the shoulder is, where the valve sits on it, how tall all of it is
SIZE = {"large": (89.0, 505.0, 68.0, 584.0, 660.0), "small": (70.0, 546.0, 52.0, 608.0, 680.0), "oxygen": (50.0, 270.0, 36.0, 313.0, 380.0)}
SEAT = {"large": V3(20000, 0, 0), "small": V3(20600, 0, 0), "oxygen": V3(21100, 0, 0)}
AXIS = {"+y": rot((1, 0, 0), -90), "-y": rot((1, 0, 0), 90), "+x": rot((0, 1, 0), 90), "-x": rot((0, 1, 0), -90)}


def cylinder(m, kind):
    """Upright, on z = 0. The outlet of its valve looks to +y, its wheel to -y."""
    R, wall, up, neck, top = SIZE[kind]
    k = dict(obj="_lib")
    s = SEAT[kind]
    t = np.linspace(0, math.acos(17.5 / R), 14)
    foot = [(0.01, 5), (R * 0.70, 5), (R * 0.90, 11), (R * 0.985, 26), (R, 44)]
    m.lathe(kind, foot + [(R, z) for z in np.linspace(70, wall, 8)] + [(R * math.cos(a), wall + up * math.sin(a)) for a in t[1:]] + [(17.0, neck - 6), (17.0, neck + 1)], 56, at=s, dens=1.0, smooth=40, **k)
    if kind != "oxygen":
        b = R + 3.2
        m.lathe("boot", [(0.01, 0), (b - 9, 0), (b - 1, 5), (b, 12), (b + 0.6, 88), (b - 0.4, 97), (R - 0.4, 98)], 56, at=s, dens=0.8, smooth=40, **k)
    z = neck
    m.lathe("chrome", [(0.01, z - 1), (19, z - 1), (19, z + 8), (17, z + 9.5)], 6, at=s, dens=1.2, smooth=20, **k)
    m.lathe("chrome", [(14.5, z + 8), (15.5, z + 14), (15.5, z + 48), (13, z + 54), (9, z + 56), (9, top - 1), (7, top), (0.01, top)], 24, at=s, dens=1.2, smooth=35, **k)
    c = s + V3(0, 0, z + 31)
    m.lathe("chrome", [(14.0, 8), (14.0, 34), (12.6, 36), (8.2, 36), (8.0, 22), (0.01, 21)], 24, AXIS["+y"], c, dens=1.2, smooth=35, **k)
    m.lathe("chrome", [(12, 8), (12, 20), (6, 22), (5, 32)], 20, AXIS["-y"], c, dens=1.0, smooth=35, **k)
    a = np.linspace(0, TAU, 49)
    prof = [(13, 26), (17, 27.5), (18, 31), (18, 50), (16, 54), (10, 55), (0.01, 53)]
    rows = np.stack([np.stack([(r - (1.6 if 14 < r else 0) * (np.cos(8 * a) > 0.25)) * np.cos(a), (r - (1.6 if 14 < r else 0) * (np.cos(8 * a) > 0.25)) * np.sin(a), 0 * a + zz], 1) for r, zz in prof])
    rows[:, -1] = rows[:, 0]
    w = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))])
    m.grid("knob", rows @ AXIS["-y"].T + c, np.stack([np.broadcast_to(w[:, None], rows.shape[:2]), np.broadcast_to(a[None] * 17, rows.shape[:2])], -1), np.stack([np.broadcast_to(a[None], rows.shape[:2]), np.hypot(rows[..., 0], rows[..., 1]), rows[..., 2]], -1), flip=True, dens=1.2, smooth=40, **k)


def libs(m):
    out = {}
    for kind in SIZE:
        li = G.Mesh()
        cylinder(li, kind)
        li.seat = SEAT[kind]
        m += li
        out[kind] = li
    return out


# ------------------------------------------------------------------ the bundle
FOOT = -1250.0
STAND = FOOT + 30.0
WHERE = [("large", 0.0, 91.0, 40), ("large", 0.0, -91.0, 215), ("small", 131.0, 0.0, 100), ("small", -131.0, 0.0, 285), ("oxygen", 137.0, 120.5, 20), ("oxygen", -137.0, -120.5, 160)]


def hull(circles, more, step=7.0):
    """The way of a band that is pulled tight round some round things: against the clock, closed. Also how far each point is from the nearest of them."""
    f = np.linspace(0, TAU, 1441)
    d = np.stack([np.cos(f), np.sin(f)], 1)
    C, R = np.array([c[:2] for c in circles]), np.array([c[2] for c in circles]) + more
    k = np.argmax(d @ C.T + R[None], axis=1)
    P = C[k] + R[k][:, None] * d
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(0, s[-1], int(s[-1] / step) + 1)
    P = np.stack([np.interp(q, s, P[:, i]) for i in range(2)], 1)
    gap = np.min(np.linalg.norm(P[:, None] - C[None], axis=2) - (R - more)[None], axis=1)
    return P, gap


def ratchet(m, o, at, t, n, seed, tail):
    """The iron that pulls a strap tight, folded shut. t: along the strap, n: away from what it holds."""
    z = np.cross(t, n)
    M = np.stack([t, n, z], 1)
    k = dict(obj=o)
    b = lambda part, c, s, r=0.8, **kw: m.box(part, at + M @ V3(*c), s, r, M=M, **{**dict(dens=1.6), **k, **kw})                        # noqa: E731
    r = lambda part, c, rad, half: m.tube(part, [at + M @ (V3(*c) - V3(0, 0, half)), at + M @ (V3(*c) + V3(0, 0, half))], rad, 14, dens=1.6, **k)      # noqa: E731
    for s in (-1, 1):
        b("iron", (4, 8, s * 21.5), (112, 19, 2.6))
        b("iron", (-22, 19, s * 26.0), (124, 17, 2.4))
        m.lathe("iron", [(0.01, 0), (15, 0), (15, 2.4), (0.01, 2.6)], 18, M @ (np.eye(3) if s > 0 else rot((1, 0, 0), 180)), at + M @ V3(14, 12, s * 27.4), dens=1.5, smooth=30, **k)
    r("iron", (14, 12, 0), 8.0, 30)
    r("iron", (-46, 7, 0), 4.5, 24)
    r("iron", (56, 7, 0), 4.5, 24)
    b("iron", (-6, 23, 0), (26, 3, 46))
    r("grip", (-80, 19, 0), 9.0, 28)
    q = np.linspace(0, 2.6 * TAU, 60)                                # what is wound up on its axle
    P = at + (np.column_stack([14 + (9 + 1.0 * q / TAU) * np.cos(q), 12 + (9 + 1.0 * q / TAU) * np.sin(q), 0 * q])) @ M.T
    strap(m, o, "band%d" % seed, P, z, 34.0, 1.4, 1.2)
    v = np.linspace(0, 1, 26)                                        # its end hangs down, turned a little
    e = at + (np.column_stack([60 - 10 * v, 9 + 9 * np.sin(2.4 * v) + 3 * np.sin(8 * v), 0 * v])) @ M.T + V3(0, 0, -1) * (tail * v ** 1.15)[:, None]
    e[:4] = at + np.column_stack([[22, 36, 48, 56], [15, 13, 11, 10], [0, 0, 0, -3]]) @ M.T
    tw = np.stack([np.cos(0.9 * v + 0.2 * seed), np.sin(0.9 * v + 0.2 * seed), 0 * v], 1)
    side = z[None] * sm(0.30, 0.0, v)[:, None] + (tw[:, :1] * t + tw[:, 1:2] * n) * sm(0.0, 0.30, v)[:, None]
    strap(m, o, "band%d" % seed, spline(e, 40), np.stack([np.interp(np.linspace(0, 1, 40), v, side[:, i]) for i in range(3)], 1), 34.0, 1.4, 1.1)


def bundle(m, L):
    o = N_ + "Bundle_5"
    k = dict(obj=o)
    r = rng(5)
    for kind, x, y, turn in WHERE:
        m.copies(L[kind], rot((0, 0, 1), turn), V3(x, y, STAND), o)
    m.box("ply", (0, 0, FOOT + 16), (404, 366, 26), 3.0, n=(4, 4, 1), dens=1.0, **k)
    tall = [(x, y, SIZE[kind][0]) for kind, x, y, _ in WHERE if kind != "oxygen"]
    everything = [(x, y, SIZE[kind][0]) for kind, x, y, _ in WHERE]
    # the old blanket under the upper strap: it goes into the gaps
    P, gap = hull(tall, 3.4)
    c = P / np.linalg.norm(P, axis=1)[:, None]
    q = np.linspace(0, TAU, len(P))
    dz = 7 * np.sin(2 * q + 1) + 4 * np.sin(5 * q)
    B = np.column_stack([P - c * np.minimum(0.62 * gap, 22)[:, None] + c * (1.2 * np.sin(9 * q))[:, None], STAND + 428 + dz])
    B[-1] = B[0]
    strap(m, o, "blanket", B, (0, 0, 1), 150.0, 5.0, 1.2)
    for i, (x, y) in enumerate(((66, -45), (-66, 45), (66, 45), (-66, -45))):      # and hangs out above and below where it was pushed between them
        d = unit(V3(x, y, 0))
        t = V3(-d[1], d[0], 0)
        u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 12), indexing="ij")
        X = V3(x, y, 0) + d * (58 - 16 * u[..., None] ** 2 + 7 * np.sin(4 * v[..., None] + i) - 6 * v[..., None] ** 2) + t * (u * (33 - 4 * v))[..., None] + V3(0, 0, 1) * (STAND + 350 - (70 + 24 * math.sin(3 * i)) * v)[..., None]
        for sg in (1, -1):
            m.grid("blanket", X + d * 1.6 * sg, np.stack([u * 28, v * 80], -1), np.stack([v * 80, u * 28, 0 * u], -1), flip=sg > 0, dens=1.0, smooth=60, **k)
    # two straps
    for j, (circles, z, out) in enumerate(((everything, 196.0, 1.6), (tall, 430.0, 9.8))):
        P, gap = hull(circles, out)
        Z = STAND + z + 3 * np.sin(np.linspace(0, TAU, len(P)) + j)
        strap(m, o, "band%d" % j, np.column_stack([P, Z]), (0, 0, 1), 35.0, 1.5, 1.2)
        i = int(np.argmax(P @ np.array([0.572, -0.820]))) + 13
        t = unit(np.append(P[i + 1] - P[i - 1], 0))
        ratchet(m, o, np.append(P[i], Z[i]) + V3(t[1], -t[0], 0) * 1.0, t, V3(t[1], -t[0], 0), j, (150.0, 235.0)[j])
    # every valve in grey tape, two planks over them, tied down
    for i, (kind, x, y, turn) in enumerate(WHERE):
        R, wall, up, neck, top = SIZE[kind]
        a, h = np.meshgrid(np.linspace(0, TAU, 37), np.linspace(0, 1, 16), indexing="ij")
        b = np.sin(PI * np.clip(h, 0.012, 0.985)) ** 0.26
        n = fbm(np.stack([40 * np.cos(a), 40 * np.sin(a), 70 * h + 90 * i], -1).reshape(-1, 3), 26, 3, 3).reshape(a.shape)
        rad = b * (16.5 + 21 * np.abs(np.sin(a)) ** 2.2 * sm(1.0, 0.55, h) + 5.5 * n)
        X = np.stack([rad * np.cos(a), rad * np.sin(a), neck - 12 + (top - neck + 14) * h + 0 * a], -1)
        X[-1] = X[0]
        X = X @ rot((0, 0, 1), turn).T + V3(x, y, STAND)
        m.grid("silver", X, np.stack([a * 30, h * 90], -1), np.stack([a, h * 80, 0 * a + i], -1), flip=False, dens=1.3, smooth=60, **k)
    top = STAND + 682
    for s in (-1, 1):
        m.box("plank", (4 * s, 61 * s, top + 11), (414 - 12 * s, 116, 22), 2.5, M=rot((0, 0, 1), 1.2 * s), n=(5, 2, 1), dens=1.3, **k)
    for x in (-72, 72):
        m.box("plank", (x, 0, top + 30), (44, 214, 16), 2.0, M=rot((0, 0, 1), 2.0), n=(1, 3, 1), dens=1.2, **k)
        for y in (-78, -36, 36, 78):
            m.lathe("nail", [(0.01, 0.2), (3.6, 0.0), (3.6, 0.9), (0.01, 1.4)], 10, at=V3(x + r.normal(0, 3), y, top + 38), dens=1.5, **k)
    for y0, sg in ((91, 1), (-91, -1)):                              # a cord from neck to neck over the planks
        q = spline(np.array([[-16, y0 - 14 * sg, STAND + 588], [-30, y0 + 26 * sg, STAND + 615], [-22, y0 + 34 * sg, top], [-18, y0 + 26 * sg, top + 26], [0, y0 - 30 * sg, top + 25.5], [18, y0 + 26 * sg, top + 26], [22, y0 + 34 * sg, top], [30, y0 + 26 * sg, STAND + 615],
                              [16, y0 - 14 * sg, STAND + 588]], float), 60)
        m.tube("cord", q, 3.0, 8, dens=1.2, **k)
    # the sling: under the board, up both sides, one eye above
    bx = 8.0
    side = [(0, FOOT + 1.6), (120, FOOT + 1.6), (180, FOOT + 1.6), (186.5, FOOT + 10), (187, FOOT + 40), (184.5, STAND + 90), (184, STAND + 196 - 40), (188, STAND + 196), (184, STAND + 236), (184, STAND + 360), (194, STAND + 400), (196, STAND + 430), (192, STAND + 470), (184, STAND + 505), (168, STAND + 560),
            (138, top - 6), (118.5, top + 26), (4, -196), (2.4, -160), (3, -120), (24, -86), (27, -44), (16, -12), (0, -2.0)]
    a = np.array(side, float)
    a = np.concatenate([a, a[::-1][1:] * [-1, 1]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    q = np.unique(np.concatenate([np.linspace(0, s[-1], 230), s]))
    yz = np.stack([np.interp(q, s, a[:, i]) for i in range(2)], 1)
    for _ in range(3):
        yz[1:-1] = 0.25 * yz[:-2] + 0.5 * yz[1:-1] + 0.25 * yz[2:]
    strap(m, o, "sling", np.column_stack([np.full(len(yz), bx), yz]), (1, 0, 0), 50.0, 3.4, 1.1)
    m.box("wrap", (bx, 0, -146), (55, 15, 62), 5.0, seg=3, n=(3, 1, 3), dens=1.4, **k)
    # its number, on white tape, in front and behind
    for i, (x, a0) in enumerate(((131.0, 0.0), (-131.0, PI))):
        u, v = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 7), indexing="ij")
        a = a0 + u * 1.10
        X = np.stack([x + 70.7 * np.cos(a), 70.7 * np.sin(a), STAND + 296 + v * 41 + 2.5 * u * (1 - 2 * i)], -1)
        m.grid("white", X, np.stack([u * 77, v * 41], -1), np.stack([u * 77, v * 41, 0 * u + i], -1), flip=False, dens=2.2, smooth=70, **k)


# ------------------------------------------------------------------ those that lie on the floor
def snap(m, o, put):
    """A bolt snap, 96 long: a swivel eye, its body with the bolt, the hook."""
    k = dict(obj=o, dens=1.6)
    q = np.linspace(0.12 * PI, 1.88 * PI, 21)
    m.tube("steel", put(np.stack([-2 - 9.5 * np.cos(q), 0 * q, 0 * q + 9.5 * np.sin(q)], 1)), 2.4, 9, **k)
    m.tube("steel", put([[6, 0, 0], [11, 0, 0], [16, 0, 0]]), [5.5, 6.0, 5.0], 14, **k)
    m.tube("steel", put([[16, 0, 0], [20, 0, 0], [46, 0, 0], [50, 0, 0]]), [4.2, 5.4, 5.4, 4.6], 14, **k)
    m.tube("steel", put([[44, 0, 2.6], [72, 0, 2.6]]), 2.4, 9, **k)                                                                     # the bolt
    m.tube("steel", put([[34, 0, 5], [34, 0, 11.5]]), [2.6, 3.2], 9, **k)
    m.tube("steel", put(spline(np.array([[44, 0, -3], [58, 0, -9], [74, 0, -11.5], [87, 0, -6], [90, 0, 2], [84, 0, 8], [75, 0, 6.5]], float), 30)), np.interp(np.linspace(0, 1, 30), [0, 0.3, 1], [3.6, 3.3, 2.3]), 10, **k)


def lying(m, L, kind, name, roll):
    o = N_ + name
    k = dict(obj=o)
    R, wall, up, neck, top = SIZE[kind]
    M = rot((0, 1, 0), 90)                                           # its axis along +x; what was -x looks up now
    turn = rot((0, 0, 1), roll)
    low = R + (3.6 if kind != "oxygen" else 0)
    base = V3(-top / 2, 0, low)
    set_ = lambda P: (np.asarray(P, float) @ turn.T) @ M.T + base    # noqa: E731
    m.copies(L[kind], M @ turn, base, o)
    cyl = lambda c: np.stack([np.asarray(c, float)[:, 1] * np.cos(np.radians(np.asarray(c, float)[:, 0])), np.asarray(c, float)[:, 1] * np.sin(np.radians(np.asarray(c, float)[:, 0])), np.asarray(c, float)[:, 2]], 1)      # noqa: E731
    if kind == "oxygen":
        a = np.linspace(0, TAU, 49)
        strap(m, o, "rubber", set_(np.stack([(R + 1.8) * np.cos(a), (R + 1.8) * np.sin(a), 0 * a + 96], 1)), M @ turn @ V3(0, 0, 1), 34.0, 2.4, 1.2)
        return
    b1, b2 = 150.0, wall - 86.0
    hose = [(96, 62, neck + 40), (112, R + 6, neck - 22), (128, R + 6.2, wall - 20), (136, R + 6.2, b2), (142, R + 6.2, 300), (143, R + 6.2, b1), (149, R + 6.6, 106), (160, R + 7.0, 96), (170, R + 6.6, 112), (174, R + 6.2, b1), (176, R + 6.2, 300), (177, R + 6.2, b2 - 20), (177, R + 11, b2 + 8), (177, R + 15, b2 + 26)]
    m.tube("hose", set_(spline(cyl(hose), 130)), 5.6, 10, dens=1.1, **k)
    m.tube("steel", set_(cyl([(177, R + 14, b2 + 20), (177, R + 16.5, b2 + 40)])), [6.8, 7.6], 6, dens=1.5, **k)
    # the first stage on the valve's outlet
    c = V3(0, 0, neck + 31)
    fr = AXIS["+y"]
    first = lambda part, prof, n=28, **kw: m.lathe(part, prof, n, M @ turn @ fr, set_(c[None])[0], **{**dict(dens=1.5, smooth=32), **k, **kw})      # noqa: E731
    first("chrome", [(17, 30), (18.5, 32), (18.5, 40), (13, 42), (13, 47)])
    first("chrome", [(13, 46), (19, 47), (20, 50), (20, 66), (17.5, 69), (17.5, 84), (15, 87), (0.01, 88)])
    m.tube("chrome", set_(cyl([(96, 58, neck + 22), (96, 60, neck + 38)])), [8, 8], 6, dens=1.4, **k)
    # what one breathes from: a black pot with a soft lid, a mouthpiece that is tucked in, a wide mouth for the bubbles
    e = V3(-(R + 21), -4, b2 + 74)
    T = turn @ rot((0, 1, 0), -90) @ rot((1, 0, 0), 12)
    at = set_(e[None])[0]
    pot = lambda part, prof, n=40, **kw: m.lathe(part, prof, n, M @ T, at, **{**dict(dens=1.6, smooth=38), **k, **kw})                  # noqa: E731
    pot("plastic", [(0.01, -19), (24, -19), (31, -15), (33.5, -6), (33.5, 5), (31.5, 8.5), (28, 9.5)])
    pot("rubber", [(28, 9.0), (27, 11.5), (17, 14.0), (16, 12.5), (0.01, 13.5)])
    loc = lambda P: np.asarray(P, float) @ (M @ T).T + at            # noqa: E731
    m.box("rubber", loc([[0, -32, -13]])[0], (74, 20, 17), 7.0, M=M @ T, seg=3, dens=1.5, **k)
    m.box("rubber", loc([[0, 6, -25]])[0], (30, 22, 18), 7.0, M=M @ T, seg=3, dens=1.5, **k)
    m.tube("steel", loc([[34, 4, -4], [44, 4, -4]]), [8.5, 8.5], 12, dens=1.4, **k)
    # two bands cut from an inner tube
    a = np.radians(np.linspace(0, 360, 90))
    d = np.degrees(a)
    lift = 1.6 + 11.2 * np.maximum(np.exp(-((d - 139) / 8.5) ** 2), np.exp(-((d - 175.5) / 8.5) ** 2)) + 4 * np.exp(-((d - 157) / 9) ** 2)
    for z, w in ((b1, 40.0), (b2, 44.0)):
        r_ = R + lift + 0.6 * np.sin(3 * a + z)
        strap(m, o, "rubber", set_(np.stack([r_ * np.cos(a), r_ * np.sin(a), z + 3 * np.sin(a * 2 + z)], 1)), M @ turn @ V3(0, 0, 1), w, 2.2, 1.2)
    # a steel band with its screw, a cord in a length of hose from there to the neck, a snap at either end
    r_ = R + 0.9
    strap(m, o, "steel", set_(np.stack([r_ * np.cos(a), r_ * np.sin(a), 0 * a + 232], 1)), M @ turn @ V3(0, 0, 1), 13.0, 1.2, 1.4)
    q = cyl([(226, R + 5.5, 232)])
    m.box("steel", set_(q)[0], (11, 26, 15), 2.5, M=M @ turn @ rot((0, 0, 1), 226), seg=2, dens=1.5, **k)
    line = spline(cyl([(210, R + 3, 236), (209, R + 6, 262), (208, R + 6.5, 330), (207, R + 6.5, wall - 30), (206, R + 5, wall + 10), (205, R * 0.72, wall + up * 0.78), (203, 27, neck - 8), (230, 23.5, neck - 4)]), 70)
    m.tube("cord", set_(line[:9]), 3.2, 8, dens=1.3, **k)
    m.tube("sleeve", set_(line[8:54]), 6.0, 12, dens=1.2, **k)
    m.tube("cord", set_(line[53:]), 3.2, 8, dens=1.3, **k)
    a2 = np.linspace(0, TAU, 25)
    m.tube("cord", set_(np.stack([22.5 * np.cos(a2), 22.5 * np.sin(a2), neck - 5 + 2 * np.sin(a2)], 1)), 3.2, 8, caps=False, dens=1.3, **k)
    for (deg, r0, z0), (deg1, r1, z1) in (((214, R + 7, 244), (222, R + 7, 340)), ((190, 32, neck - 6), (199, R + 9, wall - 6))):
        A_, B_ = set_(cyl([(deg, r0, z0), (deg1, r1, z1)]))
        x = unit(B_ - A_)
        out = unit(set_(cyl([(deg1, r1 + 10, z1)]))[0] - B_)
        yv = unit(np.cross(out, x))
        zv = np.cross(x, yv)
        S_ = np.stack([x, zv, -yv], 1)                               # it lies on its side
        snap(m, o, lambda P, S_=S_, A_=A_: np.asarray(P, float) @ S_.T + A_ + S_[:, 1] * 4.0)


def gas(m):
    L = libs(m)
    bundle(m, L)
    lying(m, L, "large", "Large", 14)
    lying(m, L, "small", "Small", -20)
    lying(m, L, "oxygen", "Oxygen", 196)


def paint(A):
    A.ao = A.rays(36, 60.0, bias=1.2)
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 170, 1, 4), fbm(p, 30, 2, 5), fbm(p, 2.2, 3, 4)
    A.lay(np.ones(A.k), (0.030, 0.030, 0.031), 0.62)
    th, z = l[:, 0], l[:, 2]
    s1, s2, s3 = A.lines(5, 900, (6, 90), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(6, 260, (5, 40), 2.0, 0.5), A.lines(7, 700, (2, 14), 1.0, 0.8)
    PAINT = {"large": (0.175, 0.182, 0.184), "small": (0.520, 0.510, 0.470), "oxygen": (0.550, 0.542, 0.505)}
    for kind, col in PAINT.items():
        R, wall, up, neck, top = SIZE[kind]
        c = q(kind)
        A.lay(c * 1.0, np.array(col, F) * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.52 + 0.06 * n2)
        A.h += c * (0.05 * n3 + 0.10 * n2)
        sh = c * sm(wall + 2.5, wall + 4.0, z + 1.2 * n2)
        if kind == "large":                                          # breathing gas: black and white in quarters
            quarter = np.sin(2 * th + 0.35) > 0
            A.lay(sh, np.where(quarter[:, None], np.array([0.500, 0.490, 0.455], F), np.array([0.018, 0.018, 0.019], F)) * (1 + 0.05 * n2)[:, None], 0.55)
        if kind == "oxygen":
            im = np.zeros((560, 2000), F)
            words(im, 10, "OXYGEN", 100, 44, 42, FIRA % "Bold", "ms", gap=1.6)
            k = np.where(c & (np.abs(z - 190) < 26))[0]
            w = np.zeros(A.k, F)
            for a0 in (0.0, PI):
                u = (np.mod(th[k] - a0 + PI, TAU) - PI) * R
                w[k] = np.maximum(w[k], read(im, 10, u + 100, 28 - (z[k] - 190)))
            A.lay(w * 0.95, (0.018, 0.018, 0.020), 0.55)
        # chips down to primer and steel, most where cylinders knock together
        knock = 0.40 * np.exp(-((z - wall) / 22) ** 2) + 0.34 * np.exp(-((z - 106) / 14) ** 2) + 0.12 * np.exp(-((z - 0.55 * wall) / 30) ** 2)
        field = fbm(p, 8.5, 11, 5) + 0.55 * n1 + 0.22 * n2 + knock * (0.55 + n1)
        chip = c * sm(0.47, 0.52, field)
        A.lay(chip, np.array([0.105, 0.052, 0.036], F) * (1 + 0.2 * n3)[:, None], 0.78)
        core = c * sm(0.55, 0.60, field)
        A.lay(core, np.array([0.210, 0.202, 0.190], F) * (1 + 0.15 * n3)[:, None], 0.50, 0.7)
        A.lay(core * sm(0.0, 0.3, n2 + 0.5 * n3) * 0.8, (0.110, 0.048, 0.022), 0.85, 0.05)
        A.h -= chip * 0.16 + core * 0.10
        A.lay(c * s1 * 0.55, np.clip(np.array(col, F) * (0.55 if kind != "large" else 1.7), 0, 1), 0.62)
        A.lay(c * s2 * np.clip(0.4 + n1, 0, 1) * 0.65, (0.095, 0.060, 0.042), 0.75)
        A.h -= c * (0.04 * s1 + 0.09 * s2)
        run = c * sm(0.16, 0.36, fbm(np.stack([th * R, z * 0.10, 0 * z + R], 1).astype(F), 11, 13, 3) + 0.2 * n2) * sm(0.45 * wall, wall + up, z)
        A.lay(run * 0.38, (0.150, 0.082, 0.045), 0.75)                                                                                  # rust that has run from the neck
        A.lay(c * sm(neck - 26, neck - 8, z + 6 * n2) * 0.75, (0.120, 0.058, 0.030), 0.85)
    # chrome gone dull, green where it was wet; rubber
    ch = q("chrome")
    A.lay(ch * 1.0, np.array([0.360, 0.352, 0.335], F) * (1 + 0.08 * n2)[:, None], 0.36 + 0.08 * n2, 0.92)
    A.lay(ch * sm(0.02, 0.4, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.7, (0.200, 0.150, 0.080), 0.62, 0.5)
    A.lay(ch * sm(0.22, 0.5, fbm(p, 9, 15, 4)) * 0.45, (0.120, 0.165, 0.130), 0.85, 0.1)
    rb = q("boot", "rubber", "knob", "hose", "sleeve")
    A.lay(rb * 1.0, np.array([0.024, 0.024, 0.025], F) * (1 + 0.12 * n2 + 0.08 * n3)[:, None], 0.74 + 0.04 * n2)
    A.lay(rb * sm(-0.05, 0.4, n1 + 0.5 * n2) * 0.45, (0.062, 0.060, 0.056), 0.86)                                                       # a bloom on old rubber
    A.lay(q("boot") * np.clip(s2 + 0.7 * s3, 0, 1) * 0.6, (0.110, 0.106, 0.098), 0.9)
    A.h += q("boot") * 0.35 * (np.abs(np.mod(z, 13) - 6.5) < 1.6) * (z > 14) * (z < 88)
    A.h += q("hose") * 0.10 * np.sin(l[:, 0] * TAU / 1.6 + 2 * l[:, 1]) + q("rubber") * 0.06 * np.sin(l[:, 1] * TAU / 1.4)
    A.lay(q("plastic") * 1.0, np.array([0.028, 0.028, 0.030], F) * (1 + 0.1 * n2)[:, None], 0.58 + 0.05 * n2)
    A.lay(q("plastic") * np.maximum(s3, s1) * 0.6, (0.095, 0.094, 0.090), 0.7)
    st = q("steel")
    A.lay(st * 1.0, np.array([0.340, 0.336, 0.325], F) * (1 + 0.08 * n2)[:, None], 0.40 + 0.08 * n2, 0.92)
    A.lay(st * sm(0.08, 0.45, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.6, (0.160, 0.120, 0.075), 0.7, 0.3)
    # the bundle's own: ply, planks, blanket, straps, tape
    wd = q("ply", "plank")
    g = fbm(np.stack([l[:, 0] * 0.045, l[:, 1], l[:, 2]], 1).astype(F), 5.5, 21, 4)
    A.lay(wd * 1.0, np.array([0.235, 0.178, 0.112], F) * (1 + 0.24 * g + 0.10 * n1)[:, None], 0.86)
    A.lay(wd * sm(0.0, 0.5, n1 + 0.5 * n2) * 0.5, (0.135, 0.118, 0.092), 0.88)
    A.lay(q("plank") * sm(0.05, 0.5, n2 + 0.3 * s1) * 0.35, (0.300, 0.285, 0.250), 0.8)
    A.h += wd * (0.6 * g + 0.06 * n3) - wd * 0.3 * s2
    A.lay(q("nail") * 1.0, (0.095, 0.045, 0.024), 0.85, 0.2)
    bl = q("blanket")
    v = l[:, 1]
    A.lay(bl * 1.0, np.array([0.140, 0.136, 0.126], F) * (1 + 0.14 * n2 + 0.22 * n3)[:, None], 0.96)
    A.lay(bl * (np.abs(np.abs(v) - 58) < 5) * 0.85, np.array([0.180, 0.040, 0.032], F) * (1 + 0.2 * n3)[:, None], 0.96)
    A.h += bl * (0.55 * n3 + 0.45 * fbm(p, 1.1, 23, 2) + 0.8 * fbm(p, 14, 24, 3))
    for j, col in enumerate(((0.330, 0.105, 0.018), (0.048, 0.082, 0.128))):
        b = q("band%d" % j)
        A.lay(b * 1.0, np.array(col, F) * (1 + 0.10 * n2 + 0.06 * n3)[:, None], 0.86)
        A.lay(b * (np.abs(np.abs(v) - 11.5) < 1.0) * 0.8, (0.020, 0.020, 0.022), 0.86)
        A.lay(b * sm(13, 17.5, np.abs(v)) * np.clip(0.4 + n2, 0, 1) * 0.5, np.array(col, F) * 0.5 + 0.12, 0.92)
        A.h += b * 0.14 * np.sin(l[:, 0] * TAU / 1.9)
    ir = q("iron")
    A.lay(ir * 1.0, np.array([0.290, 0.270, 0.200], F) * (1 + 0.10 * n2)[:, None], 0.48, 0.75)                                          # yellow zinc
    A.lay(ir * sm(0.0, 0.35, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.8, (0.110, 0.050, 0.024), 0.86, 0.05)
    A.lay(ir * s3 * 0.6, (0.36, 0.355, 0.34), 0.4, 0.9)
    A.lay(q("grip") * 1.0, (0.030, 0.030, 0.032), 0.7)
    tp = q("silver")
    turn_ = np.mod(l[:, 1] + 7 * np.sin(l[:, 0] + l[:, 2]) + 5 * l[:, 0] / PI, 26) / 26
    A.lay(tp * 1.0, np.array([0.270, 0.272, 0.276], F) * (1 + 0.06 * n2 - 0.30 * (turn_ < 0.07))[:, None], 0.40 + 0.08 * n2, 0.2)
    A.h += tp * (0.5 * sm(0.0, 0.05, turn_) + 0.9 * np.exp(-(fbm(p, 16, 25, 3) / 0.05) ** 2) + 0.10 * np.sin(l[:, 1] * TAU / 1.3))
    A.lay(tp * sm(0.05, 0.4, n2 + 0.4 * n3) * 0.4, (0.110, 0.100, 0.085), 0.7, 0.0)
    cd = q("cord")
    ply = np.sin(l[:, 1] * 5 + l[:, 0] * TAU / 7.0) * np.sin(l[:, 1] * 5 - l[:, 0] * TAU / 7.0)
    A.lay(cd * 1.0, np.array([0.300, 0.290, 0.245], F) * (1 + 0.2 * ply + 0.1 * n2)[:, None], 0.9)
    A.h += cd * 0.35 * ply
    sl = q("sling")
    A.lay(sl * 1.0, np.array([0.105, 0.110, 0.072], F) * (1 + 0.10 * n2 + 0.08 * n3)[:, None], 0.88)
    A.h += sl * 0.24 * np.sin(l[:, 0] * TAU / 2.6)
    A.lay(sl * (np.abs(np.abs(v) - 19) < 0.9) * (np.mod(l[:, 0], 8) < 5) * 0.8, (0.300, 0.290, 0.240), 0.9)
    A.lay(sl * sm(20, 25, np.abs(v)) * np.clip(0.4 + n2 + 0.5 * n3, 0, 1) * 0.5, (0.215, 0.210, 0.175), 0.92)
    A.lay(q("wrap") * 1.0, np.array([0.022, 0.022, 0.023], F) * (1 + 0.1 * n2)[:, None], 0.6)
    A.h += q("wrap") * 0.35 * sm(0.0, 0.06, np.mod(l[:, 2] + 0.08 * l[:, 0], 17) / 17)
    # the white tape with the five
    w_ = q("white")
    A.lay(w_ * 1.0, np.array([0.560, 0.548, 0.500], F) * (1 + 0.03 * n2)[:, None], 0.74)
    A.h += w_ * (0.10 * np.sin(l[:, 0] * TAU / 0.9) * np.sin(v * TAU / 0.9) + 0.5 * (np.abs(v) < 0.6))
    im = np.zeros((900, 1600), F)
    pencil(im, 10, "5", 56, 72, 58, 5, 7.0, 0.95, fours=0.0)
    k = np.where(w_)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, l[k, 0] + 80, 43 - v[k])
    A.lay(w * 0.93, (0.014, 0.014, 0.017), 0.55)
    A.lay(w_ * sm(66, 77, np.abs(l[:, 0]) + 5 * n2) * 0.6, (0.200, 0.180, 0.145), 0.85)
    # dirt of the last journey on all of it
    dirty = 1 - q("white") * 0.55
    A.lay(dirty * sm(0.72, 0.28, A.ao + 0.1 * n2) * 0.70, (0.042, 0.034, 0.025), 0.9, 0.0)
    A.lay(dirty * sm(0.12, 0.5, n1 + 0.55 * n2 + 0.25 * n3) * 0.38, CLAY * (0.95 + 0.2 * n3)[:, None], 0.9, 0.0)
    A.lay(q("boot") * sm(70, 5, z + 40 * n1 + 20 * n2) * 0.75, CLAY * (1 + 0.25 * n3)[:, None], 0.92)
    A.r = np.clip(A.r, 0.34, 1)


GROUPS = {"Gas": (gas, paint, 4096, 2048, 60.0, 900)}
