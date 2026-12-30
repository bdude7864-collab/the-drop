"""THE DROP - Mr Okafor's shop: floor, walls, ceiling, cellar, stairs, hatch and the timber front. All of it in the shop's own frame (metres; X into the shop
from the inner face of the front wall, Y to the left as one comes in, Z up from the shop's floor), so these meshes stand at the frame's origin."""
import math
import random

from mathutils import Vector

from td_shop_lib import S, T, TAU, Lining, fbm, n3, rotx, roty, rotz

LEN, SIDE, HIGH = 8.0, 2.6, 2.65
DOOR = (-1.725, -0.775, 2.05)                     # the opening: from y, to y, height
WINDOW = (-0.40, 2.40, 0.55, 2.10)
HATCH = (5.95, 6.75, 0.50, 1.30)
CELLAR = (3.60, 8.00, -1.90, 2.40, -2.45)         # x0, x1, y0, y1, floor
TILT = 7.0                                        # degrees the whole of it stands front down in the game
WATER, WATER_CELLAR = (0.60, 0.60 / 4.3), (-2.45 + 0.45 + 3.6 * 0.45 / 3.7, 0.45 / 3.7)        # surface: height at x = 0, and how much it falls per metre


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def water(x, cellar=False):
    h, k = WATER_CELLAR if cellar else WATER
    return h - k * x


# ------------------------------------------------------------------ the room
SPLITS = [((0.55, SIDE, 2.62), (1.25, SIDE, 1.0)), ((4.9, SIDE, 2.62), (4.35, SIDE, 1.4)), ((7.1, -SIDE, 2.6), (6.6, -SIDE, 1.1)), ((4.75, -SIDE, 2.6), (5.2, -SIDE, 1.6)), ((LEN, 1.9, 2.6), (LEN, 1.3, 0.9)), ((LEN, -0.5, 2.6), (LEN, -0.1, 1.3)), ((0.0, -0.62, 2.62), (0.0, -0.55, 1.4))]


def wall_wear(p):
    """What is wrong with the shop's walls at a place."""
    x, y, z = p
    corner = min(abs(x), abs(LEN - x)) if abs(y) > SIDE - 0.01 else SIDE - abs(y)
    n = fbm(p, 1.1, 3.0)
    up = z - water(x)
    d = {"open": 0.50 + 0.50 * ss(0.0, 0.40, min(corner, z + 0.05, HIGH - z + 0.02)),
         "dirt": 0.12 + 0.55 * math.exp(-z / 0.16) + 0.40 * math.exp(-corner / 0.12) + 0.45 * math.exp(-(HIGH - z) / 0.30) + 0.30 * max(0.0, n) + 0.35 * math.exp(-((z - 1.05) / 0.30) ** 2) * max(0.0, fbm(p, 1.9, 9.0)),
         "damp": ss(0.34, -0.05, up + 0.10 * n) * (1.0 if x < 5.2 else 0.0)}
    k = 0.40 * ss(0.16, 0.0, up) * (x < 4.6) + 0.30 * ss(0.10, 0.55, fbm(p, 0.75, 21.0))
    for a, b in SPLITS:                                                       # along the cracks it has come away
        if abs((p - Vector(a)).length + (p - Vector(b)).length - (Vector(b) - Vector(a)).length) < 0.16:
            k += 0.36
    d["torn"] = max(0.0, min(1.0, 0.02 + k * (0.55 + 0.9 * max(0.0, fbm(p, 1.9, 23.0) + 0.25))))
    if y < -SIDE + 0.01 and 2.36 < x < 3.44 and 0.98 < z < 2.02:
        d["fresh"] = 1.0
    if x > LEN - 0.01 and 0.27 < y < 1.54 and z < 0.90:                       # the freezer stood here for eleven years
        d["fresh"], d["dirt"] = 0.9, 0.05
    if x > LEN - 0.01 and 0.20 < y < 1.60 and 0.90 < z < 1.02:
        d["dirt"] = 0.85
    return d


DADO, THICK = 1.16, 0.12


def floor():
    L, y0 = Lining("SM_Shop_Floor"), -SIDE

    def under(p):
        x, y, _ = p
        soak = ss(4.6, 3.4, x)
        return {"off": 0.0025 * fbm(p, 1.7, 5.0) + 0.0065 * soak * max(0.0, fbm(p, 2.6, 8.0)), "open": 0.60 + 0.40 * ss(0, 0.25, min(x, LEN - x, SIDE - abs(y)))}
    n = L.add((0, y0, 0), (LEN, 0, 0), (0, 2 * SIDE, 0), "ML_Floor", under, 0.10, [(HATCH[0], HATCH[1], HATCH[2] - y0, HATCH[3] - y0)], uv=lambda p: (p.x / LEN, (p.y - y0) / (2 * SIDE)))
    L.slab(n, 0.032)
    return L.done()


def wall(which):
    """One wall of the shop, green gloss below, cream above: L the left one, R, B the back, F the front with its door and window."""
    def f():
        L, y0 = Lining("SM_Shop_Wall_" + which), -SIDE
        o, e, uv = {"L": ((0, SIDE), (LEN, 0, 0), lambda p: (p.x, p.z)), "R": ((LEN, -SIDE), (-LEN, 0, 0), lambda p: (-p.x + 0.7, p.z)), "B": ((LEN, SIDE), (0, -2 * SIDE, 0), lambda p: (-p.y + 0.3, p.z)), "F": ((0, y0), (0, 2 * SIDE, 0), lambda p: (p.y + 1.1, p.z))}[which]
        for z0, z1, m in ((0.0, DADO, "ML_WallGreen"), (DADO, HIGH, "ML_WallCream")):
            h = z1 - z0
            hs = [(DOOR[0] - y0, DOOR[1] - y0, max(0, -z0), max(0, min(h, DOOR[2] - z0))), (WINDOW[0] - y0, WINDOW[1] - y0, max(0, WINDOW[2] - z0), max(0, min(h, WINDOW[3] - z0)))] if which == "F" else ()
            n = L.add((*o, z0), e, (0, 0, h), m, wall_wear, 0.10, hs, uv=uv)
        L.slab(n, THICK if which != "F" else 0.006)
        return L.done()
    return f


LEAKS = ((1.25, 1.55, 0.95), (6.90, -1.75, 0.70), (4.70, 0.90, 0.35))


def ceiling():
    """Fifty-two narrow boards under the joists, painted once and smoked ever since; by the leak some have sprung and one hangs down."""
    s = S("SM_Shop_Ceiling")
    s.gbox((LEN / 2, 0, HIGH + 0.075), (LEN, 2 * SIDE, 0.004), "MS_Dark", (1, 1, 1), 0.0)
    x = 0.2
    while x < LEN:
        s.box((x, 0, HIGH + 0.045), (0.050, 2 * SIDE, 0.055), "MS_Joist", 0.0, grain=1, edge=False)
        x += 0.40
    w = 2 * SIDE / 52

    def leak(x, y):
        return max(ss(r, 0.0, math.hypot(x - a, y - b) + 0.35 * r * n3((x, y, 0), 2.2)) for a, b, r in LEAKS)
    for i in range(52):
        y = -SIDE + w * (i + 0.5)
        cuts = [0.0] + sorted({round(0.2 + 0.4 * ((i * 7 + 3) % 9 + 1), 2), round(0.2 + 0.4 * ((i * 5 + 2) % 7 + 11), 2)}) + [LEN]
        for a, b in zip(cuts, cuts[1:]):
            L, c = b - a - 0.002, (a + b) / 2
            if i == 41 and a == 0.0:
                continue                                                      # this length lies on the floor
            hang = i == 40 and a == 0.0

            def bend(p, u, y=y, c=c, L=L, hang=hang, i=i):
                k = leak(c + p.x, y)
                z = -0.010 * k * (0.6 + 0.4 * math.sin((c + p.x) * 9 + i)) + 0.0010 * n3((c + p.x, y, i), 1.3) + 0.0022 * k * u[1]
                if hang:                                                      # nailed at its far end only
                    t = max(0.0, 0.62 - (p.x / L + 0.5)) / 0.62
                    z -= 0.62 * L * t ** 1.7 * 0.75
                return Vector((p.x, p.y, p.z + z))
            s.gbox((c, y, HIGH + 0.008), (L, w - 0.0022, 0.016), "MS_PaintCeiling", (max(2, int(L / (0.12 if hang else 0.42))), 1, 1), 0.0028, None, bend, grain=0, skip=("+z",))
    s.rot = lambda p, n: 0.98 * leak(p.x, p.y) + 0.34 * math.exp(-((p.y + 0.2) / 0.16) ** 2 - ((p.x - 2.6) / 0.8) ** 4) + 0.10 * max(0.0, n3(p, 1.0, 3.0))
    return s.done(ao=6, ao_dist=0.10, ground=False)


def trim():
    """Skirting, dado rail, cornice, the frames of door and window seen from inside, the display bed, the conduit, cracks."""
    s = S("SM_Shop_Trim")
    W, G = "MS_PaintCream", "MS_PaintGreen"
    e = SIDE - 0.011

    def run(a, b, z, h, d, m, bev=0.004):                                    # a moulding along a wall, from one corner of the floor plan to the other
        a, b = Vector(a), Vector(b)
        v = (b - a)
        n = max(1, int(v.length / 1.3))
        for i in range(n):
            p, q = a + v * i / n, a + v * (i + 1) / n
            c = (p + q) / 2
            size = (abs(v.x) / n + 0.001 if abs(v.x) > 0.01 else d, abs(v.y) / n + 0.001 if abs(v.y) > 0.01 else d, h)
            s.box((c.x, c.y, z + h / 2 + 0.0015 * n3((c.x, c.y, z), 3)), size, m, bev, grain=0 if abs(v.x) > 0.01 else 1)
    door0, door1 = DOOR[0] - 0.075, DOOR[1] + 0.075
    for z, h, d, m in ((0.0, 0.145, 0.022, G), (0.145, 0.018, 0.014, G), (1.135, 0.050, 0.024, G)):
        run((0, e + 0.011 - d / 2, 0), (LEN, e + 0.011 - d / 2, 0), z, h, d, m)
        run((LEN, -e - 0.011 + d / 2, 0), (0, -e - 0.011 + d / 2, 0), z, h, d, m)
        for a, b in ((-SIDE, -1.80), (-0.90, SIDE)):
            run((LEN - d / 2, a, 0), (LEN - d / 2, b, 0), z, h, d, m)
        run((d / 2, -SIDE, 0), (d / 2, door0, 0), z, h, d, m)
        run((d / 2, door1, 0), (d / 2, WINDOW[0] - 0.07 if z > 1 else SIDE, 0), z, h, d, m)
        if z > 1:
            run((d / 2, WINDOW[1] + 0.07, 0), (d / 2, SIDE, 0), z, h, d, m)
    for z, h, d in ((HIGH - 0.075, 0.075, 0.030), (HIGH - 0.030, 0.030, 0.070)):
        run((0, SIDE - d / 2, 0), (LEN, SIDE - d / 2, 0), z, h, d, W)
        run((LEN, -SIDE + d / 2, 0), (0, -SIDE + d / 2, 0), z, h, d, W)
        run((LEN - d / 2, -SIDE, 0), (LEN - d / 2, SIDE, 0), z, h, d, W)
        run((d / 2, -SIDE, 0), (d / 2, SIDE, 0), z, h, d, W)
    # architraves
    for y in (DOOR[0] - 0.038, DOOR[1] + 0.038):
        s.box((0.013, y, 1.045), (0.026, 0.075, 2.09), G, 0.005, 2, grain=2)
    s.box((0.0145, (DOOR[0] + DOOR[1]) / 2, 2.092), (0.029, DOOR[1] - DOOR[0] + 0.166, 0.079), G, 0.005, 2, grain=1)
    for y in (WINDOW[0] - 0.035, WINDOW[1] + 0.035):
        s.box((0.012, y, 1.33), (0.024, 0.070, 1.62), G, 0.005, 2, grain=2)
    s.box((0.0135, 1.0, WINDOW[3] + 0.037), (0.027, 2.952, 0.074), G, 0.005, 2, grain=1)
    # the window's bed: boards on a boxed front, its lip broken towards the room
    for i in range(4):
        s.box((0.075 + 0.132 * i, 1.0, 0.478 - 0.004 * i + 0.002 * (i % 2)), (0.128, 2.86, 0.022), "MS_PaintWhite", 0.003, grain=1)
    for i in range(5):
        s.box((0.530, -0.145 + 0.572 * i, 0.235), (0.018, 0.566, 0.470), G, 0.003, grain=2)
    s.box((0.535, 1.0, 0.500), (0.030, 2.88, 0.060), G, 0.006, 2, grain=1)
    for y in (-0.425, 2.425):
        s.box((0.265, y, 0.235), (0.530, 0.018, 0.470), G, 0.003, grain=2)
    # conduit and its boxes, over the ceiling to the two lights
    s.tube([(0.6, -2.585, 2.60), (2.6, -2.585, 2.60), (2.6, -2.585, 2.632), (2.6, -0.2, 2.632)], 0.010, "MS_PlasticWhite", 8)
    s.tube([(2.6, -0.2, 2.632), (5.75, -0.2, 2.632), (5.75, 0.25, 2.632)], 0.010, "MS_PlasticWhite", 8)
    s.tube([(0.6, -2.585, 2.60), (0.16, -2.585, 2.60), (0.16, -2.585, 1.36)], 0.010, "MS_PlasticWhite", 8)
    s.box((0.16, -2.578, 1.31), (0.086, 0.040, 0.086), "MS_PlasticWhite", 0.004, 2)
    s.box((0.16, -2.555, 1.31), (0.018, 0.012, 0.030), "MS_PlasticWhite", 0.003, 2, mat=T(0.16, -2.555, 1.31) @ rotx(12) @ T(-0.16, 2.555, -1.31))
    s.rot = lambda p, n: max(0.0, 0.75 * ss(0.10, -0.12, p.z - water(p.x) + 0.10 * n3(p, 5))) * (p.x < 4.7)
    return s.done(ao=10, ao_dist=0.12, ground=False)


def cracks():
    """Where the fall went through plaster and boards: thin black strips, a hair in front of the wall."""
    s = S("SM_Shop_Cracks")
    rng = random.Random(8)

    def crack(o, u, v, n, a, length, w0, forks=2):
        """o a place on the wall, u and v its two directions, n towards the room, a the way it runs (radians)."""
        o, u, v, n = Vector(o), Vector(u), Vector(v), Vector(n)
        x = y = 0.0
        pts, steps = [], max(6, int(length / 0.045))
        for i in range(steps + 1):
            t = i / steps
            pts.append((x, y, w0 * (1 - t) ** 0.7 * rng.uniform(0.45, 1.25) + 0.0004))
            b = a + rng.uniform(-0.95, 0.95)
            x, y = x + length / steps * math.cos(b), y + length / steps * math.sin(b)
            if forks and 0.2 < t < 0.75 and rng.random() < 2.2 / steps:
                crack(o + u * x + v * y, u, v, n, a + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0), length * rng.uniform(0.25, 0.5), w0 * 0.6, 0)
        fine = []                                                             # nothing tears in straight lines: every stretch in four, each off its line, its two lips on their own
        for (xa, ya, wa), (xb, yb, wb) in zip(pts, pts[1:]):
            for j in range(4):
                t, d = j / 4, rng.gauss(0.0, 0.085) if j else 0.0
                fine.append((xa + (xb - xa) * t - (yb - ya) * d, ya + (yb - ya) * t + (xb - xa) * d, *((wa + (wb - wa) * t) * rng.uniform(0.15, 1.25) for _ in (0, 1))))
        fine.append((*pts[-1], pts[-1][2]))
        si, rows = s.slot("MS_Dark"), []
        for x, y, w1, w2 in fine:
            c = o + u * x + v * y + n * 0.0012
            q = Vector((-math.sin(a), math.cos(a)))
            rows.append([s.bm.verts.new(c + (u * q.x + v * q.y) * k) for k in (-w1, w2)])
        for r, q in zip(rows, rows[1:]):
            f = s.bm.faces.new((r[0], q[0], q[1], r[1]))
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()
            f.material_index = si
            for l in f.loops:
                l[s.col] = (1, 0, 0.5, 1)
                l[s.uv].uv = (l.vert.co.x, l.vert.co.z)
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    crack((0.55, SIDE, 2.62), X, Z, (0, -1, 0), -1.1, 2.0, 0.005)
    crack((4.9, SIDE, 2.62), X, Z, (0, -1, 0), -2.0, 1.4, 0.004)
    crack((7.1, -SIDE, 2.6), X, Z, (0, 1, 0), -1.9, 1.7, 0.005)
    crack((4.75, -SIDE, 2.6), X, Z, (0, 1, 0), -1.2, 1.2, 0.0035)
    crack((LEN, 1.9, 2.6), Y, Z, (-1, 0, 0), -1.9, 2.0, 0.006)
    crack((LEN, -0.5, 2.6), Y, Z, (-1, 0, 0), -1.3, 1.5, 0.004)
    crack((0.0, -0.62, 2.62), Y, Z, (1, 0, 0), -1.45, 1.3, 0.005)
    crack((5.15, 2.50, 0.003), X, Y, (0, 0, 1), -1.75, 3.1, 0.0055, 3)           # across the floor, where the beam under it gave
    crack((7.35, -2.45, 0.003), X, Y, (0, 0, 1), 2.0, 2.0, 0.0035)
    x0, x1, y0, y1, zf = CELLAR
    crack((5.2, y1, -0.3), X, Z, (0, -1, 0), -1.1, 1.9, 0.006)
    crack((4.4, 1.9, zf + 0.012), X, Y, (0, 0, 1), -0.35, 3.4, 0.008, 3)
    crack((x1, 1.2, -0.3), Y, Z, (-1, 0, 0), -1.8, 1.9, 0.007)
    crack((5.0, y0, -0.35), X, Z, (0, 1, 0), -1.4, 1.7, 0.005)
    return s.done(ao=0)


# ------------------------------------------------------------------ the cellar
def cellar_wear(p):
    x, y, z = p
    x0, x1, y0, y1, zf = CELLAR
    top = -0.05
    side = min(x - x0, x1 - x) if min(abs(y - y0), abs(y - y1)) < 0.01 else min(y - y0, y1 - y)
    n = fbm(p, 1.0, 41.0)
    up = z - water(x, True)
    return {"open": 0.42 + 0.58 * ss(0, 0.45, min(side, z - zf + 0.03, top - z)), "dirt": 0.16 + 0.60 * math.exp(-(z - zf) / 0.22) + 0.35 * math.exp(-side / 0.14) + 0.30 * max(0.0, n) + 0.30 * math.exp(-(top - z) / 0.25),
            "damp": ss(1.25, 0.10, up + 0.22 * n) * 0.92, "torn": 0.10 + 0.10 * n + 0.16 * ss(0.9, 0.0, up), "off": 0.012 * fbm(p, 0.8, 47.0) + 0.004 * fbm(p, 4.0, 51.0)}


def cellar(which):
    """The cellar in bodies of its own: Floor, its four walls L R B F, and Top, the underside of the shop's boards."""
    def f():
        L = Lining("SM_Shop_Cellar_" + which)
        x0, x1, y0, y1, zf = CELLAR
        top, h = -0.05, -0.05 - zf

        def ground(p):
            x, y, z = p
            side = min(x - x0, x1 - x, y - y0, y1 - y)
            n = fbm(p, 0.9, 61.0)
            return {"open": 0.45 + 0.55 * ss(0, 0.4, side), "dirt": 0.30 + 0.45 * max(0.0, n) + 0.5 * math.exp(-side / 0.12), "damp": ss(8.1, 7.0, x + 0.4 * n) * 0.9, "torn": 0.0, "off": 0.010 * n}

        def boards(p):
            return {"dirt": 0.35 + 0.35 * max(0.0, fbm(p, 1.2, 71.0)), "damp": 0.9 * ss(5.0, 4.0, p[0] + 0.5 * fbm(p, 1.0, 73.0)), "open": 0.55}
        W = "ML_Whitewash"
        n = {"Floor": lambda: L.add((x0, y0, zf), (x1 - x0, 0, 0), (0, y1 - y0, 0), "ML_CellarFloor", ground, 0.14, uv=lambda p: (p.x, p.y)),
             "L": lambda: L.add((x0, y1, zf), (x1 - x0, 0, 0), (0, 0, h), W, cellar_wear, 0.12, uv=lambda p: (p.x, p.z)),
             "R": lambda: L.add((x1, y0, zf), (x0 - x1, 0, 0), (0, 0, h), W, cellar_wear, 0.12, uv=lambda p: (-p.x + 0.9, p.z)),
             "B": lambda: L.add((x1, y1, zf), (0, y0 - y1, 0), (0, 0, h), W, cellar_wear, 0.12, uv=lambda p: (-p.y + 1.6, p.z)),
             "F": lambda: L.add((x0, y0, zf), (0, y1 - y0, 0), (0, 0, h), W, cellar_wear, 0.12, uv=lambda p: (p.y + 2.2, p.z)),
             "Top": lambda: L.add((x0, y0, top), (0, y1 - y0, 0), (x1 - x0, 0, 0), "ML_BoardsUnder", boards, 0.20, [(HATCH[2] - y0, HATCH[3] - y0, HATCH[0] - x0, HATCH[1] - x0)], uv=lambda p: (p.y, p.x))}[which]()
        L.slab(n, 0.014 if which == "Top" else THICK)
        return L.done()
    return f


def joists():
    s = S("SM_Shop_Joists")
    x0, x1, y0, y1, zf = CELLAR
    hx0, hx1, hy0, hy1 = HATCH
    m = "MS_Joist"
    x = x0 + 0.22
    while x < x1 - 0.05:
        q = 0.004 * n3((x, 0, 0), 5)
        if hx0 - 0.03 < x < hx1 + 0.03:
            for a, b in ((y0 - 0.02, hy0 - 0.05), (hy1 + 0.05, y1 + 0.02)):
                s.box((x + q, (a + b) / 2, -0.150), (0.050, b - a, 0.200), m, 0.005, grain=1)
        else:
            s.box((x + q, (y0 + y1) / 2, -0.150), (0.050, y1 - y0 + 0.04, 0.200), m, 0.005, grain=1)
        x += 0.40
    for y in (hy0 - 0.028, hy1 + 0.028):                                      # trimmers round the hatch
        s.box(((hx0 + hx1) / 2, y, -0.150), (hx1 - hx0 + 0.24, 0.054, 0.200), m, 0.005, grain=0)
    # a lead pipe, a gas pipe, a cable that hangs, and cobwebbed hooks
    s.tube([(x0, 1.95, -0.32), (4.6, 1.95, -0.315), (6.3, 1.96, -0.31), (7.7, 1.95, -0.30), (7.86, 1.95, -0.34), (7.88, 1.95, -0.60), (7.88, 1.95, -2.44)], 0.017, "MS_Iron", 10)
    s.tube([(x0, -1.62, -0.30), (5.4, -1.62, -0.295), (7.78, -1.62, -0.29), (7.90, -1.62, -0.33), (7.90, -1.62, -1.0)], 0.011, "MS_Copper", 8)
    pts = []
    for i in range(33):
        t = i / 32
        k = (t * 6) % 1
        pts.append((3.62 + 2.58 * t, -0.40 + 0.02 * math.sin(t * 9), -0.262 - 0.055 * 4 * k * (1 - k)))
    s.tube(pts, 0.0045, "MS_CableBrown", 6)
    for x in (4.12, 5.32):
        s.tube([(x, 0.1, -0.25), (x, 0.1, -0.30), (x - 0.02, 0.1, -0.33), (x - 0.045, 0.1, -0.32), (x - 0.05, 0.1, -0.30)], 0.004, "MS_Iron", 6)
    for y in (y0 + 0.02, y1 - 0.02):
        s.box(((x0 + x1) / 2, y, -0.268), (x1 - x0, 0.09, 0.036), m, 0.004, grain=0)
    s.rot = lambda p, n: 0.75 * ss(4.9, 3.9, p.x + 0.3 * n3(p, 2.0))
    return s.done(ao=10, ao_dist=0.20, ground=False)


def hatchframe():
    s = S("SM_Shop_HatchFrame")
    x0, x1, y0, y1 = HATCH
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for x in (x0 - 0.028, x1 + 0.028):
        s.box((x, ym, 0.0045), (0.056, y1 - y0 + 0.112, 0.013), "MS_WoodDark", 0.003, grain=1)
    for y in (y0 - 0.028, y1 + 0.028):
        s.box((xm, y, 0.0045), (x1 - x0 + 0.002, 0.056, 0.013), "MS_WoodDark", 0.003, grain=0)
    for x in (x0 + 0.011, x1 - 0.011):                                        # the ledge the leaf rests on, and the lining of the hole
        s.box((x, ym, -0.150), (0.022, y1 - y0, 0.200), "MS_WoodOld", 0.003, grain=1)
    for y in (y0 + 0.011, y1 - 0.011):
        s.box((xm, y, -0.150), (x1 - x0 - 0.044, 0.022, 0.200), "MS_WoodOld", 0.003, grain=0)
    for y in (y0 + 0.17, y1 - 0.17):
        s.box((x1 + 0.024, y, 0.012), (0.050, 0.085, 0.003), "MS_Iron", 0.001)
        for dy in (-0.028, 0.0, 0.028):
            s.cyl((x1 + 0.030, y + dy, 0.0125), (x1 + 0.030, y + dy, 0.0152), 0.005, "MS_Iron", 8)
    return s.done(ao=10, ao_dist=0.08, ground=False)


def hatch():
    """The leaf: four boards on two ledges with a ring let into it. Its origin is the line of the hinges at its top edge, it lies towards -X."""
    s = S("SM_Shop_Hatch")
    w, d = HATCH[1] - HATCH[0] - 0.012, HATCH[3] - HATCH[2] - 0.012
    for i in range(5):
        y = -d / 2 + d / 5 * (i + 0.5)
        s.box((-w / 2, y, -0.016 + 0.0010 * n3((i, 0, 0), 9)), (w, d / 5 - 0.004, 0.030), "MS_WoodOld", 0.003, 2, grain=0)
    for x in (-0.13, -w + 0.13):
        s.box((x, 0, -0.045), (0.090, d - 0.06, 0.026), "MS_WoodOld", 0.004, grain=1)
    for y in (-d / 2 + 0.164, d / 2 - 0.164):                                 # strap hinges
        s.box((-0.115, y, 0.0005), (0.230, 0.034, 0.004), "MS_Iron", 0.0012, taper=0.96)
        s.cyl((0.003, y - 0.034, 0.001), (0.003, y + 0.034, 0.001), 0.007, "MS_Iron", 10)
        for x in (-0.05, -0.12, -0.19):
            s.cyl((x, y, 0.001), (x, y, 0.0045), 0.005, "MS_Iron", 8)
    x = -w + 0.10
    s.box((x, 0, -0.0005), (0.088, 0.110, 0.005), "MS_Iron", 0.0015)
    s.box((x, 0, 0.0022), (0.062, 0.084, 0.0012), "MS_Dark", 0.0)
    s.tube([(x + 0.030 * math.cos(a), 0.034 * math.sin(a), 0.0065 + 0.001 * math.cos(a)) for a in [TAU * i / 20 for i in range(20)]], 0.0044, "MS_Iron", 8, closed=True)
    s.box((x + 0.030, 0, 0.007), (0.016, 0.020, 0.010), "MS_Iron", 0.002)
    return s.done(ao=16, ao_dist=0.06, ground=False)


def stairs():
    s = S("SM_Shop_Stairs")
    a, b = Vector((5.985, 0, -0.055)), Vector((7.330, 0, -2.45))
    ym = (HATCH[2] + HATCH[3]) / 2
    v = b - a
    ang = math.degrees(math.atan2(-v.z, v.x))
    for y in (ym - 0.330, ym + 0.330):
        s.box((0, 0, 0), (v.length, 0.036, 0.170), "MS_WoodOld", 0.004, 2, mat=T((a.x + b.x) / 2, y, (a.z + b.z) / 2) @ roty(ang), grain=0)
    n = 10
    for i in range(n):
        p = a + v * (i + 0.75) / (n + 0.45)
        s.box((0, 0, 0), (0.165, 0.624, 0.030), "MS_WoodOld", 0.005, 2, mat=T(p.x + 0.012, ym, p.z) @ roty(1.5 * n3((i, 2, 0), 7)) @ rotx(1.3 * n3((i, 5, 0), 7)), grain=1)
    s.tube([(6.03, ym - 0.36, -0.30), (6.10, ym - 0.385, -0.42), (6.72, ym - 0.39, -1.50), (7.24, ym - 0.385, -2.36), (7.28, ym - 0.36, -2.43)], 0.012, "MS_Iron", 8)
    s.rot = lambda p, n: 0.85 * ss(0.20, -0.08, p.z - water(p.x, True) + 0.08 * n3(p, 6))
    return s.done(ao=16, ao_dist=0.16)


# ------------------------------------------------------------------ the front
def slats(s, y0, y1, z0, z1, x, m, pitch=0.0765, seed=0, guides=True, dents=()):
    """The curved steel laths of a roller shutter; the street is at -X. Each hooks behind the next one down: its lip hangs 6 mm lower than that one's upper edge and 2 mm behind it,
    so that a dark line stays between two laths and no light comes through."""
    n = int(round((z1 - z0) / pitch))
    # across, share of the lath's height, and millimetres (in metres) on top of that
    prof = [(-0.0038, 0.0, 0.0012), (-0.0095, 0.10, 0.0), (-0.0125, 0.30, 0.0), (-0.0130, 0.52, 0.0), (-0.0115, 0.74, 0.0), (-0.0070, 0.92, 0.0), (-0.0038, 1.0, -0.0012),
            (-0.0020, 1.0, -0.0012), (-0.0045, 0.90, 0.0), (-0.0095, 0.72, 0.0), (-0.0110, 0.52, 0.0), (-0.0105, 0.30, 0.0), (-0.0060, 0.11, 0.0), (0.0006, 0.045, 0.0), (0.0014, 0.0, -0.0072), (0.0, 0.0, -0.0072), (-0.0014, 0.0, 0.0006)]
    nu = max(2, int((y1 - y0) / 0.16))
    for k in range(n):
        za, h = z0 + k * (z1 - z0) / n, (z1 - z0) / n
        rv, si = s.rng.random(), s.slot(m)
        rows = []
        for i in range(nu + 1):
            y = y0 + (y1 - y0) * i / nu
            row = []
            for px, pz, dz in prof:
                z = za + pz * h + dz
                d = 0.0
                for dy, dz, r, deep in dents:
                    d += deep * math.exp(-((y - dy) ** 2 + (z - dz) ** 2) / (r * r))
                row.append(s.bm.verts.new((x + px + d + 0.0012 * n3((y, z, 0), 2.0, seed), y, z - 0.25 * abs(d))))
            rows.append(row)
        for i in range(nu):
            for j in range(len(prof)):
                q = (j + 1) % len(prof)
                f = s.bm.faces.new((rows[i][j], rows[i][q], rows[i + 1][q], rows[i + 1][j]))
                f.normal_update()
                f.material_index, f.smooth = si, True
                for l in f.loops:
                    c = l.vert.co
                    l[s.uv].uv = (c.y + seed, c.z + (0.4 if j > 6 else 0.0))
                    l[s.col] = (1, 1.0 if j in (0, 5, 6, 12, 13, 14, 16) else 0.0, rv, 1)
    if guides:
        for y, q in ((y0 - 0.012, 1), (y1 + 0.012, -1)):
            for px in (-0.026, 0.012):
                s.box((x + px, y + q * 0.008, (z0 + z1) / 2), (0.004, 0.050, z1 - z0), m, 0.001, grain=2)
            s.box((x - 0.007, y - q * 0.016, (z0 + z1) / 2), (0.040, 0.004, z1 - z0), m, 0.001, grain=2)


def street_rust(foot=0.0):
    """Rust and rot where rain and salt stand: at the foot, and the tide."""
    return lambda p, n: max(0.75 * ss(0.34, 0.0, p.z - foot + 0.16 * n3(p, 3.1)), 0.55 * ss(0.30, 0.02, abs(p.z - water(p.x) - 0.06) + 0.10 * n3(p, 5))) + 0.10 * max(0.0, n3(p, 1.3, 4.0))


def shutterdoor():
    """The shutter of the door. Origin: the middle of its bottom edge. The game lifts it by up to 1.25; what goes up vanishes in the hollow wall over the door."""
    s = S("SM_Shop_ShutterDoor")
    w = DOOR[1] - DOOR[0]
    slats(s, -w / 2 - 0.030, w / 2 + 0.030, 0.085, DOOR[2] + 0.02, 0.0, "MS_Shutter", seed=3, guides=False, dents=((0.12, 0.62, 0.22, 0.030), (-0.25, 0.30, 0.14, 0.018)))
    s.box((-0.006, 0, 0.044), (0.034, w + 0.056, 0.084), "MS_Shutter", 0.004, 2, grain=1)         # the bottom rail with its two handles and its hasp; like the laths it runs 3 cm into its guides
    s.box((-0.006, 0, 0.006), (0.028, w + 0.050, 0.014), "MS_Rubber", 0.003)
    for y in (-0.24, 0.24):
        s.tube([(-0.022, y - 0.050, 0.044), (-0.046, y - 0.050, 0.044), (-0.052, y - 0.040, 0.044), (-0.052, y + 0.040, 0.044), (-0.046, y + 0.050, 0.044), (-0.022, y + 0.050, 0.044)], 0.0055, "MS_Steel", 8)
    s.box((-0.028, 0, 0.050), (0.014, 0.060, 0.034), "MS_Steel", 0.002)
    s.rot = lambda p, n: 0.90 * ss(0.62, 0.0, p.z + 0.22 * n3(p, 2.7)) * (0.55 + 0.45 * ss(-0.2, 0.5, n3(p, 5.0, 2.0))) + 0.12 * max(0.0, n3(p, 1.6, 9.0))
    return s.done(ao=10, ao_dist=0.05, ground=False)


SHUTTER_X = -0.200


def front():
    """The timber front under its fascia. The street is at -X."""
    s = S("SM_Shop_Front")
    G, R, W = "MS_PaintGreen", "MS_PaintRed", "MS_PaintCream"
    ym = (DOOR[0] + DOOR[1]) / 2

    def pil(y, w, z1=2.36):                                                   # a pilaster: shaft with a sunk panel, plinth, capital
        s.box((-0.350, y, z1 / 2), (0.100, w, z1), G, 0.006, 2, grain=2)
        s.box((-0.4065, y, 1.24), (0.012, w - 0.10, 1.70), G, 0.004, grain=2)
        s.box((-0.372, y, 0.13), (0.124, w + 0.030, 0.26), G, 0.008, 2, grain=2)
        for z, h, d in ((z1 - 0.17, 0.030, 0.020), (z1 - 0.02, 0.045, 0.034)):
            s.box((-0.350 - d / 2, y, z), (0.100 + d, w + d, h), G, 0.006, 2, grain=1)
    pil(-2.87, 0.24)
    pil(-0.590, 0.21)
    pil(2.600, 0.24)
    pil(2.890, 0.20)
    # bay between the first pilaster and the door: boarded, with a sheet of posters
    for i in range(7):
        s.box((-0.330, -2.683 + 0.1285 * i, 1.18), (0.030, 0.126, 2.36), G, 0.005, 1, grain=2)
    s.box((-0.352, -2.300, 0.13), (0.024, 0.88, 0.24), G, 0.006, 2, grain=1)
    # door case
    for y in (DOOR[0] - 0.045, DOOR[1] + 0.040):
        s.box((-0.270, y, 1.06), (0.120, 0.090, 2.12), G, 0.006, 2, grain=2)
        s.box((-0.085, y, 1.06), (0.150, 0.090, 2.12), G, 0.004, 1, grain=2)
        q = 1 if y > ym else -1
        for x in (SHUTTER_X - 0.026, SHUTTER_X + 0.012):                       # the shutter's channel
            s.box((x, y - q * 0.030, 1.04), (0.004, 0.036, 2.08), "MS_Shutter", 0.001, grain=2)
    s.box((-0.285, ym, 2.090), (0.100, 1.13, 0.075), G, 0.006, 2, grain=1)
    s.box((-0.070, ym, 2.090), (0.140, 1.13, 0.075), G, 0.006, 2, grain=1)
    s.box((-0.180, ym, -0.022), (0.300, 0.95, 0.050), "MS_Concrete", 0.008, 2)      # the step, hollow in the middle
    s.box((-0.060, ym, 0.006), (0.110, 0.95, 0.012), "MS_Brass", 0.004, 2, grain=1)
    # window: stall riser, sill, frame, bars
    y0, y1, z0, z1 = WINDOW
    for i in range(4):
        w = (y1 - y0 + 0.02) / 4
        y = y0 - 0.01 + w * (i + 0.5)
        s.box((-0.325, y, 0.275), (0.030, w - 0.004, 0.550), G, 0.004, 1, grain=2)
        s.box((-0.3425, y, 0.300), (0.012, w - 0.17, 0.290), G, 0.009, 2, grain=2)
        for a, b, c, d in ((y, 0.470, w - 0.12, 0.018), (y, 0.130, w - 0.12, 0.018), (y - w / 2 + 0.069, 0.300, 0.018, 0.355), (y + w / 2 - 0.069, 0.300, 0.018, 0.355)):
            s.box((-0.3445, a, b), (0.014, c, d), G, 0.004, 1)
    s.box((-0.350, 1.0, 0.055), (0.040, 2.84, 0.110), G, 0.006, 2, grain=1)
    s.box((-0.235, 1.0, 0.575), (0.290, 2.86, 0.050), G, 0.010, 2, grain=1)
    for y in (y0 + 0.022, y1 - 0.022):
        s.box((-0.110, y, (z0 + z1) / 2), (0.120, 0.050, z1 - z0), G, 0.005, 2, grain=2)
        s.box((-0.275, y, (z0 + z1) / 2), (0.080, 0.050, z1 - z0), G, 0.005, 2, grain=2)
    for z in (z0 + 0.028, z1 - 0.028):
        s.box((-0.110, 1.0, z), (0.116, 2.796, 0.055), G, 0.005, 2, grain=1)
    for y in (0.533, 1.467):
        s.box((-0.110, y, (z0 + z1) / 2), (0.075, 0.040, z1 - z0), G, 0.006, 2, grain=2)
    s.box((-0.110, 1.0, 1.735), (0.070, 2.72, 0.036), G, 0.006, 2, grain=1)
    s.box((-0.287, 1.0, z1 + 0.0), (0.096, 2.90, 0.060), G, 0.006, 2, grain=1)
    slats(s, y0 + 0.05, y1 - 0.05, z0 + 0.052, z1 + 0.02, SHUTTER_X, "MS_Shutter", seed=9, dents=((0.35, 0.95, 0.30, 0.036), (1.75, 1.30, 0.20, 0.020), (2.1, 0.75, 0.12, 0.020)))
    # what shows of the two shutter boxes, the fascia, its cornice and the consoles at its ends
    s.box((-0.330, ym, 2.245), (0.120, 1.30, 0.230), "MS_Shutter", 0.006, 2, grain=1)
    s.box((-0.330, 1.0, 2.245), (0.120, 2.94, 0.230), "MS_Shutter", 0.006, 2, grain=1)
    tip = T(-0.375, 0, 2.615) @ roty(-8.0)
    s.gbox((0, 0, 0), (0.030, 5.56, 0.500), G, (1, 12, 3), 0.004, {"-x": "fascia"}, lambda p, u: p + Vector((0.003 * n3((p.y, p.z, 0), 1.7, 2), 0, 0)), mat=tip, slots={"-x": "MS_Fascia"})
    for z in (0.262, -0.262):
        s.box((0.006, 0, z), (0.060, 5.60, 0.034), G, 0.008, 2, mat=tip, grain=1)
    for x, z, h in ((-0.440, 2.900, 0.040), (-0.470, 2.945, 0.050), (-0.500, 2.985, 0.028)):
        s.box((x / 2 - 0.13, 0, z), (-x - 0.24, 5.96, h), G, 0.010, 2, grain=1)
    s.box((-0.385, 0, 3.006), (0.270, 5.98, 0.014), "MS_Lead", 0.003, grain=1)
    for y in (-2.87, 2.89):
        for i in range(5):
            k = i / 4
            s.box((-0.352 - 0.065 * k, y, 2.42 + 0.108 * i), (0.110 + 0.115 * k * k, 0.215, 0.104), G, 0.010, 2, grain=1)
    for y, w in ((-0.444, 0.090), (2.442, 0.090), (2.756, 0.090), (-1.832, 0.044)):       # fillets between the pilasters and the cases of window and door
        s.box((-0.318, y, 1.18), (0.036, w, 2.36), G, 0.004, 1, grain=2)
    # the masonry behind the timber, down to its footing
    for a, b in ((-2.99, DOOR[0] - 0.088), (DOOR[1] + 0.084, WINDOW[0] - 0.004), (WINDOW[1] + 0.004, 2.99)):
        s.box((-0.152, (a + b) / 2, 0.94), (0.290, b - a, 2.98), "MS_Brick", 0.0, grain=1)
    s.box((-0.152, 1.0, 0.0), (0.286, 2.80, 1.08), "MS_Brick", 0.0, grain=1)
    s.box((-0.170, ym, -0.300), (0.290, 1.14, 0.500), "MS_Brick", 0.0, grain=1)
    # posters on the boards, the bill in its wire frame, a dead letter box, a vent
    for c, y, z, w, h in (("poster_play", -2.47, 1.52, 0.42, 0.60), ("poster_lost", -2.00, 1.64, 0.21, 0.30)):
        s.print_((0, 0, 0), w, h, "MS_Signs", c, mat=T(-0.348, y, z) @ rotz(-90) @ roty(1.5 * n3((y, z, 0), 3)), n=(5, 6), curl=lambda u, v: 0.004 + 0.012 * max(0, u - 0.8) * max(0, 0.35 - v) * 14)
    s.print_((0, 0, 0), 0.40, 0.57, "MS_Signs", "bill", mat=T(-0.353, -2.015, 1.135) @ rotz(-90) @ roty(1.0), n=(4, 6), curl=lambda u, v: 0.003 + 0.02 * max(0, 0.25 - v))
    for z in (0.835, 1.435):                                                   # its wire frame
        s.cyl((-0.362, -2.235, z), (-0.362, -1.795, z), 0.0035, "MS_Iron", 6)
    for y in (-2.235, -1.795):
        s.cyl((-0.362, y, 0.835), (-0.362, y, 1.435), 0.0030, "MS_Iron", 6)
    s.print_((0, 0, 0), 0.45, 0.60, "MS_Signs", "poster_tea", mat=T(-0.349, -2.42, 0.66) @ rotz(-90) @ roty(-2.0), thick=0.002)
    s.rot = street_rust()
    return s.done(ao=12, ao_dist=0.14, ground=False)


def windowglass():
    s = S("SM_Shop_WindowGlass")
    for y0, y1 in ((-0.33, 0.51), (0.555, 1.445), (1.49, 2.33)):
        for z0, z1 in ((0.605, 1.715), (1.755, 2.045)):
            s.gbox((-0.110, (y0 + y1) / 2, (z0 + z1) / 2), (0.004, y1 - y0, z1 - z0), "M_Shop_PaneDirty", (1, 1, 1), 0.0, skip=("-y", "+y", "-z", "+z", "-x"))
    return s.done(ao=0)


def door():
    """The half-glazed door. Origin: the foot of its hinge side; it lies along +X from there, the face that looks at the street when it is shut towards +Y."""
    s = S("SM_Shop_Door")
    G = "MS_PaintGreen"
    w, h, t = 0.925, 2.030, 0.044
    for x, ww in ((0.055, 0.110), (w - 0.055, 0.110)):
        s.box((x, 0, h / 2 + 0.006), (ww, t, h), G, 0.004, 2, grain=2)
    for z, hh in ((0.13, 0.250), (0.93, 0.170), (h - 0.05, 0.110)):
        s.box((w / 2, 0, z + 0.004), (w - 0.218, t - 0.001, hh), G, 0.004, 2, grain=0)
    s.box((w / 2, 0, 0.550), (w - 0.218, 0.016, 0.600), G, 0.002, grain=2)
    s.box((w / 2, 0, 0.550), (w - 0.330, 0.030, 0.470), G, 0.012, 2, grain=2)
    s.box((w / 2, 0, 1.590), (0.022, 0.030, 0.990), G, 0.004, 2, grain=2)
    s.box((w / 2, 0, 1.640), (w - 0.218, 0.028, 0.022), G, 0.004, 2, grain=0)
    for x0, x1 in ((0.110, w / 2 - 0.011), (w / 2 + 0.011, w - 0.110)):
        for z0, z1 in ((1.018, 1.629), (1.651, 1.924)):
            if x0 > 0.3 and z0 < 1.3:                                         # this pane went in the fall: splinters stay in the putty
                for a, b, c in (((x0, z0), (x0 + 0.10, z0), (x0, z0 + 0.22)), ((x1, z1), (x1 - 0.17, z1), (x1, z1 - 0.12)), ((x1, z0), (x1 - 0.05, z0), (x1, z0 + 0.13)), ((x0 + 0.10, z0), (x0 + 0.19, z0), (x0 + 0.14, z0 + 0.07))):
                    vs = [s.bm.verts.new((p[0], 0.0, p[1])) for p in (a, b, c)]
                    f = s.bm.faces.new(vs)
                    f.material_index = s.slot("M_Shop_PaneDirty")
                    f.normal_update()
                    for l in f.loops:
                        l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.z), (1, 0, 0.5, 1)
            else:
                s.gbox(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0 + 0.006, 0.004, z1 - z0 + 0.006), "M_Shop_PaneDirty", (1, 1, 1), 0.0, skip=("-x", "+x", "-z", "+z", "+y"))
    for q in (-1, 1):                                                         # kick plates, handles, a finger plate
        s.box((w / 2, q * (t / 2 + 0.001), 0.150), (w - 0.10, 0.0016, 0.190), "MS_Brass", 0.0005, grain=0)
        s.box((w - 0.055, q * (t / 2 + 0.0015), 1.10), (0.055, 0.003, 0.290), "MS_Brass", 0.001, grain=2)
        s.tube([(w - 0.055, q * 0.022, 1.00), (w - 0.055, q * 0.056, 1.00), (w - 0.055, q * 0.064, 1.015), (w - 0.055, q * 0.064, 1.185), (w - 0.055, q * 0.056, 1.20), (w - 0.055, q * 0.022, 1.20)], 0.0075, "MS_Brass", 10)
    s.print_((0, 0, 0), 0.20, 0.26, "MS_Signs", "hours", mat=T(0.285, 0.0035, 1.44) @ rotz(180), n=(3, 3), curl=lambda u, v: 0.004 * (1 - v) * u)
    s.print_((0, 0, 0), 0.20, 0.12, "MS_Signs", "open", mat=T(0.285, 0.0075, 1.785) @ rotz(180), thick=0.002)
    s.tube([(0.205, 0.006, 1.845), (0.285, 0.007, 1.915), (0.365, 0.006, 1.845)], 0.0012, "MS_ClothBlack", 5)
    for z in (0.24, 1.02, 1.80):
        s.cyl((-0.004, -0.012, z - 0.045), (-0.004, -0.012, z + 0.045), 0.007, "MS_Brass", 10)
    s.rot = lambda p, n: 0.80 * ss(0.62, 0.30, p.z + 0.12 * n3(p, 4)) + 0.10 * max(0, n3(p, 2.0, 3.0))
    return s.done(ao=14, ao_dist=0.08, ground=False)


def bell():
    """The shop's bell on its curled spring. Origin: the plate it is screwed on with, against the wall over the door; it hangs into the shop (+X)."""
    s = S("SM_Shop_Bell")
    s.box((0.004, 0, 0.0), (0.008, 0.030, 0.090), "MS_Brass", 0.002, 2, grain=2)
    for z in (-0.032, 0.032):
        s.cyl((0.008, 0, z), (0.0105, 0, z), 0.0045, "MS_Brass", 8)
    pts = [(0.008, 0, 0.030)]
    for i in range(26):                                                       # one and a half turns, then out to the bell
        a = math.pi * 0.5 + i / 25 * math.pi * 2.6
        r = 0.030 - 0.010 * i / 25
        pts.append((0.040 + r * math.cos(a), 0.0, 0.030 + r * math.sin(a)))
    pts += [(0.075, 0, 0.022), (0.100, 0, 0.022), (0.122, 0, 0.012), (0.130, 0, -0.004)]
    pts = [Vector(p) for p in pts]
    for a, b in zip(pts, pts[1:]):                                            # flat spring steel
        d = b - a
        s.box((0, 0, 0), (0.0012, 0.0095, d.length + 0.0012), "MS_Steel", 0.0, mat=T(*((a + b) / 2)) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4(), edge=False)
    X = T(0.130, 0, -0.004)
    s.lathe([(0.0, 0.004), (0.006, 0.003), (0.0075, -0.004), (0.012, -0.010), (0.0185, -0.020), (0.0215, -0.034), (0.0245, -0.046), (0.0300, -0.055), (0.0310, -0.0575), (0.0285, -0.0570), (0.0225, -0.046), (0.0195, -0.034), (0.0165, -0.020), (0.0, -0.012)], "MS_Brass", 26, mat=X)
    s.cyl((0, 0, -0.014), (0, 0, -0.050), 0.0014, "MS_Iron", 6, mat=X)
    s.lathe([(0.0, -0.046), (0.0045, -0.049), (0.0058, -0.053), (0.0045, -0.058), (0.0, -0.061)], "MS_Iron", 12, mat=X)
    return s.done(ao=16, ao_dist=0.04, ground=False)


def lamp():
    """The swan-neck lamp over the fascia. Origin: its wall plate; the shade hangs out over the street (-X)."""
    s = S("SM_Shop_Lamp")
    M = "MS_MetalGreen"
    s.cyl((0, 0, 0), (-0.016, 0, 0), 0.055, M, 20, rim=0.003)
    s.tube([(-0.010, 0, 0.0), (-0.055, 0, 0.012), (-0.12, 0, 0.075), (-0.20, 0, 0.165), (-0.31, 0, 0.225), (-0.43, 0, 0.215), (-0.52, 0, 0.145), (-0.555, 0, 0.055), (-0.560, 0, 0.010)], 0.0125, M, 10)
    X = T(-0.560, 0, 0.010)
    s.lathe([(0.0, 0.004), (0.030, 0.0), (0.034, -0.030), (0.045, -0.050), (0.075, -0.066), (0.125, -0.092), (0.165, -0.128), (0.182, -0.160), (0.1845, -0.166), (0.180, -0.164), (0.160, -0.130), (0.120, -0.097), (0.070, -0.071), (0.040, -0.056), (0.0, -0.050)], M, 32, mat=X)
    s.lathe([(0.0, -0.055), (0.013, -0.060), (0.016, -0.076), (0.026, -0.092), (0.030, -0.110), (0.022, -0.130), (0.0, -0.138)], "M_Shop_LampBulb", 18, mat=X)
    s.rot = lambda p, n: 0.42 * max(0.0, n3(p, 9.0) + 0.35)
    return s.done(ao=14, ao_dist=0.10, ground=False)


ALL = {"SM_Shop_Floor": floor, **{"SM_Shop_Wall_" + k: wall(k) for k in "LRBF"}, **{"SM_Shop_Cellar_" + k: cellar(k) for k in ("Floor", "L", "R", "B", "F", "Top")}, "SM_Shop_Ceiling": ceiling, "SM_Shop_Trim": trim, "SM_Shop_Cracks": cracks, "SM_Shop_Joists": joists, "SM_Shop_HatchFrame": hatchframe, "SM_Shop_Hatch": hatch, "SM_Shop_Stairs": stairs, "SM_Shop_ShutterDoor": shutterdoor,
       "SM_Shop_Front": front, "SM_Shop_WindowGlass": windowglass, "SM_Shop_Door": door, "SM_Shop_Bell": bell, "SM_Shop_Lamp": lamp}
