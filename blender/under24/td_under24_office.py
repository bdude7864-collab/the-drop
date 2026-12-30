"""THE DROP - the pit office of the Graybridge Iron Company as it was left in April 1894: the house itself, its door, the desk, and what stands about in it. td_under24_props.py runs it. Millimetres;
the front's outer face is at y = 0, the room lies behind it (+y here, -y in Unreal)."""
import math

import numpy as np

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, tint, unit
from td_under23_fronts import Front
from td_under24_chapel import DUST, grain, mud, oak
from td_under24_paper import INK, MUD, OLD, read, words

rng = np.random.default_rng
TAU = math.tau
K.SLOTS["glass"] = "Glass"
K.TILES.update(brick=("Brick", 2700.0), plaster=("Plaster", 2700.0), floor=("Floor", 2400.0), dado=("Dado", 1200.0))
X0, X1, Y0, Y1, CEIL, TOP = -2100.0, 4100.0, 340.0, 4900.0, 2900.0, 3400.0
WIN = (1800.0, 3000.0, 1050.0, 2550.0)                               # the window: from, to, sill, head
HATCH = (-1600.0, -1100.0, 1025.0, 1475.0)
SIGN = (1180.0, 3620.0, 2715.0, 3015.0)
HOOK = (1600.0, 3000.0, 2120.0)                                      # the lower end of the lamp hook, over the desk


def around(f, part, x0, x1, z0, z1, y, holes, back=False, dens=0.01):
    """A wall with holes in it, out of strips. holes: (x0, x1, z0, z1), side by side."""
    at = x0
    for a, b, c, d in sorted(holes):
        f.plane(part, at, a, z0, z1, y, dens, back)
        if c > z0:
            f.plane(part, a, b, z0, min(c, z1), y, dens, back)
        if d < z1:
            f.plane(part, a, b, max(d, z0), z1, y, dens, back)
        at = b
    if at < x1:
        f.plane(part, at, x1, z0, z1, y, dens, back)


def chain(m, part, o, x, y, z0, z1, link=34.0, wire=3.0, dens=1.0):
    """Links of bent iron, each a quarter turn on from the last, from z1 down to z0."""
    n = max(1, int(round((z1 - z0) / (link - 2 * wire))))
    step = (z1 - z0) / n
    a = np.linspace(0, TAU, 17)
    for k in range(n):
        c = z1 - step * (k + 0.5)
        u, w = 8.5 * np.cos(a), (step / 2 + wire) * np.sin(a)
        d = V3(1, 0, 0) if k % 2 else V3(0, 1, 0)
        m.tube(part, np.array([x, y, c]) + u[:, None] * d + w[:, None] * V3(0, 0, 1), wire, 6, caps=False, obj=o, dens=dens)


def office(m, o="SM_Under24_Office"):
    f, r = Front(m, o), rng(94)
    door = (-545.0, 545.0, 0.0, 2120.0)
    # outside: brick on all four sides, a lintel, a sill, a board with the company's name
    around(f, "brick", -2400, 4400, 0, TOP, 0, [door, HATCH, WIN])
    for x, s in ((-2400, -1), (4400, 1)):
        f.side("brick", 0, 5200, 0, TOP, x, 0.01, s)
    f.plane("brick", -2400, 4400, 0, TOP, 5200, 0.01, back=True)
    f.flat("brick", -2400, 4400, 0, 5200, TOP, 0.01)
    f.box("stone", -690, 690, -12, 60, 2120, 2330, 6, 0.9)
    f.box("stone", WIN[0] - 120, WIN[1] + 120, -12, 120, WIN[3], WIN[3] + 150, 6, 0.9)
    f.box("stone", WIN[0] - 70, WIN[1] + 70, -70, 130, WIN[2] - 110, WIN[2], 8, 0.9)
    f.box("stone", -560, 560, -70, Y0 + 4, -60, 0, 6, 1.0)
    f.box("sign", SIGN[0], SIGN[1], -34, -4, SIGN[2], SIGN[3], 3, 1.6, ("y",))
    for z in (SIGN[2] - 16, SIGN[3] - 6):
        f.box("frame", SIGN[0] - 16, SIGN[1] + 16, -46, -2, z, z + 22, 4, 0.8, ("y",))
    for x, z0, z1, s in ((WIN[0], WIN[2], WIN[3], 1), (WIN[1], WIN[2], WIN[3], -1)):
        f.side("brick", 0, 110, z0, z1, x, 0.01, s)
        f.side("plaster", 190, Y0, z0, z1, x, 0.01, s)
    f.flat("plaster", WIN[0], WIN[1], 190, Y0, WIN[3], 0.01, False)
    # the door's frame, the window, the hatch where they were paid
    for s in (-1, 1):
        f.box("frame", *sorted((s * 475, s * 545)), 30, 150, 0, 2120, 4, 1.0)
        f.box("frame", *sorted((s * 475, s * 600)), Y0 - 2, Y0 + 24, 0, 2175, 5, 0.9)
        f.box("frame", *sorted((s * 475, s * 487)), 150, Y0, 0, 2050, 2, 0.6)
    f.box("frame", -475, 475, 30, 150, 2050, 2120, 4, 1.0)
    f.box("frame", -475, 475, Y0 - 2, Y0 + 24, 2050, 2175, 5, 0.9)
    f.flat("frame", -475, 475, 150, Y0, 2050, 0.5, False)
    f.sash((WIN[0] + WIN[1]) / 2, WIN[2], WIN[3], WIN[1] - WIN[0], 130, 3)
    f.box("frame", WIN[0] - 50, WIN[1] + 50, 200, Y0 + 46, WIN[2] - 34, WIN[2], 6, 0.9)
    for a, b, c, d in ((WIN[0] - 90, WIN[0], WIN[2], WIN[3] + 90), (WIN[1], WIN[1] + 90, WIN[2], WIN[3] + 90), (WIN[0], WIN[1], WIN[3], WIN[3] + 90)):
        f.box("frame", a, b, Y0 - 2, Y0 + 22, c, d, 4, 0.9)
    a, b, c, d = HATCH
    f.box("frame", a - 40, b + 40, -120, Y0 + 130, c - 34, c, 5, 1.1)
    for u, v in ((a, a + 24), (b - 24, b)):
        f.box("frame", u, v, -8, Y0 + 8, c, d, 3, 1.0)
    f.box("frame", a + 24, b - 24, -8, Y0 + 8, d - 24, d, 3, 1.0)
    f.box("coat", a + 27, b - 27, 170, 192, c + 215, d - 26, 3, 1.1)                                       # its shutter, stuck half way up
    f.box("iron", (a + b) / 2 - 55, (a + b) / 2 + 55, 160, 171, c + 232, c + 246, 3, 1.2)
    # inside: plaster, boards up to the height of a chair's back, a floor
    around(f, "plaster", X0, X1, 0, CEIL, Y0, [door, HATCH, WIN], back=True)
    around(f, "dado", X0, X1, 0, 1000, Y0 + 20, [(-600, 600, 0, 1000)], back=True)
    f.plane("plaster", X0, X1, 0, CEIL, Y1, 0.01)
    f.plane("dado", X0, X1, 0, 1000, Y1 - 20, 0.01)
    f.side("plaster", Y0, Y1, 0, CEIL, X0, 0.01, 1)
    f.side("dado", Y0, Y1, 0, 1000, X0 + 20, 0.01, 1)
    f.side("plaster", Y0, Y1, 0, CEIL, X1, 0.01, -1)
    f.side("dado", Y0, Y1, 0, 1000, X1 - 20, 0.01, -1)
    f.flat("floor", X0, X1, Y0, Y1, 0, 0.01)
    rails = [((X0, -600), Y0, 1), ((600, X1), Y0, 1), ((X0, X1), Y1, -1)]
    for (u, v), y, s in rails:
        for z0, z1, out in ((0, 150, 42), (985, 1012, 46), (950, 985, 32)):
            if u == X0 and s == 1 and z0 > 900:                      # not across the hatch
                f.box("coat", u, a - 42, *sorted((y, y + s * out)), z0, z1, 4, 0.8)
                f.box("coat", b + 42, v, *sorted((y, y + s * out)), z0, z1, 4, 0.8)
            else:
                f.box("coat", u, v, *sorted((y, y + s * out)), z0, z1, 4, 0.5)
    for x, s, spans in ((X0, 1, ((Y0, Y1),)), (X1, -1, ((Y0, 1900), (3300, Y1)))):
        for u, v in spans:
            for z0, z1, out in ((0, 150, 42), (985, 1012, 46), (950, 985, 32)):
                f.box("coat", *sorted((x, x + s * out)), u, v, z0, z1, 4, 0.5)
    # the ceiling, and the corner where it has come down
    n = (125, 92)
    xs, ys = np.linspace(X0, X1, n[0]), np.linspace(Y0, Y1, n[1])
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    rad = np.hypot((X - X0) / 1.45, Y1 - Y) + (190 * fbm(P, 520, 3, 4) + 60 * fbm(P, 110, 4, 3)).reshape(X.shape)
    hole = rad < 1010
    i, j = np.meshgrid(np.arange(n[0] - 1), np.arange(n[1] - 1), indexing="ij")
    ok = ~(hole[:-1, :-1] | hole[1:, :-1] | hole[1:, 1:] | hole[:-1, 1:]).ravel()
    q0, q1, q2, q3 = ((i * n[1] + j).ravel()[ok], ((i + 1) * n[1] + j).ravel()[ok], ((i + 1) * n[1] + j + 1).ravel()[ok], (i * n[1] + j + 1).ravel()[ok])
    Z = CEIL - 26 * sm(420, 0, rad - 1010) - 10 * fbm(P, 700, 5, 3).reshape(X.shape)
    m.add("plaster", np.stack([X, Y, Z], -1).reshape(-1, 3), np.concatenate([np.stack([q0, q2, q1], 1), np.stack([q0, q3, q2], 1)]), np.stack([X, Y], -1).reshape(-1, 2), obj=o, dens=0.01)
    f.flat("dark", X0, X0 + 2600, Y1 - 1900, Y1, 3330, 0.05, False)
    for y in np.arange(Y1 - 1650, Y1, 400):                          # joists over the hole, one of them broken
        f.box("beam", X0 - 60, X0 + 2300, y - 32, y + 32, 2935, 3140, 5, 0.25)
    m.box("beam", (0, 0, 0), (1500, 70, 190), 6, rot((0, 1, 0), 34) @ rot((0, 0, 1), -16), at=V3(X0 + 1120, Y1 - 830, 2560), obj=o, dens=0.8, n=(8, 1, 1))
    for y in np.arange(Y0 + 700, Y1 - 1700, 1150):
        f.box("beam", X0, X1, y - 70, y + 70, 2752, 2902, 8, 0.4, ("z",), (6, 1, 1))
    for k in range(64):                                              # laths round the hole, broken off, some hanging by a nail
        t = r.uniform(0.02, 0.98)
        a_ = t * math.pi / 2
        c0 = V3(X0 + 1450 * math.cos(a_) * 1.0, Y1 - 1010 * math.sin(a_), 2912 - r.uniform(0, 26))
        le, drop = r.uniform(130, 460), r.uniform(0, 0.25) if r.random() < 0.7 else r.uniform(0.5, 1.3)
        d = unit(V3(r.normal(0, 0.10), 1.0 * (1 if r.random() < 0.6 else -1), -math.tan(drop)))
        x = unit(np.cross(d, [0, 0, 1.0]))
        m.box("lath", (0, 0, 0), (26, le, 6), 0.8, np.stack([x, d, np.cross(x, d)], 1), at=c0 + d * le * 0.3, obj=o, dens=0.9)
    # a lamp hook on a chain over the desk
    hx, hy, hz = HOOK
    m.lathe("iron", [(0.01, 2872), (24, 2874), (30, 2884), (30, 2902)], 14, at=(hx, hy, 0), obj=o, dens=1.0)
    chain(m, "iron", o, hx, hy, hz + 104, 2878)
    a_ = np.linspace(-0.5 * math.pi, 1.25 * math.pi, 26)
    m.tube("iron", np.concatenate([[[hx, hy, hz + 112], [hx, hy, hz + 74]], np.stack([hx + 25 * np.cos(a_[::-1] - math.pi * 0.25) * 1.0, 0 * a_ + hy, hz + 30 + 25 * np.sin(a_[::-1] - math.pi * 0.25)], 1)]),
           np.concatenate([[4.6, 4.8], np.linspace(4.8, 2.6, 26)]), 9, obj=o, dens=1.2)

    def tongue(X):
        x, y, z = X[:, 0] - X0, Y1 - X[:, 1], X[:, 2]
        u, v = (x * 0.86 + y * 0.50), (-x * 0.50 + y * 0.86)         # it ran out into the room, not along the walls
        d = np.hypot(np.maximum(u, 0) / 1.52, v / 0.92) + 0.35 * np.maximum(-u, 0)
        H = np.interp(d, (0, 350, 520, 700, 900, 1120, 1330), (3300, 3160, 2250, 1330, 690, 240, -90)).astype(F)
        lump = 190 * fbm(X, 620, 21, 4, 0.55) * sm(60, 700, H) + 46 * fbm(X, 190, 25, 4) + 20 * fbm(X, 60, 22, 4)
        s1, _, i_ = G.cells(X, 150.0, 23, 1.0)
        return (z - H - lump) * 0.55 - 46 * sm(0.30, 0.10, s1) * ((i_ % 1.0) > 0.55)
    m.soft("mudfall", tongue, (X0 - 30, Y1 - 2300, -40), (X0 + 2700, Y1 + 30, 3040), 24.0, 15000, angle=55, drop=lambda c, n_: (c[:, 2] < -6) | (c[:, 0] < X0 - 4) | (c[:, 1] > Y1 + 4), whole=True, obj=o, dens=0.34)
    for k in range(26):                                              # slabs of plaster it brought with it
        x, y = X0 + r.uniform(300, 1900), Y1 - r.uniform(200, 1500)
        w = r.uniform(60, 230)
        M = rot(r.normal(size=3), r.uniform(-28, 28)) @ rot((0, 0, 1), r.uniform(0, 360))
        g = np.linspace(0, TAU, 8)[:-1] + r.uniform(-0.3, 0.3, 7)
        ray = np.arange(2900, 0, -20.0)
        val = tongue(np.stack([0 * ray + x, 0 * ray + y, ray], 1).astype(F))
        z = float(ray[np.argmax(val < 0)]) if (val < 0).any() else 0.0
        if z > 620:
            continue
        m.slab("chunk", np.stack([w * np.cos(g), w * 0.75 * np.sin(g)], 1) * r.uniform(0.75, 1.1, (7, 1)), [], 20, 3, lambda q, h, M=M, x=x, y=y, z=z: np.column_stack([q, h + 6]) @ M.T + V3(x, y, z + 8), step=60, obj=o, dens=0.8)
    # the chimney breast on the right, a small register grate in it
    a, b, c, h = 1900.0, 3300.0, 3750.0, 720.0
    q0, q1 = 2290.0, 2910.0
    for u, v, z0, z1 in ((a, q0, 0, CEIL), (q1, b, 0, CEIL), (q0, q1, h, CEIL)):
        f.side("plaster", u, v, z0, z1, c, 0.01, -1)
    f.plane("plaster", c, X1, 0, CEIL, a, 0.01)
    f.plane("plaster", c, X1, 0, CEIL, b, 0.01, back=True)
    f.side("soot", q0, q1, 0, h, c + 300, 0.6, -1)
    f.plane("soot", c, c + 300, 0, h, q0, 0.5, back=True)
    f.plane("soot", c, c + 300, 0, h, q1, 0.5)
    f.flat("soot", c, c + 300, q0, q1, h, 0.4, False)
    f.box("stone", c - 420, c + 300, q0 - 150, q1 + 150, -20, 34, 6, 0.9)
    for u, v in ((q0 - 118, q0 + 40), (q1 - 40, q1 + 118)):
        f.box("iron", c - 34, c + 14, u, v, 34, 900, 6, 1.0)
        f.box("coat", c - 62, c + 4, u - 62 * (u < q0), v + 62 * (u > q0), 34, 1080, 6, 0.9)
    f.box("iron", c - 34, c + 14, q0 + 40, q1 - 40, 560, 900, 6, 1.0)
    f.box("coat", c - 76, c + 4, q0 - 180, q1 + 180, 960, 1130, 6, 0.9)
    f.box("coat", c - 210, c + 4, q0 - 230, q1 + 230, 1130, 1168, 8, 1.0)
    for z in (190, 250, 310, 370):
        m.tube("iron", [[c + 24, q0 + 44, z], [c - 4, q0 + 90, z], [c - 4, q1 - 90, z], [c + 24, q1 - 44, z]], 7, 8, obj=o, dens=1.0)
    f.box("iron", c - 8, c + 240, q0 + 44, q1 - 44, 150, 168, 3, 0.8)
    m.soft("ash", lambda X: X[:, 2] - 178 - 80 * np.exp(-((X[:, 0] - c - 120) / 95) ** 2 - ((X[:, 1] - 2600) / 170) ** 2) - 14 * fbm(X, 40, 31, 3), (c + 4, q0 + 50, 160), (c + 250, q1 - 50, 300), 9.0, 900, obj=o, dens=0.8)
    # hooks for coats by the door
    f.box("coat", 760, 1560, Y0, Y0 + 22, 1640, 1730, 4, 1.0)
    for x in np.linspace(830, 1490, 5):
        m.tube("iron", spline(np.array([[x, Y0 + 20, 1700], [x, Y0 + 60, 1712], [x, Y0 + 92, 1690], [x, Y0 + 104, 1716], [x, Y0 + 100, 1738]]), 12), 4.5, 7, obj=o, dens=1.2)


def leaf(m, o="SM_Under24_OfficeDoor"):
    """930 x 2030 x 44; the hinges are at x = 0, its middle plane at y = 0."""
    w, h, t = 930.0, 2030.0, 22.0
    f = Front(m, o)
    for a, b in ((0, 112), (w - 112, w)):
        f.box("door", a, b, -t, t, 0, h, 3, 1.0)
    for a, b in ((0, 235), (900, 1085), (1910, h)):
        f.box("door", 112, w - 112, -t, t, a, b, 3, 1.1)
    for a, b in ((235, 900), (1085, 1910)):
        f.box("door", w / 2 - 52, w / 2 + 52, -t, t, a, b, 3, 1.1)
        for u, v in ((112, w / 2 - 52), (w / 2 + 52, w - 112)):
            for s in (-1, 1):
                X, Z = np.meshgrid([u, u + 40, u + 58, v - 58, v - 40, v], [a, a + 40, a + 58, b - 58, b - 40, b], indexing="ij")
                e = np.minimum(np.minimum(X - u, v - X), np.minimum(Z - a, b - Z))
                m.grid("door", np.stack([X, s * (8 + 7 * sm(38, 58, e)), Z], -1), np.stack([X, Z], -1), flip=s > 0, obj=o, dens=1.1, smooth=25)
            for s in (-1, 1):                                        # a bead round it
                for p0, p1 in (((u, a), (v, a)), ((u, b), (v, b)), ((u, a), (u, b)), ((v, a), (v, b))):
                    m.tube("door", [[p0[0], s * 15, p0[1]], [p1[0], s * 15, p1[1]]], 7, 6, obj=o, dens=0.7)
    for s in (-1, 1):
        m.lathe("brass", [(0.01, 58), (20, 56), (29, 44), (27, 30), (12, 18), (10, 6), (28, 3), (29, 0)], 22, rot((1, 0, 0), 90 if s < 0 else -90), V3(w - 62, s * t, 985), obj=o, dens=1.7)
        f.box("brass", w - 76, w - 48, *sorted((s * t, s * (t + 3))), 900, 950, 1.5, 1.7)
    f.box("iron", w - 160, w + 1, t, t + 30, 930, 1050, 3, 1.3)      # a rim lock on the inside
    for z in (260, 1780):
        m.tube("iron", [[-5, t, z - 45], [-5, t, z + 45]], 7, 10, obj=o, dens=1.2)
        f.box("iron", 0, 60, t - 1, t + 3, z - 45, z + 45, 1, 1.2)


def metals(A, tide, n1, n2, n3):
    """Iron and brass of any piece."""
    ir, br = A.on("iron"), A.on("brass")
    if ir.any():
        A.lay(ir * 1.0, np.array([0.026, 0.024, 0.023], F) * (1 + 0.3 * n2)[:, None], 0.55, 0.3)
        A.lay(ir * sm(-0.05, 0.3, n2 + 0.4 * n1 + 0.2 * n3) * 0.85, np.array([0.088, 0.040, 0.019], F) * (1 + 0.5 * n3)[:, None], 0.72, 0.05)
        A.h += ir * 0.35 * n3
    if br.any():
        A.lay(br * 1.0, np.array([0.150, 0.100, 0.040], F) * (1 + 0.3 * n2)[:, None], 0.48, 0.7)
        A.lay(br * sm(-0.2, 0.4, n2) * 0.7, (0.040, 0.044, 0.030), 0.7, 0.2)
    if tide:
        mud(A, (ir | br) * 1.0, tide, n1, n2, n3)


def paint_office(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 42, 2, 5), fbm(p, 6, 3, 3)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.021), 0.6)
    far = 600.0
    oak(A, q("frame", "door"), (0.062, 0.043, 0.027), 11, coat=(0.058, 0.030, 0.016), worn=0.55, tide=far, gloss=0.50)
    oak(A, q("coat"), (0.062, 0.043, 0.027), 12, coat=(0.050, 0.027, 0.015), worn=0.55, tide=far, gloss=0.52)
    oak(A, q("sash"), (0.062, 0.045, 0.030), 13, coat=(0.245, 0.225, 0.170), worn=0.75, tide=0, gloss=0.55)
    oak(A, q("beam", "lath"), (0.058, 0.040, 0.025), 14, tide=0, gloss=0.62)
    A.lay(q("lath") * sm(-0.1, 0.4, n2) * 0.6, (0.150, 0.135, 0.108), 0.85)                                 # plaster still clings to them
    s = q("sign")
    oak(A, s, (0.060, 0.045, 0.030), 15, coat=(0.017, 0.021, 0.019), worn=0.62, tide=0, gloss=0.50)
    px, w, h = 2.0, SIGN[1] - SIGN[0], SIGN[3] - SIGN[2]
    im = np.zeros((int(h * px), int(w * px)), F)
    words(im, px, "GRAYBRIDGE IRON COMPANY LIMITED", w / 2, 192, 117, OLD, gap=4, bold=2.2)
    t = s * read(im, px, x - SIGN[0], SIGN[3] - z)
    hold = sm(0.52, 0.40, 0.62 * fbm(p, 70, 16, 6, 0.65) + 0.22 * fbm(p, 9, 17, 3) + 0.12)
    A.lay(t * hold * 0.92, np.array([0.300, 0.255, 0.165], F) * (1 + 0.15 * n2)[:, None], 0.60)
    A.h += t * hold * 0.25
    A.lay(s * np.clip(0.30 + 0.6 * n1 + 0.4 * n2, 0, 1) * 0.45, MUD * 0.8, 0.55)
    st = q("stone")
    A.lay(st * 1.0, np.array([0.170, 0.152, 0.122], F) * (1 + 0.18 * n2 + 0.16 * n3)[:, None], 0.70)
    A.h += st * (0.7 * n3 + 0.9 * n2)
    A.lay(st * np.clip(0.42 + 0.7 * n2 + 0.3 * n1, 0, 1) * 0.75, (0.026, 0.023, 0.018), 0.6)
    mud(A, st * 1.0, far, n1, n2, n3)
    A.lay(st * sm(0.6, 0.95, A.n[:, 2]) * 0.6, MUD, 0.5)
    metals(A, far, n1, n2, n3)
    so = q("soot", "dark")
    A.lay(so * 1.0, np.array([0.010, 0.009, 0.008], F) * (1 + 0.4 * n2)[:, None], 0.9)
    A.lay(q("ash") * 1.0, np.array([0.070, 0.064, 0.056], F) * (1 + 0.35 * n3 + 0.3 * n2)[:, None], 0.92)
    A.h += q("ash") * 1.2 * n3
    c = q("chunk")
    A.lay(c * 1.0, np.array([0.185, 0.170, 0.138], F) * (1 + 0.16 * n2 + 0.1 * n3)[:, None], 0.85)
    A.lay(c * np.clip(0.4 + 0.8 * n2, 0, 1) * 0.7, MUD * 1.3, 0.6)
    A.h += c * 0.8 * n3
    # the mud that came down: wet, streaked the way it ran, with stones and bits of brick in it
    t = q("mudfall")
    run = fbm(np.stack([x, y, z * 0.25], 1), 60, 41, 5, 0.6)
    A.lay(t * 1.0, MUD * (0.86 + 0.30 * run + 0.16 * n1 + 0.2 * n3)[:, None], 0.44 + 0.14 * n2)
    s1, _, i_ = G.cells(p, 150.0, 23, 1.0)
    s2, _, k_ = G.cells(p + 8 * n2[:, None], 46.0, 42, 1.0)
    st = t * np.maximum(sm(0.30, 0.20, s1) * ((i_ % 1.0) > 0.55), sm(0.30, 0.22, s2) * ((k_ % 1.0) > 0.62))
    tone = np.where((((i_ * 7.3) % 1.0) > 0.72)[:, None], (0.120, 0.052, 0.032), (0.150, 0.138, 0.112))
    A.lay(st * np.clip(0.45 + 0.7 * n2, 0, 1), tone * (1 + 0.25 * n3)[:, None], 0.75)
    A.h += t * (2.2 * run + 1.3 * n3) + st * 3.0
    # panes: as in the Row, but dull with dust on this side
    gl = q("glass")
    d = fbm(p * V3(1, 1, 0.05).astype(F), 26, 43, 4, 0.6)
    cover = np.clip(0.44 + 0.30 * sm(-0.4, 0.5, n1) + 0.34 * sm(0.05, 0.42, d + 0.4 * n2) + 0.3 * sm(180, 0, z - WIN[2]), 0, 0.96)
    A.lay(gl * 1.0, (0.012, 0.012, 0.010), 0.5)
    A.lay(gl * np.clip(cover * 1.25 - 0.25, 0, 1), np.array([0.085, 0.072, 0.052], F) * (0.8 + 0.3 * n2)[:, None], 0.85)
    A.a = np.where(gl, cover, 1.0).astype(F)
    A.r = np.maximum(A.r, 0.38)


# ------------------------------------------------------------------ tiles for its walls and its floor: they fit against themselves
def tile_mesh(size):
    def make(m):
        P = np.array([[0, 0], [size, 0], [size, size], [0, size]], float)
        T = np.array([[0, 1, 2], [0, 2, 3]])
        V = np.column_stack([P[:, 0], 0 * P[:, 0], P[:, 1]])
        m.isl.append(dict(part="b", obj="_tile", P=V[T], UV=P[T], L=np.column_stack([P, 0 * P[:, 0]])[T], dens=1.0, keep=True, smooth=50.0))
    return make


def tiler(A, S_):
    x, z = A.l[:, 0], A.l[:, 1]
    wx, wz = sm(0, 1, x / S_).astype(F), sm(0, 1, z / S_).astype(F)

    def tile(cell, seed, oct_=4, gain=0.5, mode=0):
        o = 0
        for i, w in ((0, 1 - wx), (1, wx)):
            for j, v in ((0, 1 - wz), (1, wz)):
                o = o + w * v * fbm(np.stack([x - i * S_, 0 * x, z - j * S_], 1), cell, seed, oct_, gain, mode)
        return o * (1 + 0.30 * np.sin(np.pi * wx) * np.sin(np.pi * wz))
    return x, z, tile


def paint_plaster(A):
    x, z, t = tiler(A, 2700.0)
    n1, n2, n3 = t(800, 1), t(110, 2, 5), t(9, 3)
    down = t((40, 40, 900), 4, 4, 0.6)
    A.lay(np.ones(A.k), np.array([0.205, 0.190, 0.142], F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.90)          # distemper, once the colour of a pea
    A.h += 0.9 * n2 + 0.25 * n3 + 2.0 * n1
    crack = sm(0.016, 0.004, np.abs(t(620, 5, 6, 0.58))) * sm(-0.1, 0.3, t(500, 6, 3))
    A.lay(crack * 0.8, (0.035, 0.030, 0.022), 0.9)
    A.h -= crack * 1.6
    off = sm(0.33, 0.36, t(240, 7, 6, 0.62) + 0.5 * crack)                                                                     # where the thin coat has come off the rough one
    A.lay(off, np.array([0.130, 0.112, 0.082], F) * (1 + 0.22 * n3 + 0.2 * n2)[:, None], 0.95)
    A.h -= off * 1.8 - off * 0.7 * n3
    A.lay(np.clip(0.34 + 0.75 * n1 + 0.45 * down + 0.25 * n2, 0, 1) * 0.62, (0.062, 0.050, 0.033), 0.86)
    A.lay(sm(0.05, 0.6, down + 0.4 * n1) * 0.45, (0.040, 0.034, 0.024), 0.75)
    A.lay(sm(0.22, 0.50, t(60, 8, 5, 0.65) + 0.4 * n1) * 0.55, (0.020, 0.021, 0.016), 0.95)                                    # mould
    A.ao = np.ones(A.k, F)


def paint_dado(A):
    x, z, t = tiler(A, 1200.0)
    n1, n2, n3 = t(400, 1), t(60, 2, 5), t(7, 3)
    k = np.floor(x / 100.0)
    u = x - 100 * k
    groove = np.exp(-((np.minimum(u, 100 - u)) / 1.6) ** 2)
    bead = np.exp(-((np.minimum(u, 100 - u) - 7) / 2.6) ** 2)
    g = t((7, 7, 330), 4, 4, 0.6)
    own = np.sin(k * 12.9898) * 43758.5
    own = own - np.floor(own)
    A.lay(np.ones(A.k), np.array([0.058, 0.041, 0.026], F) * (0.8 + 0.4 * own + 0.5 * g)[:, None], 0.62)
    w = 0.62 * t(90, 5, 6, 0.62) + 0.25 * t((12, 12, 200), 6, 3) + 0.10 * (own - 0.5)
    on = sm(0.24, 0.21, w)
    A.lay(on * 0.95, np.array([0.056, 0.030, 0.016], F) * (1 + 0.14 * n1 + 0.12 * n2)[:, None], 0.48 + 0.08 * n2)
    A.h += on * 0.35 + 0.35 * g - 5.0 * groove + 2.2 * bead + 0.10 * n3
    A.lay(groove * 0.9, (0.008, 0.007, 0.005), 0.8)
    A.lay(np.clip(0.28 + 0.55 * n1 + 0.45 * n2, 0, 1) * 0.55, (0.018, 0.015, 0.011), 0.55)
    A.ao = np.clip(1 - 0.75 * groove, 0, 1).astype(F)


def paint_floor(A):
    x, z, t = tiler(A, 2400.0)
    B = 2400.0 / 14
    k = np.floor(z / B) % 14
    v = z - B * np.floor(z / B)
    own = np.sin(k * 78.233 + 1) * 43758.5
    own = own - np.floor(own)
    end = np.mod(x - own * 2400.0, 2400.0)
    joint = np.maximum(np.exp(-(np.minimum(v, B - v) / 1.9) ** 2), np.exp(-(np.minimum(end, 2400 - end) / 1.6) ** 2))
    n1, n2, n3 = t(700, 1), t(80, 2, 5), t(8, 3)
    g = t((330, 1, 6), 4, 4, 0.6)
    ring = 0.5 + 0.5 * np.sin(v * 0.33 + own * 9 + 6 * t((900, 1, 120), 5, 3))
    A.lay(np.ones(A.k), np.array([0.052, 0.038, 0.025], F) * (0.62 + 0.35 * own + 0.35 * ring + 0.35 * g)[:, None], 0.52)
    A.h += 0.7 * ring + 0.6 * g - 4.0 * joint + 1.2 * (own - 0.5)
    A.lay(joint * 0.9, (0.007, 0.006, 0.004), 0.7)
    film = np.clip(0.62 + 0.55 * n1 + 0.45 * n2, 0, 1)
    A.lay(film * 0.92, MUD * (1 + 0.22 * n2 + 0.18 * n3)[:, None], 0.50 + 0.08 * n2)
    A.h += film * (1.6 * n2 + 0.8 * n3 + 1.4)
    f1, f2, _ = G.cells(np.stack([x, 0 * x, z], 1) + 14 * n2[:, None], 62.0, 9)
    edge = sm(0, 160, np.minimum(np.minimum(x, 2400 - x), np.minimum(z, 2400 - z)))
    ck = sm(0.05, 0.012, f2 - f1) * film * sm(0.0, 0.35, n1) * edge
    A.lay(ck * 0.8, (0.018, 0.014, 0.010), 0.7)
    A.h -= ck * 1.6
    nail = (np.hypot(np.mod(x + 200, 400) - 200, np.minimum(np.abs(v - 32), np.abs(v - B + 32))) < 3.6) * (1 - film * 0.7)
    A.lay(nail * 0.9, (0.075, 0.035, 0.018), 0.6)
    A.ao = np.clip(1 - 0.7 * joint, 0, 1).astype(F)


# ------------------------------------------------------------------ the desk, and the slope he wrote on
def knob(m, o, x, y, z):
    m.lathe("brass", [(0.01, 27), (10, 26), (15.5, 20), (14, 12), (7, 7), (7, 2), (11, 0)], 16, rot((1, 0, 0), -90), V3(x, y, z), obj=o, dens=1.6)


def desk(m, o="SM_Under24_Desk"):
    """The sitter is at +y here, Unreal's -y."""
    f = Front(m, o)
    W, D, H = 800.0, 425.0, 760.0
    f.box("wood", -W, W, -D, D, H - 34, H, 7, 1.2, ("-z",), (4, 2, 1))
    X, Y = np.meshgrid(np.linspace(-W + 62, W - 62, 30), np.linspace(-D + 62, D - 62, 16), indexing="ij")
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    m.grid("leather", np.stack([X, Y, H + 0.5 + 0.7 * np.clip(fbm(P, 170, 3, 3), 0, 1).reshape(X.shape)], -1), np.stack([X, Y], -1), obj=o, dens=2.0)
    f.box("wood", -W + 26, W - 26, -D + 26, D - 26, H - 62, H - 34, 4, 0.6)
    for s in (-1, 1):
        a, b = sorted((s * (W - 42), s * (W - 462)))
        f.box("wood", a, b, -D + 40, D - 44, 82, H - 62, 4, 1.0, ("z", "-z"))
        f.box("wood", a - 14, b + 14, -D + 26, D - 30, 0, 82, 6, 0.9, ("z",))
        z = 96.0
        for k, h in enumerate((214, 158, 128, 98)):                  # four drawers; one was left open
            y1 = D - 44 + (86 if (s, k) == (1, 2) else 0)
            f.box("wood", a + 12, b - 12, y1 - 6, y1 + 16, z + 4, z + h - 4, 4, 1.15)
            if y1 > D - 40:
                for u, v in ((a + 20, a + 32), (b - 32, b - 20)):
                    f.box("wood", u, v, D - 60, y1, z + 12, z + h - 16, 2, 0.6)
                f.box("wood", a + 32, b - 32, D - 60, y1, z + 10, z + 18, 2, 0.6)
            for u in (-95, 95):
                knob(m, o, (a + b) / 2 + u, y1 + 16, z + h / 2)
            z += h + 2
        # the side one looks at, and the outer side: a frame with a sunk panel
        y = -D + 40
        f.box("wood", a, b, y - 14, y, 82, 150, 3, 1.0, ("y",))
        f.box("wood", a, b, y - 14, y, H - 130, H - 62, 3, 1.0, ("y",))
        for p0, p1 in ((a, a + 62), (b - 62, b)):
            f.box("wood", p0, p1, y - 14, y, 150, H - 130, 3, 1.0, ("y",))
        x = s * (W - 42)
        for y0, y1, z0, z1 in ((-D + 40, D - 44, 82, 150), (-D + 40, D - 44, H - 130, H - 62), (-D + 40, -D + 104, 150, H - 130), (D - 108, D - 44, 150, H - 130)):
            f.box("wood", *sorted((x, x + s * 14)), y0, y1, z0, z1, 3, 0.9)
    f.box("wood", -338, 338, D - 60, D - 38, H - 168, H - 66, 4, 1.1)                                       # the drawer over his knees
    for u in (-140, 140):
        knob(m, o, u, D - 38, H - 117)
    f.box("wood", -338, 338, -D + 60, -D + 78, 230, H - 62, 3, 0.8)


STEEP = 40.0                                                         # a standing man's head lamp has to come back at him out of the wet page
TAN = math.tan(math.radians(STEEP))


def slope(m, o="SM_Under24_Slope"):
    """560 wide, 420 deep, 50 high where the clerk sits (+y here, Unreal's -y); its board rises from there at 40 degrees. A ledge of 12 mm along the lower edge."""
    f = Front(m, o)
    W, D, c, s = 280.0, 210.0, math.cos(math.radians(STEEP)), math.sin(math.radians(STEEP))
    M = np.stack([V3(-1, 0, 0), V3(0, -c, s), V3(0, s, c)], 1)       # along the board, up the board, out of it
    L = 2 * D / c
    low = V3(0, D, 50.0)                                             # the middle of the lower edge of the board's face
    m.box("slab", (0, 0, 0), (2 * W - 92, L, 15), 3, M, at=low + M @ V3(0, L / 2, -7.5), obj=o, dens=2.4, n=(3, 3, 1))
    for u in (-1, 1):                                                # clamped ends, their grain across
        m.box("slab", (0, 0, 0), (45, L, 15.6), 3, M, at=low + M @ V3(u * (W - 23), L / 2, -7.6), obj=o, dens=2.3, n=(1, 3, 1))
    m.box("slab", (0, 0, 0), (2 * W, 11, 27), 3, M, at=low + M @ V3(0, 5.5, -1.5), obj=o, dens=2.3, n=(3, 1, 1))     # stands 12 mm out of the board
    f.box("slab", -W + 6, W - 6, D - 20, D - 6, 0, 36, 2, 1.2)
    f.box("slab", -W + 6, W - 6, -D + 6, -D + 20, 0, 50 + 2 * D * TAN - 40, 2, 1.0)
    for u in (-1, 1):
        x0, x1 = sorted((u * (W - 6), u * (W - 20)))
        q = np.array([[D - 20, 0], [D - 20, 50 + 20 * TAN - 20], [-D + 20, 50 + (2 * D - 20) * TAN - 20], [-D + 20, 0]])
        for x, sg in ((x0, -1), (x1, 1)):
            V = np.column_stack([np.full(4, x), q])
            T = np.array([[0, 1, 2], [0, 2, 3]])
            m.add("slab", V, T if sg > 0 else T[:, ::-1], q, obj=o, dens=1.2)
    f.box("slab", -W + 6, W - 6, -D + 6, D - 6, 0, 9, 2, 0.5)
    for u in (-150, 150):                                            # hinges at the back, a lock in front that lost its key
        m.box("brass", (0, 0, 0), (52, 22, 2), 0.6, M, at=low + M @ V3(u, L - 12, 0.6), obj=o, dens=2.0)
    f.box("brass", -17, 17, D - 7, D - 4.6, 6, 32, 1, 2.0)


def paint_desk(A):
    p, q = A.p, A.on
    A.lay(np.ones(A.k), (0.03, 0.02, 0.015), 0.6)
    oak(A, q("wood"), (0.070, 0.038, 0.020), 21, coat=(0.036, 0.016, 0.009), worn=0.70, tide=600.0, gloss=0.54, rel=0.45)
    n1, n2, n3 = fbm(p, 200, 1, 4), fbm(p, 34, 2, 5), fbm(p, 4, 3, 3)
    s, was = q("slab"), A.h.copy()
    oak(A, s, (0.080, 0.053, 0.030), 25, coat=(0.056, 0.032, 0.016), worn=0.85, tide=0, soak=0.60, gloss=0.58)
    A.h = np.where(s, was + 0.24 * (A.h - was), A.h)                 # planed, and rubbed by a hundred sleeves
    face = s * sm(0.55, 0.74, A.n[:, 2]) * (p[:, 2] > 40)
    # ink: rings, drops, a run, all of it soaked in
    for bx, by, R0 in ((180, -140, 19), (203, -112, 6), (-120, 96, 11), (-131, 118, 4), (228, 60, 15), (208, 88, 5), (20, -176, 8), (-206, -30, 7), (-60, -90, 5), (96, 30, 6)):
        d = np.hypot(p[:, 0] - bx, (p[:, 1] - by) / 0.766) + 0.35 * R0 * fbm(p, R0 * 1.5, int(bx) + 300, 3)
        A.lay(face * sm(R0 * 1.12, R0 * 0.8, d) * 0.90, INK * 0.30, 0.62)
        A.lay(face * sm(R0 * 2.0, R0, d) * 0.35, INK * 0.6, 0.66)
    d = np.hypot(p[:, 0] + 196, (p[:, 1] + 150) / 0.766)
    A.lay(face * np.exp(-((d - 27 - 1.2 * n2) / 1.5) ** 2) * 0.75, INK * 0.6, 0.65)                         # where the well stood
    A.lay(s * sm(-0.2, 0.45, n2 + 0.3 * n1) * 0.22, INK * 1.2, 0.6)
    l = q("leather")
    e = np.minimum(738 - np.abs(p[:, 0]), 363 - np.abs(p[:, 1]))
    arms = sum(np.exp(-((p[:, 0] - x) / 170) ** 2 - ((p[:, 1] - 235) / 105) ** 2) for x in (-250, 210))                                 # where two sleeves lay for forty years
    rim = np.exp(-(np.clip(e, 0, None) / 9.0) ** 2)
    c1 = sm(0.016, 0.004, np.abs(fbm(p, 38, 23, 6, 0.62))) * np.clip(0.35 + 0.9 * arms + 0.8 * rim + 0.6 * n1, 0, 1)
    A.lay(l * 1.0, np.array([0.0200, 0.0275, 0.0185], F) * (1 + 0.10 * n1 + 0.05 * n2 + 0.16 * n3)[:, None], 0.66 + 0.04 * n2)          # one green all over: it differs by how dark it is, not by its colour
    A.lay(l * arms * 0.55, np.array([0.0370, 0.0440, 0.0320], F) * (1 + 0.14 * n3)[:, None], 0.50)
    A.lay(l * np.clip(1.5 * rim * (0.5 + 0.9 * n3 + 0.6 * n2), 0, 1) * 0.75, (0.052, 0.036, 0.024), 0.80)                               # its edge is rubbed through to the brown
    A.lay(l * c1 * 0.75, (0.044, 0.032, 0.022), 0.85)
    wet = fbm(p, 330, 29, 4, 0.45)                                   # one old puddle: a thin dark line round it
    A.lay(l * np.exp(-((wet - 0.10) / 0.010) ** 2) * 0.45, (0.009, 0.010, 0.007), 0.7)
    A.lay(l * sm(0.10, 0.13, wet) * 0.16, (0.045, 0.047, 0.038), 0.78)
    A.h += l * (0.12 * n2 + 0.20 * n3 - 0.7 * c1)
    gold = l * np.maximum(np.exp(-((e - 14) / 1.1) ** 2), np.exp(-((e - 21) / 0.5) ** 2)) * sm(-0.1, 0.3, n2 + 0.3 * n1)
    A.lay(gold * 0.8, (0.170, 0.115, 0.045), 0.55, 0.4)
    A.lay(l * np.clip(0.10 + 0.05 * n3 + 0.22 * sm(110, 0, e) + 0.10 * sm(100, -360, p[:, 1]), 0, 1), (0.070, 0.062, 0.050), 0.80)      # dust, more of it towards the edges and the far side
    r0 = np.hypot(p[:, 0] - 470, p[:, 1] + 190)                      # somebody's cup stood there
    A.lay(l * np.exp(-((r0 - 41 - 1.5 * n2) / 1.6) ** 2) * 0.6, (0.012, 0.009, 0.006), 0.7)
    metals(A, 0, n1, n2, n3)
    A.lay(q("brass") * A.of("SM_Under24_Desk") * sm(640, 560, p[:, 2] + 20 * n1) * 0.8, MUD, 0.5, 0.0)
    A.r = np.maximum(A.r, 0.36)


GROUPS = {"Plaster": (tile_mesh(2700.0), paint_plaster, 2048, 2048, 0, 2700.0), "Dado": (tile_mesh(1200.0), paint_dado, 1024, 1024, 0, 1200.0), "Floor": (tile_mesh(2400.0), paint_floor, 2048, 2048, 0, 2400.0),
          "Office": (office, paint_office, 4096, 2048, 260.0, 2600), "OfficeDoor": (leaf, paint_office, 2048, 2048, 60.0, 2600), "Desk": (lambda m: (desk(m), slope(m)), paint_desk, 4096, 2048, 160.0, 1700)}
