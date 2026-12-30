# ==========================================================================
#  THE DROP  -  Layer 2's camps, built like the fire service's kit and aged and baked with it (Blender 5.3)
#  The looters' camp on Dalton Street, 90 m down. It takes the places of the first, plain props under their own names, with their
#  origins and sizes, so the level and the C++ keep finding them:
#    SM_L2_Holdall       a black nylon holdall, slumped, its zip half open on what is in it
#    SM_L2_CoolBox       a blue picnic cool box, scuffed white lid, its handle down (its top stays flat: the diary lies on it)
#    SM_L2_Chair         a folding camping chair with a sagging canvas seat
#    SM_L2_Generator     a small yellow frame generator that has been carried down here on ropes
#    SM_L2_WorkLight     a tripod with two LED heads (their faces keep the slot M_L2_LED)
#    SM_L2_BoltCutters   900 mm
#  and what people leave round themselves when they sleep where they steal:
#    SM_L2_Haul          a bread crate with bottles and cartons, a cash till on its side, a bundle of copper pipe, a coil of cable
#    SM_L2_Bedroll       a sleeping bag on flattened cardboard, a rolled jacket for a pillow
#    SM_L2_Kitchen       a camping stove with its pan, a mug, tins, a water bottle, crushed cans, cigarette ends
#    SM_L2_JerryCan      the generator's fuel
#    SM_L2_TinBox        the tin Michael Doyle kept his diary in, open on the cool box
#    SM_L2_GroundSheet   a blue sheet, trodden into the dust
#  The crew's own camp (Camp/TDCamp, Inventory/TDWorkbenchActor) and the radio's two ends (Radio/TDRadioStations), again under the
#  names and with the origins the C++ expects: SM_TD_Camp_KitBag, _Lantern, _Workbench, SM_TD_Radio_Relay, _Base.
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- looters        bakes and exports them (sets L2Kit and CrewKit)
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
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, frame, front, move, rear, rrect, side, top, turn  # noqa: E402

SURF = dict(SITE.SURF)
SURF.update({       # colour (linear), roughness, metallic, kind, film, dust, edge: everything down here wears the collapse's pale dust
    "Nylon": ((0.020, 0.021, 0.024), 0.62, 0.0, "cloth", 0.30, 0.85, 0.5),
    "NylonIn": ((0.012, 0.012, 0.013), 0.80, 0.0, "cloth", 0.0, 0.30, 0.0),
    "ZipTape": ((0.030, 0.030, 0.032), 0.55, 0.0, "cloth", 0.2, 0.5, 0.0),
    "CoolBlue": ((0.020, 0.090, 0.270), 0.46, 0.0, "scuffed_", 0.45, 0.70, 0.8),
    "CoolWhite": ((0.58, 0.575, 0.54), 0.48, 0.0, "plastic", 0.45, 0.70, 0.7),
    "Canvas": ((0.085, 0.110, 0.060), 0.88, 0.0, "cloth", 0.35, 0.70, 0.5),
    "TubeBlack": ((0.020, 0.020, 0.022), 0.42, 0.0, "blackworn", 0.40, 0.50, 1.0),
    "GenYellow": ((0.52, 0.31, 0.015), 0.42, 0.0, "blackworn", 0.60, 0.60, 1.0),
    "LampYellow": ((0.55, 0.36, 0.015), 0.44, 0.0, "blackworn", 0.40, 0.55, 1.0),
    "CrateBlue": ((0.018, 0.070, 0.200), 0.50, 0.0, "plastic", 0.50, 0.65, 0.8),
    "GlassGreen": ((0.012, 0.045, 0.018), 0.07, 0.0, "glass", 0.20, 0.45, 0.0),
    "GlassBrown": ((0.045, 0.018, 0.006), 0.07, 0.0, "glass", 0.20, 0.45, 0.0),
    "Carton": ((0.40, 0.055, 0.040), 0.45, 0.0, "plastic", 0.10, 0.45, 0.4),
    "CartonGold": ((0.42, 0.33, 0.14), 0.38, 0.0, "plastic", 0.10, 0.45, 0.4),
    "TillGrey": ((0.200, 0.195, 0.175), 0.52, 0.0, "plastic", 0.45, 0.65, 0.7),
    "Copper": ((0.58, 0.245, 0.115), 0.34, 1.0, "metal", 0.55, 0.35, 0.3),
    "Quilt": ((0.026, 0.052, 0.095), 0.62, 0.0, "cloth", 0.30, 0.22, 0.4),
    "QuiltIn": ((0.260, 0.110, 0.030), 0.80, 0.0, "cloth", 0.20, 0.18, 0.2),
    "SheetOld": ((0.036, 0.085, 0.170), 0.50, 0.0, "tarp", 0.75, 0.20, 0.5),
    "TimberUp": ((0.120, 0.074, 0.040), 0.82, 0.0, "woodup", 0.70, 0.45, 0.9),
    "Denim": ((0.040, 0.055, 0.090), 0.90, 0.0, "cloth", 0.35, 0.55, 0.4),
    "Cardboard": ((0.300, 0.205, 0.120), 0.90, 0.0, "cloth", 0.55, 0.65, 0.4),
    "TinCan": ((0.52, 0.52, 0.51), 0.32, 1.0, "metal", 0.40, 0.50, 0.3),
    "TinRed": ((0.36, 0.022, 0.018), 0.34, 0.25, "metal", 0.35, 0.50, 0.3),
    "TinLabel": ((0.050, 0.200, 0.190), 0.55, 0.0, "flat", 0.35, 0.50, 0.0),
    "GasBlue": ((0.015, 0.070, 0.300), 0.36, 0.2, "blackworn", 0.35, 0.50, 0.9),
    "JerryGreen": ((0.050, 0.062, 0.030), 0.46, 0.0, "blackworn", 0.55, 0.60, 1.2),
    "Butt": ((0.50, 0.33, 0.16), 0.90, 0.0, "flat", 0.4, 0.3, 0.0),
    "WaterPlastic": ((0.30, 0.34, 0.36), 0.12, 0.0, "plastic", 0.25, 0.45, 0.0),
    "BagRope": ((0.440, 0.120, 0.012), 0.60, 0.0, "tarp", 0.65, 0.45, 0.8),
    "Olive": ((0.070, 0.076, 0.034), 0.52, 0.0, "blackworn", 0.55, 0.50, 1.0),
    "OliveDark": ((0.030, 0.034, 0.020), 0.62, 0.0, "plastic", 0.35, 0.40, 0.5),
    "LampRed": ((0.300, 0.018, 0.012), 0.34, 0.0, "blackworn", 0.45, 0.40, 1.0),
    "Timber": ((0.235, 0.150, 0.080), 0.80, 0.0, "wood", 0.55, 0.45, 0.9),
    "TimberDark": ((0.120, 0.074, 0.040), 0.82, 0.0, "wood", 0.70, 0.45, 0.9),
    "Coal": ((0.012, 0.011, 0.010), 0.95, 0.0, "flat", 0.0, 0.2, 0.0),
    "Japanned": ((0.022, 0.016, 0.012), 0.36, 0.0, "blackworn", 0.75, 0.40, 1.1),            # black japan over tinplate, a hundred and thirty years old
    "TinInside": ((0.300, 0.265, 0.215), 0.42, 0.9, "metal", 1.0, 0.35, 0.6),
    "GiltLine": ((0.420, 0.270, 0.085), 0.40, 0.6, "film", 0.60, 0.30, 0.0),
    "Scratched": ((0.560, 0.520, 0.450), 0.34, 1.0, "metal", 0.20, 0.10, 0.0),
    "OldPaper": ((0.480, 0.360, 0.200), 0.90, 0.0, "cloth", 0.30, 0.20, 0.0),
})
SURF["CoolBlue"] = SURF["CoolBlue"][:3] + ("plastic",) + SURF["CoolBlue"][4:]
L2, CREW = "L2Kit", "CrewKit"


def superring(z, hx, hy, k, n, wob=0.0, seed=0.0):
    out = []
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        w = 1.0 + wob * (0.6 * math.sin(3 * a + z * 23 + seed) + 0.4 * math.sin(7 * a - z * 31 + 2 * seed))
        out.append((hx * math.copysign(abs(c) ** k, c) * w, hy * math.copysign(abs(s) ** k, s) * w, z))
    return out


# ------------------------------------------------------------------ the looters' things
def holdall(K):
    """0.70 x 0.34 x 0.30 m: a roll of nylon lying on its long side, the ends caved in, the top fallen in along the zip, the zip open over
    a hand's length on something dark; two handles flopped to one side, the strap in a heap."""
    with K.use(L2, 1.3):
        n, m = 40, 34
        rings = []
        lx = 0.345
        for j in range(m + 1):
            u = -1 + 2 * j / m
            e = (1 - abs(u) ** 7) ** 0.5 if abs(u) < 1 else 0.0
            row = []
            for i in range(n):
                a = TAU * i / n
                c, s = math.cos(a), math.sin(a)
                y = 0.170 * math.copysign(abs(c) ** 0.72, c) * (0.72 + 0.28 * e)
                z = 0.145 + 0.145 * math.copysign(abs(s) ** (0.62 if s < 0 else 0.80), s)
                if s > 0:                                                            # the top hangs between what is inside
                    z -= (0.040 * math.exp(-(y / 0.060) ** 2) + 0.022 * math.sin(u * 5.2 + 0.7) * s + 0.012 * math.sin(u * 13.0 + 3 * a)) * (0.4 + 0.6 * e)
                    z -= 0.035 * abs(u) ** 3
                y += 0.010 * math.sin(u * 9.0 + 2 * a) * e + 0.006 * math.sin(u * 21.0 + 5 * a) * e
                bulge = 1.0 + 0.030 * math.sin(3 * a + u * 7) * e
                row.append((lx * u + 0.008 * math.sin(4 * a) * (abs(u) > 0.9), y * bulge, max(0.004, z * (0.90 + 0.10 * e))))
            rings.append(row)
        K.loft("Nylon", rings, caps=(True, True))
        for j in (1, m - 1):                                                         # piping round both ends
            K.tube("TubeBlack", rings[j], 0.0042, 5, closed=True)
        top_z = lambda u: max(p[2] for p, q in zip(rings[int(round((u + 1) / 2 * m))], range(n)) if abs(p[1]) < 0.022)
        zs = [(lx * u, 0.0, top_z(u) + 0.0025) for u in [-0.86 + 1.72 * i / 40 for i in range(41)]]
        for s in (1, -1):                                                            # the zip's two tapes, apart where it is open
            K.sweep("ZipTape", [(x, s * (0.011 + 0.024 * max(0.0, 1 - ((x - 0.10) / 0.115) ** 2) ** 0.7), z + 0.007 * max(0.0, 1 - ((x - 0.10) / 0.115) ** 2)) for x, _, z in zs], [(-0.010, -0.0012), (0.010, -0.0012), (0.010, 0.0012), (-0.010, 0.0012)], up=(0, 1, 0))
            K.tube("Steel", [(x, s * (0.0022 + 0.024 * max(0.0, 1 - ((x - 0.10) / 0.115) ** 2) ** 0.7), z + 0.0010 + 0.007 * max(0.0, 1 - ((x - 0.10) / 0.115) ** 2)) for x, _, z in zs], 0.0020, 5)
        gap = [(0.10 + 0.108 * math.cos(a), 0.0235 * math.sin(a), top_z(0.29) + 0.0040) for a in [TAU * i / 24 for i in range(24)]]
        K.add(gap, [tuple(range(24))], "NylonIn")
        K.box("Steel", (0.206, -0.006, top_z(0.6) + 0.004), (0.226, 0.006, top_z(0.6) + 0.013), 0.002)
        K.sweep("ZipTape", [(0.224, 0.0, top_z(0.6) + 0.010), (0.246, 0.010, top_z(0.7) + 0.008), (0.262, 0.020, top_z(0.7) + 0.002)], [(-0.004, -0.0008), (0.004, -0.0008), (0.004, 0.0008), (-0.004, 0.0008)], up=(0, 0, 1))
        web = [(-0.016, -0.0014), (0.016, -0.0014), (0.016, 0.0014), (-0.016, 0.0014)]
        for x in (-0.150, 0.150):                                                    # webbing right round the bag
            j = int(round((x / lx + 1) / 2 * m))
            K.sweep("WebBlack", [Vector(p) + (Vector(p) - Vector((p[0], 0, 0.145))).normalized() * 0.0030 for p in rings[j]], web, closed=True, up=(1, 0, 0))
        for s, k in ((1, 1.0), (-1, 0.82)):                                          # the handles, both fallen over to +Y
            K.sweep("WebBlack", [(-0.150, s * 0.075, 0.268), (-0.118, 0.105 + s * 0.030, 0.292 * k), (-0.050, 0.168 + s * 0.022, 0.252 * k), (0.050, 0.172 + s * 0.022, 0.246 * k), (0.118, 0.110 + s * 0.030, 0.290 * k), (0.150, s * 0.075, 0.268)], web, up=(0, 0.6, 1))
        P = []                                                                       # the shoulder strap
        rg = random.Random(4)
        for i in range(34):
            a = i * 0.55
            P.append(Vector((-0.10 + 0.13 * math.sin(a * 0.9) + 0.05 * math.sin(a * 2.1), -0.235 + 0.045 * math.cos(a * 1.3), 0.004 + 0.005 * (i % 5) * 0.6)))
        K.sweep("WebBlack", [Vector((-0.335, -0.03, 0.16)), Vector((-0.360, -0.10, 0.06)), Vector((-0.32, -0.19, 0.008))] + P + [Vector((0.22, -0.20, 0.006)), Vector((0.345, -0.09, 0.05)), Vector((0.345, -0.03, 0.15))], web, up=(0, 0.2, 1))


def cool_box(K):
    """0.58 x 0.40 x 0.37 m. The lid's middle is flat."""
    with K.use(L2, 1.3):
        rows = [(0.000, 0.250, 0.158), (0.012, 0.258, 0.166), (0.150, 0.268, 0.176), (0.300, 0.279, 0.187), (0.312, 0.279, 0.187)]
        K.loft("CoolBlue", [superring(z, hx, hy, 0.22, 56) for z, hx, hy in rows], caps=(True, True))
        for z in (0.060, 0.105, 0.150, 0.195, 0.240):                               # moulded ribs
            t = z / 0.312
            K.tube("CoolBlue", superring(z, 0.260 + 0.0195 * t + 0.001, 0.168 + 0.0195 * t + 0.001, 0.22, 56), 0.0042, 6, closed=True)
        K.loft("CoolWhite", [superring(z, hx, hy, 0.22, 56) for z, hx, hy in ((0.306, 0.284, 0.192), (0.310, 0.290, 0.198), (0.348, 0.290, 0.198), (0.362, 0.282, 0.190), (0.3665, 0.262, 0.170), (0.3625, 0.250, 0.158), (0.3625, 0.0, 0.0))], caps=(True, False))
        for s in (1, -1):                                                            # the handle's pivots and the handle, swung down to -Y
            K.lathe("CoolWhite", (s * 0.283, 0.0, 0.268), X * s, [(0.026, 0), (0.026, 0.010), (0.018, 0.016), (0, 0.016)], 18)
        K.tube("CoolWhite", [(-0.292, 0.0, 0.268), (-0.296, -0.110, 0.180), (-0.250, -0.212, 0.092), (0.250, -0.212, 0.092), (0.296, -0.110, 0.180), (0.292, 0.0, 0.268)], 0.0110, 9, bend=0.05, sy=0.7)
        K.box("CoolWhite", (-0.035, 0.190, 0.262), (0.035, 0.206, 0.318), 0.006)                                       # the catch
        K.lathe("CoolWhite", (0.271, 0.09, 0.036), X, [(0.016, -0.004), (0.016, 0.006), (0.010, 0.010), (0, 0.010)], 14)
        with K.at(side(-1, 0.1835, 0.05, 0.176)):                                   # a sticker somebody has scratched at
            K.sheet("LblYellow", rrect(-0.050, -0.026, 0.050, 0.026, 0.006), 0.0020)
            K.sheet("CoolBlue", [(0.018, -0.026), (0.050, -0.012), (0.050, 0.026), (0.034, 0.012), (0.041, -0.002), (0.024, -0.010)], 0.0024)


def chair(K):
    """0.52 wide, 0.50 deep, 0.85 high; whoever sat in it faced +X."""
    with K.use(L2, 1.1):
        w, d = 0.26, 0.25
        for s in (1, -1):
            y = s * w
            K.tube("TubeBlack", [(-d, y, 0.012), (d, y, 0.440)], 0.0095, 9)
            K.tube("TubeBlack", [(d, y - s * 0.020, 0.012), (-d + 0.055, y - s * 0.020, 0.560), (-d - 0.045, y - s * 0.020, 0.850)], 0.0095, 9, bend=0.05)
            K.tube("TubeBlack", [(-d - 0.010, y, 0.640), (d - 0.02, y, 0.625), (d, y, 0.440)], 0.0095, 9, bend=0.03)
            K.box("PlasticBlack", (-d + 0.02, y - 0.022, 0.632), (d - 0.05, y + 0.022, 0.650), 0.007)
            K.cyl("Steel", (0.004, y - 0.020, 0.228), (0.004, y + 0.012, 0.228), 0.0065, 8, 0.001)
            for x in (-d, d):
                K.lathe("Rubber", (x, y - (0 if x < 0 else s * 0.020), 0.0), Z, [(0, 0), (0.0145, 0.0), (0.0155, 0.004), (0.0125, 0.030), (0, 0.030)], 10)
        for x, z, k in ((d, 0.440, 1), (-d + 0.095, 0.352, 0)):
            K.tube("TubeBlack", [(x, -w + 0.02 * (1 - k), z), (x, w - 0.02 * (1 - k), z)], 0.0090, 8)
        K.tube("TubeBlack", [(-d - 0.045, -w + 0.020, 0.848), (-d - 0.045, w - 0.020, 0.848)], 0.0090, 8)
        def canvas(a, b, sag, nx, seed, hem):
            """A length of canvas between two bars, from a (x, z) to b, sagging square to it."""
            ny = 22
            dx, dz = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dz)
            nxv = Vector((dz / l, 0, -dx / l))                                       # the side it sags to
            top_, bot = [], []
            for j in range(nx + 1):
                t = j / nx
                r1, r2 = [], []
                for i in range(ny + 1):
                    u = -1 + 2 * i / ny
                    p = Vector((a[0] + dx * t, u * (w - 0.012 - 0.018 * 4 * t * (1 - t)), a[1] + dz * t))
                    q = 4 * t * (1 - t) * (1 - 0.55 * u * u)
                    p += nxv * (sag * q + 0.0035 * math.sin(u * 9 + t * 14 + seed) * (0.3 + q) + 0.0045 * math.sin(t * 21 + u * 4 + seed) * abs(u) ** 3)
                    r1.append(p)
                    r2.append(p + nxv * 0.0026)
                top_.append(r1)
                bot.append(r2)
            K.loft("Canvas", top_, closed=False, caps=(False, False), flip=True)
            K.loft("Canvas", bot, closed=False, caps=(False, False))
            for e in (0, ny):
                K.tube("Canvas", [r[e] + nxv * 0.0013 for r in top_], 0.0046, 6)
            for r in (top_[0], top_[-1]):
                K.tube("Canvas", [p + nxv * 0.001 for p in r], 0.0128, 8)
        canvas((d, 0.446), (-d + 0.095, 0.360), 0.055, 16, 0.4, 0)
        canvas((-d + 0.055, 0.440), (-d - 0.045, 0.846), 0.040, 16, 2.0, 0)


def generator(K):
    """The service's frame generator in a hire firm's yellow, smaller, without the lead."""
    k = Kit()
    k.rng = K.rng
    SITE.generator(k)
    swap = {"GenRed": "GenYellow", "CableOrange": "CableOrange", "LblWhite": "LblWhite"}
    keep = [i for i, f in enumerate(k.fm) if f != "InkWhite"]                       # not the service's name
    with K.use(L2, 0.95), K.at(Matrix.Scale(0.86, 4)):
        ids = {}
        fs = [tuple(ids.setdefault(v, len(ids)) for v in k.f[i]) for i in keep]
        K.add([k.v[v] for v in ids], fs, [swap.get(k.fm[i], k.fm[i]) for i in keep])


def work_light(K):
    """1.8 m: the same tripod as the first one, two finned LED heads on a bar; the light itself is 9 cm before it, 1.65 m up."""
    with K.use(L2, 1.0):
        t = 1.600
        for k in range(3):
            a = k * TAU / 3 + 0.3
            d = Vector((math.cos(a), math.sin(a), 0))
            foot, knee = d * 0.62 + Z * 0.012, d * 0.040 + Z * 0.620
            K.tube("LampYellow", [knee, foot], 0.0135, 10)
            K.tube("LampYellow", [d * 0.040 + Z * 0.230, d * 0.330 + Z * 0.330], 0.0080, 8)
            K.lathe("Rubber", (foot.x, foot.y, 0.0), Z, [(0, 0), (0.021, 0.0), (0.022, 0.006), (0.017, 0.036), (0, 0.036)], 12)
        for z in (0.230, 0.620):
            K.lathe("PlasticBlack", (0, 0, z - 0.030), Z, [(0.022, 0), (0.040, 0.002), (0.042, 0.026), (0.040, 0.056), (0.022, 0.060)], 18)
        K.cyl("LampYellow", (0, 0, 0.160), (0, 0, 1.160), 0.0190, 14, 0.002)
        K.cyl("Alu", (0, 0, 1.140), (0, 0, t), 0.0150, 14, 0.002)
        K.lathe("PlasticBlack", (0, 0, 1.130), Z, [(0.020, 0), (0.028, 0.003), (0.028, 0.050), (0.018, 0.054)], 16)
        K.cyl("Steel", (0.02, 0, 1.155), (0.050, 0, 1.155), 0.005, 8)
        K.lathe("PlasticBlack", (0.048, 0, 1.155), X, [(0, 0), (0.019, 0.0), (0.021, 0.008), (0.015, 0.018), (0, 0.019)], 10)
        K.box("Steel", (-0.016, -0.330, t - 0.012), (0.016, 0.330, t + 0.012), 0.003)
        for s, tilt, yaw in ((1, 17, 5), (-1, 14, -7)):
            with K.at(move(0.0, s * 0.200, t + 0.155), turn(yaw), turn(tilt, 'Y')):
                Q.led_head(K, 0.285, 0.215, (8, 6))
        for s in (1, -1):
            K.tube("Rubber", [(-0.060, s * 0.200, t + 0.150), (-0.110, s * 0.170, t + 0.02), (-0.070, s * 0.060, t - 0.20), (-0.030, s * 0.012, t - 0.42)], 0.0048, 7, bend=0.05)
        K.tube("Rubber", [(-0.030, 0, t - 0.40), (-0.030, 0.010, 0.70), (-0.050, 0.0, 0.100), (-0.150, 0.04, 0.007), (-0.40, 0.13, 0.006)], 0.0060, 7, bend=0.05)


def bolt_cutters(K):
    with K.use(L2, 1.4), K.at(move(-0.02, 0, 0.018)):
        for s in (1, -1):
            K.tube("ToolRed", [(0.250, s * 0.016, 0), (0.150, s * 0.032, 0), (-0.300, s * 0.066, 0)], 0.0125, 9, bend=0.05)
            K.tube("Rubber", [(-0.180, s * 0.0575, 0), (-0.430, s * 0.0750, 0)], 0.0158, 10)
            V.slab(K, "BladeSteel", V.P2([(0.230, s * 0.004), (0.330, s * 0.006), (0.440, s * 0.002), (0.430, s * 0.034), (0.330, s * 0.046), (0.230, s * 0.030)][::s], 0.007, 2), [], 0.018, 0.003)
            K.lathe("Steel", (0.262, s * 0.018, -0.014), Z, [(0, 0), (0.011, 0), (0.011, 0.028), (0, 0.029)], 6)
        K.box("Steel", (0.150, -0.030, -0.006), (0.262, 0.030, 0.006), 0.002)


def bottle(K, M, mat, h=0.30, r=0.037, label=None, cap="TinCan"):
    with K.at(M):
        K.lathe(mat, (0, 0, 0), Z, [(0, 0.006), (r * 0.7, 0.006), (r * 0.92, 0.0), (r, 0.008), (r, h * 0.56), (r * 0.86, h * 0.66), (r * 0.42, h * 0.76), (r * 0.36, h * 0.93), (r * 0.43, h * 0.935), (r * 0.43, h * 0.955), (r * 0.36, h * 0.96)], 22)
        K.lathe(cap, (0, 0, h * 0.955), Z, [(r * 0.41, 0), (r * 0.42, 0.012), (r * 0.36, 0.015), (0, 0.015)], 14)
        if label:
            K.lathe(label, (0, 0, h * 0.18), Z, [(r * 1.006, 0), (r * 1.010, 0.001), (r * 1.010, h * 0.26), (r * 1.006, h * 0.262)], 22, 20, 300)


def can(K, M, mat="TinCan", crush=0.0, seed=0):
    rg = random.Random(seed)
    ph = rg.uniform(0, TAU)
    with K.at(M):
        h = 0.115 * (1 - 0.55 * crush)
        K.lathe(mat, (0, 0, 0), Z, [(0, 0.004), (0.022, 0.003), (0.026, 0.0), (0.0325, 0.008), (0.0330, h * 0.35), (0.0330, h * 0.65), (0.0325, h - 0.010), (0.0275, h), (0.0262, h - 0.003), (0, h - 0.004)], 22,
                mod=lambda i, r, z: (-0.013 * crush * (0.5 + 0.5 * math.sin(TAU * i / 22 * 3 + ph + z * 90)) if 0.006 < z < h - 0.004 and r > 0.03 else 0.0))
        K.lathe("TinCan", (0, 0, h - 0.0038), Z, [(0.0262, 0.0), (0.0258, 0.0006), (0, 0.0006)], 18)
        K.sheet("Coal", [(x, y + 0.011) for x, y in circle(0, 0, 0.0085, 12)], h - 0.0028)


def haul(K):
    """What they came for: bread crate 0.60 x 0.40 with bottles and cartons, the till they could not open, pipe and cable torn from the walls."""
    rg = random.Random(18)
    with K.use(L2, 0.95):
        with K.at(turn(8)):
            hx, hy, h = 0.300, 0.200, 0.230
            K.box("CrateBlue", (-hx, -hy, 0.0), (hx, hy, 0.010), 0.004)
            for s in (1, -1):
                for z in (0.030, 0.080, 0.130, 0.180, 0.222):
                    K.box("CrateBlue", (-hx, s * hy - 0.006, z - 0.008), (hx, s * hy + 0.006, z + 0.008), 0.003)
                    K.box("CrateBlue", (s * hx - 0.006, -hy, z - 0.008), (s * hx + 0.006, hy, z + 0.008), 0.003)
                for x in (-0.294, -0.15, 0.0, 0.15, 0.294):
                    K.box("CrateBlue", (x - 0.008, s * hy - 0.008, 0.0), (x + 0.008, s * hy + 0.008, h), 0.003)
                for y in (-0.10, 0.0, 0.10):
                    K.box("CrateBlue", (s * hx - 0.008, y - 0.008, 0.0), (s * hx + 0.008, y + 0.008, h), 0.003)
            for i, (x, y, m, l, a) in enumerate(((-0.235, -0.13, "GlassGreen", "Paper", 0), (-0.145, -0.135, "GlassBrown", "LblYellow", 3), (-0.24, -0.035, "GlassBrown", "LblYellow", 0), (-0.15, -0.045, "GlassGreen", "Paper", -4), (-0.235, 0.065, "GlassGreen", "Paper", 0), (-0.150, 0.055, "GlassBrown", "Paper", 5), (-0.225, 0.150, "GlassGreen", "LblRed", 0))):
                bottle(K, move(x, y, 0.011) @ turn(a, 'X') @ turn(47 * i), m, 0.295 + 0.012 * (i % 3), 0.037, l)
            for i in range(7):                                                        # cartons, thrown in
                with K.at(move(0.100 + 0.020 * (i % 2), -0.095 + 0.062 * (i % 4) + 0.012 * (i // 4), 0.012 + 0.052 * (i // 4) + 0.050 * (i // 4)), turn(rg.uniform(-7, 7)), turn(rg.uniform(-6, 6) * (i // 4), 'X')):
                    K.box("Carton" if i % 3 else "CartonGold", (-0.140, -0.028, 0.0), (0.140, 0.028, 0.088), 0.003)
                    K.box("Paper", (-0.1405, -0.0285, 0.052), (0.1405, 0.0285, 0.066), 0.0005)
        with K.at(move(0.545, 0.115, 0.168), turn(-28), turn(90, 'X'), turn(7, 'Z')):  # the till, on its side
            K.box("TillGrey", (-0.170, -0.165, -0.190), (0.170, -0.060, 0.190), 0.012)
            K.box("TillGrey", (-0.165, -0.060, -0.110), (0.165, 0.030, 0.185), 0.014)
            K.box("PanelBlack", (-0.140, 0.026, -0.085), (0.080, 0.036, 0.150), 0.003)
            for i in range(5):
                for j in range(5):
                    K.box("CoolWhite" if (i + j) % 4 else "LblRed", (-0.130 + 0.042 * i, 0.034, -0.075 + 0.044 * j), (-0.100 + 0.042 * i, 0.044, -0.043 + 0.044 * j), 0.003)
            K.box("Screen", (0.095, 0.026, 0.010), (0.155, 0.040, 0.150), 0.003)
            K.box("SteelWorn", (-0.150, -0.152, 0.188), (0.150, -0.074, 0.194), 0.002)
            K.lathe("Steel", (0.105, -0.112, 0.193), Z, [(0.012, 0), (0.012, 0.004), (0.004, 0.005), (0, 0.003)], 14)
            K.box("SteelBright", (-0.10, -0.076, 0.1945), (-0.02, -0.072, 0.1965), 0.0)       # where a bar has been at the drawer
        for i in range(13):                                                           # copper pipe, taped in a bundle
            a, r = i * 2.4, 0.0105 * math.sqrt(i) * 1.15
            l0, l1 = -0.62 + rg.uniform(-0.05, 0.05), 0.55 + rg.uniform(-0.14, 0.08)
            y, z = -0.385 + r * math.cos(a), 0.052 + r * math.sin(a)
            bend = [(l0, y, z), (l1, y + rg.uniform(-0.012, 0.012), z)] + ([(l1 + 0.045, y + 0.03, z + 0.004), (l1 + 0.05, y + 0.11, z)] if i % 4 == 0 else [])
            K.tube("Copper", bend, 0.0078 if i % 3 else 0.0112, 9, bend=0.03)
        for x in (-0.36, 0.22):
            K.lathe("PlasticBlack", (x, -0.385, 0.052), X, [(0.053, 0), (0.0545, 0.001), (0.0545, 0.048), (0.053, 0.049)], 18, mod=lambda i, r, h: 0.004 * math.sin(i * 1.7))
        SITE.coil(K, move(-0.470, -0.075, 0.002) @ turn(40), "PlasticBlack", 0.135, 8, 0.0105, 71, False, "Copper")


def bedroll(K):
    """A sleeping bag on flattened boxes, 1.95 m, opened in a hurry."""
    rg = random.Random(9)
    with K.use(L2, 0.75):
        for x0, y0, w_, d_, a, z in ((-1.02, -0.42, 1.15, 0.86, 2, 0.0), (-0.02, -0.38, 1.08, 0.80, -4, 0.004)):
            with K.at(move(x0 + w_ / 2, y0 + d_ / 2, z), turn(a)):
                n = 14
                P = [[(-w_ / 2 + w_ * i / n, -d_ / 2 + d_ * j / 8, 0.0050 + 0.0035 * math.sin(i * 0.9 + j) + 0.010 * math.exp(-((i - 7) / 0.55) ** 2) + 0.018 * (max(abs(i / n * 2 - 1), abs(j / 8 * 2 - 1)) ** 9)) for i in range(n + 1)] for j in range(9)]
                K.loft("Cardboard", P, closed=False, caps=(False, False))
                K.tube("Cardboard", [Vector(p) - Z * 0.0020 for p in [P[0][i] for i in range(n + 1)] + [P[j][n] for j in range(1, 9)] + [P[8][i] for i in range(n - 1, -1, -1)] + [P[j][0] for j in range(7, 0, -1)]], 0.0026, 4, closed=True)
        n, m = 96, 34                                                                 # the bag: quilted, flat where nobody lies, thrown open at the head end
        g = []
        for j in range(m + 1):
            v = -1 + 2 * j / m
            row = []
            for i in range(n + 1):
                x = -0.92 + 1.86 * i / n
                w_ = 0.360 - 0.075 * max(0.0, x) - 0.060 * max(0.0, x - 0.55) * 2
                y = v * w_
                e = (1 - abs(v) ** 5) * (1 - max(0.0, abs(x - 0.01) - 0.80) / 0.14)
                puff = 0.20 + 0.80 * abs(math.sin(PI * (x + 0.92) / 0.155 + 0.35 * math.sin(v * 3.0))) ** 0.55
                z = 0.018 + e * (0.026 + 0.072 * puff) * (0.70 + 0.42 * math.sin(x * 3.1 + 1.0) * math.sin(v * 2.4 + 0.4)) + 0.010 * e * math.sin(x * 11 + 3 * v) + 0.006 * e * math.sin(x * 29 + 9 * v)
                row.append((x + 0.010 * math.sin(5 * v), y + 0.022 * math.sin(x * 2.7), z))
            g.append(row)
        K.loft("Quilt", g, closed=False, caps=(False, False))
        rim = [g[0][i] for i in range(n + 1)] + [g[j][n] for j in range(1, m + 1)] + [g[m][i] for i in range(n - 1, -1, -1)] + [g[j][0] for j in range(m - 1, 0, -1)]
        K.tube("Quilt", [Vector((p[0], p[1], p[2] - 0.004)) for p in rim], 0.0100, 7, closed=True)
        flap = []                                                                     # the top layer folded back over itself: the orange lining
        for j in range(15):
            u = j / 14
            row = []
            for i in range(17):
                t = i / 16
                x = -0.88 + 0.60 * t
                y = 0.330 - 0.430 * u * (1 - 0.55 * t)
                base = g[min(m, max(0, int((y / 0.36 + 1) / 2 * m)))][min(n, int((x + 0.92) / 1.86 * n))][2]
                row.append((x, y, base + 0.012 + 0.022 * math.sin(PI * min(1.0, u * 1.2)) + 0.007 * math.sin(x * 17 + u * 5)))
            flap.append(row)
        K.loft("QuiltIn", flap, closed=False, caps=(False, False), flip=True)
        edge = [flap[-1][i] for i in range(17)] + [flap[j][16] for j in range(13, -1, -1)]
        K.tube("Quilt", edge, 0.0085, 6)
        for k in range(7):                                                            # a denim jacket, rolled, for a pillow
            r = 0.030 + 0.011 * k
        K.lathe("Denim", (-1.00, -0.235, 0.078), Y, [(0, 0.0), (0.040, 0.004), (0.074, 0.018), (0.080, 0.090), (0.074, 0.200), (0.082, 0.330), (0.076, 0.420), (0.045, 0.440), (0, 0.436)], 30,
                mod=lambda i, r, h: (0.0065 * math.sin(i * 1.26 + h * 31) + 0.004 * math.sin(i * 0.42 + h * 12)) if r > 0.05 else 0.0)
        K.sweep("Denim", [(-0.945, -0.16, 0.128), (-0.900, -0.10, 0.092), (-0.870, 0.02, 0.080), (-0.880, 0.13, 0.082)], [(-0.045, -0.012), (0.045, -0.012), (0.050, 0.0), (0.045, 0.012), (-0.045, 0.012), (-0.050, 0.0)], up=(0.3, 0, 1))


def kitchen(K):
    """Everything within reach of a chair."""
    rg = random.Random(31)
    with K.use(L2, 1.5):
        # stove: a blue gas canister with its burner, the pan on it
        K.lathe("GasBlue", (0, 0, 0), Z, [(0, 0.004), (0.040, 0.002), (0.054, 0.012), (0.055, 0.055), (0.046, 0.082), (0.022, 0.092), (0.014, 0.096)], 28)
        K.cyl("Steel", (0, 0, 0.094), (0, 0, 0.128), 0.0125, 12, 0.002)
        K.cyl("Steel", (0.010, 0, 0.110), (0.052, 0, 0.110), 0.0030, 6)
        K.lathe("PlasticBlack", (0.050, 0, 0.110), X, [(0, 0), (0.009, 0), (0.010, 0.006), (0.009, 0.014), (0, 0.014)], 12)
        K.lathe("Steel", (0, 0, 0.126), Z, [(0.012, 0), (0.026, 0.006), (0.027, 0.016), (0.020, 0.019), (0, 0.020)], 20)
        for i in range(4):
            a = TAU * i / 4 + 0.4
            K.tube("Steel", [(0.020 * math.cos(a), 0.020 * math.sin(a), 0.130), (0.056 * math.cos(a), 0.056 * math.sin(a), 0.150), (0.074 * math.cos(a), 0.074 * math.sin(a), 0.152)], 0.0030, 6)
        z0 = 0.156
        K.lathe("TinCan", (0, 0, z0), Z, [(0, 0), (0.078, 0.0), (0.084, 0.006), (0.086, 0.066), (0.0885, 0.068), (0.0885, 0.070), (0.083, 0.069), (0.081, 0.008), (0.0, 0.006)], 36)
        K.lathe("SteelWorn", (0, 0, z0 - 0.0006), Z, [(0.0, 0.0), (0.079, 0.0), (0.0852, 0.0055), (0.0862, 0.030)][::1], 36, flip=False)
        K.lathe("QuiltIn", (0, 0, z0), Z, [(0.0815, 0.024), (0.040, 0.027), (0, 0.025)], 28, mod=lambda i, r, h: 0.0)
        K.tube("Steel", [(0.085, 0.006, z0 + 0.058), (0.150, 0.010, z0 + 0.066), (0.230, 0.012, z0 + 0.060)], 0.0042, 7, bend=0.03, sy=0.6)
        K.tube("PlasticBlack", [(0.150, 0.0100, z0 + 0.066), (0.236, 0.0122, z0 + 0.0595)], 0.0085, 8, sy=0.7)
        # an enamel mug, tins, one open with its lid up and a spoon in it
        with K.at(move(0.245, -0.120, 0.0), turn(200)):
            K.lathe("CoolWhite", (0, 0, 0), Z, [(0, 0.002), (0.037, 0.0), (0.040, 0.004), (0.041, 0.078), (0.043, 0.081), (0.040, 0.082), (0.0385, 0.074), (0.038, 0.030)], 28)
            K.lathe("Coffee", (0, 0, 0.034), Z, [(0.0385, 0), (0, 0)], 24)
            K.lathe("Ink", (0, 0, 0.0795), Z, [(0.0418, 0), (0.0436, 0.0014), (0.0405, 0.0030)], 28)
            K.tube("CoolWhite", [(0.040, 0, 0.066), (0.066, 0, 0.062), (0.066, 0, 0.026), (0.040, 0, 0.020)], 0.0046, 7, bend=0.014)
        for i, (x, y, a, h) in enumerate(((-0.165, 0.110, 0, 0.108), (-0.240, 0.060, 40, 0.108), (-0.155, 0.030, 70, 0.075))):
            with K.at(move(x, y, 0.0), turn(a)):
                K.lathe("TinCan", (0, 0, 0), Z, [(0, 0.003), (0.034, 0.003), (0.0375, 0.0), (0.0375, 0.005), (0.0365, 0.006), (0.0365, h - 0.006), (0.0375, h - 0.004), (0.0375, h), (0.0345, h)] + ([(0.0345, h - 0.003), (0, h - 0.003)] if i != 0 else [(0.0345, 0.020), (0, 0.020)]), 28)
                K.lathe(("TinLabel", "TinRed", "LblYellow")[i], (0, 0, 0.012), Z, [(0.0367, 0), (0.0371, 0.0006), (0.0371, h - 0.026), (0.0367, h - 0.0254)], 28)
                if i == 0:
                    with K.at(move(-0.036, 0, h), turn(-68, 'Y')):
                        K.lathe("TinCan", (0.035, 0, 0), Z, [(0, 0), (0.0335, 0.0), (0.0335, 0.0012), (0, 0.0012)], 24)
                    K.tube("SteelBright", [(0.010, 0.0, 0.024), (0.030, 0.006, 0.120), (0.044, 0.010, 0.172)], 0.0028, 7, sy=1.6)
        with K.at(move(-0.02, 0.265, 0.039), turn(25), turn(90, 'Y')):                 # the water bottle, on its side
            K.lathe("WaterPlastic", (0, 0, 0), Z, [(0, 0.010), (0.022, 0.0), (0.036, 0.006), (0.0385, 0.030), (0.0360, 0.055), (0.0385, 0.075), (0.0360, 0.100), (0.0385, 0.120), (0.0385, 0.185), (0.030, 0.235), (0.0145, 0.262), (0.0130, 0.275)], 26, mod=lambda i, r, h: -0.0040 * (0.5 + 0.5 * math.sin(i * 0.7 + h * 40)) if r > 0.034 else 0.0)
            K.lathe("SocketBlue", (0, 0, 0.272), Z, [(0.0150, 0), (0.0155, 0.002), (0.0155, 0.015), (0.012, 0.018), (0, 0.018)], 18)
        for i in range(8):                                                            # cans, most of them trodden on
            a, r = rg.uniform(0, TAU), rg.uniform(0.30, 0.62)
            x, y = r * math.cos(a), r * math.sin(a) * 0.85
            c = (0.0, 0.7, 1.0, 0.4, 0.85, 1.0, 0.2, 0.9)[i]
            M = move(x, y, 0.0) @ turn(rg.uniform(0, 360)) if i in (0, 3) else move(x, y, 0.030 - 0.010 * c) @ turn(rg.uniform(0, 360)) @ turn(90, 'Y') @ turn(rg.uniform(0, 360))
            can(K, M, ("TinRed", "TinCan", "GasBlue")[i % 3], c, i)
        for i in range(15):                                                           # cigarette ends round the chair
            a, r = rg.gauss(0.3, 0.7), rg.uniform(0.22, 0.52)
            with K.at(move(r * math.cos(a), r * math.sin(a), 0.0040), turn(rg.uniform(0, 360))):
                K.cyl("Butt", (0, 0, 0), (0.021, 0, 0), 0.0038, 7)
                K.tube("Paper", [(0.021, 0, 0), (0.021 + rg.uniform(0.004, 0.014), rg.uniform(-0.003, 0.003), 0)], 0.0036, 6)
        for i, (x, y) in enumerate(((0.36, 0.23), (-0.33, -0.22), (0.12, -0.36))):    # wrappers
            with K.at(move(x, y, 0.0), turn(rg.uniform(0, 360))):
                P = [[(-0.060 + 0.120 * u / 9, -0.040 + 0.080 * v / 6, 0.004 + 0.011 * abs(math.sin(u * 1.9 + v * 2.3 + i)) + 0.007 * math.sin(u + i * 2)) for u in range(10)] for v in range(7)]
                K.loft(("FoilSilver", "CartonGold", "TinRed")[i], P, closed=False, caps=(False, False))
                K.loft("FoilSilver", [[(p[0], p[1], p[2] - 0.0008) for p in r_] for r_ in P], closed=False, caps=(False, False), flip=True)


def jerry_can(K):
    """A 20 litre steel can: pressed sides with their cross, three handles, the cam cap."""
    with K.use(L2, 1.1):
        hx, hy, h = 0.170, 0.082, 0.400
        K.loft("JerryGreen", [superring(z, hx * q, hy * q, 0.26, 44) for z, q in ((0.0, 0.90), (0.010, 0.97), (0.030, 1.0), (h - 0.040, 1.0), (h - 0.012, 0.97), (h, 0.90))], caps=(True, True))
        K.tube("JerryGreen", [(0, y_, z_) for y_, z_ in ()] or [(-hx - 0.002, 0, 0.030), (-hx - 0.002, 0, h - 0.020), (-hx + 0.03, 0, h + 0.002), (hx - 0.03, 0, h + 0.002), (hx + 0.002, 0, h - 0.020), (hx + 0.002, 0, 0.030), (hx - 0.03, 0, 0.002), (-hx + 0.03, 0, 0.002)], 0.0046, 6, closed=True)
        for s in (1, -1):
            with K.at(side(s, hy - 0.001)):
                for a in (math.atan2(0.26, 0.20), -math.atan2(0.26, 0.20)):
                    with K.at(move(0, 0.205, 0), turn(math.degrees(a))):
                        K.box("JerryGreen", (-0.155, -0.011, -0.004), (0.155, 0.011, 0.0055), 0.005)
        for y in (-0.050, 0.0, 0.050):
            K.tube("JerryGreen", [(-0.098, y, h - 0.004), (-0.090, y, h + 0.046), (0.050, y, h + 0.046), (0.058, y, h - 0.004)], 0.0090, 8, bend=0.018)
        K.cyl("JerryGreen", (0.120, 0, h - 0.010), (0.142, 0, h + 0.040), 0.029, 18, 0.003)
        K.lathe("SteelWorn", (0.140, 0, h + 0.036), (0.022, 0, 0.050), [(0.031, 0), (0.032, 0.003), (0.032, 0.012), (0.026, 0.017), (0, 0.018)], 20)
        K.tube("SteelWorn", [(0.108, -0.026, h + 0.042), (0.160, -0.030, h + 0.066), (0.172, 0.0, h + 0.070), (0.160, 0.030, h + 0.066), (0.108, 0.026, h + 0.042)], 0.0035, 6, bend=0.012)


def ground_sheet(K):
    """3.0 x 2.3 m of blue sheet under it all, walked into the dust."""
    with K.use(L2, 0.22):
        S = SITE.Sheet(3.0, 2.3, 47, fold=0.75, corner=(1, -1), over=0.42)
        rg = random.Random(48)                                                        # dragged about for days: long wrinkles from everything that stood on it
        for _ in range(34):
            S.lines.append((rg.uniform(-1.5, 1.5), rg.uniform(-1.15, 1.15), rg.uniform(0, PI), rg.uniform(0.20, 0.85), rg.uniform(0.007, 0.022), rg.uniform(0.012, 0.030)))
        S.build(K, "SheetOld", 0.030)


# ------------------------------------------------------------------ the crew's camp
def kit_bag(K):
    """The crew's tackle bag, 0.60 x 0.40 x 0.45: orange PVC lying full, a coil of rope and a karabiner on it."""
    with K.use(CREW, 1.2):
        n, m = 40, 24
        rings = []
        for j in range(m + 1):
            u = -1 + 2 * j / m
            e = (1 - abs(u) ** 6) ** 0.45 if abs(u) < 1 else 0.0
            row = []
            for i in range(n):
                a = TAU * i / n
                c, s = math.cos(a), math.sin(a)
                y = 0.185 * math.copysign(abs(c) ** 0.82, c) * (0.80 + 0.20 * e)
                z = 0.165 + 0.165 * math.copysign(abs(s) ** (0.60 if s < 0 else 0.90), s) * (0.84 + 0.16 * e)
                q = 1 + 0.020 * math.sin(3 * a + u * 8) * e + 0.010 * math.sin(8 * a - u * 14)
                row.append((0.290 * u, y * q, max(0.003, z * q)))
            rings.append(row)
        K.loft("BagRope", rings, caps=(True, True))
        for j in (1, m - 1):
            K.tube("WebBlack", rings[j], 0.0052, 6, closed=True)
        web = [(-0.022, -0.0015), (0.022, -0.0015), (0.022, 0.0015), (-0.022, 0.0015)]
        for x in (-0.150, 0.140):
            j = int(round((x / 0.29 + 1) / 2 * m))
            K.sweep("WebBlack", [Vector(p) + (Vector(p) - Vector((p[0], 0, 0.165))).normalized() * 0.0032 for p in rings[j]], web, closed=True, up=(1, 0, 0))
            K.box("PlasticBlack", (x - 0.030, 0.150, 0.215), (x + 0.030, 0.178, 0.262), 0.006)
        K.sweep("WebBlack", [(-0.150, 0.186, 0.180), (-0.110, 0.225, 0.165), (0.100, 0.228, 0.160), (0.140, 0.186, 0.180)], web, up=(0, 0.3, 1))
        with K.at(rear(-0.2905, 0.0, 0.170)):
            K.plate("LblWhite", rrect(-0.055, -0.035, 0.055, 0.035, 0.005), t=0.002, b=0.0005, lift=0.0012)
            with K.at(move(0, 0, 0.0014)):
                K.text("Ink", "ELI  2", 0.026, font="Carlito-Bold.ttf", edge=False, res=2, z=0.0)
        SITE.coil(K, move(0.030, 0.0, 0.328) @ turn(24), "RopeKern", 0.112, 8, 0.0055, 12, True, "WebRed")
        SITE.krab(K, move(-0.170, 0.045, 0.335) @ turn(62) @ turn(9, 'Y'), "SteelBright", 1.0)


def lantern(K):
    """A small hurricane lantern: tank, burner, four guard wires, the chimney, a wire bail; its red globe is the game's own slot."""
    with K.use(CREW, 1.8):
        K.lathe("LampRed", (0, 0, 0), Z, [(0, 0.0), (0.050, 0.0), (0.054, 0.004), (0.054, 0.030), (0.046, 0.040), (0.026, 0.046), (0.024, 0.056)], 32)
        K.lathe("Brass", (0.032, 0.020, 0.040), Z, [(0.011, 0), (0.012, 0.003), (0.012, 0.010), (0, 0.011)], 14)
        K.lathe("SteelWorn", (0, 0, 0.054), Z, [(0.024, 0), (0.034, 0.004), (0.036, 0.012), (0.030, 0.016)], 28)
        K.lathe("M_Fire_LensRed", (0, 0, 0.068), Z, [(0.028, 0.0), (0.036, 0.016), (0.0385, 0.034), (0.034, 0.054), (0.026, 0.068)], 32)
        K.lathe("LampRed", (0, 0, 0.134), Z, [(0.026, 0.0), (0.034, 0.003), (0.036, 0.010), (0.028, 0.022), (0.026, 0.034), (0.034, 0.038), (0.030, 0.048), (0.012, 0.056), (0, 0.057)], 28)
        for s in (1, -1):                                                             # the air tubes and the wire guard
            K.tube("LampRed", [(s * 0.046, 0, 0.030), (s * 0.062, 0, 0.060), (s * 0.062, 0, 0.130), (s * 0.034, 0, 0.164)], 0.0058, 9, bend=0.018)
        for z in (0.086, 0.112):
            K.tube("Steel", [(0.046 * math.cos(a), 0.046 * math.sin(a), z) for a in [TAU * i / 28 for i in range(28)]], 0.0013, 5, closed=True)
        for i in range(4):
            a = TAU * i / 4 + PI / 4
            K.tube("Steel", [(0.036 * math.cos(a), 0.036 * math.sin(a), 0.066), (0.046 * math.cos(a), 0.046 * math.sin(a), 0.086), (0.046 * math.cos(a), 0.046 * math.sin(a), 0.112), (0.034 * math.cos(a), 0.034 * math.sin(a), 0.140)], 0.0013, 5)
        K.tube("Steel", [(-0.062, 0, 0.120), (-0.066, 0.020, 0.190), (-0.030, 0.034, 0.238), (0.030, 0.034, 0.238), (0.066, 0.020, 0.190), (0.062, 0, 0.120)], 0.0020, 6, bend=0.03)


def workbench(K):
    """A site joiner's trestle bench, 1.2 x 0.6 x 0.9: four legs of 4 x 2, a top of three scarred boards, a shelf; the vice, a tool roll, a hammer,
    an ammunition tin, a tin of nails. The origin is the middle of that box."""
    rg = random.Random(77)
    with K.use(CREW, 0.85), K.at(move(0, 0, -0.45)):
        for sx in (1, -1):
            for sy in (1, -1):
                with K.at(move(sx * 0.505, sy * 0.225, 0.0), turn(-sy * 3.0, 'X')):
                    K.box("TimberUp", (-0.024, -0.045, 0.0), (0.024, 0.045, 0.852), 0.004)
            K.box("TimberDark", (sx * 0.505 - 0.022 - sx * 0.044, -0.255, 0.770), (sx * 0.505 + 0.022 - sx * 0.044, 0.255, 0.852), 0.004)
            K.box("TimberDark", (sx * 0.505 - 0.020 - sx * 0.042, -0.262, 0.190), (sx * 0.505 + 0.020 - sx * 0.042, 0.262, 0.250), 0.004)
        for y, w_ in ((-0.200, 0.196), (0.0, 0.198), (0.200, 0.196)):
            z = 0.852 + rg.uniform(-0.0015, 0.0015)
            K.box("Timber", (-0.600 + rg.uniform(0, 0.012), y - w_ / 2, z), (0.600 - rg.uniform(0, 0.012), y + w_ / 2, z + 0.046), 0.005)
            for x in (-0.46, 0.46):
                for d in (-0.055, 0.055):
                    K.lathe("SteelWorn", (x, y + d, z + 0.0462), Z, [(0.0052, 0), (0.0042, 0.0008), (0, 0.0009)], 8)
        for y in (-0.165, 0.0, 0.165):
            K.box("TimberDark", (-0.570, y - 0.072, 0.250), (0.570, y + 0.072, 0.270), 0.003)
        K.tube("TimberDark", [(-0.44, 0.272, 0.255), (0.44, 0.272, 0.790)], 0.030, 4, sy=0.45)
        with K.at(move(-0.440, -0.170, 0.8985), turn(180)):                           # the vice, its jaws a finger open
            K.box("ToolGrey", (-0.060, -0.075, 0.0), (0.060, 0.060, 0.022), 0.006)
            K.box("ToolGrey", (-0.045, -0.050, 0.020), (0.045, 0.050, 0.075), 0.010)
            K.box("ToolGrey", (-0.070, 0.030, 0.060), (0.070, 0.066, 0.118), 0.008)
            K.box("ToolGrey", (-0.070, 0.088, 0.060), (0.070, 0.124, 0.118), 0.008)
            K.box("SteelBright", (-0.068, 0.064, 0.092), (0.068, 0.070, 0.119), 0.001)
            K.box("SteelBright", (-0.068, 0.084, 0.092), (0.068, 0.090, 0.119), 0.001)
            K.box("ToolGrey", (-0.018, -0.060, 0.040), (0.018, 0.150, 0.070), 0.004)
            K.cyl("SteelBright", (0, 0.120, 0.052), (0, 0.185, 0.052), 0.0125, 14, 0.002)
            K.cyl("SteelBright", (-0.090, 0.176, 0.052), (0.082, 0.176, 0.052), 0.0060, 9)
            for s in (1, -1):
                K.lathe("SteelBright", (s * 0.086, 0.176, 0.052), X * s, [(0, -0.008), (0.009, -0.006), (0.010, 0.0), (0.008, 0.006), (0, 0.007)], 10)
        with K.at(move(0.215, -0.045, 0.8985), turn(-9)):                            # the tool roll, open, half its pockets full
            P = [[(-0.190 + 0.380 * i / 24, -0.150 + 0.300 * j / 12, 0.0030 + 0.0020 * math.sin(i * 0.8 + j) + (0.012 if j == 12 else 0.0) + 0.0022 * abs(math.sin(PI * i / 3))) for i in range(25)] for j in range(13)]
            K.loft("Canvas", P, closed=False, caps=(False, False))
            K.loft("Canvas", [[(x, y, 0.0085 + 0.0030 * abs(math.sin(PI * (x + 0.19) / 0.0475))) for x, y, _ in r_] for r_ in P[:7]], closed=False, caps=(False, False))
            for i in range(8):
                x = -0.166 + 0.0475 * i
                if i in (2, 5):
                    continue
                l = 0.105 + 0.016 * (i % 3)
                K.cyl("SteelBright", (x, -0.090, 0.0125), (x, l - 0.040, 0.0130), 0.0040 + 0.0012 * (i % 2), 8, 0.001)
                K.lathe(("ToolRed", "ToolYellow", "PlasticBlack")[i % 3], (x, l - 0.045, 0.0130), Y, [(0.0045, 0), (0.0100, 0.006), (0.0085, 0.030), (0.0108, 0.052), (0.0095, 0.078), (0, 0.082)], 12)
        with K.at(move(-0.085, 0.165, 0.9000), turn(28)):                            # a claw hammer
            K.tube("Timber", [(-0.150, 0, 0.012), (0.150, 0, 0.014)], 0.0118, 9, sy=1.4)
            K.lathe("SteelWorn", (0.150, -0.062, 0.016), Y, [(0, 0), (0.0145, 0.0), (0.0150, 0.010), (0.0105, 0.022), (0.0120, 0.040), (0.0120, 0.074)], 14)
            for s in (1, -1):
                K.loft("SteelWorn", [[(0.150 + s * 0.007 + a * 0.005, 0.010, 0.016 + b * 0.010) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0.150 + s * 0.011 + a * 0.003, 0.070, 0.006 + b * 0.003) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]])
        with K.at(move(0.300, 0.040, 0.2705), turn(12)):                             # below: the ammunition tin
            K.box("Olive", (-0.140, -0.078, 0.0), (0.140, 0.078, 0.150), 0.007)
            K.box("Olive", (-0.145, -0.083, 0.146), (0.145, 0.083, 0.178), 0.006)
            for s in (1, -1):
                K.box("Olive", (-0.110, s * 0.0785 - 0.003, 0.020), (0.110, s * 0.0785 + 0.003, 0.028), 0.002)
                K.box("Olive", (-0.110, s * 0.0785 - 0.003, 0.118), (0.110, s * 0.0785 + 0.003, 0.126), 0.002)
            K.tube("SteelWorn", [(-0.055, 0, 0.178), (-0.050, 0, 0.198), (0.050, 0, 0.198), (0.055, 0, 0.178)], 0.0042, 7, bend=0.010)
            K.box("SteelWorn", (0.138, -0.022, 0.070), (0.150, 0.022, 0.165), 0.003)
            with K.at(side(-1, 0.0820, 0.0, 0.075)):
                K.text("LblYellow", "CORDAGE  TAPE", 0.017, font="Anton-Regular.ttf", edge=False, res=2, z=0.0, space=1.1)
        SITE.coil(K, move(-0.250, 0.020, 0.2712) @ turn(70), "RopeBlue", 0.120, 7, 0.0055, 33, True, "WebYellow")
        K.lathe("TinCan", (-0.02, -0.12, 0.2705), Z, [(0, 0.002), (0.036, 0.0), (0.0365, 0.090), (0.0375, 0.092), (0.0345, 0.092), (0.0340, 0.050), (0, 0.055)], 24)


# ------------------------------------------------------------------ the radio's two ends
def relay(K):
    """The relay: an olive transit case, 0.30 x 0.20 x 0.25 about the origin, ribbed and latched, its face with the lamp, speaker holes, two sockets and a
    placard; the whip on its spring."""
    with K.use(CREW, 1.6):
        K.loft("Olive", [superring(z, hx, hy, 0.18, 48) for z, hx, hy in ((-0.125, 0.140, 0.090), (-0.119, 0.148, 0.098), (0.088, 0.150, 0.100))], caps=(True, True))
        K.loft("Olive", [superring(z, hx, hy, 0.18, 48) for z, hx, hy in ((0.097, 0.150, 0.100), (0.118, 0.149, 0.099), (0.125, 0.140, 0.090))], caps=(True, True))
        K.loft("Rubber", [superring(z, 0.1515, 0.1015, 0.18, 48) for z in (0.088, 0.097)], caps=(False, False))
        for z in (-0.085, 0.020):
            K.tube("Olive", superring(z, 0.151, 0.101, 0.18, 48), 0.0060, 6, closed=True)
        for sx in (-0.095, 0.095):
            for s in (1, -1):
                K.box("Steel", (sx - 0.018, s * 0.1000 - 0.001 * s, 0.058), (sx + 0.018, s * 0.1100, 0.116), 0.003)
                K.box("SteelBright", (sx - 0.011, s * 0.1095, 0.080), (sx + 0.011, s * 0.1125, 0.106), 0.001)
        for sx in (-0.12, 0.12):
            for sy in (-0.075, 0.075):
                K.lathe("Rubber", (sx, sy, -0.138), Z, [(0, 0), (0.014, 0.0), (0.015, 0.004), (0.012, 0.014)], 12)
        K.tube("SteelWorn", [(-0.060, 0, 0.124), (-0.060, 0, 0.152), (0.060, 0, 0.152), (0.060, 0, 0.124)], 0.0050, 8, bend=0.012)
        K.tube("Rubber", [(-0.046, 0, 0.152), (0.046, 0, 0.152)], 0.0105, 10)
        with K.at(front(0.1508, 0, -0.004)):
            K.plate("PanelBlack", rrect(-0.084, -0.078, 0.084, 0.078, 0.007), t=0.006, b=0.0012, lift=0.0035)
            with K.at(move(0, 0, 0.0036)):
                for x, y in ((-0.076, -0.070), (0.076, -0.070), (-0.076, 0.070), (0.076, 0.070)):
                    K.bolt("SteelBright", (x, y, 0), Z, 0.0045, 0.0022)
                for i in range(7):
                    for j in range(5):
                        K.sheet("PitDark", [(px - 0.056 + 0.0088 * i, py - 0.044 + 0.0088 * j) for px, py in circle(0, 0, 0.0029, 8)], 0.0002)
                K.lathe("SteelBright", (0.0, 0.050, 0), Z, [(0.0125, 0), (0.0125, 0.006), (0.0095, 0.008), (0.0088, 0.004)], 20)
                K.lathe("M_Fire_LensRed", (0.0, 0.050, 0), Z, [(0.0090, 0.003), (0.0085, 0.008), (0.0050, 0.0112), (0, 0.0122)], 18)
                for x, s in ((0.026, "ANT"), (0.058, "DC 12 V")):
                    K.lathe("SteelBright", (x, -0.024, 0), Z, [(0.0125, 0), (0.0125, 0.003), (0.0095, 0.004), (0.0095, 0.014), (0.0075, 0.014), (0.0070, 0.004), (0, 0.004)], 18)
                    V.tag(K, x, -0.047, 0.028, 0.0095, "LblWhite", s)
                K.cyl("SteelBright", (0.050, 0.050, 0), (0.053, 0.057, 0.014), 0.0026, 8, 0.0006)
                K.lathe("Steel", (0.050, 0.050, 0), Z, [(0.0085, 0), (0.0085, 0.003), (0.0050, 0.005), (0.0040, 0.005)], 12)
                V.tag(K, 0.050, 0.030, 0.034, 0.0095, "LblWhite", "ON  OFF")
                V.tag(K, -0.040, 0.050, 0.062, 0.018, "LblYellow", "RELAY 1")
                V.tag(K, 0.022, 0.008, 0.108, 0.0135, "LblWhite", "LEAVE SWITCHED ON")
        K.lathe("SteelBright", (-0.115, 0.070, 0.123), Z, [(0.0135, 0), (0.0135, 0.022), (0.0080, 0.026)], 16)
        P = [(-0.115 + 0.0070 * math.cos(a), 0.070 + 0.0070 * math.sin(a), 0.148 + 0.040 * a / (TAU * 7)) for a in [TAU * i / 14 for i in range(14 * 7 + 1)]]
        K.tube("SteelBright", P, 0.0016, 5)
        K.tube("TubeBlack", [(-0.115, 0.070, 0.186), (-0.116, 0.071, 0.45), (-0.119, 0.073, 0.790)], 0.0023, 7)
        K.lathe("Rubber", (-0.119, 0.073, 0.786), Z, [(0.0030, 0), (0.0042, 0.003), (0.0030, 0.009), (0, 0.010)], 8)


def radio_base(K):
    """The rim base's mast, 3 m, the origin at half its height: tube on a braced tripod, a ground-plane aerial, the coax taped down it to a
    battery box with its handset."""
    g = -1.5
    with K.use(CREW, 0.85):
        K.cyl("Alu", (0, 0, g + 0.52), (0, 0, 0.42), 0.0205, 16, 0.002)
        K.cyl("Alu", (0, 0, 0.36), (0, 0, 1.50), 0.0170, 16, 0.002)
        K.lathe("PlasticBlack", (0, 0, 0.375), Z, [(0.021, 0), (0.030, 0.003), (0.030, 0.050), (0.0175, 0.056)], 18)
        for z in (g + 0.56, g + 0.86):
            K.lathe("SteelWorn", (0, 0, z - 0.030), Z, [(0.021, 0), (0.036, 0.002), (0.038, 0.024), (0.036, 0.056), (0.021, 0.060)], 18)
        for k in range(3):
            a = TAU * k / 3 + 0.5
            d = Vector((math.cos(a), math.sin(a), 0))
            foot = d * 0.62 + Z * (g + 0.010)
            K.tube("Alu", [d * 0.034 + Z * (g + 0.56), foot], 0.0140, 10)
            K.tube("SteelWorn", [d * 0.300 + Z * (g + 0.312), d * 0.034 + Z * (g + 0.86)], 0.0065, 7)
            K.lathe("Rubber", (foot.x, foot.y, g), Z, [(0, 0), (0.034, 0.0), (0.036, 0.006), (0.020, 0.030), (0, 0.032)], 16)
            K.tube("SteelWorn", [d * 0.62 + Vector((0, 0, g + 0.26)), d * 0.62 + Vector((0, 0, g - 0.02))], 0.0055, 6)          # a peg through each foot
        K.lathe("PlasticBlack", (0, 0, 1.485), Z, [(0.018, 0), (0.030, 0.004), (0.030, 0.050), (0.022, 0.064), (0.012, 0.070)], 18)
        for k in range(4):
            a = TAU * k / 4 + 0.3
            K.tube("Alu", [(0.026 * math.cos(a), 0.026 * math.sin(a), 1.512), (0.460 * math.cos(a), 0.460 * math.sin(a), 1.330)], 0.0036, 7)
        K.tube("SteelBright", [(0, 0, 1.55), (0.003, 0.002, 2.30)], 0.0030, 7)
        K.tube("Rubber", [(0.020, 0.010, 1.490), (0.024, 0.008, 1.00), (0.022, 0.012, 0.40), (0.026, 0.006, g + 0.64), (0.120, -0.070, g + 0.36), (0.262, -0.168, g + 0.215)], 0.0048, 7, bend=0.05)
        for z in (1.18, 0.70, 0.10, -0.38):
            K.lathe("PlasticBlack", (0.002, 0.001, z), Z, [(0.0245, 0), (0.0255, 0.001), (0.0255, 0.030), (0.0245, 0.031)], 16, mod=lambda i, r, h: 0.0012 * math.sin(i * 1.7))
    with K.use(CREW, 1.3), K.at(move(0.345, -0.205, g)):
        K.box("Olive", (-0.175, -0.125, 0.012), (0.175, 0.125, 0.150), 0.012)
        K.box("Olive", (-0.179, -0.129, 0.154), (0.179, 0.129, 0.200), 0.012)
        K.box("Rubber", (-0.176, -0.126, 0.148), (0.176, 0.126, 0.156), 0.002)
        for x in (-0.14, 0.14):
            for y in (-0.09, 0.09):
                K.cyl("Rubber", (x, y, 0), (x, y, 0.014), 0.018, 10, 0.002)
            K.box("Steel", (x - 0.018, -0.136, 0.120), (x + 0.018, -0.124, 0.178), 0.003)
        with K.at(side(-1, 0.1255, 0.0, 0.082)):
            K.plate("PanelBlack", rrect(-0.110, -0.046, 0.110, 0.046, 0.006), t=0.005, b=0.0012, lift=0.0030)
            with K.at(move(0, 0, 0.0031)):
                with K.at(move(-0.066, 0.004, 0)):
                    V.gauge(K, 0.024, needle=12, unit="V")
                for x in (0.0, 0.040, 0.080):
                    K.lathe("SteelBright", (x, 0.004, 0), Z, [(0.0125, 0), (0.0125, 0.004), (0.0095, 0.005), (0.0095, 0.014), (0.007, 0.014), (0.0065, 0.004), (0, 0.004)], 18)
                V.tag(K, 0.040, -0.030, 0.090, 0.012, "LblWhite", "RIM BASE   CH 1")
        with K.at(move(0.0, 0.010, 0.200), turn(12)):                                 # the handset in its rest
            K.box("PlasticBlack", (-0.050, -0.035, 0.0), (0.050, 0.035, 0.012), 0.004)
            K.tube("PlasticBlack", [(-0.085, 0, 0.034), (0.085, 0, 0.034)], 0.0145, 12, sy=1.3)
            for x in (-0.085, 0.085):
                K.lathe("PlasticBlack", (x, 0, 0.012), Z, [(0, 0), (0.026, 0.0), (0.029, 0.006), (0.024, 0.026), (0.012, 0.038), (0, 0.040)], 20)
            coil_ = [Vector((0.085 + 0.09 * math.sin(t * PI) + 0.0045 * math.cos(a), -0.02 - 0.085 * t + 0.0045 * math.cos(a) * 0.3, 0.016 + 0.0055 * math.sin(a) + 0.02 * math.sin(t * PI))) for t, a in [(i / 110, TAU * i / 7) for i in range(111)]]
            K.tube("PlasticBlack", coil_, 0.0017, 5)


def tin_box(K):
    """Michael Doyle's tin, 19 x 12 x 5 cm, its lid thrown back: black japan with a gilt line, worn to the tin on every edge,
    a yellowed lining, his name scratched inside the lid. Origin at the middle of its base, the lid at the back (+Y here, -Y in Unreal)."""
    LX, LY, H, r = 0.190, 0.120, 0.050, 0.012
    q = random.Random(1893)
    ring = lambda d, z, w=0.0: [(p[0] + w * math.sin(p[1] * 60 + z * 90), p[1] + w * math.cos(p[0] * 50), z) for p in rrect(-LX / 2 + d, -LY / 2 + d, LX / 2 - d, LY / 2 - d, max(0.002, r - d), 6)]
    with K.use(L2, 3.2):
        K.loft("Japanned", [ring(0.0015, 0.0), ring(0.0, 0.0015), ring(0.0, 0.024, 0.0010), ring(0.0, H - 0.005), ring(-0.0020, H - 0.0035), ring(-0.0022, H - 0.0010), ring(-0.0004, H)], caps=(True, False))
        K.loft("TinInside", [ring(-0.0004, H), ring(0.0016, H - 0.0006), ring(0.0016, 0.006), ring(0.0050, 0.0040)], caps=(False, True))
        K.sheet("OldPaper", [(p[0], p[1]) for p in rrect(-LX / 2 + 0.010, -LY / 2 + 0.008, LX / 2 - 0.007, LY / 2 - 0.012, 0.004)], 0.0044)
        for z in (0.0105, 0.0390):                                                    # the gilt line round it, gone in places
            P = ring(-0.0002, z)
            n = len(P)
            for i in range(n):
                a, b = Vector(P[i]), Vector(P[(i + 1) % n])
                m = max(1, int((b - a).length / 0.012))
                for k in range(m):
                    if q.random() < 0.24:
                        continue
                    c, d = a.lerp(b, k / m), a.lerp(b, (k + 1) / m)
                    K.add([c - Z * 0.0005, d - Z * 0.0005, d + Z * 0.0005, c + Z * 0.0005], [(0, 1, 2, 3)], "GiltLine")
        # the lid, hinged along the back edge, a little past upright
        with K.at(move(0, LY / 2 + 0.0030, H - 0.001), turn(-112.0, 'X'), move(0, -LY / 2 - 0.0030, 0)):
            lid = lambda d, z: [(p[0], p[1], z) for p in rrect(-LX / 2 - 0.0026 + d, -LY / 2 - 0.0026 + d, LX / 2 + 0.0026 - d, LY / 2 + 0.0026 - d, max(0.002, r + 0.0026 - d), 6)]
            K.loft("Japanned", [lid(0.0, 0.0), lid(-0.0008, 0.0010), lid(0.0, 0.0022), lid(0.0, 0.0105), lid(0.0022, 0.0130), lid(0.0075, 0.0136), lid(0.0095, 0.0152), lid(0.0300, 0.0166)], caps=(False, True))
            K.loft("TinInside", [lid(0.0, 0.0), lid(0.0014, 0.0004), lid(0.0014, 0.0100), lid(0.0035, 0.0120), lid(0.0300, 0.0140)][::1], caps=(False, True), flip=True)
            with K.at(move(-0.004, 0.004, 0.01360), turn(180, 'X'), turn(4)):
                K.text("Scratched", "M. Doyle", 0.021, z=0.0, font="ReenieBeanie.ttf", edge=False, res=5)
                with K.at(move(0.016, -0.027, 0.0011)):
                    K.text("Scratched", "No 3 pit  1893", 0.0125, z=0.0, font="ReenieBeanie.ttf", edge=False, res=5)
        for x in (-0.058, 0.058):                                                      # the hinges
            K.cyl("Steel", (x - 0.013, LY / 2 + 0.0030, H - 0.0005), (x + 0.013, LY / 2 + 0.0030, H - 0.0005), 0.0020, 10, 0.0004)
            K.box("Japanned", (x - 0.012, LY / 2 - 0.0002, H - 0.016), (x + 0.012, LY / 2 + 0.0010, H - 0.001), 0.0003)
        K.box("Steel", (-0.012, -LY / 2 - 0.0022, 0.030), (0.012, -LY / 2 - 0.0004, 0.044), 0.0005)      # the hasp's plate, its hasp gone
        K.lathe("Steel", (0, -LY / 2 - 0.0020, 0.037), -Y, [(0.0045, 0), (0.0045, 0.0015), (0.0025, 0.0018), (0.0025, 0.0005), (0, 0.0005)], 14)


BUILD = {
    "SM_L2_Holdall": holdall, "SM_L2_CoolBox": cool_box, "SM_L2_Chair": chair, "SM_L2_Generator": generator, "SM_L2_WorkLight": work_light, "SM_L2_BoltCutters": bolt_cutters,
    "SM_L2_Haul": haul, "SM_L2_Bedroll": bedroll, "SM_L2_Kitchen": kitchen, "SM_L2_JerryCan": jerry_can, "SM_L2_GroundSheet": ground_sheet, "SM_L2_TinBox": tin_box,
    "SM_TD_Camp_KitBag": kit_bag, "SM_TD_Camp_Lantern": lantern, "SM_TD_Camp_Workbench": workbench, "SM_TD_Radio_Relay": relay, "SM_TD_Radio_Base": radio_base,
}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {L2: 4096, CREW: 4096}
LIFT = {"SM_TD_Camp_Workbench": 0.45, "SM_TD_Radio_Relay": 0.138, "SM_TD_Radio_Base": 1.5}         # those have their origin in the air: up while they bake, so the dirt lies right
OFFSET = {n: ((i % 4) * 8.0 - 12.0, (i // 4) * 8.0 - 12.0, LIFT.get(n, 0.0)) for i, n in enumerate(BUILD)}
RENAME = {"SM_L2_WorkLight": {"LensScene": "M_L2_LED"}, "SM_TD_Camp_Lantern": {"LensRed": "M_TD_Camp_Glass"}, "SM_TD_Radio_Relay": {"LensRed": "M_TD_Radio_Lens"}}
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _h, _l in (("L2_Holdall", 1.3, 0.12, 40), ("L2_CoolBox", 1.2, 0.18, 40), ("L2_Chair", 1.9, 0.42, 40), ("L2_Generator", 1.5, 0.25, 40), ("L2_WorkLight", 3.0, 1.0, 40), ("L2_BoltCutters", 1.3, 0.0, 40), ("L2_Haul", 2.0, 0.10, 40),
                       ("L2_Bedroll", 2.6, 0.05, 40), ("L2_Kitchen", 1.3, 0.08, 40), ("L2_JerryCan", 1.1, 0.22, 40), ("L2_GroundSheet", 3.6, 0.0, 34), ("L2_TinBox", 0.52, 0.05, 36), ("TD_Camp_KitBag", 1.3, 0.18, 40), ("TD_Camp_Lantern", 0.55, 0.11, 40),
                       ("TD_Camp_Workbench", 2.0, 0.60, 38), ("TD_Radio_Relay", 0.95, 0.16, 40), ("TD_Radio_Base", 2.2, 0.55, 34)):
    _o = Vector(OFFSET["SM_" + _n])
    _o.z = 0.0
    VIEWS[_n] = (tuple(_o + Vector((_d * 0.62, -_d * 0.66, _h + _d * 0.46))), tuple(_o + Vector((0, 0, _h))), _l)


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        s = CREW if n.startswith("SM_TD_") else L2
        K.fs = [s for q in K.fs]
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
    return {"SM_L2_Holdall": [((-0.35, -0.17, 0.0), (0.35, 0.17, 0.29))], "SM_L2_CoolBox": [((-0.29, -0.20, 0.0), (0.29, 0.20, 0.367))], "SM_L2_Chair": [((-0.25, -0.27, 0.0), (0.25, 0.27, 0.46)), ((-0.31, -0.27, 0.46), (-0.18, 0.27, 0.86))],
            "SM_L2_Generator": [((-0.33, -0.25, 0.0), (0.33, 0.24, 0.49))], "SM_L2_WorkLight": [((-0.05, -0.05, 0.0), (0.05, 0.05, 1.6)), ((-0.07, -0.36, 1.58), (0.07, 0.36, 1.90))], "SM_L2_Haul": [((-0.32, -0.22, 0.0), (0.32, 0.22, 0.30)), ((0.38, -0.08, 0.0), (0.72, 0.30, 0.34))],
            "SM_L2_JerryCan": [((-0.17, -0.085, 0.0), (0.17, 0.085, 0.45))], "SM_TD_Camp_KitBag": [((-0.29, -0.20, 0.0), (0.29, 0.20, 0.36))], "SM_TD_Camp_Workbench": [((-0.60, -0.30, 0.40), (0.60, 0.30, 0.45)), ((-0.56, -0.28, -0.45), (0.56, 0.28, -0.17)), ((-0.56, -0.28, -0.17), (-0.46, 0.28, 0.40)), ((0.46, -0.28, -0.17), (0.56, 0.28, 0.40))],
            "SM_TD_Radio_Relay": [((-0.15, -0.11, -0.138), (0.155, 0.11, 0.16))], "SM_TD_Radio_Base": [((-0.03, -0.03, -1.5), (0.03, 0.03, 1.5)), ((0.165, -0.335, -1.5), (0.525, -0.075, -1.26))]}.get(name, [])


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm if f not in SURF})}))
