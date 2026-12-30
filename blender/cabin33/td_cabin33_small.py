"""THE DROP - mission 3.3 "Finding Lena": what is painted as a whole. The stove with its pipe, the kettle, the bedding and the things on the shelf (set Inside, which td_cabin33_build.py puts into the cabin);
the slate, the white post, a jar, a float, the stopwatch, the helmet and the plate (set Small); the frozen jumper and the net (set Cloth).
td_cabin33_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, unit
from td_pool28_notes import pencil
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Cabin33_"
IN = "_Inside"                                                       # its origin: the cabin's floor at x 0, y -5 of the mission


# ------------------------------------------------------------------ inside
STOVE = V3(2350, -1300, 0)                                           # in the frame of IN: Unreal's (2.35, -3.70); it looks to the south, which is +y here
PIPE = V3(2350, -1500, 0)


def stove(m, o=IN):
    """A box stove of cast iron, 0.42 wide, 0.56 deep, its top at 0.66; three slots in the door with the fire behind them. The pipe goes up through the roof and ends 5.45 above the river's zero."""
    k = dict(obj=o)
    at = STOVE
    M = np.eye(3)
    f = 280.0                                                        # its front
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.lathe("iron", [(15, 0), (17, 6), (13, 20), (15, 90), (23, 150)], 14, M, at + [sx * 165, sy * 225, 0], dens=0.8, **k)
    m.box("iron", at + [0, 0, 385], (400, 540, 470), 16.0, M, seg=3, n=(7, 9, 8), dens=1.0, skip=("y",), deform=lambda P: P + np.stack([0.010 * (P[..., 0] - at[0]) * np.cos((P[..., 2] - 385) / 150), 0 * P[..., 0], 0 * P[..., 0]], -1), **k)
    m.box("iron", at + [0, 0, 148], (440, 580, 18), 6.0, M, seg=2, n=(6, 8, 1), dens=0.8, **k)
    m.box("iron", at + [0, -4, 632], (456, 600, 22), 7.0, M, seg=2, n=(8, 10, 1), dens=1.3, **k)
    for y in (-60, 130):                                             # the rings on its top
        m.lathe("ring", [(0.01, 648), (22, 648), (24, 647), (26, 648), (62, 648), (64, 646.6), (66, 648), (92, 648), (94, 646.4), (96, 645), (97, 642)], 40, M, at + [0, y, 0], dens=1.3, cuts=(4, 7), **k)
    # the front: a frame, a door with three slots, a drawer for the ash
    bend = lambda P, h: np.column_stack([at[0] + P[:, 0], at[1] + f - 12 + h, P[:, 1]])      # noqa: E731
    rect = lambda x, z, w, h, r=6.0, n=5: np.concatenate([[(x + sx * (w / 2 - r) + r * math.cos(a), z + sz * (h / 2 - r) + r * math.sin(a)) for a in np.linspace(q, q + PI / 2, n)] for (sx, sz), q in zip(((1, 1), (-1, 1), (-1, -1), (1, -1)), (0, PI / 2, PI, 1.5 * PI))])      # noqa: E731
    m.slab("iron", rect(0, 390, 396, 466, 14), [rect(0, 430, 236, 226, 8)[::-1], rect(0, 232, 250, 88, 6)[::-1]], 20, 3.0, lambda P, h: bend(P, h) - [0, 6, 0], step=14, dens=1.0, **k)
    slots = [rect(0, 380 + 34 * i, 150, 13, 6)[::-1] for i in range(3)]
    m.slab("door", rect(0, 430, 262, 252, 16), slots, 14, 3.0, lambda P, h: bend(P, h) + [0, 12, 0], step=11, dens=1.4, **k)
    m.box("fire", at + [0, f - 34, 414], (200, 4, 110), 1.0, M, dens=0.2, skip=("x", "-x", "z", "-z", "-y"), **k)
    m.box("dark", at + [0, f - 44, 300], (262, 3, 330), 1.0, M, dens=0.2, skip=("x", "-x", "z", "-z", "-y"), **k)
    for z in (350, 510):
        m.lathe("iron", [(0.01, -20), (9, -20), (9, 20), (0.01, 20)], 14, M, at + [-137, f + 6, z], dens=1.0, **k)
    m.box("iron", at + [118, f + 12, 430], (54, 12, 22), 4.0, M, seg=2, dens=1.2, **k)
    m.lathe("coil", [(0.01, 0), (9, 0), (9.5, 6), (9.5, 78), (7, 84), (0.01, 85)], 16, rot((1, 0, 0), -90), at + [134, f + 14, 430], dens=1.3, wob=None, **k)
    m.box("door", at + [0, f - 4, 232], (240, 26, 80), 5.0, M, seg=2, n=(5, 1, 3), dens=1.2, **k)
    m.lathe("coil", [(5, 0), (5, 12), (13, 16), (15, 24), (10, 31), (0.01, 33)], 18, rot((1, 0, 0), -90), at + [0, f + 9, 232], dens=1.3, **k)
    # the pipe, in lengths that sit in one another
    r = 60.0
    z = 640.0
    m.lathe("iron", [(82, 640), (82, 650), (66, 655), (66, 690), (63, 692)], 40, M, [PIPE[0], PIPE[1], 0], dens=0.9, cuts=(2,), **k)
    top = 3950.0
    for i, z1 in enumerate((1500, 2360, 3120, top)):
        z0 = z if i == 0 else z
        m.lathe("pipe", [(r + 1.5, z0), (r + 1.5, z0 + 45), (r, z0 + 48), (r, z0 + 200), (r, (z0 + z1) / 2), (r, z1 - 60), (r, z1)], 40, M, [PIPE[0], PIPE[1], 0], dens=0.85, smooth=60, **k)
        z = z1 - 45
    m.lathe("pipe", [(r - 4, top - 130), (r - 4, top - 1), (r, top)], 40, M, [PIPE[0], PIPE[1], 0], dens=0.3, smooth=60, **k)
    for a in range(3):
        t = math.radians(120 * a + 20)
        m.box("pipe", (0, 0, 0), (3, 18, 130), 1.0, rot((0, 0, 1), math.degrees(t)), at=V3(PIPE[0] + 58 * math.cos(t), PIPE[1] + 58 * math.sin(t), top + 40), dens=0.7, **k)
    m.lathe("pipe", [(104, top + 86), (106, top + 88), (60, top + 128), (0.01, top + 150)], 36, M, [PIPE[0], PIPE[1], 0], dens=0.8, **k)
    m.lathe("pipe", [(0.01, top + 147), (60, top + 125), (104, top + 86)], 36, M, [PIPE[0], PIPE[1], 0], dens=0.4, **k)
    m.lathe("collar", [(150, 2488), (150, 2492), (66, 2496), (64, 2505)][::-1], 40, M, [PIPE[0], PIPE[1], 0], dens=0.7, **k)                 # where it goes through the ceiling
    m.lathe("collar", [(170, 2760), (120, 2800), (72, 2850), (63, 2885)], 40, M, [PIPE[0], PIPE[1], 0], dens=0.7, smooth=60, **k)              # and through the roof


def kettle(m, o=IN):
    k = dict(obj=o)
    at = STOVE + [-30, 120, 648]
    m.lathe("enamel", [(0.01, 0), (78, 0), (92, 5), (98, 20), (99, 48), (92, 82), (74, 112), (50, 128), (46, 133), (46, 137)], 56, np.eye(3), at, dens=1.5, smooth=60, cuts=(2, 5), **k)
    m.lathe("enamel", [(48, 134), (49, 139), (30, 148), (8, 152), (6, 160), (11, 168), (9, 176), (0.01, 179)], 36, np.eye(3), at, dens=1.5, smooth=60, **k)
    t = math.radians(35)
    d = V3(math.cos(t), math.sin(t), 0)
    q = spline(np.array([d * 86 + [0, 0, 44], d * 122 + [0, 0, 62], d * 142 + [0, 0, 98], d * 166 + [0, 0, 122]]), 24)
    m.tube("enamel", q + at, np.interp(np.linspace(0, 1, 24), [0, 0.5, 1], [24, 15, 11]), 18, dens=1.4, **k)
    q = np.linspace(0.12, PI - 0.12, 40)
    m.tube("wire", np.outer(np.cos(q) * 84, d) + np.outer(110 + 112 * np.sin(q), V3(0, 0, 1)) + at, 3.6, 10, dens=1.2, **k)


def bedding(m, o=IN):
    """A thin mattress, a pillow and an army blanket over the bunk (Unreal: x -2.93 to -2.03, y -5.0 to -3.07)."""
    k = dict(obj=o)
    x0, x1, y0, y1 = -2925.0, -2040.0, -1925.0, -10.0                # here y is turned round: 0 is the foot in the south, -1925 the head in the north
    m.box("tick", ((x0 + x1) / 2, (y0 + y1) / 2, 412), (x1 - x0, y1 - y0, 95), 26.0, seg=3, n=(12, 26, 2), dens=0.8, deform=lambda P: P + np.stack([0 * P[..., 0], 0 * P[..., 0], 7 * fbm(P.reshape(-1, 3), 260, 4, 3).reshape(P.shape[:-1])], -1), **k)

    def cushion(P):
        c = V3(-2490, -1705, 492)
        q = (P - c) / V3(270, 165, 62)
        n = fbm(P, 90, 6, 3)
        return (np.abs(q[:, 0]) ** 3.0 + np.abs(q[:, 1]) ** 3.0 + np.abs(q[:, 2]) ** 2.2 - 1 + 0.16 * n + 0.35 * np.exp(-((P[:, 0] + 2470) / 90) ** 2 - ((P[:, 1] + 1700) / 70) ** 2) * (P[:, 2] > 490)) * 40
    m.soft("pillow", cushion, V3(-2790, -1900, 415), V3(-2190, -1510, 580), 9.0, 2400, obj=o, dens=1.0)
    u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 110), indexing="ij")                         # the blanket: across the bunk, along it
    s = -30 + 1180 * u                                               # from the wall over the edge and down
    y = -1480 + 1500 * v + 16 * np.sin(u * 5)
    X = np.minimum(x0 + 14 + s, x1 + 34)
    over = np.maximum(x0 + 14 + s - (x1 + 26), 0)
    S3 = np.stack([X, y, 0 * X], -1).reshape(-1, 3).astype(F)
    n, f = fbm(S3, 330, 7, 3).reshape(X.shape), fbm(S3, 95, 8, 3).reshape(X.shape)
    lump = 34 * np.exp(-((s - 420) / 260) ** 2) * sm(0.15, 0.45, v) * sm(1.02, 0.7, v)                         # somebody got up in a hurry
    rid = 14 * np.sin((s * 0.6 + (y + 1480) * 0.9) / 58 + 3 * n) * sm(0.0, 0.5, n + 0.3)
    Z = 466 + lump + rid * sm(200, 0, over) + 6 * f - np.maximum(over - 8, 0) - 10 * sm(0, 40, over)
    X = X + sm(0, 60, over) * (12 * np.sin(y / 72 + 2 * n) + 7 * f + 6)
    back = sm(0.10, 0.0, v)                                          # turned back at the head
    P = np.stack([X, y + 60 * back, Z + 18 * np.sin(np.clip(v / 0.10, 0, 1) * PI)], -1)
    P[..., 2] = np.maximum(P[..., 2], 60)
    L = np.stack([s, y + 1480, 0 * s], -1)
    m.grid("wool", P, np.stack([s, y], -1), L, flip=False, dens=1.0, smooth=70, **k)
    m.grid("wool", P - [0, 0, 7] - np.stack([sm(0, 60, over) * 7, 0 * s, 0 * s], -1), np.stack([s, y], -1), L, flip=True, dens=0.35, smooth=70, **k)


BOOKS = [((52, 40, 26), "CAVES OF THE UPPER VALE"), ((30, 48, 60), "HYDROLOGY II"), ((84, 78, 60), "14"), ((84, 78, 60), "13"), ((84, 78, 60), "12"), ((58, 22, 18), "KNOTS"), ((40, 52, 34), "TIDE TABLES"), ((70, 60, 40), "")]


def shelf_things(m, o=IN):
    """On the shelf (its top 1.473 above the floor; Unreal's x -2.62 to -0.92, y -3.17): notebooks, a few tins, a candle in a jar's lid."""
    k = dict(obj=o)
    y, z = -1835.0, 1473.5
    x = -2560.0
    for i, _ in enumerate(BOOKS):
        t, h = 17 + 5 * (i % 3), (208 if i in (2, 3, 4) else 186 + 14 * (i * 7 % 4))
        lean = 0.0 if i < 6 else 9.0
        M = rot((0, 1, 0), lean)
        at = V3(x + t / 2 + (10 if lean else 0), y + 6 * (i % 2), z + h / 2 + (1 if lean else 0))
        m.box("book%d" % i, (0, 0, 0), (t, 142, h), 2.0, M, at=at, dens=1.3, skip=("-y",), **k)
        x += t + 2 + (12 if lean else 0)
    for i, (dx, r, h) in enumerate(((260, 37, 112), (345, 37, 112), (344, 37, 112), (452, 50, 125), (640, 33, 82), (720, 33, 82), (930, 44, 100))):
        q = V3(-2560 + 120 + dx, y - 12 + 9 * (i % 3), z + (112 if i == 2 else 0))
        m.lathe("tin%d" % i, [(r - 3, 0.4), (r, 0), (r, 2.5), (r - 1.2, 4), (r - 1.2, h * 0.33), (r - 0.4, h * 0.36), (r - 1.2, h * 0.39), (r - 1.2, h * 0.64), (r - 0.4, h * 0.67), (r - 1.2, h * 0.70), (r - 1.2, h - 4), (r, h - 2.5), (r, h), (r - 2, h), (r - 3, h - 3), (0.01, h - 3)], 36, np.eye(3), q, dens=1.2, cuts=(3, 12), smooth=30, **k)
    q = V3(-1290, y + 10, z)
    m.lathe("tin9", [(36, 0), (37, 10), (35, 10), (34, 2), (0.01, 2)], 30, np.eye(3), q, dens=1.0, **k)
    m.lathe("candle", [(14, 2), (13.5, 40), (12, 46), (4, 43), (0.01, 42)], 20, np.eye(3), q, dens=1.2, **k)


def paint_inside(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 34, 2, 5), fbm(p, 4.0, 3, 4)
    up = A.n[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.028, 0.026), 0.7)
    ir, pi = q("iron", "ring", "door"), q("pipe", "collar")
    A.lay((ir | pi) * 1.0, np.array([0.040, 0.037, 0.034], F) * (1 + 0.20 * n2 + 0.18 * n3)[:, None], 0.62, 0.25)
    A.h += (ir | pi) * (0.30 * n3 + 0.25 * n2)
    hot = q("iron", "ring") * sm(600, 660, p[:, 2]) * (p[:, 2] < 700)
    A.lay(hot * 0.55, np.array([0.082, 0.066, 0.055], F) * (1 + 0.3 * n2)[:, None], 0.55, 0.25)
    A.lay((ir | pi) * sm(0.12, 0.45, n2 + 0.6 * n1) * 0.75, np.array([0.098, 0.047, 0.024], F) * (1 + 0.35 * n3)[:, None], 0.88, 0.0)
    out = pi * sm(2700, 2850, p[:, 2])                               # above the roof the rain has been at it
    A.lay(out * np.clip(0.55 + 0.5 * n1 + 0.4 * n2, 0, 1), np.array([0.120, 0.052, 0.025], F) * (1 + 0.35 * n3 + 0.2 * n2)[:, None], 0.90, 0.0)
    A.lay(out * sm(0.1, 0.5, fbm(p * np.array([1, 1, 0.08], F), 20, 9, 4)) * 0.6, np.array([0.055, 0.032, 0.022], F), 0.85, 0.0)
    A.lay(pi * sm(3700, 3950, p[:, 2] + 60 * n2) * 0.75, (0.016, 0.014, 0.013), 0.9, 0.0)
    A.lay(q("coil") * 1.0, np.array([0.150, 0.145, 0.135], F) * (0.75 + 0.25 * np.sin(l[:, 2] * TAU / 7.0))[:, None], 0.42, 0.5)
    A.h += q("coil") * 1.2 * np.sin(l[:, 2] * TAU / 7.0)
    A.lay(ir * sm(0.35, 0.8, up) * np.clip(0.5 + 0.6 * n1, 0, 1) * 0.4, (0.110, 0.102, 0.092), 0.95, 0.0)                                   # ash
    A.lay(q("door") * sm(0.5, 0.2, A.ao) * 0.5, (0.012, 0.011, 0.010), 0.9, 0.0)
    A.lay(q("fire", "dark") * 1.0, (0.01, 0.008, 0.006), 0.95, 0.0)
    e = q("enamel")
    A.lay(e * 1.0, np.array([0.022, 0.034, 0.052], F) * (1 + 0.06 * n2)[:, None], 0.24)
    sp = sm(0.50, 0.58, fbm(p, 5.0, 21, 2))
    A.lay(e * sp * 0.75, (0.230, 0.240, 0.245), 0.24)
    chip = e * sm(0.34, 0.40, fbm(p, 24, 22, 4) + 0.10 * n3)
    A.lay(chip * 0.95, np.array([0.050, 0.028, 0.018], F) * (1 + 0.3 * n3)[:, None], 0.8)
    A.lay(e * sm(700, 655, p[:, 2]) * 0.85, (0.013, 0.012, 0.011), 0.85)
    A.lay(q("wire") * 1.0, np.array([0.120, 0.112, 0.100], F) * (1 + 0.1 * n2)[:, None], 0.45, 0.4)
    # the bed
    t = q("tick")
    stripe = (np.mod(p[:, 0], 62) < 9) | (np.mod(p[:, 0] + 14, 62) < 2.5)
    A.lay(t * 1.0, np.array([0.235, 0.215, 0.170], F) * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.92)
    A.lay((t & stripe) * 0.8, (0.075, 0.085, 0.110), 0.92)
    c = q("pillow")
    A.lay(c * 1.0, np.array([0.290, 0.275, 0.235], F) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.92)
    A.lay(c * np.exp(-((p[:, 0] + 2470) / 110) ** 2 - ((p[:, 1] + 1700) / 90) ** 2) * 0.4, (0.170, 0.145, 0.105), 0.9)
    w = q("wool")
    A.lay(w * 1.0, np.array([0.088, 0.086, 0.079], F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.22 * n3)[:, None], 0.96)
    hair = fbm(p * np.array([1, 0.4, 1], F), 2.2, 24, 3)
    A.lay(w * sm(0.2, 0.6, hair) * 0.4, (0.170, 0.165, 0.150), 0.97)
    for a, b in ((60, 100), (1330, 1370)):
        A.lay(w * (l[:, 1] > a) * (l[:, 1] < b) * 0.85, np.array([0.150, 0.030, 0.022], F) * (1 + 0.2 * n3)[:, None], 0.96)
    hole = w * sm(0.42, 0.50, fbm(p, 40, 25, 4))
    A.lay(hole * 0.7, (0.045, 0.043, 0.040), 0.96)
    A.h += w * (0.5 * hair + 0.4 * n3)
    # the shelf
    for i, (col, text) in enumerate(BOOKS):
        b = q("book%d" % i)
        if not b.any():
            continue
        c0 = np.asarray(G.srgb(*[v * 1.25 for v in col]), F)
        A.lay(b * 1.0, c0 * (1 + 0.10 * n2 + 0.08 * n1)[:, None], 0.72)
        pages = b & (np.abs(l[:, 2]) > 88) & (A.n[:, 2] > 0.7)
        A.lay(pages * 0.9, np.array([0.290, 0.265, 0.205], F) * (1 + 0.15 * np.sin(l[:, 0] * 9))[:, None], 0.9)
        back = np.where(b & (A.n[:, 1] > 0.7))[0]
        if text and len(back):
            h = float(l[back, 2].max() - l[back, 2].min())
            im = np.zeros((int(20 * 10), int(210 * 10)), F)
            words(im, 10, text, 105, 13.5, 11.0 if len(text) > 3 else 15.0, FIRA % "Bold", gap=0.4)
            k = np.zeros(A.k, F)
            k[back] = read(im, 10, 105 + l[back, 2] * min(1.0, 210 / h) * (-1), 10 + l[back, 0])
            A.lay(k * 0.75, (0.30, 0.27, 0.19), 0.6)
        A.lay(b * sm(0.7, 0.3, A.ao) * 0.3, (0.05, 0.045, 0.035), 0.9)
    names = {0: ("PEACHES", (0.155, 0.082, 0.026)), 1: ("BEANS", (0.040, 0.070, 0.045)), 2: ("BEANS", (0.040, 0.070, 0.045)), 3: ("COFFEE", (0.075, 0.030, 0.018)), 4: ("SARDINE", (0.040, 0.055, 0.090)), 5: ("TOMATO", (0.130, 0.024, 0.016)), 6: ("TEA", (0.030, 0.060, 0.048))}
    for i, (text, col) in names.items():
        b = q("tin%d" % i)
        A.lay(b * 1.0, np.array([0.200, 0.198, 0.190], F) * (1 + 0.08 * n2)[:, None], 0.42, 0.5)
        zs = l[:, 2]
        hi = float(zs[b].max()) if b.any() else 1
        lab = b & (zs > 6) & (zs < hi - 6) & (np.abs(A.n[:, 2]) < 0.5)
        A.lay(lab * 1.0, np.asarray(col, F) * (1 + 0.08 * n2)[:, None], 0.66, 0.0)
        A.lay((lab & (np.abs(zs - hi * 0.52) < hi * 0.17)) * 0.95, (0.255, 0.235, 0.180), 0.7, 0.0)
        im = np.zeros((int(40 * 8), int(120 * 8)), F)
        words(im, 8, text, 60, 24, min(18.0, 100.0 / len(text) * 1.5), FIRA % "Bold")
        k = np.where(lab)[0]
        w_ = np.zeros(A.k, F)
        r = float(np.abs(l[k, 1]).mean()) if len(k) else 1
        a = np.mod(l[k, 0] - (PI / 2 + 0.5 * math.sin(i * 2.3)) + PI, TAU) - PI
        w_[k] = read(im, 8, 60 + a * r, 20 - (zs[k] - hi * 0.52))
        A.lay(w_ * 0.92, (0.022, 0.020, 0.018), 0.7, 0.0)
        A.lay(b * sm(0.30, 0.5, n2 + 0.3 * n1) * 0.5, (0.085, 0.043, 0.023), 0.85, 0.0)
    A.lay(q("tin9") * 1.0, (0.180, 0.150, 0.080), 0.45, 0.45)
    A.lay(q("candle") * 1.0, (0.280, 0.262, 0.200), 0.45)
    A.lay(q(*["book%d" % i for i in range(8)], *["tin%d" % i for i in range(7)]) * sm(0.6, 0.95, up) * 0.45, (0.120, 0.110, 0.092), 0.95, 0.0)
    A.lay(sm(0.5, 0.1, A.ao) * 0.55 * ~q("fire"), (0.012, 0.010, 0.009), 0.92, 0.0)
    A.r = np.clip(A.r, 0.2, 1)


# ------------------------------------------------------------------ things by the drain
def slate(m, o=N_ + "Slate"):
    """A school slate, 0.46 x 0.62 with its frame; it looks along +x, its middle is the origin."""
    k = dict(obj=o)
    m.grid("slate", np.stack(np.broadcast_arrays(2.0, np.linspace(-200, 200, 30)[:, None], np.linspace(-280, 280, 40)[None]), -1), np.stack(np.broadcast_arrays(np.linspace(-200, 200, 30)[:, None], np.linspace(-280, 280, 40)[None]), -1),
           np.stack(np.broadcast_arrays(np.linspace(-200, 200, 30)[:, None], np.linspace(-280, 280, 40)[None], 0.0), -1), flip=False, dens=1.6, **k)
    m.box("board", (-6, 0, 0), (8, 410, 570), 1.0, dens=0.4, skip=("x",), **k)
    for y, z, s in ((-213, 0, (20, 36, 620)), (213, 0, (20, 36, 620)), (0, 292, (19, 390, 36)), (0, -292, (19, 390, 36))):
        m.box("frame", (0, y, z), s, 3.0, seg=2, n=(1, 1 if s[1] < 100 else 9, 1 if s[2] < 100 else 12), dens=1.1, deform=lambda P: P + 1.2 * fbm(P.reshape(-1, 3), 60, 3, 3).reshape(P.shape[:-1])[..., None] * [1, 0.4, 0.4], **k)
    for y in (-213, 213):
        for z in (-292, 292):
            m.lathe("screw", [(4.2, 0), (4.0, 1.0), (2.0, 1.5), (0.01, 1.5)], 12, rot((0, 1, 0), 90), V3(9.8, y + 3, z + 2), dens=1.2, **k)


def post(m, o=N_ + "Post"):
    """A white stake with a red ring, 1.1 m over the ground it stands in, 70 mm square. Origin at its foot."""
    m.box("stake", (0, 0, 320), (70, 70, 1560), 6.0, obj=o, seg=2, n=(3, 3, 40), dens=1.0, skip=("-z",), deform=lambda P: P + 1.6 * fbm(P.reshape(-1, 3), 70, 5, 3).reshape(P.shape[:-1])[..., None] * [1, 1, 0.3] + np.stack([0 * P[..., 0], 0 * P[..., 0], (P[..., 2] > 1080) * (10 - 0.0085 * (P[..., 0] ** 2 + P[..., 1] ** 2))], -1))


def jar(m, o=N_ + "Jar"):
    """A jam jar of water from the drain, 75 across, 120 high, with its lid. Not glass that one looks through: frosted from without, it is full of ice."""
    k = dict(obj=o)
    m.lathe("glass", [(0.01, 1), (28, 1), (33, 0.5), (36.5, 4), (37.3, 9), (37.4, 50), (37.3, 88), (35.5, 97), (31.5, 103), (31.2, 105)], 60, np.eye(3), dens=1.6, smooth=60, cuts=(4, 6), **k)
    m.lathe("lid", [(33.5, 104.5), (34.6, 105), (34.6, 116.5), (33.6, 118.2), (30, 118.6), (27, 117.6), (0.01, 117.6)], 60, np.eye(3), dens=1.6, smooth=35, cuts=(2, 4), wob=lambda t: 0.006 * np.sign(np.sin(t * 60)), **k)


def net_float(m, o=N_ + "NetFloat"):
    """Cork off a fishing net, 90 x 60 x 60, a hole along its length; orange paint, gone at the edges. Its length lies along x."""
    def cork(P):
        r = np.hypot(P[:, 1], P[:, 2])
        n, f = fbm(P, 22, 3, 4), fbm(P, 6, 4, 3)
        e = r - (29.5 - 3.5 * (np.abs(P[:, 0]) / 45) ** 4) + 1.0 * n + 0.5 * f + 3.0 * sm(0.30, 0.55, fbm(P, 13, 5, 3))
        return np.maximum(np.maximum(e, np.abs(P[:, 0]) - 44.5 + 1.2 * f), 6.5 - r)
    m.soft("cork", cork, V3(-48, -34, -34), V3(48, 34, 34), 1.7, 5200, obj=o, dens=1.6)


def watch(m, o=N_ + "Watch"):
    """A stopwatch of steel, 55 across, on a loop of cord; it hangs on a nail, its face looks along +x. The middle of its face is the origin."""
    k = dict(obj=o)
    M = rot((0, 1, 0), 90)
    m.lathe("steel", [(0.01, -8.5), (16, -8.3), (23, -7), (26.3, -4), (27.2, 0), (26.6, 3.2), (25.4, 4.6), (24.2, 5.0), (23.4, 4.4)], 72, M, dens=1.5, smooth=60, cuts=(3, 6), **k)
    m.lathe("dial", [(23.6, 3.6), (0.01, 3.6)], 72, M, dens=2.6, **k)
    m.lathe("steel", [(3.4, 26), (3.4, 32), (5.2, 32.5), (5.4, 39), (4.6, 40.4), (0.01, 40.6)], 26, np.eye(3), dens=1.5, wob=lambda t: 0.03 * np.sin(t * 18), **k)
    m.lathe("steel", [(2.0, 25), (2.0, 30), (3.0, 30.4), (3.0, 33), (0.01, 33.4)], 18, rot((1, 0, 0), 38), dens=1.4, **k)
    q = np.linspace(-0.9, PI + 0.9, 40)
    m.tube("steel", np.stack([0 * q, 9.0 * np.cos(q), 39 + 9.0 * np.sin(q)], 1), 1.3, 8, dens=1.2, **k)
    a = np.array([(0, 0, 48), (2, 5, 70), (3, 6, 110), (-2, 3, 140), (-8, 0, 149), (-2, -4, 140), (4, -7, 108), (3, -5, 72), (0, 0.5, 48)], float)
    m.tube("cord", spline(a, 90), 1.5, 8, caps=False, dens=1.0, **k)


def helmet(m, o=N_ + "Helmet"):
    """An old caver's helmet, yellow, scratched, with a bracket for a lamp. It hangs on the inner side of the wall by its strap, its crown turned to the room (+x). The wall is 9 cm behind the origin."""
    k = dict(obj=o)
    a = np.linspace(0, TAU, 97)
    e = np.linspace(0, PI / 2, 26)
    A_, E_ = np.meshgrid(a, e, indexing="ij")
    rx, ry = 112.0, 138.0                                            # half its width, half its length
    R = np.stack([rx * np.cos(A_) * np.cos(E_), ry * np.sin(A_) * np.cos(E_), 138 * np.sin(E_)], -1)
    rib = np.exp(-(R[..., 0] / 11) ** 2) + 0.7 * np.exp(-((np.abs(R[..., 0]) - 46) / 8) ** 2)
    N = unit(R / [rx ** 2, ry ** 2, 138 ** 2])
    P = R + N * (3.4 * rib * sm(0.10, 0.35, E_) * sm(1.0, 0.75, np.abs(np.sin(A_)) * np.cos(E_)))[..., None]
    M = rot((0, 1, 0), 78) @ rot((0, 0, 1), 90)                      # its crown looks into the room, its front to the floor
    at = V3(-52, 0, 0)
    L = np.stack([A_, E_, 0 * A_], -1)
    uv = np.stack([A_ * 124 * np.cos(E_ * 0.72), E_ * 138], -1)
    m.grid("shell", P @ M.T + at, uv, L, flip=False, dens=1.0, smooth=70, **k)
    m.grid("lining", (P - N * 3.0) @ M.T + at, uv, L, flip=True, dens=0.5, smooth=70, **k)
    b = np.linspace(0, 1, 6)
    fr = np.clip(np.sin(a), 0, 1) ** 2                               # the brim, longer in front
    w = 13 + 21 * fr
    B = np.stack([np.stack([(rx + w * t) * np.cos(a), (ry + w * t) * np.sin(a), -7.0 * t * (1 + fr)], -1) for t in b], 1)
    ub = np.stack(np.broadcast_arrays(a[:, None] * 130, b[None] * 26), -1)
    lb = np.stack(np.broadcast_arrays(a[:, None], -b[None], 0.0), -1)
    m.grid("shell", B @ M.T + at, ub, lb, flip=False, dens=1.0, smooth=70, **k)
    m.grid("lining", (B - [0, 0, 3.0]) @ M.T + at, ub, lb, flip=True, dens=0.6, smooth=70, **k)
    E = np.stack([B[:, -1], B[:, -1] - [0, 0, 3.0]], 1)
    m.grid("shell", E @ M.T + at, np.stack(np.broadcast_arrays(a[:, None] * 150, np.array([0, 3.0])[None]), -1), None, flip=False, dens=1.0, **k)
    m.box("bracket", (0, 124, 62), (54, 7, 40), 2.0, M, at=M @ V3(0, 0, 0) + at, seg=2, dens=1.2, **k)
    m.box("bracket", (0, 131, 62), (34, 9, 26), 2.0, M, at=at, seg=2, dens=1.2, **k)
    for sg in (-1, 1):                                               # the straps, and the nail
        q = np.array([(sg * 100, -20, -4), (sg * 92, -60, -46), (sg * 46, -128, -62), (0, -168, -48)], float)
        c = spline(q, 30) @ M.T + at
        from td_below22_kit import strap
        strap(m, o, "web", c, (M @ V3(0.2, 0.6, 0.8)), 15.0, 1.6, 1.0)
    m.lathe("bracket", [(2.2, 0), (2.2, 62), (4.6, 62.5), (4.6, 64), (0.01, 64.4)], 12, rot((0, 1, 0), 90), V3(-92, 0, 168 + 10), dens=1.0, **k)


def plate(m, o=N_ + "Plate"):
    """0.62 x 0.30, sheet aluminium, four screws; it looks along +x."""
    P = G.contour(lambda x, y: np.hypot(np.maximum(np.abs(x) - 298, 0), np.maximum(np.abs(y) - 138, 0)) - 12, (-320, -160), (320, 160), 1.0, 14.0)

    def bend(q, h):
        d = 1.6 * fbm(np.column_stack([q, 0 * q[:, 0]]).astype(F), 150, 4, 3) - 7.0 * sm(210, 330, q[:, 0]) * sm(60, 160, q[:, 1])          # a corner has been bent back
        return np.column_stack([h + d + 1.0, q[:, 0], q[:, 1]])
    m.slab("plate", P, [], 2.2, 0.6, bend, step=16, obj=o, dens=1.6, dens_back=0.3)
    for y in (-290, 290):
        for z in (-130, 130):
            m.lathe("screw", [(8.5, 0), (8.0, 2.6), (5.0, 3.6), (0.01, 3.8)], 6, rot((0, 1, 0), 90), V3(1.2, y, z), obj=o, dens=1.4, smooth=20)


def paint_small(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 120, 1, 4), fbm(p, 19, 2, 5), fbm(p, 2.4, 3, 4)
    of = lambda n: A.of(N_ + n)                                      # noqa: E731
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    # the slate: seven days of lines have been wiped from it
    s = q("slate")
    y, z = l[:, 0], l[:, 1]
    A.lay(s * 1.0, np.array([0.027, 0.029, 0.032], F) * (1 + 0.12 * n1 + 0.10 * n2)[:, None], 0.66)
    wipe = fbm(np.stack([p[:, 0], y * 0.22 + z * 0.10, z - 0.35 * y], 1).astype(F), 46, 7, 4, 0.6)
    A.lay(s * np.clip(0.30 + 0.75 * wipe + 0.3 * n1, 0, 1) * 0.34, (0.150, 0.150, 0.145), 0.85)
    ghost = np.zeros(A.k, F)
    k = np.where(s)[0]
    r = rng(12)
    im = np.zeros((int(560 * 4), int(400 * 4)), F)
    for i in range(9):                                               # what the wet cloth has left of the old numbers
        text = ("%d  %.1f  %.1f  %.1f" % (3 + i, 18 + r.normal(0, 0.3), 18 + r.normal(0, 0.3), 18.2 + r.normal(0, 0.3)), "10.8", "mean %.1f" % (18.1 + r.normal(0, 0.1)))[i % 3 if i > 1 else 0]
        pencil(im, 4, text, 34 + r.uniform(0, 30), 60 + 54 * i, 46.0 if len(text) < 6 else 30.0, i)
    ghost[k] = read(im, 4, y[k] + 200, 280 - z[k])
    A.lay(ghost * np.clip(0.45 + 0.8 * wipe, 0, 1) * 0.30, (0.240, 0.238, 0.228), 0.88)
    for i in range(10):                                              # ruled long ago with a nail
        A.lay(s * sm(1.1, 0.3, np.abs(z - (238 - 54 * i) - 0.8 * n1)) * 0.5, (0.085, 0.088, 0.090), 0.8)
    A.lay(s * A.lines(3, 240, (10, 120), 1.0, 0.3) * 0.35, (0.110, 0.112, 0.112), 0.8)
    f = q("frame", "board")
    along = np.where(np.abs(p[:, 1]) > 195, p[:, 2], p[:, 1])
    g = fbm(np.stack([p[:, 0], np.where(np.abs(p[:, 1]) > 195, p[:, 1], p[:, 2]), along * 0.04], 1).astype(F), 7, 8, 4, 0.6)
    A.lay(f * 1.0, np.array([0.190, 0.165, 0.128], F) * (1 + 0.25 * g + 0.08 * n1)[:, None], 0.80)
    A.lay(f * sm(0.25, 0.5, g) * 0.6, (0.075, 0.062, 0.047), 0.85)
    A.lay(f * np.exp(-((p[:, 2] + 160) / 70) ** 2) * sm(180, 215, np.abs(p[:, 1])) * 0.5, (0.075, 0.055, 0.038), 0.55)                      # where hands take it
    A.h += f * 0.5 * g
    # the post
    t = q("stake")
    zz = p[:, 2]
    g = fbm(np.stack([p[:, 0], p[:, 1], zz * 0.045], 1).astype(F), 6, 9, 4, 0.6)
    A.lay(t * 1.0, np.array([0.215, 0.200, 0.172], F) * (1 + 0.25 * g)[:, None], 0.84)
    keep = sm(0.10, -0.04, 0.55 * fbm(np.stack([p[:, 0], p[:, 1], zz * 0.25], 1).astype(F), 26, 10, 5, 0.6) + 0.25 * sm(250, 120, zz) + 0.20 * sm(28, 34, np.maximum(np.abs(p[:, 0]), np.abs(p[:, 1]))) * sm(26, 34, np.minimum(np.abs(p[:, 0]), np.abs(p[:, 1]))) - 0.06)
    A.lay(t * keep, np.array([0.430, 0.425, 0.395], F) * (1 + 0.05 * n2)[:, None], 0.55)
    A.lay(t * keep * sm(2, -2, np.abs(zz - 920 - 2 * n2) - 60), np.array([0.190, 0.026, 0.018], F) * (1 + 0.10 * n2)[:, None], 0.55)
    A.lay(t * sm(330, 100, zz + 40 * n1) * 0.7, (0.066, 0.056, 0.040), 0.9)
    A.h += t * (0.35 * g * (1 - 0.7 * keep) + 0.22 * keep)
    # the jar
    j, zj = q("glass") & of("Jar"), p[:, 2]
    A.lay(j * 1.0, np.array([0.135, 0.158, 0.150], F) * (1 + 0.10 * n1 + 0.08 * n2)[:, None], 0.20)
    level = sm(1.5, -1.5, zj - 86 - 1.2 * n2)                        # up to here there is ice
    A.lay(j * level * 0.75, np.array([0.225, 0.250, 0.245], F) * (1 + 0.16 * fbm(p, 9, 11, 4))[:, None], 0.24)
    A.lay(j * level * np.exp(-((zj - 86) / 2.5) ** 2) * 0.6, (0.32, 0.35, 0.35), 0.3)
    A.lay(j * sm(12, 4, zj + 2 * n2) * 0.55, (0.110, 0.092, 0.060), 0.6)                                                                   # silt
    A.lay(j * sm(0.30, 0.6, fbm(p, 15, 12, 5)) * 0.35, (0.360, 0.380, 0.385), 0.7)
    d = q("lid")
    A.lay(d * 1.0, np.array([0.170, 0.140, 0.075], F) * (1 + 0.08 * n2)[:, None], 0.42, 0.5)
    A.lay(d * sm(0.05, 0.4, n2 + 0.3 * n3) * 0.7, np.array([0.100, 0.048, 0.024], F) * (1 + 0.3 * n3)[:, None], 0.85, 0.0)
    # the float
    c = q("cork")
    grain = fbm(p, 3.4, 13, 4, 0.6)
    pits = sm(0.30, 0.50, fbm(p, 4.5, 14, 3))
    A.lay(c * 1.0, np.array([0.200, 0.128, 0.070], F) * (1 + 0.25 * grain + 0.12 * n2)[:, None], 0.90)
    A.lay(c * pits * 0.8, (0.055, 0.032, 0.018), 0.95)
    A.h += c * (0.5 * grain - 1.0 * pits)
    rr = np.hypot(p[:, 1], p[:, 2])
    on = c * sm(0.10, -0.06, 0.50 * fbm(p, 14, 15, 5, 0.6) + 0.45 * sm(33, 44, np.abs(p[:, 0])) + 0.35 * sm(27.0, 25.0, rr) - 0.08) * (1 - 0.7 * pits)
    A.lay(on, np.array([0.480, 0.110, 0.012], F) * (1 + 0.08 * n2 + 0.06 * n3)[:, None], 0.58)
    A.h += on * 0.25
    # the watch
    w = q("steel")
    A.lay(w * 1.0, np.array([0.300, 0.298, 0.290], F) * (1 + 0.08 * n2)[:, None], 0.34, 0.6)
    A.lay(w * sm(0.10, 0.5, n2 + 0.5 * n3) * 0.5, (0.110, 0.100, 0.085), 0.6, 0.3)
    A.lay(w * A.lines(6, 420, (2, 14), 1.0, 0.4) * 0.4, (0.42, 0.42, 0.41), 0.3, 0.6)
    dl = q("dial")
    A.lay(dl * 1.0, np.array([0.480, 0.462, 0.400], F) * (1 + 0.04 * n2)[:, None], 0.30)
    k = np.where(dl)[0]
    a, rad = np.arctan2(p[k, 1], p[k, 2]), np.hypot(p[k, 1], p[k, 2])
    ink = np.zeros(A.k, F)
    tick = lambda n, lo, hi, w_: sm(w_, w_ * 0.4, np.abs((np.mod(a / TAU * n + 0.5, 1) - 0.5) * TAU / n * rad)) * (rad > lo) * (rad < hi)      # noqa: E731
    ink[k] = np.maximum.reduce([tick(300, 21.4, 22.8, 0.09), tick(60, 20.0, 22.8, 0.16), tick(12, 18.8, 22.8, 0.34)])
    im = np.zeros((int(50 * 24), int(50 * 24)), F)
    for i in range(12):
        words(im, 24, str(5 * i if i else 60), 25 + 16.4 * math.sin(TAU * i / 12), 25 - 16.4 * math.cos(TAU * i / 12) + 1.3, 3.6, FIRA % "Medium")
    words(im, 24, "PALLISER", 25, 34.5, 2.2, FIRA % "Medium", gap=0.25)
    ink[k] = np.maximum(ink[k], read(im, 24, 25 + p[k, 1], 25 - p[k, 2]))
    sub = np.hypot(p[k, 1], p[k, 2] - 8.0)
    ink[k] = np.maximum(ink[k], np.maximum(sm(0.14, 0.05, np.abs(sub - 4.6)), sm(0.25, 0.1, np.abs(p[k, 1])) * (np.abs(p[k, 2] - 10.0) < 2.2)))
    A.lay(ink, (0.014, 0.014, 0.015), 0.4)
    hand = np.zeros(A.k, F)
    hand[k] = np.maximum(sm(0.34, 0.14, np.abs(p[k, 1])) * (p[k, 2] > -5) * (p[k, 2] < 21.5), sm(1.5, 1.2, rad))
    A.lay(hand, (0.050, 0.055, 0.075), 0.35)
    co = q("cord")
    A.lay(co * 1.0, np.array([0.120, 0.100, 0.070], F) * (1 + 0.3 * np.sin(l[:, 0] * TAU / 3.2 + 2 * l[:, 1]))[:, None], 0.92)
    # the helmet
    h = q("shell")
    A.lay(h * 1.0, np.array([0.400, 0.232, 0.018], F) * (1 + 0.06 * n1 + 0.05 * n2)[:, None], 0.46)
    A.lay(h * np.clip(0.30 + 0.7 * n1 + 0.4 * n2, 0, 1) * 0.35, (0.235, 0.158, 0.045), 0.62)
    sc = np.maximum(A.lines(21, 900, (4, 60), 1.0, 0.3), A.lines(22, 160, (20, 130), 2.0, 0.2))
    A.lay(h * sc * 0.65, (0.440, 0.350, 0.150), 0.66)
    A.h -= h * sc * 0.25
    A.lay(h * sm(0.30, 0.42, fbm(p, 15, 23, 5) + 0.15 * n1) * 0.65, (0.120, 0.096, 0.060), 0.85)                                             # clay that never came off
    A.lay(q("lining") * 1.0, (0.040, 0.036, 0.030), 0.85)
    A.lay(q("bracket") * 1.0, np.array([0.055, 0.053, 0.050], F) * (1 + 0.15 * n2)[:, None], 0.55, 0.3)
    A.lay(q("web") * 1.0, np.array([0.045, 0.046, 0.043], F) * (1 + 0.2 * np.sin(l[:, 0] * TAU / 1.8))[:, None], 0.88)
    # the plate
    b = q("plate")
    A.lay(b * 1.0, np.array([0.330, 0.335, 0.335], F) * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.44, 0.35)
    face = b & (A.n[:, 0] > 0.6)
    u, v = p[:, 1], p[:, 2]
    A.lay(face * sm(1.2, 0.0, np.abs(np.maximum(np.abs(u) - 298, np.abs(v) - 138))) * 0.9, (0.024, 0.034, 0.052), 0.5, 0.0)
    im = np.zeros((int(300 * 5), int(620 * 5)), F)
    words(im, 5, "CARRICK", 310, 118, 92.0, FIRA % "Bold", gap=6.0)
    words(im, 5, "GROUND ENGINEERING", 310, 164, 38.0, FIRA % "Medium", gap=3.0)
    words(im, 5, "OUTFALL 3", 310, 244, 56.0, FIRA % "Bold", gap=4.0)
    k = np.where(face)[0]
    t_ = np.zeros(A.k, F)
    t_[k] = read(im, 5, 310 + u[k], 150 - v[k])
    worn = np.clip(1.15 - 1.4 * sm(0.18, 0.5, fbm(p, 26, 24, 5)), 0, 1)
    A.lay(t_ * 0.93 * worn, (0.020, 0.030, 0.050), 0.5, 0.0)
    A.lay((face & (np.abs(v + 28) < 1.6) & (np.abs(u) < 270)) * 0.9, (0.020, 0.030, 0.050), 0.5, 0.0)
    A.lay(b * sm(0.05, 0.5, fbm(p * np.array([1, 1, 0.15], F), 24, 25, 5) + 0.15 * n1) * 0.45, (0.190, 0.186, 0.170), 0.8, 0.0)              # what the damp has done to it
    A.lay(b * sm(-90, -150, v + 20 * n1) * 0.5, (0.105, 0.110, 0.070), 0.8, 0.0)
    A.lay(q("screw") * 1.0, np.array([0.110, 0.060, 0.034], F) * (1 + 0.2 * n2)[:, None], 0.8, 0.1)
    for yy in (-290, 290):
        for z0 in (-130, 130):
            A.lay(b * np.exp(-((u - yy) / 7.0) ** 2) * sm(6, -4, v - z0) * np.exp((v - z0) / 38.0) * 0.6 * (v < z0 + 6), (0.125, 0.058, 0.028), 0.85, 0.0)
    A.lay(sm(0.5, 0.1, A.ao) * 0.55, (0.020, 0.017, 0.013), 0.9, 0.0)
    A.r = np.clip(A.r, 0.18, 1)


# ------------------------------------------------------------------ wool and twine
def jumper(m, o=N_ + "Jumper"):
    """Lena's jumper, frozen as stiff as a board. It hangs by its shoulders from the line, which passes at y +50 (Unreal: -0.05), z +380; the arms stand out. Its front looks to the south (+y here)."""
    r = rng(6)
    nu, nv = 150, 150
    # body and sleeves in one: a front and a back sheet over the same outline, blown a little apart
    x = np.linspace(-655, 655, nu)
    top = np.interp(np.abs(x), [0, 70, 95, 250, 300, 655], [318, 326, 372, 352, 345, 318]) + 6 * np.sin(x / 90)
    low = np.interp(np.abs(x), [0, 232, 262, 300, 640, 655], [-330, -326, 40, 158, 205, 210])
    low = np.where(np.abs(x) < 240, low + 12 * np.sin(x / 70 + 1), low + 5 * np.sin(x / 60))
    v = np.linspace(0, 1, nv)
    Z = low[:, None] + (top - low)[:, None] * v[None]
    X = np.broadcast_to(x[:, None], Z.shape).copy()
    S3 = np.stack([X, 0 * X, Z], -1).reshape(-1, 3).astype(F)
    n, f = fbm(S3, 260, 7, 3).reshape(X.shape), fbm(S3, 70, 8, 3).reshape(X.shape)
    X = X + 14 * n * (np.abs(X) < 250) + 10 * np.where(np.abs(X) > 560, f, 0)
    Z = Z + np.where(np.abs(X) > 300, -26 * sm(300, 655, np.abs(X)) * np.sin(np.abs(X) / 210), 0) * 1.0
    bul = np.sin(np.clip(v, 0, 1) * PI)[None] ** 0.5
    fat = np.where(np.abs(X) < 270, 34, 30) * bul
    wave = 30 * np.sin(X / 118 + 2.2 * n) * sm(0.95, 0.2, v)[None] * (np.abs(X) < 300) + 22 * n
    drape = 9 * np.sin(X / 34 + 4 * n) * sm(1.0, 0.55, v)[None]
    y0 = 14.0
    front = np.stack([X, y0 + wave + fat + drape + 5 * f, Z], -1)
    behind = np.stack([X, y0 + wave - fat + 0.6 * drape + 5 * f, Z], -1)
    L = np.stack([X, Z, 0 * X], -1)
    uv = np.stack([X, Z], -1)
    neck = (np.abs(X) < 92) & (Z > 290)
    from td_crypt31_build import lattice
    keep = ~(neck[1:, 1:] & neck[:-1, :-1])
    T = lattice(nu, nv, keep)
    m.add("knit", front.reshape(-1, 3), T[:, ::-1], uv.reshape(-1, 2), L.reshape(-1, 3), obj=o, dens=1.0, smooth=70)
    m.add("knit", behind.reshape(-1, 3), T, (uv * [-1, 1]).reshape(-1, 2), (L + [0, 0, 1]).reshape(-1, 3), obj=o, dens=0.8, smooth=70)
    # the inside shows at the hem, the cuffs and the neck: a dark sheet between
    m.add("inner", (0.5 * (front + behind)).reshape(-1, 3), T, uv.reshape(-1, 2), L.reshape(-1, 3), obj=o, dens=0.25, smooth=70)
    m.add("inner", (0.5 * (front + behind) - [0, 1.0, 0]).reshape(-1, 3), T[:, ::-1], uv.reshape(-1, 2), L.reshape(-1, 3), obj=o, dens=0.25, smooth=70)
    q = np.linspace(0, TAU, 60)
    ring = np.stack([96 * np.cos(q), y0 + 6 + 40 * np.sin(q), 332 - 26 * np.sin(q)], 1)
    m.tube("rib", ring, 11.0, 12, caps=False, obj=o, dens=1.0)
    for a in range(18):                                              # ice at the hem
        xx = r.uniform(-225, 225)
        ln = r.uniform(12, 52)
        i = int(np.argmin(np.abs(x - xx)))
        b = 0.5 * (front[i, 0] + behind[i, 0]) + [0, r.normal(0, 12), 0]
        m.tube("ice", np.array([b + [0, 0, 8], b, b - [0, 0, ln * 0.6], b - [0, 0, ln]]), [4.6, 4.2, 2.2, 0.5], 8, obj=o, dens=0.7)
    for xx in (-520, -205, 205, 520):                                # four pegs hold it to the line
        i = int(np.argmin(np.abs(x - xx)))
        zz = 372.0 if abs(xx) < 300 else 366.0
        for sg in (-1, 1):
            m.box("peg", (0, 0, 0), (10, 6.5, 78), 1.6, rot((1, 0, 0), 3.0 * sg), at=V3(front[i, 0, 0], 42 + sg * 5.5, zz - 8), obj=o, dens=1.0)
        a = V3(front[i, -1, 0], 0.5 * (front[i, -1, 1] + behind[i, -1, 1]), top[i] - 12)
        m.box("knit", (0, 0, 0), (46, 9, 74), 4.0, rot((1, 0, 0), -18), at=0.5 * (a + V3(front[i, 0, 0], 42, 372)), seg=2, obj=o, dens=0.8)


def net(m, o=N_ + "Net"):
    """A piece of old net across the end of the channel, 0.9 wide, hung on a stick over the two walls; it bellies out with the water (+y in Unreal is the way it runs). The origin is on the sole in the middle."""
    k = dict(obj=o)
    n, h = 27, 15
    X, Z = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, h), indexing="ij")

    def at(x, z):
        belly = (1 - x ** 2) ** 0.7 * (np.sin(np.clip(1 - z, 0, 1) * 2.2) * 170) + 12 * np.sin(x * 9 + z * 5)
        return np.stack([x * 446, -belly, 6 + z * (338 - 26 * (1 - x ** 2)) + 4 * np.sin(x * 14)], -1)
    P = at(X, Z)
    for i in range(n):
        for j in range(h):
            for di, dj in ((1, 1), (-1, 1)):
                a, b = i + di, j + dj
                if 0 <= a < n and b < h and (i + j) % 2 == 0:
                    mid = at((X[i, j] + X[a, b]) / 2, (Z[i, j] + Z[a, b]) / 2) - [0, 0, 1.5]
                    m.tube("twine", np.array([P[i, j], mid, P[a, b]]), 1.25, 5, caps=False, dens=0.5, **k)
    for i in range(n):
        for j in range(h):
            if (i + j) % 2 == 0:
                m.lathe("twine", [(0.01, -2.8), (2.6, -1.2), (2.6, 1.2), (0.01, 2.8)], 6, np.eye(3), P[i, j], dens=0.4, **k)
    for z in (0, h - 1):
        m.tube("rope", P[:, z] + [0, 0, 0 if z else 2], 4.2, 8, dens=0.8, **k)
    m.tube("stick", np.array([[-590, 6, 352], [-300, 3, 349], [0, 0, 346], [300, 2, 350], [600, -4, 354]], float), [15, 15.5, 16, 15, 13], 14, dens=1.0, **k)
    q = np.linspace(-440, 440, 9)
    for x in q:
        t = np.linspace(0, TAU, 14)
        m.tube("rope", np.stack([x + 4 * np.sin(t / 2), 17.5 * np.cos(t), 349 + 17.5 * np.sin(t)], 1), 2.4, 6, caps=False, dens=0.7, **k)
    for x in (-505, 515):                                            # two stones keep the stick where it is
        s = V3(x, 20 if x < 0 else -14, 358)
        m.soft("stone", lambda P, s=s: (np.sqrt((((P - s) / V3(58, 66, 34)) ** 2).sum(1)) - 1) * 34 + 7 * fbm(P, 55, int(abs(s[0])), 4), s - [90, 95, 55], s + [90, 95, 60], 5.0, 700, obj=o, dens=0.8)
    r = rng(3)
    for i in range(16):                                              # weed that has come down
        a, b = r.integers(2, n - 2), r.integers(1, 6)
        c = P[a, b]
        ln = r.uniform(40, 130)
        t = np.linspace(0, 1, 9)
        q = np.stack([c[0] + r.normal(0, 10) * t, c[1] - 14 * t - ln * 0.5 * t, c[2] - 8 * t + 10 * np.sin(t * 5 + i)], 1)
        from td_below22_kit import strap
        strap(m, o, "weed", q, (0.4, 0.2, 0.9), 7.0, 0.8, 0.7)


def paint_cloth(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 200, 1, 4), fbm(p, 40, 2, 5), fbm(p, 3.0, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.8)
    kn = q("knit")
    x, z = l[:, 0], l[:, 1]
    col = np.mod(x / 7.2, 1.0)                                       # stitches: columns of small Vs
    row = np.mod(z / 5.4 + np.abs(col - 0.5) * 1.5, 1.0)
    st = np.clip(np.sin(col * PI), 0, 1) ** 0.6 * (0.55 + 0.45 * np.sin(row * TAU))
    A.lay(kn * 1.0, np.array([0.072, 0.084, 0.092], F) * (1 + 0.12 * n1 + 0.10 * n2 + 0.10 * n3)[:, None] * (0.55 + 0.6 * st)[:, None], 0.95)
    for a, b, c in ((150, 178, (0.230, 0.215, 0.175)), (184, 192, (0.130, 0.050, 0.030)), (118, 144, (0.052, 0.060, 0.066))):               # bands across the chest and the arms
        A.lay(kn * (z > a) * (z < b) * 0.9, np.asarray(c, F) * (0.60 + 0.55 * st)[:, None], 0.95)
    A.h += kn * 1.5 * st
    hem = kn * ((z < -262) | (np.abs(x) > 575))
    A.lay(hem * (np.mod(np.where(np.abs(x) > 575, z, x) / 9.0, 1.0) < 0.45) * 0.45, (0.030, 0.034, 0.038), 0.95)
    hole = kn * sm(0.40, 0.46, fbm(np.stack([x, 0 * x, z], 1).astype(F), 26, 9, 4))
    A.lay(hole * 0.85, (0.024, 0.026, 0.028), 0.96)                  # it has been darned, and not everywhere
    A.lay(kn * sm(0.36, 0.40, fbm(np.stack([x, 0 * x, z + 900], 1).astype(F), 60, 10, 3)) * 0.7, np.array([0.150, 0.120, 0.075], F) * (0.6 + 0.5 * st)[:, None], 0.95)
    rime = kn * np.clip(0.35 + 0.7 * n1 + 0.5 * n2 + 0.35 * sm(-120, -330, z), 0, 1) * (0.35 + 0.65 * st)
    A.lay(rime * 0.42, (0.480, 0.520, 0.560), 0.80)                  # it is frozen through
    A.lay(q("inner") * 1.0, (0.030, 0.034, 0.037), 0.95)
    b = q("rib")
    A.lay(b * 1.0, np.array([0.066, 0.077, 0.084], F) * (0.65 + 0.5 * (np.mod(l[:, 0] / 9.0, 1.0) < 0.5))[:, None], 0.95)
    A.h += b * 1.4 * np.sin(l[:, 0] * TAU / 9.0)
    A.lay(q("ice") * 1.0, (0.330, 0.365, 0.385), 0.16)
    A.lay(q("peg") * 1.0, np.array([0.225, 0.205, 0.170], F) * (1 + 0.15 * n2)[:, None], 0.82)
    t = q("twine", "rope")
    A.lay(t * 1.0, np.array([0.060, 0.068, 0.046], F) * (1 + 0.25 * np.sin(l[:, 0] * TAU / 5 + 2 * l[:, 1]) + 0.2 * n2)[:, None], 0.85)
    wet = sm(190, 90, p[:, 2]) * q("twine", "rope", "weed")
    A.lay(wet * 0.7, np.array([0.030, 0.038, 0.018], F) * (1 + 0.3 * n2)[:, None], 0.40)
    g = fbm(np.stack([l[:, 0] * 0.04, l[:, 1] * 16, 0 * p[:, 0]], 1).astype(F), 5, 11, 4)
    A.lay(q("stick") * 1.0, np.array([0.190, 0.176, 0.150], F) * (1 + 0.25 * g)[:, None], 0.85)
    s = q("stone")
    A.lay(s * 1.0, np.array([0.150, 0.142, 0.125], F) * (1 + 0.18 * n1 + 0.18 * n2 + 0.10 * n3)[:, None], 0.85)
    A.h += s * 0.8 * n2
    A.lay(q("weed") * 1.0, np.array([0.050, 0.062, 0.022], F) * (1 + 0.3 * n2)[:, None], 0.45)
    A.lay(sm(0.45, 0.1, A.ao) * 0.5, (0.018, 0.018, 0.016), 0.92)
    A.r = np.clip(A.r, 0.14, 1)


SLOTS = {"fire": "Fire", "shell": "Warm", "lining": "Warm", "bracket": "Warm", "web": "Warm"}         # the helmet hangs indoors: no frost
# the slate stands here only as a place on the sheet: the one that is used is in td_cabin33_chalk.py
GROUPS = {"Inside": (lambda m: (stove(m), kettle(m), bedding(m), shelf_things(m)), paint_inside, 4096, 2048, 220.0, 2600), "Small": (lambda m: (slate(m, "_slate"), post(m), jar(m), net_float(m), watch(m), helmet(m), plate(m)), paint_small, 4096, 2048, 60.0, 900),
          "Cloth": (lambda m: (jumper(m), net(m)), paint_cloth, 4096, 2048, 90.0, 1500)}
