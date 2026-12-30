# ==========================================================================
#  THE DROP  -  Bus 41 as mission 1.4 finds it (Blender 5.3): the same bus as Layer 2's (blender/td_fire_dalton.py), upright, with windows you see
#  through and everything that belongs inside. Metres, nose +X, nearside (the door) +Y, wheels on z = 0.
#    SM_Bus41_Shell       the outside: td_fire_dalton's skin, roof, ends and underside, the window band cut into pillars, the door's opening
#    SM_Bus41_Glass       the panes (slot M_Fire_Glass); the back window is not in it: the game breaks that one (TDBreakableGlass)
#    SM_Bus41_Inside      floor, steps, lining, ceiling with its light strips, wheel boxes, the back bench, rails, poles, bells, straps, notices, the
#                         door's leaves, the cab with its dash, wheel and half door, the sign over the screen (slot M_Fire_LensStop: "STOPPING")
#    SM_Bus41_Seat        one double seat, origin on the floor under its middle, facing +X; SEATS says where they stand
#    SM_Bus41_DriverSeat  the driver's, on its rail
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- bus41        bakes and exports them
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_dalton as D  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, frame, move, rear, front, rrect, turn  # noqa: E402

SKIN, UNDER, IN, FIT, SEAT = "BusSkin", "BusBelly", "BusIn", "BusFit", "BusSeat"
SURF = dict(D.SURF)
SURF.update({       # colour (linear), roughness, metallic, kind, film, dust, edge
    "FloorVinyl": ((0.042, 0.050, 0.062), 0.46, 0.0, "vinyl", 0.70, 0.55, 0.4),
    "LinerGrey": ((0.330, 0.340, 0.345), 0.42, 0.0, "plastic", 0.30, 0.35, 0.5),
    "LinerCream": ((0.560, 0.520, 0.420), 0.44, 0.0, "plastic", 0.16, 0.30, 0.4),
    "CeilWhite": ((0.620, 0.610, 0.570), 0.50, 0.0, "plastic", 0.05, 0.20, 0.3),
    "JointAlu": ((0.480, 0.485, 0.490), 0.38, 1.0, "metal", 0.30, 0.30, 0.6),
    "RailYellow": ((0.680, 0.370, 0.012), 0.34, 0.0, "blackworn", 0.10, 0.15, 0.7),
    "StrapGrey": ((0.060, 0.060, 0.064), 0.60, 0.0, "plastic", 0.15, 0.25, 0.6),
    "BellBlack": ((0.020, 0.020, 0.021), 0.38, 0.0, "plastic", 0.10, 0.20, 0.7),
    "BellRed": ((0.420, 0.012, 0.010), 0.28, 0.0, "plastic", 0.10, 0.10, 0.8),
    "NosingYellow": ((0.600, 0.400, 0.020), 0.55, 0.0, "blackworn", 0.80, 0.50, 1.0),
    "Moquette": ((0.090, 0.012, 0.022), 0.92, 0.0, "moquette", 0.30, 0.30, 0.3),
    "Piping": ((0.022, 0.020, 0.024), 0.62, 0.0, "rubber", 0.20, 0.25, 0.3),
    "SeatShell": ((0.075, 0.078, 0.084), 0.44, 0.0, "scuffed", 0.40, 0.45, 0.8),
    "SeatFrame": ((0.110, 0.112, 0.116), 0.46, 0.0, "blackworn", 0.60, 0.45, 0.8),
    "DashBlack": ((0.024, 0.024, 0.026), 0.56, 0.0, "plastic", 0.15, 0.50, 0.7),
    "CabGrey": ((0.120, 0.124, 0.130), 0.50, 0.0, "plastic", 0.30, 0.40, 0.7),
    "GaugeFace": ((0.010, 0.010, 0.011), 0.20, 0.0, "flat", 0.0, 0.10, 0.0),
    "NoticeWhite": ((0.640, 0.640, 0.610), 0.34, 0.0, "film", 0.15, 0.10, 0.0),
    "NoticeBlue": ((0.018, 0.070, 0.240), 0.34, 0.0, "film", 0.15, 0.10, 0.0),
    "NoticeGreen": ((0.010, 0.170, 0.070), 0.34, 0.0, "film", 0.15, 0.10, 0.0),
    "AdPaper": ((0.560, 0.545, 0.480), 0.40, 0.0, "film", 0.10, 0.10, 0.0),
    "AdTeal": ((0.020, 0.150, 0.170), 0.40, 0.0, "film", 0.10, 0.10, 0.0),
    "AdOchre": ((0.500, 0.250, 0.030), 0.40, 0.0, "film", 0.10, 0.10, 0.0),
    "InkBlack": ((0.012, 0.012, 0.013), 0.45, 0.0, "flat", 0.05, 0.05, 0.0),
    "InkWhite": ((0.680, 0.680, 0.660), 0.45, 0.0, "flat", 0.05, 0.05, 0.0),
    "InkRed": ((0.420, 0.014, 0.012), 0.45, 0.0, "flat", 0.05, 0.05, 0.0),
    "ExtRed": ((0.360, 0.010, 0.010), 0.28, 0.0, "paint", 0.10, 0.25, 0.5),
    "DoorRubber": ((0.016, 0.016, 0.017), 0.60, 0.0, "rubber", 0.50, 0.40, 0.0),
})
LENS = {"Red": (0.42, 0.012, 0.008), "Blue": (0.012, 0.05, 0.55), "White": (0.62, 0.63, 0.64), "Amber": (0.75, 0.24, 0.010), "Head": (0.62, 0.64, 0.66),
        "Tail": (0.42, 0.012, 0.008), "Work": (0.70, 0.68, 0.62), "Scene": (0.62, 0.64, 0.66), "Marker": (0.75, 0.24, 0.010), "Reverse": (0.62, 0.63, 0.64),
        "Stop": (0.60, 0.020, 0.012)}
PLACE = {"LENS_COL": LENS}
VEHICLE = True

ZF, ZS, ZR = 0.36, 0.56, 0.76                    # the floor at the front, the step, the floor over the engine's drive
XS0, XS1 = -1.05, -1.35                          # the two risers
YW = 1.205                                       # the lining
DOOR = (4.003, 5.205)                            # two joints of the skin's rings, so its band ends exactly there
BAYS = [4.12 - 1.58 * k for k in range(6)]       # each pane from x - 1.555 to x
SEATS = [(x, s * 0.755, ZR, 0) for x in (-1.92, -2.69, -3.46, -4.23) for s in (-1, 1)] + [(x, s * 0.755, ZF, 0) for x in (-0.42, 0.36) for s in (-1, 1)] + [(1.14, -0.755, ZF, 0), (1.92, -0.755, ZF, 0)]
DRIVER = (4.52, -0.72, 0.52)


class Skin(Kit):
    """td_fire_dalton builds the whole closed bus; this lets the parts out that would shut the windows and the door."""

    def loft(self, mat, rings, closed=True, caps=(True, True), flip=False):
        if mat == "BusGasket" and closed and len(rings) == 4:                      # the band behind the windows
            return
        super().loft(mat, rings, closed, caps, flip)

    def plate(self, mat, outer, *a, **k):
        if mat == "BusMaroon" and k.get("wall") == "BusGasket" and min(p[0] for p in outer) < -5.3 and max(p[0] for p in outer) < -3.0:
            for x0, x1 in ((-DOOR[0], None), (None, -DOOR[1])):                    # nearside, from the front wheel on: only what is beside the door
                lp = L.clip(outer, 1.0, 0.0, x0) if x0 is not None else L.clip(outer, -1.0, 0.0, -x1)
                if len(lp) > 2:
                    super().plate(mat, lp, *a, **k)
            return
        super().plate(mat, outer, *a, **k)

    def keep(self, test):
        """Drops the faces for which test(surface, centre) is false."""
        ids = []
        for i, f in enumerate(self.f):
            c = [sum(self.v[k][a] for k in f) / len(f) for a in range(3)]
            if test(self.fm[i], c):
                ids.append(i)
        self.uv = {n: self.uv[i] for n, i in enumerate(ids) if i in self.uv}
        for nm in ("f", "fm", "fs", "fw"):
            a = getattr(self, nm)
            setattr(self, nm, [a[i] for i in ids])


def offs(x, z, off=0.0):
    return D.side_pt(-1, x, z, off)


def near(x, z, off=0.0):
    return D.side_pt(1, x, z, off)


def nose(s, z, off=0.0):
    return D.end_pt(True, s, z, off)


def tail(s, z, off=0.0):
    return D.end_pt(False, s, z, off)


def in_door(c):
    return c[1] > 0.9 and DOOR[0] - 0.02 < c[0] < DOOR[1] + 0.02


# ------------------------------------------------------------------ outside
def shell(K):
    D.BUS, D.UNDER = SKIN, UNDER
    D.bus(K)
    K.keep(lambda m, c: m not in ("BusGlass", "Craze") and not (in_door(c) and 0.30 < c[2] < 2.262) and not (m == "BusGasket" and abs(c[1]) > 1.2 and 0.94 < c[2] < 1.01))
    for i, m in enumerate(K.fm):                                                     # the lamps that the game lights: dipped beams, tail, brake, indicators
        if m.startswith("Lamp"):
            c = [sum(K.v[k][a] for k in K.f[i]) / len(K.f[i]) for a in range(3)]
            n = ("Head" if c[0] > 0 and abs(c[1]) > 0.85 else "") if m == "LampClear" else "Amber" if m == "LampAmberOff" else "Red" if 0.67 < c[2] < 0.85 else "Tail"
            if n:
                K.fm[i] = "M_Fire_Lens" + n
    with K.use(SKIN, 0.8):                                                           # the rubbing strip along the waist stops at the arches and the door
        for s, last in ((-1, 5.38), (1, DOOR[0] - 0.05)):
            with K.at(L.side(s, D.WD / 2)):
                for a, b in ((-5.50, D.WX[1] - 0.64), (D.WX[1] + 0.64, D.WX[0] - 0.64), (D.WX[0] + 0.64, last)):
                    a, b = sorted((-s * a, -s * b))
                    K.box("BusGasket", (a, 0.955, 0.0), (b, 0.995, 0.014), 0.004)
    with K.use(SKIN, 0.8):
        for s, pt in ((-1, offs), (1, near)):                                       # pillars between the panes, a rail over and under them
            posts = [(x - 1.585, x - 1.515) for x in BAYS] + [(4.085, 4.285)] + [(5.185, 5.45)]
            if s > 0:
                posts = [p for p in posts if p[1] < 4.0] + [(3.90, DOOR[0]), (DOOR[1], 5.45)]
            posts += [(-5.62, -5.30)]
            for a, b in posts:
                D.patch(K, "BusGasket", pt, a, b, 1.09, 2.28, -0.001, 0.002, 1, 3, 0.055)
            end = 5.45 if s < 0 else DOOR[0]
            for z0, z1 in ((1.09, 1.172), (2.198, 2.28)):
                D.patch(K, "BusGasket", pt, -5.62, end, z0, z1, -0.001, 0.002, 24, 1, 0.055)
        S = D.end_len(True, 1.6)
        for a, b in ((-S - 0.02, -S + 0.125), (S - 0.125, S + 0.02)):
            D.patch(K, "BusGasket", nose, a, b, 1.09, 2.28, -0.001, 0.002, 4, 4, 0.05)
        D.patch(K, "BusGasket", nose, -S, S, 2.235, 2.28, -0.001, 0.002, 26, 1, 0.05)
        S = D.end_len(False, 1.6)
        for a, b in ((-S - 0.02, -S + 0.225), (S - 0.225, S + 0.02)):
            D.patch(K, "BusGasket", tail, a, b, 1.40, 2.28, -0.001, 0.002, 4, 4, 0.05)
        D.patch(K, "BusGasket", tail, -S, S, 1.09, 1.44, -0.001, 0.002, 18, 1, 0.05)
        D.patch(K, "BusGasket", tail, -S, S, 2.195, 2.28, -0.001, 0.002, 18, 1, 0.05)
    with K.use(SKIN, 1.0):                                                           # the door's frame
        for x in (DOOR[0] - 0.012, DOOR[1] + 0.012):
            K.box("BusGrey", (x - 0.030, 1.165, 0.33), (x + 0.030, 1.268, 2.30), 0.006)
        K.box("BusGrey", (DOOR[0], 1.165, 2.232), (DOOR[1], 1.262, 2.30), 0.006)
        K.box("BusGrey", (DOOR[0], 1.10, 0.300), (DOOR[1], 1.272, 0.352), 0.006)


def glass(K):
    G = "M_Fire_Glass"
    with K.use(FIT, 1.0):
        for s, pt in ((-1, offs), (1, near)):
            for i, x in enumerate(BAYS):
                if (s, i) in ((1, 2), (-1, 4)):                                      # two went on the way down
                    continue
                if s > 0 and i == 0:
                    D.patch(K, G, pt, x - 1.555, 3.93, 1.15, 2.22, 0.0035, 0.055, 1, 3)
                    continue
                D.patch(K, G, pt, x - 1.555, x, 1.15, 2.22, 0.0035, 0.055, 1, 3)
        D.patch(K, G, offs, 4.25, 5.22, 1.16, 2.21, 0.0035, 0.07, 1, 3, slant=0.02)
        S = D.end_len(True, 1.6)
        D.patch(K, G, nose, -S + 0.10, S - 0.10, 1.02, 2.26, 0.006, 0.10, 26, 6, 0.008)
        for a, b in leaves():                                                        # the door's own
            with K.at(frame(((a + b) / 2, 1.222, 0.0), (-1, 0, 0), Z, Y)):
                K.plate(G, rrect(-(b - a) / 2 + 0.05, 0.52, (b - a) / 2 - 0.05, 2.14, 0.05), t=0.006, b=0.0, lift=0.0, back=True)
        with K.at(frame((4.42, -0.225, 0.0), (-1, 0, 0), Z, Y)):                     # the screen between him and his passengers
            K.plate(G, rrect(-0.33, 1.27, 0.33, 2.02, 0.06), t=0.006, b=0.0, back=True)


def leaves():
    m = (DOOR[0] + DOOR[1]) / 2
    return ((DOOR[0] + 0.022, m - 0.004), (m + 0.004, DOOR[1] - 0.022))


# ------------------------------------------------------------------ inside
def wall(s, y=YW):
    """A frame on the lining of side s, looking into the bus: local x is s * X, y up, z inwards."""
    return frame((0.0, s * y, 0.0), (s, 0, 0), Z, (0, -s, 0))


def notice(K, lines, w, h, ground="NoticeWhite", ink="InkBlack", size=0.02, title=None, tsize=0.03, tink=None):
    K.plate(ground, rrect(-w / 2, -h / 2, w / 2, h / 2, min(w, h) * 0.06), t=0.0014, b=0.0003, lift=0.0014)
    y = h / 2 - 0.014
    with K.at(move(0, 0, 0.0016)):
        if title:
            y -= tsize
            with K.at(move(0, y, 0)):
                K.text(tink or ink, title, tsize, z=0.0004, font="Carlito-Bold.ttf", edge=False, res=2, fit=min(w * 0.9, tsize * 0.62 * len(title)))
            y -= size * 0.75
        for t in lines:
            y -= size
            with K.at(move(0, y, 0)):
                K.text(ink, t, size, z=0.0004, font="Carlito-Bold.ttf", edge=False, res=1, fit=min(w * 0.9, size * 0.56 * max(1, len(t))))
            y -= size * 0.55


def inner(K, mat, pt, u0, u1, z0, z1, nu, nz, off, flip):
    """The inside of the skin: td_fire_dalton's surfaces only have an outside."""
    rows = [[pt(u0 + (u1 - u0) * i / nu, z0 + (z1 - z0) * k / nz, -off) for i in range(nu + 1)] for k in range(nz + 1)]
    K.loft(mat, rows, closed=False, caps=(False, False), flip=flip)


def ends(K):
    S = D.end_len(True, 1.6)
    with K.use(IN, 0.9):
        inner(K, "LinerGrey", nose, -S - 0.02, S + 0.02, 0.34, 1.045, 30, 4, 0.036, True)
        inner(K, "CabGrey", offs, 4.00, 5.46, 0.34, 1.115, 6, 2, 0.040, True)
        inner(K, "LinerGrey", near, DOOR[1] + 0.03, 5.46, 0.34, 1.115, 2, 2, 0.040, False)
        for a, b in ((-S - 0.02, -S + 0.140), (S - 0.140, S + 0.02)):
            inner(K, "BellBlack", nose, a, b, 1.00, 2.31, 5, 6, 0.052, True)
        inner(K, "BellBlack", nose, -S, S, 2.222, 2.31, 26, 1, 0.052, True)
        inner(K, "BellBlack", offs, 5.17, 5.46, 1.05, 2.31, 3, 5, 0.056, True)
        inner(K, "BellBlack", offs, 4.00, 4.30, 1.05, 2.31, 2, 5, 0.056, True)
        inner(K, "BellBlack", offs, 4.00, 5.46, 2.185, 2.31, 6, 1, 0.056, True)
        inner(K, "BellBlack", offs, 4.00, 5.46, 1.05, 1.185, 6, 1, 0.056, True)
        inner(K, "BellBlack", near, DOOR[1], 5.46, 1.05, 2.31, 3, 5, 0.056, False)
        S = D.end_len(False, 1.6)
        for a, b in ((-S - 0.02, -S + 0.240), (S - 0.240, S + 0.02)):
            inner(K, "LinerCream", tail, a, b, 1.38, 2.32, 5, 5, 0.052, False)
        inner(K, "LinerCream", tail, -S, S, 2.185, 2.32, 18, 1, 0.052, False)
        inner(K, "LinerCream", tail, -S, S, 1.38, 1.445, 18, 1, 0.052, False)
        K.box("CeilWhite", (-5.62, -1.12, 2.31), (-5.48, 1.12, 2.68), 0.02)          # the ceiling's end over the back window


def inside(K):
    floors(K)
    ends(K)
    lining(K)
    ceiling(K)
    rails(K)
    bench(K)
    door(K)
    cab(K)


def floors(K):
    with K.use(IN, 1.0):
        K.box("FloorVinyl", (XS0, -1.215, ZF - 0.03), (5.50, 1.215, ZF), 0.0)
        K.box("FloorVinyl", (XS1, -1.215, ZF), (XS0, 1.215, ZS), 0.004)
        K.box("FloorVinyl", (-5.62, -1.215, ZF), (XS1, 1.215, ZR), 0.004)
        for x, z in ((XS0, ZS), (XS1, ZR)):
            K.box("NosingYellow", (x - 0.048, -0.44, z - 0.001), (x + 0.004, 0.44, z + 0.0035), 0.001)
            K.box("NosingYellow", (x + 0.0002, -0.44, z - 0.040), (x + 0.0042, 0.44, z + 0.003), 0.001)
            for i in range(4):
                K.box("BellBlack", (x - 0.042 + i * 0.011, -0.43, z + 0.0030), (x - 0.037 + i * 0.011, 0.43, z + 0.0052), 0.0)
        for s in (-1, 1):                                                            # aisle lines, the skirting with its heaters
            K.box("NosingYellow", (XS0 + 0.01, s * 0.325 - 0.010, ZF - 0.002), (3.92, s * 0.325 + 0.010, ZF + 0.0008), 0.0)
        for x0, x1, s, zt in ((2.42, 3.80, -1, 1.10), (2.42, 3.80, 1, 1.10), (-3.55, -2.25, -1, 1.10), (-3.55, -2.25, 1, 1.10)):
            K.box("LinerGrey", (x0, min(s * 0.74, s * 1.215), ZF if x0 > 0 else ZR), (x1, max(s * 0.74, s * 1.215), zt), 0.035)
            y = s * 0.7395
            for xx in (x0 + 0.05, x1 - 0.05):
                for zz in (0.5, 1.02) if x0 > 0 else (0.86, 1.02):
                    K.bolt("JointAlu", (xx, y, zz), (0, -s, 0), 0.008, 0.003)
        # nearside, over the front wheel: the pen for bags, two rails and its board
        for z in (1.28, 1.46):
            K.tube("RailYellow", [(2.46, 0.78, z), (3.76, 0.78, z)], 0.012, 10)
        for x in (2.46, 3.10, 3.76):
            K.tube("RailYellow", [(x, 0.78, 1.08), (x, 0.78, 1.50)], 0.014, 10)
        # offside: a case left on the box, the fire extinguisher on the cab's wall
        K.box("SeatShell", (2.70, -1.12, 1.10), (3.32, -0.82, 1.52), 0.045)
        K.tube("BellBlack", [(2.90, -0.97, 1.52), (2.90, -0.97, 1.56), (3.12, -0.97, 1.56), (3.12, -0.97, 1.52)], 0.010, 8, bend=0.02)


def lining(K):
    for s in (-1, 1):
        x1 = 4.02 if s < 0 else DOOR[0] - 0.04
        lx = (lambda a, b: (min(s * a, s * b), max(s * a, s * b)))
        with K.use(IN, 1.0), K.at(wall(s)):
            a, b = lx(-5.60, x1)
            K.plate("LinerGrey", rrect(a, ZF, b, 1.075, 0.0), t=0.012, b=0.0)                      # below the windows
            holes = []
            for i, x in enumerate(BAYS):
                h0, h1 = lx(x - 1.505, min(x - 0.050, x1 - 0.06))
                holes.append(rrect(h0, 1.180, h1, 2.190, 0.075, 5))
            K.plate("LinerCream", rrect(a, 1.075, b, 2.310, 0.0), holes, t=0.050, b=0.004, lift=0.002)
            K.box("JointAlu", (a, 1.062, 0.0), (b, 1.090, 0.007), 0.002)
            for x in BAYS:
                xj = s * (x - 0.0125)
                if a < xj < b:
                    K.box("JointAlu", (xj - 0.011, ZF, 0.0), (xj + 0.011, 1.062, 0.0045), 0.001)
            zf = lambda x: ZF if x > XS0 else ZR
            for x0, x2 in ((-5.4, -3.6), (-2.2, -1.40), (-0.98, 0.9), (0.98, 2.38)):                # heaters along the floor
                h0, h1 = lx(x0, x2)
                K.box("BellBlack", (h0, zf(x0) + 0.02, 0.0), (h1, zf(x0) + 0.17, 0.045), 0.010)
                n = int((h1 - h0) / 0.030)
                for i in range(n):
                    K.box("GaugeFace", (h0 + 0.02 + i * 0.030, zf(x0) + 0.135, 0.0445), (h0 + 0.032 + i * 0.030, zf(x0) + 0.158, 0.0456), 0.0)
        # hammers behind glass on the pillars, notices under them
        with K.use(FIT, 2.0):
            for x in (0.945, -2.215):
                with K.at(wall(s), move(s * x, 1.66, 0.003)):
                    K.box("BellRed", (-0.036, -0.085, 0.0), (0.036, 0.085, 0.022), 0.005)
                    K.box("GaugeFace", (-0.027, -0.060, 0.0215), (0.027, 0.045, 0.0225), 0.0)
                    K.box("InkRed", (-0.022, 0.012, 0.0222), (0.022, 0.026, 0.0250), 0.002)
                    K.box("InkRed", (-0.004, -0.052, 0.0222), (0.004, 0.014, 0.0245), 0.001)
                    with K.at(move(0, 0.066, 0.0226)):
                        K.text("InkWhite", "BREAK GLASS", 0.0088, z=0.0004, font="Carlito-Bold.ttf", edge=False, res=1, fit=0.056)
    with K.use(FIT, 1.7):
        for s, x, z, w, h, g, i, tl, ln, ts, sz in (
                (-1, -0.633, 1.70, 0.058, 0.15, "NoticeGreen", "InkWhite", "EXIT", ["Emergency", "window"], 0.018, 0.0095),
                (1, -0.633, 1.72, 0.060, 0.12, "NoticeWhite", "InkBlack", "CCTV", ["is working", "on this bus"], 0.018, 0.0085),
                (-1, 1.70, 0.86, 0.34, 0.18, "NoticeBlue", "InkWhite", "PLEASE GIVE UP THIS SEAT", ["if someone needs it more than you do"], 0.021, 0.015),
                (1, 1.62, 0.86, 0.30, 0.24, "NoticeBlue", "InkWhite", "WHEELCHAIR SPACE", ["Prams are welcome here.", "Wheelchairs come first."], 0.024, 0.018)):
            with K.at(wall(s), move(s * x, z, 0.006)):
                notice(K, ln, w, h, g, i, sz, tl, ts)
        # the wheelchair's backrest and two seats folded up
        K.box("Moquette", (0.93, 0.76, 0.86), (0.99, 1.16, 1.62), 0.025)
        K.tube("RailYellow", [(0.95, 0.96, ZF), (0.95, 0.96, 0.88)], 0.020, 12)
        for x in (1.42, 1.90):
            K.box("SeatShell", (x - 0.21, 1.10, 0.78), (x + 0.21, 1.16, 1.20), 0.025)
            K.box("Moquette", (x - 0.195, 1.075, 0.80), (x + 0.195, 1.105, 1.18), 0.014)


def ceiling(K):
    x0, x1 = -5.50, 5.22
    with K.use(IN, 0.9):
        with K.at(frame((0, 0, 2.665), X, -Y, -Z)):
            hatch = [rrect(x - 0.34, -0.40, x + 0.34, 0.40, 0.05) for x in (2.35, -2.30)]
            K.plate("CeilWhite", rrect(x0, -0.74, x1, 0.74, 0.0), hatch, t=0.05, b=0.003)
            for x in (-4.65, -3.10, -1.55, 0.0, 1.55, 3.10, 4.55):
                K.box("JointAlu", (x - 0.012, -0.735, 0.0), (x + 0.012, 0.735, 0.004), 0.001)
        for x in (2.35, -2.30):                                                      # the hatches from below, a red lever each
            with K.at(frame((x, 0, 2.700), X, -Y, -Z)):
                K.plate("LinerCream", rrect(-0.35, -0.41, 0.35, 0.41, 0.05), t=0.01, b=0.002)
                K.tube("BellRed", [(-0.10, 0.27, 0.0), (-0.10, 0.27, 0.030), (0.10, 0.27, 0.030), (0.10, 0.27, 0.0)], 0.009, 8, bend=0.012)
                with K.at(move(0, 0.10, 0.0006)), K.use(FIT, 1.6):
                    notice(K, ["Push the lever, push the hatch"], 0.42, 0.13, "NoticeGreen", "InkWhite", 0.022, "EMERGENCY EXIT", 0.034)
    ads = [("AdPaper", "InkBlack", "Lost something?", ["Dalton Street depot, weekdays 8 to 4"]), ("AdTeal", "InkWhite", "CARRICK HOMES", ["Riverside living, from the ground up"]),
           ("NoticeWhite", "InkRed", "Night buses. Every night.", ["41  Dalton Street - Halloran Road - Riverside"]), ("AdOchre", "InkBlack", "St Brendan's food bank", ["Thursdays 5 to 8. Come as you are"]),
           ("AdPaper", "InkBlack", "See it. Say it.", ["Tell the driver about anything that looks wrong"]), ("AdTeal", "InkWhite", "Graybridge Baths", ["Open again since May. First swim free"])]
    for s in (-1, 1):
        # the slope between the ceiling and the windows: panels with the advertisements in their rails
        o, t = Vector((0, s * 0.9475, 2.485)), Vector((0, s * 0.415, -0.350)).normalized()
        n = (X.cross(t) if X.cross(t).z < 0 else t.cross(X)).normalized()
        xa = X if X.cross(-t).dot(n) > 0 else -X
        fr = frame(o, xa, -t, n)
        with K.use(IN, 0.9), K.at(fr):
            f = 1.0 if xa.x > 0 else -1.0
            a, b = sorted((f * x0, f * (x1 if s < 0 else x1)))
            K.plate("CeilWhite", [(a, -0.276), (b, -0.276), (b, 0.276), (a, 0.276)], t=0.01, b=0.0)
            for v in (-0.150, 0.150):
                K.box("JointAlu", (a, v - 0.007, 0.0), (b, v + 0.007, 0.008), 0.002)
        for i in range(7):
            x = -4.75 + i * 1.42
            with K.use(FIT, 1.0), K.at(fr, move(f * x, 0.0, 0.002)):
                g, ink, tl, ln = ads[(i * 2 + (0 if s < 0 else 3)) % len(ads)]
                if (s, i) in ((1, 4), (-1, 1)):                                       # torn out, only the rails are left
                    continue
                notice(K, ln, 1.10, 0.262, g, ink, 0.034, tl, 0.066)
        # the light strips: a lens as long as an arm between grey end caps
        with K.use(IN, 1.0):
            for i in range(7):
                a, b = -5.30 + i * 1.50, -5.30 + i * 1.50 + 1.42
                K.box("M_Fire_LensWork" if (s, i) not in ((1, 1), (-1, 5)) else "CeilWhite", (a + 0.03, s * 0.76 - 0.052, 2.612), (b - 0.03, s * 0.76 + 0.052, 2.660), 0.014)
                for x in (a, b - 0.03):
                    K.box("LinerGrey", (x, s * 0.76 - 0.060, 2.604), (x + 0.03, s * 0.76 + 0.060, 2.666), 0.006)
    # over the screen: the bulkhead, the sign, the clock that stopped, a camera
    with K.use(FIT, 1.0):
        with K.at(rear(5.20)):
            K.plate("LinerCream", rrect(-1.17, 2.235, 1.17, 2.68, 0.02), t=0.05, b=0.004)
        with K.at(rear(5.175, 0.12)), K.use(td=1.8):
            K.box("BellBlack", (-0.36, 2.40, 0.0), (0.36, 2.55, 0.035), 0.008)
            K.box("GaugeFace", (-0.33, 2.420, 0.0345), (0.33, 2.530, 0.0356), 0.0)
            with K.at(move(0, 2.475, 0.0358)):
                K.text("M_Fire_LensStop", "STOPPING", 0.066, z=0.0008, font="Carlito-Bold.ttf", space=1.15, edge=False, fit=0.56)
        with K.at(rear(5.175, -0.60)), K.use(td=1.6):
            with K.at(move(0, 2.47, 0.003)):
                notice(K, ["Please stand behind the line", "Hold on when we move off"], 0.40, 0.13, "NoticeWhite", "InkBlack", 0.020, "THANK YOU", 0.024)
        K.lathe("BellBlack", (4.70, 0.0, 2.665), (0, 0, -1), [(0.062, 0.0), (0.062, 0.018), (0.050, 0.024), (0.046, 0.024), (0.042, 0.048), (0.026, 0.066), (0.0, 0.072)], 24)


def rails(K):
    with K.use(FIT, 1.3):
        for s in (-1, 1):
            K.tube("RailYellow", [(-5.10, s * 0.38, 2.62), (-5.02, s * 0.38, 2.33), (3.85, s * 0.38, 2.33), (3.93, s * 0.38, 2.62)], 0.0165, 14, bend=0.08)
            for x in (-3.4, -1.7, 0.0, 1.7):
                K.tube("RailYellow", [(x, s * 0.38, 2.33), (x, s * 0.38, 2.665)], 0.0125, 10)
            for x in (-0.75, -0.20, 0.62, 1.05, 1.48, 2.10, 2.75, 3.30):                # straps to hold on to
                lean = 0.10 * math.sin(3.0 * x + s)
                K.box("BellBlack", (x - 0.018, s * 0.38 - 0.022, 2.305), (x + 0.018, s * 0.38 + 0.022, 2.356), 0.006)
                loop = [(x - 0.055, 0.0), (x - 0.062, -0.10), (x - 0.050, -0.155), (x + 0.050, -0.155), (x + 0.062, -0.10), (x + 0.055, 0.0)]
                K.tube("StrapGrey", [(x + 0.30 * 0.04, s * 0.38, 2.310)] + [(px + 0.42 * -(pz - 0.08), s * 0.38 + lean * -pz * 0.5, 2.265 + pz) for px, pz in loop] + [(x + 0.30 * 0.04, s * 0.38, 2.310)], 0.0085, 8, bend=0.02)
        poles = [(-1.22, -0.385, ZS, 1.62), (-1.22, 0.385, ZS, 0.0), (-3.07, 0.385, ZR, 1.86), (-3.84, -0.385, ZR, 1.86), (-4.62, 0.385, ZR, 0.0),
                 (0.00, -0.385, ZF, 1.42), (0.78, 0.385, ZF, 1.42), (1.55, -0.385, ZF, 0.0), (2.36, 0.62, ZF, 1.42), (2.36, -0.52, ZF, 1.42), (3.90, 0.60, ZF, 1.30)]
        for x, y, z, bell in poles:
            top = 2.33 if abs(abs(y) - 0.385) < 0.01 else 2.665
            K.tube("RailYellow", [(x, y, z), (x, y, top)], 0.0165, 14)
            K.lathe("BellBlack", (x, y, z), Z, [(0.045, 0.0), (0.045, 0.008), (0.026, 0.018), (0.0175, 0.022)], 18)
            if bell:
                with K.use(td=2.2), K.at(rear(x, y, bell)):
                    K.box("BellBlack", (-0.027, -0.050, -0.022), (0.027, 0.050, 0.030), 0.009)
                    K.lathe("BellRed", (0, -0.010, 0.029), Z, [(0.019, 0.0), (0.019, 0.005), (0.016, 0.008), (0.0, 0.0085)], 24)
                    with K.at(move(0, -0.010, 0.0376)):
                        K.text("InkWhite", "STOP", 0.0085, z=0.0004, font="Carlito-Bold.ttf", edge=False, res=2)
                    for i in range(3):
                        K.box("InkWhite", (-0.012, 0.022 + i * 0.006, 0.0296), (0.012, 0.024 + i * 0.006, 0.0308), 0.0)


def bench(K):
    """The seat across the back, five wide, on the engine's box."""
    with K.use(IN, 1.0):
        K.box("LinerGrey", (-5.60, -1.215, ZR), (-4.98, 1.215, 1.06), 0.020)
        K.box("LinerGrey", (-5.62, -1.215, 1.06), (-5.50, 1.215, 1.43), 0.010)
    with K.use(SEAT, 0.62):
        for i in range(5):
            y = -0.94 + 0.47 * i
            cushion(K, Matrix.Translation((-5.24, y, 1.055)), 0.225, 0.24, 0.29)


def cushion(K, M, hw, hd, back):
    """One place: a cushion and a back, moquette with a piped edge; the origin is under the middle of the cushion."""
    with K.at(M):
        n = 7
        prof = [(-hd, 0.018), (-hd, 0.082), (-hd + 0.035, 0.112), (0.0, 0.098), (hd - 0.050, 0.112), (hd - 0.008, 0.090), (hd, 0.045), (hd - 0.02, 0.006)]
        rings = []
        for k in range(n + 1):
            y = -hw + 2 * hw * k / n
            e = max(0.0, abs(y) / hw - 0.80) / 0.20
            rings.append([Vector((p[0] * (1.0 - 0.035 * e * e), y, p[1] - 0.016 * e * e - 0.010 * math.cos(PI * y / hw / 2) * (p[1] > 0.09))) for p in prof])
        K.loft("Moquette", rings, True, (True, True), flip=True)
        tilt = math.radians(9.0)
        bp = [(0.0, 0.05), (-0.012, back * 0.5), (0.0, back - 0.05), (-0.022, back), (-0.052, back), (-0.066, back - 0.03), (-0.066, 0.05)]
        rings = []
        for k in range(n + 1):
            y = -hw + 2 * hw * k / n
            e = max(0.0, abs(y) / hw - 0.80) / 0.20
            row = []
            for px, pz in bp:
                qx = px + 0.014 * math.sin(PI * min(1.0, pz / back)) * math.cos(PI * y / hw / 2) - 0.012 * e * e
                qz = pz - 0.018 * e * e * (pz > back * 0.7)
                row.append(Vector((-hd + 0.075 + qx * math.cos(tilt) - qz * math.sin(tilt), y, 0.07 + qz * math.cos(tilt) + qx * math.sin(tilt))))
            rings.append(row)
        K.loft("Moquette", rings, True, (True, True), flip=False)
        for sy in (-1, 1):
            K.tube("Piping", [(-hd + 0.02, sy * (hw - 0.004), 0.103), (0.0, sy * (hw - 0.004), 0.090), (hd - 0.05, sy * (hw - 0.004), 0.103), (hd - 0.004, sy * (hw - 0.004), 0.070)], 0.0042, 6, bend=0.03)


def seat(K):
    """A double seat as British buses have had them since the nineties."""
    with K.use(SEAT, 1.0):
        for y in (-0.222, 0.222):
            cushion(K, Matrix.Translation((0.02, y, 0.395)), 0.208, 0.215, 0.60)
        tilt = math.radians(9.0)
        # the shell behind it, moulded, with the grab rail over both backs
        with K.at(Matrix.Translation((-0.20, 0.0, 0.470)) @ turn(-9.0, 'Y')):
            K.box("SeatShell", (-0.100, -0.442, -0.10), (-0.052, 0.442, 0.600), 0.020)
            K.box("SeatShell", (-0.113, -0.300, 0.10), (-0.098, 0.300, 0.470), 0.007)
            K.box("SeatShell", (-0.090, -0.446, -0.06), (0.010, -0.426, 0.560), 0.008)
            K.box("SeatShell", (-0.090, 0.426, -0.06), (0.010, 0.446, 0.560), 0.008)
            K.tube("RailYellow", [(-0.072, -0.425, 0.575), (-0.072, -0.425, 0.672), (-0.072, 0.425, 0.672), (-0.072, 0.425, 0.575)], 0.0145, 12, bend=0.045)
            with K.at(frame((-0.1135, 0.0, 0.30), (0, -1, 0), Z, (-1, 0, 0))), K.use(td=1.6):
                notice(K, ["Feet off the seats, please"], 0.20, 0.05, "NoticeWhite", "InkBlack", 0.013)
        K.box("SeatShell", (-0.215, -0.435, 0.360), (0.235, 0.435, 0.402), 0.014)
        for y in (-0.30, 0.30):                                                      # the frame: two rails, a leg at the aisle, a bracket at the wall
            K.box("SeatFrame", (-0.20, y - 0.018, 0.325), (0.20, y + 0.018, 0.362), 0.004)
        K.tube("SeatFrame", [(-0.17, -0.10, 0.33), (-0.12, -0.10, 0.02), (0.14, -0.10, 0.02), (0.17, -0.10, 0.33)], 0.018, 10, bend=0.04)
        K.tube("SeatFrame", [(-0.17, 0.18, 0.33), (-0.12, 0.18, 0.02), (0.14, 0.18, 0.02), (0.17, 0.18, 0.33)], 0.018, 10, bend=0.04)
        for y in (-0.10, 0.18):
            K.box("SeatFrame", (-0.17, y - 0.032, 0.0), (0.19, y + 0.032, 0.012), 0.003)
            for x in (-0.14, 0.16):
                K.bolt("JointAlu", (x, y, 0.012), (0, 0, 1), 0.010, 0.007)


def driver_seat(K):
    """Sprung, high-backed, on a rail; the origin on the cab's floor under it."""
    with K.use(SEAT, 0.9):
        cushion(K, Matrix.Translation((0.02, 0.0, 0.40)), 0.245, 0.25, 0.66)
        with K.at(Matrix.Translation((-0.235, 0.0, 0.470)) @ turn(-9.0, 'Y')):
            K.box("SeatShell", (-0.095, -0.245, -0.08), (-0.050, 0.245, 0.660), 0.025)
            K.box("Moquette", (-0.080, -0.130, 0.685), (-0.005, 0.130, 0.860), 0.030)
            for y in (-0.06, 0.06):
                K.tube("JointAlu", [(-0.055, y, 0.60), (-0.050, y, 0.72)], 0.007, 8)
        K.box("SeatShell", (-0.24, -0.25, 0.360), (0.25, 0.25, 0.405), 0.016)
        rings = [[Vector((sx * (0.17 + d), sy * (0.17 + d), z)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for z, d in ((0.075, 0.0), (0.115, 0.022), (0.155, 0.0), (0.195, 0.022), (0.235, 0.0), (0.275, 0.022), (0.315, 0.0), (0.36, 0.01))]
        K.loft("DoorRubber", rings, True, (False, False))
        K.box("SeatFrame", (-0.24, -0.20, 0.040), (0.24, 0.20, 0.078), 0.006)
        for y in (-0.17, 0.17):
            K.box("JointAlu", (-0.38, y - 0.020, 0.0), (0.30, y + 0.020, 0.040), 0.004)
        K.tube("SeatFrame", [(0.22, -0.12, 0.10), (0.30, -0.12, 0.10), (0.30, 0.12, 0.10), (0.22, 0.12, 0.10)], 0.007, 8, bend=0.02)      # the bar that lets it slide
        K.tube("SeatShell", [(-0.26, 0.27, 0.66), (0.02, 0.275, 0.66)], 0.026, 10)                                                     # an arm rest


def door(K):
    with K.use(FIT, 1.0):
        for k, (a, b) in enumerate(leaves()):
            w = (b - a) / 2
            with K.at(frame(((a + b) / 2, 1.232, 0.0), (-1, 0, 0), Z, Y)):
                K.plate("BusGrey", rrect(-w, 0.375, w, 2.225, 0.02), [rrect(-w + 0.055, 0.525, w - 0.055, 2.135, 0.05)], t=0.034, b=0.003, back=True)
                K.box("DoorRubber", (-w - 0.006, 0.38, -0.030), (-w + 0.008, 2.22, 0.004), 0.003)
                K.box("DoorRubber", (w - 0.008, 0.38, -0.030), (w + 0.006, 2.22, 0.004), 0.003)
            x = b - 0.035 if k == 0 else a + 0.035
            K.tube("RailYellow", [(x, 1.198, 0.80), (x, 1.140, 0.86), (x, 1.140, 1.66), (x, 1.198, 1.72)], 0.0135, 12, bend=0.05)
        K.box("LinerGrey", (DOOR[0] - 0.02, 1.02, 2.27), (DOOR[1] + 0.02, 1.20, 2.44), 0.014)                                          # the gear over it
        with K.at(frame(((DOOR[0] + DOOR[1]) / 2, 1.02, 2.355), (1, 0, 0), Z, (0, -1, 0))), K.use(td=1.8):
            notice(K, ["Lift the flap, turn the tap, push"], 0.44, 0.115, "NoticeGreen", "InkWhite", 0.020, "EMERGENCY DOOR CONTROL", 0.027)
        K.box("NosingYellow", (DOOR[0] + 0.02, 1.085, ZF - 0.001), (DOOR[1] - 0.02, 1.135, ZF + 0.003), 0.001)
        for x in (DOOR[0] - 0.045, DOOR[1] + 0.05):                                                                                  # posts beside it
            K.box("LinerCream", (x - 0.05, 1.125, ZF), (x + 0.05, 1.215, 2.31), 0.012)


def cab(K):
    fx, fy, fz = DRIVER
    with K.use(IN, 0.9):
        K.box("FloorVinyl", (4.02, -1.215, ZF), (5.50, -0.215, fz), 0.004)
        with K.at(frame((4.02, -0.715, 0.0), Y, Z, X)):                                                                              # the wall behind him: seen from both sides
            K.plate("CabGrey", rrect(-0.50, ZF, 0.50, 2.62, 0.0), [rrect(-0.33, 1.45, 0.33, 2.10, 0.05)], t=0.030, b=0.003, back=True)
    with K.use(FIT, 1.0):
        # the half door, its tray, the ticket machine that faces whoever gets on
        K.box("CabGrey", (4.05, -0.245, fz), (4.78, -0.205, 1.250), 0.010)
        K.tube("RailYellow", [(4.07, -0.225, 1.262), (4.76, -0.225, 1.262)], 0.014, 12)
        for x in (4.085, 4.755):
            K.box("BellBlack", (x - 0.014, -0.238, 1.25), (x + 0.014, -0.212, 2.06), 0.004)
        K.box("BellBlack", (4.07, -0.238, 2.035), (4.77, -0.212, 2.065), 0.004)
        K.box("CabGrey", (4.78, -0.34, fz), (5.20, -0.16, 1.150), 0.020)
        with K.at(Matrix.Translation((4.99, -0.20, 1.150)) @ turn(18, 'X')), K.use(td=1.8):
            K.box("BellBlack", (-0.110, -0.075, 0.0), (0.110, 0.080, 0.215), 0.016)
            with K.at(frame((0.0, 0.0805, 0.135), (-1, 0, 0), Z, Y)):
                K.box("GaugeFace", (-0.080, -0.030, 0.0), (0.080, 0.055, 0.0012), 0.0)
                K.box("NoticeBlue", (-0.060, -0.110, 0.0), (0.060, -0.045, 0.006), 0.003)
                for i in range(3):
                    K.tube("InkWhite", [(0.012 * (i + 1) * math.cos(a) - 0.012, -0.078 + 0.012 * (i + 1) * math.sin(a), 0.0065) for a in (-0.7, -0.35, 0.0, 0.35, 0.7)], 0.0013, 5)
        # the dash: a long cowl under the screen, his binnacle in front of him
        prof = [(5.02, 0.98), (5.08, 1.04), (5.30, 1.075), (5.64, 1.055), (5.70, 0.98), (5.70, 0.55), (5.30, 0.52), (5.14, 0.70)]
        for y0, y1, dz in ((-1.17, -0.30, 0.0), (-0.30, 1.05, -0.30)):
            K.loft("DashBlack", [[Vector((x + (0.10 if dz else 0.0), y, z + dz)) for x, z in prof] for y in (y0, (y0 + y1) / 2, y1)], True, (True, True), flip=True)
        K.box("DashBlack", (5.18, -0.30, 0.30), (5.60, 1.05, 0.52), 0.02)
        with K.at(Matrix.Translation((5.035, fy, 1.075)) @ turn(34, 'Y')):
            K.box("DashBlack", (-0.030, -0.265, -0.085), (0.085, 0.265, 0.110), 0.030)
            with K.at(frame((-0.0305, 0.0, 0.010), (0, -1, 0), Z, (-1, 0, 0))), K.use(td=2.2):
                for u, r, top in ((-0.120, 0.062, 5), (0.045, 0.062, 7), (0.150, 0.030, 3), (0.215, 0.030, 3)):
                    K.lathe("GaugeFace", (u, 0.012, 0.0), Z, [(r, 0.0), (r, 0.0030), (r - 0.004, 0.0034), (r - 0.006, 0.0010), (0.0, 0.0010)], 32)
                    for i in range(top + 4):
                        a = math.radians(225 - 270 * i / (top + 3))
                        c = Vector((u + (r - 0.013) * math.cos(a), 0.012 + (r - 0.013) * math.sin(a), 0.0014))
                        with K.at(Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'Z')):
                            K.box("InkWhite", (-0.005, -0.0009, 0.0), (0.005, 0.0009, 0.0006), 0.0)
                    a = math.radians(225 - 270 * 0.02)
                    K.tube("InkRed", [(u, 0.012, 0.0024), (u + (r - 0.012) * math.cos(a), 0.012 + (r - 0.012) * math.sin(a), 0.0024)], 0.0012, 5)
                for i in range(8):                                                   # tell-tales, two still burn
                    K.box("InkRed" if i in (1, 5) else "BellBlack", (-0.205 + i * 0.055, -0.072, 0.0), (-0.180 + i * 0.055, -0.058, 0.0020), 0.0005)
        for i in range(12):                                                          # switches, to his right
            y, x = -1.12 + 0.052 * (i % 6), 5.075 + 0.055 * (i // 6)
            with K.use(td=2.0):
                K.box("BellBlack", (x - 0.021, y - 0.021, 1.036 + 0.010 * (i // 6)), (x + 0.021, y + 0.021, 1.064 + 0.010 * (i // 6)), 0.005)
        # the wheel, its column, the stalks
        hub = Vector((4.905, fy, 1.285))
        W = Matrix.Translation(hub) @ turn(-32, 'Y')
        with K.at(W), K.use(td=1.6):
            K.tube("BellBlack", [(0.232 * math.cos(TAU * i / 40), 0.232 * math.sin(TAU * i / 40), 0.0) for i in range(40)], 0.0155, 12, closed=True)
            K.lathe("DashBlack", (0, 0, -0.050), Z, [(0.0, 0.0), (0.070, 0.0), (0.078, 0.020), (0.070, 0.044), (0.045, 0.052), (0.0, 0.053)], 28)
            for d in (90, 210, 330):
                a = math.radians(d)
                c, s_ = math.cos(a), math.sin(a)
                K.sweep("DashBlack", [(0.050 * c, 0.050 * s_, -0.022), (0.150 * c, 0.150 * s_, -0.014), (0.226 * c, 0.226 * s_, -0.002)], [(0.018, -0.006), (0.018, 0.006), (-0.018, 0.006), (-0.018, -0.006)], up=(0, 0, 1))
            K.tube("DashBlack", [(0, 0, -0.045), (0, 0, -0.42)], 0.042, 14)
            for y in (-1, 1):
                K.tube("BellBlack", [(0.0, y * 0.04, -0.10), (0.02, y * 0.17, -0.085)], 0.008, 8)
        for y, x in ((-0.60, 5.20), (-0.83, 5.20)):                                  # pedals
            with K.at(Matrix.Translation((x, y, fz + 0.09)) @ turn(-50, 'Y')):
                K.box("BellBlack", (-0.085, -0.040, -0.008), (0.085, 0.040, 0.008), 0.005)
        K.box("CabGrey", (4.20, -1.20, fz), (4.86, -1.03, 0.98), 0.020)              # the hand brake's console
        K.lathe("BellBlack", (4.70, -1.115, 0.98), Z, [(0.030, 0.0), (0.024, 0.020), (0.014, 0.030), (0.014, 0.085), (0.022, 0.095), (0.022, 0.120), (0.0, 0.126)], 18)
        # the inside mirror, a blind half down, his jacket's hook, what every cab has stuck to it
        with K.at(Matrix.Translation((5.05, -0.30, 2.20)) @ turn(12, 'Z')):
            K.box("BellBlack", (-0.014, -0.17, -0.075), (0.014, 0.17, 0.075), 0.012)
            K.box("MirrorGlass", (-0.0155, -0.155, -0.062), (-0.0138, 0.155, 0.062), 0.0)
            K.tube("BellBlack", [(0.01, 0.0, 0.07), (0.06, 0.0, 0.20)], 0.008, 8)
        K.box("BellBlack", (5.20, -1.10, 2.16), (5.225, -0.36, 2.245), 0.008)
        with K.at(rear(4.018, -0.72, 1.28)), K.use(td=1.6):
            notice(K, ["Please don't talk to the driver", "while the bus is moving"], 0.34, 0.12, "NoticeWhite", "InkBlack", 0.021)
        with K.at(rear(4.018, -0.72, 0.98)), K.use(td=1.6):
            notice(K, ["31 seats   18 standing", "Bus 1417"], 0.26, 0.09, "NoticeWhite", "InkBlack", 0.020)
        with K.at(Matrix.Translation((3.93, -0.44, 0.62))):                          # the fire extinguisher
            K.lathe("ExtRed", (0, 0, 0), Z, [(0.0, 0.0), (0.066, 0.004), (0.072, 0.016), (0.072, 0.335), (0.060, 0.375), (0.028, 0.400), (0.020, 0.415), (0.0, 0.415)], 28)
            K.box("BellBlack", (-0.018, -0.030, 0.412), (0.018, 0.060, 0.450), 0.006)
            K.tube("BellBlack", [(0.0, 0.05, 0.43), (0.0, 0.092, 0.40), (0.0, 0.090, 0.12)], 0.009, 8, bend=0.03)
            for z in (0.09, 0.28):
                K.lathe("BellBlack", (0, 0, z), Z, [(0.0735, 0.0), (0.0745, 0.002), (0.0745, 0.018), (0.0735, 0.020)], 28)
            with K.at(front(0.0722, 0.0, 0.20)), K.use(td=1.8):
                notice(K, ["Foam  2 litres"], 0.060, 0.075, "NoticeWhite", "InkBlack", 0.0085, "FIRE", 0.016, "InkRed")


BUILD = {"SM_Bus41_Shell": shell, "SM_Bus41_Inside": inside, "SM_Bus41_Glass": glass, "SM_Bus41_Seat": seat, "SM_Bus41_DriverSeat": driver_seat}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {SKIN: 4096, UNDER: 2048, IN: 4096, FIT: 4096, SEAT: 2048}
OFFSET = {"SM_Bus41_Shell": (0.0, 0.0, 0.0), "SM_Bus41_Inside": (0.0, 0.0, 0.0), "SM_Bus41_Glass": (0.0, 0.0, 0.0), "SM_Bus41_Seat": (0.0, -6.0, 0.0), "SM_Bus41_DriverSeat": (1.5, -6.0, 0.0)}
DROP = ("Undercoat", "FloorRust")
TOGETHER = False
VIEWS = {"out": ((9.0, 7.5, 3.2), (0.3, 0.2, 1.4), 32), "outR": ((-9.5, -7.0, 2.6), (-0.5, 0.0, 1.4), 32), "aisle": ((-4.55, 0.0, 2.10), (2.0, 0.02, 1.35), 20), "aisle2": ((3.6, 0.10, 1.75), (-3.0, -0.05, 1.45), 20),
         "nose": ((3.95, 0.35, 1.70), (5.6, -0.25, 1.05), 18), "cab": ((4.10, -0.05, 1.72), (5.3, -0.62, 1.10), 20), "door": ((3.2, -0.55, 1.65), (4.75, 1.0, 1.35), 20), "seat": ((1.5, -4.7, 1.35), (0.05, -6.0, 0.62), 40), "dash": ((4.62, -0.72, 1.62), (5.3, -0.74, 1.05), 20)}


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Skin()
        fn(K)
        out.append((n, K))
        counts[n] = sum(len(f) - 2 for f in K.f)
    return out, counts


def arrange(obs):
    for o in obs:
        n = max((m for m in MESHES if o.name.startswith(m)), key=len, default=None)
        if n:
            o.location = OFFSET[n]


def sockets():
    return {}


def hulls(name):
    """Boxes to walk and bump against. The seats keep a little back from the aisle and the poles count for nothing, so somebody with a rack of gear
    gets through; the windows are shut for feet, also the two that have lost their glass, and the back window is shut above and below."""
    H, W = D.HT, D.WD / 2
    if name == "SM_Bus41_Shell":
        out = [((-5.60, -1.20, 2.64), (5.55, 1.20, H - 0.04)), ((5.52, -1.20, 0.30), (5.78, 1.20, 2.70)),
               ((-5.80, -1.20, 0.30), (-5.62, 1.20, 1.40)), ((-5.76, -1.20, 2.24), (-5.60, 1.20, 2.70)), ((-5.2, -1.10, 0.14), (-3.6, 1.10, 0.40))]
        for s in (-1, 1):
            a, b = sorted((s * 1.215, s * W))
            out += [((-5.70, a, 0.30), (5.60, b, 2.72))]
            a, b = sorted((s * 0.98, s * 1.22))
            out += [((-5.78, a, 1.38), (-5.60, b, 2.26))]
        return out
    if name == "SM_Bus41_Inside":
        out = [((XS0, -1.215, ZF - 0.12), (5.54, 1.215, ZF)), ((XS1, -1.215, ZF - 0.12), (XS0, 1.215, ZS)), ((-5.62, -1.215, ZF - 0.12), (XS1, 1.215, ZR)),
               ((-5.62, -1.215, ZR), (-4.99, 1.215, 1.17)), ((-5.62, -1.215, 1.17), (-5.44, 1.215, 1.43)),
               ((4.00, -1.215, ZF), (4.06, -0.215, 2.62)), ((4.05, -0.250, ZF), (4.78, -0.200, 2.06)), ((4.78, -0.34, ZF), (5.20, -0.16, 1.38)),
               ((5.03, -1.20, 0.52), (5.56, -0.30, 1.08)), ((5.14, -0.30, ZF - 0.05), (5.56, 1.20, 0.77)),
               ((0.92, 0.76, ZF), (1.00, 1.18, 1.62)), ((1.20, 1.07, ZF), (2.12, 1.20, 1.20))]
        for x0, x1, z in ((2.42, 3.80, ZF), (-3.55, -2.25, ZR)):
            out += [((x0, -1.215, z), (x1, -0.74, 1.10)), ((x0, 0.74, z), (x1, 1.215, 1.10))]
        return out
    if name == "SM_Bus41_Seat":
        return [((-0.24, -0.33, 0.02), (0.24, 0.33, 0.46)), ((-0.34, -0.33, 0.40), (-0.20, 0.33, 1.02))]
    if name == "SM_Bus41_DriverSeat":
        return [((-0.24, -0.24, 0.0), (0.24, 0.24, 0.48)), ((-0.36, -0.24, 0.40), (-0.22, 0.24, 1.05))]
    return []


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "missing": sorted({f for _, K in ks for f in K.fm if f not in SURF and not f.startswith("M_Fire_")})}))
