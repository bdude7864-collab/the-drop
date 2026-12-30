# ==========================================================================
#  THE DROP  -  what is behind two open shutters of the British fire engine, mission 1.2 "The Edge" (Blender 5.3)
#    SM_Rescue_PumpBay   the pump at the engine's back: instrument panel in bar, hand wheels, the suction eye with its blank, the
#                        collecting head (one supply hose goes in), four deliveries (one feeds the covering jet)
#    SM_Rescue_Locker    the first locker on the nearside, by the command table: rolled hose, two rope bags where five hung, slings and
#                        karabiners on their hooks, helmets, a flood lamp's empty clip
#  Both are built in the engine's own frame (blender/td_fire_engine_gb.py: metres, nose +X, left +Y, origin on the ground under its
#  middle), which leaves the two openings for them: place them with the engine's transform.
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- bay        bakes and exports them (texture set Bay)
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
import td_fire_kit as Q  # noqa: E402
import td_fire_site as SITE  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, front, move, rear, rrect, side, turn  # noqa: E402

SET = "Bay"
SURF = dict(SITE.SURF)
SURF.update({
    "CastRed": ((0.33, 0.012, 0.010), 0.42, 0.0, "blackworn", 0.55, 0.30, 0.8),
    "BayAlu": ((0.50, 0.51, 0.52), 0.44, 1.0, "metal", 0.55, 0.30, 0.3),
    "WheelRed": ((0.42, 0.016, 0.012), 0.36, 0.0, "blackworn", 0.35, 0.25, 0.9),
    "WheelBlue": ((0.015, 0.060, 0.33), 0.36, 0.0, "blackworn", 0.35, 0.25, 0.9),
})
# the two openings, shared with td_fire_engine_gb.py
BAY = dict(x0=-3.98, x1=-3.46, hw=0.50, z0=0.84, z1=2.20)
LOCK = dict(x0=0.12, x1=1.02, y0=0.60, y1=1.225, z0=0.62, z1=2.24)
INLET = (-3.80, 0.235, 1.020)
OUTLET = (-3.80, -0.330, 1.020)


def gauge(K, r, labels, unit, needle, big=True):
    """A dial in the current frame: bezel, ticks, its figures from lower left round to lower right, the needle at a share of the way."""
    K.lathe("Chrome", (0, 0, 0), Z, [(r + 0.009, 0), (r + 0.009, 0.010), (r + 0.004, 0.016), (r, 0.014), (r - 0.002, 0.004)], 40 if big else 28)
    K.lathe("DialWhite", (0, 0, 0), Z, [(r - 0.001, 0.0045), (0, 0.0045)], 40 if big else 28)
    n = 40 if big else 20
    for i in range(n + 1):
        a = math.radians(225 - 270 * i / n)
        long = i % (5 if big else 4) == 0
        r0, r1, w = r * (0.74 if long else 0.81), r * 0.89, r * (0.020 if long else 0.010)
        d, q = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        K.add([d * r0 - q * w + Z * 0.0051, d * r1 - q * w + Z * 0.0051, d * r1 + q * w + Z * 0.0051, d * r0 + q * w + Z * 0.0051], [(0, 1, 2, 3)], "Ink")
    for i, t in enumerate(labels):
        a = math.radians(225 - 270 * i / (len(labels) - 1))
        with K.at(move(math.cos(a) * r * 0.58, math.sin(a) * r * 0.58, 0.0051)):
            K.text("Ink", t, r * (0.13 if big else 0.17), font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
    with K.at(move(0, -r * 0.42, 0.0051)):
        K.text("Ink", unit, r * 0.14, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
    with K.at(move(0, 0, 0.0070), turn(225 - 270 * needle)):
        K.add([(-r * 0.22, -r * 0.030, 0), (r * 0.80, -r * 0.007, 0), (r * 0.80, r * 0.007, 0), (-r * 0.22, r * 0.030, 0)], [(0, 1, 2, 3)], "NeedleRed")
    K.lathe("PlasticBlack", (0, 0, 0.005), Z, [(r * 0.09, 0), (r * 0.08, 0.004), (0, 0.005)], 10)


def wheel(K, x, y, z, mat, r=0.058, a0=0.3):
    """A valve's hand wheel on its spindle, facing out of the frame."""
    with K.at(move(x, y, z), turn(math.degrees(a0))):
        K.cyl("SteelBright", (0, 0, -z), (0, 0, 0.012), 0.0085, 10, 0.001)
        K.lathe("Brass", (0, 0, -z), Z, [(0.026, 0), (0.026, 0.012), (0.018, 0.016), (0.018, 0.030), (0.0085, 0.032)], 16)
        K.tube(mat, [(r * math.cos(TAU * i / 28), r * math.sin(TAU * i / 28), 0) for i in range(28)], 0.0088, 8, closed=True)
        for i in range(5):
            a = TAU * i / 5
            K.tube(mat, [(0.010 * math.cos(a), 0.010 * math.sin(a), 0.004), (r * math.cos(a), r * math.sin(a), 0)], 0.0055, 6)
        K.lathe(mat, (0, 0, -0.006), Z, [(0.017, 0), (0.017, 0.014), (0.012, 0.018), (0, 0.018)], 14)
        K.bolt("SteelBright", (0, 0, 0.012), Z, 0.0075, 0.007)


def spout(K, p, r, out, cap, col="CouplingAlu"):
    """A pump connection: the flange on the casing, the bent pipe, its instantaneous coupling, with the blank in it or open. p: the coupling's
    middle in the engine's frame; the pipe comes from out metres further in."""
    p = Vector(p)
    q = p + X * out
    K.lathe("CastRed", q, -X, [(r * 1.95, -0.012), (r * 1.95, 0.006), (r * 1.88, 0.010), (r * 1.35, 0.014)], 26)
    for i in range(6):
        a = TAU * i / 6 + 0.26
        K.bolt("SteelBright", q + Vector((-0.008, math.cos(a) * r * 1.62, math.sin(a) * r * 1.62)), -X, r * 0.17, r * 0.14)
    K.tube("CastRed", [q, q.lerp(p, 0.45), p + X * r * 1.9], r * 1.24, 20, bend=0.02)
    K.lathe(col, p + X * r * 2.1, -X, [(r * 1.10, 0.0), (r * 1.46, 0.002), (r * 1.52, r * 0.10), (r * 1.52, r * 1.20), (r * 1.44, r * 1.28), (r * 1.44, r * 1.90), (r * 1.52, r * 2.0), (r * 1.46, r * 2.12), (r * 1.12, r * 2.12)], 28)
    for s in (1, -1):
        c = p + X * r * 0.9 + Y * s * r * 1.46
        K.lathe(col, c, Y * s, [(r * 0.36, 0), (r * 0.36, r * 0.20), (r * 0.15, r * 0.28), (r * 0.15, r * 0.46), (r * 0.30, r * 0.48), (r * 0.30, r * 0.62), (0, r * 0.68)], 12)
    if cap:
        K.lathe("PlasticBlack" if cap == 1 else "Chrome", p, -X, [(r * 1.10, -r * 0.05), (r * 1.18, 0.0), (r * 1.20, r * 0.34), (r * 1.06, r * 0.46), (r * 0.30, r * 0.50), (r * 0.22, r * 0.72), (0, r * 0.74)], 26)
        a, b = p + X * (out - 0.02) + Vector((0, r * 1.3, r * 1.5)), p - X * r * 0.70
        n = 15
        pts = [a.lerp(b, i / n) - Z * (0.10 * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
        K.tube("Steel", pts, 0.0022, 5)


def rolled_up(K, x0, x1, y, z, axis, r=0.062):
    """A shutter that has gone up: the roll in its slot, the last slats hanging and the lift bar. axis X or Y."""
    a = Vector((x0, y, z)) if axis is X else Vector((y, x0, z))
    K.lathe("BayAlu", a, axis, [(0, 0), (r, 0.0), (r, x1 - x0), (0, x1 - x0)], 24, mod=lambda i, q, h: 0.0025 * (i % 3 == 0) if q > 0.01 else 0.0)


def pump_bay(K):
    """The pump behind the back shutter. Pressures are in bar."""
    b = BAY
    with K.use(SET, 0.55):
        x0, x1, hw, z0, z1 = b["x0"], b["x1"], b["hw"], b["z0"], b["z1"]
        t = 0.003
        # the bay's skin: floor, ceiling, cheeks and the back above and behind everything
        K.box("BayAlu", (x0 + 0.010, -hw + t, z0), (x1, hw - t, z0 + t), 0.0)
        K.box("BayAlu", (x0 + 0.010, -hw + t, z1 - t), (x1, hw - t, z1), 0.0)
        for s in (1, -1):
            K.box("BayAlu", (x0 + 0.010, s * hw, z0), (x1, s * (hw - t), z1), 0.0)
        K.box("Undercoat", (x1 - t, -hw + t, z0), (x1, hw - t, z1), 0.0)
        rolled_up(K, -hw + 0.012, hw - 0.012, x0 + 0.085, z1 - 0.072, Y)
        for i in range(3):                                                   # the last slats and the bar one pulls it down with
            K.box("BayAlu", (x0 + 0.014, -hw + 0.012, z1 - 0.070 - 0.040 * i), (x0 + 0.026, hw - 0.012, z1 - 0.034 - 0.040 * i), 0.003)
        K.box("BayAlu", (x0 + 0.010, -hw + 0.012, z1 - 0.178), (x0 + 0.034, hw - 0.012, z1 - 0.148), 0.005)
        K.tube("PlasticBlack", [(x0 + 0.012, -0.26, z1 - 0.165), (x0 - 0.030, -0.24, z1 - 0.170), (x0 - 0.030, 0.24, z1 - 0.170), (x0 + 0.012, 0.26, z1 - 0.165)], 0.0085, 8, bend=0.02)
        for s in (1, -1):                                                    # guide rails
            K.box("BayAlu", (x0 + 0.004, s * (hw - 0.030), z0), (x0 + 0.040, s * (hw - 0.002), z1), 0.003)
        K.box("BayAlu", (x0 + 0.060, -0.44, z1 - 0.150), (x0 + 0.115, 0.44, z1 - 0.136), 0.003)
        K.box("M_Fire_LensWork", (x0 + 0.066, -0.42, z1 - 0.158), (x0 + 0.109, 0.42, z1 - 0.150), 0.002)
    xp = -3.575                                                              # the panel's face
    with K.use(SET, 1.35), K.at(rear(xp)):
        K.plate("Stainless", rrect(-0.485, 1.270, 0.485, 2.045, 0.010, 3), [], t=0.030, b=0.002)
        with K.at(move(0, 0, 0.006)):
            K.plate("PanelBlack", rrect(-0.455, 1.590, 0.455, 2.020, 0.018, 4), t=0.006, b=0.0015)
            for x, y in ((-0.435, 1.61), (0.435, 1.61), (-0.435, 2.0), (0.435, 2.0), (0, 2.005), (0, 1.605)):
                K.bolt("SteelBright", (x, y, 0), Z, 0.0065, 0.004)
            for x, lab, unit, nd in ((-0.335, ("-1", "0", "2", "4", "6", "8", "10"), "BAR", 0.31), (-0.165, ("0", "2", "4", "6", "8", "10", "12", "14", "16"), "BAR", 0.42), (0.005, ("0", "10", "20", "30", "40", "50", "60"), "BAR", 0.02)):
                with K.at(move(x, 1.880, 0)):
                    gauge(K, 0.062, lab, unit, nd)
            for x, s in ((-0.335, "SUCTION"), (-0.165, "LOW PRESSURE"), (0.005, "HIGH PRESSURE")):
                V.tag(K, x, 1.785, 0.118, 0.022, "LblWhite", s)
            for i in range(4):
                x, y = 0.170 + 0.098 * (i % 3), 1.925 if i < 3 else 1.815
                if i < 3:
                    with K.at(move(x, y, 0)):
                        gauge(K, 0.034, ("0", "5", "10", "15"), "BAR", (0.46, 0.0, 0.0)[i], False)
                    V.tag(K, x, 1.872, 0.050, 0.018, ("LblRed", "LblBlue", "LblYellow")[i], str(i + 1))
            K.box("PlasticBlack", (0.130, 1.722, 0.0), (0.430, 1.842, 0.012), 0.006)                       # the display: tank, and the engine's speed
            K.sheet("Screen", rrect(0.142, 1.732, 0.418, 1.832, 0.004), 0.0124)
            for i in range(8):
                K.sheet("LblGreen" if i < 6 else "SocketBlue", rrect(0.152 + 0.0165 * i, 1.742, 0.152 + 0.0165 * i + 0.012, 1.742 + 0.020 + 0.006 * i, 0.001, 1), 0.0128)
            with K.at(move(0.350, 1.795, 0.0128)):
                K.text("LblGreen", "1450", 0.030, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
            with K.at(move(0.350, 1.754, 0.0128)):
                K.text("LblGreen", "RPM", 0.013, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
            for i in range(7):                                               # switches with their lights
                x = -0.395 + 0.066 * i
                K.lathe("Steel", (x, 1.675, 0), Z, [(0.0115, 0), (0.0115, 0.004), (0.0065, 0.007), (0.0050, 0.007)], 14)
                K.cyl("SteelBright", (x, 1.675, 0.006), (x, 1.675 + (0.012 if i in (0, 1, 4) else -0.012), 0.024), 0.0038, 8, 0.001)
                K.lathe("LblGreen" if i in (0, 1, 4) else "LblRed", (x, 1.715, 0), Z, [(0.0062, 0), (0.0055, 0.004), (0, 0.0055)], 10)
                V.tag(K, x, 1.637, 0.056, 0.017, "LblWhite", ("LIGHTS", "SCENE", "PRIMER", "FOAM", "PUMP", "HEATER", "BUZZER")[i])
            K.lathe("PlasticBlack", (0.215, 1.660, 0), Z, [(0.030, 0), (0.030, 0.012), (0.024, 0.016), (0.022, 0.034), (0, 0.035)], 26, mod=lambda i, r, h: -0.0022 * (i % 2) if h > 0.013 else 0.0)
            V.tag(K, 0.215, 1.612, 0.080, 0.017, "LblWhite", "THROTTLE")
            K.lathe("LblRed", (0.350, 1.665, 0), Z, [(0.030, 0), (0.030, 0.010), (0.022, 0.014), (0.022, 0.022), (0.031, 0.024), (0.029, 0.034), (0, 0.036)], 24)
            V.tag(K, 0.350, 1.612, 0.100, 0.017, "LblYellow", "ENGINE STOP")
        for x, m, s in ((-0.385, "WheelBlue", "TANK|TO PUMP"), (-0.215, "WheelRed", "HOSE REEL"), (0.115, "WheelRed", "DELIVERY 2"), (0.330, "WheelRed", "DELIVERY 1")):
            wheel(K, x, 1.435, 0.075, m, 0.060, x * 9)
            V.tag(K, x, 1.535, 0.105, 0.032 if "|" in s else 0.022, "LblWhite", s)
        with K.at(move(-0.050, 1.445, 0.0)):
            V.tag(K, 0.0, 0.0, 0.110, 0.140, "LblWhite", "DRAIN PUMP|AFTER USE|OCT TO APR|CLOSE ALL|DRAINS")
    with K.use(SET, 1.0):
        # the pump itself, under the panel
        xb = -3.545
        K.box("Undercoat", (xb + 0.02, -0.485, 0.845), (xb + 0.04, 0.485, 1.275), 0.0)
        K.lathe("CastRed", (xb + 0.02, 0.0, 1.005), -X, [(0.215, 0), (0.215, 0.030), (0.200, 0.045), (0.165, 0.052), (0.150, 0.085), (0.118, 0.105)], 40)
        for i in range(10):
            a = TAU * i / 10
            K.bolt("SteelBright", (xb - 0.010, math.cos(a) * 0.190, 1.005 + math.sin(a) * 0.190), -X, 0.0115, 0.010)
        K.box("CastRed", (xb - 0.030, -0.440, 0.945), (xb + 0.02, 0.440, 1.085), 0.018)                     # the delivery gallery
        K.lathe("CouplingAlu", (xb - 0.080, 0.0, 1.005), -X, [(0.098, 0), (0.112, 0.004), (0.112, 0.040), (0.100, 0.046), (0.100, 0.072)], 36)     # the suction eye and its blank
        K.lathe("Chrome", (xb - 0.150, 0.0, 1.005), -X, [(0.100, 0), (0.115, 0.003), (0.115, 0.034), (0.104, 0.042), (0.050, 0.050), (0, 0.052)], 36)
        for s in (1, -1):
            K.tube("Chrome", [(xb - 0.172, s * 0.108, 1.005), (xb - 0.180, s * 0.160, 1.005)], 0.0115, 9)
        spout(K, INLET, 0.0350, 0.215, 0)
        spout(K, (-3.80, 0.400, 1.020), 0.0350, 0.215, 1)
        spout(K, OUTLET, 0.0330, 0.215, 0)
        spout(K, (-3.80, -0.190, 1.020), 0.0330, 0.215, 1)
        for y, z in ((0.32, 0.900), (0.02, 0.885), (-0.26, 0.900)):                                      # drain cocks
            K.cyl("Brass", (xb + 0.01, y, z), (xb - 0.055, y, z), 0.0085, 10)
            K.box("Brass", (xb - 0.055, y - 0.022, z - 0.004), (xb - 0.047, y + 0.022, z + 0.004), 0.002)
        # hydrant key, a hose spanner and a rag on the floor
        K.tube("SteelWorn", [(-3.93, 0.45, 0.855), (-3.93, 0.12, 0.855)], 0.011, 8)
        K.box("BagRed", (-3.90, -0.13, 0.844), (-3.78, 0.02, 0.862), 0.008)


def hose_roll(K, M, mat, r=0.205, w=0.078, seed=0):
    """A length of hose rolled from both ends, standing: the spiral seen from the side, its couplings side by side at the rim."""
    rg = random.Random(seed)
    with K.at(M):
        prof = [(0.030, 0.0)]
        n = int((r - 0.035) / 0.0125)
        for i in range(n):
            a = 0.035 + 0.0125 * i
            d = 0.0022 * rg.uniform(0, 1.2)
            prof += [(a, d + 0.0035), (a + 0.0030, d), (a + 0.0090, d), (a + 0.0120, d + 0.0035)]
        prof += [(r - 0.004, 0.004), (r, 0.008), (r, w - 0.008), (r - 0.004, w - 0.004)]
        for i in reversed(range(n)):
            a = 0.035 + 0.0125 * i
            d = 0.0022 * rg.uniform(0, 1.2)
            prof += [(a + 0.0120, w - d - 0.0035), (a + 0.0090, w - d), (a + 0.0030, w - d), (a, w - d - 0.0035)]
        prof += [(0.030, w)]
        K.lathe(mat, (0, 0, 0), Z, prof, 40, mod=lambda i, q, h: 0.004 * math.sin(2 * TAU * i / 40 + seed) * q / r)
        for z, a in ((0.020, 62), (0.058, 74)):
            t = math.radians(a)
            c = Vector((math.cos(t) * (r + 0.004), math.sin(t) * (r + 0.004), z))
            K.lathe("CouplingAlu", c, (-math.sin(t), math.cos(t), 0), [(0.026, -0.030), (0.031, -0.028), (0.0325, 0.0), (0.0325, 0.030), (0.029, 0.034), (0.029, 0.052), (0.022, 0.054), (0.020, 0.030), (0, 0.030)], 18)


def locker(K):
    """The nearside locker by the command table, half empty."""
    b = LOCK
    x0, x1, y0, y1, z0, z1 = (b[k] for k in ("x0", "x1", "y0", "y1", "z0", "z1"))
    with K.use(SET, 0.50):
        t = 0.003
        K.box("Spatter", (x0 + t, y0, z0), (x1 - t, y0 + t, z1), 0.0)
        for x, s in ((x0, 1), (x1, -1)):
            K.box("Spatter", (x, y0, z0), (x + s * t, y1 - 0.010, z1), 0.0)
        K.box("BayAlu", (x0 + t, y0, z0), (x1 - t, y1 - 0.010, z0 + t), 0.0)
        K.box("BayAlu", (x0 + t, y0, z1 - t), (x1 - t, y1 - 0.010, z1), 0.0)
        rolled_up(K, x0 + 0.012, x1 - 0.012, y1 - 0.085, z1 - 0.072, X)
        for i in range(3):
            K.box("BayAlu", (x0 + 0.012, y1 - 0.026, z1 - 0.070 - 0.040 * i), (x1 - 0.012, y1 - 0.014, z1 - 0.034 - 0.040 * i), 0.003)
        K.box("BayAlu", (x0 + 0.012, y1 - 0.034, z1 - 0.178), (x1 - 0.012, y1 - 0.010, z1 - 0.148), 0.005)
        for x in (x0 + 0.002, x1 - 0.030):
            K.box("BayAlu", (x, y1 - 0.040, z0), (x + 0.028, y1 - 0.004, z1), 0.003)
        K.box("M_Fire_LensWork", (x0 + 0.05, y1 - 0.100, z1 - 0.158), (x1 - 0.05, y1 - 0.066, z1 - 0.150), 0.002)
        for z in (1.105, 1.655):                                            # shelves with a lip
            K.box("BayAlu", (x0 + t, y0 + t, z - 0.018), (x1 - t, y1 - 0.075, z), 0.002)
            K.box("BayAlu", (x0 + t, y1 - 0.080, z - 0.018), (x1 - t, y1 - 0.070, z + 0.040), 0.002)
    with K.use(SET, 0.95):
        # below: hose in rolls, standing in their rack, one gone
        for i in range(6):
            x = x0 + 0.075 + 0.145 * i
            K.box("BayAlu", (x - 0.062, y0 + 0.02, z0 + 0.003), (x - 0.058, y1 - 0.12, z0 + 0.20), 0.001)
            if i not in (2, 4):
                hose_roll(K, L.frame((x + 0.075, y0 + 0.300, z0 + 0.212), Y, Z, X) @ move(0, 0, -0.09), "HoseYellow" if i != 1 else "HoseRed", 0.205, 0.078, i)
        # middle: rope bags, their neighbours out on the grass; slings and karabiners on the rail behind
        for i, (x, m, r, a) in enumerate(((x1 - 0.15, "BagRed", "RopeWhite", "4"), (x1 - 0.43, "BagBlue", "RopeBlue", "5"))):
            V.rope_bag(K, move(x, y1 - 0.25, 1.108) @ turn(80 + 14 * i), m, 0.42, 0.115, r, a)
        K.cyl("Steel", (x0 + 0.03, y0 + 0.035, 1.560), (x1 - 0.03, y0 + 0.035, 1.560), 0.007, 8)
        for i in range(9):
            x = x0 + 0.07 + 0.052 * i
            if i in (3, 6):
                continue
            if i < 5:
                for q in range(2):
                    SITE.krab(K, L.frame((x + 0.010 * q, y0 + 0.052 + 0.012 * q, 1.508), Y, Z, X) @ turn(5 * (q - 0.5)), ("AluRed", "AluBlue", "Alu")[(i + q) % 3])
            else:
                for q in range(3):
                    K.sweep(("WebRed", "WebYellow", "WebOrange", "WebGrey")[i - 5], [(x - 0.014, y0 + 0.040 + 0.006 * q, 1.562), (x - 0.020, y0 + 0.046 + 0.006 * q, 1.36), (x - 0.004, y0 + 0.048 + 0.006 * q, 1.29 - 0.012 * q), (x + 0.014, y0 + 0.046 + 0.006 * q, 1.36), (x + 0.010, y0 + 0.040 + 0.006 * q, 1.562)],
                            [(-0.0115, -0.0011), (0.0115, -0.0011), (0.0115, 0.0011), (-0.0115, 0.0011)], up=(0, 1, 0))
        K.box("PlasticBlack", (x0 + 0.05, y1 - 0.36, 1.108), (x0 + 0.33, y1 - 0.12, 1.240), 0.014)                                    # a case, its lid's label
        K.box("BayAlu", (x0 + 0.13, y1 - 0.122, 1.190), (x0 + 0.25, y1 - 0.108, 1.212), 0.004)
        with K.at(side(1, y1 - 0.1195, -(-x0 - 0.19), 1.160)):
            K.plate("LblWhite", rrect(-0.075, -0.018, 0.075, 0.018, 0.003), t=0.0015, b=0.0004, lift=0.0008)
            with K.at(move(0, 0, 0.0010)):
                K.text("Ink", "HARNESS  2 3 4", 0.014, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
        # above: two helmets, gloves, a folded sheet
        V.helmet(K, move(x1 - 0.19, y1 - 0.27, 1.655 + 0.046) @ turn(82), "HelmetYellow", "3", 40)
        V.helmet(K, move(x1 - 0.50, y1 - 0.31, 1.655 + 0.046) @ turn(104), "HelmetYellow", "6", 40)
        for i in range(5):
            K.box("SheetBlue" if i % 2 == 0 else "SheetGreen", (x0 + 0.04 + 0.004 * (i % 2), y0 + 0.10, 1.657 + 0.026 * i), (x0 + 0.30 - 0.006 * (i % 3), y1 - 0.13, 1.681 + 0.026 * i), 0.010)
        with K.at(side(1, y0 + 0.0045, 0.57, 2.00)):
            K.plate("LblWhite", rrect(-0.14, -0.035, 0.14, 0.035, 0.004), t=0.002, b=0.0005, lift=0.002)
            with K.at(move(0, 0, 0.0022)):
                K.text("Ink", "N1   ROPE RESCUE", 0.026, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)


BUILD = {"SM_Rescue_PumpBay": pump_bay, "SM_Rescue_Locker": locker}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {SET: 4096}
OFFSET = {n: (0.0, 6.0 * i, 0.0) for i, n in enumerate(BUILD)}
DROP = ()
TOGETHER = True
_o = Vector(OFFSET["SM_Rescue_Locker"])
VIEWS = {"Bay": ((-5.75, -0.55, 1.75), (-3.6, 0.0, 1.45), 32), "BayPanel": ((-4.55, -0.10, 1.80), (-3.57, 0.02, 1.70), 32), "BayLow": ((-4.75, 0.50, 1.35), (-3.6, 0.02, 1.05), 34),
         "Locker": (tuple(_o + Vector((0.95, 3.35, 1.70))), tuple(_o + Vector((0.57, 1.0, 1.42))), 34), "LockerLow": (tuple(_o + Vector((0.20, 2.35, 1.35))), tuple(_o + Vector((0.57, 1.0, 1.05))), 34)}


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        K.fs = [SET for q in K.fs]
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
    return []


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm})}))
