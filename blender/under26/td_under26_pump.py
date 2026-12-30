"""THE DROP - mission 2.6: the steam pump of 1889 in its house under the ground, the rising main that goes away from it and the lagged pipe that fed it. td_under26_gear.py runs it.
Millimetres; Unreal's +y, north, is -y here. The pump's origin is its middle on the floor: steam at its west end (-x), water at its east end (+x)."""
import math

import cv2
import numpy as np

from td_below22_kit import FIRA, F, G, V3, fbm, rot, sheet, sm, spline, strap, unit
from td_garage_lib import cells
from td_under23_fronts import Front
from td_under24_paper import OLD, read, words
from td_under26_bags import LIME, MUD, RUST, rusty

rng = np.random.default_rng
TAU = math.tau
TILES = {"brick": ("Brick", 2700.0)}
EAST = rot((0, 1, 0), 90)                                            # what is turned about z then lies along x and looks east
WEST = rot((0, 1, 0), -90)
NORTH = rot((1, 0, 0), 90)                                           # looks to -y here
SOUTH = rot((1, 0, 0), -90)
UP, DOWN = np.eye(3), rot((1, 0, 0), 180)
GREEN = np.array([0.034, 0.055, 0.036], F)
CY = 290.0                                                           # the two sides of the engine lie so far from its middle
CZ = 860.0                                                           # the height of the rods
HEADS = (-1560.0, -760.0)                                            # the steam cylinders, from cover to cover
CROSS = (-470.0, -190.0)                                             # where each crosshead stopped in 1893


# ------------------------------------------------------------------ small parts that are there a hundred times
def library(m):
    """A nut on its stud, and a rivet: painted once, set down everywhere."""
    out = {}
    for k, (name, at) in enumerate((("nut", V3(9000, 0, 500)), ("rivet", V3(9000, 200, 500)), ("bignut", V3(9000, 400, 500)))):
        L = G.Mesh()
        o = dict(obj="_lib", dens=1.6)
        if name == "rivet":
            L.lathe("rivet", [(13.5, 0), (13.0, 3.2), (10.2, 7.2), (5.6, 9.8), (0.01, 10.6)], 12, UP, at, **o)
        else:
            f = 1.0 if name == "nut" else 1.75
            L.lathe("nut", [(15.5 * f, 0), (15.5 * f, 11 * f), (13.2 * f, 13.5 * f), (8 * f, 13.5 * f)], 6, UP, at, smooth=20, **o)
            L.lathe("nut", [(8 * f, 13.0 * f), (8 * f, 21 * f), (6.4 * f, 23 * f), (0.01, 23 * f)], 10, UP, at, smooth=35, **o)
        L.seat = at
        m += L
        out[name] = L
    return out


def bends(prof):
    """The rows of a turned profile where it goes from a face to a rim and back: there its skin is cut, so that no side lies on another."""
    P = np.asarray(prof, float)
    d = np.diff(P, axis=0)
    long = np.hypot(d[:, 0], d[:, 1])
    kind = np.where(np.abs(d[:, 0]) > np.abs(d[:, 1]), np.where(d[:, 0] > 0, 1, 2), 0)
    for i in range(len(kind)):                                       # a chamfer goes with the longer of its neighbours
        if long[i] < 7:
            near = [j for j in (i - 1, i + 1) if 0 <= j < len(kind) and long[j] >= 7]
            if near:
                kind[i] = kind[max(near, key=lambda j: long[j])]
    return [i for i in range(1, len(kind)) if kind[i] != kind[i - 1]]


class Engine:
    """Shapes for cast iron: turned parts, boxes, flanges with their ring of nuts."""

    def __init__(self, m, o, lib, seed=1):
        self.m, self.o, self.lib, self.r = m, o, lib, rng(seed)

    def turn(self, part, prof, at, M=UP, n=40, dens=1.0, smooth=35, **k):
        self.m.lathe(part, prof, n, M, at, obj=self.o, dens=dens, smooth=smooth, cuts=bends(prof), **k)

    def box(self, part, lo, hi, r=4.0, dens=1.0, M=None, **k):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        if M is None:
            self.m.box(part, (lo + hi) / 2, hi - lo, r, obj=self.o, dens=dens, **k)
        else:
            self.m.box(part, (0, 0, 0), hi - lo, r, M, at=(lo + hi) / 2, obj=self.o, dens=dens, **k)

    def nuts(self, at, M, kind="nut"):
        for p in np.atleast_2d(np.asarray(at, float)):
            self.m.copies(self.lib[kind], M @ rot((0, 0, 1), self.r.uniform(0, 60)), p, obj=self.o)

    def ring(self, at, M, radius, n, kind="nut", start=0.0, but=()):
        a = np.arange(n) * TAU / n + start
        P = np.stack([radius * np.cos(a), radius * np.sin(a), 0 * a], 1) @ M.T + np.asarray(at, float)
        self.nuts(np.delete(P, list(but), 0) if len(but) else P, M, kind)

    def flange(self, part, at, M, inner, outer, thick, n, both=False, dens=1.0, step=0.0):
        """A round flange, its nuts on the side that looks along M's z."""
        self.turn(part, [(inner, 0), (outer - 3, 0), (outer, 3), (outer, thick - 3), (outer - 3, thick), (inner, thick)], at, M, 48, dens)
        self.ring(np.asarray(at, float) + M @ V3(0, 0, thick), M, (inner + outer) / 2 + step, n)
        if both:
            self.ring(np.asarray(at, float), M @ DOWN, (inner + outer) / 2 + step, n)

    def line(self, a, b, n, M, kind="nut"):
        self.nuts(np.linspace(np.asarray(a, float), np.asarray(b, float), n), M, kind)

    def bar(self, part, a, b, r, n=14, dens=1.0, caps=True, k=2):
        self.m.tube(part, np.linspace(np.asarray(a, float), np.asarray(b, float), k), r, n, caps=caps, obj=self.o, dens=dens)


# ------------------------------------------------------------------ the pump
def steam_side(e, s):
    """One steam cylinder, s = -1 on the north side, 1 on the south: lagged with staves under brass bands, its chest on top."""
    y, (x0, x1) = s * CY, HEADS
    r = e.r
    e.turn("iron", [(196, 0), (196, x1 - x0 - 80)], (x0 + 40, y, CZ), EAST, 40, 0.3)
    n = 20
    for k in range(n):                                               # staves; one is gone, one has slipped out of its band
        a = k * TAU / n + 0.08
        if (s, k) == (1, 13):
            continue
        slip = 1.0 if (s, k) == (-1, 8) else 0.0
        M = rot((1, 0, 0), math.degrees(a))                          # its z looks away from the axis
        L = x1 - x0 - 128 - r.uniform(0, 8)
        c = V3((x0 + x1) / 2 + r.uniform(-3, 3) + 46 * slip, y, CZ) + M @ V3(0, 0, 209 + r.uniform(-1.5, 1.5) + 7 * slip)
        e.m.box("stave", (0, 0, 0), (L, 2 * 219 * math.tan(math.pi / n) - 3.0, 22), 2.2, M @ rot((0, 1, 0), 1.6 * slip), at=c, obj=e.o, dens=0.95, n=(3, 1, 1), skip=("-z",))
    for x in (x0 + 118, (x0 + x1) / 2, x1 - 118):
        e.turn("brass", [(221.5, -17), (223.5, -17), (224.2, -15), (224.2, 15), (223.5, 17), (221.5, 17)], (x, y, CZ), EAST, 60, 1.1)
        M = rot((1, 0, 0), 90 + s * 62)
        c = V3(x, y, CZ) + M @ V3(0, 0, 230)
        for q in (-13, 13):
            e.m.box("brass", (0, 0, 0), (26, 4, 20), 1.0, M, at=c + M @ V3(0, q, 0), obj=e.o, dens=1.0)
        e.bar("nut", c + M @ V3(0, -24, 1), c + M @ V3(0, 24, 1), 4.0, 8, 1.2)
    for x, M, front in ((x0, WEST, False), (x1, EAST, True)):        # the covers
        c = V3(x, y, CZ)
        e.turn("iron", [(196, -46), (236, -46), (240, -42), (240, -24), (236, -20), (200, -20)], c, M, 56, 0.8)
        if front:
            e.turn("iron", [(200, -20), (229, -20), (232, -17), (232, 0), (229, 3), (170, 5), (158, 12), (96, 16), (84, 26), (80, 60), (76, 64), (36, 64)], c, M, 56, 1.0)
            e.turn("brass", [(36, 64), (70, 64), (72, 66), (72, 78), (70, 80), (50, 82), (48, 92), (30, 93)], c, M, 32, 1.2)         # the gland
            for q in (-1, 1):
                e.bar("nut", c + V3(56, q * 58, 0), c + V3(112, q * 58, 0), 7, 10)
                e.nuts([c + V3(80, q * 58, 0)], EAST)
        else:
            e.turn("iron", [(200, -20), (229, -20), (232, -17), (232, 0), (229, 3), (172, 5), (160, 14), (70, 22), (62, 30), (40, 34), (0.01, 35)], c, M, 56, 1.0)
        e.ring(c + M @ V3(0, 0, 3), M, 205, 12, start=0.26, but=(7,) if (s, front) == (1, False) else ())
    for x in (x0 + 190, x1 - 190):                                   # its feet
        e.box("iron", (x - 90, y - 130, 470), (x + 90, y + 130, 496), 4, 0.9)
        e.box("iron", (x - 34, y - 112, 494), (x + 34, y + 112, 690), 5, 0.8, skip=("-z",))
        for q in (-1, 1):
            e.nuts([(x + 62, y + q * 98, 496), (x - 62, y + q * 98, 496)], UP)
    # the steam chest and its cover
    a, b = x0 + 190, x1 - 190
    e.box("iron", (a, y - 118, 1040), (b, y + 118, 1218), 7, 1.0, skip=("-z",))
    e.box("iron", (a - 16, y - 134, 1196), (b + 16, y + 134, 1220), 4, 1.0)
    e.box("iron", (a - 16, y - 134, 1222), (b + 16, y + 134, 1246), 4, 1.1)
    e.box("iron", (a + 60, y - 58, 1244), (b - 60, y + 58, 1258), 5, 1.0, skip=("-z",))
    for q in (-1, 1):
        e.line((a + 4, y + q * 118, 1246), (b - 4, y + q * 118, 1246), 6, UP)
        e.nuts([(a if q < 0 else b, y + t, 1246) for t in (-46, 46)], UP)
    e.turn("iron", [(46, 0), (46, 26), (40, 30), (34, 58), (30, 60)], (b, y, 1136), EAST, 28, 1.0)                                  # the valve rod's box
    e.turn("brass", [(30, 58), (38, 58), (38, 70), (22, 74), (14, 74)], (b, y, 1136), EAST, 24, 1.2)
    # a tallow cup on the cover, a cock under each end
    c = V3((a + b) / 2, y, 1258)
    e.turn("brass", [(13, 0), (13, 20), (18, 24), (12, 30), (12, 46), (30, 58), (36, 70), (37, 96), (34, 99), (31, 97), (29, 74), (10, 64), (0.01, 63)], c, UP, 24, 1.5)
    e.bar("brass", c + V3(-24, 0, 36), c + V3(24, 0, 36), 4.5, 8, 1.4)
    for x in (x0 + 84, x1 - 84):
        c = V3(x, y + s * 40, CZ - 226)
        e.bar("brass", c + V3(0, 0, 22), c + V3(0, 0, -36), 9, 10, 1.3)
        e.turn("brass", [(0.01, -15), (13, -15), (15, -9), (15, 9), (13, 15), (0.01, 15)], c + V3(0, 0, -14), NORTH, 14, 1.4)
        e.m.box("brass", (0, 0, 0), (9, 5, 44), 1.5, rot((0, 1, 0), 24), at=c + V3(8, s * 18, -2), obj=e.o, dens=1.4)
        e.m.tube("pipe", spline(np.array([c + V3(0, 0, -34), c + V3(0, 0, -60), c + V3(0, s * 34, -88), c + V3(0, s * 90, -104)]), 14), 8, 9, obj=e.o, dens=0.9)


def middle(e, s):
    """Between steam and water: slide bars, a crosshead, the rods, and the gear with which each side works the other's valve."""
    y, x1 = s * CY, HEADS[1]
    cx = CROSS[0] if s < 0 else CROSS[1]
    x2 = 330.0                                                       # where the water end begins
    e.bar("rod", (x1 + 60, y, CZ), (cx, y, CZ), 27, 24, 1.1, False, 4)
    e.bar("rod", (cx, y, CZ), (x2 + 10, y, CZ), 31, 24, 1.1, False, 4)
    for q in (-1, 1):                                                # the bars, carried by a foot at each end
        e.box("bar", (x1 + 132, y - 34, CZ + q * 92 - 15), (x2 - 128, y + 34, CZ + q * 92 + 15), 3, 1.1, n=(6, 1, 1))
    for x in (x1 + 150, x2 - 146):
        e.box("iron", (x - 22, y - 46, 494), (x + 22, y + 46, CZ - 107), 5, 0.9, skip=("-z",))
        e.box("iron", (x - 52, y - 74, 470), (x + 52, y + 74, 494), 4, 0.9)
        e.box("iron", (x - 20, y + s * 36, CZ - 107), (x + 20, y + s * 62, CZ + 122), 4, 0.9)
        e.box("iron", (x - 20, y - 36, CZ + 107), (x + 20, y + s * 62 if s > 0 else y + 36, CZ + 122), 3, 0.9)
        e.nuts([(x, y - 10, CZ + 122), (x, y + 14, CZ + 122)], UP)
        for q in (-1, 1):
            e.nuts([(x, y + q * 60, 494)], UP)
    # the crosshead, its pin, its slippers
    e.box("bar", (cx - 62, y - 52, CZ - 58), (cx + 62, y + 52, CZ + 58), 7, 1.2, seg=2)
    for q in (-1, 1):
        e.box("brass", (cx - 76, y - 38, CZ + q * 67 - 9), (cx + 76, y + 38, CZ + q * 67 + 9), 2, 1.2)
    e.turn("bar", [(40, 0), (40, 40), (36, 44), (0.01, 44)], (cx + 60, y, CZ), EAST, 24, 1.0)
    e.turn("bar", [(40, 0), (40, 30), (36, 34), (0.01, 34)], (cx - 60, y, CZ), WEST, 24, 1.0)
    side = SOUTH if s > 0 else NORTH
    e.turn("bar", [(20, 0), (20, 66), (17, 69), (0.01, 69)], (cx, y + s * 40, CZ), side, 20, 1.2)
    # the lever from the crosshead up to its shaft; the shaft goes over to the other side and there moves that side's valve rod
    sx = -330.0 if s < 0 else -210.0
    top = V3(sx, y + s * 92, 1206)
    low = V3(cx, y + s * 92, CZ)
    d = low - top
    M = rot((0, 1, 0), -math.degrees(math.atan2(d[0], -d[2])))
    e.m.box("iron", (0, 0, 0), (38, 17, float(np.linalg.norm(d))), 5, M, at=(top + low) / 2, obj=e.o, dens=1.1, n=(1, 1, 4))
    e.turn("iron", [(0.01, -15), (34, -15), (36, -12), (36, 12), (34, 15), (0.01, 15)], low, NORTH, 26, 1.1)
    e.turn("iron", [(0.01, -20), (46, -20), (48, -16), (48, 16), (46, 20), (0.01, 20)], top, NORTH, 28, 1.1)
    e.bar("rod", top, V3(sx, -s * 150, 1206), 21, 18, 1.0)
    arm = V3(sx, -s * 128, 1206)
    M = rot((0, 1, 0), 9 * s)
    e.m.box("iron", (0, 0, 0), (30, 15, 118), 5, M, at=arm - M @ V3(0, 0, 36), obj=e.o, dens=1.1)
    e.turn("iron", [(0.01, -17), (36, -17), (38, -14), (38, 14), (36, 17), (0.01, 17)], arm, NORTH, 24, 1.1)
    foot = arm - M @ V3(0, 0, 74)
    e.turn("brass", [(0.01, -24), (13, -24), (15, -21), (15, 21), (13, 24), (0.01, 24)], foot, NORTH, 16, 1.3)
    b = HEADS[1] - 190
    other = V3(b + 72, -s * CY, 1136)                                # that valve rod, with a link to it
    end = V3(foot[0] - 40, -s * CY, 1136)
    e.bar("rod", other, end, 13, 14, 1.2, True, 3)
    e.box("bar", end + V3(-24, -20, -17), end + V3(30, 20, 17), 4, 1.3)
    e.bar("rod", V3(foot[0] + 0, -s * CY, 1134), foot, 12, 12, 1.2, True, 3)
    e.bar("rod", end, V3(foot[0] + 0, -s * CY, 1134), 12, 12, 1.2, True, 2)


def stand(e):
    """The casting in the middle that carries both shafts."""
    for x in (-330.0, -210.0):
        for q in (-1, 1):
            e.turn("iron", [(0.01, -30), (46, -30), (50, -26), (50, 26), (46, 30), (0.01, 30)], (x, q * 62, 1206), NORTH, 28, 1.0)
            e.turn("brass", [(9, 0), (9, 16), (15, 20), (16, 34), (13, 36), (0.01, 34)], (x, q * 62, 1254), UP, 16, 1.4)
    for q in (-1, 1):
        prof = np.array([[-452, 494], [-88, 494], [-118, 560], [-168, 980], [-150, 1196], [-206, 1240], [-334, 1240], [-390, 1196], [-372, 980], [-422, 560]], float)
        hole = np.array([[-352, 566], [-316, 960], [-270, 1010], [-224, 960], [-188, 566]], float)[::-1]
        e.m.slab("iron", prof, [hole[::-1] if np.sum(hole[:, 0] * np.roll(hole[:, 1], -1) - np.roll(hole[:, 0], -1) * hole[:, 1]) > 0 else hole], 24, 4,
                 lambda p, h, q=q: np.column_stack([p[:, 0], q * 62 - h, p[:, 1]]), step=60, obj=e.o, dens=0.9)
    e.box("iron", (-470, -110, 470), (-70, 110, 494), 4, 0.9)
    e.nuts([(x, y, 494) for x in (-446, -94) for y in (-86, 86)], UP, "bignut")
    e.box("iron", (-300, -50, 700), (-240, 50, 740), 4, 0.8)


def water_side(e, s):
    """One water cylinder, its valve chest with four doors, all of it cast in one with flanges and ribs."""
    y = s * CY
    c = V3(330, y, CZ)
    e.turn("iron", [(34, -70), (64, -70), (66, -66), (66, -54), (52, -52), (52, 6)], c, EAST, 32, 1.0)                              # its stuffing box
    e.turn("brass", [(0.01, 70), (62, 70), (64, 68), (64, 56), (56, 54)][::-1], c, WEST, 28, 1.1)
    for q in (-1, 1):
        e.bar("nut", c + V3(-96, q * 48, 0), c + V3(4, q * 48, 0), 7, 10)
        e.nuts([c + V3(-70, q * 48, 0)], WEST)
    e.turn("iron", [(52, 0), (196, 0), (200, 4), (200, 26), (196, 30), (168, 32)], c, EAST, 52, 1.0)
    e.ring(c, WEST, 178, 10, start=0.3)
    e.turn("iron", [(196, 30), (200, 34), (200, 56), (196, 60), (170, 62), (166, 72), (166, 360)], c, EAST, 52, 1.0)
    x0, x1, y0, y1, z0, z1 = 660.0, 1480.0, y - 212 if s > 0 else y - 236, y + 236 if s > 0 else y + 212, 560.0, 1172.0
    e.box("iron", (x0, y0, z0), (x1, y1, z1), 16, 1.0, seg=3, n=(4, 1, 3))
    e.box("iron", (x0 - 26, min(y0, y1) - 4, z1 - 34), (x1 + 26, max(y0, y1) + 4, z1 - 4), 5, 1.0)
    e.box("iron", (x0 - 26, y0 - 4, z0 + 4), (x1 + 26, y1 + 4, z0 + 32), 5, 0.9)
    e.box("iron", (x0 + 10, y - 120, 470), (x0 + 60, y + 120, z0 + 6), 5, 0.8, skip=("-z",))
    e.box("iron", (x1 - 60, y - 120, 470), (x1 - 10, y + 120, z0 + 6), 5, 0.8, skip=("-z",))
    out, face = y + s * 236, SOUTH if s > 0 else NORTH
    for i, x in enumerate((862.0, 1278.0)):                          # doors: below the suction, above the delivery
        for j, z in enumerate((702.0, 998.0)):
            p = V3(x, out, z)
            e.turn("iron", [(112, -2), (142, -2), (145, 1), (145, 17), (142, 20), (120, 20)], p, face, 48, 1.1)
            e.turn("iron", [(120, 20), (141, 20), (144, 23), (144, 36), (141, 39), (92, 41), (82, 50), (26, 54), (22, 66), (0.01, 68)], p, face, 48, 1.2)
            e.ring(p + face @ V3(0, 0, 39), face, 117, 8, start=0.39, but=(2,) if (s, i, j) == (-1, 1, 0) else ())
        for q in (-1, 1):
            e.box("iron", (x + q * 168 - 11, min(out, out + s * 26), z0 + 34), (x + q * 168 + 11, max(out, out + s * 26), z1 - 34), 4, 0.9)
    e.line((x0 + 30, y + s * 206, z1 - 4), (x1 - 30, y + s * 206, z1 - 4), 9, UP)
    e.turn("iron", [(0.01, 60), (30, 58), (36, 46), (120, 38), (150, 34), (153, 30), (153, 4), (150, 0)][::-1], V3(x1, y, 790), EAST, 44, 1.0)
    e.ring(V3(x1 + 34, y, 790), EAST, 128, 8, start=0.2)


def air_vessel(e, x):
    """A riveted dome on the delivery: the cushion that took the knock out of the water."""
    c = V3(x, 0, 0)
    e.turn("iron", [(150, 1470), (246, 1470), (250, 1474), (250, 1498), (246, 1502), (150, 1502)], c, UP, 56, 1.0)
    e.turn("iron", [(150, 1502), (238, 1502), (242, 1505), (242, 1524), (238, 1528), (196, 1532), (186, 1546), (184, 1562)], c, UP, 56, 1.0)
    e.ring(V3(x, 0, 1528), UP, 216, 12, start=0.1)
    R = 232.0
    e.turn("plate", [(184, 1556), (214, 1562), (R, 1584), (R + 1, 1606), (R + 1, 2010)], c, UP, 64, 1.05)
    e.turn("plate", [(R + 1, 1952), (R + 9.5, 1953), (R + 9.5, 2024)] + [(R * math.cos(a) + 9.5, 2024 + 262 * math.sin(a)) for a in np.linspace(0.06, 1.40, 14)] + [(52, 2284), (0.01, 2287)], c, UP, 64, 1.05)
    for z, rr in ((1612, R + 1), (1636, R + 1), (1976, R + 9.5), (2002, R + 9.5)):
        n = 36
        a = np.arange(n) * TAU / n + (0.087 if z in (1636, 2002) else 0)
        for t in a:
            if 1.0 < (t % TAU) < 1.28 and z in (1612, 1636):          # under the lap of the long seam
                continue
            d = V3(math.cos(t), math.sin(t), 0)
            M = np.stack([V3(-d[1], d[0], 0), V3(0, 0, 1.0), d], 1)
            e.nuts([c + d * rr + V3(0, 0, z)], M, "rivet")
    t0 = 1.14                                                        # the long seam: one plate laps over the other
    t = np.linspace(t0 - 0.16, t0 + 0.16, 9)
    z = np.linspace(1592, 1952, 5)
    T, Z = np.meshgrid(t, z, indexing="ij")
    rr = R + 1 + 8.5 * (np.abs(T - t0) < 0.15)
    e.m.grid("plate", np.stack([x + rr * np.cos(T), rr * np.sin(T), Z], -1), np.stack([T * R, Z], -1), obj=e.o, dens=1.0)
    for q in (-0.085, 0.085):
        d = V3(math.cos(t0 + q), math.sin(t0 + q), 0)
        M = np.stack([V3(-d[1], d[0], 0), V3(0, 0, 1.0), d], 1)
        e.nuts([c + d * (R + 9.5) + V3(0, 0, k) for k in np.linspace(1664, 1940, 8)], M, "rivet")
    top = V3(x, 0, 2286)
    e.turn("brass", [(22, 0), (22, 10), (12, 14), (12, 30), (0.01, 31)], top, UP, 16, 1.3)
    # a glass to see the water by, long since broken: two cocks and an empty tube
    d = V3(0, -1, 0)
    for k in (1690.0, 1890.0):
        p = V3(x, -(R + 1), k)
        e.turn("brass", [(20, 0), (20, 6), (11, 9), (11, 34), (15, 36), (15, 56), (11, 58), (0.01, 58)], p, NORTH, 16, 1.4)
        e.bar("brass", p + d * 46 + V3(-34, 0, 0), p + d * 46 + V3(12, 0, 0), 4.5, 8, 1.4)
        e.bar("brass", p + d * 46 + V3(0, 0, -24 if k > 1800 else 24), p + d * 46, 9, 12, 1.4)


DELIVERY = V3(1070, -330, 1330)                                      # Unreal: x 107, y 33, z 133: the rising main begins here
STEAM = V3(-1160, 0, 1500)                                           # and here the lagged pipe ends


def pump(m, o="SM_Under26_Pump"):
    lib = library(m)
    e = Engine(m, o, lib)
    f = Front(m, o)
    # four courses of brick, a kerb of stone, the bed
    for x in (-1640, 1640):
        f.side("brick", -590, 590, 0, 300, x, 0.01, 1 if x > 0 else -1)
    f.plane("brick", -1640, 1640, 0, 300, -590, 0.01)
    f.plane("brick", -1640, 1640, 0, 300, 590, 0.01, back=True)
    e.box("stone", (-1665, -612, 298), (1665, 612, 342), 9, 0.5, n=(9, 3, 1), skip=("-z",))
    for s in (-1, 1):                                                # two girders and what ties them
        e.box("iron", (-1610, s * 296 - 226, 342), (1590, s * 296 + 226, 372), 4, 0.4, n=(8, 1, 1), skip=("-z",))
        for q in (-1, 1):
            e.box("web", (-1580, s * 296 + q * 196 - 13, 370), (1560, s * 296 + q * 196 + 13, 442), 3, 1.0 if q == s else 0.2, n=(8, 1, 1), skip=("z", "-z"))
        e.box("iron", (-1610, s * 296 - 226, 440), (1590, s * 296 + 226, 470), 5, 0.75, n=(8, 1, 1), skip=("-z",))
        for x in np.linspace(-1500, 1480, 9):
            e.box("iron", (x - 9, s * 508 - 5 if s > 0 else s * 520, 372), (x + 9, s * 520 if s > 0 else s * 508 + 5, 440), 2, 0.7, skip=("z", "-z"))
        for x in (-1546, -780, 20, 640, 1526):
            e.nuts([(x, s * 508, 372)], UP, "bignut")
    for x in (-1540, -640, 480, 1500):
        e.box("iron", (x - 60, -74, 400), (x + 60, 74, 468), 5, 0.7)
    for s in (-1, 1):
        steam_side(e, s)
        middle(e, s)
        water_side(e, s)
    stand(e)
    # steam comes in from above between the chests and goes to both; the spent steam goes down through the bed
    c = V3(STEAM[0], 0, 1132)
    e.bar("iron", c + V3(0, -172, 0), c + V3(0, 172, 0), 52, 28, 0.9, False)
    e.turn("iron", [(52, 0), (52, 150), (62, 172), (62, 342)], c, UP, 32, 1.0)
    e.flange("iron", c + V3(0, 0, 338), UP, 50, 112, 26, 8)
    for s in (-1, 1):
        e.turn("iron", [(52, 0), (92, 0), (95, 3), (95, 20), (92, 23), (52, 23)], c + V3(0, s * 172, 0), NORTH if s > 0 else SOUTH, 36, 0.9)
        e.ring(c + V3(0, s * 149, 0), NORTH if s > 0 else SOUTH, 74, 6)
    c = V3(-1430, 0, 690)
    e.bar("iron", c + V3(0, -110, 0), c + V3(0, 110, 0), 58, 24, 0.7, False)
    e.turn("iron", [(66, -230), (66, 0), (60, 30), (30, 60), (0.01, 64)], c, UP, 28, 0.8)
    # the delivery: a box across both chests, the dome on it, its flange to the north
    e.box("iron", (770, -262, 1168), (1370, 262, 1472), 20, 1.0, seg=3, n=(3, 3, 1), skip=("-z",))
    e.box("iron", (742, -300, 1168), (1398, 300, 1196), 5, 0.8, skip=("-z",))
    for q in (-1, 1):
        e.line((772, q * 284, 1196), (1368, q * 284, 1196), 7, UP)
        e.nuts([(756 if q < 0 else 1384, t, 1196) for t in (-190, -64, 64, 190)], UP)
    e.turn("iron", [(112, 0), (112, 60), (118, 66), (170, 68), (174, 71), (174, 94), (170, 97), (112, 97)], (DELIVERY[0], -236, DELIVERY[2]), NORTH, 48, 1.0)
    air_vessel(e, DELIVERY[0])
    # suction: both sides drink from one pipe, that goes east into the sump
    e.box("iron", (1480, -250, 590), (1560, 250, 710), 10, 0.9, seg=2)
    P = spline(np.array([[1540, 0, 650], [1700, 0, 650], [1880, 14, 650], [2120, 120, 650], [2440, 420, 646], [2700, 690, 632], [2900, 880, 580], [3050, 965, 470], [3125, 995, 300], [3150, 1000, 100], [3150, 1000, -200], [3150, 1000, -800],
                         [3150, 1000, -1500]], float), 80)           # the sump's middle is 3.6 m east and 1.0 m south of the pump
    cut = int(np.argmax(P[:, 2] < 60))
    e.m.tube("iron", P[:cut + 1], 108, 32, caps=False, obj=o, dens=0.75, up=(0, 0, 1))
    e.m.tube("iron", P[cut:], 108, 24, caps=False, obj=o, dens=0.35, up=(1, 0, 0))
    for x, M in ((V3(1562, 0, 650), EAST), (V3(1589, 0, 650), EAST)):
        e.turn("iron", [(108, 0), (168, 0), (171, 3), (171, 21), (168, 24), (108, 24)], x, M, 44, 0.8)
    e.ring(V3(1613, 0, 650), EAST, 140, 8, start=0.2)
    j = int(np.argmin(np.abs(P[:, 0] - 2320)))
    d = unit(P[j + 1] - P[j - 1])
    M = np.stack([unit(np.cross([0, 0, 1.0], d)), np.cross(d, unit(np.cross([0, 0, 1.0], d))), d], 1)
    for k in (0, 27):
        e.turn("iron", [(108, 0), (168, 0), (171, 3), (171, 21), (168, 24), (108, 24)], P[j] + d * k, M, 44, 0.8)
    e.ring(P[j] + d * 51, M, 140, 8, start=0.2)
    # an oil can that nobody took home, on the bed; a rag on the bar
    c = V3(-20, -430, 470)
    e.turn("tin", [(0.01, 0), (52, 0), (54, 3), (52, 52), (48, 60), (22, 86), (14, 92), (13, 100)], c, UP, 28, 1.5)
    e.m.tube("tin", spline(np.array([c + V3(0, 0, 96), c + V3(6, -4, 150), c + V3(40, -26, 214), c + V3(92, -58, 262)]), 16), np.linspace(9, 3.2, 16), 10, obj=o, dens=1.5)
    q = np.linspace(-1.9, 1.9, 18)
    e.m.tube("tin", np.stack([c[0] - 34 - 36 * np.cos(q), 0 * q + c[1] + 10, c[2] + 48 + 34 * np.sin(q)], 1), 3.2, 8, obj=o, dens=1.4)
    # the maker's plate, on the side the lamp comes from
    for s in (-1, 1):
        y = s * (CY + 118)
        e.box("mark", (-1290, min(y, y + s * 5), 1062), (-1030, max(y, y + s * 5), 1184), 1.2, 3.0)
        for x in (-1280, -1040):
            for z in (1072, 1174):
                e.turn("brass", [(6, 0), (5.4, 2), (3, 3.4), (0.01, 3.8)], (x, y + s * 5, z), SOUTH if s > 0 else NORTH, 12, 1.6)


def paint_pump(A):
    p, q = A.p, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    up = A.n[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.024, 0.018), 0.8)
    lib = q("nut", "rivet")
    ir = q("iron", "web", "plate", "nut", "rivet", "pipe")
    shelter = sm(0.5, -0.3, up) * sm(0.35, 0.8, A.ao)                # paint has kept on upright sides
    n1, n2, n3 = rusty(A, ir * 1.0, 61, 1.0, 0.45, (GREEN, -0.20 + 0.26 * shelter + 0.16 * q("web", "plate")))
    m1, m2, m3 = fbm(p, 420, 71, 4), fbm(p, 60, 72, 5), fbm(p, 9, 73, 4)
    A.lay(ir * sm(0.10, 0.5, m1) * 0.35, GREEN * 1.7, 0.72)          # sun it never had; limey damp has bleached the paint
    # bright parts once: rods, slide bars. Rust like velvet, and the last oil gone to varnish on it
    b = q("rod", "bar")
    A.lay(b * 1.0, np.array([0.052, 0.036, 0.024], F) * (1 + 0.22 * m2 + 0.12 * m3)[:, None], 0.62, 0.15)
    A.lay(b * sm(0.0, 0.35, m2 + 0.4 * m3) * 0.8, RUST * (1.1 + 0.3 * m3)[:, None], 0.84)
    A.h += b * (0.22 * m3 + 0.18 * m2)
    # oak staves, dark with oil under the bands, grey where they dried
    w = q("stave")
    if w.any():
        g = fbm(np.stack([x / 26, p[:, 1], p[:, 2]], 1), 7.5, 74, 5, 0.6)
        g2 = fbm(np.stack([x / 40, p[:, 1], p[:, 2]], 1), 2.2, 75, 3)
        k = np.round((np.arctan2(z - CZ, np.abs(y) - CY) / TAU) * 20)
        t = np.mod(np.sin(k * 12.9898 + np.sign(y) * 78.2) * 43758.5, 1).astype(F)
        A.lay(w * 1.0, np.array([0.050, 0.032, 0.020], F) * ((0.60 + 0.8 * t) * (1 + 0.22 * g + 0.12 * g2 + 0.12 * m1))[:, None], 0.66)
        A.lay(w * sm(-0.05, 0.4, m1 + 0.4 * g + 0.2 * up) * 0.42, np.array([0.092, 0.078, 0.060], F) * (1 + 0.2 * g)[:, None], 0.86)
        A.lay(w * sm(0.05, 0.40, m2 + 0.3 * g) * 0.45, (0.018, 0.011, 0.007), 0.54)
        A.h += w * (0.55 * g + 0.22 * g2)
        crack = sm(0.10, 0.02, np.abs(fbm(np.stack([x / 60, p[:, 1], p[:, 2]], 1), 11, 76, 3))) * sm(0.05, 0.3, m2)
        A.lay(w * crack * 0.7, (0.014, 0.010, 0.007), 0.85)
        A.h -= w * crack * 0.9
        A.lay(w * sm(0.72, 0.35, A.ao) * 0.8, (0.014, 0.010, 0.007), 0.85)
    br = q("brass")
    A.lay(br * 1.0, np.array([0.130, 0.084, 0.032], F) * (1 + 0.25 * m2 + 0.10 * m3)[:, None], 0.54, 0.45)
    A.lay(br * sm(-0.15, 0.30, m2 + 0.3 * m1) * 0.75, (0.046, 0.034, 0.018), 0.66, 0.15)
    A.lay(br * sm(0.12, 0.42, fbm(p, 24, 77, 4)) * 0.65, (0.045, 0.072, 0.052), 0.82, 0.0)
    A.h += br * 0.18 * m3
    A.lay(q("tin") * 1.0, np.array([0.080, 0.070, 0.058], F) * (1 + 0.2 * m2)[:, None], 0.58, 0.25)
    A.lay(q("tin") * sm(-0.1, 0.25, m2 + 0.4 * m3) * 0.85, RUST * (1.2 + 0.4 * m3)[:, None], 0.84)
    st = q("stone")
    A.lay(st * 1.0, np.array([0.150, 0.136, 0.112], F) * (1 + 0.16 * m1 + 0.12 * m2 + 0.10 * m3)[:, None], 0.90)
    A.h += st * (1.1 * m2 + 0.5 * m3)
    # cast into the webs of the bed: who made it. Letters stand out by a few millimetres
    f = q("web") & (np.abs(A.n[:, 1]) > 0.8) & (np.abs(y) > 490)
    k = np.where(f)[0]
    if len(k):
        im = np.zeros((int(72 * 6), int(3300 * 6)), F)
        for at in (-900, 700):
            words(im, 6, "T. ARKWELL AND SONS   LEEDS", at + 1650, 58, 56, FIRA % "Bold", gap=9)
        s = -np.sign(y[k])                                           # -y here is what a man in the north looks at: he reads along -x there? No: along +x
        u = np.where(s > 0, x[k], -x[k])
        w = np.zeros(A.k, F)
        w[k] = read(im, 6, u + 1650, 442 - z[k])
        w = A.blur(w, 1.0)
        A.h += 3.0 * w
        A.lay(f * w * sm(-0.2, 0.3, m2) * 0.5, np.array([0.090, 0.048, 0.024], F), 0.86)
    # the brass plate: struck letters, black wax in them, the field gone brown
    mk = q("mark")
    k = np.where(mk & (np.abs(A.n[:, 1]) > 0.8))[0]
    im = np.zeros((int(122 * 14), int(260 * 14)), F)
    for t, v, s_, g in (("T. ARKWELL AND SONS", 39, 16.6, 0.35), ("LEEDS", 73, 26, 5.0), ("1889", 104, 25, 4.0)):
        words(im, 14, t, 130, v, s_, OLD, gap=g, bold=0.25)
    for a, b_ in (((9, 9), (251, 113)), ((12.5, 12.5), (247.5, 109.5))):
        cv2.rectangle(im, tuple(int(c * 14) for c in a), tuple(int(c * 14) for c in b_), 0.9, 9, cv2.LINE_AA)
    A.lay(mk * 1.0, np.array([0.165, 0.108, 0.042], F) * (1 + 0.16 * m2 + 0.08 * m3)[:, None], 0.52, 0.35)
    A.lay(mk * sm(-0.05, 0.45, m2 + 0.4 * m1) * 0.45, (0.074, 0.050, 0.023), 0.64, 0.15)
    A.lay(mk * sm(0.22, 0.5, fbm(p, 20, 78, 4)) * 0.5, (0.050, 0.072, 0.050), 0.82, 0.0)
    if len(k):
        w = np.zeros(A.k, F)
        u = np.where(y[k] < 0, x[k] + 1290, -1030 - x[k])
        w[k] = read(im, 14, u, 1184 - z[k])
        A.h -= 0.5 * w
        A.lay(w * 0.92, (0.013, 0.011, 0.009), 0.7, 0.0)
    # oil: it crept out of every gland and cup, ran down and dried to a brown lacquer
    drops = [(xx, s * CY, 1258, 150) for s in (-1, 1) for xx in (-1160.0,)] + [(HEADS[1] + 80, s * CY, CZ, 120) for s in (-1, 1)] + [(CROSS[0], -CY, CZ, 150), (CROSS[1], CY, CZ, 150), (-330, 0, 1210, 130), (-210, 0, 1210, 130),
             (290, -CY, CZ, 120), (290, CY, CZ, 120)]
    oil = np.zeros(A.k, F)
    for a, b_, c, rr in drops:
        d = np.sqrt((x - a) ** 2 + (y - b_) ** 2 + (np.maximum(z - c, 0) * 1.6 + np.maximum(c - z, 0) * 0.42) ** 2)
        oil = np.maximum(oil, sm(rr * 1.7, rr * 0.35, d + 40 * m2 + 14 * m3))
    drip = fbm(np.stack([x, y, z / 14], 1), 16, 79, 4)
    oil = oil * (~lib) * np.clip(0.55 + 0.7 * drip + 0.4 * m2, 0, 1)
    A.lay(oil * 0.85, np.array([0.020, 0.0125, 0.0075], F) * (1 + 0.3 * m3)[:, None], 0.46, 0.0)
    A.h += oil * 0.25
    A.lay(q("web", "stone") * sm(0.05, 0.35, drip) * sm(-200, 200, x) * 0.0, (0.02, 0.012, 0.008), 0.5)
    # dark in the corners; rust run down from every nut; limewash slapped about when they did the walls, more on the north side
    A.lay(sm(0.62, 0.22, A.ao + 0.10 * m2) * 0.72, (0.017, 0.013, 0.010), 0.86, 0.0)
    ru = fbm(np.stack([x, y, z / 11], 1), 21, 80, 5)
    A.lay((~lib) * (np.abs(up) < 0.6) * sm(0.16, 0.48, ru + 0.15 * m1) * 0.50, np.array([0.098, 0.046, 0.020], F) * (1 + 0.3 * m3)[:, None], 0.86, 0.0)
    c = cells(p + 14 * np.stack([m2, m3, m1], 1), 46.0, 81)
    pick = np.mod(c[2] * 7.77, 1)
    where = fbm(p, 520, 84, 3)                                       # it comes in patches, and no two splashes are alike
    north = np.clip(0.02 + 0.10 * sm(200, -500, y) + 0.05 * sm(900, 1800, z) + 0.42 * sm(0.05, 0.45, where), 0, 1)
    r_ = 0.46 * np.mod(c[2] * 3.31, 1) ** 1.8 * (pick < north) * (~lib)
    A.lay(sm(r_, r_ * 0.6, c[0] + 0.05 * m3) * (r_ > 0.03) * 0.88, LIME * (0.92 + 0.12 * m3)[:, None], 0.92, 0.0)
    A.h += sm(r_, r_ * 0.5, c[0] + 0.05 * m3) * (r_ > 0.03) * 0.8
    run = fbm(np.stack([x, y, z / 7], 1), 34, 82, 4)
    A.lay((~lib) * sm(0.34, 0.52, run + 0.10 * sm(300, -500, y)) * sm(-0.3, 0.2, m1) * 0.60, LIME * 0.85, 0.92, 0.0)
    # a hundred and thirty years of flakes off the vault, thick wherever they could lie; damp has caked them
    lie = sm(0.55, 0.92, up) * np.clip(0.62 + 0.42 * m2 + 0.30 * m3 + 0.25 * m1, 0, 1)
    dust = np.array([0.205, 0.182, 0.146], F)
    A.lay(lie * np.where(lib, 0.35, 0.74), dust * (0.86 + 0.18 * m3 + 0.14 * m2)[:, None], 0.95, 0.0)
    A.h += lie * (~lib) * (0.5 + 0.7 * m3 + 0.6 * m2)
    A.lay(sm(0.05, 0.5, up) * sm(0.92, 0.5, up) * np.clip(0.20 + 0.5 * m2 + 0.3 * m3, 0, 1) * 0.55, dust * 0.8, 0.94, 0.0)
    flake = cells(p, 17.0, 83)
    A.lay(sm(0.7, 0.95, up) * (np.mod(flake[2] * 6.1, 1) < 0.16 * sm(-0.05, 0.4, m1 + 0.5 * m2)) * sm(0.40, 0.30, flake[0] + 0.12 * m3) * (~lib) * 0.7, LIME * 0.9, 0.94, 0.0)
    A.h += sm(0.7, 0.95, up) * (np.mod(flake[2] * 6.1, 1) < 0.16 * sm(-0.05, 0.4, m1 + 0.5 * m2)) * sm(0.40, 0.30, flake[0] + 0.12 * m3) * (~lib) * 1.4
    # old water: many brown lines at the knee, a few higher
    for at, how, wide in ((452, 0.50, 11.0), (486, 0.45, 8.0), (520, 0.40, 6.0), (548, 0.45, 5.0), (1346, 0.36, 7.0), (1362, 0.28, 5.0)):
        A.lay((~lib) * np.exp(-((z - at - 12 * m1 - 5 * m2) / wide) ** 2) * how * sm(0.7, 0.3, up), (0.150, 0.108, 0.066), 0.90, 0.0)
    A.lay((~lib) * sm(548, 430, z + 14 * m1) * np.clip(0.30 + 0.45 * m2 + 0.2 * m3, 0, 1) * 0.60, MUD * 1.5, 0.88, 0.0)
    A.r = np.clip(A.r, 0.44, 1)


# ------------------------------------------------------------------ the pipes: written in metres of the mission's frame (y to the north), turned round when they are set down
def here(p):
    p = np.asarray(p, float) * 1000.0
    return p * [1, -1, 1]


def corner(a, b, c, R, n=11):
    """The bend at b on the way from a to c: its middle line, and where the straights end."""
    u, w = unit(b - a), unit(c - b)
    k = np.linspace(0, math.pi / 2, n)[:, None]
    return (b - u * R) + u * R * np.sin(k) + w * R * (1 - np.cos(k))


def halves(m, o, part, path, r, front, n=26, dens=1.0, back=0.4, smooth=60):
    """A pipe along a path, cut lengthwise: the half that looks to `front` gets the texels."""
    P = np.asarray(path, float)
    t = unit(np.gradient(P, axis=0))
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    f = np.broadcast_to(np.asarray(front, float), P.shape)
    a = unit(f - t * np.einsum("ij,ij->i", f, t)[:, None])
    b = np.cross(t, a)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for lo, hi, k, d in ((-1.75, 1.75, n * 5 // 9, dens), (1.75, TAU - 1.75, n * 4 // 9, dens * back)):
        th = np.linspace(lo, hi, k + 1)
        Q = P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])
        UV = np.stack([np.repeat(s[:, None], k + 1, 1), np.broadcast_to(th[None] * r.mean(), (len(P), k + 1))], -1)
        L = np.stack([UV[..., 0], np.broadcast_to(np.mod(th, TAU)[None], UV.shape[:2]), np.repeat(r[:, None], k + 1, 1)], -1)
        m.grid(part, Q, UV, L, flip=True, obj=o, dens=d, smooth=smooth)


def way(m, e, points, R, rad, fronts, part="iron", every=2700.0, dens=1.0, first=True, last=True):
    """Cast iron from corner to corner: straights and bends, all of them flanged."""
    P = [here(p) for p in points]
    ends = []
    at = P[0]
    for i in range(1, len(P)):
        f = fronts[min(i - 1, len(fronts) - 1)]
        u = unit(P[i] - P[i - 1])
        stop = P[i] - u * R if i < len(P) - 1 else P[i]
        long = float(np.linalg.norm(stop - at))
        n = max(1, int(round(long / every)))
        for k in range(n):                                           # lengths of pipe between flanges
            a, b = at + (stop - at) * k / n, at + (stop - at) * (k + 1) / n
            halves(m, e.o, part, np.linspace(a, b, 5), rad, f, dens=dens)
            if k or i > 1 or first:
                ends.append((a, u, k == 0))
        if i < len(P) - 1:
            c = corner(P[i - 1], P[i], P[i + 1], R)
            halves(m, e.o, part, c, rad + 2, unit(np.asarray(f, float) + 0.01), dens=dens)
            ends.append((stop, u, True))
            at = c[-1]
        elif last:
            ends.append((stop, u, False))
    for c, u, two in ends:                                           # a pair of flanges, eight bolts through both
        z = unit(u)
        x = unit(np.cross([0.12, 0.31, 0.94], z))
        M = np.stack([x, np.cross(z, x), z], 1)
        o = rad + 54
        for q in (-25, 1.5):
            e.turn("iron", [(rad, 0), (o - 3, 0), (o, 3), (o, 20.5), (o - 3, 23.5), (rad + 9, 23.5), (rad, 34 if q > 0 else 23.5)], c + z * q, M, 40, 0.75 * dens)
        e.ring(c + z * 25, M, rad + 31, 8, start=0.2)
        e.ring(c - z * 25, M @ DOWN, rad + 31, 8, start=0.2)


def bracket(e, at, wall, rad):
    """An iron arm out of the wall under the pipe, a strap over it. at: the pipe's middle; wall: the way to the wall, millimetres."""
    c, w = here(at), np.asarray(wall, float)
    long, u = float(np.linalg.norm(w)), unit(w)
    side = np.cross([0, 0, 1.0], u)
    M = np.stack([side, u, V3(0, 0, 1)], 1)
    e.m.box("iron", (0, 0, 0), (54, long + rad + 70, 14), 2, M, at=c + u * (long - rad - 20) / 2 - V3(0, 0, rad + 8), obj=e.o, dens=0.7)
    foot = c + u * (long + 10) - V3(0, 0, rad + 240)
    head = c - u * (rad * 0.3) - V3(0, 0, rad + 12)
    d = unit(head - foot)
    e.m.box("iron", (0, 0, 0), (40, 12, float(np.linalg.norm(head - foot))), 2, np.stack([side, np.cross(d, side), d], 1), at=(head + foot) / 2, obj=e.o, dens=0.6)
    a = np.linspace(-0.12, math.pi + 0.12, 15)
    P = c + np.cos(a)[:, None] * u * (rad + 6) + np.sin(a)[:, None] * V3(0, 0, 1) * (rad + 6)
    P = np.concatenate([[P[0] - V3(0, 0, rad)], P, [P[-1] - V3(0, 0, rad)]])
    strap(e.m, e.o, "iron", P, side, 40.0, 7.0, 0.7)
    for q in (-1, 1):
        e.nuts([c + u * q * (rad + 6) - V3(0, 0, rad + 16)], DOWN)


def rising_main(m, o="SM_Under26_RisingMain"):
    """From the pump's delivery up and along the north wall, into the valve loft at its east end, past the gate valve, over the heads of whoever sits there and into the rock; out of the wall again in the
    west, round the corner and into the rock beside the level's mouth."""
    e = Engine(m, o, library(m), 9)
    R, rad, S_ = 240.0, 110.0, V3(0, 1, 0)                           # S_: to the south
    d = (2.07, -0.267, 1.33)
    way(m, e, [d, (2.07, 0.16, 1.33), (2.07, 0.16, 2.75), (2.07, 3.02, 2.75), (4.78, 3.02, 2.75), (4.78, 3.02, 4.50), (4.78, 4.45, 4.50), (2.90, 4.45, 4.50), (2.90, 4.45, 4.79)], R, rad,
        [V3(-1, 0.3, 0.3), V3(-1, 0.4, 0), V3(-1, 0, -0.6), V3(0, 1, -0.5), S_ + V3(-0.5, 0, 0), V3(-1, 0, 0.3), V3(0, 1, 0.4), S_], last=False)
    way(m, e, [(2.90, 4.45, 5.21), (2.90, 4.45, 5.50), (-1.0, 4.45, 5.50)], R, rad, [S_, V3(0, 1, -0.7)], first=False, last=False)
    way(m, e, [(-2.5, 3.75, 3.0), (-2.5, 3.05, 3.0), (-6.15, 3.05, 3.0), (-6.15, 2.05, 3.0), (-6.15, 2.05, 2.30), (-6.9, 2.05, 2.30)], R, rad, [V3(1, 0, 0), S_ + V3(0, 0, -0.4), V3(1, 0, -0.3), V3(1, 0.5, 0), S_], dens=0.6, first=False, last=False)
    for x in (2.75, 3.95):
        bracket(e, (x, 3.02, 2.75), V3(0, -400, 0), rad)
    for x in (-3.25, -4.55, -5.55):
        bracket(e, (x, 3.05, 3.0), V3(0, -370, 0), rad)
    # two stools in the loft carry it behind the bench; two rods hold it under the roof
    for x in (3.42, 4.32):
        c = here((x, 4.45, 3.95))
        e.box("iron", c + [-80, -80, -8], c + [80, 80, 14], 3, 0.8)
        e.turn("iron", [(62, 12), (44, 24), (36, 46), (36, 340), (48, 386), (70, 400), (70, 424)], c, UP, 22, 0.9)
        e.box("iron", c + [-42, -84, 418], c + [42, 84, 446], 5, 0.8)
        e.nuts([c + [q * 60, j * 60, 14] for q in (-1, 1) for j in (-1, 1)], UP)
    for x in (1.95, 0.35):
        c = here((x, 4.45, 5.50))
        a = np.linspace(math.pi, TAU, 15)
        P = c + np.stack([0 * a, (rad + 6) * np.cos(a), (rad + 6) * np.sin(a)], 1)
        P = np.concatenate([[P[0] + V3(0, 0, 150)], P, [P[-1] + V3(0, 0, 150)]])
        strap(m, o, "iron", P, V3(1, 0, 0), 44.0, 7.0, 0.8)
        e.box("iron", c + [-24, -rad - 14, 142], c + [24, rad + 14, 156], 2, 0.8)
        e.bar("iron", c + [0, 0, 150], c + [0, 0, 700], 11, 10, 0.7)
        e.nuts([c + V3(0, 0, 156)], UP)
    # the gate valve: its body between two flanges, bonnet, yoke, a rising stem and the wheel, that looks to the south
    c = here((2.90, 4.45, 5.0))
    for z, M in ((-210, UP), (210, DOWN)):
        e.turn("iron", [(rad, -24), (161, -24), (164, -21), (164, -3), (161, 0), (rad + 12, 0)], c + V3(0, 0, z), M, 44, 1.0)
        e.ring(c + V3(0, 0, z), M, 141, 8, start=0.2)
        e.ring(c + V3(0, 0, z) + M @ V3(0, 0, -24), M @ DOWN, 141, 8, start=0.2)
    e.turn("iron", [(122, -190), (128, -150), (146, -90), (150, 0), (146, 90), (128, 150), (122, 190)], c, UP, 40, 1.0, smooth=60)
    F_ = SOUTH                                                       # looks to +y here
    e.box("iron", c + [-128, 0, -70], c + [128, 188, 70], 26, 1.0, seg=3)
    e.box("iron", c + [-160, 186, -98], c + [160, 208, 98], 6, 1.0)
    e.box("iron", c + [-160, 211, -98], c + [160, 233, 98], 6, 1.0)
    e.nuts([c + [i, 233, j] for i in (-136, -46, 46, 136) for j in (-76, 76)] + [c + [i, 233, 0] for i in (-138, 138)], F_)
    e.box("iron", c + [-96, 230, -52], c + [96, 300, 52], 18, 1.0, seg=2)
    e.turn("iron", [(46, 0), (46, 40), (40, 44)], c + V3(0, 298, 0), F_, 24, 1.0)
    e.turn("brass", [(30, 44), (52, 44), (54, 47), (54, 58), (51, 61), (18, 62)], c + V3(0, 298, 0), F_, 24, 1.2)
    for q in (-1, 1):
        e.m.box("iron", (0, 0, 0), (26, 176, 40), 5, rot((0, 0, 1), q * 9), at=c + V3(q * 66, 384, 0), obj=e.o, dens=1.0)
    e.box("iron", c + [-70, 462, -34], c + [70, 492, 34], 8, 1.0, seg=2)
    e.bar("rod", c + V3(0, 340, 0), c + V3(0, 640, 0), 17, 16, 1.2, True, 3)
    w = c + V3(0, 516, 0)
    a = np.linspace(0, TAU, 57)
    m.tube("wheel", np.stack([w[0] + 284 * np.cos(a), w[1] + 22 + 0 * a, w[2] + 284 * np.sin(a)], 1), 16.0, 14, caps=False, obj=o, dens=1.3)
    for k in range(6):
        t = k * TAU / 6 + 0.35
        d_ = V3(math.cos(t), 0, math.sin(t))
        b = np.cross(d_, [0, 1, 0]) * 26                             # curved spokes, so that the casting did not tear
        m.tube("wheel", spline(np.array([w + d_ * 34, w + d_ * 120 + b * 0.7 + V3(0, 4, 0), w + d_ * 200 + b + V3(0, 14, 0), w + d_ * 272 + V3(0, 22, 0)]), 10), np.linspace(15, 11, 10), 10, caps=False, obj=o, dens=1.2)
    e.turn("wheel", [(17, -28), (38, -28), (42, -24), (42, 24), (38, 28), (17, 28)], w, F_, 26, 1.2)
    e.nuts([w + V3(0, 28, 0)], F_, "bignut")


LAG, BARE = 128.0, 70.0
TORN = [(1050.0, 1210.0), (5480.0, 6010.0), (7900.0, 8040.0), (11080.0, 11420.0), (13380.0, 13600.0)]     # millimetres along the steam pipe where its coat is gone


def steam_line():
    R = 300.0
    P = [here(p) for p in ((-6.95, -0.95, 2.75), (-6.17, -0.95, 2.75), (-6.17, -3.22, 2.75), (0.55, -3.22, 2.75), (0.55, -0.60, 2.75), (-0.16, -0.60, 2.75), (-0.16, -0.60, 1.527))]
    out = [P[0][None]]
    for i in range(1, len(P) - 1):
        out.append(corner(P[i - 1], P[i], P[i + 1], R, 13))
    out.append(P[-1][None])
    c = np.concatenate(out)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    return c, s


def steam_pipe(m, o="SM_Under26_SteamPipe"):
    """Lagged with hair and plaster under canvas, wound with rope; from beside the level's mouth along the south wall, across to the pump and down to its steam flange."""
    e = Engine(m, o, library(m), 13)
    r = rng(31)
    c, s0 = steam_line()
    s = np.unique(np.concatenate([np.arange(0, s0[-1], 62.0), s0, *[np.linspace(a - 60, a + 40, 9) for a, _ in TORN], *[np.linspace(b - 40, b + 60, 9) for _, b in TORN], [s0[-1]]]))
    s = s[np.concatenate([[True], np.diff(s) > 4])]
    P = np.stack([np.interp(s, s0, c[:, i]) for i in range(3)], 1)
    total = s[-1]
    keep = np.ones(len(s))
    for a, b in TORN:
        keep = np.minimum(keep, 1 - sm(a - 12, a + 10, s) * sm(b + 12, b - 10, s))
    keep = np.minimum(keep, sm(total - 190, total - 215, s))
    Q = np.stack([s, 0 * s, 0 * s], 1)
    rad = LAG + 6 * fbm(Q, 700, 101, 3) + 5 * fbm(Q, 170, 102, 3)
    front = np.where((s < 3300)[:, None], V3(1, 0, 0.35), np.where((s < 9900)[:, None], V3(0, -1, 0.35), np.where((s < 12500)[:, None], V3(-1, 0, -0.2), np.where((s < 13200)[:, None], V3(0, -1, -0.3), V3(-0.8, -0.8, 0)))))
    on = keep > 0.5
    e_ = np.where(np.diff(np.concatenate([[0], on.astype(int), [0]])))[0].reshape(-1, 2)
    ends = []
    for a, b in e_:                                                  # the coat, piece by piece, its torn ends turned in towards the iron
        if b - a < 3:
            continue
        q = slice(a, b)
        halves(m, o, "coat", P[q], rad[q], front[q], 30, 1.0, 0.45, 70)
        for j, sg in ((a, -1), (b - 1, 1)):
            t = unit(P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)])
            ends.append((P[j], t * sg, rad[j], s[j]))
            if 60 < s[j] < total - 60:
                x = unit(np.cross([0.12, 0.31, 0.94], t * sg))
                M = np.stack([x, np.cross(t * sg, x), t * sg], 1)
                m.lathe("plaster", [(rad[j], 0), (rad[j] - 5, 5), (rad[j] - 24, 9), (BARE + 14, 4), (BARE, 16)], 30, M, P[j], wob=lambda th, j=j: 0.05 * np.sin(3 * th + j) + 0.04 * np.sin(7 * th + 2 * j), obj=o, dens=0.9, smooth=50)
    halves(m, o, "bare", P[(s > 900) & (s < 1360)], BARE, V3(1, 0, 0.3), 22, 0.8, 0.5)
    for a, b in TORN[1:]:
        k = (s > a - 90) & (s < b + 90)
        halves(m, o, "bare", P[k], BARE, front[k], 22, 0.9, 0.5)
    k = s > total - 330
    halves(m, o, "bare", P[k], BARE, front[k], 22, 0.9, 0.5)
    e.flange("iron", P[-1] + V3(0, 0, 0), DOWN, BARE, 112, 26, 0)    # sits on the pump's flange
    e.ring(P[-1] + V3(0, 0, 0), UP, 81, 8, start=0.0)
    # rope round it, one turn a span; at the holes it hangs loose
    T = unit(np.gradient(P, axis=0))
    A_ = np.empty_like(P)
    x = V3(0.1, 0.2, 0.97)
    for i in range(len(P)):
        x = unit(x - T[i] * (x @ T[i]))
        A_[i] = x
    B_ = np.cross(T, A_)
    for a, b in e_:
        if s[b - 1] - s[a] < 260:
            continue
        g = np.arange(s[a] + 40, s[b - 1] - 30, 11.5)
        pitch = 215.0
        w = TAU * (g / pitch + 0.10 * np.sin(g / 520))
        at = np.stack([np.interp(g, s, P[:, i]) for i in range(3)], 1)
        aa, bb = (unit(np.stack([np.interp(g, s, V[:, i]) for i in range(3)], 1)) for V in (A_, B_))
        rr = np.interp(g, s, rad) + 1.6
        m.tube("rope", at + rr[:, None] * (np.cos(w)[:, None] * aa + np.sin(w)[:, None] * bb), 5.4, 6, obj=o, dens=0.55)
    for (a, b), side in zip(TORN[1:4], (-1, 1, -1)):                 # rags of canvas, rope ends
        for j, sg in ((a, 1), (b, -1)):
            i = int(np.argmin(np.abs(s - j)))
            for k in range(3):
                th = r.uniform(-0.9, 0.9) + side * 0.3
                long, wide = r.uniform(120, 400), r.uniform(46, 105)
                d = unit(front[i] - T[i] * (front[i] @ T[i]))
                n_ = d * math.cos(th) + np.cross(T[i], d) * math.sin(th)
                p0 = P[i] - T[i] * sg * 14 + n_ * (rad[i] * 0.98)
                v = np.linspace(0, 1, 15)
                hang = p0 + T[i] * sg * (60 * np.sin(v * 1.6) + r.uniform(-20, 30) * v)[:, None] + n_ * (14 * np.sin(v * 3))[:, None] - V3(0, 0, 1) * (long * v ** 1.3)[:, None] + d * (40 * v * (1 - v))[:, None]
                u = np.linspace(-0.5, 0.5, 7)
                shred = np.clip(1.1 - 0.75 * v + 0.16 * np.sin(v * 17 + k), 0.12, 1)
                G_ = hang[None] + (u[:, None, None] * wide * shred[None, :, None]) * T[i] * sg + d * (7 * np.sin(u * 7 + k)[:, None] * (0.3 + v)[None, :])[..., None]
                sheet(m, o, G_, 1.6, ("rag", "rag"), dens=0.8, rim="rag")
            q = np.linspace(0, 1, 16)
            p0 = P[i] + front[i] * rad[i]
            m.tube("rope", np.stack([p0[0] + T[i][0] * sg * (50 * q), p0[1] + T[i][1] * sg * (50 * q) - 12 * np.sin(q * 3), p0[2] - r.uniform(160, 330) * q ** 1.4], 1), 5.4, 6, obj=o, dens=0.6)
    # hangers and brackets
    for x in (-5.35, -4.05, -2.75, -1.45, -0.15):
        at = here((x, -3.22, 2.75))
        a = np.linspace(-0.2, math.pi + 0.2, 13)
        strap(m, o, "iron", at + np.stack([0 * a, np.cos(a) * (LAG + 9), -np.sin(a) * (LAG + 9)], 1), V3(1, 0, 0), 38.0, 6.0, 0.7)
        e.box("iron", at + [-22, LAG - 60, 26], at + [22, 250, 42], 2, 0.6)
    for y in (-2.45, -1.25):
        at = here((0.55, y, 2.75))
        a = np.linspace(math.pi, TAU, 13)
        q = at + np.stack([np.cos(a) * (LAG + 9), 0 * a, np.sin(a) * (LAG + 9)], 1)
        strap(m, o, "iron", np.concatenate([[q[0] + V3(0, 0, 150)], q, [q[-1] + V3(0, 0, 150)]]), V3(0, 1, 0), 38.0, 6.0, 0.7)
        e.box("iron", at + [-LAG - 18, -20, 142], at + [LAG + 18, 20, 156], 2, 0.7)
        e.bar("iron", at + [0, 0, 150], at + [0, 0, 3200], 10, 10, 0.35, True, 6)


def paint_pipes(A):
    p, l, q = A.p, A.l, A.on
    y, z, up = p[:, 1], p[:, 2], A.n[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.024, 0.018), 0.8)
    lib = q("nut", "rivet")
    ir = q("iron", "nut", "rivet", "bare", "wheel")
    n1, n2, n3 = rusty(A, ir * 1.0, 111, 0.8, 0.45, (np.array([0.021, 0.018, 0.015], F), -0.30))                                       # it was tarred once
    m1, m2, m3 = fbm(p, 520, 112, 4), fbm(p, 70, 113, 5), fbm(p, 9, 114, 4)
    A.lay(ir * np.clip(0.45 + 0.5 * m1 + 0.3 * m2, 0, 0.8), np.array([0.040, 0.026, 0.018], F) * (1 + 0.2 * m3)[:, None], 0.82)            # damp has drawn it all together
    wh = q("wheel")
    A.lay(wh * sm(0.0, 0.3, m2 + 0.4 * m3) * 0.70, np.array([0.082, 0.017, 0.012], F) * (1 + 0.15 * m3)[:, None], 0.64)               # a red wheel
    A.lay(wh * sm(0.30, 0.5, m2 + 0.4 * m3) * 0.8, RUST, 0.86)
    A.lay(q("rod") * 1.0, np.array([0.050, 0.035, 0.024], F) * (1 + 0.2 * m3)[:, None], 0.64, 0.1)
    b = q("brass")
    A.lay(b * 1.0, np.array([0.120, 0.080, 0.032], F) * (1 + 0.2 * m2)[:, None], 0.56, 0.4)
    A.lay(b * sm(0.0, 0.4, m2) * 0.7, (0.045, 0.070, 0.050), 0.82, 0.0)
    ru = fbm(np.stack([p[:, 0], y, z / 9], 1), 24, 115, 5)
    A.lay((ir & ~lib) * (np.abs(up) < 0.7) * sm(0.12, 0.45, ru + 0.15 * m1) * 0.55, np.array([0.100, 0.048, 0.021], F) * (1 + 0.3 * m3)[:, None], 0.86, 0.0)
    # canvas: once white, now the colour of a hundred and thirty years of damp, wound on aslant, one turn over the last
    c = q("coat")
    s, th = l[:, 0], l[:, 1]
    lap = np.mod(s / 148.0 + th / TAU, 1.0)
    P = np.stack([s, 128 * np.cos(th), 128 * np.sin(th)], 1).astype(F)
    A.lay(c * 1.0, np.array([0.235, 0.205, 0.155], F) * (1 + 0.12 * m1 + 0.10 * m2 + 0.05 * m3)[:, None], 0.90)
    A.h += c * (2.2 * sm(0.0, 0.03, lap) - 2.2 * lap + 1.3 * m2 + 0.12 * np.sin(s * TAU / 2.6) * np.sin(th * 128 * TAU / 2.6))
    A.lay(c * np.exp(-(np.minimum(lap, 1 - lap) * 148 / 2.6) ** 2) * 0.7, (0.060, 0.047, 0.032), 0.92)
    wr = (1 - np.abs(fbm(P * np.array([1, 0.5, 0.5], F), 60, 116, 4))) ** 9
    A.h += c * 1.8 * wr
    stain = fbm(P * np.array([1, 0.6, 0.6], F), 330, 117, 5, 0.6)
    A.lay(c * sm(0.02, 0.35, stain + 0.10 * sm(0.4, -0.8, up)) * 0.62, np.array([0.098, 0.068, 0.040], F) * (1 + 0.2 * m2)[:, None], 0.88)
    edge = np.abs(stain - 0.06)
    A.lay(c * sm(0.030, 0.0, edge) * 0.45, (0.062, 0.040, 0.022), 0.88)                                                                 # each wet winter left its ring
    A.lay(c * sm(0.20, 0.5, fbm(P, 120, 118, 5)) * 0.55, (0.040, 0.042, 0.030), 0.92)                                                  # mould
    A.lay(c * sm(0.15, 0.6, ru) * (np.abs(up) < 0.8) * 0.35, (0.115, 0.060, 0.028), 0.88)
    g = q("plaster")
    A.lay(g * 1.0, np.array([0.300, 0.282, 0.245], F) * (1 + 0.12 * m2 + 0.12 * m3)[:, None], 0.95)
    A.h += g * (1.8 * m3 + 1.2 * m2)
    A.lay(g * sm(0.0, 0.4, m2) * 0.5, (0.130, 0.105, 0.075), 0.95)
    w = q("rag")
    A.lay(w * 1.0, np.array([0.165, 0.138, 0.098], F) * (1 + 0.2 * m2 + 0.1 * m3)[:, None], 0.92)
    A.lay(w * sm(0.0, 0.4, m2 + 0.3 * m1) * 0.6, (0.060, 0.044, 0.028), 0.92)
    A.h += w * (0.8 * m3 + 0.6 * m2)
    r_ = q("rope")
    A.lay(r_ * 1.0, np.array([0.115, 0.088, 0.054], F) * (1 + 0.35 * np.sin(l[:, 0] * TAU / 13 + l[:, 1]) + 0.15 * m2)[:, None], 0.92)
    A.h += r_ * 0.9 * np.sin(l[:, 0] * TAU / 13 + l[:, 1])
    # soot under the roof, limewash, dust
    A.lay(sm(0.60, 0.22, A.ao + 0.10 * m2) * 0.70, (0.018, 0.014, 0.010), 0.9, 0.0)
    c_ = cells(p + 14 * np.stack([m2, m3, m1], 1), 52.0, 119)
    k = 0.46 * np.mod(c_[2] * 3.31, 1) ** 1.6 * (np.mod(c_[2] * 7.77, 1) < 0.04 + 0.40 * sm(0.05, 0.45, fbm(p, 600, 120, 3))) * (~lib)
    A.lay(sm(k, k * 0.6, c_[0] + 0.05 * m3) * (k > 0.03) * 0.85, LIME * (0.92 + 0.12 * m3)[:, None], 0.92, 0.0)
    lie = sm(0.45, 0.92, up) * np.clip(0.60 + 0.42 * m2 + 0.30 * m3 + 0.25 * m1, 0, 1)
    A.lay(lie * np.where(lib, 0.35, 0.72), np.array([0.195, 0.172, 0.136], F) * (0.86 + 0.18 * m3 + 0.14 * m2)[:, None], 0.95, 0.0)
    A.h += lie * (~lib) * (0.5 + 0.6 * m3 + 0.5 * m2)
    A.r = np.clip(A.r, 0.46, 1)


GROUPS = {"Pump": (pump, paint_pump, 4096, 4096, 120.0, 1700), "Pipes": (lambda m: (rising_main(m), steam_pipe(m)), paint_pipes, 4096, 2048, 90.0, 1300)}
