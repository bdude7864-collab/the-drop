"""THE DROP - what stands about in the pit office: chair, shelf of ledgers, plan chest, safe, clock. td_under24_props.py runs it. Millimetres. Every piece has its origin in the middle of its foot, the
clock in the middle of its back; one looks at it from -y here, Unreal's +y."""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, tint, unit
from td_under23_fronts import Front
from td_under24_chapel import grain, mud, oak
from td_under24_office import metals
from td_under24_paper import INK, MUD, OLD, PAPER, read, words

rng = np.random.default_rng
TAU = math.tau


def chair(m, o="SM_Under24_Chair"):
    """A clerk's chair of elm and beech. Whoever sits in it looks to -y here, Unreal's +y."""
    f = Front(m, o)
    a = np.linspace(0, TAU, 41)[:-1]
    seat = np.stack([212 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.72, 205 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.72 - 8], 1)
    m.slab("wood", seat, [], 34, 9, lambda q, h: np.column_stack([q, np.asarray(h, float) + 432 - 13 * np.exp(-((np.abs(q[:, 0]) - 82) / 75) ** 2 - ((q[:, 1] - 20) / 105) ** 2) * (np.asarray(h, float) > 0)]), step=26, obj=o, dens=1.2)
    legs = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            t, b = V3(sx * 140, sy * 135, 424), V3(sx * 205, sy * 212, 0)
            q = np.linspace(0, 1, 15)[:, None]
            prof = np.array([13, 14.5, 16.5, 18, 17, 14, 11.5, 15.5, 11.5, 15, 17.5, 17, 15, 13, 11.5])
            m.tube("wood", t + (b - t) * q, prof, 14, obj=o, dens=1.0)
            legs[sx, sy] = lambda v, t=t, b=b: t + (b - t) * v
    for p, q_, v in (((-1, -1), (1, -1), 0.52), ((-1, 1), (1, 1), 0.48), ((-1, -1), (-1, 1), 0.66), ((1, -1), (1, 1), 0.66)):
        A_, B_ = legs[p](v), legs[q_](v)
        s = np.linspace(0, 1, 9)[:, None]
        m.tube("wood", A_ + (B_ - A_) * s, [7.5, 8.5, 9.5, 11, 12, 11, 9.5, 8.5, 7.5], 10, obj=o, dens=0.8)
    back = lambda x, z: 168 + (z - 432) * 0.17 + 46 * (1 - (x / 215) ** 2) * sm(500, 860, z)      # noqa: E731
    for x in np.linspace(-150, 150, 6):                              # sticks, one of them gone
        if abs(x - 30) < 5:
            continue
        z = np.linspace(446, 838, 8)
        xx = x * (1 + 0.20 * (z - 446) / 392)
        m.tube("wood", np.stack([xx, back(xx, z), z], 1), [8, 9.5, 11, 11.5, 11, 9.5, 8, 7], 9, obj=o, dens=0.8)
    for sx in (-1, 1):
        z = np.linspace(440, 846, 9)
        xx = sx * (186 + 26 * (z - 440) / 406)
        m.tube("wood", np.stack([xx, back(xx * 0.98, z) - 4, z], 1), [12, 14, 15, 13, 11, 13, 15, 14, 12], 11, obj=o, dens=0.9)
    X, V = np.meshgrid(np.linspace(-232, 232, 23), np.linspace(0, 1, 7), indexing="ij")
    H = 78 - 20 * (np.abs(X) / 232) ** 2.4
    Z = 826 + V * H + 8 * (1 - (X / 232) ** 2)
    for off, fl in ((-9.0, False), (9.0, True)):
        m.grid("wood", np.stack([X, back(X, Z) + off, Z], -1), np.stack([X, V * 78], -1), flip=fl, obj=o, dens=1.2)
    for j, fl in ((0, True), (-1, False)):
        e = np.stack([X[:, j], back(X[:, j], Z[:, j]), Z[:, j]], 1)
        m.grid("wood", np.stack([e + [0, -9, 0], e + [0, 9, 0]], 1), np.stack([np.stack([X[:, 0], 0 * X[:, 0]], 1), np.stack([X[:, 0], 0 * X[:, 0] + 18], 1)], 1), flip=fl, obj=o, dens=0.8)


def book(m, o, M, at, thick, deep, high, kind, seed):
    """A ledger: two boards, a back, the leaves between them. In its own frame its back looks to -y, it stands on z = 0, its middle at x = 0."""
    d = dict(obj=o, dens=1.0)
    P = lambda *a: at + M @ V3(*a)                                   # noqa: E731
    for s in (-1, 1):
        m.box(kind, (0, 0, 0), (3.2, deep, high), 0.8, M, at=P(s * (thick / 2 - 1.6), deep / 2, high / 2), obj=o, dens=0.7)
    u, v = np.meshgrid(np.linspace(-1, 1, 6), np.linspace(0, 1, 3), indexing="ij")
    b = np.stack([u * thick / 2, -5.0 * (1 - u ** 2) * min(1.0, thick / 40), v * high], -1)
    m.grid(kind, b @ M.T + at, np.stack([u * thick / 2, v * high], -1), np.stack([u * 0.5, 0 * u + seed, v], -1), obj=o, dens=1.5)
    m.box("leaves", (0, 0, 0), (thick - 6.6, deep - 12, high - 11), 0.8, M, at=P(0, deep / 2 + 1, high / 2), **d)


kinds = ("calf", "cloth", "green", "red")


def shelf(m, o="SM_Under24_Shelf"):
    f, r = Front(m, o), rng(1893)
    W, D, H = 900.0, 160.0, 2000.0
    for x in (-W + 14, 0, W - 14):
        f.box("wood", x - 14, x + 14, -D, D - 10, 0, H - 34, 4, 0.8, (), (1, 1, 6))
    f.box("wood", -W - 16, W + 16, -D - 18, D, H - 34, H, 6, 0.9, (), (6, 1, 1))
    f.box("wood", -W, W, -D + 6, -D + 24, 0, 92, 4, 0.8, (), (6, 1, 1))
    f.plane("wood", -W, W, 0, H - 34, D - 10, 0.45)
    f.plane("wood", -W, W, 0, H - 34, D, 0.10, back=True)
    levels = (92.0, 470.0, 830.0, 1180.0, 1540.0)
    for k, z in enumerate(levels):
        for x0, x1 in ((-W + 28, -14), (14, W - 28)):
            sag = -7.0 if (k, x0 < 0) == (2, True) else 0.0
            m.box("wood", (0, 0, 0), (x1 - x0, 2 * D - 16, 24), 3, rot((0, 1, 0), 0.7 * (sag != 0)), at=V3((x0 + x1) / 2, -4, z - 12 + sag / 2), obj=o, dens=0.9, n=(4, 1, 1))
    # twenty-six ledgers were bound for this shelf and are used again and again, a little thicker or thinner; those below the line stood in mud
    lib = []
    for i in range(26):
        L = G.Mesh()
        at = V3(4000 + 160 * i, 0, 1500.0 if i < 17 else 150.0)
        t, h, d_ = float(r.uniform(20, 58)), float(r.uniform(240, 330)), float(r.uniform(200, 240))
        book(L, "_lib", np.eye(3), at, t, d_, h, kinds[int(r.choice(4, p=[0.45, 0.25, 0.18, 0.12]))], i)
        L.seat = at
        m += L
        lib.append((L, t, d_, h))

    def put(M, at, t, d_, h, wet):
        L, t0, d0, h0 = lib[int(r.integers(17, 26) if wet else r.integers(0, 17))]
        m.copies(L, M @ np.diag([t / t0, d_ / d0, h / h0]), at, obj=o)
    for k, z in enumerate(levels):
        for c, (x0, x1) in enumerate(((-W + 30, -16), (16, W - 30))):
            room_ = (levels[k + 1] if k < 4 else H - 34) - z - 30
            x = x0 + r.uniform(0, 30)
            stop = x1 - r.choice([20, 60, 180, 340], p=[0.35, 0.3, 0.2, 0.15])
            lean = 0.0
            while x < stop:
                t, h, d = float(r.uniform(16, 62)), float(min(room_, r.uniform(235, 335))), float(r.uniform(195, 245))
                if x + t > stop:
                    break
                if r.random() < 0.07:
                    lean = r.uniform(5, 14)
                    x += h * math.sin(math.radians(lean)) * 0.9
                M = rot((0, 1, 0), -lean) @ rot((0, 0, 1), r.normal(0, 0.8))
                lift = t / 2 * math.sin(math.radians(lean))
                put(M, V3(x + t / 2, -D + 26 + r.uniform(0, 26), z + 0.6 + lift), t, d, h, z < 500)
                x += t / math.cos(math.radians(lean)) + 0.8
                lean = max(0.0, lean - r.uniform(0, 1.2)) if lean > 2 else 0.0
            x = stop + 30
            while x < x1 - 235 and r.random() < 0.75:                # and in the gap a few that lie flat
                zz = z + 1
                for _ in range(int(r.integers(1, 4))):
                    t = float(r.uniform(22, 56))
                    M = rot((0, 0, 1), r.normal(0, 7)) @ np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])
                    put(M, V3(x, -D + 40, zz + t / 2), t, 220, 230, z < 500)
                    zz += t + 1
                x += 260
    for x, y, a, t in ((-520, -330, 24, 44), (-380, -420, -48, 30), (250, -300, 71, 52)):                   # these fell: open on their faces, wet through
        M = rot((0, 0, 1), a) @ np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])
        put(M, V3(x, y, t / 2 + 1), t, 225, 300, True)


def handle(m, o, x, y, z, dens=1.4):
    """A cup handle of iron: a quarter of a bowl on a plate."""
    u, v = np.meshgrid(np.linspace(0, math.pi, 13), np.linspace(0, math.pi / 2, 6), indexing="ij")
    P = np.stack([x + 38 * np.cos(u) * np.cos(v * 0.0 + 0.0) * 1.0, y - 22 * np.sin(u) * np.sin(v) - 1.0, z + 17 * np.cos(v) * np.sin(u) ** 0.5], -1)
    m.grid("iron", P, np.stack([u * 24, v * 22], -1), flip=False, obj=o, dens=dens, smooth=70)
    m.grid("iron", P + [0, 1.4, -1.0], np.stack([u * 24, v * 22], -1), flip=True, obj=o, dens=0.5, smooth=70)
    m.box("iron", (x, y - 0.8, z + 11), (92, 2, 20), 0.8, obj=o, dens=dens)


def plan_chest(m, o="SM_Under24_PlanChest"):
    f = Front(m, o)
    W, D, H = 550.0, 400.0, 900.0
    f.box("wood", -W, W, -D, D, H - 28, H, 7, 1.0, (), (4, 2, 1))
    f.box("wood", -W + 10, W - 10, -D + 14, D - 6, 0, 88, 6, 0.8, ("z",))
    for s in (-1, 1):
        f.box("wood", *sorted((s * (W - 8), s * (W - 34))), -D + 20, D - 6, 88, H - 28, 4, 0.9, ("z", "-z"))
    f.plane("wood", -W + 34, W - 34, 88, H - 28, D - 10, 0.1, back=True)
    f.box("wood", -W + 34, W - 34, -D + 60, D - 12, 90, H - 30, 2, 0.12)
    h = (H - 28 - 88 - 8) / 7
    for k in range(7):
        z = 92 + k * h
        y = -D + 20 - (176 if k == 4 else 7 if k == 2 else 0)
        f.box("wood", -W + 37, W - 37, y, y + 22, z + 2, z + h - 3, 4, 1.15)
        if k == 4:                                                   # one pulled out, its sheets soaked together
            for s in (-1, 1):
                f.box("wood", *sorted((s * (W - 44), s * (W - 58))), y + 22, -D + 62, z + 8, z + h - 12, 2, 0.6)
            f.box("wood", -W + 58, W - 58, y + 22, -D + 62, z + 8, z + 16, 1, 0.5)
            X, Y = np.meshgrid(np.linspace(-W + 74, W - 90, 24), np.linspace(y + 30, -D + 60, 8), indexing="ij")
            P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
            m.grid("sheet", np.stack([X, Y, z + 44 + (7 * fbm(P, 210, 5, 3) + 2.5 * fbm(P, 60, 6, 3)).reshape(X.shape) + 13 * sm(-W + 260, -W + 74, X)], -1), np.stack([X, Y], -1), obj=o, dens=1.1)
        for x in (-300, 300):
            handle(m, o, x, y, z + h / 2 - 6)
        f.box("iron", -52, 52, y - 2.4, y + 0.5, z + h / 2 - 19, z + h / 2 + 19, 0.8, 1.4)
        f.box("card", -44, 44, y - 3.0, y - 2.2, z + h / 2 - 12, z + h / 2 + 12, 0.2, 1.8)


def safe(m, o="SM_Under24_Safe"):
    f = Front(m, o)
    W, D, H, t = 300.0, 300.0, 900.0, 62.0
    Y = -D + 74.0                                                    # the body's face; the door closes in front of it
    for s in (-1, 1):
        f.box("iron", *sorted((s * W, s * (W - t))), Y, D, 40, H, 9, 1.0)
    f.box("iron", -W + t, W - t, Y, D, 40, 40 + t, 5, 0.9)
    f.box("iron", -W + t, W - t, Y, D, H - t, H, 9, 1.0)
    f.box("iron", -W + t, W - t, D - t, D, 40 + t, H - t, 3, 0.5)
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.lathe("iron", [(0.01, 0), (30, 0), (34, 8), (28, 24), (30, 42)], 16, at=(a * (W - 52), b * (D - 52) + (37 if b < 0 else 0), 0), obj=o, dens=0.9)
    f.box("wood", -W + t, W - t, Y + 40, D - t, 470, 490, 2, 0.9)    # one shelf and one little drawer, pulled, empty
    f.box("wood", -W + t + 6, W - t - 6, Y + 30, Y + 44, 494, 566, 2, 1.0)
    f.box("wood", -W + t, W - t, Y + 44, D - t, 568, 580, 2, 0.6)
    for s in (-1, 1):                                                # lips the bolts went behind
        f.box("iron", *sorted((s * (W - t), s * (W - t - 12))), Y + 6, Y + 24, 40 + t, H - t, 2, 0.8)
    # the door, hinged on the left, standing open
    M = rot((0, 0, 1), -112.0)
    hinge = V3(-W + 6, Y - 6, 0)
    P = lambda x, y, z: hinge + M @ V3(x, y, z)                      # noqa: E731
    w, z0, z1 = 2 * W - 12, 46.0, H - 6
    m.box("iron", (0, 0, 0), (w, 56, z1 - z0), 8, M, at=P(w / 2, -28, (z0 + z1) / 2), obj=o, dens=1.0)
    m.box("iron", (0, 0, 0), (w - 2 * t - 8, 34, z1 - z0 - 2 * t - 6), 4, M, at=P(w / 2, 16, (z0 + z1) / 2), obj=o, dens=1.0)
    for z in (230, 460, 690):                                        # three bolts, shot into nothing
        m.tube("bright", [P(w - t - 6, 16, z), P(w - t + 26, 16, z)], 13, 14, obj=o, dens=1.4)
    for z in (180, 760):
        m.tube("iron", [hinge + V3(0, 0, z - 48), hinge + V3(0, 0, z + 48)], 13, 14, obj=o, dens=1.0)
    m.lathe("brass", [(0.01, 34), (13, 33), (16, 26), (9, 17), (9, 6), (24, 3), (25, 0)], 20, M @ rot((1, 0, 0), 90), P(w - 170, -56, 520), obj=o, dens=1.4)
    m.box("brass", (0, 0, 0), (118, 12, 17), 4, M, at=P(w - 170, -86, 520), obj=o, dens=1.4)
    m.lathe("brass", [(0.01, 5), (21, 4), (23, 0)], 20, M @ rot((1, 0, 0), 90), P(w - 170, -56, 640), obj=o, dens=1.4)
    m.box("brass", (0, 0, 0), (150, 3, 62), 1, M, at=P(w / 2, -57, 760), obj=o, dens=1.4)                   # a plate, its maker polished away
    for x, z in ((40, 90), (40, 800), (w - 40, 90), (w - 40, 800), (w / 2, 90), (w / 2, 850)):
        m.lathe("iron", [(0.01, 7), (8, 5.5), (12, 0)], 12, M @ rot((1, 0, 0), 90), P(x, -56, z), obj=o, dens=1.0)


def clock(m, o="SM_Under24_Clock"):
    """An eight-sided wall clock with a drop below its dial. Ten past four."""
    f = Front(m, o)
    a = (np.arange(8) + 0.5) * TAU / 8
    R0 = 212 / math.cos(TAU / 16)
    ring = np.linspace(0, TAU, 49)[:-1]
    m.slab("wood", np.stack([R0 * np.cos(a), R0 * np.sin(a) + 90], 1), [np.stack([146 * np.cos(-ring), 146 * np.sin(-ring) + 90], 1)], 30, 7, lambda q, h: np.column_stack([q[:, 0], -np.asarray(h, float) - 83, q[:, 1]]), step=30, obj=o, dens=1.3)
    m.slab("wood", np.stack([(R0 - 34) * np.cos(a), (R0 - 34) * np.sin(a) + 90], 1), [], 70, 3, lambda q, h: np.column_stack([q[:, 0], -np.asarray(h, float) - 35, q[:, 1]]), step=60, obj=o, dens=0.6)
    P = np.array([(-118, -112), (-92, -268), (-40, -300), (40, -300), (92, -268), (118, -112)], float)
    m.slab("wood", P, [np.array([(-60, -140), (60, -140), (48, -246), (-48, -246)], float)[::-1]], 24, 4, lambda q, h: np.column_stack([q[:, 0], -np.asarray(h, float) - 66, q[:, 1]]), step=30, obj=o, dens=1.2)
    m.slab("wood", P * [0.94, 1] + [0, 0], [], 54, 3, lambda q, h: np.column_stack([q[:, 0], -np.asarray(h, float) - 27, q[:, 1]]), step=60, obj=o, dens=0.6)
    f.plane("dark", -62, 62, -250, -138, -62, 0.8)
    m.lathe("brass", [(146, 0), (150, 6), (156, 10), (160, 8), (163, 0)], 64, rot((1, 0, 0), 90), V3(0, -97, 90), obj=o, dens=1.3)
    m.lathe("dial", [(0.01, 0), (149, 0)], 64, rot((1, 0, 0), 90), V3(0, -84, 90), obj=o, dens=3.0)
    m.lathe("brass", [(0.01, 9), (5, 8.6), (6, 0)], 14, rot((1, 0, 0), 90), V3(0, -84, 90), obj=o, dens=2.0)
    for ang, le, w, y, tail in (((4 + 10 / 60) * 30, 74, 8.0, -87.0, 18), (60.0, 116, 5.6, -89.5, 26)):    # hour, minute: clockwise from twelve
        d = math.radians(ang)
        u, v = V3(math.sin(d), 0, math.cos(d)), V3(math.cos(d), 0, -math.sin(d))
        q = np.array([(-tail, 0.9), (0, 0.8), (le * 0.52, 0.55), (le * 0.66, 1.7), (le * 0.76, 1.0), (le * 0.80, 0.5), (le, 0.10)])
        L = [V3(0, y, 90) + u * s + v * w / 2 * k for s, k in q]
        Rr = [V3(0, y, 90) + u * s - v * w / 2 * k for s, k in q]
        G_ = np.stack([np.array(L), np.array(Rr)], 1)
        m.grid("hand", G_, np.stack([np.stack([q[:, 0], 0 * q[:, 0]], 1), np.stack([q[:, 0], 0 * q[:, 0] + w], 1)], 1), flip=False, obj=o, dens=2.0)
        m.grid("hand", G_ + [0, 0.8, 0], np.stack([np.stack([q[:, 0], 0 * q[:, 0]], 1), np.stack([q[:, 0], 0 * q[:, 0] + w], 1)], 1), flip=True, obj=o, dens=0.5)


def dial(px):
    S = int(300 * px)
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    c = S / 2
    for r_ in (141, 131):
        d.ellipse((c - r_ * px, c - r_ * px, c + r_ * px, c + r_ * px), outline=255, width=max(1, int(0.9 * px)))
    for i in range(60):
        a, w = i * TAU / 60, 2.6 if i % 5 == 0 else 0.8
        d.line([(c + 131 * px * math.sin(a), c - 131 * px * math.cos(a)), (c + 141 * px * math.sin(a), c - 141 * px * math.cos(a))], fill=255, width=max(1, int(w * px)))
    f = ImageFont.truetype(OLD, int(38 * px))
    for i, t in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        g = Image.new("L", (int(90 * px), int(60 * px)), 0)
        ImageDraw.Draw(g).text((45 * px, 30 * px), t, font=f, fill=255, anchor="mm", stroke_width=int(0.7 * px))
        g = g.rotate(-30 * i, expand=True, resample=Image.BICUBIC)
        a = i * TAU / 12
        p = (int(c + 107 * px * math.sin(a) - g.width / 2), int(c - 107 * px * math.cos(a) - g.height / 2))
        im.paste(255, p, g)
    return np.asarray(im, F) / 255


def paint_room(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 42, 2, 5), fbm(p, 5, 3, 3)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.021), 0.6)
    w = q("wood")
    ob = {k: A.of("SM_Under24_" + k) for k in ("Chair", "Shelf", "PlanChest", "Safe", "Clock")}
    oak(A, w & ob["Chair"], (0.078, 0.050, 0.029), 61, coat=(0.044, 0.024, 0.014), worn=0.78, tide=600.0, gloss=0.56, rel=0.4)
    oak(A, w & ob["Shelf"], (0.070, 0.050, 0.031), 62, tide=600.0, gloss=0.66, rel=0.6)
    oak(A, w & ob["PlanChest"], (0.076, 0.050, 0.029), 63, coat=(0.043, 0.023, 0.013), worn=0.62, tide=600.0, gloss=0.58, rel=0.45)
    oak(A, w & ob["Safe"], (0.080, 0.056, 0.034), 64, tide=600.0, gloss=0.62)
    oak(A, w & ob["Clock"], (0.066, 0.038, 0.022), 65, coat=(0.034, 0.016, 0.010), worn=0.45, tide=0, gloss=0.54, rel=0.3)
    # ledgers: calf and cloth gone soft, red labels on their backs, leaves swollen
    s = np.zeros(A.k, bool)
    for part, col, rough in (("calf", (0.074, 0.045, 0.025), 0.66), ("cloth", (0.026, 0.025, 0.027), 0.88), ("green", (0.022, 0.029, 0.022), 0.86), ("red", (0.050, 0.020, 0.015), 0.82)):
        k = q(part)
        if not k.any():
            continue
        s |= k
        A.lay(k * 1.0, np.array(col, F) * (1 + 0.28 * n2 + 0.16 * n3 + 0.30 * np.sin(np.floor(x / 37) * 3.1 + np.floor(z / 330)))[:, None].clip(0.3), rough + 0.06 * n2)
    back = s & (np.abs(l[:, 0]) <= 0.501) & (l[:, 2] >= -0.001) & (l[:, 2] <= 1.001) & (l[:, 1] >= 0) & (l[:, 1] < 400)
    lab = back & (np.abs(l[:, 2] - 0.72) < 0.085)
    A.lay(lab * 0.9, np.where((np.mod(l[:, 1], 3) < 1.6)[:, None], (0.072, 0.020, 0.014), (0.170, 0.135, 0.085)), 0.75)
    tx = fbm(np.stack([l[:, 0] * 60, l[:, 1] * 40, l[:, 2] * 300], 1), 6, 66, 3, 0.6)
    A.lay(lab * (np.abs(np.mod(l[:, 2] * 40, 1) - 0.5) < 0.22) * sm(-0.05, 0.1, tx) * (np.abs(l[:, 0]) < 0.36) * 0.75, np.where((np.mod(l[:, 1], 3) < 1.6)[:, None], (0.150, 0.105, 0.045), (0.03, 0.025, 0.02)), 0.65)
    band = back * np.exp(-((np.abs(np.mod(l[:, 2] * 5 + 0.5, 1) - 0.5)) / 0.035) ** 2)
    A.h += band * 1.6
    A.lay(s * sm(0.05, 0.45, n2 + 0.5 * n3) * 0.45, (0.120, 0.092, 0.060), 0.85)
    A.lay(s * np.clip(0.40 + 0.5 * n1 + 0.5 * n2, 0, 1) * 0.60, (0.018, 0.015, 0.011), 0.75)
    A.lay(s * sm(0.75, 1.0, l[:, 2]) * (l[:, 2] < 1.01) * back * 0.4, MUD, 0.8)
    lv = q("leaves")
    A.lay(lv * 1.0, PAPER * 0.60 * (1 + 0.22 * np.sin(x * 4 + 3 * n2) * 1.0 + 0.12 * n2)[:, None], 0.86)
    A.h += lv * 0.25 * np.sin(x * 4 + 3 * n2)
    A.lay(lv * np.clip(0.35 + 0.8 * n2, 0, 1) * 0.6, (0.085, 0.060, 0.034), 0.85)
    mud(A, (s | lv) * 1.0, 600.0, n1, n2, n3)
    A.lay((s | lv) * sm(0.5, 0.95, A.n[:, 2]) * np.clip(0.5 + 0.5 * n2, 0, 1) * 0.7, MUD * 1.2, 0.7)
    sh = q("sheet")
    A.lay(sh * 1.0, PAPER * 0.82 * (1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.60)
    A.lay(sh * np.clip(0.3 + 0.8 * n2, 0, 1) * 0.55, (0.120, 0.085, 0.048), 0.62)
    ln = np.minimum(np.abs(np.mod(x + 0.35 * y + 14 * n1, 96) - 48), np.abs(np.mod(y - 0.2 * x, 70) - 35))
    A.lay(sh * sm(0.7, 0.2, ln) * 0.45, (0.080, 0.050, 0.040), 0.6)
    c = q("card")
    A.lay(c * 1.0, PAPER * 0.75 * (1 + 0.12 * n2)[:, None], 0.82)
    A.lay(c * sm(0.10, 0.22, fbm(p * V3(0.35, 1, 1).astype(F), 5, 67, 3, 0.6)) * (np.abs(np.mod(z, 9) - 4.5) < 1.8) * 0.6, INK * 1.4, 0.7)
    mud(A, c * 1.0, 600.0, n1, n2, n3)
    metals(A, 600.0, n1, n2, n3)
    si = q("iron") & ob["Safe"]                                      # the safe was painted green once
    g = 0 if not si.any() else si * sm(0.44, 0.38, 0.60 * fbm(p, 100, 68, 6, 0.62) + 0.32 * A._edge + 0.10) * (z > 40) * sm(-30, 20, z - 600 - 14 * n1 - 9 * n2)
    if si.any():
        A.lay(g * 0.92, np.array([0.019, 0.024, 0.019], F) * (1 + 0.2 * n2)[:, None], 0.58, 0.0)
    b = q("bright")
    A.lay(b * 1.0, np.array([0.160, 0.152, 0.142], F) * (1 + 0.2 * n2)[:, None], 0.42, 0.8)
    A.lay(b * sm(-0.1, 0.35, n2 + 0.4 * n3) * 0.8, (0.085, 0.042, 0.022), 0.75, 0.05)
    A.lay(q("dark") * 1.0, (0.005, 0.005, 0.0045), 0.85)
    d = q("dial")
    if d.any():
        px = 6.0
        A.lay(d * 1.0, np.array([0.400, 0.370, 0.285], F) * (1 + 0.07 * n1 + 0.08 * n2)[:, None], 0.62)
        t = d * read(dial(px), px, x + 150, 150 - (z - 90))
        A.lay(t * np.clip(0.92 + 0.3 * n3, 0, 1), (0.018, 0.016, 0.015), 0.6)
        r0 = np.hypot(x, z - 90)
        A.lay(d * sm(96, 150, r0 + 26 * n2) * 0.55, (0.140, 0.100, 0.055), 0.72)
        A.lay(d * sm(0.012, 0.003, np.abs(fbm(p, 52, 69, 5, 0.6))) * 0.5, (0.06, 0.045, 0.03), 0.7)
        A.lay(d * np.clip(0.20 + 0.6 * n2 + 0.3 * n1, 0, 1) * 0.40, MUD * 1.2, 0.72)
    A.lay(q("hand") * 1.0, np.array([0.012, 0.011, 0.012], F) * (1 + 0.3 * n3)[:, None], 0.50, 0.2)
    A.r = np.maximum(A.r, 0.34)


GROUPS = {"Room": (lambda m: (chair(m), plan_chest(m), safe(m), clock(m)), paint_room, 4096, 2048, 120.0, 2400), "Shelf": (shelf, paint_room, 4096, 2048, 90.0, 2400)}
