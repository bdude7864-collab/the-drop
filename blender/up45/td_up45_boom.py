"""THE DROP - mission 4.5: the arm of a fire brigade's heavy rescue unit that reaches over the edge of the hole, and the rear of the lorry it stands on.

  python3 blender/up45/td_up45_boom.py            writes export/up45/SM_Up45_Boom.fbx, T_Up45_Arm_*, T_Up45_Rear_*, T_Up45_Body_*

Origin on the ground 4.6 m behind the edge, +x towards the hole, the arm's middle at y 0. The cable leaves the pulley under the arm's tip at x 5.15, y 0, z 3.1, straight down. Millimetres here, y the
other way round."""
from td_up45_kit import FIRA, F, G, PI, TAU, V3, bake, coat, edges, fbm, flakes, math, mud, np, places, read, rng, rot, scrapes, sm, spline, unit, words, write

RISE = 4.65
PIV, MA = V3(-750, 0, 3000), rot((0, 1, 0), -RISE)
AY, AX = rot((1, 0, 0), 90), rot((0, 1, 0), 90)                       # what turns round z turns round -y, round x
BLOCK, GROOVE = V3(5050, 0, 3100), 95.0
RED, WHITE, YELLOW, BLUE = (0.235, 0.014, 0.012), (0.52, 0.51, 0.48), (0.50, 0.37, 0.018), (0.010, 0.040, 0.190)


def on_arm(d, y, z):
    return PIV + MA @ V3(d, y, z)


def bolts(m, part, places, size, high, M, **k):
    for i, p in enumerate(places):
        m.lathe(part, [(size * 0.5, 0), (size * 0.5, high * 0.8), (size * 0.42, high), (0.01, high)], 6, M @ rot((0, 0, 1), 17 * i), p, smooth=25, **k)


def ram(m, a, b, r, rod, share, **k):
    """A hydraulic cylinder from a to b with its rod out."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    L = np.linalg.norm(b - a)
    x = unit(np.cross(d, [0, 1, 0]))
    M = np.stack([x, np.cross(d, x), d], 1)
    e = L * share
    m.lathe("ram", [(0.01, 40), (r * 0.8, 40), (r, 48), (r, e - 60), (r * 1.10, e - 58), (r * 1.10, e - 6), (r * 0.95, e), (rod + 2, e)], 28, M, a, smooth=40, cuts=(2, 6), **k)
    m.lathe("rod", [(rod, e - 4), (rod, L - 60)], 20, M, a, **k)
    for q, w in ((a, r * 0.72), (b, max(rod * 1.35, 34))):
        m.lathe("ram", [(w * 0.45, -w * 0.5), (w, -w * 0.5), (w, w * 0.5), (w * 0.45, w * 0.5)], 20, AY, q, smooth=35, **k)
    m.box("ram", (0, 0, 0), (r * 1.1, r * 0.7, 70), 6, M=M, at=a + d * 45, **k)
    m.box("ram", (0, 0, 0), (rod * 1.7, rod * 1.2, 80), 5, M=M, at=b - d * 55, **k)


def arm(m):
    k = dict(obj="Arm", dens=1.0)
    # the column
    m.lathe("dark", [(330, 1060), (330, 1090), (322, 1096), (246, 1096), (246, 1380), (286, 1384), (286, 1460), (270, 1470)], 44, at=(-750, 0, 0), smooth=35, cuts=(3, 4), **k)
    bolts(m, "steel", [(-750 + 294 * math.cos(q), 294 * math.sin(q), 1094) for q in np.arange(12) / 12 * TAU], 36, 22, np.eye(3), obj="Arm", dens=0.8)

    def taper(p):
        t = (p[..., 2:] - 1470) / 1330
        return np.concatenate([(p[..., :1] + 750) * (1 - 0.24 * t) - 750, p[..., 1:2] * (1 - 0.20 * t), p[..., 2:]], -1)
    m.box("red", (-750, 0, 2135), (430, 380, 1330), 14, seg=2, n=(1, 1, 6), deform=taper, **k)
    q = np.array([(-215, -300), (215, -300), (190, 40), (120, 118), (0, 146), (-120, 118), (-190, 40)], float)
    for s in (-1, 1):
        m.slab("red", q, [], 22, 3, lambda p, h, s=s: np.column_stack([p[:, 0] - 750, s * 152 + h, p[:, 1] + 3000]) if s < 0 else np.column_stack([-p[:, 0] - 750, s * 152 + h, p[:, 1] + 3000]) * [1, 1, 1], step=60, **k) if s < 0 else \
            m.slab("red", q, [], 22, 3, lambda p, h: np.column_stack([-750 - p[:, 0], 152 + h, p[:, 1] + 3000]), step=60, **k)
        m.lathe("steel", [(0.01, 0), (52, 0), (60, 6), (60, 22), (54, 30), (0.01, 30)], 28, rot((1, 0, 0), -90 * s), PIV + V3(0, s * 163, 0), smooth=30, **k)
    # the three sections, one in the other
    for part, d0, d1, w, h in (("red", -260, 3000, 250, 330), ("yellow", 2700, 4400, 200, 272), ("red3", 4100, 5860, 150, 212)):
        m.box(part, (0, 0, 0), (d1 - d0, w, h), 13, M=MA, at=on_arm((d0 + d1) / 2, 0, 0), seg=2, n=(8, 1, 1), **k)
    for part, d, w, h, t in (("red", 2972, 282, 362, 64), ("yellow", 4376, 228, 300, 54)):
        m.box(part, (0, 0, 0), (t, w, h), 6, M=MA, at=on_arm(d, 0, 0), seg=2, **k)
        for s in (-1, 1):
            m.box("wear", (0, 0, 0), (30, w * 0.62, 12), 2, M=MA, at=on_arm(d + t / 2 + 8, 0, s * (h / 2 - 20)), **k)
            bolts(m, "steel", [on_arm(d - 8, s * (w / 2 + 1), z) for z in (-h * 0.30, h * 0.30)], 26, 16, MA @ rot((1, 0, 0), -90 * s), obj="Arm", dens=0.8)
    # its nose: two cheeks, a lug, a shackle, the block
    for s in (-1, 1):
        o = np.array([(5690, -96), (5905, -152), (5985, -96), (5985, 60), (5930, 98), (5690, 98)], float)
        o = o if s < 0 else o[::-1] * [1, 1]
        m.slab("red3", o if s < 0 else o[::-1], [], 14, 3, (lambda p, h: (np.column_stack([p[:, 0], -82 + h * -1, p[:, 1]]) @ MA.T + PIV)) if s < 0 else (lambda p, h: (np.column_stack([p[:, 0], 82 - h, p[:, 1]]) @ MA.T + PIV)), step=50, **k)
    m.lathe("steel", [(0.01, -110), (24, -110), (26, -106), (26, 106), (24, 110), (0.01, 110)], 20, MA @ AY, on_arm(5935, 0, -10), smooth=35, **k)
    m.box("dark", (5050, 0, 3340), (96, 26, 90), 8, seg=2, **k)
    a = np.linspace(-0.25, PI + 0.25, 26)
    m.tube("steel", np.concatenate([[(5050, 46, 3324)], np.stack([5050 + 0 * a, 34 * np.cos(a), 3268 - 32 * np.sin(a)], 1), [(5050, -46 + 12, 3324)]])[1:-1], 9.0, 12, **k)
    for s in (-1, 1):
        m.tube("steel", [(5050, s * 33, 3282), (5050, s * 31, 3305), (5050, s * 30, 3326)], [9, 9, 11], 12, **k)
    m.lathe("steel", [(0.01, -46), (15, -46), (16, -44), (16, -34), (9, -33), (9, 34), (13, 35), (13, 48), (0.01, 48)], 16, AY, (5050, 0, 3325), smooth=35, **k)
    t = np.linspace(0, TAU, 41)[:-1]
    o = np.stack([112 * np.cos(t), np.where(np.sin(t) > 0, 138, 116) * np.sin(t)], 1)
    for s in (-1, 1):
        m.slab("block", o, [], 9, 2.5, (lambda p, h: np.column_stack([p[:, 0], -26 - h, p[:, 1]]) + BLOCK) if s < 0 else (lambda p, h: np.column_stack([-p[:, 0], 26 + h, p[:, 1]]) + BLOCK), step=26, **k)
    m.lathe("sheave", [(112, -15), (113, -12), (GROOVE + 3, -5), (GROOVE, 0), (GROOVE + 3, 5), (113, 12), (112, 15)], 48, AY, BLOCK, smooth=50, **k)
    m.lathe("steel", [(0.01, -42), (18, -42), (20, -39), (20, 39), (18, 42), (0.01, 42)], 6, AY, BLOCK, smooth=25, **k)
    m.box("block", (0, 0, 126), (40, 44, 24), 5, at=BLOCK + V3(0, 0, 126), **k)
    # rams
    ram(m, (-485, 0, 1880), on_arm(1250, 0, -225), 66, 40, 0.60, **k)
    m.box("red", (-505, 0, 1880), (110, 150, 120), 8, **k)
    m.box("red", (0, 0, 0), (170, 110, 90), 6, M=MA, at=on_arm(1250, 0, -186), **k)
    ram(m, on_arm(150, 0, 214), on_arm(4290, 0, 196), 36, 20, 0.62, **k)
    m.box("yellow", (0, 0, 0), (60, 90, 110), 6, M=MA, at=on_arm(4290, 0, 170), **k)
    # hoses: four on the side, a slack loop where the arm slides
    g = rng(5)
    for i in range(4):
        z = 86 - 34 * i
        y = -(140 + 3 * (i % 2))
        w = lambda d, dz=0.0, dy=0.0: on_arm(d, y + dy, z + dz)      # noqa: E731
        P = [V3(-800 + 26 * i, -190, 1700), V3(-820 + 26 * i, -230, 2300), V3(-800 + 26 * i, -215, 2780), w(-120), w(120), w(900, g.normal(0, 5)), w(1700, g.normal(0, 6)), w(2500), w(2860), w(3060, -30, -30), w(3160, -120 - 16 * i, -52), w(3060, -215 - 18 * i, -46), w(2920, -226 - 16 * i, -30)]
        if i < 2:
            P = P[:9] + [w(3080, -20, -34), w(3330, -150, -60), w(3700, -60, -30), w(4000, -20, 14), w(4260, 0, 16)]
        m.tube("hose", spline(np.array(P), 112), 10.5, 7, obj="Arm", dens=0.8)
    for d in (300, 1100, 1900, 2700):
        m.box("dark", (0, 0, 0), (34, 34, 150), 3, M=MA, at=on_arm(d, -140, 35), **k)
    # the work light under the second section
    L = on_arm(3420, -40, -176)
    MW = MA @ rot((0, 1, 0), 62)
    m.box("dark", (0, 0, 0), (52, 170, 120), 10, M=MW, at=L, seg=2, **k)
    m.box("glass", (0, 0, 0), (6, 150, 100), 2, M=MW, at=L + MW @ V3(27, 0, 0), obj="Lamp", dens=1.0)
    m.box("dark", (0, 0, 0), (40, 190, 8), 2, M=MA, at=on_arm(3420, -40, -140), **k)
    # the levers on the column's side
    m.box("dark", (-750, -300, 1830), (330, 130, 110), 6, seg=2, **k)
    m.box("dark", (-750, -215, 1800), (120, 90, 70), 4, **k)
    for i in range(6):
        x = -885 + 54 * i
        a = math.radians((8, -6, 3, 14, -3, 5)[i])
        m.tube("steel", [(x, -300, 1880), (x + 20 * math.sin(a), -300 - 90 * math.sin(a), 1880 + 100), (x + 30 * math.sin(a), -300 - 150 * math.sin(a), 2050)], 6, 8, **k)
        m.lathe("knob", [(0.01, 0), (12, 2), (18, 14), (16, 30), (8, 38), (0.01, 40)], 14, at=(x + 30 * math.sin(a), -300 - 150 * math.sin(a), 2042), smooth=60, **k)
    # the winch on the deck, its cable, the wheel that leads it up
    W = V3(-1680, 0, 1480)
    for s in (-1, 1):
        q = np.array([(-300, -420), (300, -420), (240, 60), (130, 200), (-130, 200), (-240, 60)], float)
        m.slab("yellow", q, [], 16, 3, (lambda p, h: np.column_stack([p[:, 0], -290 - h, p[:, 1]]) + W) if s < 0 else (lambda p, h: np.column_stack([-p[:, 0], 290 + h, p[:, 1]]) + W), step=70, **k)
        m.lathe("dark", [(100, -7), (272, -7), (276, -3), (276, 3), (272, 7), (100, 7)], 48, AY, W + V3(0, s * 225, 0), smooth=30, cuts=(1, 4), **k)
    n = 38
    y = np.linspace(-212, 212, 4 * n + 1)
    r = 196 + 5.5 * np.abs(np.sin(PI * (y + 212) / 424 * n)) + 5 * sm(-60, 60, y + 40 * np.sin(y / 50))
    m.lathe("cable", np.stack([r, y], 1), 34, AY, W, smooth=70, **k)
    m.lathe("dark", [(0.01, 300), (92, 300), (112, 312), (112, 470), (96, 486), (0.01, 486)], 30, AY, W, smooth=35, cuts=(4,), **k)
    m.box("dark", (0, 0, 0), (170, 120, 210), 12, at=W + V3(0, -420, -120), **k)
    m.box("dark", (0, 0, 0), (640, 640, 26), 4, at=W + V3(0, 0, -408), **k)
    S = V3(-470, 178, 2560)
    m.lathe("sheave", [(104, -13), (105, -10), (92, -4), (90, 0), (92, 4), (105, 10), (104, 13)], 40, AY, S, smooth=50, **k)
    for s in (-1, 1):
        m.slab("dark", o * 0.92, [], 8, 2, (lambda p, h: np.column_stack([p[:, 0], -22 - h, p[:, 1]]) + S) if s < 0 else (lambda p, h: np.column_stack([-p[:, 0], 22 + h, p[:, 1]]) + S), step=30, **k)
    m.box("red", (-560, 178, 2560), (160, 40, 60), 5, **k)
    c = 5.0
    lead = [W + V3(150, 60, 158), S + V3(-60, 4, 76)] if False else None
    a1, a2 = np.linspace(math.radians(148), math.radians(92), 9), np.linspace(math.radians(94.6), 0.0, 15)
    top = np.stack([S[0] + (90 + c) * np.cos(a1), S[1] + 0 * a1, S[2] + (90 + c) * np.sin(a1)], 1)
    nose = np.stack([BLOCK[0] + (GROOVE + c) * np.cos(a2), 0 * a2, BLOCK[2] + (GROOVE + c) * np.sin(a2)], 1)
    P = np.concatenate([[W + V3(-20, 70, 206), W + V3(130, 78, 168)], top, [top[-1] + (nose[0] - top[-1]) * t for t in (0.02, 0.25, 0.5, 0.75, 0.98)], nose, [V3(BLOCK[0] + GROOVE + c, 0, 3085)]])
    m.tube("wire", P, c, 10, obj="Arm", dens=1.2)
    del lead


def side(z0, z1, x0, x1):
    return ((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0)


BAYS = ((-3300, -2380, 1070, 2640), (-4420, -3390, 1290, 2640), (-5440, -4510, 1070, 2640))
AXLES = (-3560, -4760)


def lorry(m, body):
    """m: what he can stand beside: the deck, the wall behind it, the open locker, the legs. body: the rest."""
    k = dict(obj="Rear", dens=1.0)
    f = dict(obj="Body", dens=1.0)
    lo = dict(obj="Body", dens=0.45)
    for s in (-1, 1):
        body.box("frame", (-2800, s * 430, 840), (5700, 80, 240), 5, n=(4, 1, 1), **lo)
    for x in (-100, -1500, -2300, -5300):
        body.box("frame", (x, 0, 840), (90, 800, 200), 5, **lo)
    # the deck behind the body
    m.box("deck", (-1165, 0, 1030), (2270, 2440, 60), 6, seg=2, n=(3, 3, 1), **k)
    for s in (-1, 1):
        m.box("red", (-1165, s * 1232, 965), (2270, 28, 170), 6, seg=2, n=(3, 1, 1), **k)
        body.box("frame", (-1700, s * 1010, 760), (1000, 330, 330), 16, seg=2, **lo)
    m.box("red", (-26, 0, 965), (28, 2440, 170), 6, seg=2, **k)
    m.box("board", (-60, 0, 600), (40, 2380, 200), 8, seg=2, n=(1, 6, 1), **k)
    for s in (-1, 1):
        body.box("frame", (-110, s * 560, 700), (60, 70, 330), 5, **lo)
        m.box("dark", (-34, s * 1000, 800), (60, 400, 120), 10, seg=2, **k)
        for i in range(3):
            m.lathe("lens%d" % i, [(52, 0), (52, 6), (46, 12), (30, 16), (0.01, 17)], 24, AX, (-4, s * (1000 + 120 - 120 * i), 800), smooth=60, **k)
    # the body: walls round the lockers
    body.box("red", (-3900, 0, 3010), (3220, 2500, 70), 24, seg=3, n=(4, 3, 1), obj="Body", dens=0.6)
    m.box("red", (-2314, 0, 2020), (28, 2500, 1960), 8, seg=2, n=(1, 3, 3), **k)
    m.box("alu", (-2294, 0, 1960), (20, 1180, 1560), 4, seg=2, **k)
    for s in (-1, 1):
        m.box("dark", (-2286, s * 612, 1960), (30, 44, 1620), 6, **k)
        m.box("rail", (-2262, s * 760, 2000), (26, 26, 900), 12, seg=3, **k)
        for z in (1590, 2410):
            m.box("rail", (-2282, s * 760, z), (40, 26, 26), 8, seg=2, **k)
    m.box("dark", (-2284, 0, 2770), (34, 1270, 60), 6, **k)
    m.box("dark", (-2274, 0, 1210), (30, 180, 34), 6, **k)
    for s in (-1, 1):
        y = s * 1236
        body.box("red", (-3900, y, 2820), (3200, 28, 350), 8, seg=2, n=(4, 1, 1), **f)
        for x0, x1 in ((-2380, -2300), (-3390, -3300), (-4510, -4420), (-5500, -5440)):
            body.box("red", ((x0 + x1) / 2, y, 1850), (x1 - x0, 28, 1590), 5, seg=2, **f)
        for x0, x1 in ((-2960, -2300), (-5500, -5360)):
            body.box("red", ((x0 + x1) / 2, y, 925), (x1 - x0, 28, 290), 6, seg=2, **f)
        body.box("red", (-3905, y, 1180), (1030, 28, 220), 6, seg=2, **f)
        for i, (x0, x1, z0, z1) in enumerate(BAYS):
            if s > 0 and i == 0:
                continue
            body.box("alu", ((x0 + x1) / 2, s * 1218, (z0 + z1) / 2), (x1 - x0 + 10, 16, z1 - z0 + 10), 2, **f)
            body.box("dark", ((x0 + x1) / 2, s * 1232, z0 + 34), (x1 - x0 - 30, 22, 30), 6, **f)
        for x in AXLES:                                              # the wheels, two and two
            for d in (0, 300):
                p = [(300, -120), (430, -132), (492, -118), (508, -80), (510, 0), (508, 80), (492, 118), (430, 132), (300, 120)]
                body.lathe("tyre", p, 40, rot((1, 0, 0), -90 * s), (x, s * (1090 - d), 510), smooth=55, cuts=(3, 5) if d == 0 else (), obj="Body", dens=0.9 if d == 0 else 0.3)
            body.lathe("rim", [(300, 118), (296, 60), (250, 40), (170, 56), (150, 110), (90, 124), (84, 150), (0.01, 152)], 40, rot((1, 0, 0), -90 * s), (x, s * 1090, 510), smooth=40, **f)
            bolts(body, "steel", [(x + 205 * math.cos(q), s * 1144, 510 + 205 * math.sin(q)) for q in np.arange(10) / 10 * TAU], 30, 20, rot((1, 0, 0), -90 * s), obj="Body", dens=0.7)
            q = np.linspace(math.radians(12), math.radians(168), 17)
            o = np.stack([x + 590 * np.cos(q), 510 + 560 * np.sin(q)], 1)
            P = np.stack([np.stack([o[:, 0], 0 * q + s * w, o[:, 1]], 1) for w in (780, 1240)], 1)
            for up in (0, 1):
                off = np.array([0, 0, 8.0 * up])
                body.grid("dark", P + off, np.stack([np.stack([560 * q, 0 * q], 1), np.stack([560 * q, 0 * q + 460], 1)], 1), flip=bool(up) ^ (s > 0), obj="Body", dens=0.5)
    # the open locker
    x0, x1, z0, z1 = BAYS[0]
    c = (x0 + x1) / 2
    for p, a, b in (("inside", (c, 520, (z0 + z1) / 2), (x1 - x0, 20, z1 - z0)), ("inside", (x0 - 8, 870, (z0 + z1) / 2), (16, 700, z1 - z0)), ("inside", (x1 + 8, 870, (z0 + z1) / 2), (16, 700, z1 - z0)),
                    ("inside", (c, 870, z0 - 8), (x1 - x0, 700, 16)), ("inside", (c, 870, z1 + 8), (x1 - x0, 700, 16)), ("shelf", (c, 860, 1560), (x1 - x0 - 6, 640, 26)), ("shelf", (c, 860, 2080), (x1 - x0 - 6, 640, 26))):
        m.box(p, a, b, 3, n=(2, 2, 2), **k)
    m.lathe("alu", [(0.01, x0 + 10), (62, x0 + 10), (62, x1 - 10), (0.01, x1 - 10)], 20, AX, (0, 1130, 2590), smooth=35, **k)
    g = rng(9)
    for (x, y, z, a, b, h), p in (((-2620, 900, 1070, 420, 330, 250), "crate1"), ((-3070, 890, 1070, 380, 300, 330), "crate2"), ((-3060, 900, 1573, 400, 330, 240), "crate1"), ((-3110, 880, 2093, 330, 300, 200), "crate3")):
        m.box(p, (x, y, z + h / 2 + 2), (a, b, h), 14, M=rot((0, 0, 1), g.uniform(-5, 5)), seg=2, **k)
        m.box(p, (x, y, z + h + 8), (a + 16, b + 16, 26), 6, M=rot((0, 0, 1), g.uniform(-5, 5)), seg=2, **k)
    for x, z, r, w in ((-2560, 1573 + 150, 150, 72), (-2660, 1573 + 146, 146, 72), (-2540, 2093 + 140, 140, 66)):      # rolled hoses that stand
        m.lathe("roll", [(r * 0.16, -w / 2), (r * 0.96, -w / 2), (r, -w / 2 + 6), (r, w / 2 - 6), (r * 0.96, w / 2), (r * 0.16, w / 2)], 36, AX @ rot((0, 0, 1), 8) if False else rot((0, 0, 1), g.uniform(-9, 9)) @ AX, (x, 930, z), smooth=40, cuts=(1, 4), **k)
    for x in (-2700, -2850):
        m.lathe("bottle", [(0.01, 0), (66, 0), (72, 8), (72, 330), (60, 372), (24, 392), (20, 420), (0.01, 422)], 24, at=(x, 1000, 2093), smooth=45, cuts=(2,), **k)
        m.box("dark", (x, 1000, 2093 + 440), (30, 90, 34), 8, **k)
    q = np.linspace(0, TAU * 5, 150)
    m.tube("line", np.stack([-2860 + (118 + 5 * np.sin(q * 3.1)) * np.cos(q), 900 + (84 + 5 * np.cos(q * 2.3)) * np.sin(q), 1592 + 11 * q / TAU + 7 * np.sin(q * 1.7)], 1), 9, 7, **k)
    # legs that keep it from tipping, on wood
    m.box("yellow", (-1000, 0, 720), (190, 3700, 200), 8, seg=2, n=(1, 5, 1), **k)
    for s in (-1, 1):
        m.box("yellow", (-1000, s * 1900, 900), (170, 170, 780), 8, seg=2, **k)
        m.lathe("rod", [(46, 150), (46, 520)], 22, at=(-1000, s * 1900, 0), **k)
        m.lathe("dark", [(0.01, 116), (190, 116), (196, 122), (196, 134), (186, 142), (80, 152), (60, 190), (0.01, 192)], 32, at=(-1000, s * 1900, 0), smooth=35, **k)
        for i in range(3):
            m.box("timber", (-1000 + g.normal(0, 8), s * 1900 + (i - 1) * 205 + g.normal(0, 4), 86), (640 + g.normal(0, 14), 198, 56), 5, M=rot((0, 0, 1), g.normal(0, 1.4)), seg=2, **k)
            m.box("timber", (-1000 + (i - 1) * 215 + g.normal(0, 6), s * 1900 + g.normal(0, 8), 29), (200, 660 + g.normal(0, 14), 56), 5, M=rot((0, 0, 1), g.normal(0, 1.4)), seg=2, **k)
    # two blue lamps, the cab
    for s in (-1, 1):
        m.lathe("dark", [(100, 3040), (100, 3062), (92, 3070), (0.01, 3070)], 28, at=(-2460, s * 1080, 0), smooth=35, **k)
        m.lathe("blue", [(88, 3068), (88, 3150), (74, 3178), (40, 3192), (0.01, 3194)], 28, at=(-2460, s * 1080, 0), smooth=60, **k)

    def nose(p):
        t = sm(1500, 2900, p[..., 2:])
        return np.concatenate([p[..., :1] + 260 * t * (p[..., :1] < -6300), p[..., 1:2] * (1 - 0.05 * t), p[..., 2:]], -1)
    body.box("cab", (-6320, 0, 1830), (1420, 2420, 1980), 110, seg=4, n=(3, 3, 4), deform=nose, obj="Body", dens=0.55)
    for s in (-1, 1):
        body.lathe("tyre", [(300, -140), (430, -150), (492, -130), (508, -80), (508, 80), (492, 130), (430, 150), (300, 140)], 36, rot((1, 0, 0), -90 * s), (-6340, s * 1060, 510), smooth=55, obj="Body", dens=0.5)
        body.lathe("rim", [(300, 130), (290, 60), (200, 30), (120, 60), (0.01, 70)], 30, rot((1, 0, 0), -90 * s), (-6340, s * 1060, 510), smooth=40, obj="Body", dens=0.5)


# ------------------------------------------------------------------ paint
def lettering(px, w, h, *lines):
    im = np.zeros((int(h * px), int(w * px)), F)
    for text, x, y, size, face in lines:
        words(im, px, text, x, y, size, FIRA % face, "ms", gap=size * 0.02)
    return im


def weather(A, seed, up=1.0):
    """Rain and mud over all of it."""
    p, n = A.p, A.n
    n1, n2 = fbm(p, 300, seed), fbm(p * np.array([1, 1, 0.10], F), 30, seed + 1)
    A.lay(sm(0.62, 0.15, A.ao) * 0.72, (0.040, 0.034, 0.028), 0.90, 0.0)
    A.lay(np.clip(0.10 + 0.24 * sm(-0.1, 0.6, n2) * (np.abs(n[:, 2]) < 0.6), 0, 1) * 0.9, (0.075, 0.066, 0.054), 0.86, 0.0)
    A.lay(np.clip(sm(0.55, 0.95, n[:, 2]) * (0.40 + 0.45 * n1), 0, 0.75) * up, (0.098, 0.086, 0.068), 0.92, 0.0)


def steel(A, mask, seed, tone=(0.150, 0.145, 0.138), rust=0.35, metal=0.7, rough=0.55):
    p = A.p
    n2, n3 = fbm(p, 30, seed), fbm(p, 6, seed + 1, 3)
    on = mask.astype(F)
    A.lay(on, tone, rough, metal)
    A.lay(on * sm(0.55 - rust, 1.0 - rust, 0.5 + 0.5 * n2 + 0.35 * n3), (0.105, 0.052, 0.027), 0.90, 0.1)
    A.h += 0.05 * on * n3


def paint_arm(A):
    p, n = A.p, A.n
    edge = edges(A)
    q = (p - PIV.astype(F)) @ MA.astype(F)                              # along the arm, across it, up
    n3 = fbm(p, 5.5, 3, 3)
    A.lay(np.ones(A.k, F), (0.05, 0.05, 0.05), 0.8, 0.0)
    steel(A, A.on("steel", "dark", "sheave", "block"), 11, (0.060, 0.058, 0.056), 0.30, 0.4, 0.62)
    coat(A, A.on("dark"), (0.022, 0.023, 0.025), 14, edge, 0.05, rough=0.72, rust=0.3)
    coat(A, A.on("block"), YELLOW, 15, edge, 0.16)
    steel(A, A.on("steel"), 12, (0.235, 0.230, 0.220), 0.25, 0.8, 0.48)
    g = A.on("sheave")
    steel(A, g, 13, (0.170, 0.165, 0.158), 0.30, 0.8, 0.50)
    red, yel = A.on("red", "red3"), A.on("yellow")
    # each section is drawn into the one before it and scraped along by it; the first one and the column only have what hit them
    slide = A.on("yellow") * (q[:, 0] > 2600) * sm(4500, 2900, q[:, 0]) + A.on("red3") * sm(5800, 4300, q[:, 0])
    line = scrapes(q, 21, 0.10 + 0.55 * slide) * (slide > 0)
    knock = scrapes(p[:, [0, 2, 1]] @ rot((0, 0, 1), 24).astype(F), 25, 0.45 * places(p, 27, 260, 0.05), 160.0, 3.0)
    coat(A, red, RED, 31, edge, 0.045, np.maximum(line, knock))
    coat(A, yel, YELLOW, 41, edge, 0.055, np.maximum(line, knock))
    # figures, put on with a stencil
    px = 1.2
    im = lettering(px, 3000, 300, ("HR 2", 520, 208, 190, "Bold"), ("SWL 2000 kg", 1580, 172, 100, "SemiBold"), ("2.4 m", 2560, 172, 100, "SemiBold"))
    im2 = lettering(px, 1300, 240, ("1200 kg", 420, 150, 92, "SemiBold"), ("3.6 m", 1010, 150, 92, "SemiBold"))
    im3 = lettering(px, 1300, 200, ("1000 kg", 380, 128, 78, "SemiBold"), ("5.1 m", 950, 128, 78, "SemiBold"))
    for part, pic, d0, d1, h, w in (("red", im, 60, 2900, 330, 3000), ("yellow", im2, 3060, 4340, 272, 1300), ("red3", im3, 4440, 5680, 212, 1300)):
        flat = A.on(part) & (np.abs(n @ MA[:, 1].astype(F)) > 0.9) & (q[:, 0] > d0) & (q[:, 0] < d1) & (np.abs(q[:, 2]) < h / 2)
        s = np.where(n[:, 1] > 0, -1.0, 1.0)                             # on either side it reads from left to right
        u = np.where(s > 0, q[:, 0] - d0, d1 - q[:, 0])
        ink = read(pic, px, u, pic.shape[0] / px / 2 - q[:, 2]) * flat
        A.lay(ink * sm(0.75, 0.45, 0.5 + 0.45 * fbm(p, 18, 51) + 0.4 * n3 - 0.05), WHITE if part != "yellow" else (0.020, 0.019, 0.018), 0.70, 0.0)
    ro = A.on("rod")
    A.lay(ro, (0.42, 0.42, 0.41), 0.28, 1.0)
    A.lay(ro * sm(0.2, 0.7, fbm(p * np.array([0.12, 1, 1], F), 12, 61)), (0.170, 0.160, 0.140), 0.55, 0.4)
    coat(A, A.on("ram"), (0.024, 0.025, 0.027), 62, edge, 0.04, rough=0.66, rust=0.3)
    h = A.on("hose")
    A.lay(h, (0.020, 0.020, 0.021), 0.74, 0.0)
    A.h += h * 0.12 * np.sin(A.l[:, 0] * 1.4) * 0.5
    A.lay(h * sm(0.1, 0.6, fbm(p, 40, 63)), (0.060, 0.056, 0.050), 0.88)
    A.lay(A.on("wear"), (0.30, 0.29, 0.25), 0.8, 0.0)
    A.lay(A.on("knob"), (0.018, 0.018, 0.019), 0.55, 0.0)
    c = A.on("cable")
    A.lay(c, (0.105, 0.100, 0.094), 0.55, 0.7)
    lay_ = np.sin((A.l[:, 0] * 200 / 2.2 + A.l[:, 2] * 0.5) * 1.0)
    A.h += c * 0.18 * lay_
    A.lay(c * sm(0.1, -0.9, np.cos(PI * 2 * (A.l[:, 2] + 212) / 424 * 38)) * 0.6, (0.020, 0.018, 0.016), 0.9, 0.0)
    w = A.on("wire")
    A.lay(w, (0.135, 0.130, 0.122), 0.50, 0.8)
    A.h += w * 0.35 * np.sin(A.l[:, 1] * 6 + A.l[:, 0] * TAU / 58.0)
    A.lay(w * sm(0.2, -0.8, np.sin(A.l[:, 1] * 6 + A.l[:, 0] * TAU / 58.0)) * 0.7, (0.030, 0.026, 0.022), 0.9, 0.1)
    # welds along the plates of the arm, grease where it slides
    seam = (red | yel) & (np.abs(np.abs(q[:, 1]) - np.where(A.on("yellow"), 92, np.where(A.on("red3"), 67, 117))) < 3.5) & (np.abs(n @ MA[:, 2].astype(F)) > 0.8)
    A.h += seam * (0.7 + 0.35 * np.sin(q[:, 0] / 1.9))
    n6 = fbm(q * np.array([0.12, 1, 1], F), 34, 71)
    A.lay(np.clip(slide * (0.30 + 1.2 * n6), 0, 0.62), (0.034, 0.029, 0.022), 0.56, 0.0)
    for d, part in ((3004, "yellow"), (4403, "red3")):                 # what the collar's edge has pushed together
        A.lay(A.on(part) * (q[:, 0] > 2600) * sm(60, 4, q[:, 0] - d + 60 * n6) * 0.9, (0.022, 0.019, 0.015), 0.60, 0.0)
    A.h += 0.03 * n3 + 0.05 * fbm(p, 24, 72)
    weather(A, 81)
    mud(A, 84, 230.0, 0.55, 1060.0)
    gl = A.on("glass")
    A.lay(gl, (0.55, 0.55, 0.52), 0.35, 0.0)
    A.lay(gl * (np.abs((A.l[:, 1] + 75) % 25 - 12.5) > 10.6), (0.05, 0.05, 0.05), 0.5)


def paint_lorry(A):
    p, n = A.p, A.n
    edge = edges(A)
    x, y, z = p.T
    n2, n3 = fbm(p, 40, 2), fbm(p, 6.5, 3, 3)
    A.lay(np.ones(A.k, F), (0.030, 0.030, 0.031), 0.8, 0.0)
    level = np.stack([x + y, z, x - y], 1).astype(F)                    # scrapes along the lorry: a wall, a gate, crates handed in and out
    coat(A, A.on("frame", "dark"), (0.024, 0.025, 0.027), 5, edge, 0.04, rough=0.78, rust=0.35)
    r = A.on("red", "cab")
    hurt = scrapes(level, 61, 0.50 * places(p, 63, 420, 0.06), 520.0, 5.0) * sm(2600, 1700, z)
    coat(A, r, RED, 7, edge, 0.022, hurt, 0.52, 0.22)
    # squares that throw the light back, yellow and blue: along the upper edge of the sides and beside the shutter at the back
    side_ = A.on("red") & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) > 1200)
    back = A.on("red") & (n[:, 0] > 0.9) & (x > -2310) & (x < -2290)
    tile = np.zeros(A.k, F) - 1
    k = side_ & (z > 2672) & (z < 2972)
    tile[k] = (np.floor((x[k] + 5500) / 300)) % 2
    k = side_ & (z < 1070) & (z > 780) & (x < -2300)
    tile[k] = (np.floor((x[k] + 5500) / 300) + 1) % 2
    k = back & (np.abs(y) > 800) & (z > 1070) & (z < 2870)
    tile[k] = (np.floor((z[k] - 1070) / 300) + (np.abs(y[k]) > 1100)) % 2
    k = A.on("red") & (np.abs(n[:, 1]) > 0.9) & (x > -2290) & (z > 890)
    tile[k] = (np.floor((x[k] + 5500) / 170)) % 2
    keep = 1 - np.maximum(hurt, flakes(p + 5 * n3[:, None], 67, 21.0, 0.0012 + 0.55 * places(p, 68, 150, 0.012) + 0.55 * edge * sm(-0.1, 0.3, n2)))
    cell = 0.5 + 0.5 * np.cos(x * 0.9 + z * 0.52) * np.cos(z * 1.04 + y * 0.9)
    A.lay((tile >= 0) * (1 - keep) * np.clip(0.75 + 0.8 * n2, 0, 1), (0.135, 0.120, 0.105), 0.88, 0.0)                    # glue, and what stuck to it
    for v, c in ((0, YELLOW), (1, BLUE)):
        m = (np.abs(tile - v) < 0.1) * keep
        A.lay(m, tuple(q * 0.92 for q in c), 0.46, 0.0)
        A.lay(m * cell * 0.25, tuple(min(1.0, q * 1.5 + 0.02) for q in c), 0.40, 0.0)
    b = A.on("board")
    A.lay(b, (0.42, 0.31, 0.02), 0.5, 0.0)
    A.lay(b * (((y * np.sign(y) + z) / 210) % 1 < 0.5), (0.28, 0.018, 0.014), 0.5, 0.0)
    # shutters: slats of aluminium
    a = A.on("alu")
    A.lay(a, (0.250, 0.250, 0.245), 0.52, 0.65)
    t = (z / 52.0) % 1
    A.h += a * 2.2 * (np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) - 0.5)
    A.lay(a * sm(0.10, 0.02, np.minimum(t, 1 - t)), (0.030, 0.029, 0.028), 0.9, 0.0)
    A.lay(a * sm(0.0, 0.6, n2) * 0.5, (0.140, 0.136, 0.126), 0.75, 0.3)
    px = 0.8
    im = lettering(px, 1300, 260, ("RESCUE", 650, 200, 200, "Bold"))
    q = back & (z > 2790) & (np.abs(y) < 640)
    A.lay(read(im, px, y + 650, 2985 - z + 10) * q * keep if False else read(im, px, y + 650, 3010 - z) * q * keep, WHITE, 0.5, 0.0)
    im = lettering(px, 1040, 230, ("HR 2", 520, 180, 190, "Bold"))
    q = A.on("red") & (np.abs(n[:, 1]) > 0.9) & (np.abs(y) > 1200) & (np.abs(x + 3905) < 515) & (z > 1070) & (z < 1290)
    A.lay(read(im, px, np.where(y > 0, -(x + 3905), x + 3905) + 520, 1292 - z) * q * keep, WHITE, 0.5, 0.0)
    d = A.on("deck") & (n[:, 2] > 0.5)
    steel(A, A.on("deck"), 21, (0.115, 0.112, 0.108), 0.22, 0.6, 0.62)
    u, v = (x + y) / 38.0, (x - y) / 38.0
    bar = np.where((np.floor(u) + np.floor(v)) % 2 == 0, sm(0.32, 0.18, np.abs((u % 1) - 0.5)) * sm(0.48, 0.38, np.abs((v % 1) - 0.5)), sm(0.32, 0.18, np.abs((v % 1) - 0.5)) * sm(0.48, 0.38, np.abs((u % 1) - 0.5)))
    A.h += d * bar * 1.1
    A.lay(d * bar * 0.5, (0.230, 0.226, 0.215), 0.45, 0.8)
    coat(A, A.on("yellow"), YELLOW, 33, edge, 0.06, scrapes(np.stack([z, x, y], 1), 71, 0.5 * places(p, 73, 240, 0.08), 300.0, 4.0))
    ro = A.on("rod")
    A.lay(ro, (0.40, 0.40, 0.39), 0.30, 1.0)
    coat(A, A.on("rail"), YELLOW, 35, np.maximum(edge * 0.5, 0.62 * sm(500, 80, np.abs(z - 1850))), 0.08)
    steel(A, A.on("steel"), 36, (0.200, 0.195, 0.188), 0.30, 0.7, 0.52)
    steel(A, A.on("rim"), 37, (0.180, 0.178, 0.172), 0.22, 0.5, 0.60)
    ty = A.on("tyre")
    A.lay(ty, (0.022, 0.021, 0.021), 0.90, 0.0)
    rr = np.hypot(x - np.select([np.abs(x - q_) < 520 for q_ in (*AXLES, -6340)], (*AXLES, -6340), 0), z - 510)
    th = np.arctan2(z - 510, x - np.select([np.abs(x - q_) < 520 for q_ in (*AXLES, -6340)], (*AXLES, -6340), 0))
    tread = ty & (rr > 496)
    A.h -= tread * 5.0 * np.maximum(sm(0.42, 0.47, np.abs(((np.abs(y) / 62.0) % 1) - 0.5)), sm(0.40, 0.46, np.abs(((th * 510 / 46.0 + 0.6 * np.sin(y / 30.0)) % 1) - 0.5)))
    # inside the locker
    i = A.on("inside", "shelf")
    A.lay(i, (0.270, 0.268, 0.258), 0.60, 0.3)
    A.lay(i * sm(0.0, 0.6, n2 + 0.3 * n3) * 0.5, (0.120, 0.112, 0.100), 0.85, 0.1)
    for part, c in (("crate1", (0.018, 0.045, 0.120)), ("crate2", (0.110, 0.108, 0.100)), ("crate3", (0.170, 0.050, 0.012))):
        A.lay(A.on(part), c, 0.66, 0.0)
        A.lay(A.on(part) * sm(0.1, 0.7, n2 + 0.5 * n3) * 0.4, tuple(q_ * 0.5 + 0.05 for q_ in c), 0.85)
    ho = A.on("roll")
    A.lay(ho, (0.260, 0.175, 0.055), 0.86, 0.0)
    A.lay(ho * (np.abs(((np.hypot(A.l[:, 1], 0) / 9.0) % 1) - 0.5) > 0.40), (0.060, 0.042, 0.020), 0.95)
    A.lay(A.on("bottle"), (0.250, 0.016, 0.012), 0.45, 0.0)
    A.lay(A.on("bottle") & (np.abs(z - 2270) < 60), (0.42, 0.41, 0.38), 0.6)
    A.lay(A.on("line"), (0.300, 0.290, 0.250), 0.92, 0.0)
    A.h += A.on("line") * 0.6 * np.sin(A.l[:, 1] * 5 + A.l[:, 0] * 0.6)
    # timber
    w = A.on("timber")
    g = fbm(A.l * np.where((np.abs(A.l[:, :1]) >= 0), 1, 1) * np.array([0.05, 1, 1], F), 16, 41, 4)
    A.lay(w, (0.200, 0.130, 0.070), 0.90, 0.0)
    A.lay(w * sm(-0.1, 0.5, g), (0.105, 0.066, 0.036), 0.92)
    A.h += w * 0.5 * g
    # the cab: glass where windows are
    c = A.on("cab")
    win = c & (z > 1950) & (z < 2660) & (((np.abs(n[:, 1]) > 0.7) & (x > -6800) & (x < -6000)) | (n[:, 0] < -0.6) & (np.abs(y) < 1080))
    A.lay(win, (0.012, 0.014, 0.016), 0.18, 0.0)
    A.h -= win * 3.0
    for q_, colour in enumerate(((0.35, 0.010, 0.008), (0.42, 0.16, 0.010), (0.40, 0.39, 0.36))):
        A.lay(A.on("lens%d" % q_), colour, 0.30, 0.0)
        A.h += A.on("lens%d" % q_) * 0.5 * np.sin(y / 1.9) * np.sin(z / 1.9)
    A.lay(A.on("blue"), (0.008, 0.050, 0.330), 0.22, 0.0)
    A.h += 0.03 * n3
    weather(A, 91)
    mud(A, 95, 900.0, 1.0)
    deck = A.on("deck") & (n[:, 2] > 0.5)
    A.lay(deck * np.clip(0.45 + 1.1 * fbm(p, 380, 97, 3), 0, 0.8) * (1 - 0.6 * bar), (0.105, 0.088, 0.064), 0.93, 0.0)     # trodden in


def build():
    a, b, c = G.Mesh(), G.Mesh(), G.Mesh()
    arm(a)
    lorry(b, c)
    A = bake("Arm", a, paint_arm, 4096, 2048, rays=24, far=140.0, near=(b,))
    B = bake("Rear", b, paint_lorry, 4096, 2048, rays=24, far=200.0, near=(a, c))
    C = bake("Body", c, paint_lorry, 4096, 2048, rays=24, far=200.0, near=(b,))
    boxes = [((-1150, 0, 1030), (2340, 2500, 70)), ((-3900, 0, 1910), (3220, 2500, 2270)), ((-6320, 0, 1700), (1420, 2420, 2250)), ((-750, 0, 1990), (560, 560, 1900)), ((-1680, -40, 1480), (640, 760, 900)),
             ((-1000, 0, 720), (190, 3700, 200)), ((-1000, 1900, 640), (420, 420, 1280)), ((-1000, -1900, 640), (420, 420, 1280)), (on_arm(1370, 0, -20), (3260, 300, 440), MA), (on_arm(4450, 0, 0), (2950, 200, 280), MA),
             ((5050, 0, 3150), (240, 90, 420)), ((-4000, 1100, 520), (2700, 330, 1040)), ((-4000, -1100, 520), (2700, 330, 1040)), ((-60, 0, 700), (110, 2400, 420))]
    write("Boom", [(A, "Arm", "Arm"), (A, "Lamp", "Lamp"), (B, "Rear", "Rear"), (C, "Body", "Body")], boxes)


if __name__ == "__main__":
    build()
