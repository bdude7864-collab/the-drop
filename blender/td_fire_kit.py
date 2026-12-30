# ==========================================================================
#  THE DROP  -  the rescue kit round the fire engine, mission 1.2 "The Edge" (Blender 5.3)
#  What a rope rescue leaves standing on a closed street: floodlights, cones, tape strung between posts, crowd barriers, a
#  command table with the plan of the site, rope bags, an edge roller, a stretcher basket, a tripod, helmets, hose with its
#  couplings. Every piece is its own mesh with its origin on the ground (tape: on the first post), in real sizes.
#
#      blender -b --factory-startup -P blender/td_fire_kit.py -- [--stats]
#      blender -b --factory-startup -P blender/td_fire_bake.py -- kit        bakes and exports it
#
#  Two texture sets: KitHard (metal, plastic, paint) and KitSoft (cloth, rope, hose). The tape has its own small texture
#  (M_Fire_Tape, blender/td_fire_tiles.py) because its words must stay sharp at any length. review() is where the pieces
#  stand in the review level.
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, front, inset, move, rear, rrect, side, top, turn  # noqa: E402

SCENE = "M_Fire_LensScene"
BAND = [(-0.024, -0.0015), (0.024, -0.0015), (0.024, 0.0015), (-0.024, 0.0015)]


def feet(K, pts, r=0.020, h=0.03, mat="Rubber"):
    for p in pts:
        K.lathe(mat, (p[0], p[1], 0.0), Z, [(0, 0), (r * 1.15, 0.0), (r * 1.2, 0.006), (r * 0.95, h), (0, h)], 12)


def cone(K):
    """A 28-inch traffic cone: orange PVC on a black weighted base, two reflective collars, scuffed by every road it stood on."""
    with K.use("KitHard", 1.2):
        with K.at(top(0.034)):
            K.plate("ConeBase", rrect(-0.178, -0.178, 0.178, 0.178, 0.035, 5), t=0.026, b=0.006, back=True)
        for x in (-0.14, 0.14):
            for y in (-0.14, 0.14):
                K.cyl("ConeBase", (x, y, 0.0), (x, y, 0.012), 0.022, 10, 0.003)
        r = lambda z: 0.130 - (0.130 - 0.026) * (z - 0.045) / 0.655
        K.lathe("ConeOrange", (0, 0, 0), Z, [(0.152, 0.034), (0.150, 0.040), (0.134, 0.046), (r(0.09), 0.09), (r(0.36), 0.36), (r(0.55), 0.55), (r(0.693), 0.693), (0.024, 0.700), (0.019, 0.700), (0.019, 0.60), (0, 0.60)], 36)
        for a, b in ((0.335, 0.490), (0.545, 0.645)):
            K.lathe("ReflWhite", (0, 0, 0), Z, [(r(a), a), (r(a) + 0.0012, a + 0.001), (r(b) + 0.0012, b - 0.001), (r(b), b)], 36)


def led_head(K, w=0.34, h=0.25, cells=(9, 6)):
    """An LED flood in its own frame: face to +X at the origin's front, finned back, a stirrup with two knobs."""
    K.box("PlasticBlack", (-0.030, -w / 2, -h / 2), (0.022, w / 2, h / 2), 0.010)
    n = int(w / 0.030)
    for i in range(n + 1):
        y = -w / 2 + 0.02 + (w - 0.04) * i / n
        K.box("PlasticBlack", (-0.066, y - 0.003, -h / 2 + 0.018), (-0.029, y + 0.003, h / 2 - 0.018), 0.001)
    with K.at(front(0.0205)):
        V.lamp(K, w - 0.055, h - 0.055, SCENE, cells[0], cells[1], bezel="PlasticBlack", d=0.006)
    for s in (-1, 1):
        K.box("Steel", (-0.012, s * (w / 2 + 0.012) - 0.0025, -h / 2 - 0.045), (0.012, s * (w / 2 + 0.012) + 0.0025, 0.022), 0.001)
        K.cyl("PlasticBlack", (0, s * (w / 2 + 0.014), 0.0), (0, s * (w / 2 + 0.036), 0.0), 0.021, 12, 0.004)
    K.box("Steel", (-0.012, -w / 2 - 0.0145, -h / 2 - 0.047), (0.012, w / 2 + 0.0145, -h / 2 - 0.042), 0.001)


def floodlight(K):
    """A tripod floodlight, 2.35 m: folding legs with braces, a two-stage mast with its clamps, a crossbar, two LED heads tipped
    down a little, the lead running down the mast and coiled at its foot."""
    with K.use("KitHard", 1.0):
        zt = 2.18
        pts = []
        for k in range(3):
            a = math.radians(20 + 120 * k)
            d = Vector((math.cos(a), math.sin(a), 0))
            foot, knee = d * 0.62 + Z * 0.012, d * 0.045 + Z * 0.86
            K.tube("ToolYellow", [knee, foot], 0.0145, 10)
            K.tube("ToolYellow", [d * 0.045 + Z * 0.30, d * 0.330 + Z * 0.447], 0.009, 8)       # the brace to the lower collar
            K.box("Steel", knee - Vector((0.012, 0.012, 0.03)), knee + Vector((0.012, 0.012, 0.02)), 0.003)
            K.cyl("Steel", d * 0.330 + Z * 0.447 - d.cross(Z) * 0.02, d * 0.330 + Z * 0.447 + d.cross(Z) * 0.02, 0.006, 8, 0.001)
            pts.append(foot)
        feet(K, pts, 0.024, 0.045)
        for z in (0.30, 0.86):
            K.lathe("PlasticBlack", (0, 0, z - 0.035), Z, [(0.022, 0), (0.044, 0.002), (0.046, 0.030), (0.044, 0.062), (0.022, 0.066)], 18)
        K.cyl("ToolYellow", (0, 0, 0.22), (0, 0, 1.22), 0.0205, 14, 0.002)
        K.cyl("Alu", (0, 0, 1.20), (0, 0, zt), 0.0160, 14, 0.002)
        for z, m in ((1.205, "PlasticBlack"), (0.92, "PlasticBlack")):
            K.lathe(m, (0, 0, z - 0.03), Z, [(0.020, 0), (0.029, 0.003), (0.029, 0.052), (0.018, 0.056)], 16)
            K.cyl("Steel", (0.02, 0, z), (0.052, 0, z), 0.005, 8)
            K.lathe("PlasticBlack", (0.050, 0, z), X, [(0, 0), (0.020, 0.0), (0.022, 0.008), (0.016, 0.018), (0, 0.019)], 10)
        with K.at(move(0, 0, zt)):
            K.box("Steel", (-0.018, -0.40, -0.012), (0.018, 0.40, 0.014), 0.003)
            for s, tilt, yaw in ((1, 14, 9), (-1, 17, -12)):
                with K.at(move(0.0, s * 0.215, 0.186), turn(yaw), turn(tilt, 'Y')):
                    led_head(K)
                K.cyl("Steel", (0, s * 0.215, 0.012), (0, s * 0.215, 0.030), 0.010, 6)
        # the lead: from both heads into a box on the mast, down it, a loose coil on the ground
        K.box("PlasticBlack", (-0.062, -0.040, 1.62), (-0.014, 0.040, 1.75), 0.006)
        for s in (1, -1):
            K.tube("Rubber", [(-0.065, s * 0.215, zt + 0.19), (-0.13, s * 0.19, zt + 0.05), (-0.09, s * 0.08, zt - 0.22), (-0.045, s * 0.02, 1.74)], 0.0052, 7, bend=0.06)
        K.tube("Rubber", [(-0.04, 0, 1.63), (-0.034, 0.008, 1.2), (-0.036, -0.004, 0.6), (-0.050, 0.0, 0.12), (-0.12, 0.03, 0.010), (-0.30, 0.12, 0.0065)], 0.0065, 7, bend=0.05)
        rg = K.rng
        coil = []
        for i in range(94):
            a = 0.5 + i * TAU / 22
            r = 0.155 + 0.020 * math.sin(i * 0.37) + rg.uniform(-0.004, 0.004)
            coil.append((-0.42 + r * math.cos(a) * 1.12, 0.16 + r * math.sin(a), 0.0065 + 0.0105 * (i // 22) * (0.75 + 0.25 * math.sin(i))))
        K.tube("Rubber", [(-0.30, 0.12, 0.0065)] + coil, 0.0065, 6)
        for z in (1.45, 0.75):                                                         # the lead taped to the mast
            K.lathe("PlasticBlack", (-0.008, 0, z), Z, [(0.030, 0), (0.0305, 0.001), (0.0305, 0.030), (0.030, 0.031)], 12)


def light_tower(K):
    """A towable light tower with its mast up, 6.9 m: a trailer on two wheels and four jacks, the set in its canopy, a square mast in
    four stages with its cable and a winch, four LED floods on the crossbar."""
    with K.use("KitHard", 0.85):
        # chassis, drawbar, jockey wheel
        for s in (1, -1):
            K.box("Galv", (-0.98, s * 0.46 - 0.03, 0.40), (0.98, s * 0.46 + 0.03, 0.50), 0.004)
            K.tube("Galv", [(0.95, s * 0.44, 0.45), (1.72, s * 0.05, 0.45)], 0.036, 4)
        for x in (-0.95, 0.0, 0.95):
            K.box("Galv", (x - 0.03, -0.46, 0.41), (x + 0.03, 0.46, 0.49), 0.003)
        K.box("Galv", (1.55, -0.05, 0.41), (2.02, 0.05, 0.49), 0.006)
        K.lathe("Steel", (2.02, 0, 0.45), X, [(0, 0), (0.045, 0.0), (0.050, 0.05), (0.040, 0.13), (0, 0.14)], 14)
        K.cyl("Galv", (1.62, 0.11, 0.18), (1.62, 0.11, 0.86), 0.026, 12, 0.003)
        K.tube("Galv", [(1.62, 0.11, 0.86), (1.62, 0.11, 0.90), (1.50, 0.11, 0.90), (1.50, 0.11, 0.97)], 0.009, 7, bend=0.02)
        K.lathe("Rubber", (1.62, 0.075, 0.10), Y, [(0, 0), (0.10, 0.0), (0.105, 0.010), (0.105, 0.060), (0.10, 0.070), (0, 0.070)], 22)
        # road wheels under round mudguards
        for s in (1, -1):
            with K.at(move(-0.10, s * 0.655, 0.32), L.frame((0, 0, 0), (-s, 0, 0), Z, (0, s, 0))):
                K.lathe("Tyre", (0, 0, 0), Z, [(0.175, -0.075), (0.21, -0.088), (0.27, -0.088), (0.305, -0.076), (0.318, -0.055), (0.320, -0.026), (0.312, -0.024), (0.312, -0.016), (0.320, -0.014),
                                                (0.320, 0.014), (0.312, 0.016), (0.312, 0.024), (0.320, 0.026), (0.318, 0.055), (0.305, 0.076), (0.27, 0.088), (0.21, 0.088), (0.175, 0.075)], 44)
                K.lathe("Galv", (0, 0, 0), Z, [(0.178, 0.078), (0.186, 0.074), (0.170, 0.056), (0.155, 0.02), (0.150, 0.03), (0.085, 0.052), (0.060, 0.050), (0.055, 0.075), (0.045, 0.082), (0, 0.082)], 30)
                for i in range(5):
                    a = TAU * i / 5
                    K.bolt("Steel", (0.078 * math.cos(a), 0.078 * math.sin(a), 0.050), Z, 0.012, 0.016)
            K.lathe("PlasticBlack", (-0.10, s * 0.545, 0.32), (0, s, 0), [(0.375, 0.0), (0.385, 0.004), (0.385, 0.215), (0.375, 0.222), (0.366, 0.216), (0.366, 0.0)][::1], 26, 190 if s > 0 else 10, 350 if s > 0 else 170, ref=X)
            K.box("Galv", (-0.13, s * 0.46, 0.30), (-0.07, s * 0.62, 0.36), 0.004)
        # four jacks on their outriggers, pads on the road
        for x in (-0.90, 0.90):
            for s in (1, -1):
                K.box("Galv", (x - 0.025, s * 0.46, 0.425), (x + 0.025, s * 1.02, 0.475), 0.003)
                K.cyl("Galv", (x, s * 1.02, 0.16), (x, s * 1.02, 0.78), 0.030, 12, 0.003)
                K.cyl("Steel", (x, s * 1.02, 0.03), (x, s * 1.02, 0.18), 0.019, 10)
                K.lathe("Galv", (x, s * 1.02, 0.0), Z, [(0, 0), (0.085, 0.0), (0.088, 0.006), (0.060, 0.012), (0.030, 0.034), (0, 0.034)], 16)
                K.tube("Steel", [(x, s * 1.02, 0.78), (x, s * 1.02, 0.82), (x, s * 1.11, 0.82), (x, s * 1.11, 0.87)], 0.007, 7, bend=0.015)
        # the canopy: a steel box with rounded edges, doors, louvres, a lifting eye, the exhaust
        K.box("CanopyYellow", (-0.86, -0.50, 0.50), (0.62, 0.50, 1.38), 0.030)
        K.box("PlasticBlack", (-0.84, -0.48, 0.485), (0.60, 0.48, 0.515), 0.004)
        for s in (1, -1):
            lx = lambda x: -s * x
            with K.at(side(s, 0.507)):                                            # the doors stand 12 mm proud of the canopy
                for x0, x1 in ((-0.80, -0.14), (-0.10, 0.56)):
                    K.plate("CanopyYellow", rrect(lx(x0), 0.56, lx(x1), 1.32, 0.03), t=0.030, b=0.003, lift=0.005)
                    xm = (x0 + x1) / 2
                    for i in range(7):
                        z = 0.66 + i * 0.045
                        K.box("CanopyYellow", (lx(xm - 0.20), z, 0.003), (lx(xm + 0.20), z + 0.026, 0.016), 0.006)
                    with K.at(move(lx(x1 - 0.06), 1.10, 0.005)):
                        K.plate("Steel", rrect(-0.035, -0.055, 0.035, 0.055, 0.010), t=0.005, b=0.002, lift=0.004)
                        K.box("PlasticBlack", (-0.018, -0.035, 0.003), (0.018, 0.028, 0.012), 0.004)
                    for z in (0.70, 1.20):
                        K.cyl("Steel", (lx(x0 + 0.01), z - 0.035, 0.010), (lx(x0 + 0.01), z + 0.035, 0.010), 0.008, 8, 0.002)
                with K.use(td=1.6), K.at(move(lx(0.23), 1.225, 0.0052)):
                    K.text("Ink", "GRAYBRIDGE FRS", 0.052, space=1.1, fit=0.52)
                with K.at(move(lx(-0.47), 1.215, 0.0052)):
                    K.text("Ink", "LIGHT 4", 0.080, space=1.05)
                K.sheet("ReflWhite", rrect(lx(-0.80), 0.525, lx(0.56), 0.550), -0.0062)
        with K.at(rear(-0.860)):                                                    # the control panel's end
            K.plate("PanelBlack", rrect(-0.36, 0.78, 0.36, 1.28, 0.02), t=0.006, b=0.002, lift=0.006)
            for i in range(4):
                with K.at(move(-0.255 + 0.17 * i, 1.16, 0.006)):
                    K.plate("Steel", rrect(-0.026, -0.036, 0.026, 0.036, 0.006), t=0.003, b=0.001, lift=0.003)
                    K.box("PlasticBlack", (-0.010, -0.018, 0.003), (0.010, 0.018, 0.016), 0.003)
                with K.at(move(0, 0, 0.006)):
                    V.tag(K, -0.255 + 0.17 * i, 1.228, 0.09, 0.024, "LblWhite", "LAMP %d" % (i + 1))
            with K.at(move(-0.20, 0.95, 0.006)):
                V.gauge(K, 0.045, needle=60, unit="V")
            with K.at(move(-0.06, 0.95, 0.006)):
                V.gauge(K, 0.045, needle=20, unit="HZ")
            K.lathe("LblRed", (0.12, 0.95, 0.006), Z, [(0.030, 0), (0.030, 0.012), (0.024, 0.026), (0, 0.030)], 18)
            for x in (0.22, 0.30):
                K.lathe("LblBlue", (x, 0.92, 0.006), Z, [(0.032, 0), (0.032, 0.020), (0.026, 0.030), (0, 0.030)], 16)
        K.cyl("Exhaust", (-0.52, 0.26, 1.37), (-0.52, 0.26, 1.60), 0.030, 14)
        K.tube("Exhaust", [(-0.52, 0.26, 1.58), (-0.52, 0.26, 1.66), (-0.62, 0.30, 1.70)], 0.028, 12, bend=0.05, caps=False)
        K.tube("Galv", [(-0.20, -0.14, 1.375), (-0.20, -0.14, 1.47), (-0.20, 0.14, 1.47), (-0.20, 0.14, 1.375)], 0.015, 9, bend=0.05)
        K.box("Galv", (-1.02, -0.56, 0.395), (-0.975, 0.56, 0.505), 0.004)                          # the light board across its tail
        for y in (-0.46, 0.46):
            with K.at(rear(-1.02, y, 0.45)):
                V.lamp(K, 0.13, 0.055, "M_Fire_LensTail", 5, 2, bezel="PlasticBlack", d=0.006)
        # the mast, ahead of the canopy
        mx, z = 0.80, 0.50
        K.box("Galv", (mx - 0.10, -0.12, 0.49), (mx + 0.10, 0.12, 0.60), 0.005)
        for i in range(4):
            w = 0.060 - 0.0115 * i
            l = (2.15, 1.62, 1.58, 1.42)[i]
            K.box("Galv", (mx - w, -w, z), (mx + w, w, z + l), 0.006)
            if i < 3:
                K.box("PlasticBlack", (mx - w - 0.004, -w - 0.004, z + l - 0.05), (mx + w + 0.004, w + 0.004, z + l + 0.006), 0.004)
                K.lathe("Steel", (mx, w + 0.006, z + l - 0.01), Y, [(0, 0), (0.030, 0.0), (0.030, 0.006), (0.022, 0.010), (0.030, 0.014), (0.030, 0.020), (0, 0.020)], 16)
            z += l - 0.10
        K.box("Galv", (mx - 0.04, -0.20, 1.16), (mx + 0.10, -0.06, 1.34), 0.006)                   # the winch
        K.lathe("Steel", (mx + 0.03, -0.215, 1.25), Y, [(0, 0), (0.055, 0), (0.055, 0.012), (0.034, 0.016), (0.034, 0.110), (0.055, 0.114), (0.055, 0.126), (0, 0.126)], 18)
        K.tube("Steel", [(mx + 0.03, -0.20, 1.25), (mx + 0.03, -0.27, 1.25), (mx + 0.03, -0.27, 1.43), (mx + 0.03, -0.34, 1.43)], 0.008, 8, bend=0.015)
        n = 150
        K.tube("Rubber", [(mx - 0.085 + 0.045 * math.cos(TAU * i / 9), 0.02 + 0.045 * math.sin(TAU * i / 9), 1.45 + (z - 1.65) * i / n) for i in range(n + 1)], 0.0055, 5)
        zt = z + 0.10
        K.box("Galv", (mx - 0.035, -0.95, zt - 0.035), (mx + 0.035, 0.95, zt + 0.035), 0.005)
        for i, y in enumerate((-0.74, -0.27, 0.27, 0.74)):
            with K.at(move(mx + 0.03, y, zt + 0.235), turn((-14, -4, 5, 15)[i]), turn((27, 23, 24, 29)[i], 'Y')):
                led_head(K, 0.42, 0.33, (10, 7))
            K.cyl("Steel", (mx + 0.03, y, zt + 0.03), (mx + 0.03, y, zt + 0.055), 0.012, 6)
            K.tube("Rubber", [(mx - 0.04, y, zt + 0.25), (mx - 0.10, y * 0.93, zt + 0.10), (mx - 0.05, y * 0.8, zt + 0.045), (mx - 0.045, 0.0, zt + 0.040)], 0.006, 6, bend=0.05)


def barrier(K):
    """An interlocking crowd barrier, 2.30 x 1.10 m: a bent tube frame, upright bars, flat feet turned across, hook and eye."""
    with K.use("KitHard", 1.0):
        w, h, z0 = 1.10, 1.10, 0.19
        K.tube("Galv", [(-w, 0, z0), (w, 0, z0), (w, 0, h), (-w, 0, h)], 0.0170, 10, closed=True, bend=0.10, n=5)
        n = 17
        for i in range(1, n):
            x = -w + 2 * w * i / n
            K.cyl("Galv", (x, 0, z0 + 0.012), (x, 0, h - 0.012), 0.0065, 7, caps=(0, 0))
            for z, d in ((z0 + 0.014, 1), (h - 0.014, -1)):                                     # the weld round each bar
                K.lathe("Galv", (x, 0, z), (0, 0, d), [(0.0125, -0.002), (0.0095, 0.005), (0.0065, 0.008)], 7)
        for x in (-0.78, 0.78):
            K.tube("Galv", [(x, 0, z0), (x, 0, 0.032)], 0.0165, 9)
            K.box("Galv", (x - 0.030, -0.30, 0.0), (x + 0.030, 0.30, 0.008), 0.002)
            for s in (1, -1):
                K.box("Galv", (x - 0.030, s * 0.30 - 0.006, 0.0), (x + 0.030, s * 0.30 + 0.006, 0.020), 0.002)
                K.tube("Galv", [(x, s * 0.17, 0.010), (x, s * 0.013, 0.125)], 0.007, 7)
        for z in (0.36, 0.86):
            K.tube("Galv", [(w + 0.012, 0, z), (w + 0.058, 0, z), (w + 0.058, 0, z - 0.085)], 0.0070, 8, bend=0.014)      # hooks one end
            K.tube("Galv", [(-w - 0.012, 0.0, z + 0.018), (-w - 0.060, 0.022, z + 0.018), (-w - 0.060, -0.022, z + 0.018)], 0.0060, 7, closed=True, bend=0.016)   # eyes the other
        with K.at(side(-1, 0.0185)):
            K.plate("LblWhite", rrect(-0.24, 0.66, 0.24, 0.78, 0.008), t=0.004, b=0.001, back=True, lift=0.0)
            with K.at(move(0, 0.72, 0.0)):
                K.text("Ink", "GRAYBRIDGE FRS", 0.050, space=1.08, fit=0.44)


# ------------------------------------------------------------------ tape
def tape_post(K):
    """A post for the tape on a hard road: a weighted rubber base, a tube, a cap with a slot the tape is wound through."""
    with K.use("KitHard", 1.0):
        K.lathe("ConeBase", (0, 0, 0), Z, [(0, 0.0), (0.165, 0.0), (0.172, 0.010), (0.166, 0.034), (0.10, 0.052), (0.030, 0.060), (0.028, 0.085), (0, 0.085)], 30)
        K.cyl("ToolYellow", (0, 0, 0.05), (0, 0, 1.03), 0.0165, 14, 0.002)
        for a, b in ((0.80, 0.90), (0.62, 0.70)):
            K.lathe("ReflRed", (0, 0, 0), Z, [(0.0165, a), (0.0172, a + 0.001), (0.0172, b - 0.001), (0.0165, b)], 14)
        K.lathe("PlasticBlack", (0, 0, 1.02), Z, [(0.0165, 0), (0.021, 0.003), (0.021, 0.050), (0.016, 0.062), (0, 0.064)], 14)
    with K.use("KitSoft"):                                          # a few turns of tape, knotted
        rg = K.rng
        for i in range(5):
            z, r = 0.955 + 0.006 * i, 0.0185 + 0.0015 * i
            strip(K, [Vector((r * math.cos(TAU * j / 14 + i), r * math.sin(TAU * j / 14 + i), z + 0.010 * math.sin(TAU * j / 14 + i * 2))) for j in range(15)], lambda t: Z, 0.072 - 0.007 * i, s0=0.3 * i)
        strip(K, [Vector((0.02, 0.012, 0.965)), Vector((0.045, 0.03, 0.93)), Vector((0.055, 0.025, 0.86)), Vector((0.040, 0.030, 0.79)), Vector((0.052, 0.02, 0.73))], lambda t: Vector((0.2, 1.0, 0.25)), 0.075, s0=0.9)


def strip(K, pts, across, w=0.075, s0=0.0, repeat=1.20, mat="M_Fire_Tape"):
    """A ribbon with the tape's own UVs: u runs along it (1 per repeat metres), v across. across(t) is its width's direction. Both faces
    are built, so the words read right from either side."""
    vs, uv, s = [], [], s0
    n = len(pts)
    for i, p in enumerate(pts):
        if i:
            s += (pts[i] - pts[i - 1]).length
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector(across(i / (n - 1)))
        a = (a - t * a.dot(t)).normalized()
        vs += [p - a * w / 2, p + a * w / 2]
        uv.append(s / repeat)
    off = Vector((0, 0, 0))
    for flip in (False, True):
        fs, us = [], []
        for i in range(n - 1):
            a, b, c, d = 2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1
            u0, u1 = uv[i], uv[i + 1]
            if not flip:
                fs.append((a, b, c, d))
                us.append(((u0, 0), (u1, 0), (u1, 1), (u0, 1)))
            else:                                                    # the other face: mirrored along, so it reads there too
                fs.append((a, d, c, b))
                us.append(((-u0, 0), (-u0, 1), (-u1, 1), (-u1, 0)))
        q = []
        if flip:                                                     # a hair apart, so the two never fight
            for i in range(n):
                t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
                a = (vs[2 * i + 1] - vs[2 * i]).normalized()
                nn = t.cross(a) * -0.0006
                q += [vs[2 * i] + nn, vs[2 * i + 1] + nn]
        K.add(q or vs, fs, mat, uvs=us)


def tape_run(k):
    """Three metres of tape between two posts, tied on at 0.97 m: slack, and pushed about by the wind in one of three ways."""
    def fn(K):
        n = 54
        sag, belly, twist = ((0.10, 0.10, 0.0), (0.17, 0.05, PI), (0.13, 0.16, 0.0))[k]
        pts = []
        for i in range(n + 1):
            t = i / n
            q = 4 * t * (1 - t)
            fl = math.sin(t * PI) ** 0.6
            pts.append(Vector((0.02 + 2.96 * t, belly * q + fl * (0.028 * math.sin(t * 17 + k * 2) + 0.012 * math.sin(t * 41 + k)), 0.965 - sag * q + 0.010 * fl * math.sin(t * 23 + 1.3 * k))))
        def across(t):
            fl = math.sin(t * PI) ** 0.5
            a = 0.42 * fl * math.sin(t * 13 + 1.1 * k) + 0.25 * fl * math.sin(t * 29 + k) + twist * max(0.0, min(1.0, (t - 0.50) / 0.13)) - 0.25 * belly / 0.1 * fl
            pinch = 1.0
            return Vector((0, math.sin(a), math.cos(a))) * pinch
        with K.use("KitSoft"):
            strip(K, pts, across, 0.075, s0=0.37 * k, mat="M_Fire_TapeWind")        # the game's material moves it between its ends
    return fn


def tape_tail(K):
    """A torn end: hanging from its post, then along the ground."""
    pts = [Vector(p) for p in ((0.02, 0, 0.965), (0.06, 0.02, 0.93), (0.085, 0.03, 0.80), (0.10, 0.028, 0.60), (0.125, 0.04, 0.40), (0.15, 0.05, 0.20), (0.19, 0.06, 0.07), (0.27, 0.08, 0.012), (0.42, 0.13, 0.006),
                               (0.60, 0.16, 0.016), (0.74, 0.13, 0.030), (0.86, 0.09, 0.010), (1.02, 0.08, 0.005), (1.20, 0.13, 0.008), (1.34, 0.20, 0.018), (1.45, 0.24, 0.006))]
    pts = fillet(pts, 0.06, 3)
    def across(t):
        a = 0.3 + 0.5 * math.sin(t * 6) + 1.1 * max(0.0, t - 0.42)
        if t > 0.48:
            return Vector((-0.35, 1.0, 0.25 * math.sin(t * 25)))
        return Vector((0.25 * math.sin(t * 9), 1.0, 0.0)).lerp(Vector((-0.35, 1.0, 0.0)), t / 0.48)
    with K.use("KitSoft"):
        strip(K, pts, across, 0.075, s0=0.2)


def tape_reel(K):
    """The reel it came off, lying on its side with a length run out."""
    with K.use("KitSoft", 1.0):
        K.lathe("Card", (0, 0, 0), Z, [(0.036, 0.0), (0.040, 0.0), (0.040, 0.0762), (0.036, 0.0762), (0.036, 0.0)], 26)
        K.lathe("TapeSide", (0, 0, 0), Z, [(0.040, 0.0004), (0.086, 0.0004)], 40)
        K.lathe("TapeSide", (0, 0, 0), Z, [(0.086, 0.0758), (0.040, 0.0758)], 40)
        n = 40
        ring = [Vector((0.0862 * math.cos(TAU * i / n), 0.0862 * math.sin(TAU * i / n), 0.0381)) for i in range(n + 1)]
        strip(K, ring, lambda t: Z, 0.0754)
        pts = [ring[0]] + [Vector(p) for p in ((0.088, 0.05, 0.0381), (0.10, 0.13, 0.036), (0.16, 0.24, 0.026), (0.27, 0.33, 0.012), (0.42, 0.38, 0.006), (0.60, 0.37, 0.012), (0.78, 0.43, 0.005))]
        strip(K, fillet(pts, 0.05, 3), lambda t: Z.lerp(Vector((-0.45, 0.9, 0.12)), min(1.0, max(0.0, (t - 0.25) / 0.45))), 0.0754, s0=0.1)


# ------------------------------------------------------------------ the command post
def site_plan(K):
    """The plan of the site, 0.98 x 0.68 m, drawn flat in the current frame (its middle at the origin): the streets round the hole,
    the block of flats, contours down the shaft, and what the officers have added in grease pencil."""
    K.sheet("Paper", rrect(-0.49, -0.34, 0.49, 0.34), 0.0)
    z = [0.0003]
    def line(pts, w=0.0011, m="Ink", closed=False):
        P = [Vector((p[0], p[1], 0)) for p in pts] + ([Vector((pts[0][0], pts[0][1], 0))] if closed else [])
        z[0] += 0.0000002
        for a, b in zip(P, P[1:]):
            d = b - a
            if d.length < 1e-5:
                continue
            d.normalize()
            q = Vector((-d.y, d.x, 0)) * w / 2
            e = d * w * 0.3
            K.add([(v.x, v.y, z[0]) for v in (a - e - q, b + e - q, b + e + q, a - e + q)], [(0, 1, 2, 3)], m)
    def word(s, x, y, h, m="Ink", a=0.0, font="Carlito-Bold.ttf"):
        with K.at(move(x, y, 0.0004), turn(a)):
            K.text(m, s, h, font=font, edge=False, res=1, z=0.0)
    line([(-0.475, -0.325), (0.475, -0.325), (0.475, 0.325), (-0.475, 0.325)], 0.0016, closed=True)
    line([(0.215, -0.325), (0.215, -0.165), (0.475, -0.165)], 0.0014)
    # streets: kerb lines; the blocks between them with their houses
    for y in (-0.075, -0.030):
        line([(-0.475, y), (0.475, y)])
    for x in (-0.335, -0.300, 0.330, 0.365):
        line([(x, -0.075), (x, -0.325 if x < 0.2 else -0.165)])
        line([(x, -0.030), (x, 0.325)])
    for bx in range(-7, 7):
        x = bx * 0.0425 - 0.010
        if -0.29 < x < 0.17:
            line([(x, -0.088), (x + 0.040, -0.088), (x + 0.040, -0.135), (x, -0.135)], 0.0007, closed=True)
            line([(x, -0.228), (x + 0.040, -0.228), (x + 0.040, -0.182), (x, -0.182)], 0.0007, closed=True)
    # the hole: its rim and the contours down it, a broken circle each
    c = (0.085, 0.135)
    for k, r in enumerate((0.142, 0.128, 0.117, 0.104, 0.094, 0.082, 0.066, 0.048)):
        n = 56
        lp = [(c[0] + r * (1 + 0.045 * math.sin(3 * a + k) + 0.025 * math.sin(7 * a + 2 * k)) * math.cos(a), c[1] + r * (1 + 0.04 * math.cos(2 * a + k) + 0.02 * math.sin(9 * a)) * math.sin(a)) for a in [TAU * i / n for i in range(n)]]
        line(lp, 0.0017 if k == 0 else 0.0008, "Ink" if k == 0 else "InkBlue", closed=True)
    for t, x, y in (("-20", 0.085, 0.247), ("-60", 0.085, 0.222), ("-150 M", 0.085, 0.130)):
        word(t, x, y, 0.0085, "InkBlue")
    # Halloran Court: the half that stands, and the half over the hole
    line([(-0.260, 0.000), (-0.120, 0.000), (-0.120, 0.062), (-0.260, 0.062)], 0.0015, closed=True)
    for i in range(1, 6):
        line([(-0.260 + i * 0.0233, 0.000), (-0.260 + i * 0.0233, 0.062)], 0.0006)
    line([(0.075, -0.012), (0.205, -0.004), (0.200, 0.056), (0.070, 0.048)], 0.0015, closed=True)
    for i in range(1, 6):
        t = i / 6
        line([(0.075 + 0.13 * t, -0.012 + 0.008 * t), (0.070 + 0.13 * t, 0.048 + 0.008 * t)], 0.0006)
    word("HALLORAN ROAD", -0.185, -0.0525, 0.0125)
    word("HALLORAN CT.", -0.190, 0.078, 0.010)
    word("SITE PLAN", 0.345, -0.200, 0.024)
    word("LOW BANK COLLAPSE", 0.345, -0.232, 0.0135)
    word("GRAYBRIDGE FIRE & RESCUE SERVICE", 0.345, -0.254, 0.0095)
    word("SHEET 1 OF 4      1:500", 0.345, -0.296, 0.0095)
    line([(0.225, -0.275), (0.465, -0.275)], 0.0008)
    line([(-0.44, 0.215), (-0.44, 0.295)], 0.0014)
    line([(-0.452, 0.272), (-0.44, 0.297), (-0.428, 0.272)], 0.0014)
    word("N", -0.44, 0.306, 0.014)
    for i in range(5):
        line([(-0.45 + 0.04 * i, -0.300), (-0.45 + 0.04 * i, -0.290)], 0.0009)
    line([(-0.45, -0.300), (-0.29, -0.300)], 0.0012)
    word("0      20      40 M", -0.37, -0.313, 0.0075)
    # red and black grease pencil, on the clear sheet over it
    def pencil(pts, m="PencilRed", w=0.0034):
        line([(p.x, p.y) for p in fillet([(a, b, 0) for a, b in pts], 0.02, 4)], w, m)
    n = 34
    pencil([(c[0] + 0.176 * math.cos(a) * (1 + 0.02 * math.sin(3 * a)), c[1] + 0.165 * math.sin(a)) for a in [0.3 + (TAU + 0.12) * i / n for i in range(n + 1)]])
    word("NO ENTRY", -0.03, 0.292, 0.018, "PencilRed", 14, "Carlito-Bold.ttf")
    pencil([(0.145, -0.020), (0.166, 0.001)])
    pencil([(0.166, -0.021), (0.144, 0.001)])
    word("A1", 0.190, -0.018, 0.015, "PencilBlack", -5)
    pencil([(0.155, -0.012), (0.120, 0.050), (0.105, 0.110)], "PencilBlack", 0.0026)
    pencil([(0.094, 0.094), (0.105, 0.112), (0.119, 0.099)], "PencilBlack", 0.0026)
    word("4TH FLOOR", 0.028, 0.012, 0.013, "PencilRed", 6)
    pencil([(0.052, 0.018), (0.090, 0.022)], "PencilRed", 0.0024)
    pencil([(-0.055, -0.058), (0.035, -0.055), (0.036, -0.044), (-0.054, -0.047), (-0.056, -0.059)], "PencilBlack", 0.0024)
    word("R1", -0.010, -0.0665, 0.012, "PencilBlack")


def radio(K, M, up=True):
    """A portable radio with its speaker microphone's cord."""
    with K.at(M):
        K.box("PlasticBlack", (-0.030, -0.018, 0.0), (0.030, 0.018, 0.135), 0.006)
        K.box("PlasticBlack", (-0.027, -0.027, 0.005), (0.027, -0.016, 0.105), 0.005)                    # battery
        K.lathe("PlasticBlack", (0.018, 0.0, 0.135), Z, [(0.0075, 0), (0.0070, 0.02), (0.0048, 0.03), (0.0042, 0.16), (0, 0.162)], 10)
        for x in (-0.018, -0.002):
            K.lathe("PlasticBlack", (x, 0.0, 0.135), Z, [(0.0075, 0), (0.0072, 0.012), (0, 0.0125)], 10)
        K.lathe("LblOrange", (0.006, 0.010, 0.135), Z, [(0.004, 0), (0.0035, 0.004), (0, 0.0045)], 8)
        with K.at(side(1, 0.018)):
            K.sheet("Screen", rrect(-0.020, 0.088, 0.020, 0.116, 0.003), 0.0006)
            for i in range(6):
                K.box("DialBlack", (-0.018, 0.030 + 0.0065 * i, 0.0), (0.018, 0.0325 + 0.0065 * i, 0.0012), 0.0)
            for i in range(3):
                K.box("LblWhite", (-0.017 + 0.0125 * i, 0.074, 0.0), (-0.017 + 0.0125 * i + 0.009, 0.081, 0.0016), 0.0006)


def command_table(K):
    """The command post: a 1.83 m folding table, the plan of the site under a clear sheet held by clamps, two portables, a base radio
    with its microphone, a steel thermos and two cups, a clipboard, grease pencils, a torch."""
    with K.use("KitHard", 1.0):
        h = 0.74
        with K.at(top(h)):
            K.plate("TableTop", rrect(-0.915, -0.38, 0.915, 0.38, 0.055, 6), t=0.045, b=0.006, back=True)
        for sx in (1, -1):                                               # folding legs: a U each end, its brace
            x = sx * 0.62
            for y in (-0.30, 0.30):
                K.tube("SteelGrey", [(x, y, h - 0.045), (x + sx * 0.03, y, 0.020)], 0.0125, 10)
                K.lathe("Rubber", (x + sx * 0.03, y, 0.0), Z, [(0, 0), (0.017, 0.0), (0.018, 0.004), (0.016, 0.034), (0, 0.034)], 12)
            K.tube("SteelGrey", [(x + sx * 0.024, -0.30, 0.16), (x + sx * 0.024, 0.30, 0.16)], 0.010, 9)
            K.tube("SteelGrey", [(x + sx * 0.010, 0.0, 0.48), (x - sx * 0.34, 0.0, h - 0.055)], 0.008, 8)
            K.tube("SteelGrey", [(x + sx * 0.010, -0.30, 0.48), (x + sx * 0.010, 0.30, 0.48)], 0.009, 8)
        K.box("SteelGrey", (-0.70, -0.335, h - 0.075), (0.70, -0.315, h - 0.043), 0.003)
        K.box("SteelGrey", (-0.70, 0.315, h - 0.075), (0.70, 0.335, h - 0.043), 0.003)
        with K.at(top(h + 0.0010, -0.20, -0.015), turn(2.5)):
            with K.use(td=3.2):
                site_plan(K)
            with K.at(move(0, 0, 0.0)):                                 # the clear sheet's edge, taped down, and spring clamps
                for x0, y0, x1, y1 in ((-0.515, -0.365, 0.515, -0.352), (-0.515, 0.352, 0.515, 0.365), (-0.515, -0.352, -0.503, 0.352), (0.503, -0.352, 0.515, 0.352)):
                    K.sheet("ClearTape", rrect(x0, y0, x1, y1), 0.0006)
        for x, s in ((-0.66, -1), (0.24, -1), (-0.60, 1)):
            with K.at(move(x, s * 0.383, h - 0.020)):
                K.box("LblOrange", (-0.016, -0.045 if s > 0 else -0.012, 0.022), (0.016, 0.012 if s > 0 else 0.045, 0.030), 0.003)
                K.box("LblOrange", (-0.016, -0.040 if s > 0 else -0.012, -0.036), (0.016, 0.012 if s > 0 else 0.040, -0.028), 0.003)
                K.box("PlasticBlack", (-0.013, s * 0.004, -0.030), (0.013, s * 0.040, 0.024), 0.004)
        radio(K, move(0.42, 0.20, h) @ turn(-20))
        radio(K, move(0.13, -0.28, h + 0.028) @ turn(64) @ turn(90, 'X'))                                    # lying on the plan's edge
        with K.at(move(0.70, 0.13, h), turn(-158)):                                                        # the base radio
            K.box("PlasticBlack", (-0.09, -0.12, 0.006), (0.09, 0.12, 0.075), 0.007)
            for x in (-0.07, 0.07):
                for y in (-0.10, 0.10):
                    K.cyl("Rubber", (x, y, 0), (x, y, 0.008), 0.009, 8)
            with K.at(front(0.0902, 0, 0.040)):
                K.sheet("Screen", rrect(-0.055, -0.012, 0.030, 0.020, 0.003), 0.0004)
                K.lathe("PlasticBlack", (0.075, 0.004, 0), Z, [(0.018, 0), (0.0165, 0.014), (0, 0.015)], 18)
                for i in range(5):
                    K.box("LblWhite", (-0.055 + 0.0175 * i, -0.027, 0), (-0.055 + 0.0175 * i + 0.013, -0.019, 0.002), 0.0008)
            K.box("PlasticBlack", (0.155, 0.02, 0.0), (0.205, 0.095, 0.030), 0.010)                          # its fist microphone
            coil = [Vector((0.092, 0.05, 0.022)), Vector((0.11, 0.055, 0.012))]
            for i in range(60):
                a = TAU * i / 6
                t = i / 59
                coil.append(Vector((0.115 + 0.10 * math.sin(t * PI), -0.02 - 0.075 * math.cos(t * PI) * -1.0 - 0.03, 0.0085)) + Vector((0.004 * math.cos(a), 0.004 * math.cos(a), 0.0055 * math.sin(a))))
            K.tube("PlasticBlack", coil[2:], 0.0017, 5)
        with K.at(move(0.66, -0.20, h)):                                                                     # thermos and cups
            K.lathe("Stainless", (0, 0, 0), Z, [(0, 0), (0.042, 0.0), (0.045, 0.004), (0.045, 0.215), (0.041, 0.232), (0.037, 0.240)], 30)
            K.lathe("PlasticBlack", (0, 0, 0.238), Z, [(0.037, 0), (0.039, 0.002), (0.039, 0.030), (0.036, 0.034), (0, 0.034)], 30)
            K.lathe("Stainless", (0, 0, 0.270), Z, [(0.034, 0), (0.036, 0.003), (0.034, 0.045), (0.031, 0.050), (0, 0.050)], 28)
            K.tube("PlasticBlack", [(0.040, 0, 0.205), (0.078, 0, 0.200), (0.078, 0, 0.075), (0.043, 0, 0.065)], 0.008, 8, bend=0.02, sy=1.4)
            for x, y in ((-0.115, 0.03), (-0.065, -0.085)):
                K.lathe("Paper", (x, y, 0), Z, [(0, 0.004), (0.027, 0.004), (0.028, 0), (0.038, 0.088), (0.0395, 0.090), (0.0395, 0.093), (0.0365, 0.092), (0.032, 0.040)], 22)
                K.lathe("Coffee", (x, y, 0), Z, [(0.0335, 0.050), (0, 0.050)], 22)
        with K.at(move(-0.80, -0.10, h), turn(12)):                                                          # clipboard
            with K.at(top(0.005)):
                K.plate("Board", rrect(-0.115, -0.16, 0.115, 0.16, 0.012), t=0.004, b=0.001)
            K.sheet("Paper", rrect(-0.105, -0.150, 0.105, 0.130), 0.0056)
            for i in range(13):
                K.sheet("Ink", rrect(-0.092, 0.095 - 0.0175 * i, 0.092, 0.0957 - 0.0175 * i), 0.0058)
            for i in range(6):
                with K.at(move(-0.03 - 0.006 * (i % 3), 0.0985 - 0.0175 * i, 0.0059)):
                    K.text("InkBlue", ("04:12  R1 IN ATTENDANCE", "04:18  EDGE SOFT TO 6 M", "04:25  LIGHTS UP", "04:31  ENG. WALKED IT", "04:40  LINE TEAM?", "04:52  VOICE, 4TH FLOOR")[i], 0.0082, font="Carlito-Bold.ttf", edge=False, res=1, z=0.0)
            K.box("Steel", (-0.05, 0.128, 0.005), (0.05, 0.158, 0.014), 0.003)
        for i, (x, y, a, m) in enumerate(((0.285, 0.03, 24, "PencilRed"), (0.300, -0.03, 41, "PencilBlack"))):
            with K.at(move(x, y, h + 0.0068), turn(a)):
                K.lathe(m, (-0.07, 0, 0), X, [(0, 0), (0.0055, 0.0), (0.0058, 0.004), (0.0058, 0.115), (0.0015, 0.135), (0, 0.137)], 9)
        with K.at(move(0.47, -0.06, h + 0.021), turn(78)):                                                   # a torch, off
            K.lathe("PlasticBlack", (-0.10, 0, 0), X, [(0, 0), (0.014, 0.0), (0.015, 0.004), (0.015, 0.125), (0.021, 0.145), (0.021, 0.175), (0.019, 0.177), (0.018, 0.168), (0, 0.165)], 18)


# ------------------------------------------------------------------ rope rescue
def bag(mat, rope, num, seed):
    def fn(K):
        K.rng.seed(seed)
        with K.use("KitSoft", 1.2):
            V.rope_bag(K, Matrix.Identity(4), mat, 0.55, 0.135, rope, num)
            # the working end has been pulled: a loose heap of rope at its foot
            rg = K.rng
            pts = [Vector((0.150, 0.075, 0.286)), Vector((0.165, 0.080, 0.12)), Vector((0.20, 0.09, 0.012))]
            for i in range(46):
                a = 0.3 + i * 0.62
                r = 0.085 + 0.045 * math.sin(i * 0.53 + seed) + rg.uniform(-0.010, 0.010)
                pts.append(Vector((0.315 + r * math.cos(a) * 1.25, 0.08 + r * math.sin(a), 0.0058 + 0.0085 * (i // 10) * (0.55 + 0.45 * math.sin(i * 1.3)) + rg.uniform(0, 0.003))))
            pts += [Vector((0.50, 0.16, 0.0058)), Vector((0.62, 0.13, 0.0058)), Vector((0.71, 0.18, 0.0058))]
            K.tube(rope, fillet(pts, 0.06, 2), 0.0056, 7)
    return fn


def edge_roller(K):
    """An edge roller over a right-angled edge (the origin on the edge itself, the drop towards +X): two cheek frames with three rollers
    each, hinged together by quick links, so the rope runs over the lip without touching it."""
    with K.use("KitHard", 1.6):
        def module(M):
            with K.at(M):
                for s in (1, -1):
                    with K.at(L.frame((0, s * 0.086, 0), X, Z, -Y)):
                        V.slab(K, "Alu", V.P2([(-0.115, 0.0), (0.115, 0.0), (0.125, 0.030), (0.085, 0.088), (-0.085, 0.088), (-0.125, 0.030)], 0.016, 4),
                               [circle(0.0, 0.030, 0.012, 14), circle(-0.108, 0.027, 0.0072, 12), circle(0.108, 0.027, 0.0072, 12)], 0.008, 0.0015)
                for x in (-0.066, 0.066):
                    K.lathe("SteelBright", (x, -0.076, 0.046), Y, [(0, 0), (0.0245, 0.0), (0.0260, 0.004), (0.0225, 0.040), (0.0210, 0.076), (0.0225, 0.112), (0.0260, 0.148), (0.0245, 0.152), (0, 0.152)], 22)
                    K.cyl("Steel", (x, -0.098, 0.046), (x, 0.098, 0.046), 0.0055, 8, 0.001)
                    for s in (1, -1):
                        K.bolt("Steel", (x, s * 0.090, 0.046), (0, s, 0), 0.0105, 0.007)
                for s in (1, -1):                                              # upright side rollers keep the rope off the cheeks
                    K.lathe("SteelBright", (0, s * 0.066, 0.052), Z, [(0, 0), (0.013, 0.0), (0.0145, 0.004), (0.0145, 0.050), (0.013, 0.054), (0, 0.054)], 14)
        module(move(-0.140, 0, 0.0))
        module(move(0.0, 0, -0.140) @ turn(90, 'Y'))
        for s in (1, -1):                                                      # the links across the corner
            K.tube("Steel", [(-0.032, s * 0.103, 0.027), (0.020, s * 0.103, 0.022), (0.027, s * 0.103, -0.032), (-0.022, s * 0.103, -0.010)], 0.0042, 8, closed=True, bend=0.012)
        # a sling from the back of it to its own anchor
        with K.use("KitSoft"):
            for s in (1, -1):
                V.carabiner(K, move(-0.285, s * 0.050, 0.020) @ turn(90) @ turn(12 * s), "AluRed")
                K.sweep("WebRed", [(-0.335, s * 0.050, 0.020), (-0.52, s * 0.030, 0.0035), (-0.75, 0.004 * s, 0.0035), (-0.95, s * 0.006, 0.0035)], [(-0.010, -0.0012), (0.010, -0.0012), (0.010, 0.0012), (-0.010, 0.0012)], up=(0, 1, 0))


def stretcher(K):
    """A rescue stretcher basket standing ready on the ground, 2.13 m (the one that hangs is in td_fire_stretcher.py): a moulded shell in a tube frame with hand holes, runners, a foam pad, four straps, a foot plate, and
    its bridle laid in it."""
    with K.use("KitHard", 1.0), K.at(move(0, 0, 0.205)):
        n, m = 40, 18
        def half(t):                                  # half the width and the depth along its length, the head at t = 0
            w = 0.305 - 0.055 * max(0.0, (t - 0.42) / 0.58)
            e = 0.14
            k = 1.0
            if t < e:
                k = math.sqrt(max(0.0, 1 - ((e - t) / e) ** 2.4))
            if t > 1 - e:
                k = math.sqrt(max(0.0, 1 - ((t - 1 + e) / e) ** 2.4))
            return w * (0.42 + 0.58 * k), 0.185 * (0.12 + 0.88 * k ** 0.8)
        def ring(t, off):
            w, d = half(t)
            row = []
            for i in range(m + 1):
                a = PI * i / m
                c, s = math.cos(a), math.sin(a)
                rib = 0.004 * (1 if (int(t * 30) % 5 == 0) else 0) * abs(s)
                row.append((-1.065 + 2.13 * t, (w - off) * math.copysign(abs(c) ** 0.60, c), -(d - off - rib) * abs(s) ** 0.55 + 0.0))
            return row
        ts = [0.0, 0.012, 0.03, 0.06, 0.10, 0.14] + [0.14 + 0.72 * i / 26 for i in range(1, 26)] + [0.86, 0.90, 0.94, 0.97, 0.988, 1.0]
        K.loft("LitterOrange", [ring(t, 0.0) for t in ts], closed=False, caps=(False, False), flip=True)
        K.loft("LitterOrange", [ring(t, 0.006) for t in ts], closed=False, caps=(False, False))
        edge = [Vector(ring(t, 0.0)[0]) for t in ts] + [Vector(ring(t, 0.0)[-1]) for t in ts[::-1]]
        K.tube("LadderAlu", fillet(edge, 0.05, 2, True), 0.0125, 9, closed=True)
        for t in (0.20, 0.40, 0.60, 0.80):
            K.tube("LadderAlu", [Vector(p) + Vector((0, 0, -0.006)) for p in ring(t, -0.004)], 0.0085, 8)
        for s in (1, -1):                                                    # runners it is dragged on
            K.tube("LadderAlu", [(-0.92, s * 0.15, -0.150), (-0.80, s * 0.15, -0.193), (0.80, s * 0.13, -0.193), (0.92, s * 0.13, -0.150)], 0.0105, 8, bend=0.08)
            for t in (0.13, 0.32, 0.50, 0.68, 0.86):                          # hand holes: dark slots with a rolled edge
                w, d = half(t)
                x = -1.065 + 2.13 * t
                with K.at(side(s, w * 0.985, x, -0.062)):
                    K.tube("LitterOrange", [(p[0], p[1], 0.002) for p in rrect(-0.075, -0.018, 0.075, 0.018, 0.018, 3)], 0.006, 6, closed=True)
                    K.sheet("Undercoat", rrect(-0.072, -0.016, 0.072, 0.016, 0.015, 3), 0.0025)
        with K.use(td=1.5):
            for s in (1, -1):
                with K.at(side(s, 0.3075, -0.245, -0.110)):
                    K.text("Ink", "GRAYBRIDGE FRS", 0.034, z=0.0012, space=1.05)
    with K.use("KitSoft", 1.0), K.at(move(0, 0, 0.205)):
        vs = []
        K.box("PadBlue", (-0.86, -0.205, -0.170), (0.80, 0.205, -0.135), 0.014)
        for x in (-0.62, -0.18, 0.26, 0.66):
            w = half((x + 1.065) / 2.13)[0]
            K.sweep("WebRed", [(x, -w - 0.014, -0.012), (x, -w + 0.010, 0.016), (x + 0.01, -0.17, -0.105), (x - 0.01, 0.0, -0.122), (x + 0.01, 0.16, -0.108), (x, w - 0.010, 0.016), (x, w + 0.014, -0.012)], BAND, up=(1, 0, 0))
            K.box("PlasticBlack", (x - 0.030, 0.020, -0.124), (x + 0.030, 0.085, -0.106), 0.004)
        br = [(-0.80, 0.24, 0.018), (-0.52, 0.16, -0.09), (-0.24, 0.02, -0.108), (0.05, 0.05, -0.110), (0.24, -0.05, -0.108), (0.02, -0.10, -0.108), (-0.26, -0.05, -0.106), (-0.54, -0.15, -0.09), (-0.80, -0.24, 0.018)]
        K.tube("RopeWhite", fillet(br, 0.12, 4), 0.0056, 7)
        K.tube("RopeWhite", fillet([(0.78, 0.21, 0.018), (0.50, 0.12, -0.095), (0.18, 0.0, -0.098), (0.50, -0.11, -0.095), (0.78, -0.21, 0.018)], 0.10, 4), 0.0056, 7)
        for x, y in ((-0.80, 0.262), (-0.80, -0.262), (0.78, 0.232), (0.78, -0.232)):
            V.carabiner(K, move(x, y * 1.045, -0.010) @ turn(90, 'X'), "Alu")
        V.carabiner(K, move(0.16, -0.03, -0.100) @ turn(30), "AluRed", 1.2)


def tripod(K):
    """A rescue tripod set up over nothing yet, 2.4 m: telescopic aluminium legs with their pins, a cast head with a pulley, a strap round its feet."""
    with K.use("KitHard", 1.0):
        zh = 2.32
        ft = []
        for k in range(3):
            a = math.radians(90 + 120 * k)
            d = Vector((math.cos(a), math.sin(a), 0))
            t, f = d * 0.075 + Z * (zh - 0.02), d * 0.86 + Z * 0.05
            u = (f - t).normalized()
            m = t + (f - t) * 0.56
            K.cyl("LadderAlu", t, m, 0.0300, 18, 0.002)
            K.cyl("Alu", m - u * 0.02, f, 0.0235, 16, 0.002)
            K.lathe("PlasticBlack", m - u * 0.045, u, [(0.030, 0), (0.0365, 0.004), (0.0365, 0.060), (0.0245, 0.064)], 18)
            q = u.cross(Z).normalized()
            K.cyl("Steel", m - u * 0.015 - q * 0.055, m - u * 0.015 + q * 0.050, 0.0055, 8, 0.001)
            K.tube("Steel", [m - u * 0.015 + q * 0.050, m - u * 0.015 + q * 0.068, m + u * 0.02 + q * 0.066], 0.003, 6, bend=0.008)
            for i in range(9):                                                   # the inner leg's pin holes
                p = m + (f - m) * (0.14 + 0.085 * i)
                for s in (1, -1):
                    K.lathe("Undercoat", p + q * s * 0.0236, q * s, [(0.0055, 0), (0, 0.0002)], 9)
            K.lathe("Rubber", d * 0.875, Z, [(0, 0), (0.062, 0.0), (0.066, 0.006), (0.060, 0.016), (0.022, 0.026), (0.018, 0.052), (0, 0.055)], 22)
            K.box("Alu", t - Vector((0.032, 0.032, 0.03)), t + Vector((0.032, 0.032, 0.05)), 0.006, rot=Matrix.Rotation(a, 3, 'Z'))
            K.cyl("Steel", t - q * 0.045 + Z * 0.01, t + q * 0.045 + Z * 0.01, 0.0065, 8, 0.001)
            ft.append(d * 0.80 + Z * 0.115)
        K.lathe("AluRed", (0, 0, zh - 0.035), Z, [(0, 0), (0.070, 0.0), (0.086, 0.010), (0.090, 0.040), (0.076, 0.062), (0.030, 0.070), (0, 0.070)], 26)
        for k in range(3):
            a = math.radians(30 + 120 * k)
            c = Vector((math.cos(a), math.sin(a), 0)) * 0.060 + Z * (zh - 0.055)
            K.tube("Steel", [c + Vector((0.018 * math.cos(a) * math.cos(b), 0.018 * math.sin(a) * math.cos(b), 0.020 * math.sin(b))) for b in [TAU * i / 14 for i in range(14)]], 0.0050, 7, closed=True)
        # a rescue pulley under the head with a rope through it, coming down to a carabiner
        V.carabiner(K, move(0.030, 0.052, zh - 0.125) @ turn(60) @ turn(90, 'X'), "Steel", 1.0)
        for s in (1, -1):
            with K.at(L.frame((0.030, 0.052, zh - 0.235), turn(60) @ X, Z, turn(60) @ -Y)):
                with K.at(move(0, 0, s * 0.013)):
                    V.slab(K, "AluRed", V.P2([(-0.030, -0.030), (0.030, -0.030), (0.016, 0.055), (-0.016, 0.055)], 0.014, 4), [circle(0, 0.040, 0.009, 12)], 0.004, 0.001)
        q = turn(60).to_3x3() @ -Y
        K.lathe("SteelBright", Vector((0.030, 0.052, zh - 0.240)) - q * 0.010, q, [(0, 0), (0.026, 0.0), (0.020, 0.010), (0.026, 0.020), (0, 0.020)], 22)
    with K.use("KitSoft"):
        o = Vector((0.030, 0.052, zh - 0.240))
        d = turn(60).to_3x3() @ X
        arc_ = [o + d * 0.0255 * math.cos(a) + Z * 0.0255 * math.sin(a) for a in [PI * i / 8 for i in range(9)]]
        K.tube("RopeWhite", [o + d * 0.0255 + Z * -1.22] + arc_ + [o - d * 0.0255 + Z * -0.6, o - d * 0.030 + Z * -1.35, o - d * 0.10 + Z * -2.03, o - d * 0.26 + Vector((0.03, 0.02, -2.068)), o - d * 0.52 + Vector((0.10, -0.03, -2.072)), o - d * 0.70 + Vector((0.02, 0.10, -2.072))], 0.0056, 7)
        c = o + d * 0.0255 + Z * -1.27
        K.tube("RopeWhite", [c + Z * 0.06, c + Z * 0.02 + d * 0.014, c - Z * 0.015 + d * 0.010, c - Z * 0.018 - d * 0.010, c + Z * 0.02 - d * 0.014, c + Z * 0.055], 0.0056, 7, closed=True, bend=0.012)
        for i in range(4):
            K.lathe("RopeWhite", c + Z * (0.050 + 0.0112 * i), Z, [(0.0085, -0.0055), (0.0130, 0.0), (0.0085, 0.0055)], 10)
        V.carabiner(K, Matrix.Translation(c - Z * 0.060) @ turn(60) @ turn(90, 'X'), "AluRed", 1.1)
        for i in range(3):                                                       # the strap that keeps its feet from walking
            a, b = ft[i], ft[(i + 1) % 3]
            m = (a + b) / 2 - Z * 0.035
            K.sweep("WebYellow", [a, a.lerp(m, 0.5) - Z * 0.008, m, b.lerp(m, 0.5) - Z * 0.008, b], [(-0.012, -0.0012), (0.012, -0.0012), (0.012, 0.0012), (-0.012, 0.0012)], up=(0, 0, 1))


def helmets(K):
    """Three helmets set down together: white with its band for the officer, yellow for the two firefighters."""
    with K.use("KitHard", 1.6):
        V.helmet(K, move(-0.19, 0.07, 0.044) @ turn(35), "HelmetYellow", "4")
        V.helmet(K, move(0.18, 0.10, 0.044) @ turn(-48), "HelmetYellow", "7")
        V.helmet(K, move(0.02, -0.235, 0.044) @ turn(-100), "HelmetWhite", "1")


def helmet(K):
    with K.use("KitHard", 1.6):
        V.helmet(K, move(0, 0, 0.044), "HelmetYellow", "4")


# ------------------------------------------------------------------ hose on the road
def coupling(K, p, d, r):
    """An instantaneous coupling closed at p along d: the female barrel with its two sprung lugs, the male tail in it, each hose bound on with wire."""
    d = Vector(d).normalized()
    p = Vector(p)
    bind = lambda a: [q for i in range(9) for q in ((r * 1.13, r * (a + 0.09 * i)), (r * 1.19, r * (a + 0.09 * i + 0.045)))]
    K.lathe("CouplingAlu", p, d, [(r * 1.10, 0.0), (r * 1.44, 0.0), (r * 1.50, r * 0.05), (r * 1.50, r * 0.42), (r * 1.42, r * 0.48), (r * 1.42, r * 0.95), (r * 1.50, r * 1.02), (r * 1.50, r * 1.30), (r * 1.42, r * 1.38), (r * 1.24, r * 1.52)] + bind(1.58) + [(r * 1.02, r * 2.46)], 28)
    K.lathe("CouplingAlu", p, -d, [(r * 1.10, -r * 0.02), (r * 1.30, 0.0), (r * 1.30, r * 0.22), (r * 1.38, r * 0.26), (r * 1.38, r * 0.40), (r * 1.22, r * 0.46)] + bind(0.52) + [(r * 1.02, r * 1.40)], 28)
    u = Vector((-d.y, d.x, 0)).normalized()
    for s in (1, -1):
        c = p + d * r * 0.72 + u * s * r * 1.36
        K.lathe("CouplingAlu", c, u * s, [(r * 0.36, 0), (r * 0.36, r * 0.20), (r * 0.30, r * 0.26), (r * 0.15, r * 0.26), (r * 0.15, r * 0.44), (r * 0.30, r * 0.46), (r * 0.30, r * 0.60), (r * 0.24, r * 0.66), (0, r * 0.66)], 14)


def hose_line(mat, r, pts, joints, seg, wob):
    """A charged line lying on the road: round, flattened a little by its own weight, not quite straight anywhere."""
    def fn(K):
        with K.use("KitSoft", 1.0):
            P = fillet([(x, y, r * 0.93) for x, y in pts], max(0.45, r * 9), 7)
            Q, step = [], r * 2.6
            for a, b in zip(P, P[1:]):
                k = max(1, int((b - a).length / step))
                Q += [a.lerp(b, i / k) for i in range(k)]
            Q.append(P[-1])
            for i, p in enumerate(Q[1:-1], 1):
                t = (Q[min(i + 1, len(Q) - 1)] - Q[i - 1]).normalized()
                p += Vector((-t.y, t.x, 0)) * wob * (math.sin(i * 0.21 + r * 90) + 0.5 * math.sin(i * 0.57))
            prof = []
            for i in range(seg):
                a = TAU * i / seg
                y = math.sin(a) * r
                prof.append((max(y, -r * 0.90) * 0.98, -math.cos(a) * r * 1.03))
            K.sweep(mat, Q, prof, False, True, up=(0, 0, 1), rad=[1.0 + 0.012 * math.sin(i * 1.7) for i in range(len(Q))])
        with K.use("KitHard", 1.5):
            for j in joints:
                i = max(1, min(len(Q) - 2, int(j * (len(Q) - 1))))
                d = Q[i + 1] - Q[i - 1]
                coupling(K, Q[i] + Z * r * 0.32, d, r)
        return Q
    return fn


def attack_line(K):
    """The end of a 45 mm line in two loose bends, its nozzle on the road."""
    pts = [(-2.0, 0.55), (-1.15, 0.62), (-0.55, 0.05), (0.25, -0.35), (0.95, 0.10), (0.65, 0.75), (-0.10, 0.70), (0.10, 0.10), (0.80, -0.55), (1.55, -0.50)]
    Q = hose_line("HoseBlue", 0.0245, pts, (0.22,), 12, 0.010)(K)
    with K.use("KitHard", 1.5):
        d = (Q[-1] - Q[-3]).normalized()
        coupling(K, Q[-1] + Z * 0.010, d, 0.0245)
    M = L.frame(Q[-1] + d * 0.075 + Z * 0.020, d, Z.cross(d), Z)
    V.nozzle(K, M @ turn(84, 'X'))


BUILD = {
    "SM_Rescue_Floodlight": floodlight, "SM_Rescue_LightTower": light_tower, "SM_Rescue_Cone": cone, "SM_Rescue_Barrier": barrier,
    "SM_Rescue_TapePost": tape_post, "SM_Rescue_Tape_A": tape_run(0), "SM_Rescue_Tape_B": tape_run(1), "SM_Rescue_Tape_C": tape_run(2),
    "SM_Rescue_TapeTail": tape_tail, "SM_Rescue_TapeReel": tape_reel, "SM_Rescue_CommandTable": command_table,
    "SM_Rescue_RopeBag_Red": bag("BagRed", "RopeWhite", "1", 5), "SM_Rescue_RopeBag_Blue": bag("BagBlue", "RopeBlue", "2", 8), "SM_Rescue_RopeBag_Yellow": bag("BagYellow", "RopeRed", "3", 13),
    "SM_Rescue_EdgeRoller": edge_roller, "SM_Rescue_Stretcher_Ground": stretcher, "SM_Rescue_Tripod": tripod, "SM_Rescue_Helmets": helmets, "SM_Rescue_Helmet": helmet,
    "SM_Rescue_HoseSupply": hose_line("HoseYellow", 0.046, [(-4.0, 0.15), (-2.6, 0.30), (-1.2, -0.10), (0.4, -0.22), (1.8, 0.22), (3.0, 0.10), (4.0, 0.0)], (0.56,), 16, 0.012),
    "SM_Rescue_HoseLine": hose_line("HoseRed", 0.0335, [(-4.0, 0.0), (-2.9, -0.25), (-1.6, 0.30), (-0.2, 0.05), (1.1, -0.35), (2.4, 0.25), (4.0, 0.0)], (0.31,), 12, 0.012),
    "SM_Rescue_HoseNozzle": attack_line,
}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {"KitHard": 4096, "KitSoft": 4096}
OFFSET = {n: ((i % 5) * 14.0 - 28.0, (i // 5) * 12.0 - 24.0, 0.0) for i, n in enumerate(BUILD)}     # apart from each other while they bake
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _h in (("Floodlight", 3.4, 1.3), ("LightTower", 9.5, 3.4), ("Cone", 1.3, 0.35), ("Barrier", 3.2, 0.6), ("TapePost", 1.6, 0.6), ("CommandTable", 2.4, 0.75), ("RopeBag_Red", 1.3, 0.25),
                   ("EdgeRoller", 0.9, 0.0), ("Stretcher_Ground", 2.8, 0.12), ("Tripod", 3.4, 1.2), ("Helmets", 1.0, 0.08), ("HoseSupply", 4.0, 0.1), ("HoseNozzle", 3.0, 0.05), ("TapeReel", 1.0, 0.1), ("Tape_B", 3.0, 0.9), ("RopeBag_Blue", 1.3, 0.25)):
    _o = Vector(OFFSET["SM_Rescue_" + _n]) + (Vector((1.5, 0, 0)) if _n.startswith("Tape_") else Vector())
    VIEWS[_n] = (tuple(_o + Vector((_d * 0.72, -_d * 0.62, _h + _d * 0.30))), tuple(_o + Vector((0, 0, _h))), 40)
for _n, _o, _d, _h in (("TowerBase", "LightTower", 3.6, 0.9), ("TowerTop", "LightTower", 3.2, 6.9), ("FloodTop", "Floodlight", 1.9, 2.25), ("TripodTop", "Tripod", 1.5, 2.05)):
    _p = Vector(OFFSET["SM_Rescue_" + _o])
    VIEWS[_n] = (tuple(_p + Vector((_d * (0.80 if _n != "TowerBase" else -0.75), -_d * 0.60, _h + _d * 0.10))), tuple(_p + Vector((0, 0, _h))), 40)
VIEWS["Plan"] = (tuple(Vector(OFFSET["SM_Rescue_CommandTable"]) + Vector((-0.1, -0.75, 1.42))), tuple(Vector(OFFSET["SM_Rescue_CommandTable"]) + Vector((-0.02, 0.0, 0.74))), 30)


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        K.fs = [q if q.startswith("Kit") else "KitHard" for q in K.fs]        # parts borrowed from the engine's script name its sets
        out.append((n, K))
        counts[n] = sum(len(f) - 2 for f in K.f)
    return out, counts


def arrange(obs):
    for o in obs:
        n = max((m for m in MESHES if o.name.startswith(m)), key=len, default=None)
        if n:
            o.location = OFFSET[n]


def sockets():
    return {"SM_Rescue_Floodlight": {"Light_L": (0.05, 0.215, 2.37, 9.0), "Light_R": (0.05, -0.215, 2.37, -12.0)},
            "SM_Rescue_LightTower": {"Light_1": (0.90, 0.74, 7.18, 15.0), "Light_2": (0.90, 0.27, 7.18, 5.0), "Light_3": (0.90, -0.27, 7.18, -4.0), "Light_4": (0.90, -0.74, 7.18, -14.0)}}


def hulls(name):
    b = {"SM_Rescue_Floodlight": [((-0.05, -0.05, 0.0), (0.05, 0.05, 2.1)), ((-0.08, -0.42, 2.1), (0.08, 0.42, 2.52)), ((-0.35, -0.55, 0.0), (0.60, 0.55, 0.12))],
         "SM_Rescue_LightTower": [((-0.86, -0.50, 0.40), (0.62, 0.50, 1.40)), ((0.70, -0.14, 0.40), (0.90, 0.14, 7.0)), ((0.90, -0.12, 0.38), (2.10, 0.12, 0.52)), ((-0.48, 0.55, 0.0), (0.28, 0.78, 0.70)), ((-0.48, -0.78, 0.0), (0.28, -0.55, 0.70)),
                                  ((0.86, 0.46, 0.0), (0.94, 1.12, 0.80)), ((0.86, -1.12, 0.0), (0.94, -0.46, 0.80)), ((-0.94, 0.46, 0.0), (-0.86, 1.12, 0.80)), ((-0.94, -1.12, 0.0), (-0.86, -0.46, 0.80))],
         "SM_Rescue_Cone": [((-0.178, -0.178, 0.0), (0.178, 0.178, 0.04)), ((-0.075, -0.075, 0.04), (0.075, 0.075, 0.70))],
         "SM_Rescue_Barrier": [((-1.12, -0.02, 0.17), (1.12, 0.02, 1.12)), ((-0.81, -0.30, 0.0), (-0.75, 0.30, 0.02)), ((0.75, -0.30, 0.0), (0.81, 0.30, 0.02))],
         "SM_Rescue_TapePost": [((-0.15, -0.15, 0.0), (0.15, 0.15, 0.06)), ((-0.02, -0.02, 0.06), (0.02, 0.02, 1.08))],
         "SM_Rescue_CommandTable": [((-0.915, -0.38, 0.69), (0.915, 0.38, 0.745)), ((0.55, -0.32, 0.0), (0.68, 0.32, 0.69)), ((-0.68, -0.32, 0.0), (-0.55, 0.32, 0.69)), ((0.59, -0.27, 0.745), (0.74, -0.13, 1.06)), ((0.58, 0.02, 0.745), (0.82, 0.26, 0.82))],
         "SM_Rescue_RopeBag_Red": [((-0.13, -0.13, 0.0), (0.13, 0.13, 0.55))], "SM_Rescue_RopeBag_Blue": [((-0.13, -0.13, 0.0), (0.13, 0.13, 0.55))], "SM_Rescue_RopeBag_Yellow": [((-0.13, -0.13, 0.0), (0.13, 0.13, 0.55))],
         "SM_Rescue_EdgeRoller": [((-0.26, -0.10, 0.0), (-0.01, 0.10, 0.10)), ((0.0, -0.10, -0.26), (0.10, 0.10, -0.01))],
         "SM_Rescue_Stretcher_Ground": [((-1.06, -0.31, 0.0), (1.06, 0.31, 0.22))],
         "SM_Rescue_Tripod": [((-0.09, -0.09, 2.2), (0.09, 0.09, 2.42))],
         "SM_Rescue_Helmets": [((-0.35, -0.38, 0.0), (0.35, 0.28, 0.16))], "SM_Rescue_Helmet": [((-0.20, -0.17, 0.0), (0.18, 0.17, 0.165))],
         "SM_Rescue_TapeReel": [((-0.086, -0.086, 0.0), (0.086, 0.086, 0.077))]}.get(name, [])
    if name == "SM_Rescue_Tripod":
        for k in range(3):
            a = math.radians(90 + 120 * k)
            d, q = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 0.03
            t, f = d * 0.075 + Z * 2.3, d * 0.86
            b.append([t + q + d * 0.03, t - q + d * 0.03, t + q - d * 0.03, t - q - d * 0.03, f + q + d * 0.03, f - q + d * 0.03, f + q - d * 0.03, f - q - d * 0.03])
    return b


def review():
    """Where the pieces stand in the review level (Blender metres and degrees), round the engine's nose and left side."""
    out = [dict(mesh="SM_Rescue_Floodlight", at=(6.6, 2.6, 0), yaw=205), dict(mesh="SM_Rescue_LightTower", at=(-7.5, 5.8, 0), yaw=-32), dict(mesh="SM_Rescue_CommandTable", at=(5.2, 4.9, 0), yaw=8),
           dict(mesh="SM_Rescue_Stretcher_Ground", at=(1.6, 3.6, 0), yaw=12), dict(mesh="SM_Rescue_Tripod", at=(8.4, -2.6, 0), yaw=0), dict(mesh="SM_Rescue_Helmets", at=(3.2, 3.9, 0), yaw=30),
           dict(mesh="SM_Rescue_RopeBag_Red", at=(0.1, 3.3, 0), yaw=20), dict(mesh="SM_Rescue_RopeBag_Blue", at=(-0.6, 3.9, 0), yaw=-60), dict(mesh="SM_Rescue_RopeBag_Yellow", at=(-0.5, 2.9, 0), yaw=100),
           dict(mesh="SM_Rescue_HoseSupply", at=(-2.0, 7.4, 0), yaw=4), dict(mesh="SM_Rescue_HoseLine", at=(-1.0, 6.2, 0), yaw=-7), dict(mesh="SM_Rescue_HoseNozzle", at=(5.0, 7.3, 0), yaw=0), dict(mesh="SM_Rescue_TapeReel", at=(7.2, 4.2, 0), yaw=40)]
    out += [dict(mesh="SM_Rescue_Cone", at=(x, y, 0), yaw=w, name="Cone_%d" % i) for i, (x, y, w) in enumerate(((7.6, 1.2, 10), (7.9, -0.6, 47), (9.4, 3.0, 80), (-5.9, 1.9, 5), (-6.2, -1.6, 33)))]
    out += [dict(mesh="SM_Rescue_Barrier", at=(10.6, 1.0 - 2.32 * i, 0), yaw=90 + (0, 3, -4)[i], name="Barrier_%d" % i) for i in range(3)]
    for i in range(4):
        out.append(dict(mesh="SM_Rescue_TapePost", at=(3.2 + 3.0 * i, 9.2, 0), yaw=70 * i, name="Post_%d" % i))
        out.append(dict(mesh="SM_Rescue_" + ("Tape_A", "Tape_B", "Tape_C", "TapeTail")[i], at=(3.2 + 3.0 * i, 9.2, 0), yaw=0, name="Tape_%d" % i))
    return out


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm})}))
