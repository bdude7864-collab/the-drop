"""THE DROP - what hangs on the walls of Halloran Court's standing half. First draft: built and counted, not yet looked at in
a render or in the game, and td_ue_facade.py does not place it yet.

  blender -b --factory-startup -P blender/td_facade_kit.py -- export      (without "export": builds and counts only)

Metres, in the building's own frame: x along the street front from its west corner, z up, the front wall's face at y = 0 and
the street at -Y; Unreal gets (100 x, -100 y, 100 z). Meshes are whole walls, not single parts: everything stands where the
building's logic puts it, once.
  SM_Facade_Entrance  canopy, the name in letters on its edge, entry panel, the council's notice board, door furniture, mat
  SM_Facade_Front     rainwater pipes, the brown soil stack with its wastes, the gas riser with its meter cupboard, flues, vents,
                      overflows, air bricks, the communal dish and its cables. Kitchens stack in bay 3, bathrooms beside the stair
  SM_Facade_West      the gable on the lawn: NO BALL GAMES, a soil stack, air bricks
  SM_Facade_Crack     the crack at the east end of the front, up through the joints of td_facade_tiles.py's bond
  SM_Facade_Gauge     the tell-tale over it: two clear plates, a grid and a cross (its own actor: the plates are see-through)
Modelling helpers, vertex data and the material M_Roof_Prop come from td_roof_lib.py, the pictures from td_facade_prints.py.
export/facade/TD_Facade_Placed.json holds the stains (decals) and where the gauge hangs, in Unreal centimetres.
"""
import json
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_roof_lib as L  # noqa: E402
from td_roof_lib import INK, PROP, Kit  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "export", "facade")
FONT = os.path.join(ROOT, "tools", "fonts", "Carlito-Bold.ttf")
PRINT, GAUGE, CLEAR, CONCRETE = "M_Facade_Print", "M_Facade_Gauge", "M_City_ShelterGlass", "M_HC_Concrete"
PAVE = 0.15                                     # the pavement's top
BU, RH = 18.6 / 82.5, 0.075                     # a brick along the front (82 1/2 of them), a course
STOREYS = 6
INK.update({
    "soil": ((0.062, 0.033, 0.023), 0.42, 0.0, "none"), "gas": ((0.47, 0.30, 0.035), 0.55, 0.0, "none"), "iron": ((0.020, 0.021, 0.022), 0.5, 0.26, "none"),
    "steelplate": ((0.42, 0.42, 0.41), 0.36, 0.85, "none"), "letter": ((0.36, 0.36, 0.35), 0.45, 0.75, "none"), "cream": ((0.40, 0.385, 0.32), 0.5, 0.0, "none"),
    "brownpvc": ((0.055, 0.032, 0.024), 0.5, 0.0, "none"), "coir": ((0.115, 0.072, 0.040), 0.97, 0.0, "none"), "nosing": ((0.44, 0.31, 0.05), 0.8, 0.0, "none"),
    "bronze": ((0.065, 0.052, 0.040), 0.45, 0.4, "none"), "sealant": ((0.05, 0.05, 0.05), 0.7, 0.0, "none"), "fresh": ((0.42, 0.40, 0.36), 0.95, 0.0, "none"),
})
STAINS = []                                     # [kind, x, z, width, height, strength, wall]


def stain(kind, x, z, w, h, k=1.0, wall="front"):
    """A stain whose top (soot: the flue it comes from) is at x, z on that wall."""
    STAINS.append([kind, round(x, 3), round(z, 3), w, h, k, wall])


def printed(K, x0, x1, z0, z1, y, px, mat=PRINT, size=2048.0, h=2048.0, rough=0.5):
    """A picture out of a sheet (px: left, top, right, bottom), facing the street."""
    K.cur = (mat, (1.0, 1.0, 1.0), rough, 0.0, 0, 0.0)
    a, b, c, d = px[0] / size, px[1] / h, px[2] / size, px[3] / h
    K.mesh([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], uvs=[((a, 1 - d), (c, 1 - d), (c, 1 - b), (a, 1 - b))])


def concrete(K):
    K.cur = (CONCRETE, (1.0, 1.0, 1.0), 0.9, 0.0, 0, 0.0)
    return K


def screw(K, x, y, z, r=0.004, ink="steelplate"):
    K.ink(ink)
    K.cyl((x, y + 0.001, z), (x, y - 0.0025, z), r, n=8, bev=0.0008)
    K.ink("dark")
    K.box(x - r * 0.75, x + r * 0.75, y - 0.0029, y - 0.0024, z - 0.0006, z + 0.0006)


def bulkhead(K):
    """A vandal-proof bulkhead lamp, its base on local z = 0, facing +Z."""
    K.ink("iron", 1.4)
    K.lathe([(0.128, 0.0), (0.132, 0.012), (0.126, 0.034), (0.112, 0.042)], 28)
    K.ink("lit")
    K.lathe([(0.112, 0.036), (0.108, 0.056), (0.088, 0.076), (0.050, 0.088), (0.0005, 0.092)], 28)
    K.ink("iron", 1.4)
    for a in (0, 60, 120):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        K.tube([(q * c, q * s, z) for q, z in ((-0.120, 0.036), (-0.114, 0.066), (-0.070, 0.094), (0, 0.102), (0.070, 0.094), (0.114, 0.066), (0.120, 0.036))], 0.0045, 6)
    K.tube([(0.092 * math.cos(math.radians(t)), 0.092 * math.sin(math.radians(t)), 0.082) for t in range(0, 361, 20)], 0.0045, 6, caps=False)


def glyph(ch, cap):
    """One letter as (vertices, faces, width): cap metres high, standing on z = 0, face to -Y, 22 mm deep."""
    cu = bpy.data.curves.new("TMP_glyph", "FONT")
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    ob = bpy.data.objects.new("TMP_glyph", cu)
    bpy.context.scene.collection.objects.link(ob)

    def points(body):
        cu.body = body
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        out = [tuple(p.co) for p in me.vertices], [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
        return out
    cu.size, cu.resolution_u = 1.0, 5
    s = cap / max(p[1] for p in points("H")[0])
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = 0.0095 / s, 0.0014 / s, 1
    v, f = points(ch)
    v = [(x * s, -z * s, y * s) for x, y, z in v]
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    x0, x1 = min(p[0] for p in v), max(p[0] for p in v)
    return [(x - x0, y, z) for x, y, z in v], f, x1 - x0


# ------------------------------------------------------------------ the entrance
def entrance():
    K = Kit("SM_Facade_Entrance", 11, ao=0.30, ground=False)
    r = K.rng
    # canopy: a slab cast with the building, felt and a lead upstand on it, a drip check under its edge
    x0, x1, y0, z0, z1 = 6.52, 9.08, -1.02, 2.895, 3.045
    concrete(K).box(x0, x1, y0, 0.01, z0, z1, 0.008)
    K.box(x0 + 0.04, x1 - 0.04, y0 + 0.035, y0 + 0.05, z0 - 0.004, z0 + 0.01)
    K.ink("feltgreen").box(x0 + 0.03, x1 - 0.03, y0 + 0.13, -0.005, z1, z1 + 0.006)
    K.ink("lead").box(x0 + 0.01, x1 - 0.01, -0.006, 0.0, z1, z1 + 0.13)
    K.box(x0 + 0.01, x1 - 0.01, -0.10, 0.0, z1 + 0.006, z1 + 0.009)
    for i in range(9):
        K.ink("moss", r.uniform(0.7, 1.3)).blob((r.uniform(x0 + 0.2, x1 - 0.2), r.uniform(-0.8, -0.05), z1 + 0.008), (r.uniform(0.04, 0.16), r.uniform(0.03, 0.09), r.uniform(0.012, 0.03)), 9, 5, 0.3, i, 0.6)
    # the name, standing on a flat bar along the canopy's edge; the U has come loose and leans
    yl, zb, cap = y0 + 0.055, z1 + 0.030, 0.205
    K.ink("iron", 1.5).box(x0 + 0.10, x1 - 0.10, yl - 0.004, yl + 0.004, zb - 0.030, zb)
    for i in range(7):
        x = x0 + 0.16 + i * (x1 - x0 - 0.32) / 6
        K.box(x - 0.015, x + 0.015, yl - 0.02, yl + 0.02, z1, z1 + 0.005)
        K.cyl((x, yl + 0.012, z1 + 0.004), (x, yl + 0.012, z1 + 0.012), 0.006, n=6)
    name, gap, space = "HALLORAN COURT", 0.036, 0.105
    parts = [None if c == " " else glyph(c, cap) for c in name]
    total = sum((space if p is None else p[2]) for p in parts) + gap * (len(name) - 1)
    k = min(1.0, (x1 - x0 - 0.24) / total)
    x = (x0 + x1) / 2 - total * k / 2
    for c, p in zip(name, parts):
        if p is None:
            x += (space + gap) * k
            continue
        loose = c == "U"
        K.ink("letter", r.uniform(0.75, 1.05), rough=r.uniform(0.40, 0.58))
        with K.at(x + (0.012 if loose else 0.0), yl + r.uniform(-0.002, 0.002), zb - (0.012 if loose else 0.0), ry=11.0 if loose else r.uniform(-0.5, 0.5), s=(k, 1.0, 1.0)):
            K.mesh(p[0], p[1])
        K.ink("iron", 1.4)
        for q in (0.25, 0.75):
            K.box(x + p[2] * k * q - 0.006, x + p[2] * k * q + 0.006, yl + 0.004, yl + 0.012, zb - 0.02, zb + 0.05)
        stain("rust", x + p[2] * k * 0.5, z1 - 0.004, 0.09, round(r.uniform(0.10, 0.16), 3), r.uniform(0.35, 0.8), "canopy")
        x += (p[2] + gap) * k
    with K.at(7.80, -0.56, z0, rx=180.0):
        bulkhead(K)
    K.ink("greypvc").tube([(7.80, -0.44, z0 - 0.012), (7.80, -0.02, z0 - 0.012), (7.80, -0.012, z0 - 0.06), (7.80, -0.012, z0 - 0.10)], 0.010, 8)
    # --- the entry panel, on a patch of new cement where a bigger one used to be
    X, Z = 8.955, 1.475
    K.ink("mortar", 0.9).box(X - 0.165, X + 0.160, -0.003, 0.0, Z - 0.275, Z + 0.245, 0.002)
    K.ink("sealant").box(X - 0.119, X + 0.119, -0.006, 0.0, Z - 0.204, Z + 0.204, 0.002)
    K.ink("steelplate").box(X - 0.115, X + 0.115, -0.020, -0.003, Z - 0.200, Z + 0.200, 0.004)
    printed(K, X - 0.1105, X + 0.1105, Z - 0.1955, Z + 0.1955, -0.0203, (10, 12, 579, 1012), rough=0.35)
    mm = 0.23 / 589.0
    for fl in range(6):
        for c in range(3):
            bx, bz = X - 0.115 + (26 + c * 184 + 84) * mm, Z + 0.200 - (244 + fl * 112 + 74) * mm
            K.ink("dark").cyl((bx, -0.0195, bz), (bx, -0.0209, bz), 0.0082, n=16)
            K.ink("steelplate", r.uniform(0.7, 1.15), rough=r.uniform(0.22, 0.45)).cyl((bx, -0.0195, bz), (bx, -0.0246, bz), 0.0066, n=16, bev=0.0014)
    bx, bz = X - 0.115 + 218 * mm, Z + 0.200 - 960 * mm
    K.ink("black", 2.0).cyl((bx, -0.0195, bz), (bx, -0.0250, bz), 0.0080, n=16, bev=0.0014)
    for sx in (-1, 1):
        for sz in (-1, 1):
            screw(K, X + sx * 0.104, -0.0203, Z + sz * 0.189, 0.0036)
    K.ink("steelplate", 0.9).plate([(X - 0.13, -0.075, Z + 0.205), (X + 0.13, -0.075, Z + 0.205), (X + 0.13, 0.0, Z + 0.235), (X - 0.13, 0.0, Z + 0.235)], 0.0018)
    # --- the council's notice board
    a0, a1, b0, b1 = 5.74, 6.56, 1.06, 2.13
    K.ink("bronze").box(a0, a1, -0.018, 0.0, b0, b1, 0.002)
    printed(K, a0 + 0.030, a1 - 0.030, b0 + 0.030, b1 - 0.030, -0.0186, (602, 2, 1378, 1022), rough=0.7)
    K.ink("bronze")
    for q in ((a0, a0 + 0.036, b0, b1), (a1 - 0.036, a1, b0, b1), (a0 + 0.034, a1 - 0.034, b0, b0 + 0.036), (a0 + 0.034, a1 - 0.034, b1 - 0.036, b1)):
        K.box(q[0], q[1], -0.052, 0.0, q[2], q[3], 0.004)
    K.box(a0 - 0.012, a1 + 0.012, -0.075, 0.0, b1, b1 + 0.010, 0.003)
    for z in (b0 + 0.2, b1 - 0.2):
        K.cyl((a0 - 0.006, -0.040, z - 0.035), (a0 - 0.006, -0.040, z + 0.035), 0.007, n=8)
    K.ink("steelplate").cyl((a1 - 0.018, -0.052, 1.60), (a1 - 0.018, -0.057, 1.60), 0.010, n=14, bev=0.001)
    # --- doors: kick plates, finger plates, the blue discs, a closer and the scar of the one before
    for xa, xb, hand in ((7.065, 7.798, 1), (7.802, 8.535, -1)):
        K.ink("steelplate", 0.85, rough=0.42).box(xa + 0.018, xb - 0.018, 0.1275, 0.1305, 0.285, 0.585, 0.0008)
        for i in range(5):
            for z in (0.297, 0.573):
                screw(K, xa + 0.035 + i * (xb - xa - 0.07) / 4, 0.1275, z, 0.0032)
        cx = xb - 0.036 if hand > 0 else xa + 0.036
        K.ink("steelplate", 0.95, rough=0.30).box(cx - 0.031, cx + 0.031, 0.1280, 0.1305, 1.13, 1.43, 0.0008)
        cx = (xb if hand > 0 else xa) - hand * 0.052
        K.cur = (PRINT, (1.0, 1.0, 1.0), 0.4, 0.0, 0, 0.0)
        ring = [(cx + 0.040 * math.cos(t * math.pi / 14), 0.1288, 1.70 + 0.040 * math.sin(t * math.pi / 14)) for t in range(28)]
        K.mesh(ring, [tuple(range(28))], uvs=[[((1510 + (p[0] - cx) / 0.040 * 104) / 2048.0, 1 - (530 - (p[2] - 1.70) / 0.040 * 104) / 2048.0) for p in ring]])
    K.ink("alu", 0.7).box(8.16, 8.41, 0.088, 0.130, 2.500, 2.560, 0.004)
    K.ink("steel").tube([(8.22, 0.082, 2.53), (8.02, 0.030, 2.585), (7.90, 0.075, 2.622)], 0.0065, 6)
    K.box(7.86, 7.94, 0.066, 0.101, 2.600, 2.645, 0.002)
    K.ink("fresh", 0.55).box(7.20, 7.44, 0.0975, 0.1005, 2.592, 2.652)                   # where the other door's closer was torn off its head
    K.ink("dark")
    for x, z in ((7.225, 2.607), (7.232, 2.640), (7.405, 2.604), (7.416, 2.638)):
        K.cyl((x, 0.1005, z), (x, 0.0968, z), 0.0042, n=8)
    K.ink("alu", 0.8).box(7.0, 8.6, 0.055, 0.115, 0.250, 0.259, 0.003)
    for i in range(6):
        a = 7.02 + i * 0.262
        K.ink("nosing", r.uniform(0.55, 1.0)).box(a, a + r.uniform(0.17, 0.262), 0.006, 0.052, 0.2502, 0.2516)
    # --- the mat, kicked a little out of line
    with K.at(7.83, -0.46, PAVE, rz=-2.5):
        K.ink("rubber").box(-0.46, 0.46, -0.30, 0.30, 0.0, 0.007, 0.002)
        K.ink("coir").box(-0.42, 0.42, -0.26, 0.26, 0.005, 0.015, 0.003)
        for i in range(27):
            y = -0.25 + i * 0.0192
            K.ink("coir", r.uniform(0.55, 1.15)).box(-0.415, 0.415, y, y + 0.011, 0.012, 0.0185 - (0.003 if 8 < i < 19 else 0.0), 0.003)
    # --- a lamp on the other side and the camera that watches the door
    with K.at(6.70, 0.0, 2.40, rx=90.0):
        bulkhead(K)
    K.ink("cream", 1.05).box(8.80, 8.88, -0.05, 0.0, 2.64, 2.72, 0.004)
    K.cyl((8.84, -0.045, 2.68), (8.80, -0.10, 2.665), 0.012, n=10)
    K.cyl((8.86, -0.07, 2.672), (8.71, -0.17, 2.625), 0.032, n=16, bev=0.004)
    K.ink("dark").cyl((8.712, -0.1687, 2.6256), (8.708, -0.1714, 2.6243), 0.024, n=16)
    K.ink("cable").tube([(8.86, -0.02, 2.66), (8.90, -0.007, 2.60), (8.93, -0.006, 2.45), (8.935, -0.006, 1.75), (8.945, -0.008, 1.69)], 0.004, 6)
    return K


# ------------------------------------------------------------------ pipes
def socket(K, x, y, z, r, h=0.09, lip=0.011):
    with K.at(x, y, z):
        K.lathe([(r, 0.0), (r + lip, 0.004), (r + lip, h * 0.86), (r + lip * 1.45, h * 0.90), (r + lip * 1.45, h), (r, h)], 20)


def clip(K, x, y, z, r, ink="iron"):
    """A holderbat: a band round the pipe and two ears on the wall."""
    K.ink(ink)
    with K.at(x, y, z - 0.014):
        K.lathe([(r, 0.0), (r + 0.004, 0.0), (r + 0.004, 0.028), (r, 0.028)], 18)
    K.box(x - 0.012, x + 0.012, y + r * 0.8, 0.0, z - 0.012, z + 0.012)
    K.box(x - r - 0.030, x + r + 0.030, -0.006, 0.0, z - 0.016, z + 0.016, 0.002)
    for s in (-1, 1):
        K.cyl((x + s * (r + 0.018), -0.006, z), (x + s * (r + 0.018), -0.011, z), 0.0065, n=6)


def rainwater(K, x):
    r, y = 0.050, -0.088
    K.ink("iron")
    K.cyl((x, y, 0.40), (x, y, 17.62), r, n=20, caps=(False, False))
    K.tube([(x, y, 0.42), (x, y, 0.36), (x, y - 0.012, 0.325), (x, y - 0.040, 0.295), (x, y - 0.105, 0.262)], r, 18)       # the shoe
    z = 0.42
    while z < 17.4:
        K.ink("iron")
        socket(K, x, y, z, r)
        clip(K, x, y, z + 0.045, r + 0.010)
        z += 1.83
    K.ink("iron")
    a, b = 0.155, 0.058                                       # the hopper head under the parapet's outlet

    def ring(s, d0, d1, h):
        return [(x - s, d0, h), (x + s, d0, h), (x + s, d1, h), (x - s, d1, h)]
    v = ring(b, y - b, y + b, 17.60) + ring(b, y - b, y + b, 17.68) + ring(a, -0.225, -0.004, 17.86) + ring(a, -0.225, -0.004, 18.02) \
        + ring(a - 0.008, -0.217, -0.012, 18.02) + ring(a - 0.008, -0.217, -0.012, 17.90)
    f = [(lv * 4 + q, lv * 4 + (q + 1) % 4, lv * 4 + (q + 1) % 4 + 4, lv * 4 + q + 4) for lv in range(5) for q in range(4)]
    K.mesh(v, f + [(20, 21, 22, 23)])
    K.box(x - a - 0.008, x + a + 0.008, -0.233, 0.0, 17.985, 18.005, 0.003)
    K.ink("lead").box(x - 0.09, x + 0.09, -0.14, 0.02, 18.03, 18.12, 0.004)
    K.ink("dark").box(x - 0.075, x + 0.075, -0.1412, -0.139, 18.045, 18.105)
    stain("drip", x + 0.10, 17.60, 0.55, 2.6, 0.75)
    stain("drip", x - 0.02, 1.35, 0.60, 1.2, 0.55)


def soil_stack(K, x, side=-1, reach=0.42, top=19.55, y=-0.098, wall="front"):
    """110 mm brown plastic: a socket and a clip a storey, the bath's waste into it on each floor, a cage on the vent."""
    r = 0.055
    K.ink("soil").cyl((x, y, PAVE - 0.05), (x, y, top), r, n=22, caps=(False, False))
    for k in range(STOREYS):
        b = 3.0 * k
        K.ink("soil", 0.92)
        socket(K, x, y, b + 2.92, r, 0.075, 0.007)
        for z in (b + 1.45, b + 2.86):
            clip(K, x, y, z, r, "soil")
        zb, xe = b + 0.655, x + side * reach                  # out of the wall, along it with a fall, into a boss on the stack
        K.ink("soil", 1.1)
        K.tube([(xe, 0.02, zb), (xe, -0.028, zb), (xe - side * 0.012, -0.046, zb - 0.0005), (xe - side * 0.035, -0.052, zb - 0.001), (x + side * 0.075, -0.075, zb - 0.030), (x + side * 0.03, -0.090, zb - 0.045)], 0.0205, 12)
        with K.at(x + side * 0.050, -0.083, zb - 0.038, ry=90.0 * side):
            K.lathe([(0.030, -0.012), (0.030, 0.020), (0.0215, 0.022)], 16)
        K.ink("mortar", 0.8).cyl((xe, -0.004, zb), (xe, 0.0, zb), 0.036, n=12)
        K.ink("soil", 1.1).cyl((xe - side * 0.16, -0.060, zb - 0.010), (xe - side * 0.185, -0.062, zb - 0.012), 0.0265, n=12, bev=0.002)
        if k in (1, 3, 4):                                    # the closet's branch comes straight through the wall
            K.ink("soil").tube([(x, 0.02, b + 0.38), (x, -0.03, b + 0.37), (x, y, b + 0.32)], r * 0.98, 16)
        stain("drip", x + side * 0.13, zb - 0.02, 0.30, 1.0, K.rng.uniform(0.2, 0.7), wall)
    with K.at(x, y, top - 0.005):
        K.ink("soil", 0.8).lathe([(r + 0.004, 0.0), (r + 0.004, 0.03)], 18)
        for a in range(6):
            c, s = math.cos(a * math.pi / 3), math.sin(a * math.pi / 3)
            K.tube([(0.056 * c, 0.056 * s, 0.02), (0.060 * c, 0.060 * s, 0.06), (0.03 * c, 0.03 * s, 0.10), (0, 0, 0.112)], 0.0028, 5)


def gas(K, x):
    """The gas main to the kitchens, painted yellow by the book, and the cupboard with the meters at its foot."""
    r, y = 0.030, -0.066
    K.ink("gas").cyl((x, y, 0.93), (x, y, 16.3), r, n=16)
    for k in range(STOREYS):
        b = 3.0 * k
        for z in (b + 1.75, b + 2.70):
            if 1.1 < z < 16.2:
                clip(K, x, y, z, r, "gas")
        if k:
            z = b + 1.22
            K.ink("gas", 0.9)
            with K.at(x, y, z - 0.035):
                K.lathe([(r, 0.0), (r + 0.008, 0.004), (r + 0.008, 0.066), (r, 0.07)], 16)
            K.tube([(x + 0.02, y, z), (x + 0.20, y, z), (x + 0.235, y + 0.008, z), (x + 0.25, y + 0.03, z), (x + 0.25, 0.02, z)], 0.0135, 10)
            K.ink("copper", 0.8).cyl((x + 0.085, y, z), (x + 0.135, y, z), 0.019, n=8, bev=0.002)
            K.ink("steel").box(x + 0.103, x + 0.117, y - 0.052, y - 0.015, z - 0.006, z + 0.006, 0.002)
            K.ink("mortar", 0.8).cyl((x + 0.25, -0.004, z), (x + 0.25, 0.0, z), 0.028, n=12)
    a0, a1, z0, z1, d = x - 0.17, x + 0.31, PAVE, 0.94, -0.265
    K.ink("cream", 0.95).box(a0, a1, d + 0.02, 0.0, z0 + 0.04, z1, 0.006)
    K.ink("steel", 0.5).box(a0 + 0.01, a1 - 0.01, d + 0.035, 0.0, z0, z0 + 0.045)
    K.ink("cream").box(a0 + 0.014, a1 - 0.014, d + 0.004, d + 0.022, z0 + 0.055, z1 - 0.03, 0.005)
    K.ink("cream", 0.9).plate([(a0 - 0.015, d - 0.012, z1 + 0.004), (a1 + 0.015, d - 0.012, z1 + 0.004), (a1 + 0.015, 0.0, z1 + 0.034), (a0 - 0.015, 0.0, z1 + 0.034)], 0.014)
    for i in range(6):
        z = z1 - 0.085 - i * 0.021
        K.ink("dark").box(a0 + 0.10, a1 - 0.10, d + 0.0032, d + 0.0045, z, z + 0.010)
        K.ink("cream", 0.85).plate([(a0 + 0.10, d - 0.004, z + 0.004), (a1 - 0.10, d - 0.004, z + 0.004), (a1 - 0.10, d + 0.004, z + 0.013), (a0 + 0.10, d + 0.004, z + 0.013)], 0.0015)
    for z in (z0 + 0.16, z1 - 0.13):
        K.ink("steel").cyl((a0 + 0.008, d + 0.004, z - 0.03), (a0 + 0.008, d + 0.004, z + 0.03), 0.006, n=8)
    K.ink("steel").box(a1 - 0.075, a1 - 0.040, d - 0.004, d + 0.004, 0.52, 0.60, 0.002)
    K.ink("dark").cyl((a1 - 0.0575, d - 0.004, 0.545), (a1 - 0.0575, d - 0.0055, 0.545), 0.005, n=3)
    printed(K, a0 + 0.13, a1 - 0.17, 0.60, 0.695, d + 0.0032, (1640, 420, 1940, 580), rough=0.6)


def flue(K, x, z, kind):
    if kind == "square":                                      # a balanced flue of the seventies in its guard
        K.ink("steel", 0.55).box(x - 0.155, x + 0.155, -0.012, 0.0, z - 0.155, z + 0.155, 0.003)
        K.ink("alu", 0.45).box(x - 0.125, x + 0.125, -0.085, -0.010, z - 0.125, z + 0.125, 0.006)
        for i in range(7):
            zz = z - 0.100 + i * 0.029
            K.ink("dark").box(x - 0.105, x + 0.105, -0.0862, -0.0845, zz, zz + 0.013)
        K.ink("steel", 0.8)
        for i in range(8):
            q = x - 0.165 + i * 0.330 / 7
            K.tube([(q, 0.0, z + 0.165), (q, -0.150, z + 0.165), (q, -0.165, z + 0.150), (q, -0.165, z - 0.150), (q, -0.150, z - 0.165), (q, 0.0, z - 0.165)], 0.0022, 5)
        for zz in (z - 0.165, z - 0.055, z + 0.055, z + 0.165):
            K.tube([(x - 0.165, 0.0, zz), (x - 0.165, -0.165, zz), (x + 0.165, -0.165, zz), (x + 0.165, 0.0, zz)], 0.0026, 5)
        stain("soot", x, z, 1.15, 1.25, K.rng.uniform(0.75, 1.0))
    elif kind == "round":                                     # the condensing boiler that took its place upstairs
        K.ink("white", 0.9).cyl((x, 0.0, z), (x, -0.012, z), 0.088, n=24, bev=0.003)
        K.cyl((x, -0.01, z), (x, -0.135, z), 0.050, n=22, caps=(True, False))
        K.ink("dark").cyl((x, -0.120, z), (x, -0.1205, z), 0.046, n=20)
        K.ink("white", 0.8).cyl((x, -0.115, z), (x, -0.160, z), 0.031, n=18, caps=(True, False))
        K.ink("dark").cyl((x, -0.150, z), (x, -0.1505, z), 0.028, n=16)
        stain("drip", x, z - 0.05, 0.32, 0.9, 0.35)
    else:                                                     # filled with cement when the flat went electric
        K.ink("mortar", 0.85).box(x - 0.17, x + 0.17, -0.004, 0.0, z - 0.16, z + 0.17, 0.003)
        stain("soot", x, z, 1.0, 1.0, 0.45)


def vent(K, x, z, ink, lost=False):
    s = 0.080
    K.ink(ink).box(x - s, x + s, -0.014, 0.0, z - s, z + s, 0.004)
    K.ink("dark").box(x - s + 0.014, x + s - 0.014, -0.0146, -0.0138, z - s + 0.014, z + s - 0.014)
    for i in range(5):
        zz = z - s + 0.016 + i * 0.026
        if not (lost and i in (1, 2)):
            K.ink(ink, 0.92).plate([(x - s + 0.013, -0.028, zz), (x + s - 0.013, -0.028, zz), (x + s - 0.013, -0.0135, zz + 0.024), (x - s + 0.013, -0.0135, zz + 0.024)], 0.0016)
    stain("drip", x, z - s, 0.30, 0.8, K.rng.uniform(0.35, 0.8))


def overflow(K, x, z, k):
    K.ink("white", 0.75).tube([(x, 0.01, z), (x, -0.10, z - 0.004), (x, -0.128, z - 0.010), (x, -0.142, z - 0.026)], 0.0108, 10)
    K.ink("mortar", 0.8).cyl((x, -0.005, z), (x, 0.0, z), 0.024, n=10)
    stain("drip", x, z - 0.015, 0.42, 2.1, k)


def air_brick(K, x, row):
    """215 x 65 mm in the place of a stretcher, square holes in two rows."""
    z = (row + 0.5) * RH
    K.ink("terracotta", K.rng.uniform(0.55, 0.8)).box(x - 0.1075, x + 0.1075, -0.003, 0.0, z - 0.0325, z + 0.0325, 0.002)
    K.ink("dark")
    for i in range(9):
        for j in (0, 1):
            a, b = x - 0.0935 + i * 0.0209, z - 0.0235 + j * 0.0255
            K.box(a, a + 0.0145, -0.0036, -0.0028, b, b + 0.0205)


def dish(K, x, z):
    """One dish for the whole block, on the wall under the parapet, looking south-east over the roofs."""
    K.ink("galv", 0.8).box(x - 0.09, x + 0.09, -0.008, 0.0, z - 0.14, z + 0.14, 0.002)
    for sx in (-1, 1):
        for sz in (-1, 1):
            K.cyl((x + sx * 0.065, -0.008, z + sz * 0.11), (x + sx * 0.065, -0.020, z + sz * 0.11), 0.009, n=6)
    K.tube([(x, 0.0, z), (x, -0.34, z), (x, -0.40, z + 0.03), (x, -0.42, z + 0.12), (x, -0.42, z + 0.42)], 0.024, 12)
    K.tube([(x, -0.02, z - 0.10), (x, -0.30, z - 0.01)], 0.012, 8)
    with K.at(x, -0.46, z + 0.36, rz=28.0, rx=62.0):                        # local +Z looks out along the beam
        R, D = 0.42, 0.075
        prof = [(max(0.001, R * i / 9), D * (i / 9) ** 2) for i in range(10)]
        K.ink("cream", 0.95, rough=0.6)
        K.lathe([(a, b - 0.004) for a, b in prof], 36, caps=(False, False))                            # its back
        K.lathe(prof[::-1], 36, caps=(False, False))                                                   # and the side that looks up
        K.lathe([(R, D - 0.004), (R + 0.010, D - 0.004), (R + 0.010, D + 0.006), (R, D + 0.006)], 36, caps=(False, False))
        K.ink("galv", 0.7).box(-0.07, 0.07, -0.09, 0.09, -0.05, -0.002, 0.004)
        K.tube([(0.0, -0.40, 0.035), (0.0, -0.47, 0.10), (0.0, -0.10, 0.46)], 0.012, 8)
        K.ink("cream", 0.8).cyl((0.0, -0.10, 0.42), (0.0, -0.075, 0.52), 0.026, n=14, bev=0.004)
        K.box(-0.022, 0.022, -0.075, -0.020, 0.50, 0.57, 0.004)


def cables(K, x):
    """Aerial cable for every flat: down between the stack and the gas in clips, off along a bed joint on each floor."""
    r = K.rng
    for i in range(5):
        cx, end, left = x + i * 0.0105, 3.0 * (5 - i) + 2.775, i % 2 == 0
        K.ink("cable", r.uniform(0.8, 2.4))
        if end < 16.0:
            pts, z = [(10.6, -0.02, 16.98 - i * 0.01), (10.1, -0.012, 16.62 + i * 0.012), (cx + 0.10, -0.008, 16.50 + i * 0.012), (cx, -0.007, 16.38)], 16.38
            while z - 0.45 > end + 0.05:
                z -= 0.45
                pts.append((cx + r.uniform(-0.0018, 0.0018), -0.0065, z))
            pts += [(cx, -0.0065, end + 0.030), (cx + (-0.02 if left else 0.02), -0.0065, end + 0.006)]
        else:                                                 # the top floor's own comes straight across from the dish
            pts = [(10.6, -0.02, 17.0), (10.3, -0.010, end + 0.05)]
            cx = 10.25
        xe, d = (8.62, -1) if left else (10.02, 1)
        n = max(2, int(abs(xe - cx) / 0.18))
        pts += [(cx + (xe - cx) * q / n, -0.0065, end + r.uniform(-0.003, 0.003)) for q in range(1, n + 1)]
        pts += [(xe + d * 0.02, -0.0065, end - 0.02), (xe + d * 0.022, -0.010, end - 0.10), (xe + d * 0.03, -0.012, end - 0.125), (xe + d * 0.045, -0.008, end - 0.10), (xe + d * 0.05, 0.02, end - 0.085)]
        K.tube(pts, 0.0036, 6)
        K.ink("cable", 1.2)
        for q in range(1, n + 1, 2):
            a = cx + (xe - cx) * (q - 0.4) / n
            K.box(a - 0.004, a + 0.004, -0.0125, 0.0, end - 0.006, end + 0.008, 0.001)
    z = 15.9
    while z > 3.2:
        n = sum(1 for i in range(1, 5) if 3.0 * (5 - i) + 2.775 < z)
        if n:
            K.ink("cable", 1.6).box(x + 0.0035, x + n * 0.0105 + 0.007, -0.0125, 0.0, z - 0.004, z + 0.004, 0.001)
        z -= 0.45


def front():
    K = Kit("SM_Facade_Front", 23, ao=0.35, ground=False)
    for x in (3.135, 15.465):
        rainwater(K, x)
    soil_stack(K, 9.42)
    gas(K, 9.80)
    cables(K, 9.555)
    for k, kind in enumerate(("square", "round", "square", "patch", "round", "square")):
        flue(K, 11.86, 3.0 * k + 2.08, kind)
        vent(K, 9.98, 3.0 * k + 2.36, ("white", "brownpvc", "white", "white", "brownpvc", "cream")[k], k == 2)
        if k:
            overflow(K, 8.93, 3.0 * k + 2.42, (0.0, 0.35, 0.95, 0.5, 0.25, 0.8)[k])
        for x in (3.0 * BU, 79.0 * BU):                       # bedrooms at the two ends: an air brick under each ceiling (even course)
            air_brick(K, x, 40 * k + 36)
    for n in (8, 24, 45, 56, 69, 79):                         # and under the ground floor, all along (odd course)
        air_brick(K, (n + 0.5) * BU, 5)
    dish(K, 10.6, 17.05)
    K.ink("greypvc", 0.8).box(9.52, 9.66, -0.075, 0.0, 2.02, 2.24, 0.006)                      # the telephone people's box
    K.ink("cable", 1.5).tube([(9.59, -0.03, 2.03), (9.59, -0.012, 1.90), (9.585, -0.008, 1.15), (9.60, -0.01, 1.02), (9.63, -0.03, 0.96)], 0.006, 6)
    for k in range(STOREYS):                                  # what runs off the sills
        for bay in range(6):
            if not ((k == 0 and bay == 2) or (k and bay in (1, 4))):
                stain("sill", 0.3 + 3 * bay + 1.5, 3.0 * k + 1.092, 1.42, round(K.rng.uniform(0.75, 0.84), 3), K.rng.uniform(0.45, 0.95))
    return K


def west():
    """The gable towards the lawn, seen from it: x runs from the back corner to the street corner."""
    K = Kit("SM_Facade_West", 31, ao=0.35, ground=False)
    with K.at(0.0, 12.6, 0.0, rz=-90.0):
        a0, a1, b0, b1 = 8.55, 9.15, 2.28, 2.68
        K.ink("alu", 0.8).box(a0, a1, -0.006, -0.002, b0, b1, 0.001)
        printed(K, a0 + 0.002, a1 - 0.002, b0 + 0.002, b1 - 0.002, -0.0064, (1400, 0, 2000, 400), rough=0.55)
        for x in (a0 + 0.04, a1 - 0.04):
            for z in (b0 + 0.04, b1 - 0.04):
                screw(K, x, -0.0064, z, 0.006)
        soil_stack(K, 3.62, 1, 0.45, wall="west")
        for n in (12, 27, 36, 50):
            air_brick(K, n * 0.225, 5)
    return K


# ------------------------------------------------------------------ the crack and its gauge
GX, GZ = 18.02, 1.4625                          # where the gauge sits over the crack
DX, DZ = 0.0130, -0.0020                        # how far the cross has moved since the first reading


def crack_path():
    """[(x, z)] corners of the crack: up a joint, along a bed, up the next joint, from the pavement to the sill above."""
    rnd = random.Random(1412)
    row, x, pts = 4, None, []
    while row * RH < 7.05:
        zc = (row + 0.5) * RH
        u = (18.20 - 0.105 * zc - (0.030 * (zc - 3.0) ** 1.6 if zc > 3.0 else 0.0)) / BU                 # what it follows, in bricks
        off = 0.0 if row % 2 else 0.5                          # joints of the odd courses lie at whole bricks from the corner
        near = round(u - off) + off
        if x is not None and rnd.random() < 0.10 and abs(x / BU - u) < 0.45:
            near = x / BU                                      # straight through a brick now and then
        pts += [(near * BU, row * RH), (near * BU, (row + 1) * RH)]
        x = near * BU
        row += 1
    return pts


def crack():
    K = Kit("SM_Facade_Crack", 41, ao=0.05, ground=False)
    r = random.Random(77)
    pts = crack_path()
    x0 = pts[0][0]
    pts = [(x0 + 0.03, PAVE), (x0 + 0.012, 0.20), (x0 - 0.006, 0.25)] + pts

    def wide(z):
        return 0.0045 + 0.0052 * z if z < 3.6 else max(0.002, 0.0232 - 0.0060 * (z - 3.6))

    def strip(a, b, w0, w1):
        """A ragged black gap from a to b, open w0 .. w1."""
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        if ln < 1e-4:
            return
        tx, tz, n = dx / ln, dz / ln, max(2, int(ln / 0.0065))
        v = []
        for i in range(n + 1):
            t = i / n
            w = (w0 + (w1 - w0) * t) * 0.5
            cx, cz = a[0] + dx * t, a[1] + dz * t
            q0, q1 = w * r.uniform(0.62, 1.35), w * r.uniform(0.62, 1.35)
            v += [(cx - tz * q0, -0.0010, cz + tx * q0), (cx + tz * q1, -0.0010, cz - tx * q1)]
        A, B, C = v[0], v[1], v[3]
        out = (B[2] - A[2]) * (C[0] - A[0]) - (B[0] - A[0]) * (C[2] - A[2]) < 0                       # facing the street
        f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        K.ink("dark", 0.8).mesh(v, f if out else [q[::-1] for q in f])

    for a, b in zip(pts, pts[1:]):
        level = 0.40 if abs(b[1] - a[1]) < 1e-4 else 1.0       # the beds open less than the joints
        strip(a, b, wide(a[1]) * level, wide(b[1]) * level)
        for _ in range(3):                                     # mortar still hanging on, and broken arrises
            t, s = r.random(), r.uniform(0.0025, 0.0075)
            z = a[1] + (b[1] - a[1]) * t
            K.ink("fresh", r.uniform(0.5, 1.0)).blob((a[0] + (b[0] - a[0]) * t + r.choice((-1, 1)) * wide(z) * 0.55, -0.0005, z), (s, 0.0035, s * r.uniform(0.8, 1.8)), 6, 4, 0.35, r.randrange(999))
    for _ in range(46):                                        # what fell out of it lies on the pavement
        s = r.uniform(0.003, 0.016)
        K.ink("fresh" if r.random() < 0.7 else "terracotta", r.uniform(0.5, 0.95)).blob((x0 + r.gauss(0, 0.09), -abs(r.gauss(0.03, 0.05)) - 0.006, PAVE + s * 0.35), (s, s * r.uniform(0.6, 1.2), s * 0.8), 6, 4, 0.35, r.randrange(999), 0.3)
    return K


def gauge():
    """The tell-tale, its own origin at the middle of the grid, face to -Y: the left plate carries the grid, the right the cross."""
    K = Kit("SM_Facade_Gauge", 51, ao=0.05, ground=False)
    h = 0.0225
    for x0, x1, y, dz, xs in ((-0.090, 0.040, -0.0040, 0.0, -0.082), (-0.038 + DX, 0.090 + DX, -0.0072, DZ, 0.082 + DX)):
        K.cur = (CLEAR, (1.0, 1.0, 1.0), 0.1, 0.0, 0, 0.0)
        K.box(x0, x1, y - 0.0028, y, -h + dz, h + dz, 0.0008)
        for z in (-0.013, 0.013):
            screw(K, xs, y - 0.0030, z + dz, 0.0038)
            K.ink("rubber").cyl((xs, 0.0, z + dz), (xs, y, z + dz), 0.0050, n=10)
    printed(K, -0.03657, 0.03657, -0.0198, 0.0168, -0.00705, (0, 0, 1024, 512), GAUGE, 2048.0, 512.0, 0.3)
    printed(K, -0.03657 + DX, 0.03657 + DX, -0.0198 + DZ, 0.0168 + DZ, -0.01022, (1024, 0, 2048, 512), GAUGE, 2048.0, 512.0, 0.3)
    return K


# ------------------------------------------------------------------
def ue(x, y, z):
    return [round(100 * x, 2), round(-100 * y, 2), round(100 * z, 2)]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    L.clear_scene()
    os.makedirs(OUT, exist_ok=True)
    rep = {}
    for fn in (entrance, front, west, crack, gauge):
        K = fn()
        ob = K.build(bake=fn not in (crack, gauge))
        rep[K.name] = K.stats()
        if "export" in args:
            rep[K.name]["bytes"] = L.export(ob, os.path.join(OUT, K.name + ".fbx"))
    placed = {"meshes": {n: [0.0, 0.0, 0.0] for n in rep if n != "SM_Facade_Gauge"}, "gauge": ue(GX, 0.0, GZ),
              "pencil": {"at": ue(18.335, 0.0, 1.42), "size": [40.0, 40.0]},
              "stains": [{"kind": k, "wall": wall, "x": round(100 * x, 1), "z": round(100 * (z if k == "soot" else z - h / 2), 1), "size": [round(100 * w, 1), round(100 * h, 1)],
                          "strength": round(s, 2)} for k, x, z, w, h, s, wall in STAINS]}
    with open(os.path.join(OUT, "TD_Facade_Placed.json"), "w") as f:
        json.dump(placed, f, indent=1)
    rep["stains"] = len(placed["stains"])
    print("@@JSON@@" + json.dumps(rep))


if __name__ == "__main__" and not os.environ.get("TD_FACADE_KIT_NO_RUN"):
    main()
