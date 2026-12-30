# ==========================================================================
#  THE DROP  -  what mission 1.3 adds to the hanging block, built like the rescue kit and aged and baked with it (Blender 5.3)
#  In Ana's flat (she is a structural engineer who slept beside a crack gauge, so the props under her kitchen ceiling are her own):
#    SM_Court_PropFrame   two adjustable steel props with a timber across their heads, wedged under the cracked ceiling, and the strop round the
#                         timber that carries the rope team's line: it runs through (-0.03, 0.10, 2.27). Origin on the floor midway
#                         between the props, the timber along X, 2.75 m high, the torn edge on the +Y side
#    SM_Court_PropLoose   a third prop, fallen, its pin on the chain
#    SM_Court_HeatPipes   the heating pipes along the foot of her wall (X along the wall, the wall behind at +Y): cream paint, chipped and dented
#                         where she knocks
#    SM_Court_Spoon       what she knocks with
#    SM_Court_Torch       a cheap torch lying on the floor, on (its lens keeps the slot M_Fire_LensWork)
#    SM_Court_Phone       her phone, its glass gone
#    SM_Court_Notes       her notebook of crack widths, a pencil, a steel rule
#  Hanging from what is torn, each with its origin where it hangs, so that ATDCourtCreep can swing it (tag TD_HangsFree):
#    SM_Court_Flex_A.._C  loops and ends of old cable, SM_Court_Pendant a lamp on one wire, SM_Court_Laths ceiling laths with plaster still on them,
#    SM_Court_Conduit     a steel conduit bent down, SM_Court_Aerial the roof aerial's lead with its plug
#  On the roof:
#    SM_Court_Sling       two slings round the chimney stack and the karabiner where Eli's rope starts (origin at that karabiner, the stack behind it at +Y)
#    SM_Court_Vent, SM_Court_Aerials, SM_Court_Pots, SM_Court_Hatch, SM_Court_Bucket   a vent pipe, the aerials' pole, the chimney pots, the roof hatch, a roofer's bucket
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- court        bakes and exports them (set CourtKit)
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
import td_fire_site as SITE  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, frame, move, rrect, turn  # noqa: E402

SURF = dict(SITE.SURF)
SURF.update({       # colour (linear), roughness, metallic, kind, film, dust, edge
    "PropRed": ((0.270, 0.038, 0.020), 0.62, 0.0, "blackworn", 0.95, 0.70, 1.8),          # old hire-yard paint, rubbed to rust
    "PropZinc": ((0.215, 0.210, 0.200), 0.62, 0.85, "galv", 0.95, 0.30, 0.4),
    "PropRust": ((0.078, 0.034, 0.018), 0.86, 0.0, "rust", 0.35, 0.18, 0.7),
    "Splash": ((0.360, 0.345, 0.310), 0.95, 0.0, "flat", 0.45, 0.35, 0.0),                 # cement from other jobs
    "TimberSawn": ((0.300, 0.190, 0.095), 0.84, 0.0, "wood", 0.55, 0.60, 0.9),
    "TimberEnd": ((0.200, 0.125, 0.065), 0.92, 0.0, "endgrain", 0.55, 0.45, 0.6),
    "PipePaint": ((0.520, 0.470, 0.345), 0.56, 0.0, "blackworn", 0.75, 0.75, 1.4),
    "PipeBare": ((0.330, 0.150, 0.080), 0.42, 0.9, "metal", 0.50, 0.25, 0.2),
    "Spoon": ((0.480, 0.470, 0.450), 0.30, 1.0, "metal", 0.35, 0.25, 0.2),
    "TorchBlack": ((0.020, 0.020, 0.022), 0.58, 0.0, "scuffed", 0.35, 0.60, 0.8),
    "TorchYellow": ((0.560, 0.350, 0.020), 0.55, 0.0, "scuffed", 0.35, 0.60, 0.8),
    "PhoneGlass": ((0.010, 0.011, 0.013), 0.22, 0.0, "glass", 0.55, 0.60, 0.0),
    "PhoneCase": ((0.030, 0.090, 0.110), 0.70, 0.0, "plastic", 0.40, 0.55, 0.5),
    "PhoneCrack": ((0.420, 0.440, 0.440), 0.45, 0.0, "flat", 0.10, 0.10, 0.0),
    "Page": ((0.560, 0.540, 0.470), 0.92, 0.0, "cloth", 0.40, 0.40, 0.2),
    "Cover": ((0.030, 0.034, 0.044), 0.80, 0.0, "cloth", 0.40, 0.55, 0.9),
    "Pencil": ((0.420, 0.200, 0.020), 0.62, 0.0, "plastic", 0.30, 0.40, 0.6),
    "InkNote": ((0.035, 0.040, 0.075), 0.85, 0.0, "flat", 0.0, 0.0, 0.0),
    "RuleLine": ((0.330, 0.380, 0.430), 0.92, 0.0, "flat", 0.0, 0.0, 0.0),
    "FlexGrey": ((0.300, 0.295, 0.275), 0.72, 0.0, "rubber", 0.70, 0.75, 0.0),
    "FlexBlack": ((0.020, 0.020, 0.020), 0.72, 0.0, "rubber", 0.60, 0.75, 0.0),
    "FlexWhite": ((0.500, 0.480, 0.420), 0.68, 0.0, "rubber", 0.65, 0.70, 0.0),
    "CoreRed": ((0.330, 0.022, 0.016), 0.62, 0.0, "plastic", 0.30, 0.40, 0.0),
    "CoreBlack": ((0.020, 0.020, 0.022), 0.62, 0.0, "plastic", 0.30, 0.40, 0.0),
    "CoreGreen": ((0.060, 0.200, 0.040), 0.62, 0.0, "plastic", 0.30, 0.40, 0.0),
    "CopperEnd": ((0.550, 0.235, 0.110), 0.36, 1.0, "metal", 0.25, 0.15, 0.0),
    "LathWood": ((0.250, 0.160, 0.085), 0.90, 0.0, "wood", 0.60, 0.80, 0.7),
    "PlasterOld": ((0.470, 0.420, 0.350), 0.95, 0.0, "flat", 0.55, 0.55, 0.8),
    "PlasterSkin": ((0.560, 0.520, 0.440), 0.88, 0.0, "plastic", 0.80, 0.45, 0.8),
    "ShadeGreen": ((0.030, 0.085, 0.050), 0.52, 0.0, "blackworn", 0.60, 0.35, 0.8),
    "ShadeWhite": ((0.560, 0.550, 0.500), 0.55, 0.0, "plastic", 0.60, 0.50, 0.4),
    "BulbGlass": ((0.420, 0.410, 0.380), 0.25, 0.0, "glass", 0.60, 0.50, 0.0),
    "ConduitZinc": ((0.330, 0.325, 0.310), 0.55, 0.9, "galv", 0.85, 0.55, 0.4),
    "SlingBlue": ((0.030, 0.080, 0.290), 0.82, 0.0, "cloth", 0.30, 0.20, 0.5),
    "SlingOrange": ((0.560, 0.150, 0.020), 0.82, 0.0, "cloth", 0.30, 0.20, 0.5),
    "PadGrey": ((0.090, 0.095, 0.090), 0.92, 0.0, "cloth", 0.50, 0.25, 0.4),
    "LeadGrey": ((0.130, 0.135, 0.145), 0.62, 0.55, "metal", 0.80, 0.30, 0.6),
    "CowlTerra": ((0.300, 0.115, 0.055), 0.92, 0.0, "plastic", 0.95, 0.25, 0.7),
    "AerialAlu": ((0.400, 0.400, 0.395), 0.52, 0.95, "galv", 0.90, 0.15, 0.3),
    "HatchFelt": ((0.040, 0.041, 0.043), 0.93, 0.0, "plastic", 0.75, 0.35, 0.8),
    "HatchPaint": ((0.150, 0.180, 0.165), 0.62, 0.0, "blackworn", 0.85, 0.20, 1.2),
    "BucketBlack": ((0.018, 0.018, 0.019), 0.62, 0.0, "scuffed", 0.60, 0.25, 0.8),
    "Bitumen": ((0.008, 0.008, 0.009), 0.34, 0.0, "plastic", 0.10, 0.10, 0.0),
})
KIT = "CourtKit"


def wob(t, s, k=1.0):
    return k * (0.6 * math.sin(t * 5.1 + s) + 0.4 * math.sin(t * 11.7 + 2.3 * s))


# ------------------------------------------------------------------ the props
def prop(K, h=2.60, out=1.45, seed=0, splash=True):
    """An adjustable steel prop standing on z = 0, h high: base plate, outer tube with its thread and collar, inner tube with its holes, the
    pin with its chain, head plate. Its feet have stood in a lot of concrete."""
    rg = random.Random(seed)
    for z in (0.006, h):                                                             # plates with four holes, welded on
        with K.at(move(0, 0, z)):
            K.plate("PropRust", rrect(-0.075, -0.075, 0.075, 0.075, 0.006, 2), [circle(sx * 0.052, sy * 0.052, 0.0085, 10) for sx in (-1, 1) for sy in (-1, 1)], t=0.006, b=0.001, back=True)
    K.lathe("PropRust", (0, 0, 0.006), Z, [(0.036, 0), (0.0305, 0.006)], 20)
    K.lathe("PropRed", (0, 0, 0.006), Z, [(0.0302, 0.0), (0.0302, out - 0.26)], 20)
    n, prof = 26, []                                                                 # the rolled thread at its upper end
    for i in range(n + 1):
        z = out - 0.26 + 0.25 * i / n
        prof += [(0.0302, z), (0.0322, z + 0.0032), (0.0302, z + 0.0064)]
    K.lathe("PropZinc", (0, 0, 0.006), Z, prof + [(0.0302, out), (0.0262, out + 0.001)], 20)
    zc = out - 0.075                                                                 # the collar: a cast nut with two ears
    K.lathe("PropRust", (0, 0, zc), Z, [(0.032, 0), (0.044, 0.002), (0.047, 0.010), (0.047, 0.030), (0.043, 0.036), (0.032, 0.038)], 18)
    for s in (1, -1):
        K.box("PropRust", (s * 0.044, -0.010, zc + 0.006), (s * 0.092, 0.010, zc + 0.030), 0.005)
    K.tube("PropRust", [(0.080, 0, zc + 0.018), (0.120, 0.006, zc + 0.022), (0.205, 0.022, zc + 0.020)], 0.0075, 8, bend=0.02)
    inner = h - out - 0.012
    K.lathe("PropZinc", (0, 0, out - 0.01), Z, [(0.0240, 0), (0.0240, inner + 0.01)], 18)
    for i in range(int(inner / 0.10)):                                               # its holes, through and through
        z = out + 0.055 + 0.10 * i
        for s in (1, -1):
            K.lathe("PitDark", (0, s * 0.0236, z), (0, s, 0), [(0.0072, 0.0005), (0.0, 0.0005)], 12)
    zp = zc + 0.052                                                                  # the pin, a G of bar pushed through, chained to the collar
    K.tube("PropZinc", [(0.0, 0.062, zp), (0.0, -0.058, zp), (0.0, -0.075, zp - 0.014), (0.0, -0.072, zp - 0.070), (0.0, -0.046, zp - 0.086)], 0.0062, 8, bend=0.014)
    P = [Vector((0.030 * math.sin(t * 2.6), -0.062 + 0.030 * t, zp - 0.080 - 0.075 * math.sin(PI * min(t, 1.0)) + 0.045 * t)) for t in [i / 11 for i in range(12)]]
    for i in range(11):
        K.tube("PropZinc", [P[i], (P[i] + P[i + 1]) / 2 + Vector((0.003 * (-1) ** i, 0, 0)), P[i + 1]], 0.0020, 5)
    if splash:
        for _ in range(26):
            a, z, r = rg.random() * TAU, abs(rg.gauss(0, 0.16)) + 0.012, rg.uniform(0.003, 0.012)
            c = Vector((0.0300 * math.cos(a), 0.0300 * math.sin(a), z))
            d = Vector((math.cos(a), math.sin(a), 0))
            K.lathe("Splash", c, d, [(r, 0.0002), (r * 0.7, 0.0022), (0, 0.0030)], 7, mod=lambda i, r_, h_: r_ * 0.25 * math.sin(i * 2.4 + a * 7))


def prop_frame(K):
    """Two props 1.90 m apart, a sawn 150 x 75 across their heads tight under the ceiling (2.75 m), folding wedges, and round its middle the strop
    with the karabiner and the pulley for the guide line."""
    with K.use(KIT, 1.0):
        for s, t, sd in ((1, 38.0, 3), (-1, -70.0, 8)):
            with K.at(move(s * 0.95, 0, 0), turn(t)):
                prop(K, 2.575, 1.50 + 0.03 * s, sd)
        z0, z1 = 2.575, 2.725
        # the beam: sawn faces a little out of true, its ends checked
        xs = [-1.14 + 2.28 * i / 30 for i in range(31)]
        rings = []
        for i, x in enumerate(xs):
            a, b = 0.0375 + wob(x, 1.0, 0.0011), 0.0375 + wob(x, 4.0, 0.0011)
            lo, hi = z0 + (wob(x, 2.0, 0.0010) if 1 < i < 29 else 0), z1 + wob(x, 7.0, 0.0012)
            c = 0.004
            rings.append([(x, -a + c, lo), (x, b - c, lo), (x, b, lo + c), (x, b, hi - c), (x, b - c, hi), (x, -a + c, hi), (x, -a, hi - c), (x, -a, lo + c)])
        K.loft("TimberSawn", rings, caps=(False, False))
        K.add(rings[0], [tuple(range(8))[::-1]], "TimberEnd")
        K.add(rings[-1], [tuple(range(8))], "TimberEnd")
        for s in (1, -1):                                                            # pairs of folding wedges between the timber and the ceiling
            for k, (dx, h0, h1) in enumerate(((-0.055, 0.003, 0.024), (0.030, 0.024, 0.004))):
                x = s * 0.80 + dx
                vs = [(x - 0.08, -0.030, z1), (x + 0.08, -0.030, z1), (x + 0.08, 0.026, z1), (x - 0.08, 0.026, z1), (x - 0.08, -0.030, z1 + h0), (x + 0.08, -0.030, z1 + h1), (x + 0.08, 0.026, z1 + h1), (x - 0.08, 0.026, z1 + h0)]
                K.add([(p[0], p[1] + 0.010 * k, p[2]) for p in vs], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "TimberSawn")
        # the strop: a 25 mm sling twice round the timber beside a rag of carpet that saves it from the corners, its two bights down to the karabiner
        K.box("PadGrey", (-0.085, -0.044, z0 - 0.006), (0.085, 0.044, z0 - 0.0005), 0.002)
        for s in (1, -1):
            K.box("PadGrey", (-0.085, s * 0.0395, z0 - 0.006), (0.080, s * 0.0440, z0 + 0.055 + 0.012 * s), 0.0015)
        web = [(-0.0125, -0.0011), (0.0125, -0.0011), (0.0125, 0.0011), (-0.0125, 0.0011)]
        for x, k in ((-0.034, 0.0), (0.034, 0.004)):
            a, b, c = 0.0465, z1 + 0.0025, Vector((-0.029, 0.099, 2.3620 - k * 0.5))        # the bight in the karabiner, which hangs plumb in a block that leans and is drawn out by the line
            P = [c + Vector((x * 0.10, 0.008, 0)), c + Vector((x * 0.16, 0.0125, 0.012)), Vector((x, a, z0 - 0.012)), Vector((x, a, z0 + 0.03)), Vector((x, 0.0400, b - 0.004)), Vector((x, 0.034, b)), Vector((x, -0.034, b)), Vector((x, -0.0400, b - 0.004)), Vector((x, -a, z0 + 0.03)), Vector((x, -a, z0 - 0.004)), c + Vector((x * 0.16, -0.0125, 0.012)), c + Vector((x * 0.10, -0.008, 0))]
            K.sweep("SlingBlue" if x < 0 else "SlingOrange", fillet(P, 0.004, 3, True), web, closed=True, up=(1, 0, 0))
        SITE.krab(K, frame((-0.030, 0.100, 2.315), (0, 1, 0), (0, 0, 1), (1, 0, 0)), "Alu", 1.0)


def prop_loose(K):
    """The third prop, lying: its inner tube run out a hand's length."""
    with K.use(KIT, 0.8):
        with K.at(move(-0.86, 0, 0.0765), turn(90, 'Y'), turn(33)):
            prop(K, 1.86, 1.45, 15)


# ------------------------------------------------------------------ by her side
def heat_pipes(K):
    """Two 22 mm pipes 2.3 m along the skirting, 0.10 and 0.17 m up, with saddle clips, a tee and a branch that rises at the end; painted with the
    skirting year after year; bare copper and dents about X = 0, where she has been knocking."""
    with K.use(KIT, 1.0):
        r = 0.0112
        for z, y, s in ((0.100, -0.030, 1.0), (0.170, -0.030, 5.0)):
            P, rad = [], []
            for i in range(93):
                x = -1.15 + 2.30 * i / 92
                P.append(Vector((x, y + wob(x, s, 0.0011), z + wob(x * 0.8, s + 2, 0.0013))))
            hot = [i for i, p in enumerate(P) if abs(p.x - (0.02 if z > 0.12 else -0.06)) < (0.075 if z > 0.12 else 0.045)]
            a, b = hot[0], hot[-1]
            K.tube("PipePaint", P[:a + 1], r, 14, caps=False)
            K.tube("PipeBare", P[a:b + 1], r * 0.985, 14, caps=False)
            K.tube("PipePaint", P[b:], r, 14, caps=False)
            for x in (-0.95, -0.25, 0.55, 1.05):                                     # clips
                K.lathe("PipePaint", (x - 0.008, y, z), X, [(r + 0.0002, 0), (r + 0.0030, 0.0), (r + 0.0030, 0.016), (r + 0.0002, 0.016)], 14)
                K.box("PipePaint", (x - 0.008, y + r, z - 0.006), (x + 0.008, -0.0005, z + 0.006), 0.001)
        K.lathe("PipePaint", (0.80, -0.030, 0.170), X, [(r, 0), (0.0142, 0.001), (0.0142, 0.034), (r, 0.035)], 14)      # the tee and its riser
        K.lathe("PipePaint", (0.817, -0.030, 0.170), Z, [(0.0138, 0.0), (0.0138, 0.028), (r, 0.029)], 14)
        K.tube("PipePaint", [(0.817, -0.030, 0.195), (0.819, -0.030, 0.40), (0.817, -0.031, 0.62), (0.817, -0.030, 0.74)], r * 0.72, 12)
        K.lathe("Brass", (0.817, -0.030, 0.735), Z, [(0.0, 0), (0.0125, 0.0), (0.0130, 0.004), (0.0130, 0.022), (0.0100, 0.026), (0.0060, 0.040), (0, 0.041)], 6)
        rg = random.Random(12)
        for _ in range(16):                                                          # flakes of its paint on the floor
            x, y, q = rg.gauss(0.0, 0.10), -0.045 - abs(rg.gauss(0, 0.05)), rg.uniform(0.002, 0.007)
            a = rg.random() * TAU
            K.add([(x + q * math.cos(a + k * 1.6) * (0.6 + 0.4 * rg.random()), y + q * math.sin(a + k * 1.6), 0.0012) for k in range(4)], [(0, 1, 2, 3)], "PipePaint")


def spoon(K):
    """A tablespoon, its bowl flattened by the pipe."""
    with K.use(KIT, 2.2):
        rings = []
        for i in range(27):
            t = i / 26
            x = -0.095 + 0.190 * t
            if t < 0.30:                                                             # the bowl
                u = t / 0.30
                w = 0.0215 * math.sqrt(max(0.0, 1 - ((u - 0.52) / 0.56) ** 2)) + 0.0015
                d = 0.0072 * math.sin(PI * min(1.0, u * 0.98 + 0.01))
            else:
                u = (t - 0.30) / 0.70
                w, d = 0.0034 + 0.0062 * u ** 1.6, 0.0
            z = 0.0088 + 0.010 * math.sin(PI * max(0.0, (t - 0.28) / 0.72)) * 0.9
            z = z if t > 0.28 else 0.0088
            top = [(x, -w + 2 * w * k / 6, z - d * (1 - ((k - 3) / 3) ** 2)) for k in range(7)]
            bot = [(x, w - 2 * w * k / 6, z - 0.0013 - d * (1 - ((k - 3) / 3) ** 2)) for k in range(7)]
            rings.append(top + bot)
        K.loft("Spoon", rings)


def torch(K):
    """A 190 mm torch lying on its side, pointing along +X, on: black grip with ribs, yellow head, the lens glows."""
    with K.use(KIT, 1.8), K.at(move(0, 0, 0.0265)):
        K.lathe("TorchBlack", (-0.105, 0, 0), X, [(0, 0), (0.0150, 0.0), (0.0172, 0.003), (0.0172, 0.018), (0.0160, 0.020)] + [p for i in range(13) for p in ((0.0160, 0.022 + i * 0.007), (0.0170, 0.0232 + i * 0.007), (0.0170, 0.0268 + i * 0.007), (0.0160, 0.028 + i * 0.007))] + [(0.0165, 0.116)], 24)
        K.lathe("TorchYellow", (0.011, 0, 0), X, [(0.0168, 0), (0.0180, 0.002), (0.0180, 0.014), (0.0255, 0.038), (0.0262, 0.041), (0.0262, 0.060), (0.0240, 0.0625), (0.0228, 0.0610)], 28)
        K.lathe("Chrome", (0.0715, 0, 0), X, [(0.0228, 0), (0.0175, -0.012), (0.0070, -0.020), (0.0, -0.0205)], 24, flip=False)
        K.lathe("M_Fire_LensWork", (0.0708, 0, 0), X, [(0.0226, 0), (0.0, 0.0006)], 24)
        K.box("TorchYellow", (-0.022, -0.006, 0.0150), (0.004, 0.006, 0.0196), 0.002)
        K.tube("WebBlack", [(-0.104, 0.0, 0.0), (-0.122, 0.010, -0.012), (-0.150, 0.045, -0.0245), (-0.190, 0.040, -0.0250), (-0.185, 0.004, -0.0250), (-0.140, -0.010, -0.0240), (-0.106, 0.002, -0.004)], 0.0016, 6, bend=0.012)


def phone(K):
    """Her phone, face up, a star of cracks from one corner, dust in them."""
    with K.use(KIT, 2.4):
        K.plate("PhoneCase", rrect(-0.0755, -0.0375, 0.0755, 0.0375, 0.0095, 5), t=0.0095, b=0.0022, back=True, lift=0.0095)
        with K.at(move(0, 0, 0.0101)):
            K.plate("PhoneGlass", rrect(-0.0730, -0.0350, 0.0730, 0.0350, 0.0080, 5), t=0.0006, b=0.0003)
        rg = random.Random(77)
        o = Vector((0.050, 0.022))
        spokes = []
        for i in range(13):
            a = TAU * i / 13 + rg.uniform(-0.18, 0.18)
            p, pts = o.copy(), [o.copy()]
            l = rg.uniform(0.02, 0.11)
            for _ in range(7):
                a += rg.gauss(0, 0.16)
                p = p + Vector((math.cos(a), math.sin(a))) * l / 7
                if abs(p.x) > 0.0725 or abs(p.y) > 0.0345:
                    break
                pts.append(p.copy())
            spokes.append(pts)
        for i, pts in enumerate(spokes):
            for a, b in zip(pts, pts[1:]):
                d = (b - a).normalized()
                n = Vector((-d.y, d.x)) * 0.00022
                K.add([(a.x - n.x, a.y - n.y, 0.01028), (b.x - n.x, b.y - n.y, 0.01028), (b.x + n.x, b.y + n.y, 0.01028), (a.x + n.x, a.y + n.y, 0.01028)], [(0, 1, 2, 3)], "PhoneCrack")
            q = spokes[(i + 1) % len(spokes)]
            for k in (1, 2, 4):
                if len(pts) > k and len(q) > k and (pts[k] - q[k]).length < 0.03:
                    a, b = pts[k], q[k]
                    d = (b - a).normalized()
                    n = Vector((-d.y, d.x)) * 0.00018
                    K.add([(a.x - n.x, a.y - n.y, 0.01030), (b.x - n.x, b.y - n.y, 0.01030), (b.x + n.x, b.y + n.y, 0.01030), (a.x + n.x, a.y + n.y, 0.01030)], [(0, 1, 2, 3)], "PhoneCrack")


def notes(K):
    """An A5 notebook, open: dates and millimetres in two columns, a sketch of the crack; a pencil in the fold, a steel rule across it."""
    with K.use(KIT, 2.0):
        for s in (-1, 1):
            K.box("Cover", (0.002 if s > 0 else -0.156, -0.108, 0.0), (0.156 if s > 0 else -0.002, 0.108, 0.0024), 0.001)
            rings = []
            for j in range(2):
                y = -0.104 + 0.208 * j
                rings.append([(s * (0.001 + 0.150 * i / 14), y, 0.0026 + 0.0092 * math.exp(-((i / 14 - 0.12) / 0.22) ** 2) * (1 if i else 0.35) + 0.0040 * (1 - i / 14)) for i in range(15)])
            f = [(i, i + 1, 15 + i + 1, 15 + i) for i in range(14)]
            K.add(rings[0] + rings[1], f if s > 0 else [q[::-1] for q in f], "Page")
            for j, y in enumerate((-0.104, 0.104)):                                  # the block of pages' edge
                top_ = rings[j]
                K.add(top_ + [(p[0], y, 0.0024) for p in top_], [((i, 15 + i, 16 + i, i + 1) if (j == 0) == (s > 0) else (i, i + 1, 16 + i, 15 + i)) for i in range(14)], "Page")
        zt = lambda x: 0.0026 + 0.0092 * math.exp(-((abs(x) / 0.150 - 0.12) / 0.22) ** 2) + 0.0040 * (1 - abs(x) / 0.150) + 0.0004
        rows = [("2 Dec", "0.4"), ("6 Dec", "0.6"), ("9 Dec", "0.9"), ("12 Dec", "1.6"), ("14 Dec", "2.1"), ("16 Dec", "3.4"), ("18 Dec", "5.0"), ("19 Dec", "8.5"), ("20 Dec", "council: no")]
        for i, (a, b) in enumerate(rows):
            y = 0.078 - i * 0.0185
            for x, t, w in ((-0.112, a, 0.045), (-0.058, b, 0.045 if i < 8 else 0.058)):
                with K.at(move(x, y, zt(x)), turn(-2.0 if x < -0.08 else 0.0, 'Y')):
                    K.text("InkNote", t, 0.0145, z=0.0, font="ReenieBeanie.ttf", edge=False, res=3, fit=w)
        rg, p, a = random.Random(5), Vector((0.045, 0.085)), -1.45                    # the crack, drawn from the ceiling down
        for i in range(26):
            a += rg.gauss(0, 0.35)
            a = max(-2.2, min(-0.9, a))
            q = p + Vector((math.cos(a), math.sin(a))) * 0.0065
            d = (q - p).normalized()
            n = Vector((-d.y, d.x)) * (0.00045 + 0.0004 * i / 26)
            K.add([(p.x - n.x, p.y - n.y, zt(p.x)), (q.x - n.x, q.y - n.y, zt(q.x)), (q.x + n.x, q.y + n.y, zt(q.x)), (p.x + n.x, p.y + n.y, zt(p.x))], [(0, 1, 2, 3)], "InkNote")
            p = q
        K.cyl("Pencil", (0.012, -0.070, 0.0165), (0.030, 0.080, 0.0150), 0.0036, 6)
        K.cyl("TimberSawn", (0.030, 0.080, 0.0150), (0.0322, 0.0980, 0.0148), 0.0036, 6, r2=0.0008)
        with K.at(move(0.105, 0.010, zt(0.10) + 0.0004), turn(76)):
            K.box("Spoon", (-0.080, -0.0095, 0.0), (0.080, 0.0095, 0.0009), 0.0002)
            for i in range(31):
                K.box("InkNote", (-0.075 + i * 0.005 - 0.0002, -0.0092, 0.0009), (-0.075 + i * 0.005 + 0.0002, -0.0092 + (0.0060 if i % 2 == 0 else 0.0035), 0.0010), 0.0)


# ------------------------------------------------------------------ what hangs from the torn floors
def cores(K, p, d, seed, n=3, l=0.05):
    """A cable's end: the sheath cut back, its cores apart, copper showing."""
    rg = random.Random(seed)
    d = Vector(d).normalized()
    u = d.cross(X if abs(d.x) < 0.8 else Y).normalized()
    w = d.cross(u)
    for i in range(n):
        a = TAU * i / n + rg.uniform(-0.4, 0.4)
        o = (u * math.cos(a) + w * math.sin(a))
        q0 = Vector(p) + o * 0.0018
        q1 = q0 + d * l * 0.5 + o * rg.uniform(0.004, 0.012)
        q2 = q1 + d * l * rg.uniform(0.3, 0.6) + o * rg.uniform(0.004, 0.016)
        K.tube(("CoreRed", "CoreBlack", "CoreGreen")[i % 3], fillet([q0, q1, q2], 0.01, 2), 0.0017, 6)
        K.tube("CopperEnd", [q2, q2 + (q2 - q1).normalized() * rg.uniform(0.010, 0.020)], 0.0009, 5)


def flex(kind):
    def fn(K):
        with K.use(KIT, 1.0):
            if kind == 0:                                                            # one long end with a kink, one short
                P = [Vector((0.02 * math.sin(3 * t) + 0.05 * t * t, 0.015 * math.sin(5 * t), -1.32 * t)) for t in [i / 26 for i in range(27)]]
                K.tube("FlexGrey", P, 0.0052, 8)
                cores(K, P[-1], P[-1] - P[-2], 3)
                Q_ = [Vector((0.03 + 0.10 * math.sin(2.2 * t), -0.03 - 0.07 * t, -0.58 * t)) for t in [i / 14 for i in range(15)]]
                K.tube("FlexGrey", Q_, 0.0045, 7)
                cores(K, Q_[-1], Q_[-1] - Q_[-2], 9)
            elif kind == 1:                                                          # a loop pulled out of its clips, and a bundle of three
                P = [Vector((-0.30 + 0.60 * t, 0.02 * math.sin(6 * t), -0.92 * (1 - (2 * t - 1) ** 2) ** 0.8)) for t in [i / 34 for i in range(35)]]
                K.tube("FlexBlack", P, 0.0068, 8)
                for k in range(3):
                    R = [Vector((0.06 + 0.02 * k + 0.05 * math.sin(2.8 * t + k), 0.02 * k, -(0.55 + 0.21 * k) * t)) for t in [i / 16 for i in range(17)]]
                    K.tube("FlexGrey" if k else "FlexWhite", R, 0.0042, 7)
                    cores(K, R[-1], R[-1] - R[-2], 20 + k, l=0.04)
            else:                                                                    # a socket still on its cable
                P = [Vector((0.03 * math.sin(4 * t), 0.02 * math.sin(3 * t + 1), -0.86 * t)) for t in [i / 20 for i in range(21)]]
                K.tube("FlexGrey", P, 0.0052, 8)
                with K.at(Matrix.Translation(P[-1]), turn(18, 'Y'), turn(25)):
                    K.box("PropZinc", (-0.066, -0.018, -0.080), (0.066, 0.020, -0.002), 0.004)
                    K.box("ShadeWhite", (-0.073, -0.027, -0.084), (0.073, -0.018, 0.002), 0.003)
                    for x in (-0.034, 0.034):
                        for dx, dz, a, b in ((0, 0.014, 0.0022, 0.0042), (-0.010, -0.006, 0.0036, 0.0020), (0.010, -0.006, 0.0036, 0.0020)):
                            K.box("PitDark", (x + dx - a, -0.0275, -0.040 + dz - b), (x + dx + a, -0.0268, -0.040 + dz + b), 0.0)
    return fn


def pendant(K):
    """A kitchen lamp hanging by one wire, its shade buckled, the bulb broken in its holder."""
    with K.use(KIT, 1.2):
        P = [Vector((0.012 * math.sin(4 * t), 0.01 * math.sin(3 * t), -0.74 * t)) for t in [i / 16 for i in range(17)]]
        K.tube("FlexWhite", P, 0.0032, 7)
        R = [Vector((0.006, 0, 0)), Vector((0.05, 0.02, -0.10)), Vector((0.03, 0.05, -0.24)), Vector((0.055, 0.045, -0.31))]
        K.tube("CoreRed", fillet(R, 0.05, 4), 0.0015, 6)
        with K.at(Matrix.Translation(P[-1]), turn(24, 'X'), turn(9, 'Y')):
            K.lathe("ShadeWhite", (0, 0, 0.004), -Z, [(0, 0), (0.016, 0.001), (0.021, 0.010), (0.021, 0.055), (0.018, 0.060), (0.018, 0.082), (0.0145, 0.083)], 20)
            bent = lambda i, r_, h_: -0.030 * r_ / 0.15 * max(0.0, math.cos((i - 9) * TAU / 40)) ** 3 + 0.004 * r_ / 0.15 * math.sin(i * 1.3)
            prof = [(0.022, 0.030), (0.040, 0.040), (0.105, 0.105), (0.150, 0.150), (0.153, 0.156)]
            K.lathe("ShadeGreen", (0, 0, 0), -Z, prof[::1], 40, mod=bent)
            K.lathe("ShadeWhite", (0, 0, -0.0030), -Z, [(r_ - 0.0022, h_) for r_, h_ in prof[::-1]], 40, mod=bent)
            K.lathe("Brass", (0, 0, -0.080), -Z, [(0.0128, 0.0), (0.0128, 0.022), (0.0100, 0.026)], 16)
            rg = random.Random(6)
            for i in range(9):                                                       # what is left of the bulb
                a0 = TAU * i / 9
                q = rg.uniform(0.006, 0.026)
                A, B = [Vector((0.0105 * math.cos(a), 0.0105 * math.sin(a), -0.104)) for a in (a0, a0 + TAU / 9)]
                C = (A + B) / 2 * 1.45 + Vector((0, 0, -q))
                K.add([A, B, C], [(0, 1, 2), (2, 1, 0)], "BulbGlass")


def laths(K):
    """A piece of ceiling that hangs on by its wires: seven laths a hand apart, plaster keys still squeezed between them, the paint side out."""
    rg = random.Random(31)
    with K.use(KIT, 0.9):
        for i in range(9):
            z = -0.030 - 0.0365 * i
            a, b = -0.42 - rg.uniform(0, 0.12), 0.40 + rg.uniform(0, 0.16)
            y = 0.030 * math.sin(i * 0.5) * 0.5
            rings = [[(x, y - 0.0035 + wob(x, i, 0.002), z - 0.0125), (x, y + 0.0035 + wob(x, i, 0.002), z - 0.0125), (x, y + 0.0035 + wob(x, i, 0.002), z + 0.0125), (x, y - 0.0035 + wob(x, i, 0.002), z + 0.0125)] for x in [a + (b - a) * k / 8 for k in range(9)]]
            K.loft("LathWood", [[r[k] for k in (0, 1, 2, 3)][::-1] for r in rings][::1])
        # the plaster: a torn sheet on the side that was the room's, broken through here and there, and lumps of it squeezed through between the laths
        def torn(cx, cz, rx, rz, n, rough, sd):
            q = []
            for i in range(n):
                a = TAU * i / n
                k = 1.0 + rough * (0.55 * math.sin(3 * a + sd) + 0.35 * math.sin(7 * a + 2.1 * sd) + 0.45 * rg.uniform(-1, 1))
                q.append((cx + rx * k * math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)), cz + rz * k * math.copysign(abs(math.sin(a)) ** 0.62, math.sin(a))))
            return q
        with K.at(frame((0.0, -0.0205, 0.0), X, Z, -Y)):
            K.plate("PlasterSkin", torn(-0.015, -0.175, 0.415, 0.170, 72, 0.055, 1.7), [torn(-0.23, -0.10, 0.060, 0.034, 18, 0.22, 0.4), torn(0.10, -0.205, 0.085, 0.045, 22, 0.24, 2.2), torn(0.27, -0.09, 0.030, 0.022, 14, 0.22, 4.0), torn(-0.12, -0.265, 0.034, 0.026, 14, 0.24, 5.1)],
                    t=0.0125, b=0.0014, back=True, wall="PlasterOld")
        for i in range(60):
            x, z = rg.uniform(-0.38, 0.36), -0.030 - 0.0365 * (rg.randrange(8) + 0.5)
            r_ = rg.uniform(0.006, 0.013)
            K.lathe("PlasterOld", (x, 0.001, z), Y, [(r_, 0), (r_ * 1.25, 0.008), (r_ * 0.8, 0.014), (0, 0.016)], 7, mod=lambda a, r1, h1: r1 * 0.3 * math.sin(a * 2.1 + x * 90))
        for x in (-0.31, 0.27):                                                      # the wires it hangs by
            K.tube("PropRust", [(x, 0, -0.02), (x * 0.6, 0.004, 0.10), (x * 0.1, 0.0, 0.235)], 0.0012, 5, bend=0.03)


def conduit(K):
    """A 20 mm steel conduit bent down where the floor broke, a box half off it, its wires out."""
    with K.use(KIT, 1.0):
        P = fillet([(0, 0, 0), (0.03, 0.02, -0.30), (0.10, 0.03, -0.52), (0.13, 0.03, -1.05)], 0.10, 6)
        K.tube("ConduitZinc", P, 0.0100, 12)
        K.lathe("ConduitZinc", P[-1] + Vector((0, 0, 0.03)), (P[-1] - P[-2]), [(0.0100, 0), (0.0135, 0.001), (0.0135, 0.036), (0.0100, 0.037)], 12)
        with K.at(Matrix.Translation(Vector((0.095, 0.03, -0.50))), turn(20, 'Y')):
            K.lathe("ConduitZinc", (0, -0.028, 0), Y, [(0, 0), (0.030, 0.0), (0.0325, 0.002), (0.0325, 0.030), (0.030, 0.030), (0.029, 0.004), (0, 0.004)], 22)
        for k in range(3):
            R = [P[-1], P[-1] + Vector((0.004 * k, 0.004, -0.05)), P[-1] + Vector((0.03 * (k - 1), 0.02 * (k % 2), -0.12 - 0.05 * k))]
            K.tube(("CoreRed", "CoreBlack", "CoreGreen")[k], fillet(R, 0.02, 3), 0.0018, 6)


def aerial_lead(K):
    """The brown lead from the roof's aerial with the plug that was pulled out of somebody's television."""
    with K.use(KIT, 0.9):
        P = [Vector((0.05 * math.sin(2.1 * t) + 0.02 * math.sin(9 * t), 0.04 * math.sin(3.3 * t), -3.15 * t)) for t in [i / 48 for i in range(49)]]
        K.tube("Board", P, 0.0034, 7)
        d = (P[-1] - P[-2]).normalized()
        K.lathe("ShadeWhite", P[-1], d, [(0.0034, 0), (0.0058, 0.001), (0.0062, 0.018), (0.0048, 0.020)], 12)
        K.lathe("Alu", P[-1] + d * 0.020, d, [(0.0048, 0), (0.0047, 0.012), (0.0040, 0.0125), (0, 0.0125)], 12)


# ------------------------------------------------------------------ the roof
STACK = (0.98, 0.46)                              # the chimney stack's plan (its long side along X), brick to brick


def sling(K):
    """Two slings round the stack at two heights, padded at the corners, brought together in one steel karabiner: the origin. Its front face stands
    0.52 m behind the origin."""
    with K.use(KIT, 1.0):
        w, d, y0 = STACK[0] / 2 + 0.006, STACK[1] + 0.006, 0.52
        web = [(-0.0125, -0.0011), (0.0125, -0.0011), (0.0125, 0.0011), (-0.0125, 0.0011)]
        for z, mat, lean in ((0.10, "SlingBlue", 0.0), (0.21, "SlingOrange", 0.02)):
            P = [(0.0, 0.014, 0.0), (-w * 0.985, y0 - 0.004, z * 0.98), (-w, y0 + 0.02, z), (-w, y0 + d - 0.01, z + lean), (-w + 0.01, y0 + d, z + lean), (w - 0.01, y0 + d, z + lean), (w, y0 + d - 0.01, z), (w, y0 + 0.02, z), (w * 0.985, y0 - 0.004, z * 0.98)]
            K.sweep(mat, fillet(P, 0.012, 3, True), web, closed=True, up=(0, 0, 1))
            for s in (1, -1):                                                        # scraps of fire hose at the corners
                K.box("HoseRed", (s * w - 0.002 if s > 0 else -w - 0.004, y0 - 0.006, z - 0.030), (s * w + 0.004 if s > 0 else -w + 0.002, y0 + 0.085, z + 0.030), 0.0015)
                K.box("HoseRed", (s * (w - 0.075), y0 - 0.006, z - 0.030) if s > 0 else (-w, y0 - 0.006, z - 0.030), (w, y0 - 0.0005, z + 0.030) if s > 0 else (-w + 0.075, y0 - 0.0005, z + 0.030), 0.0015)
        SITE.krab(K, frame((0.0, -0.030, 0.0), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), "SteelBright", 1.0)


def vent(K):
    """A soil pipe's top: grey pipe, its lead slate dressed down on the felt, a wire balloon in its end."""
    with K.use(KIT, 0.7):
        K.lathe("LeadGrey", (0, 0, 0), Z, [(0.21, 0.002), (0.205, 0.006), (0.085, 0.010), (0.064, 0.030), (0.059, 0.150), (0.055, 0.151)], 26, mod=lambda i, r_, h_: 0.020 * (r_ > 0.15) * math.sin(4 * TAU * i / 26 + 0.8) + 0.0015 * math.sin(i * 2.2))
        K.lathe("PlasticBlack", (0, 0, 0.0), Z, [(0.055, 0.10), (0.055, 0.60), (0.052, 0.602), (0.050, 0.598), (0.050, 0.40), (0, 0.40)], 26)
        for i in range(8):
            a = PI * i / 8
            K.tube("PropZinc", [(0.050 * math.cos(a) * c, 0.050 * math.sin(a) * c, 0.585 + 0.085 * s_) for c, s_ in [(math.cos(t), math.sin(t)) for t in [PI * k / 12 for k in range(13)]]], 0.0013, 5)


def pots(K):
    """What stands on the stack: a cement flaunching with its cracks, two clay pots and a third with a metal cowl. Origin on the middle of the stack's top."""
    with K.use(KIT, 0.8):
        hx, hy = STACK[0] / 2 - 0.02, STACK[1] / 2 - 0.02
        rings = []
        for k, z in ((1.0, 0.0), (1.0, 0.018), (0.90, 0.052), (0.72, 0.082), (0.45, 0.096), (0.0, 0.100)):
            rings.append([(k * hx * math.copysign(abs(math.cos(a)) ** 0.30, math.cos(a)), k * hy * math.copysign(abs(math.sin(a)) ** 0.30, math.sin(a)), z + (0.004 * math.sin(5 * a + 9 * k) if z > 0.03 else 0)) for a in [TAU * i / 36 for i in range(36)]])
        K.loft("Splash", rings, caps=(False, False))
        for x, h, r, cowl in ((-0.30, 0.46, 0.112, False), (0.01, 0.40, 0.108, True), (0.31, 0.47, 0.112, False)):
            K.lathe("CowlTerra", (x, 0.004, 0.055), Z, [(r + 0.014, 0.0), (r + 0.012, 0.045), (r, 0.055), (r * 0.90, h - 0.07), (r * 0.96, h - 0.060), (r * 0.98, h - 0.035), (r * 0.90, h - 0.028), (r * 0.92, h), (r * 0.80, h), (r * 0.78, h - 0.20), (0, h - 0.20)], 26)
            if cowl:
                K.lathe("PropZinc", (x, 0.004, 0.055 + h), Z, [(0.078, -0.05), (0.078, 0.10)], 20)
                for i in range(4):
                    a = TAU * i / 4 + 0.4
                    K.box("PropZinc", (x + 0.078 * math.cos(a) - 0.006, 0.004 + 0.078 * math.sin(a) - 0.006, 0.055 + h + 0.09), (x + 0.078 * math.cos(a) + 0.006, 0.004 + 0.078 * math.sin(a) + 0.006, 0.055 + h + 0.17), 0.001)
                K.lathe("PropRust", (x, 0.004, 0.055 + h + 0.165), Z, [(0.150, 0.0), (0.152, 0.004), (0.020, 0.060), (0, 0.062)], 20)
                K.lathe("PropRust", (x, 0.004, 0.055 + h + 0.163), Z, [(0.0, 0.056), (0.020, 0.054), (0.150, 0.0)][::-1][::-1], 20, flip=False)


def aerials(K):
    """The pole on the stack's back: two old yagis on it, one of them bent, a dish, clamps, leads taped down it."""
    with K.use(KIT, 0.8):
        K.cyl("AerialAlu", (0, 0, 0), (0.02, 0.01, 2.75), 0.0190, 14)
        def yagi(z, yaw, n, bent):
            with K.at(move(0.012, 0, z), turn(yaw)):
                l = 0.12 * n
                K.box("AerialAlu", (-0.10, -0.0075, -0.0075), (l, 0.0075, 0.0075), 0.001)
                for i in range(n):
                    x = -0.05 + 0.115 * i
                    h = 0.23 - 0.008 * i
                    k = bent and i in (4, 5)
                    K.tube("AerialAlu", [(x, -h, 0.010 + (0.10 if k else 0)), (x, -h * 0.4, 0.010), (x, h * 0.4, 0.010), (x + (0.05 if k else 0), h, 0.010 - (0.13 if k else 0))], 0.0042, 7)
                for s in (1, -1):
                    K.box("AerialAlu", (-0.115, -0.21, s * 0.075 - 0.09), (-0.105, 0.21, s * 0.075 + 0.05), 0.001)
                K.box("PlasticBlack", (0.030, -0.026, -0.040), (0.085, 0.026, 0.020), 0.006)
                K.box("PropRust", (-0.030, -0.030, -0.030), (0.010, 0.030, 0.030), 0.004)
        yagi(2.52, 118, 11, False)
        yagi(1.98, 96, 8, True)
        with K.at(move(0.02, -0.05, 1.35), turn(-55), turn(64, 'Y')):                # the dish
            n = [(0.0, 0.0), (0.09, 0.006), (0.18, 0.024), (0.26, 0.052), (0.30, 0.071), (0.306, 0.072)]
            K.lathe("AerialAlu", (0, 0, 0), Z, n, 30)
            K.lathe("AerialAlu", (0, 0, -0.003), Z, n[::-1], 30)
            K.tube("PropZinc", [(0.28, 0, 0.060), (0.24, 0, 0.22), (0.05, 0, 0.34)], 0.0080, 8, bend=0.05)
            K.lathe("ShadeWhite", (0.055, 0, 0.352), (0.15, 0, -1), [(0, 0), (0.020, 0.0), (0.024, 0.030), (0.016, 0.034), (0.016, 0.075), (0, 0.075)], 14)
        for z in (0.35, 1.10, 1.75, 2.20):
            K.lathe("PlasticBlack", (0.0012 * z * 6, 0, z), Z, [(0.0232, 0), (0.0236, 0.002), (0.0236, 0.036), (0.0232, 0.038)], 12)
        K.tube("Board", [(0.03, 0.012, 2.45), (0.024, 0.021, 2.0), (0.020, 0.022, 1.2), (0.020, 0.021, 0.35), (0.05, 0.03, 0.02), (0.22, 0.10, 0.006)], 0.0036, 7, bend=0.08)
        for z in (0.22, 0.72):                                                       # brackets back to the bricks
            K.box("PropRust", (-0.022, 0.0, z - 0.018), (0.026, 0.115, z + 0.018), 0.003)
            K.box("PropRust", (-0.060, 0.110, z - 0.060), (0.060, 0.116, z + 0.060), 0.002)


def hatch(K):
    """The way up from the stairs: a felted kerb, a sheet-steel lid with a padlock, forced a hand's width open."""
    with K.use(KIT, 0.7):
        a, b, h = 0.42, 0.47, 0.24
        q = [(-a, -b), (a, -b), (a, b), (-a, b)]                                    # the kerb as one ring, dressed with felt, and the felt's skirt on the roof
        prof = [(0.150, 0.0015), (0.146, 0.0075), (0.012, 0.0095), (0.004, 0.020), (0.0, 0.040), (0.0, h - 0.006), (-0.006, h), (-0.050, h), (-0.050, h - 0.10)]
        loops = [[(x + (d if x > 0 else -d), y + (d if y > 0 else -d)) for x, y in q] for d, _ in prof]
        rings = [[(p_[0], p_[1], z) for p_ in L.fillet([(x, y, 0.0) for x, y in lp], max(0.004, 0.012 + 0.3 * d), 3, True)] for lp, (d, z) in zip(loops, prof)]
        K.loft("HatchFelt", rings, caps=(False, False))
        K.box("PitDark", (-a + 0.05, -b + 0.05, h - 0.09), (a - 0.05, b - 0.05, h - 0.085), 0.0)
        with K.at(move(0.0, b + 0.015, h + 0.006), turn(-11.0, 'X')):
            K.box("HatchPaint", (-a - 0.03, -2 * b - 0.045, 0.0), (a + 0.03, 0.0, 0.004), 0.001)
            for lo, hi in (((-a - 0.03, -2 * b - 0.045, -0.055), (-a - 0.027, 0.0, 0.002)), ((a + 0.027, -2 * b - 0.045, -0.055), (a + 0.03, 0.0, 0.002)), ((-a - 0.03, -2 * b - 0.045, -0.055), (a + 0.03, -2 * b - 0.042, 0.002))):
                K.box("HatchPaint", lo, hi, 0.0)
            for x in (-0.20, 0.20):
                K.box("HatchPaint", (x - 0.012, -2 * b + 0.02, 0.004), (x + 0.012, -0.04, 0.010), 0.002)
            K.tube("PropRust", [(-0.07, -2 * b - 0.010, 0.004), (-0.07, -2 * b - 0.010, 0.050), (0.07, -2 * b - 0.010, 0.050), (0.07, -2 * b - 0.010, 0.004)], 0.0065, 8, bend=0.014)
            K.box("PropRust", (-0.03, -2 * b - 0.052, -0.050), (0.03, -2 * b - 0.044, 0.002), 0.001)
        for x in (-0.28, 0.28):
            K.cyl("PropRust", (x - 0.045, b + 0.012, h + 0.006), (x + 0.045, b + 0.012, h + 0.006), 0.0075, 10)
        with K.at(move(0.012, -b - 0.034, 0.115), turn(14, 'Y')):                    # the padlock, cut, on its staple
            K.box("Brass", (-0.022, -0.009, -0.040), (0.022, 0.009, 0.0), 0.003)
            K.tube("Steel", [(-0.014, 0, 0.0), (-0.014, 0, 0.024), (0.006, 0.004, 0.034), (0.020, 0.012, 0.022)], 0.0035, 8, bend=0.010)


def bucket(K):
    """A roofer's bucket with a finger of bitumen gone hard in it, a brush stuck in for good."""
    with K.use(KIT, 0.9):
        K.lathe("BucketBlack", (0, 0, 0), Z, [(0, 0.0), (0.104, 0.0), (0.108, 0.004), (0.138, 0.262), (0.146, 0.264), (0.147, 0.272), (0.136, 0.273), (0.133, 0.262), (0.108, 0.060)], 30)
        K.lathe("Bitumen", (0, 0, 0.058), Z, [(0.1085, 0.004), (0.090, 0.0), (0, 0.001)], 30, mod=lambda i, r_, h_: 0.0)
        K.tube("PropZinc", [(0.143, 0, 0.250), (0.150, 0.06, 0.20), (0.10, 0.150, 0.13), (-0.02, 0.172, 0.10), (-0.12, 0.120, 0.14), (-0.150, 0.03, 0.21), (-0.143, 0, 0.250)], 0.0024, 6, bend=0.05)
        with K.at(move(0.02, -0.01, 0.055), turn(17, 'X'), turn(9, 'Y')):
            K.box("Bitumen", (-0.045, -0.012, 0.0), (0.045, 0.012, 0.075), 0.004)
            K.box("PropZinc", (-0.047, -0.013, 0.070), (0.047, 0.013, 0.105), 0.003)
            K.tube("TimberSawn", [(0, 0, 0.10), (0, 0.002, 0.20), (0.003, 0.0, 0.34)], 0.0125, 9)
        for i, (x, y, r_) in enumerate(((0.21, 0.05, 0.05), (0.27, -0.03, 0.022), (-0.17, -0.11, 0.032), (0.18, -0.16, 0.014))):       # drips
            K.lathe("Bitumen", (x, y, 0.0), Z, [(r_, 0.0004), (r_ * 0.8, 0.0025), (0, 0.0035)], 26, mod=lambda q, r1, h1: r1 * (0.13 * math.sin(3 * TAU * q / 26 + i) + 0.08 * math.sin(5 * TAU * q / 26 + 2 * i)))


# ------------------------------------------------------------------ for td_fire_bake.py
BUILD = {
    "SM_Court_PropFrame": prop_frame, "SM_Court_PropLoose": prop_loose, "SM_Court_HeatPipes": heat_pipes, "SM_Court_Spoon": spoon, "SM_Court_Torch": torch, "SM_Court_Phone": phone, "SM_Court_Notes": notes,
    "SM_Court_Flex_A": flex(0), "SM_Court_Flex_B": flex(1), "SM_Court_Flex_C": flex(2), "SM_Court_Pendant": pendant, "SM_Court_Laths": laths, "SM_Court_Conduit": conduit, "SM_Court_Aerial": aerial_lead,
    "SM_Court_Sling": sling, "SM_Court_Vent": vent, "SM_Court_Aerials": aerials, "SM_Court_Pots": pots, "SM_Court_Hatch": hatch, "SM_Court_Bucket": bucket,
}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {KIT: 4096}
LIFT = {"SM_Court_Flex_A": 1.6, "SM_Court_Flex_B": 1.2, "SM_Court_Flex_C": 1.2, "SM_Court_Pendant": 1.2, "SM_Court_Laths": 0.7, "SM_Court_Conduit": 1.4, "SM_Court_Aerial": 3.3, "SM_Court_Sling": 0.35}
OFFSET = {n: ((i % 5) * 7.0 - 14.0, (i // 5) * 7.0 - 10.5, LIFT.get(n, 0.0)) for i, n in enumerate(BUILD)}
RENAME = {}
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _h, _l in (("PropFrame", 4.6, 1.4, 40), ("PropLoose", 2.2, 0.05, 40), ("HeatPipes", 2.0, 0.15, 40), ("Spoon", 0.34, 0.0, 36), ("Torch", 0.42, 0.02, 36), ("Phone", 0.30, 0.0, 36), ("Notes", 0.50, 0.0, 36),
                       ("Flex_A", 2.4, 0.9, 40), ("Flex_B", 2.0, 0.8, 40), ("Flex_C", 1.8, 0.7, 40), ("Pendant", 1.6, 0.75, 40), ("Laths", 1.6, 0.5, 40), ("Conduit", 2.0, 0.85, 40), ("Aerial", 4.2, 1.8, 40),
                       ("Sling", 2.2, 0.35, 40), ("Vent", 1.5, 0.3, 40), ("Aerials", 4.4, 1.5, 40), ("Pots", 1.9, 0.3, 40), ("Hatch", 2.4, 0.15, 40), ("Bucket", 1.1, 0.13, 40)):
    _o = Vector(OFFSET["SM_Court_" + _n])
    _o.z = 0.0
    VIEWS[_n] = (tuple(_o + Vector((_d * 0.62, -_d * 0.66, _h + _d * 0.40))), tuple(_o + Vector((0, 0, _h))), _l)
VIEWS["Strop"] = (tuple(Vector(OFFSET["SM_Court_PropFrame"]) + Vector((0.8, -1.0, 2.2))), tuple(Vector(OFFSET["SM_Court_PropFrame"]) + Vector((0, 0, 2.42))), 36)
VIEWS["Collar"] = (tuple(Vector(OFFSET["SM_Court_PropFrame"]) + Vector((1.5, -0.7, 1.5))), tuple(Vector(OFFSET["SM_Court_PropFrame"]) + Vector((0.95, 0, 1.45))), 36)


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
    return {"SM_Court_PropFrame": [((0.90, -0.05, 0.0), (1.00, 0.05, 2.58)), ((-1.00, -0.05, 0.0), (-0.90, 0.05, 2.58)), ((-1.14, -0.05, 2.575), (1.14, 0.05, 2.75))], "SM_Court_PropLoose": [((-0.88, -0.09, 0.0), (1.02, 0.09, 0.15))],
            "SM_Court_HeatPipes": [((-1.15, -0.05, 0.08), (1.15, 0.0, 0.19))], "SM_Court_Vent": [((-0.06, -0.06, 0.0), (0.06, 0.06, 0.66))], "SM_Court_Aerials": [((-0.03, -0.03, 0.0), (0.05, 0.04, 2.75))],
            "SM_Court_Hatch": [((-0.46, -0.51, 0.0), (0.46, 0.51, 0.36))], "SM_Court_Bucket": [((-0.12, -0.12, 0.0), (0.12, 0.12, 0.27))]}.get(name, [])


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm if f not in SURF})}))
