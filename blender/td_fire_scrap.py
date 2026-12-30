# ==========================================================================
#  THE DROP  -  what the last looter on Dalton Street is working on, built like the camps' kit and aged and baked with it (Blender 5.3)
#    SM_L2_CutCopper     his heap: copper pipe in three sizes, sawn to length, some with paint, clips or lagging still on it, elbows, tees and valves
#                        about 1.3 x 0.7 m, origin at the middle of its foot
#    SM_L2_StripCable    cable he has stripped: grey and white sheathing slit open and thrown aside, the bright wire of it in hanks, 0.9 x 0.8 m
#    SM_L2_GutBoiler     the wall boiler it came from, on its back, its cover off, its pipes sawn through, 0.44 x 0.34 x 0.74 m
#    SM_L2_KneelBoard    a sheet of site hoarding, laid flat on bricks to work on: 2.44 x 1.22 m, its top 0.20 m over the origin, bricks down to 0.29 m below it
#    SM_L2_ScrapBag      a rubble sack half full of pipe ends and fittings
#    SM_L2_Filings       bright copper dust, splinters, rings and short ends, for the place where he saws
#    SM_L2_LampPack      the battery of the dead lamp, pulled out, and its lead
#    SM_L2_PipeWrench    a pipe wrench
#      blender -b --factory-startup -P blender/td_fire_bake.py -- scrap        bakes and exports them (set ScrapKit)
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_looters as LOOT  # noqa: E402
import td_fire_site as SITE  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, fillet, frame, move, rrect, turn  # noqa: E402

SURF = dict(LOOT.SURF)
SURF.update({       # colour (linear), roughness, metallic, kind, film, dust, edge
    "CopperOld": ((0.215, 0.098, 0.052), 0.55, 0.75, "metal", 0.85, 0.55, 0.7),            # thirty years behind a boiler
    "CopperCut": ((0.720, 0.330, 0.170), 0.26, 1.0, "metal", 0.10, 0.05, 0.0),              # where the saw went through
    "CopperGreen": ((0.110, 0.150, 0.100), 0.78, 0.2, "flat", 0.80, 0.50, 0.5),
    "PipeCream": ((0.500, 0.450, 0.330), 0.60, 0.0, "blackworn", 0.75, 0.60, 1.6),
    "Bore": ((0.010, 0.007, 0.005), 0.95, 0.0, "flat", 0.0, 0.0, 0.0),
    "Lagging": ((0.085, 0.087, 0.090), 0.95, 0.0, "cloth", 0.60, 0.70, 0.3),
    "ValveBrass": ((0.420, 0.270, 0.095), 0.42, 1.0, "metal", 0.75, 0.45, 0.6),
    "WheelRed": ((0.260, 0.020, 0.014), 0.55, 0.0, "blackworn", 0.60, 0.55, 1.0),
    "SheathGrey": ((0.260, 0.262, 0.258), 0.66, 0.0, "rubber", 0.60, 0.60, 0.0),
    "SheathWhite": ((0.520, 0.500, 0.450), 0.62, 0.0, "rubber", 0.60, 0.55, 0.0),
    "SheathIn": ((0.330, 0.325, 0.310), 0.75, 0.0, "rubber", 0.20, 0.25, 0.0),
    "WireBright": ((0.690, 0.310, 0.155), 0.30, 1.0, "metal", 0.15, 0.12, 0.0),
    "CoreBlue": ((0.020, 0.060, 0.260), 0.62, 0.0, "plastic", 0.25, 0.40, 0.0),
    "CoreBrown": ((0.110, 0.050, 0.025), 0.62, 0.0, "plastic", 0.25, 0.40, 0.0),
    "CoreYG": ((0.200, 0.300, 0.030), 0.62, 0.0, "plastic", 0.25, 0.40, 0.0),
    "CaseWhite": ((0.560, 0.555, 0.520), 0.50, 0.0, "plastic", 0.80, 0.65, 0.9),
    "CaseIn": ((0.300, 0.300, 0.295), 0.50, 0.9, "galv", 0.75, 0.55, 0.4),
    "Soot": ((0.016, 0.014, 0.012), 0.95, 0.0, "flat", 0.20, 0.10, 0.0),
    "BoardGrey": ((0.175, 0.150, 0.115), 0.84, 0.0, "wood", 0.75, 0.55, 0.8),               # shuttering ply, its film worn through
    "BoardEdge": ((0.230, 0.150, 0.085), 0.92, 0.0, "endgrain", 0.60, 0.50, 0.8),
    "BrickOld": ((0.260, 0.088, 0.050), 0.94, 0.0, "plastic", 0.85, 0.70, 0.9),
    "SackBlue": ((0.030, 0.070, 0.140), 0.58, 0.0, "tarp", 0.45, 0.60, 0.7),
    "SackIn": ((0.012, 0.024, 0.045), 0.85, 0.0, "cloth", 0.10, 0.20, 0.0),
})
KIT = "ScrapKit"


def pipe(K, a, b, r, mat, cuts=(1, 1), sag=0.0, side=0.0, inside=True):
    """A length of pipe from a to b: a tube's wall at its ends, bright where the saw went through."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    w = d.cross(Z).normalized() if abs(d.z) < 0.95 else X
    pts = [a, a.lerp(b, 0.35) + w * side + Z * sag, a.lerp(b, 0.7) + w * side * 0.7 + Z * sag * 0.8, b]
    K.tube(mat, fillet(pts, 0.12, 4) if abs(side) + abs(sag) > 0.004 else [a, a.lerp(b, 0.5), b], r, 10, caps=False)
    for p, q, c in ((a, -(pts[1] - a).normalized(), cuts[0]), (b, (b - pts[2]).normalized(), cuts[1])):
        ring = [(r * 1.004, -0.004), (r * 1.004, 0.0), (r * 0.86, 0.0), (r * 0.86, -0.016)]
        K.lathe("CopperCut" if c else mat, p, q, ring[1:], 10)
        K.lathe("Bore", p - q * 0.0155, q, [(r * 0.86, 0.0), (0, 0.0)], 10)


def cut_copper(K):
    rg = random.Random(41)
    lay = []                                                               # what lies there already: (ax, ay, bx, by, top)

    def height(x, y):
        top = 0.0
        for ax, ay, bx, by, z in lay:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - ax - dx * t, y - ay - dy * t) < 0.018:
                top = max(top, z)
        return top
    with K.use(KIT, 1.0):
        for i in range(30):
            r = rg.choice((0.0075, 0.0075, 0.011, 0.011, 0.014))
            l = rg.uniform(0.62, 1.18) if i < 13 else rg.uniform(0.18, 0.66)
            a = math.radians(rg.gauss(4, 13 if i < 18 else 34))
            cx, cy = rg.gauss(0, 0.07), rg.uniform(-0.24, 0.24) * (1.0 - 0.015 * i)
            ax, ay, bx, by = cx - 0.5 * l * math.cos(a), cy - 0.5 * l * math.sin(a), cx + 0.5 * l * math.cos(a), cy + 0.5 * l * math.sin(a)
            hs = [height(ax + (bx - ax) * t / 8, ay + (by - ay) * t / 8) for t in range(9)]
            za, zb = r + 0.72 * max(hs[:5]), r + 0.72 * max(hs[4:])
            mid = max(hs[2:7])
            if (za + zb) / 2 < mid * 0.9 + r:
                za += 0.5 * (mid * 0.9 + r - (za + zb) / 2)
                zb += 0.5 * (mid * 0.9 + r - (za + zb) / 2)
            lay.append((ax, ay, bx, by, max(za, zb) + r))
            mat = rg.choice(("Copper", "CopperOld", "CopperOld", "CopperOld", "PipeCream"))
            A, B = Vector((ax, ay, za)), Vector((bx, by, zb))
            pipe(K, A, B, r, mat, (rg.random() < 0.8, rg.random() < 0.8), 0.0, rg.choice((0.0, 0.0, rg.uniform(-0.03, 0.03))))
            d = (B - A).normalized()
            if rg.random() < 0.34:                                         # a coupling somewhere along it, its solder grey
                p = A.lerp(B, rg.uniform(0.25, 0.75))
                K.lathe("CopperOld" if mat != "PipeCream" else mat, p - d * 0.012, d, [(r * 1.02, -0.001), (r * 1.16, 0.0), (r * 1.17, 0.024), (r * 1.02, 0.025)], 12)
            if mat == "PipeCream" and rg.random() < 0.8:                   # a clip still on it
                p = A.lerp(B, rg.uniform(0.15, 0.85))
                K.lathe("SheathWhite", p - d * 0.006, d, [(r * 1.02, 0.0), (r * 1.35, 0.001), (r * 1.35, 0.012), (r * 1.02, 0.013)], 12)
            if i in (4, 15):                                               # lagging, torn open
                p, q = A.lerp(B, 0.22), A.lerp(B, 0.62)
                n = [p.lerp(q, t / 7) for t in range(8)]
                K.sweep("Lagging", n, [(r * 1.9 * math.cos(TAU * t / 12), r * 1.9 * math.sin(TAU * t / 12)) for t in range(12)], rad=[0.75 + 0.35 * abs(math.sin(2.1 * t + i)) for t in range(8)])
            if i in (2, 7, 11, 19, 24):                                    # an elbow, sawn off short behind it
                e = B if i % 2 else A
                o = d if i % 2 else -d
                s = o.cross(Z).normalized() * rg.choice((-1, 1))
                k = rg.uniform(0.05, 0.16)
                K.tube("CopperOld", fillet([e - o * 0.010, e + o * 0.022, e + o * 0.022 + s * 0.030 + Z * 0.004], 0.018, 5), r * 1.17, 12)
                pipe(K, e + o * 0.022 + s * 0.026 + Z * 0.004, e + o * 0.022 + s * (0.026 + k) + Z * rg.uniform(0.0, 0.02), r, mat, (0, 1))
        for x, y, a, tap in ((0.52, 0.28, 20, 1), (-0.55, 0.27, 130, 0), (0.30, -0.36, 250, 1), (-0.36, -0.34, 80, 0), (0.62, -0.10, 10, 0)):      # fittings that rolled off
            with K.at(move(x, y, 0.016), turn(a), turn(8, 'X')):
                if tap:
                    K.lathe("ValveBrass", (-0.034, 0, 0), X, [(0, 0), (0.014, 0), (0.015, 0.012), (0.011, 0.014), (0.011, 0.020), (0.017, 0.024), (0.017, 0.044), (0.011, 0.048), (0.011, 0.054), (0.015, 0.056), (0.014, 0.068), (0, 0.068)], 12)
                    K.lathe("ValveBrass", (0, 0, 0.012), Z, [(0.009, 0), (0.009, 0.018), (0.004, 0.020), (0.004, 0.034)], 10)
                    K.lathe("WheelRed", (0, 0, 0.044), Z, [(0.004, 0.0), (0.021, 0.001), (0.024, 0.005), (0.021, 0.009), (0.004, 0.008)], 16, mod=lambda i, r_, h_: 0.0016 * math.cos(6 * TAU * i / 16) * (r_ > 0.02))
                else:
                    K.tube("CopperOld", [(-0.026, 0, 0), (0.026, 0, 0)], 0.0132, 12)
                    K.tube("CopperOld", [(0, 0, 0), (0, 0.030, 0)], 0.0132, 12)
        for i in range(9):                                                 # short ends
            a, l = rg.uniform(0, TAU), rg.uniform(0.035, 0.11)
            x, y, r = rg.choice((-1, 1)) * rg.uniform(0.30, 0.66), rg.uniform(-0.40, 0.40), rg.choice((0.0075, 0.011))
            pipe(K, (x, y, r), (x + l * math.cos(a), y + l * math.sin(a), r), r, rg.choice(("CopperOld", "PipeCream", "Copper")))


def strip_cable(K):
    rg = random.Random(17)

    def wander(x, y, a, l, turn_, z0, n=26, lift=0.0):
        P, w = [Vector((x, y, z0))], turn_
        for i in range(n):
            w += rg.gauss(0, 0.30)
            w *= 0.90
            a += w * l / n * 6.0
            P.append(P[-1] + Vector((math.cos(a), math.sin(a), 0.0)) * l / n)
        for i, p in enumerate(P):
            p.z = z0 + lift * max(0.0, math.sin(PI * i / n * (1 + rg.random() * 0.02))) + 0.0045 * abs(math.sin(i * 0.9 + x * 9))
        return P
    with K.use(KIT, 1.0):
        for i in range(21):                                                # the skins: flat, slit along the top and gaping
            big = i % 3 == 0
            w, h = (0.0066, 0.0042) if big else (0.0050, 0.0031)
            gape = rg.uniform(0.5, 1.1)
            arc = [(-w * math.cos(t) * (1 + 0.25 * gape), -h * math.sin(t)) for t in [gape * 0.5 + (PI - gape) * k / 8 * 1.0 for k in range(9)]]
            prof = [(p[0], p[1] + h) for p in arc] + [(p[0] * 0.80, p[1] * 0.72 + h) for p in arc[::-1]]
            P = wander(rg.uniform(-0.26, 0.14), rg.uniform(-0.24, 0.20), rg.uniform(0, TAU), rg.uniform(0.35, 0.85), rg.choice((-1, 1)) * rg.uniform(0.8, 2.6), 0.002 + 0.004 * (i % 4), lift=rg.choice((0.0, 0.01, 0.045)))
            K.sweep(rg.choice(("SheathGrey", "SheathGrey", "SheathWhite")), P, prof[::-1], up=(0, 0, 1))
        for i in range(13):                                                # insulation off the cores, in short bits
            x, y, a, l = rg.gauss(0.05, 0.22), rg.gauss(-0.05, 0.20), rg.uniform(0, TAU), rg.uniform(0.03, 0.12)
            c = rg.choice(("CoreBlue", "CoreBrown", "CoreYG", "CoreBrown"))
            K.tube(c, [(x, y, 0.0022), (x + 0.5 * l * math.cos(a), y + 0.5 * l * math.sin(a), 0.004), (x + l * math.cos(a + 0.5), y + l * math.sin(a + 0.5), 0.0022)], 0.0019, 6, bend=0.02)
        for M, R, t, r in ((move(0.22, 0.17, 0.001) @ turn(25), 0.105, 11, 0.0024), (move(-0.18, 0.22, 0.001) @ turn(-60), 0.080, 8, 0.0019)):      # hanks of wire, bent round the hand
            SITE.coil(K, M, "WireBright", R, t, r, int(R * 1000), False, "WireBright")
        for i in range(16):                                                # loose ends of it
            P = wander(rg.uniform(-0.05, 0.36), rg.uniform(-0.10, 0.32), rg.uniform(0, TAU), rg.uniform(0.18, 0.55), rg.gauss(0, 1.6), 0.0015 + 0.004 * (i % 3), 18, rg.choice((0.004, 0.02, 0.05)))
            K.tube("WireBright", P, rg.choice((0.0009, 0.0013, 0.0013)), 5)


def gut_boiler(K):
    """On its back: Y up the wall it hung on lies along +X, the open front looks up."""
    rg = random.Random(5)
    W, H, D, t = 0.44, 0.74, 0.30, 0.0035
    with K.use(KIT, 0.9), K.at(turn(3, 'Y')):
        K.box("CaseIn", (-H / 2, -W / 2, 0.0), (H / 2, W / 2, t), 0.001)
        for y in (-W / 2, W / 2 - t):
            K.box("CaseWhite", (-H / 2, y, 0.0), (H / 2, y + t, D * 0.92), 0.0015)
        for x in (-H / 2, H / 2 - t):
            K.box("CaseWhite", (x, -W / 2, 0.0), (x + t, W / 2, D * 0.92), 0.0015)
        for y, s in ((-W / 2, 1), (W / 2, -1)):
            K.box("CaseWhite", (-H / 2, min(y, y + s * 0.016), D * 0.90), (H / 2, max(y, y + s * 0.016), D * 0.92), 0.0015)
        K.box("CaseIn", (-0.05, -0.17, 0.035), (0.20, 0.17, 0.20), 0.006)           # heat exchanger: its fins
        for i in range(30):
            y = -0.160 + 0.011 * i
            K.box("CopperOld", (-0.045, y, 0.202), (0.195, y + 0.0012, 0.222), 0.0)
        for y in (-0.14, -0.05, 0.05, 0.14):
            K.tube("CopperOld", [(-0.075, y, 0.213), (0.225, y, 0.213)], 0.009, 9)
        K.box("Soot", (-0.24, -0.15, 0.040), (-0.06, 0.15, 0.10), 0.008)            # the burner under it
        for i in range(9):
            K.box("CaseIn", (-0.225, -0.135 + 0.031 * i, 0.10), (-0.075, -0.115 + 0.031 * i, 0.108), 0.002)
        K.lathe("CaseIn", (0.26, 0.02, 0.10), Z, [(0, 0), (0.062, 0), (0.066, 0.004), (0.066, 0.060), (0.058, 0.066), (0, 0.066)], 22)      # the fan
        K.box("PlasticBlack", (-0.33, -0.18, 0.03), (-0.26, 0.05, 0.17), 0.006)     # its board, cover gone, wires pulled
        for i in range(8):
            y = -0.16 + 0.027 * i
            c = rg.choice(("CoreBlue", "CoreBrown", "CoreYG", "WheelRed"))
            K.tube(c, [(-0.29, y, 0.17), (-0.29 + rg.uniform(-0.02, 0.05), y + rg.uniform(-0.02, 0.02), 0.22 + rg.uniform(0, 0.05)), (-0.27 + rg.uniform(-0.02, 0.12), y + rg.uniform(-0.05, 0.09), 0.235 + rg.uniform(-0.02, 0.06))], 0.0018, 6, bend=0.03)
        for y, r, l in ((-0.16, 0.011, 0.07), (-0.08, 0.0075, 0.045), (0.0, 0.011, 0.10), (0.09, 0.0075, 0.03), (0.16, 0.011, 0.055)):       # five pipes, sawn off under it
            K.lathe("ValveBrass", (-H / 2 - 0.022, y, 0.07), X, [(r * 1.02, 0), (r * 1.7, 0.001), (r * 1.7, 0.020), (r * 1.02, 0.021)], 6)
            pipe(K, (-H / 2 + 0.05, y, 0.07), (-H / 2 - 0.022 - l, y, 0.07 + rg.uniform(-0.01, 0.01)), r, "CopperOld", (0, 1))
        K.lathe("SheathWhite", (H / 2 - 0.02, 0.02, 0.13), X, [(0.049, 0), (0.050, 0.001), (0.050, 0.085), (0.047, 0.086), (0.047, 0.010)], 24)     # the flue's stump
    with K.use(KIT, 0.9), K.at(move(0.10, -0.52, 0.004), turn(-14), turn(-1.5, 'X')):    # its front cover, flat beside it, trodden on
        K.box("CaseWhite", (-0.36, -0.215, 0.0), (0.36, 0.215, 0.024), 0.008)
        K.box("PanelBlack", (-0.335, -0.10, 0.0240), (-0.250, 0.10, 0.0255), 0.0005)
        for i in range(3):
            K.lathe("PlasticBlack", (-0.292, -0.06 + 0.055 * i, 0.0250), Z, [(0, 0), (0.016, 0), (0.015, 0.012), (0, 0.013)], 16)


def kneel_board(K):
    """A sheet of site hoarding on odd bricks: level where the ground is not. Its top is 0.20 m above the origin."""
    rg = random.Random(29)
    T = 0.20
    with K.use(KIT, 0.62):
        poly = [(-1.22, -0.61), (1.22, -0.61), (1.22, 0.31), (1.165, 0.335), (1.15, 0.385), (1.08, 0.40), (1.065, 0.47), (1.00, 0.50), (0.975, 0.61), (-1.22, 0.61)]      # one corner broke off
        with K.at(move(0, 0, T)):
            K.plate("BoardGrey", poly, t=0.018, b=0.0015, wall="BoardEdge")
        for x in (-1.12, -0.38, 0.38, 1.02):                               # nail holes with a halo of rust, two of them with the nail
            for y in (-0.55, 0.0, 0.55 if x < 0.9 else 0.24):
                K.lathe("PropRust", (x + rg.uniform(-0.01, 0.01), y, T), Z, [(0.0065, 0.0002), (0.0045, 0.0014), (0, 0.0016)], 9)
        for x, y, n in ((-1.02, -0.44, 6), (-1.05, 0.42, 7), (-0.10, -0.46, 6), (-0.05, 0.45, 7), (0.95, -0.42, 7), (0.80, 0.36, 7), (-0.55, 0.02, 5), (0.42, 0.0, 5)):
            z = T - 0.018
            for k in range(n):                                             # brick on brick, each a little turned
                with K.at(move(x + rg.uniform(-0.02, 0.02), y + rg.uniform(-0.02, 0.02), z - 0.066), turn(rg.uniform(-14, 14) + 90 * (k % 2))):
                    K.box("BrickOld", (-0.107, -0.051, 0.0), (0.107, 0.051, 0.065), 0.005)
                z -= 0.0665


def scrap_bag(K):
    rg = random.Random(7)
    with K.use(KIT, 0.85):
        rings, n = [], 28
        for h, r, w in ((0.0, 0.150, 0.0), (0.004, 0.185, 0.02), (0.06, 0.215, 0.05), (0.15, 0.210, 0.07), (0.25, 0.190, 0.09), (0.33, 0.185, 0.13), (0.38, 0.200, 0.16), (0.40, 0.212, 0.17), (0.385, 0.205, 0.17), (0.33, 0.172, 0.13), (0.24, 0.170, 0.09)):
            ring = []
            for i in range(n):
                a = TAU * i / n
                q = r * (1 + w * (0.55 * math.sin(5 * a + h * 9) + 0.45 * math.sin(9 * a + 1.3 + h * 17) + 0.3 * math.sin(2 * a + 0.4)))
                ring.append((1.08 * q * math.cos(a), 0.92 * q * math.sin(a), h + 0.10 * w * math.sin(3 * a + 0.8)))
            rings.append(ring)
        K.loft("SackBlue", rings[:8], caps=(True, False))
        K.loft("SackIn", rings[7:], caps=(False, False))
        K.lathe("Soot", (0, 0, 0.150), Z, [(0.180, 0.0), (0.10, 0.030), (0, 0.042)], 24)       # the dark between the pieces
        for i in range(74):                                                # short ends and fittings, thrown in one on the other
            a, q, l = rg.uniform(0, TAU), 0.135 * math.sqrt(rg.random()), rg.uniform(0.035, 0.15)
            c = Vector((q * math.cos(a), q * math.sin(a), 0.180 + 0.075 * rg.random() * (1.0 - q / 0.20) + 0.0003 * i))
            t, up = rg.uniform(0, TAU), rg.gauss(0.0, 0.32)
            d = Vector((math.cos(t) * math.cos(up), math.sin(t) * math.cos(up), math.sin(up)))
            while max(math.hypot(e.x / 1.08, e.y / 0.92) for e in (c - d * l / 2, c + d * l / 2)) > 0.158 and l > 0.03:
                l *= 0.8
            m = rg.choice(("CopperOld", "CopperOld", "CopperOld", "Copper", "PipeCream", "CopperGreen"))
            r = rg.choice((0.0075, 0.0075, 0.011, 0.014))
            pipe(K, c - d * l / 2, c + d * l / 2, r, m, (rg.random() < 0.8, rg.random() < 0.8))
            if i % 6 == 0:                                                 # a valve's body among them
                K.lathe("ValveBrass", c + Vector((0, 0, 0.006)) - d * 0.018, d, [(0.0, 0.0), (0.012, 0.0), (0.013, 0.010), (0.010, 0.014), (0.010, 0.026), (0.013, 0.030), (0.012, 0.040), (0.0, 0.040)], 6)
        k = 0
        while k < 13:                                                      # the long ones stand in it, leaning on its rim
            a, q, l, r = rg.uniform(0, TAU), rg.uniform(0.0, 0.10), rg.uniform(0.12, 0.40), rg.choice((0.0075, 0.011, 0.011))
            lean = rg.uniform(0.12, 0.80)
            p = Vector((q * math.cos(a), q * math.sin(a), 0.19))
            d = Vector((math.cos(a + rg.uniform(-2.2, 2.2)) * math.sin(lean), math.sin(a + rg.uniform(-2.2, 2.2)) * math.sin(lean), math.cos(lean)))
            if any(math.hypot(e.x / 1.08, e.y / 0.92) > (0.148 if e.z < 0.345 else 0.152) for e in (p + d * l * t / 12 for t in range(13)) if e.z < 0.41):
                continue
            k += 1
            pipe(K, p, p + d * l, r, rg.choice(("CopperOld", "Copper", "PipeCream")), (0, 1))


def filings(K):
    """What falls where he saws: bright dust and splinters, thin rings, short ends. 0.9 x 0.6 m."""
    rg = random.Random(77)
    with K.use(KIT, 0.8):
        for i in range(620):
            a, q = rg.uniform(0, TAU), abs(rg.gauss(0, 0.13 if i < 460 else 0.26))
            x, y, s = 1.25 * q * math.cos(a), 0.85 * q * math.sin(a), rg.uniform(0.0007, 0.0022) * (1.0 if i % 9 else 2.0)
            t, up, z = rg.uniform(0, TAU), rg.uniform(-0.6, 0.6), 0.0006 + 0.0012 * rg.random()
            c, d = Vector((math.cos(t), math.sin(t), 0)) * s * rg.uniform(1.0, 2.6), Vector((-math.sin(t), math.cos(t), up)) * s * 0.7
            o = Vector((x, y, z + abs(up) * s))
            K.add([o - c - d, o + c - d, o + c + d, o - c + d], [(0, 1, 2, 3)], "CopperCut" if i % 4 else "WireBright")
        for i in range(11):                                                # rings cut off for nothing
            a, q, r = rg.uniform(0, TAU), rg.uniform(0.05, 0.34), rg.choice((0.0075, 0.011, 0.014))
            w = rg.uniform(0.0015, 0.005)
            K.lathe("CopperOld" if i % 3 else "PipeCream", (1.2 * q * math.cos(a), 0.8 * q * math.sin(a), 0.0004), Z, [(r * 0.87, 0.0), (r, 0.0), (r, w), (r * 0.87, w), (r * 0.87, 0.0)], 14)
        for i in range(9):
            a, q, r, l, t = rg.uniform(0, TAU), rg.uniform(0.12, 0.40), rg.choice((0.0075, 0.011)), rg.uniform(0.018, 0.055), rg.uniform(0, TAU)
            x, y = 1.2 * q * math.cos(a), 0.8 * q * math.sin(a)
            pipe(K, (x, y, r), (x + l * math.cos(t), y + l * math.sin(t), r), r, rg.choice(("CopperOld", "Copper", "PipeCream")))


def lamp_pack(K):
    """The lamp's battery, pulled out of it: its contacts up, the four lights that tell its charge all dark. On its side, its lead with the plug beside it."""
    with K.use(KIT, 1.4):
        with K.at(turn(-90, 'X'), move(0, -0.038, 0.0)):
            K.box("PlasticBlack", (-0.074, -0.038, -0.046), (0.074, 0.030, 0.046), 0.007)
            K.box("LampYellow", (-0.076, -0.012, -0.0475), (0.076, 0.006, 0.0475), 0.004)
            for s in (1, -1):
                K.box("PlasticBlack", (-0.060, 0.030, s * 0.030 - 0.006), (0.052, 0.040, s * 0.030 + 0.006), 0.002)       # the rails it slid in on
            for i in range(4):
                K.box("Bore", (-0.050, 0.0302, -0.0165 + 0.011 * i - 0.0022), (-0.010, 0.0312, -0.0165 + 0.011 * i + 0.0022), 0.0)
                K.box("ValveBrass", (-0.046, 0.0306, -0.0165 + 0.011 * i - 0.0010), (-0.016, 0.0318, -0.0165 + 0.011 * i + 0.0010), 0.0)
            for i in range(4):
                K.lathe("Bore", (0.0745, -0.024, -0.018 + 0.012 * i), X, [(0.0022, 0.0), (0.0018, 0.0009), (0, 0.0010)], 8)
            K.box("PanelBlack", (-0.045, -0.0385, -0.030), (0.045, -0.0378, 0.030), 0.0)
        P = [(0.12, 0.10, 0.004), (0.17, 0.03, 0.004), (0.26, 0.05, 0.006), (0.30, 0.15, 0.004), (0.22, 0.22, 0.004), (0.10, 0.20, 0.010), (0.04, 0.29, 0.004)]
        K.tube("Rubber", P, 0.0034, 8, bend=0.04)
        with K.at(move(0.12, 0.10, 0.009), turn(120)):
            K.box("PlasticBlack", (-0.002, -0.011, -0.008), (0.040, 0.011, 0.008), 0.003)
            for s in (1, -1):
                K.box("ValveBrass", (0.040, s * 0.005 - 0.002, -0.001), (0.053, s * 0.005 + 0.002, 0.001), 0.0004)


def wrench(K):
    """A 14 inch pipe wrench, dropped."""
    with K.use(KIT, 1.2), K.at(move(0, 0, 0.012), turn(4, 'Y')):
        K.box("WheelRed", (-0.185, -0.0085, -0.010), (0.085, 0.0085, 0.010), 0.004)
        K.box("WheelRed", (-0.190, -0.0125, -0.011), (-0.120, 0.0125, 0.011), 0.005)
        K.box("WheelRed", (0.075, -0.019, -0.011), (0.120, 0.021, 0.011), 0.004)
        K.box("SteelWorn", (0.118, -0.018, -0.010), (0.150, 0.004, 0.010), 0.003)
        for i in range(7):                                                 # its teeth
            K.box("SteelWorn", (0.121 + 0.004 * i, 0.0035, -0.009), (0.1235 + 0.004 * i, 0.0058, 0.009), 0.0)
        K.box("SteelWorn", (0.030, 0.021, -0.007), (0.165, 0.032, 0.007), 0.002)
        with K.at(move(0.150, 0.030, 0.0)):
            K.box("SteelWorn", (-0.030, -0.018, -0.0095), (0.020, 0.004, 0.0095), 0.003)
        K.lathe("SteelWorn", (0.066, 0.026, 0.0), X, [(0.0, 0.0), (0.0125, 0.0), (0.0125, 0.016), (0.0, 0.016)], 14, mod=lambda i, r_, h_: 0.0008 * (i % 2) * (r_ > 0.01))


# ------------------------------------------------------------------ for td_fire_bake.py
BUILD = {"SM_L2_CutCopper": cut_copper, "SM_L2_StripCable": strip_cable, "SM_L2_GutBoiler": gut_boiler, "SM_L2_KneelBoard": kneel_board, "SM_L2_ScrapBag": scrap_bag,
         "SM_L2_Filings": filings, "SM_L2_LampPack": lamp_pack, "SM_L2_PipeWrench": wrench}
SURF.setdefault("PropRust", ((0.078, 0.034, 0.018), 0.86, 0.0, "rust", 0.35, 0.18, 0.7))
MESHES = list(BUILD)
FBX = MESHES
SIZES = {KIT: 2048}
OFFSET = {n: ((i % 3) * 5.0 - 5.0, (i // 3) * 5.0 - 2.5, 0.40 if n == "SM_L2_KneelBoard" else 0.0) for i, n in enumerate(BUILD)}
RENAME = {}
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _h, _l in (("CutCopper", 1.8, 0.03, 40), ("StripCable", 1.4, 0.02, 40), ("GutBoiler", 1.7, 0.08, 40), ("KneelBoard", 3.2, 0.15, 40), ("ScrapBag", 1.3, 0.2, 40), ("Filings", 0.9, 0.0, 40),
                       ("LampPack", 0.6, 0.02, 40), ("PipeWrench", 0.55, 0.01, 40)):
    _o = Vector(OFFSET["SM_L2_" + _n])
    VIEWS[_n] = (tuple(_o + Vector((_d * 0.62, -_d * 0.66, _h + _d * 0.55))), tuple(_o + Vector((0, 0, _h))), _l)
_o = Vector(OFFSET["SM_L2_ScrapBag"])
VIEWS["ScrapTop"] = (tuple(_o + Vector((0.25, -0.40, 1.15))), tuple(_o + Vector((0, 0, 0.26))), 40)


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        with K.use(KIT, 1.0):
            fn(K)
        K.fs = [KIT for q in K.fs]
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
    return {"SM_L2_KneelBoard": [((-1.22, -0.61, 0.182), (1.22, 0.61, 0.200))], "SM_L2_GutBoiler": [((-0.37, -0.22, 0.0), (0.37, 0.22, 0.27))], "SM_L2_ScrapBag": [((-0.19, -0.17, 0.0), (0.19, 0.17, 0.38))],
            "SM_L2_CutCopper": [((-0.50, -0.22, 0.0), (0.50, 0.22, 0.05))]}.get(name, [])


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm if f not in SURF})}))
