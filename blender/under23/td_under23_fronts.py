"""THE DROP - the fronts of Low Bank Row: Webb's shop and the house beside it. td_under23_street.py runs it. Millimetres; the street is at -y, whoever stands in it reads from -x to +x."""
import math

import numpy as np

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, sm, tint, unit

K.SLOTS["glass"] = "Glass"
K.TILES["brick"] = ("Brick", 2700.0)                                 # twelve stretchers wide, thirty-six courses high; both houses share it
rng = np.random.default_rng
TAU = math.tau
MUD = np.array([0.060, 0.047, 0.033], F)
DRY = np.array([0.165, 0.137, 0.100], F)
EAVES, THICK = 6400.0, 350.0


class Front:
    """Puts boxes, panes and planes into a mesh, all of one object."""

    def __init__(self, m, o):
        self.m, self.o = m, o

    def box(self, part, x0, x1, y0, y1, z0, z1, r=3.0, dens=1.0, skip=(), n=(1, 1, 1)):
        self.m.box(part, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), r, obj=self.o, dens=dens, skip=skip, n=n)

    def plane(self, part, x0, x1, z0, z1, y, dens=1.0, back=False, nx=2, nz=2, relief=None):
        X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz), indexing="ij")
        Y = 0 * X + y + (relief(X, Z) if relief else 0)
        self.m.grid(part, np.stack([X, Y, Z], -1), np.stack([X, Z], -1), flip=back, obj=self.o, dens=dens)

    def side(self, part, y0, y1, z0, z1, x, dens=1.0, out=1):
        Y, Z = np.meshgrid([y0, y1], [z0, z1], indexing="ij")
        self.m.grid(part, np.stack([0 * Y + x, Y, Z], -1), np.stack([Y, Z], -1), flip=out < 0, obj=self.o, dens=dens)

    def flat(self, part, x0, x1, y0, y1, z, dens=1.0, up=True):
        X, Y = np.meshgrid([x0, x1], [y0, y1], indexing="ij")
        self.m.grid(part, np.stack([X, Y, 0 * X + z], -1), np.stack([X, Y], -1), flip=not up, obj=self.o, dens=dens)

    def extrude(self, part, prof, x0, x1, dens=1.0):
        """A moulding along x. prof: (y, z) from its lower back edge round the front to its upper back edge."""
        P = np.asarray(prof, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        X = np.stack([np.full(len(P), x0), np.full(len(P), x1)])
        self.m.grid(part, np.stack([X, np.stack([P[:, 0]] * 2), np.stack([P[:, 1]] * 2)], -1), np.stack([X, np.stack([s, s])], -1), flip=False, obj=self.o, dens=dens, smooth=35)
        c = P.mean(0)
        for x, sg in ((x0, -1), (x1, 1)):
            V = np.concatenate([[[x, *c]], np.column_stack([np.full(len(P), x), P])])
            j = np.arange(len(P))
            T = np.stack([0 * j, 1 + j, 1 + (j + 1) % len(P)], 1)
            self.m.add(part, V, T[:, ::-1] if sg > 0 else T, V[:, 1:], obj=self.o, dens=dens)

    def panels(self, part, x0, x1, z0, z1, y, cols, deep=16, rail=78, dens=1.0):
        """Framed timber: a board with rails on it."""
        self.plane(part, x0, x1, z0, z1, y + deep, dens)
        self.box(part, x0, x1, y, y + deep, z0, z0 + rail * 1.35, 4, dens, ("y",))
        self.box(part, x0, x1, y, y + deep, z1 - rail, z1, 4, dens, ("y",))
        e = np.linspace(x0, x1 - rail, cols + 1)
        for a in e:
            self.box(part, a, a + rail, y, y + deep, z0 + rail * 1.35, z1 - rail, 4, dens, ("y", "z", "-z"))
        for a, b in zip(e[:-1], e[1:]):                              # the raised field in the middle of each panel
            self.box(part, a + rail + 34, b - 34, y + 5, y + deep, z0 + rail * 1.35 + 34, z1 - rail - 34, 5, dens, ("y",))

    def sash(self, x, z0, z1, w, y, cols=2):
        """A box frame with two sashes, the lower one behind the upper one. x: its middle."""
        a, b, mid = x - w / 2, x + w / 2, (z0 + z1) / 2
        for p, q in ((a, a + 62), (b - 62, b)):
            self.box("sash", p, q, y - 22, y + 74, z0, z1, 3, 0.8)
        self.box("sash", a + 62, b - 62, y - 22, y + 74, z1 - 58, z1, 3, 0.8)
        self.box("sash", a + 62, b - 62, y - 30, y + 74, z0, z0 + 42, 3, 0.8)
        for lo, hi, yy in ((mid - 20, z1 - 58, y), (z0 + 42, mid + 24, y + 38)):
            for p, q in ((a + 62, a + 104), (b - 104, b - 62)):
                self.box("sash", p, q, yy, yy + 34, lo, hi, 2, 0.8)
            self.box("sash", a + 104, b - 104, yy, yy + 34, lo, lo + (44 if yy == y else 70), 2, 0.8)
            self.box("sash", a + 104, b - 104, yy, yy + 34, hi - 44, hi, 2, 0.8)
            e = np.linspace(a + 104, b - 104, cols + 1)
            for k in e[1:-1]:
                self.box("sash", k - 10, k + 10, yy + 4, yy + 30, lo + 44, hi - 44, 2, 0.8)
            self.plane("glass", a + 100, b - 100, lo + 40, hi - 40, yy + 18, 0.8)

    def upper(self, W, windows, z0, wz=(3900.0, 5500.0), wide=950.0):
        """Brick from z0 to the eaves with sash windows, stone over and under them."""
        a, b = wz
        x = [-W / 2]
        self.plane("brick", -W / 2, W / 2, z0, a - 130, 0, 0.01)
        for c in windows:
            self.plane("brick", x[-1], c - wide / 2, a - 130, EAVES - 170, 0, 0.01)
            self.plane("brick", c - wide / 2, c + wide / 2, b + 220, EAVES - 170, 0, 0.01)
            x.append(c + wide / 2)
            self.box("stone", c - wide / 2 - 130, c + wide / 2 + 130, -14, 120, b, b + 220, 5, 0.75)
            self.box("stone", c - wide / 2 - 70, c + wide / 2 + 70, -72, 130, a - 130, a, 7, 0.75)
            for s in (-1, 1):
                self.side("brick", 0, 130, a, b, c + s * wide / 2, 0.01, -s)
            self.sash(c, a, b, wide, 104)
            self.plane("room", c - wide / 2, c + wide / 2, a, b, 330, 0.10)
        self.plane("brick", x[-1], W / 2, a - 130, EAVES - 170, 0, 0.01)
        self.box("brick", -W / 2, W / 2, -34, 40, EAVES - 170, EAVES - 85, 3, 0.01)
        self.box("brick", -W / 2, W / 2, -68, 40, EAVES - 85, EAVES, 3, 0.01)
        for s in (-1, 1):
            self.side("brick", 0, THICK, 0, EAVES, s * W / 2, 0.01, s)
        self.flat("brick", -W / 2, W / 2, 0, THICK, EAVES, 0.01)
        self.plane("back", -W / 2, W / 2, 2600, EAVES, THICK, 0.02, back=True)


def room(f, x0, x1, z0, z1, y0, y1):
    f.plane("room", x0, x1, z0, z1, y1, 0.34)
    f.flat("room", x0, x1, y0, y1, z0, 0.25)
    f.flat("room", x0, x1, y0, y1, z1, 0.12, False)
    f.side("room", y0, y1, z0, z1, x0, 0.25, 1)
    f.side("room", y0, y1, z0, z1, x1, 0.25, -1)


def goods(f, x0, x1, z, y, r, thick=1.0):
    """Jars and tins in a row, some of them on their side."""
    x = x0 + r.uniform(20, 60)
    while x < x1 - 60:
        k, m, o = r.random(), f.m, f.o
        at = V3(x, y + r.uniform(-26, 26), z)
        if k < 0.46:                                                 # a jar with a ground lid
            R, h = r.uniform(42, 66), r.uniform(150, 235)
            m.lathe("jar", [(0.01, 0), (R - 6, 0), (R, 8), (R, h * 0.80), (R * 0.74, h * 0.90), (R * 0.74, h * 0.94), (R * 0.84, h * 0.95), (R * 0.84, h), (R * 0.3, h + 8), (R * 0.26, h + 26), (0.01, h + 32)], 18, at=at, obj=o, dens=0.7)
            x += 2 * R + r.uniform(8, 60)
        elif k < 0.84:                                               # a tin
            R, h = r.uniform(38, 60), r.uniform(80, 170)
            if r.random() < 0.2:
                m.lathe("tin", [(0.01, 0), (R, 0), (R, h), (0.01, h)], 18, K.rot((0, 1, 0), 90) @ K.rot((0, 0, 1), r.uniform(0, 90)), at + V3(-h / 2, 0, R), obj=o, dens=0.7)
            else:
                m.lathe("tin", [(0.01, 0), (R - 1, 0), (R + 1.5, 2), (R, 6), (R, h - 6), (R + 1.5, h - 2), (R - 2, h), (R - 3, h - 4), (0.01, h - 4)], 18, at=at, obj=o, dens=0.7)
            x += 2 * R + r.uniform(6, 40)
        else:
            w, h = r.uniform(90, 160), r.uniform(70, 120)
            m.box("tin", at + V3(w / 2 - 40, 0, h / 2), (w, 90, h), 3, K.rot((0, 0, 1), r.uniform(-9, 9)), obj=o, dens=0.7)
            x += w + r.uniform(10, 50)


def webb(m, o="SM_Under23_Front_Webb"):
    f, r, W = Front(m, o), rng(8), 5400.0
    H = W / 2
    # pilasters with a plinth, a sunk panel and a console on top
    for s in (-1, 1):
        a, b = sorted((s * H, s * (H - 240)))
        f.box("paint", a, b, -72, 40, 0, 2580, 5, 1.0, ("y",))
        f.box("paint", a - 14 * (s > 0), b + 14 * (s < 0), -100, 30, 0, 300, 6, 1.0, ("y",))
        for x0, x1, z0, z1 in ((a + 26, b - 26, 360, 392), (a + 26, b - 26, 2340, 2372), (a + 26, a + 52, 392, 2340), (b - 52, b - 26, 392, 2340)):
            f.box("paint", x0, x1, -84, -70, z0, z1, 3, 0.9, ("y",))
        for k, (z0, z1, out) in enumerate(((2440, 2470, 92), (2470, 2530, 108), (2530, 2580, 128))):
            f.box("paint", a - 10 * (s > 0), b + 10 * (s < 0), -out, 30, z0, z1, 5, 0.9, ("y",))
        t = np.linspace(0, 1, 22)
        prof = np.stack([-(66 + 118 * t ** 1.5 + 26 * np.sin(t * TAU * 1.0)), 2580 + 540 * t], 1)
        f.extrude("paint", np.concatenate([[[20, 2580]], prof, [[20, 3120]]]), a + 14, b - 14, 0.9)
    # fascia and cornice
    f.box("paint", -H + 200, H - 200, -8, 60, 2580, 3120, 4, 0.7, ("y",))
    for z in (2596, 3088):
        f.box("paint", -H + 226, H - 226, -26, -6, z, z + 26, 6, 0.8, ("y",))
    f.extrude("paint", [[20, 3112], [-40, 3112], [-46, 3134], [-78, 3150], [-96, 3172], [-150, 3178], [-168, 3190], [-176, 3214], [-176, 3232], [20, 3262]], -H - 20, H + 20, 0.8)
    # below the windows, and the windows: joiners made two of everything, so the right one is the left one again, but for its goods and a pane
    first = len(m.isl)
    for s in (-1,):
        a, b = sorted((s * (H - 240), s * 480))
        f.panels("paint", a, b, 0, 760, -6, 4, dens=0.95)
        f.box("paint", a, b, -34, -2, 0, 150, 6, 0.95, ("y",))
        f.box("paint", a - 6, b + 6, -66, 96, 760, 808, 9, 0.95)
        z0, z1 = 808, 2480
        for p, q in ((a, a + 64), (b - 64, b)):
            f.box("paint", p, q, 0, 78, z0, 2582, 5, 0.95)
        f.box("paint", a + 64, b - 64, 0, 78, z0, z0 + 58, 5, 0.95)
        f.box("paint", a + 64, b - 64, 0, 78, z1 - 56, 2582, 5, 0.95)
        e = np.linspace(a + 64, b - 64, 4)
        for k in e[1:-1]:
            f.box("paint", k - 21, k + 21, 6, 72, z0 + 58, z1 - 56, 7, 0.95)
        f.box("paint", a + 64, b - 64, 2, 68, 2060, 2104, 7, 0.95)
        for i, (p, q) in enumerate(zip(e[:-1], e[1:])):
            f.plane("glass", p + 18, q - 18, z0 + 54, 2064, 44, 0.95)
            f.plane("glass", p + 18, q - 18, 2100, z1 - 52, 44, 0.95)
        room(f, a + 20, b - 20, 800, 2560, 80, 660)
        for z in (1290, 1700):
            f.box("shelf", a + 24, b - 24, 470, 660, z - 26, z, 3, 0.6, ("y",))
    pair = [i for i in m.isl[first:]]
    lost = False
    for i in pair:
        c = i["P"].reshape(-1, 3).mean(0)
        if i["part"] == "glass" and c[2] > 2150 and abs(c[0] + 1470) < 60:                                  # one of the small lights is gone on that side
            lost = True
            continue
        m.isl.append(dict(i, P=i["P"] + V3(2940, 0, 0), ref=i))
    assert lost
    for a, b in ((-H + 240, -480), (480, H - 240)):
        for z in (1290, 1700):
            goods(f, a + 60, b - 80, z, 560, r)
        goods(f, a + 180, b - 260, 806, 250, r)
    # the door stands back
    for s in (-1, 1):
        f.side("paint", 0, 330, 0, 2480, s * 480, 0.7, -s)
        f.box("paint", *sorted((s * 480, s * 452)), 60, 300, 420, 446, 4, 0.7)
        f.box("paint", *sorted((s * 480, s * 430)), 300, 372, 70, 2480, 5, 0.9)
    f.flat("paint", -480, 480, 0, 330, 2480, 0.5, False)
    f.box("stone", -480, 480, -70, 380, -40, 70, 9, 0.8)
    f.box("paint", -430, 430, 300, 372, 2076, 2128, 5, 0.9)
    f.box("paint", -430, 430, 300, 372, 2424, 2480, 5, 0.9)
    f.plane("glass", -432, 432, 2124, 2428, 340, 0.8)
    f.panels("door", -428, 428, 72, 1010, 318, 2, 14, 112, 1.0)
    for x0, x1 in ((-428, -316), (316, 428)):
        f.box("door", x0, x1, 318, 352, 1010, 2074, 4, 1.0)
    f.box("door", -316, 316, 318, 352, 1964, 2074, 4, 1.0)
    f.plane("glass", -318, 318, 1008, 1966, 338, 0.9)
    f.box("iron", -120, 120, 308, 320, 880, 936, 3, 1.4)
    m.lathe("brass", [(0.01, 62), (20, 60), (29, 48), (28, 34), (13, 22), (11, 8), (30, 4), (31, 0)], 24, K.rot((1, 0, 0), 90), V3(368, 318, 1060), obj=o, dens=1.6)
    f.plane("room", -480, 480, 70, 2480, 660, 0.2)
    f.upper(W, (-1250.0, 1250.0), 3240)


def house(m, o="SM_Under23_Front_House"):
    """The one next door: brick down to the ground, a door with a light over it, a window somebody boarded up, two sashes above."""
    f, r, W = Front(m, o), rng(5), 4500.0
    H, D0, D1, W0, W1 = W / 2, -1730.0, -770.0, 125.0, 1375.0
    for x0, x1, z0, z1 in ((-H, D0, 0, 3150), (D0, D1, 2700, 3150), (D1, W0, 0, 3150), (W0, W1, 0, 770), (W0, W1, 2720, 3150), (W1, H, 0, 3150)):
        f.plane("brick", x0, x1, z0, z1, 0, 0.01)
    for x, z0, z1, s in ((D0, 0, 2480, 1), (D1, 0, 2480, -1), (W0, 900, 2500, 1), (W1, 900, 2500, -1)):
        f.side("brick", 0, 135, z0, z1, x, 0.01, s)
    f.box("stone", -H - 6, D0, -34, 10, 0, 270, 7, 0.8, ("y",))
    f.box("stone", D1, H + 6, -34, 10, 0, 270, 7, 0.8, ("y",))
    f.box("stone", D0 - 120, D1 + 120, -18, 135, 2480, 2700, 6, 0.8)
    f.box("stone", W0 - 120, W1 + 120, -18, 135, 2500, 2720, 6, 0.8)
    f.box("stone", W0 - 70, W1 + 70, -74, 135, 770, 900, 8, 0.8)
    f.box("stone", -H - 20, H + 20, -52, 20, 3150, 3290, 9, 0.7, ("y",))
    f.box("stone", D0 - 90, D1 + 90, -330, 140, -60, 62, 12, 0.9)
    # the door in its frame, a light over it
    for a, b in ((D0, D0 + 72), (D1 - 72, D1)):
        f.box("paint", a, b, 92, 170, 62, 2480, 6, 0.9)
    f.box("paint", D0 + 72, D1 - 72, 92, 170, 2404, 2480, 6, 0.9)
    f.box("paint", D0 + 72, D1 - 72, 92, 170, 2086, 2146, 6, 0.9)
    f.plane("glass", D0 + 68, D1 - 68, 2142, 2408, 130, 1.0)
    for x in (D0 + 72 + 272, D1 - 72 - 272):
        f.box("paint", x - 9, x + 9, 116, 144, 2146, 2404, 3, 0.8)
    f.panels("door2", D0 + 74, D1 - 74, 66, 1010, 122, 2, 15, 108, 1.1)
    f.panels("door2", D0 + 74, D1 - 74, 1010, 2084, 122, 2, 15, 108, 1.1)
    f.box("iron", (D0 + D1) / 2 - 105, (D0 + D1) / 2 + 105, 108, 123, 1000, 1052, 3, 1.4)
    m.lathe("iron", [(0.01, 58), (22, 56), (30, 44), (27, 28), (12, 18), (10, 6), (30, 3), (31, 0)], 22, K.rot((1, 0, 0), 90), V3(D1 - 130, 122, 1090), obj=o, dens=1.5)
    q = np.linspace(-0.25, 1.25, 26) * math.pi                       # a knocker: a ring in a boss
    m.tube("iron", np.stack([(D0 + D1) / 2 + 46 * np.cos(q), 98 + 0 * q, 1560 + 52 * np.sin(q) * -1], 1), 7, 9, obj=o, dens=1.5)
    m.lathe("iron", [(0.01, 34), (18, 30), (26, 14), (30, 0)], 18, K.rot((1, 0, 0), 90), V3((D0 + D1) / 2, 122, 1590), obj=o, dens=1.5)
    f.plane("room", D0, D1, 1900, 2480, 420, 0.2)
    # the window, and five boards somebody nailed over it in a hurry
    f.sash((W0 + W1) / 2, 900, 2500, W1 - W0, 104, 3)
    f.plane("room", W0, W1, 900, 2500, 330, 0.2)
    for i, (z, deg, a, b) in enumerate(((1010, 1.2, -70, 60), (1290, -2.1, -110, 95), (1585, 0.8, -60, 120), (1880, -1.0, -95, 70), (2230, 7.5, -120, 105))):
        x0, x1 = W0 + a, W1 + b
        M = K.rot((0, 1, 0), deg)
        c = V3((x0 + x1) / 2, -34 - 3 * (i == 4) * 10, z)
        m.box("board", (0, 0, 0), (x1 - x0, 27, r.uniform(165, 215)), 3, M, at=c, obj=o, dens=1.1, n=(6, 1, 1))
        for s in (-1, 1):
            for dz in (-48, 52):
                m.box("iron", (0, 0, 0), (12, 5, 12), 1, M, at=c + M @ V3(s * ((x1 - x0) / 2 - 58 + 4 * dz / 50), -15, dz), obj=o, dens=2.0)
    f.upper(W, (-1150.0, 850.0), 3290)


def bricks(x, z):
    """English bond. Returns how far from the nearest joint, and a number for every brick."""
    row = np.floor(z / 75.0)
    head = (row.astype(int) % 2) == 1
    L = np.where(head, 112.5, 225.0)
    u = (x + 3000 + np.where(head, 56.2, 0)) / L
    col = np.floor(u)
    d = np.minimum((u - col) * L, (1 - (u - col)) * L)
    e = z - row * 75.0
    a = np.sin(row * 127.1 + col * 311.7) * 43758.5453
    return np.minimum(d, np.minimum(e, 75 - e)), a - np.floor(a), head


def paint_front(A):
    p, l, q = A.p, A.l, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    shift = A._obj.astype(F) * 7717.0
    P = p + np.stack([shift, 0 * shift, 0 * shift], 1)
    n1, n2, n3 = fbm(P, 700, 1, 4), fbm(P, 90, 2, 5), fbm(P, 11, 3, 4)
    down = fbm(P * V3(1, 1, 0.05).astype(F), 26, 4, 4, 0.6)          # what runs down a wall
    A.lay(np.ones(A.k), (0.05, 0.045, 0.04), 0.6)
    st = q("stone")
    A.lay(st * 1.0, np.array([0.215, 0.190, 0.150], F) * (1 + 0.18 * n2 + 0.16 * n3)[:, None], 0.55)
    A.h += st * (0.8 * n3 + 0.8 * n2)
    A.lay(st * np.clip(0.42 + 0.7 * n2 + 0.5 * down, 0, 1) * 0.78, (0.026, 0.023, 0.019), 0.45)
    # timber: paint in thick old coats, burst and lifted, black oak under it
    edge = sm(0.22, 0.60, 1 - A.rays(20, 12.0, inner=True, bias=0.3))
    for part, col in (("paint", (30, 52, 42)), ("door", (74, 26, 22)), ("door2", (34, 44, 62)), ("sash", (150, 142, 122))):
        k = q(part)
        if not k.any():
            continue
        up = np.where((np.abs(A.n[:, 2]) < 0.8), z, x)               # the grain runs along the rails and up the stiles, near enough
        g = fbm(np.stack([x + y, up / 22, 0 * x], 1), 9, 6, 4, 0.6)
        A.lay(k * 1.0, tint(*col) * (1 + 0.18 * n1 + 0.14 * n2 + 0.05 * n3)[:, None], 0.30 + 0.10 * n2)
        A.h += k * (0.30 * n3 + 0.35 * g)
        crk = fbm(np.stack([x + y, up / 5, 0 * x], 1), 15, 7, 4, 0.6, 1)
        A.lay(k * sm(0.40, 0.58, crk) * 0.7, (0.012, 0.011, 0.009), 0.6)
        A.h -= k * 0.9 * sm(0.40, 0.58, crk)
        w = 0.60 * fbm(P, 130, 8, 6, 0.62) + 0.34 * edge + 0.22 * crk + 0.25 * sm(2600, 700, z)
        off = k * sm(0.36, 0.385, w)
        A.lay(k * sm(0.325, 0.360, w) * (1 - off) * 0.6, tint(*[min(255, v * 1.7 + 22) for v in col]), 0.5)    # an older coat round the bare places
        A.lay(off, np.array([0.052, 0.041, 0.030], F) * (1 + 0.55 * g + 0.2 * n3)[:, None], 0.46)
        A.h -= off * 1.1
        A.lay(k * np.clip(0.30 + 0.6 * n2 + 0.6 * down, 0, 1) * 0.55, (0.020, 0.017, 0.013), 0.32)
    A.lay(q("shelf") * 1.0, np.array([0.050, 0.038, 0.027], F) * (1 + 0.3 * n2)[:, None], 0.5)
    bo = q("board")
    if bo.any():
        gr = fbm(np.stack([x / 24, y, z], 1), 11, 21, 4, 0.6)
        A.lay(bo * 1.0, np.array([0.058, 0.045, 0.032], F) * (1 + 0.65 * gr + 0.25 * n2)[:, None], 0.40 + 0.1 * n2)
        ck = fbm(np.stack([x / 30, y, z], 1), 16, 22, 4, 0.6, 1)
        A.lay(bo * sm(0.40, 0.60, ck) * 0.75, (0.010, 0.008, 0.006), 0.6)
        A.h += bo * (0.8 * gr - 1.6 * sm(0.40, 0.60, ck))
    ir = q("iron")
    A.lay(ir * 1.0, np.array([0.085, 0.042, 0.022], F) * (1 + 0.4 * n3)[:, None], 0.6, 0.3)
    A.lay(q("brass") * 1.0, np.array([0.20, 0.135, 0.050], F) * (1 + 0.3 * n2)[:, None], 0.38, 0.8)
    A.lay(q("brass") * sm(-0.2, 0.4, n2) * 0.7, (0.050, 0.058, 0.040), 0.65, 0.2)
    # inside
    rm = q("room", "back")
    stripe = 0.5 + 0.5 * np.sin(x * TAU / 118)
    A.lay(rm * 1.0, np.array([0.046, 0.036, 0.026], F) * (1 + 0.35 * n2 + 0.12 * sm(0.6, 0.9, stripe))[:, None], 0.7)
    A.lay(rm * np.clip(0.4 + 0.8 * n1 + 0.7 * down, 0, 1) * 0.6, (0.016, 0.013, 0.010), 0.4)
    j = q("jar")
    tone = np.sin(np.floor(x / 70) * 3.7 + np.floor(z / 300))
    A.lay(j * 1.0, np.where((tone > 0.2)[:, None], (0.050, 0.075, 0.058), np.where((tone > -0.5)[:, None], (0.085, 0.045, 0.016), (0.105, 0.105, 0.090))), 0.14)
    t = q("tin")
    A.lay(t * 1.0, np.array([0.105, 0.046, 0.021], F) * (1 + 0.5 * n2 + 0.3 * n3)[:, None], 0.62, 0.3)
    A.lay(t * sm(0.05, 0.4, n2 + 0.3 * n3) * 0.8, np.where((np.sin(np.floor(x / 90) * 2.3) > 0)[:, None], (0.110, 0.030, 0.022), (0.036, 0.052, 0.075)), 0.45)
    A.lay((j | t | q("shelf")) * np.clip(0.42 + 0.55 * n2 + 0.6 * sm(0.3, 0.95, A.n[:, 2]), 0, 1) * 0.75, DRY * 0.62, 0.8)
    # panes: what one can look through is dark, the rest is mud that ran down and dried
    gl = q("glass")
    run = sm(0.02, 0.40, down + 0.55 * n2 + 0.30 * n1)
    spat = sm(0.30, 0.46, fbm(P, 24, 9, 4) + 0.25 * n2)
    t_ = x * TAU / 2940                                              # it comes round again after 2.94 m, because the two windows share their paint
    tide = 785 + 62 * np.sin(t_ + 1.1) + 24 * np.sin(3 * t_ + 0.4) + 11 * np.sin(8 * t_ + 2.0) + 6 * np.sin(19 * t_)
    low = sm(520, 40, z - tide + 130 * n1 + 60 * down)
    cover = np.clip(0.26 + 0.30 * sm(-0.4, 0.5, n1) + 0.46 * run + 0.34 * spat + 0.75 * low, 0, 0.97)
    A.lay(gl * 1.0, (0.020, 0.024, 0.021), 0.10)
    A.lay(gl * np.clip(cover * 1.25 - 0.20, 0, 1), DRY * (0.60 + 0.30 * n2 + 0.12 * n3)[:, None], 0.62)
    A.a = np.where(gl, cover, 1.0).astype(F)
    # the mud: a thick coat up to the line, its line, older lines under it, splashes and a brown breath over it
    out = ~(rm | gl) & (y < 420)
    hz = z - tide
    coat_ = out * sm(16, -14, hz + 12 * n2 + 4 * n3)
    thick = np.clip(0.80 + 0.40 * n2 + 0.35 * sm(-60, -600, hz), 0, 1)
    A.lay(coat_ * thick, MUD * (1 + 0.24 * n2 + 0.20 * n3)[:, None], 0.30 + 0.12 * n2)
    ck1, ck2, ci = G.cells(P * V3(1, 1, 0.8).astype(F) + 9 * np.stack([n3, n3, n2], 1), 44.0, 12)
    crack = coat_ * sm(0.075, 0.02, ck2 - ck1) * sm(-10, -60, hz) * sm(-520, -200, hz) * sm(-0.2, 0.3, n1 + 0.4 * n2)       # just under the line it has had time to dry and crack
    A.lay(coat_ * sm(-330, -30, hz + 60 * n2) * 0.60, DRY * (0.74 + 0.2 * n2)[:, None], 0.66)
    A.lay(crack * 0.9, (0.018, 0.014, 0.010), 0.5)
    A.h += coat_ * thick * (3.0 + 1.6 * n2 + 0.9 * n3) - crack * 2.6
    for at, how, wd in ((6, 0.95, 5.0), (-64, 0.45, 5.0), (-122, 0.35, 6.0), (54, 0.35, 4.0)):
        A.lay((out | gl) * np.exp(-((hz - at + 10 * n2 + 2 * n3) / wd) ** 2) * how, DRY * 1.28, 0.85)
    A.a = np.where(gl, np.maximum(A.a, np.exp(-((hz - 6 + 10 * n2) / 6) ** 2)), A.a).astype(F)
    A.lay(out * sm(1500, 0, hz + 260 * n1) * np.clip(0.36 + 0.55 * n2 + 0.5 * down, 0, 1) * 0.58, MUD * 0.9, 0.36)
    sp1, _, si = G.cells(P * V3(1, 1, 1).astype(F), 30.0, 13)
    A.lay(out * sm(0.26, 0.17, sp1) * ((si % 1.0) < 0.45 * sm(900, 40, hz)) * (hz > 0) * 0.85, DRY * 0.8, 0.8)
    # ledges keep it
    A.lay(out * sm(0.6, 0.95, A.n[:, 2]) * np.clip(0.62 + 0.5 * n2, 0, 1) * 0.88, MUD * (1.1 + 0.3 * n3)[:, None], 0.42)
    A.lay((~gl) * sm(0.55, 0.15, A.ao + 0.12 * n2) * 0.65, MUD * 0.45, 0.5)
    A.r = np.clip(A.r - 0.10 * sm(-0.1, 0.5, down + 0.3 * n1) * (~gl), 0.10, 1)


def paint_brick(A):
    """A piece of wall that goes on for ever: 2.7 by 2.7 metres. Every noise is mixed with itself one tile further, so that the ends meet."""
    S_ = 2700.0
    x, z = A.l[:, 0], A.l[:, 1]
    wx, wz = sm(0, 1, x / S_).astype(F), sm(0, 1, z / S_).astype(F)

    def tile(cell, seed, oct_=4, gain=0.5, mode=0):
        o = 0
        for i, w in ((0, 1 - wx), (1, wx)):
            for j, v in ((0, 1 - wz), (1, wz)):
                o = o + w * v * fbm(np.stack([x - i * S_, 0 * x, z - j * S_], 1), cell, seed, oct_, gain, mode)
        return o * (1 + 0.30 * np.sin(np.pi * wx) * np.sin(np.pi * wz))
    n1, n2, n3 = tile(700, 1), tile(90, 2, 5), tile(11, 3)
    down = tile((26, 26, 520), 4, 4, 0.6)
    row = np.floor(z / 75.0) % 36
    head = (row.astype(int) % 2) == 1
    L = np.where(head, 112.5, 225.0)
    u = (x + 1.6 * n3 + np.where(head, 56.25, 0)) / L
    col = np.floor(u)
    d = np.minimum((u - col) * L, (1 - (u - col)) * L)
    e = np.mod(z + 1.4 * n3, 75.0)
    d = np.minimum(d, np.minimum(e, 75 - e))
    idn = np.sin(row * 127.1 + (col % np.round(S_ / L)) * 311.7) * 43758.5453
    idn = idn - np.floor(idn)
    face = sm(2.6, 6.4, d + 1.8 * n3 + 1.6 * n2)
    c = np.array([0.150, 0.062, 0.038], F) * (0.50 + 0.85 * idn)[:, None]
    c[:, 1] *= 0.86 + 0.34 * ((idn * 17.3) % 1.0)
    A.lay(np.ones(A.k), np.array([0.105, 0.094, 0.077], F) * (1 + 0.3 * n3)[:, None], 0.72)
    A.lay(face, c * (1 + 0.28 * n2 + 0.22 * n3)[:, None], 0.44 + 0.12 * n2)
    A.lay(face * ((idn * 5.7) % 1.0 > 0.90) * 0.75, (0.030, 0.022, 0.022), 0.30)                           # some were burnt black
    A.h += 3.0 * face + 0.7 * n3 + 0.9 * n2 * face + 1.3 * face * (((idn * 9.1) % 1.0) - 0.5)
    gone = face * sm(0.72, 0.84, tile(60, 5) + 0.62 * ((idn * 3.3) % 1.0))                                 # faces that frost took
    A.h -= gone * 3.0
    A.lay(gone * 0.7, np.array([0.20, 0.082, 0.047], F) * (1 + 0.3 * n3)[:, None], 0.75)
    A.lay(np.clip(0.66 + 0.45 * n1 + 0.35 * n2 + 0.45 * down, 0, 1) * 0.86, (0.021, 0.018, 0.016), 0.38)   # a hundred chimneys before the mud came
    A.lay(sm(0.05, 0.55, down + 0.4 * n1) * 0.42, MUD * 1.15, 0.34)                                        # and the mud after them
    A.ao = np.clip(0.55 + 0.45 * face, 0, 1).astype(F)
    A.r = np.clip(A.r - 0.12 * sm(0.0, 0.5, down), 0.12, 1)


def brick(m):
    X, Z = np.meshgrid([0.0, 2700.0], [0.0, 2700.0], indexing="ij")
    P = np.stack([X, 0 * X, Z], -1)
    m.isl.append(dict(part="b", obj="_brick", P=np.array([[P[0, 0], P[1, 0], P[1, 1]], [P[0, 0], P[1, 1], P[0, 1]]]), UV=np.array([[[0, 0], [2700, 0], [2700, 2700]], [[0, 0], [2700, 2700], [0, 2700]]], float),
                      L=np.array([[[0, 0, 0], [2700, 0, 0], [2700, 2700, 0]], [[0, 0, 0], [2700, 2700, 0], [0, 2700, 0]]], float), dens=1.0, keep=True, smooth=50.0))


GROUPS = {"Brick": (brick, paint_brick, 2048, 2048, 50.0, 9000), "Webb": (webb, paint_front, 4096, 2048, 500.0, 4000), "House": (house, paint_front, 4096, 2048, 500.0, 4000)}
