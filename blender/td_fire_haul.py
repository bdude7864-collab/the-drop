# ==========================================================================
#  THE DROP  -  what mission 1.4 puts into Eli's hands, built like the rescue kit and aged and baked with it (Blender 5.3)
#    SM_Haul_Pulley      the running pulley: its rope runs to +X (towards the anchor), the karabiner and the blue loop that bite on the load's
#                        rope lie towards -X. Origin on the sheave's axle
#    SM_Haul_Clamp       the anchor in the wall: two bolts with their hangers, two slings to a red plate, and on it the pulley with the toothed
#                        clamp that lets the rope through one way. Origin where the rope enters the clamp, the wall 0.52 m behind at -X
#    SM_Triage_Band      the band on a wrist, 60 mm across (slot M_Fire_LensBand: the game gives it its colour)
#    SM_Tourniquet       black webbing round a thigh, 165 mm across, the rod turned tight and held by its clip, the white tab for the time
#    SM_Bus41_Handbag    Joyce's bag: brown imitation leather that has seen thirty winters, its flap open on what is in it
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- haul        bakes and exports them (set HaulKit)
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
import td_fire_site as SITE  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, circle, fillet, frame, move, rrect, turn  # noqa: E402

SURF = dict(SITE.SURF)
SURF.update({       # colour (linear), roughness, metallic, kind, film, dust, edge
    "SlingBlue": ((0.022, 0.075, 0.260), 0.80, 0.0, "cloth", 0.25, 0.40, 0.4),
    "SlingGrey": ((0.170, 0.172, 0.170), 0.80, 0.0, "cloth", 0.25, 0.40, 0.4),
    "BoltZinc": ((0.330, 0.325, 0.310), 0.42, 0.9, "galv", 0.55, 0.35, 0.5),
    "TqBlack": ((0.014, 0.014, 0.015), 0.82, 0.0, "cloth", 0.15, 0.45, 0.5),
    "TqRod": ((0.018, 0.018, 0.019), 0.50, 0.0, "plastic", 0.25, 0.35, 0.6),
    "TqTab": ((0.560, 0.555, 0.520), 0.72, 0.0, "cloth", 0.25, 0.45, 0.2),
    "TqInk": ((0.020, 0.020, 0.024), 0.70, 0.0, "flat", 0.0, 0.0, 0.0),
    "TqRed": ((0.360, 0.018, 0.014), 0.72, 0.0, "cloth", 0.15, 0.35, 0.2),
    "BagBrown": ((0.085, 0.038, 0.020), 0.62, 0.0, "blackworn", 0.35, 0.35, 0.9),
    "BagEdge": ((0.045, 0.020, 0.012), 0.66, 0.0, "plastic", 0.30, 0.30, 0.5),
    "BagLining": ((0.150, 0.120, 0.085), 0.92, 0.0, "cloth", 0.30, 0.30, 0.1),
    "BagThread": ((0.260, 0.180, 0.100), 0.88, 0.0, "cloth", 0.30, 0.30, 0.0),
    "BagBrass": ((0.480, 0.330, 0.130), 0.38, 1.0, "metal", 0.45, 0.30, 0.3),
    "ScarfLilac": ((0.250, 0.150, 0.310), 0.95, 0.0, "cloth", 0.20, 0.25, 0.2),
    "FoldedBill": ((0.560, 0.550, 0.510), 0.90, 0.0, "cloth", 0.25, 0.20, 0.0),
    "KeyFob": ((0.420, 0.060, 0.030), 0.50, 0.0, "plastic", 0.30, 0.30, 0.3),
})
KIT = "HaulKit"
WEB = [(-0.0125, -0.0011), (0.0125, -0.0011), (0.0125, 0.0011), (-0.0125, 0.0011)]
NX = (-1, 0, 0)


def web(K, mat, pts, bend=0.03, w=0.0125, t=0.0011, up=(0, 0, 1), closed=False, n=4):
    K.sweep(mat, fillet([Vector(p) for p in pts], bend, n, closed) if bend else [Vector(p) for p in pts], [(-w, -t), (w, -t), (w, t), (-w, t)], closed=closed, up=up)


def running(K):
    flat = frame((0.0, 0.0, 0.0), (0, 1, 0), NX, (0, 0, 1))                       # the pulley's own +y, where its karabiner sits, to -X
    SITE.pulley(K, flat @ move(0, 0.004, -0.022), "AluBlue")
    SITE.krab(K, frame((-0.094, 0.0, 0.0), (0, 0, 1), NX, (0, 1, 0)) @ turn(6), "Alu", 0.95)
    # a loop of blue cord, wound three times round the load's rope: it bites as soon as it is pulled
    r, rope = 0.0036, 0.0058
    for s in (-1, 1):
        K.tube("SlingBlue", [(-0.142, 0.0, s * 0.004), (-0.170, s * 0.010, s * 0.010), (-0.235, s * 0.016, s * 0.012), (-0.292, s * 0.010, s * 0.010)], r, 8, bend=0.02)
    P = []
    for i in range(7 * 14 + 1):
        a = TAU * i / 14
        P.append(Vector((-0.292 - 0.0078 * i / 14, (rope + r) * math.cos(a), (rope + r) * math.sin(a))))
    K.tube("SlingBlue", P, r, 7)
    K.tube("SlingBlue", [(-0.146, 0.001, 0.004), (-0.140, 0.0, 0.0), (-0.146, -0.001, -0.004)], r, 8)
    K.tube("RopeKern", [(-0.40, 0.0, 0.0), (-0.268, 0.0, 0.0)], rope, 9)                                       # the end of the load's rope that it holds
    K.lathe("TqRed", (-0.405, 0, 0), X, [(0, 0), (rope + 0.0006, 0.0), (rope + 0.0006, 0.018), (0, 0.018)], 10)


def hanger(K, M):
    """A bolt hanger flat on the wall (the frame's z out of it), its ear bent out, the bolt's nut and washer."""
    with K.at(M):
        V.slab(K, "SteelBright", V.P2([(-0.019, -0.020), (0.019, -0.020), (0.019, 0.026), (-0.019, 0.026)], 0.008, 4), [], 0.0036, 0.0008)
        with K.at(move(0, -0.020, 0.001), turn(-72, 'X'), move(0, -0.018, 0)):
            V.slab(K, "SteelBright", V.P2([(-0.019, -0.022), (0.019, -0.022), (0.019, 0.022), (-0.019, 0.022)], 0.010, 4), [circle(0, -0.004, 0.0085, 16)], 0.0036, 0.0008)
        K.lathe("BoltZinc", (0, 0.005, 0.0018), Z, [(0, 0), (0.0125, 0.0), (0.0125, 0.0020), (0, 0.0020)], 20)
        K.bolt("BoltZinc", (0, 0.005, 0.0038), Z, 0.0092, 0.0082)
        K.cyl("BoltZinc", (0, 0.005, 0.004), (0, 0.005, 0.021), 0.0048, 10, 0.001)


def clamp(K):
    # the pulley with the clamp in it, hanging on the plate, the plate on its two slings
    flat = frame((0.0, 0.0, 0.0), (0, 1, 0), NX, (0, 0, 1))
    with K.at(move(-0.030, 0, 0)):
        SITE.pulley(K, flat @ move(0, 0.004, -0.022) @ Matrix.Diagonal((1.12, 1.12, 1.0, 1.0)), "AluRed")
        # its toothed cam and the lever that opens it
        K.lathe("BladeSteel", (0.030, 0.020, -0.012), Z, [(0, 0), (0.0115, 0.0), (0.0125, 0.003), (0.0115, 0.006), (0.0125, 0.009), (0.0115, 0.012), (0.0125, 0.015), (0.0115, 0.018), (0.0125, 0.021), (0.0115, 0.024), (0, 0.024)], 18,
                mod=lambda i, r_, h_: 0.0012 * (i % 2))
        K.tube("Steel", [(0.030, 0.020, 0.022), (0.030, 0.020, 0.028), (0.012, 0.052, 0.030), (-0.026, 0.060, 0.030)], 0.0036, 8, bend=0.008)
        K.lathe("TqRod", (-0.026, 0.060, 0.030), NX, [(0, 0), (0.0062, 0.001), (0.0074, 0.010), (0.0066, 0.026), (0, 0.030)], 12)
    SITE.krab(K, frame((-0.133, 0.0, 0.0), (0, 0, 1), NX, (0, 1, 0)) @ turn(-5), "SteelBright", 1.0)
    SITE.plate(K, frame((-0.222, 0.0, 0.0), (0, 1, 0), NX, (0, 0, 1)) @ move(0, 0.0, -0.005), 6, "AluRed")
    for s in (-1, 1):
        SITE.krab(K, frame((-0.279, s * 0.060, 0.006), (0, 0, 1), Vector((-0.92, s * 0.38, 0.04)).normalized(), Vector((0.38, s * 0.92, 0.0)).normalized() * s) if s > 0 else
                  frame((-0.279, s * 0.060, 0.006), (0, 0, 1), Vector((-0.92, s * 0.38, 0.04)).normalized(), Vector((-0.38, -0.92, 0.0)).normalized()), "Alu", 0.80)
        a, b = Vector((-0.322, s * 0.079, 0.008)), Vector((-0.494, s * 0.286, 0.016))
        u = (b - a).normalized()
        v = u.cross(Z).normalized() * 0.0055
        web(K, "SlingGrey", [a + v, b + v, b + u * 0.010, b - v, a - v, a - u * 0.010], 0.005, closed=True, n=3)
        K.box("TqTab", tuple((a + b) / 2 + v * 1.4 + Vector((-0.012, -0.002, -0.009))), tuple((a + b) / 2 + v * 1.4 + Vector((0.012, 0.002, 0.009))), 0.0008)
        hanger(K, frame((-0.520, s * 0.292, 0.045), (0, -1, 0), (0, 0, 1), NX) @ turn(180, 'Y') @ turn(14 * s))


def band(K):
    """Open side down: a strip 25 mm wide, lying round the wrist, its end lapped over with a stud."""
    n, a0 = 56, 0.0
    ring, w, t = [], 0.0125, 0.0007
    for i in range(n):
        a = TAU * i / n + a0
        ring.append(Vector((0.0305 * math.cos(a), 0.0250 * math.sin(a) + 0.0006 * math.sin(3 * a), 0.0)))
    K.sweep("M_Fire_LensBand", ring, [(-w, -t), (w, -t), (w, t), (-w, t)], closed=True, up=(0, 0, 1))
    lap = [Vector((0.0318 * math.cos(a), 0.0263 * math.sin(a), 0.0)) for a in [math.radians(200 + 7 * i) for i in range(12)]]
    K.sweep("M_Fire_LensBand", lap, [(-w, -t), (w, -t), (w, t), (-w, t)], up=(0, 0, 1))
    for a in (math.radians(222), math.radians(258)):
        p = Vector((0.0326 * math.cos(a), 0.0271 * math.sin(a), 0.0))
        K.lathe("TqTab", tuple(p), tuple(Vector((math.cos(a), math.sin(a), 0))), [(0.0042, -0.0004), (0.0040, 0.0014), (0.0026, 0.0024), (0, 0.0026)], 14)


def tourniquet(K):
    """Round a thigh that lies along Z."""
    a_, b_ = 0.082, 0.074
    ring = [Vector((a_ * math.cos(t) * (1 + 0.012 * math.sin(4 * t)), b_ * math.sin(t), 0.0025 * math.sin(2 * t))) for t in [TAU * i / 60 for i in range(60)]]
    K.sweep("TqBlack", ring, [(-0.019, -0.0013), (0.019, -0.0013), (0.019, 0.0013), (-0.019, 0.0013)], closed=True, up=(0, 0, 1))
    lap = [Vector((r_ * a_ * math.cos(t), r_ * b_ * math.sin(t), 0.0025 * math.sin(2 * t))) for r_, t in [(1.030 + 0.0006 * i, math.radians(-150 + 6.5 * i)) for i in range(24)]]
    K.sweep("TqBlack", lap, [(-0.0185, -0.0012), (0.0185, -0.0012), (0.0185, 0.0012), (-0.0185, 0.0012)], up=(0, 0, 1))
    K.sweep("TqRed", lap[-3:] + [lap[-1] + Vector((0.004, 0.010, 0.0)), lap[-1] + Vector((0.010, 0.022, 0.0))], [(-0.0180, -0.0010), (0.0180, -0.0010), (0.0180, 0.0010), (-0.0180, 0.0010)], up=(0, 0, 1))
    # the plate under the rod, the rod, the clip that keeps it, the white tab over it
    with K.at(frame((0.0, b_ + 0.0030, 0.0), (1, 0, 0), (0, 0, -1), (0, 1, 0))):
        rows = [[Vector((x, y, 0.0024 - 11.0 * x * x * 0.55 + dz)) for y in (-0.021, 0.021)] for dz in (0.0,) for x in [(-0.056 + 0.112 * i / 12) for i in range(13)]]
        K.loft("TqRod", [[r[0], r[1], r[1] + Vector((0, 0, 0.0030)), r[0] + Vector((0, 0, 0.0030))] for r in rows], True, (True, True))
        with K.at(move(0, 0, 0.0125), turn(24)):
            K.lathe("TqRod", (-0.066, 0, 0), X, [(0, 0), (0.0050, 0.0010), (0.0060, 0.004), (0.0056, 0.020), (0.0046, 0.056), (0.0046, 0.076), (0.0056, 0.112), (0.0060, 0.128), (0.0050, 0.131), (0, 0.132)], 14)
            for i in range(5):                                                                                      # the band inside it, wound up
                K.lathe("TqBlack", (-0.010 + 0.005 * i, 0, 0), X, [(0.0072 + 0.0012 * (i % 2), 0), (0.0080, 0.0022), (0.0070, 0.0046)], 12)
        for s in (-1, 1):
            K.tube("TqRod", [(0.046, s * 0.020 - 0.004, 0.002), (0.046, s * 0.020 - 0.004, 0.020), (0.046, s * 0.006 - 0.004 + 0.022 * (s > 0), 0.024)], 0.0030, 8, bend=0.007)
        web(K, "TqTab", [(0.036, -0.030, 0.003), (0.036, -0.021, 0.0262), (0.036, 0.024, 0.0262), (0.036, 0.034, 0.003)], 0.008, 0.012, 0.0006, up=(1, 0, 0))
        with K.at(frame((0.036, 0.002, 0.0270), (0, 1, 0), (-1, 0, 0), (0, 0, 1))):
            K.text("TqInk", "TIME", 0.0070, z=0.0003, font="Carlito-Bold.ttf", edge=False, res=2)
            with K.at(move(0.0, -0.0075, 0)):
                K.box("TqInk", (-0.012, -0.0003, 0.0002), (0.012, 0.0003, 0.0004), 0.0)


def handbag(K):
    """Stands on its base, 0.32 m wide (X), slumped to one side; the flap hangs open at the back."""
    W, D, H = 0.160, 0.055, 0.215
    n = 40

    def ring(h, k=1.0, inn=0.0):
        t = h / H
        w, d = (W - 0.010 * t - inn) * k, (D * (1.0 - 0.50 * t ** 2) + 0.006 * math.sin(PI * t) - inn) * k
        lean, out = 0.020 * t * t, []
        for i in range(n):
            a = TAU * i / n
            c, s = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(c) ** 0.45, c)
            y = d * math.copysign(abs(s) ** 0.72, s)
            bulge = 0.0045 * math.sin(5.0 * x / W + 1.3) * math.sin(PI * t) + 0.0030 * math.sin(9.0 * h / H + 3.0 * x / W)
            out.append(Vector((x + lean, y + math.copysign(bulge, s) * (abs(s) ** 0.6), h - 0.010 * t * (x / W) ** 2 * (1 + 0.8 * (x > 0)) - 0.006 * t * abs(math.sin(4 * a)))))
        return out
    lv = [0.0, 0.004, 0.012, 0.035, 0.070, 0.110, 0.150, 0.185, 0.207, 0.215]
    K.loft("BagBrown", [ring(h, (0.94, 0.985, 1.0)[min(i, 2)]) for i, h in enumerate(lv)], True, (True, False))
    K.loft("BagEdge", [ring(0.215), [p + Vector((0, 0, 0.0025)) for p in ring(0.215, 1.0, 0.0012)], ring(0.215, 1.0, 0.0035)], True, (False, False))
    K.loft("BagLining", [ring(h, 1.0, 0.0035) for h in (0.215, 0.180, 0.140, 0.100)], True, (False, True))
    for s, h in ((-1, 0.030), (1, 0.030), (-1, 0.196), (1, 0.196)):                                                  # two rows of stitches front and back
        r_ = [p for p in ring(h, 1.0, -0.0006) if p.y * s > 0.010]
        r_.sort(key=lambda p: p.x)
        for a, b in zip(r_, r_[1:]):
            for k in range(3):
                p, q = a.lerp(b, (k + 0.18) / 3), a.lerp(b, (k + 0.78) / 3)
                K.cyl("BagThread", tuple(p), tuple(q), 0.0008, 5)
    # the flap, thrown back
    rows = []
    back = sorted([p for p in ring(0.212, 1.0, -0.0004) if p.y > 0.012], key=lambda p: p.x)
    for d_, up_, k in ((0.0, 0.0, 1.0), (0.010, 0.006, 1.0), (0.022, 0.001, 0.99), (0.030, -0.030, 0.98), (0.032, -0.075, 0.97), (0.034, -0.120, 0.94), (0.036, -0.150, 0.86)):
        rows.append([Vector((0.02 + (p.x - 0.02) * k, p.y + d_ + 0.004 * math.sin(6 * p.x / W), p.z + up_ + (0.018 * (p.x / W) ** 2 if up_ < -0.14 else 0))) for p in back])
    K.loft("BagBrown", rows, closed=False, caps=(False, False), flip=True)
    K.loft("BagLining", [[p + Vector((0, 0.0016, 0.0004)) for p in r_] for r_ in rows], closed=False, caps=(False, False))
    m = rows[-2][len(rows[-2]) // 2]
    K.box("BagBrass", (m.x - 0.014, m.y + 0.0016, m.z - 0.010), (m.x + 0.014, m.y + 0.0046, m.z + 0.010), 0.0014)
    # the strap, fallen forward over the front
    for s in (-1, 1):
        e = Vector((0.020 + s * 0.146, 0.0, 0.196))
        K.tube("BagBrass", [e + Vector((s * 0.004, 0.012 * math.cos(a), 0.012 * math.sin(a))) for a in [TAU * i / 16 for i in range(16)]], 0.0016, 6, closed=True)
    P = [(-0.130, 0.0, 0.205), (-0.136, -0.030, 0.222), (-0.112, -0.076, 0.190), (-0.060, -0.092, 0.105), (0.010, -0.102, 0.030), (0.075, -0.108, 0.006), (0.130, -0.096, 0.040), (0.168, -0.060, 0.130), (0.176, -0.020, 0.202), (0.170, 0.0, 0.205)]
    web(K, "BagBrown", P, 0.05, 0.0085, 0.0014, up=(0, 0.4, 1.0), n=6)
    # what looks out of it: a scarf, a letter, the keys she asks after
    with K.at(move(-0.045, 0.0, 0.0)):
        rows = []
        for j in range(9):
            u = j / 8
            k = math.sqrt(max(0.0, 1.0 - u ** 2.6)) * (1.0 - 0.12 * u) + 0.02
            rows.append([Vector((0.062 * k * math.cos(a) + 0.006 * math.sin(3 * a + 4 * u), 0.030 * k * math.sin(a) + 0.004 * math.sin(4 * a + 1.0), 0.150 + 0.092 * u + 0.0070 * math.sin(3 * a + 5 * u) + 0.0045 * math.sin(7 * a - 3 * u))) for a in [TAU * q / 40 for q in range(40)]])
        K.loft("ScarfLilac", rows, True, (False, True))
    with K.at(move(0.075, 0.004, 0.150), turn(9, 'Y'), turn(-6, 'X')):
        K.box("FoldedBill", (-0.050, -0.0012, 0.0), (0.050, 0.0012, 0.092), 0.0004)
        K.box("FoldedBill", (-0.046, 0.0016, 0.0), (0.052, 0.0034, 0.080), 0.0004)
    k0 = Vector((0.030, -0.014, 0.212))
    K.tube("BagBrass", [k0 + Vector((0.011 * math.cos(a), 0.0, 0.011 * math.sin(a))) for a in [TAU * i / 16 for i in range(16)]], 0.0009, 6, closed=True)
    for i, (a, l) in enumerate(((-100, 0.050), (-78, 0.054), (-128, 0.046))):
        with K.at(move(*k0) @ turn(-a, 'Y') @ move(0.012, -0.0015 * i, 0)):
            V.slab(K, "BagBrass", V.P2([(0.0, -0.010), (0.018, -0.010), (0.020, -0.004), (l, -0.004), (l + 0.004, 0.0), (l, 0.004), (0.020, 0.004), (0.018, 0.010), (0.0, 0.010)], 0.0022, 2), [circle(0.0055, 0, 0.0028, 10)], 0.0021, 0.0003)
    with K.at(move(*k0) @ turn(150, 'Y') @ move(0.012, 0, 0)):
        K.box("KeyFob", (0.0, -0.0025, -0.009), (0.030, 0.0025, 0.009), 0.0022)


# ------------------------------------------------------------------ for td_fire_bake.py
BUILD = {"SM_Haul_Pulley": running, "SM_Haul_Clamp": clamp, "SM_Triage_Band": band, "SM_Tourniquet": tourniquet, "SM_Bus41_Handbag": handbag}
MESHES = list(BUILD)
FBX = MESHES
SIZES = {KIT: 4096}
OFFSET = {n: (1.6 * i, 0.0, 0.0) for i, n in enumerate(BUILD)}
DROP = ()
TOGETHER = True
VIEWS = {}
for _n, _d, _t, _l in (("SM_Haul_Pulley", 0.62, (-0.15, 0, 0), 40), ("SM_Haul_Clamp", 1.05, (-0.24, 0, 0), 40), ("SM_Triage_Band", 0.16, (0, 0, 0), 40), ("SM_Tourniquet", 0.42, (0, 0.02, 0), 40), ("SM_Bus41_Handbag", 0.75, (0, 0, 0.10), 40)):
    _o = Vector(OFFSET[_n]) + Vector(_t)
    VIEWS[_n[3:]] = (tuple(_o + Vector((0.45, -0.62, 0.62)) * _d), tuple(_o), _l)
VIEWS["Clamp2"] = (tuple(Vector(OFFSET["SM_Haul_Clamp"]) + Vector((0.42, 0.30, 0.42))), tuple(Vector(OFFSET["SM_Haul_Clamp"]) + Vector((-0.06, 0, 0))), 45)
VIEWS["Tourniquet2"] = (tuple(Vector(OFFSET["SM_Tourniquet"]) + Vector((0.12, 0.34, 0.20))), tuple(Vector(OFFSET["SM_Tourniquet"]) + Vector((0, 0.07, 0))), 50)
PLACE = {"LENS_COL": {"Band": (0.42, 0.030, 0.020)}}


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        with K.use(KIT, 1.6 if "Band" not in n else 2.4):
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
    return {"SM_Bus41_Handbag": [((-0.17, -0.06, 0.0), (0.18, 0.09, 0.22))]}.get(name, [])


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm if f not in SURF})}))
