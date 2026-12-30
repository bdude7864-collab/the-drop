"""THE DROP - what stands where in Mr Okafor's shop, in its own frame, and the goods after the fall.

The goods start in rows on their shelves. Blender's rigid bodies shake them and let them come to rest with the floor 7 degrees out of true; what they are then is
kept in export/shop/TD_Shop_settled.json, so the meshes can be made again without a new fall (td_shop.py --settle asks for one).
"""
import json
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

import td_shop_building as B
import td_shop_goods as G
import td_shop_things as H
from td_shop_lib import T, n3, rotx, roty, rotz

PLUMB = roty(B.TILT)                                   # what hangs or floats is level in the world, not in the shop
FREEZER = T(6.35, 0.90, 0.0)
ZC = B.CELLAR[4]


def lean(x_foot, deg):
    """A wall unit whose low foot stands at x_foot and that leans towards the front by deg."""
    a = math.radians(deg)
    return T(x_foot + 0.475 * math.cos(a), B.SIDE - 0.012, 0.475 * math.sin(a)) @ roty(-deg)


ISLAND = T(3.0, 0.42, 0.0) @ rotz(9.0) @ T(0, -0.33, 0) @ rotx(2.2) @ T(0, 0.33, 0)
UNITS = [("SM_Shop_ShelfWall", lean(0.62, 1.2)), ("SM_Shop_ShelfWall_B", lean(1.63, 3.0)), ("SM_Shop_ShelfWall", lean(2.62, 4.2)), ("SM_Shop_ShelfWall", lean(3.52, 2.6)), ("SM_Shop_ShelfWall_B", lean(4.49, 0.8))]
COUNTER = T(3.40, -1.475, 0.0) @ rotz(180.6)
FRIDGE = T(5.60, -2.590, 0.0) @ rotz(180)
JARS = T(4.15, -2.592, 1.30) @ rotz(180)
BOX = T(7.60, -0.30, ZC + 0.332) @ rotz(207)
PHONE_WALL = T(*H.PHONE_AT) @ rotz(180)
RACKS = [T(4.36, 2.385, ZC) @ rotz(0) @ rotx(-1.2), T(5.50, 2.385, ZC) @ roty(-0.7), T(3.625, -0.85, ZC) @ rotz(90) @ rotx(-1.0)]


def static():
    """(mesh, matrix, name of its own actor or None)."""
    I = Matrix.Identity(4)
    out = [(n, I, None) for n in ("SM_Shop_Floor", "SM_Shop_Wall_L", "SM_Shop_Wall_R", "SM_Shop_Wall_B", "SM_Shop_Wall_F", "SM_Shop_Ceiling", "SM_Shop_Trim", "SM_Shop_Papers", "SM_Shop_Cracks",
                               *("SM_Shop_Cellar_" + k for k in ("Floor", "L", "R", "B", "F", "Top")), "SM_Shop_Joists", "SM_Shop_HatchFrame", "SM_Shop_Stairs", "SM_Shop_Front", "SM_Shop_WindowGlass")]
    out += [(n, m, None) for n, m in UNITS] + [("SM_Shop_ShelfIsland", ISLAND, None), ("SM_Shop_Counter", COUNTER, None), ("SM_Shop_Tobacco", T(2.90, -2.592, 0.98) @ rotz(180), None), ("SM_Shop_JarShelf", JARS, None),
            ("SM_Shop_Fridge", FRIDGE, None), ("SM_Shop_FridgeGlass", FRIDGE, None), ("SM_Shop_Noticeboard", T(1.52, -2.592, 1.60) @ rotz(180), None), ("SM_Shop_Calendar", T(4.98, -2.590, 1.86) @ PLUMB @ rotz(180), None),
            ("SM_Shop_Clock", T(7.985, -1.30, 2.33) @ rotz(-90), None), ("SM_Shop_BackDoor", T(7.995, -1.30, 0.0) @ rotz(-90), None), ("SM_Shop_Coats", T(7.995, -1.30, 0.0) @ rotz(-90), None), ("SM_Shop_Door", T(0.0, -1.70, 0.0) @ rotz(8), None),
            ("SM_Shop_Lamp", T(-0.305, 0.20, 3.13), None), ("SM_Shop_TubeLit", T(2.60, -0.20, 2.632), None), ("SM_Shop_TubeDead", T(6.10, 0.25, 2.645), None), ("SM_Shop_Bulb", T(6.20, -0.40, -0.25) @ PLUMB, None),
            ("SM_Shop_Till", T(2.62, -1.50, 0.920) @ rotz(-9), None), ("SM_Shop_Charity", T(2.36, -1.33, 0.920) @ rotz(196), None), ("SM_Shop_BarBox_A", T(3.72, -1.34, 0.920) @ rotz(183), None), ("SM_Shop_BarBox_B", T(3.925, -1.335, 0.920) @ rotz(178), None),
            ("SM_Shop_BarBox_C", T(4.135, -1.35, 0.920) @ rotz(186), None), ("SM_Shop_PaperRack", T(0.80, 0.62, 0.0) @ rotz(84), None), ("SM_Shop_WallPhone", PHONE_WALL, None)]
    out += [("SM_Shop_Rack", m, None) for m in RACKS]
    out += [("SM_Shop_Scales", T(3.47, -1.64, 0.920) @ rotz(174), None), ("SM_Shop_CardRack", T(0.62, -2.592, 1.05) @ rotz(180), None), ("SM_Shop_Wireless", T(3.32, -2.42, 0.716) @ rotz(168), None),
            ("SM_Shop_FallenBoard", T(1.55, 1.42, 0.40) @ rotz(38) @ roty(20) @ rotx(180), None), ("SM_Shop_FallenBoard", T(5.10, 0.10, 0.030) @ rotz(-52) @ rotx(4), None), ("SM_Shop_Mop", T(7.88, -0.35, 0.0) @ roty(9) @ rotx(-7), None),
            ("SM_Shop_Flask", T(7.80, -1.05, ZC) @ rotz(150), None), ("SM_Shop_Blanket", T(7.215, -0.945, ZC + 0.664) @ rotz(-9), "Blanket")]
    # borrowed from the homes kit (/Game/TheDrop/Props/Home): his stool and kettle, the extinguisher, a bucket, and a tricycle he has kept in the cellar for thirty years
    out += [("SM_Home_Stool_A", T(3.86, -1.92, 0.0) @ rotz(24), None), ("SM_Home_Kettle_A", T(2.52, -2.52, 0.716) @ rotz(160), None), ("SM_Home_Mug_A", T(2.76, -2.50, 0.716) @ rotz(40), None), ("SM_Home_Extinguisher_A", T(7.95, -0.70, 0.0) @ rotz(-90), None),
            ("SM_Home_Bucket_A", T(7.86, -0.46, 0.0) @ rotz(30), None), ("SM_Home_Tricycle_A", T(7.62, 1.62, ZC) @ rotz(-62), None)]
    for k, x, y, z, a in (("A", 5.35, 0.35, 0.0, 20), ("B", 4.85, -0.55, 0.0, 130), ("B", 6.2, -0.45, 0.0, 250), ("A", 7.05, -1.05, 0.0, 80), ("B", 7.45, 0.85, 0.0, 10), ("B", 3.05, -1.55, 0.921, 40), ("B", 5.05, 1.65, 0.0, 200), ("A", 7.35, 1.9, ZC, 60), ("B", 7.55, 0.4, ZC, 160), ("B", 6.95, -1.45, ZC, 310)):
        out.append(("SM_Shop_Crumbs_" + k, T(x, y, z) @ rotz(a), None))
    # three things that burst on the dry part of the floor, each with the packet it came out of
    out += [("SM_Shop_Spill_Flour", T(5.215, -0.650, 0.0) @ rotz(7), None), ("SM_Shop_Good_Flour", T(5.645, -0.605, 0.038) @ rotz(8) @ roty(-93) @ rotz(90), None),
            ("SM_Shop_Spill_Jam", T(5.10, 0.88, 0.0) @ rotz(-14), None), ("SM_Shop_Spill_Penne", T(5.30, 1.62, 0.0) @ rotz(-9), None), ("SM_Shop_Good_Pasta", T(5.44, 1.60, 0.030) @ rotz(83) @ rotx(4), None)]
    lo, up = ["Mint", "Humbug", "Pear", "Cola", "Lemon", "Rhubarb"], ["Rhubarb", "Lemon", "Cola", "Pear", "Mint"]
    rng = random.Random(5)
    for z, row in ((1.30, lo), (1.64, up)):                                    # they have run down to the front end of their boards
        x = 3.556 + 0.066
        for i, k in enumerate(row):
            m = T(x, -2.592 + 0.090, z) @ rotz(180 + rng.uniform(-16, 16)) @ roty(rng.uniform(0, 1.5))
            out += [("SM_Shop_Jar_" + k, m, "Jar_Mint" if k == "Mint" and z < 1.5 else None), ("SM_Shop_JarGlass", m, "JarGlass_Mint" if k == "Mint" and z < 1.5 else None)]
            x += 0.1305 + (0.012 if i % 3 == 1 else 0.0)
    m = T(4.52, -1.60, 0.920 + 0.0645) @ rotz(24) @ roty(90) @ rotz(100)         # one lies on the counter
    out += [("SM_Shop_Jar_Cola", m, None), ("SM_Shop_JarGlass", m, None)]
    # what the mission moves
    out += [("SM_Shop_ShutterDoor", T(B.SHUTTER_X, (B.DOOR[0] + B.DOOR[1]) / 2, 0.0), "Shutter"), ("SM_Shop_Bell", T(0.027, -1.25, 2.205), "Bell"), ("SM_Shop_Freezer", FREEZER, "Freezer"),
            ("SM_Shop_FreezerLid", FREEZER @ T(0.35, 0, 0.820), "FreezerLid"), ("SM_Shop_Hatch", T(B.HATCH[1], (B.HATCH[2] + B.HATCH[3]) / 2, 0.0), "Hatch")]
    out += [("SM_Shop_Frozen_" + k, FREEZER, "Frozen_" + k) for k in ("Peas", "Fish", "Ice", "Lamb")]
    out += [("SM_Shop_Crate", T(7.22, -0.95, ZC) @ rotz(5), "Crate_A"), ("SM_Shop_Crate", T(7.225, -0.945, ZC + 0.662) @ rotz(-7) @ rotx(180), "Crate_B"), ("SM_Shop_Crate", T(7.70, -1.52, ZC + 0.330) @ rotz(12) @ rotx(180), None),
            ("SM_Shop_Crate", T(7.60, -0.30, ZC + 0.330) @ rotz(24) @ rotx(180), None), ("SM_Shop_Ledger", T(7.68, -1.50, ZC + 0.332) @ rotz(118), "Ledger"), ("SM_Shop_LostBox", BOX, "LostBox"), 
            ("SM_Shop_Phone", BOX @ T(*H.BOX_TOP["phone"]) @ rotz(-38), "Phone"), ("SM_Shop_Handset", T(*H.HANDSET_AT) @ rotz(-14) @ roty(97), "Handset"), ("SM_Shop_PhoneCord", PHONE_WALL, "PhoneCord")]
    # crates of the dairy, up and down
    for x, y, z, a, up in ((7.62, -2.33, 0.0, 4, 0), (7.60, -2.32, 0.332, -3, 0), (7.63, -2.35, 0.664, 9, 0), (7.20, -2.36, 0.0, 14, 0), (6.98, 1.55, ZC, 20, 0), (4.95, -1.62, ZC, -12, 0), (4.94, -1.60, ZC + 0.332, 3, 0), (4.40, -0.15, ZC + 0.18, 40, 90)):
        out.append(("SM_Shop_Crate", T(x, y, z) @ rotz(a) @ rotx(up), None))
    return out


# ------------------------------------------------------------------ the goods before the fall
WALL = [      # unit: what stands on its five shelves, from the bottom
    [["Powder", "Powder"], ["Loo4", "Loo4"], ["Bleach", "WashUp", "Bleach"], ["LooRoll", "Matches", "WashUp"], ["LooRoll", "LooRoll"]],
    [["DogBiscuit", "DogFood"], ["DogFood", "Beans", "Beans"], ["Rice", "Soup"], ["Peaches", "Rice", "Sardines"], ["Custard", "Rice"]],
    [["Flour", "Sugar", "Flour"], ["Sugar", "Pasta", "Flour"], ["Tea", "Custard", "Tea"], ["Tea", "Jam", "Jam"], ["Pasta", "Matches"]],
    [["Squash", "Squash"], ["Flakes", "Wheat"], ["Wheat", "Flakes"], ["Digestive", "CustardCream", "Digestive"], ["Noodle", "Noodle", "Tea"]],
    [["Water", "Squash"], ["Beans", "Soup", "Peaches"], ["Digestive", "CustardCream"], ["Jam", "Custard", "Sardines"], ["CustardCream", "Digestive"]],
]
ISLE = {      # side, bay: four shelves
    (-1, -1): [["Crisps_Red", "Crisps_Blue"], ["Digestive", "CustardCream"], ["Bar_A", "Bar_B", "Bar_C", "Matches"], ["Noodle", "Eggs"]], (-1, 1): [["Bread", "Bread"], ["Beans", "Soup", "Beans"], ["Soup", "Peaches", "Rice"], ["Jam", "Tea"]],
    (1, -1): [["Water", "Water"], ["Crisps_Green", "Crisps_Red"], ["Crisps_Blue", "Noodle"], ["Sardines", "Matches"]], (1, 1): [["Loo4", "Powder"], ["DogFood", "Rice"], ["Flour", "Sugar"], ["CustardCream", "Bar_B"]],
}
TILE = {"Crisps_Red": "stand", "Crisps_Blue": "stand", "Crisps_Green": "stand", "Pasta": "stand"}                         # bags stand on their crimped end


def row(M, y0, side, depth, z, w, kinds, rng, full=0.86):
    """Fills one shelf. M: the unit; y0: where the shelf begins; side: which way it looks. Returns [(good, matrix)]."""
    out = []
    if not kinds:
        return out
    part = (w - 0.04) / len(kinds)
    for k, kind in enumerate(kinds):
        sx, sy, sz = G.GOODS[kind][2]
        X = Matrix.Identity(4)
        if TILE.get(kind) == "stand":
            sx, sy, sz, X = sx, sz, sy, rotx(90)
        if kind.startswith("Bar"):
            sx, sy, X = sy, sx, rotz(90)
        if kind in ("Digestive",) and depth < 0.33:
            X, sx, sz = roty(90), sz, sx
        gx, gy = sx + 0.006, sy + 0.006
        nx, ny = max(1, int(part / gx)), max(1, min(4, int((depth - 0.012) / gy)))
        nz = 2 if sz < 0.13 and kind not in ("Eggs", "Bread") else 1
        if kind in ("Sardines", "Matches", "Bar_A", "Bar_B", "Bar_C"):
            nz = 4
        for i in range(nx):
            for j in range(ny):
                for q in range(nz):
                    if rng.random() > full - 0.12 * q:
                        break
                    p = Vector((-w / 2 + 0.02 + part * k + (part - nx * gx) / 2 + gx * (i + 0.5), y0 + side * (depth - gy * (j + 0.5) - 0.004), z + 0.002 + sz * (q + 0.5) + 0.0006 * q))
                    out.append((kind, M @ T(*p) @ rotz(rng.uniform(-3, 3) + (180 if side > 0 else 0)) @ X))
    return out


def before():
    rng = random.Random(21)
    out = []
    for (name, M), kinds in zip(UNITS, WALL):
        for i, (z, d) in enumerate(((0.125, 0.43), (0.52, 0.34), (0.88, 0.34), (1.23, 0.30), (1.58, 0.30))):
            if name.endswith("_B") and i == 2:                                # the one that hangs from one bracket: a few that caught on its lip
                X = T(-0.475, 0, z) @ roty(13.0) @ rotx(4.0) @ T(0.475, 0, -z)
                out += row(M @ X, -0.050, -1, d - 0.02, z, 0.93, kinds[i], rng, 0.45)
                continue
            out += row(M, -0.050, -1, d - 0.02, z, 0.93, kinds[i], rng, 0.92)
    for kind, x, y, a in (("Digestive", 3.0, -1.62, 90), ("Tea", 4.36, -1.62, 10), ("Matches", 3.58, -1.66, 0), ("Matches", 3.60, -1.60, 90), ("Cola", 4.44, -1.36, 0)):
        out.append((kind, T(x, y, 0.93 + G.GOODS[kind][2][2] / 2 + 0.004) @ rotz(a)))
    # on the counter and behind it, by the window, on the racks below
    for kind, n, x0, y0, dx, z in (("Gazette", 9, 3.20, -1.38, 0.0, 0.93),):
        for i in range(n):
            out.append((kind, T(x0 + rng.uniform(-0.01, 0.01), y0 + rng.uniform(-0.01, 0.01), z + 0.015 * i) @ rotz(90 + rng.uniform(-4, 4))))
    for i, kind in enumerate(("Flakes", "Tea", "Custard", "Beans", "Beans", "Soup", "Loo4", "Squash", "Wheat", "Digestive", "Rice", "Bread")):                     # the window's display
        out.append((kind, T(0.16 + 0.18 * (i % 2), -0.18 + 0.215 * i, 0.49 + G.GOODS[kind][2][2] / 2 + 0.002) @ rotz(-90 + rng.uniform(-20, 20))))
    return out


def after():
    """The free-standing shelf's goods, and what tumbled down on the dry floor and was stopped there: by the shelf's upper end, by the counter's, by the foot of the last wall units."""
    rng = random.Random(33)
    out = []
    for (side, bay), kinds in ISLE.items():
        for i, (z, d) in enumerate(((0.125, 0.30), (0.50, 0.25), (0.84, 0.25), (1.17, 0.22))):
            out += row(ISLAND @ T(bay * 0.6, 0, 0), side * 0.016, side, d - 0.006, z, 1.13, kinds[i], rng, 0.90)
    heaps = ((26, (4.42, 5.05), (0.28, 1.05), ("Beans", "Soup", "Tea", "Flakes", "Peaches", "Digestive", "Custard", "Jam", "Wheat", "Rice", "Flour")), (20, (4.78, 5.10), (-1.80, -1.28), ("Cola", "Beans", "Ginger", "Matches", "CustardCream", "Bar_A", "Soup", "Lemonade", "Squash", "Bar_B")),
             (30, (4.45, 5.45), (1.55, 2.02), ("Squash", "Water", "Beans", "Digestive", "CustardCream", "Noodle", "Sardines", "Peaches", "Flakes", "Jam", "Crisps_Red", "Loo4")))
    for n, (x0, x1), (y0, y1), kinds in heaps:
        for i in range(n):
            out.append((rng.choice(kinds), T(rng.uniform(x0, x1), rng.uniform(y0, y1), 0.14 + 0.115 * (i // 4) + 0.03 * (i % 4)) @ rotz(rng.uniform(0, 360)) @ rotx(rng.choice((0, 90, 90, 25, -70)))))
    return out


def fridge_goods():
    """Cans and bottles in the fridge, upright, run together towards the front of the shop."""
    rng = random.Random(9)
    out = []
    z0 = 0.305
    for i, kinds in enumerate((["Milk", "Milk", "Water"], ["Cola", "Cola", "Ginger", "Ginger"], ["Lemonade", "Lemonade", "Cola"], ["Water", "Water"], ["Ginger", "Cola"])):
        z = z0 + 0.290 * i + (0.005 if i == 0 else -0.014)
        x = 0.335                                                           # the unit is turned: its +x end is the shop's low end
        col = 0
        while True:
            kind = kinds[min(len(kinds) - 1, int(col / 9 * len(kinds)))]
            sx, sy, sz = G.GOODS[kind][2]
            x -= sx / 2 + 0.001
            if x < -0.33 or col > 9:
                break
            for j in range(4 if sy < 0.09 else 3):
                if rng.random() < (0.10 if j else 0.18) + 0.03 * col:
                    continue
                a = 0.0 if rng.random() < 0.85 else rng.uniform(2, 6)
                out.append((kind, FRIDGE @ T(x, -0.44 + (sy + 0.004) * j, z + sz / 2) @ roty(a) @ rotz(rng.uniform(-60, 60) if sx < 0.09 else 0)))
            x -= sx / 2 + (0.0 if rng.random() < 0.8 else 0.02)
            col += 1
    return out


# ------------------------------------------------------------------ the fall
def walls():
    """What stops things: (middle, size, matrix)."""
    out = [((4, 0, -0.10), (8.4, 5.6, 0.2)), ((-0.10, 0, 1.3), (0.2, 5.4, 2.7)), ((8.1, 0, 1.3), (0.2, 5.4, 2.7)), ((4, 2.70, 1.3), (8.4, 0.2, 2.7)), ((4, -2.70, 1.3), (8.4, 0.2, 2.7)), ((0.275, 1.0, 0.245), (0.55, 2.86, 0.49)), ((0.535, 1.0, 0.27), (0.03, 2.86, 0.54)),
           ((0.46, -1.66, 1.0), (0.93, 0.06, 2.0)), ((6.35, 0.9, 0.44), (0.74, 1.34, 0.88))]
    out = [(Vector(c), s, Matrix.Identity(4)) for c, s in out]
    for name, M in UNITS + [("SM_Shop_ShelfIsland", ISLAND), ("SM_Shop_Counter", COUNTER), ("SM_Shop_Fridge", FRIDGE), ("SM_Shop_PaperRack", T(0.80, 0.62, 0.0) @ rotz(84))]:
        out += [(Vector(q[:3]), q[3:6], M @ q[6] if len(q) > 6 else M) for q in H.COLS[name]]
    return out


HARD = ((1, 6, (-5.6, -2.0, -7.0)), (7, 13, (-4.8, 2.8, -6.0)), (14, 20, (-4.4, -3.0, -9.0)), (21, 27, (-3.6, 2.2, -9.0)), (28, 33, (-3.0, -1.6, -10.0)))
MILD = ((1, 6, (-3.8, -1.0, -8.5)), (7, 12, (-3.2, 1.5, -8.5)), (13, 18, (-2.6, -1.2, -9.5)))


def settle(items, jolt=HARD, frames=170, still=()):
    """Lets the goods fall, jolted by jolt (from frame, to frame, gravity then); still: goods that lie there already. Returns [(good, matrix)] at rest."""
    sc = bpy.context.scene
    col = bpy.data.collections.new("fall")
    sc.collection.children.link(col)
    with bpy.context.temp_override(scene=sc):
        if sc.rigidbody_world is None:
            bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world
    w.collection = col
    w.substeps_per_frame, w.solver_iterations = 12, 14
    w.point_cache.frame_start, w.point_cache.frame_end = 1, frames + 2
    cube = bpy.data.meshes.new("c")
    cube.from_pydata([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def body(M, size, kind, shape, mass, mu):
        me = cube.copy()
        me.transform(Matrix.Diagonal((*size, 1.0)))
        ob = bpy.data.objects.new("b", me)
        ob.matrix_world = M
        sc.collection.objects.link(ob)
        col.objects.link(ob)
        rb = ob.rigid_body
        rb.type, rb.collision_shape, rb.mass, rb.friction, rb.restitution = kind, shape, mass, mu, 0.05
        rb.use_margin, rb.collision_margin = True, 0.0008
        rb.linear_damping, rb.angular_damping = 0.06, 0.22
        return ob
    for c, s, M in walls():
        body(M @ T(*c), s, "PASSIVE", "BOX", 1.0, 0.45)
    for kind, M in still:
        _, shape, size, _, _ = G.GOODS[kind]
        body(M, size, "PASSIVE", shape, 1.0, 0.45)
    obs = []
    for kind, M in items:
        _, shape, size, mass, _ = G.GOODS[kind]
        obs.append(body(M, size, "ACTIVE", shape, mass, 0.34 if shape == "BOX" else 0.38))
    g = 9.81
    a = math.radians(B.TILT)
    rest = (-g * math.sin(a), 0, -g * math.cos(a))
    bpy.context.view_layer.update()
    for f in range(1, frames + 1):
        sc.gravity = rest
        for f0, f1, v in jolt:
            if f0 <= f <= f1:
                sc.gravity = v
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    out = [(kind, ob.evaluated_get(dg).matrix_world.copy()) for (kind, _), ob in zip(items, obs)]
    for ob in list(col.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)
    sc.gravity = (0, 0, -9.81)
    return out


WAY = (0.15, 5.60, -1.13, -0.20)                                              # the way along the counter that has to stay free: x0, x1, y0, y1


def sorted_out(rest):
    """What came to rest where it may lie; what floats is taken off the drowned floor. Returns (goods, how many float of each)."""
    keep, swim, rng = [], {}, random.Random(3)
    path = 0
    for kind, M in rest:
        p = M.translation
        if not (0.0 < p.x < 8.0 and abs(p.y) < 2.6 and 0.0 < p.z < 2.6):
            continue
        size = G.GOODS[kind][2]
        low = p.z < 0.45
        if low and WAY[0] < p.x < WAY[1] and WAY[2] < p.y < WAY[3]:           # a few flat things may lie in the way, no heaps
            path += 1
            if p.z > 0.085 or (p.y > -0.98 and path % 2):
                continue
        if p.z < 0.95 and p.x > 5.75 and 0.0 < p.y < 1.80:                    # nothing leans on what will be moved
            continue
        if G.GOODS[kind][4] and p.z < B.water(p.x) + 0.02 and p.x < 4.0:
            swim[kind] = swim.get(kind, 0) + 1
            if not kind.startswith(("Flakes", "Wheat", "Tea")) or rng.random() < 0.55:
                continue
        keep.append((kind, M))
        del size
    return keep, swim


# ------------------------------------------------------------------ below, and what floats
def stock():
    """Cartons put down by hand: in the back corner of the shop, on the racks and in the water of the cellar."""
    out = []
    for kind, x, y, z, a in (("Case_Crisps", 7.72, 2.38, 0.14, 91), ("Case_Crisps", 7.70, 2.37, 0.425, 88), ("Case_Loo", 7.28, 2.40, 0.15, 3), ("Case_Crisps", 7.30, 2.41, 0.445, -5), ("Case_Tins", 6.82, 2.42, 0.12, 1), ("Case_Tins", 6.84, 2.40, 0.362, 4),
                             ("Case_Loo", 6.86, 2.40, 0.635, -8)):
        out.append((kind, T(x, y, z) @ rotz(a)))
    for M, rows in ((RACKS[0], ((0.16, ("Case_Tins", "Case_Tins")), (0.66, ("Case_Crisps", "Case_Tins")), (1.16, ("Case_Loo", "Case_Crisps")), (1.62, ("Case_Crisps",)))),
                    (RACKS[1], ((0.16, ("Case_Tins",)), (0.66, ("Case_Tins", "Case_Loo")), (1.16, ("Case_Crisps", "Case_Crisps")), (1.62, ("Case_Loo", "Case_Crisps")))),
                    (RACKS[2], ((0.16, ("Case_Tins", "Case_Tins")), (0.66, ("Case_Tins",)), (1.16, ("Case_Crisps", "Case_Loo")), (1.62, ("Case_Crisps",))))):
        for q, (z, kinds) in enumerate(rows):
            for i, kind in enumerate(kinds):
                h = G.GOODS[kind][2][2]
                out.append((kind, M @ T((-0.30, 0.17, 0.0)[i] + 0.03 * n3((q, i, z), 3), -0.225 + 0.02 * n3((q, i, z), 5), z + h / 2 + 0.006) @ rotz(6 * n3((q, i, z), 7))))
    for kind, x, y, dz, a, r in (("Case_Wet", 4.62, -0.72, 0.105, 24, 0), ("Case_Wet", 5.72, -1.46, 0.100, -8, 0), ("Case_Tins", 5.30, -1.58, 0.120, 5, 0), ("Case_Wet", 5.30, -1.56, 0.345, 12, 0), ("Case_Tins", 6.22, 2.02, 0.120, -7, 0), ("Case_Crisps", 6.24, 2.02, 0.385, 2, 0),
                              ("Case_Wet", 4.10, 0.75, 0.100, 70, 0), ("Case_Tins", 7.66, 1.95, 0.120, 93, 0), ("Case_Loo", 7.66, 1.98, 0.395, 86, 0)):
        out.append((kind, T(x, y, ZC + dz) @ rotz(a) @ rotx(r)))
    # loose tins about the racks' feet
    rng = random.Random(14)
    for i in range(26):
        kind = rng.choice(("Beans", "Beans_Dent", "Soup", "Peaches", "Rice", "DogFood"))
        x, y = rng.uniform(3.85, 5.9), rng.choice((rng.uniform(1.30, 1.85), rng.uniform(-1.2, 0.3)))
        r = G.GOODS[kind][2][0] / 2
        out.append((kind, T(x, y, ZC + r) @ rotz(rng.uniform(0, 360)) @ rotx(90) if rng.random() < 0.7 else T(x, y, ZC + 0.056) @ rotz(rng.uniform(0, 360))))
    return out


def floats(swim):
    """Places on the two waters for what swims, clear of the furniture and of each other: (good, x, y, turn, where)."""
    rng = random.Random(6)
    solid = [(0.0, 0.62, -0.45, 2.6), (0.55, 5.5, 2.0, 2.6), (2.15, 4.65, -2.6, -1.10), (0.55, 1.10, 0.15, 1.05), (0.0, 1.0, -1.80, -1.45)]
    want = []
    for kind, n in sorted(swim.items()):
        want += [kind] * min(n, 5 if kind.startswith("Crisps") else 3)
    rng.shuffle(want)
    want = (["Loo4", "Crisps_Red", "Crisps_Blue", "Bread", "Crisps_Green", "Water", "Squash", "LooRoll", "LooRoll", "Milk"] + want)[:34]
    out, spots = [], []

    def free(x, y, r):
        if any(a - r < x < b + r and c - r < y < d + r for a, b, c, d in solid):
            return False
        q = ISLAND.inverted() @ Vector((x, y, 0.3))
        return not (abs(q.x) < 1.24 + r and abs(q.y) < 0.36 + r) and all(math.hypot(x - a, y - b) > r + c for a, b, c in spots)
    for kind in want:
        s = G.GOODS[kind][2]
        r = 0.5 * math.hypot(*sorted(s)[1:]) * 0.92
        for _ in range(400):
            x = 0.6 + 3.3 * rng.random() ** 1.5                               # most of it has drifted to the front
            y = rng.uniform(-2.4, 2.0)
            if free(x, y, r):
                spots.append((x, y, r))
                out.append((kind, x, y, rng.uniform(0, 360), "shop"))
                break
    solid = [(3.6, 6.1, 1.85, 2.4), (3.6, 4.15, -1.5, -0.25), (4.7, 6.0, -1.9, -1.25), (4.35, 4.95, -1.0, -0.4), (3.8, 4.4, 0.45, 1.05)]
    spots = []
    for kind in ("Crisps_Red", "Crisps_Green", "LooRoll", "Water", "Loo4", "Crisps_Blue", "Squash", "LooRoll", "Tea", "Milk", "Matches"):
        s = G.GOODS[kind][2]
        r = 0.5 * math.hypot(*sorted(s)[1:]) * 0.92
        for _ in range(400):
            x, y = 3.75 + 2.6 * rng.random() ** 1.3, rng.uniform(-1.7, 1.8)
            if all(not (a - r < x < b + r and c - r < y < d + r) for a, b, c, d in solid) and all(math.hypot(x - a, y - b) > r + c for a, b, c in spots):
                spots.append((x, y, r))
                out.append((kind, x, y, rng.uniform(0, 360), "cellar"))
                break
    return out


LIGHTS = [    # kind, place, colour, lumens, radius (m), flicker, what it aims at or its size (a tube: a bar of light that shines all round)
    dict(name="Tube", kind="tube", at=(2.60, -0.20, 2.400), along=(1.0, 0.0, 0.0), size=(0.014, 1.10), colour=(222, 236, 255), lumens=4300, radius=9.5, flicker=True, shadow=True),
    dict(name="Fridge", kind="rect", at=(5.60, -2.02, 1.05), to=(5.60, 0.0, 0.85), size=(0.62, 1.25), colour=(210, 230, 255), lumens=420, radius=5.0, flicker=False, shadow=True),
    dict(name="FridgeIn", kind="tube", at=(5.30, -2.06, 1.05), along=(0.0, 0.0, 1.0), size=(0.01, 1.1), colour=(210, 230, 255), lumens=130, radius=0.9, flicker=False, shadow=False),
    dict(name="CellarBulb", kind="point", at=(6.128, -0.40, -0.835), size=(0.03, 0.0), colour=(255, 205, 146), lumens=700, radius=7.0, flicker=False, shadow=True),
    dict(name="Fascia", kind="spot", at=(-0.865, 0.20, 2.985), to=(-0.62, 0.20, 0.0), cone=(38, 74), size=(0.03, 0.0), colour=(255, 202, 138), lumens=900, radius=9.0, flicker=False, shadow=True),
]


def rotator(M):
    """A turn in the shop's frame as Unreal's roll, pitch, yaw: the importer mirrors Y, and a turn mirrors with it."""
    q = M.to_3x3().normalized()
    f = Matrix.Diagonal((1.0, -1.0, 1.0))
    m = f @ q @ f
    x, y, z = m.col[0], m.col[1], m.col[2]
    pitch = math.degrees(math.atan2(x.z, math.hypot(x.x, x.y)))
    yaw = math.degrees(math.atan2(x.y, x.x))
    roll = math.degrees(math.atan2(-y.z, z.z)) if math.hypot(x.x, x.y) > 1e-5 else 0.0
    if math.hypot(x.x, x.y) <= 1e-5:
        yaw = math.degrees(math.atan2(-y.x, y.y))
    return [round(roll, 3), round(pitch, 3), round(yaw, 3)]


def entry(mesh, M, **k):
    p = M.translation
    r = rotator(M)
    return dict(mesh=mesh, x=round(p.x, 4), y=round(p.y, 4), z=round(p.z, 4), roll=r[0], pitch=r[1], yaw=r[2], scale=1.0, **k)


def places():
    """Places the mission asks for, in the shop's frame."""
    g = BOX @ Vector(H.BOX_TOP["glove"])
    p = BOX @ Vector(H.BOX_TOP["phone"])
    return {"door": [0.0, -1.25, 0.0], "door_outside": [-1.0, -1.25, 0.0], "door_inside": [0.9, -1.15, 0.0], "way": [[0.9, -1.10, 0], [2.2, -0.70, 0], [3.4, -0.66, 0], [4.8, -0.62, 0], [5.45, 0.0, 0], [5.45, 0.9, 0]], "till": [2.62, -1.50, 0.92], "keeper": [3.2, -2.02, 0.0],
            "freezer_front": [5.52, 0.90, 0.0], "freezer_was": [7.61, 0.905, 0.0], "freezer_free_y": [6.35, -0.62, 0.0], "hatch": [6.35, 0.90, 0.0], "stairs_top": [6.05, 0.90, -0.05], "stairs_foot": [7.42, 0.90, ZC], "seat": [7.22, -0.95, ZC + 0.662], "seat_faces": [6.4, 0.5, ZC + 0.6],
            "telephone": list(H.PHONE_AT), "lost_box": [round(v, 4) for v in BOX.translation], "glove": [round(v, 4) for v in g], "phone": [round(v, 4) for v in p], "glove_in_box": list(H.BOX_TOP["glove"]), "phone_in_box": list(H.BOX_TOP["phone"]),
            "frozen_out": [[5.05, 1.35, 0.0], [5.05, 0.95, 0.0], [5.0, 0.55, 0.0], [4.95, 1.75, 0.0]], "water": {"height_at_x0": B.WATER[0], "falls_per_metre": B.WATER[1], "ends_at_x": 4.3}, "water_cellar": {"height_at_x0": round(B.WATER_CELLAR[0], 4), "falls_per_metre": round(B.WATER_CELLAR[1], 4), "ends_at_x": 7.3}}
