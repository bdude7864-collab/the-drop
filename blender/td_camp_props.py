# ==========================================================================
#  THE DROP  -  camp props (Blender 5.3)
#  What a camp is made of (Camp/TDCamp, Inventory/TDWorkbenchActor), in place of
#  the coloured boxes:
#    SM_TD_Camp_KitBag     a packed rope bag, faded orange, strapped, a coil of
#                          rope and a karabiner on top (60 x 40 x 45 cm, on the ground)
#    SM_TD_Camp_Lantern    a small red hurricane lantern: the light a camp is found by
#    SM_TD_Camp_Workbench  a timber trestle bench with a vice, a tool roll, a hammer
#                          and an ammunition tin on the shelf (1.2 x 0.6 m, 0.9 m high;
#                          origin at the middle of that box, like the block it replaces)
#    SM_TD_Camp_Stove     a gas stove with a pot on it and a mug of tea beside: where he gets warm
#  Bevelled blocks, tubes and rings in flat, worn colours: no textures yet.
#
#      blender -b --factory-startup -P blender/td_camp_props.py -- [--preview review/td_camp_props.png] [--save]
#
#  Writes export/Camp/*.fbx (unreal/Python/td_ue_camp_props.py imports them) and prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(BASE, "export", "Camp")

# name, colour, roughness, metallic
MATERIALS = [
    ("M_TD_Camp_Canvas", (0.320, 0.120, 0.020), 0.85, 0.0),    # the rope bag: orange PVC canvas, faded
    ("M_TD_Camp_Webbing", (0.030, 0.030, 0.035), 0.70, 0.0),   # straps, the bag's base, the tool roll
    ("M_TD_Camp_Rope", (0.420, 0.450, 0.480), 0.80, 0.0),      # 10.5 mm semi-static, grey with use
    ("M_TD_Camp_Steel", (0.300, 0.300, 0.310), 0.38, 1.0),     # karabiner, wire, tools
    ("M_TD_Camp_Iron", (0.035, 0.035, 0.040), 0.60, 1.0),      # the vice, the hammer's head
    ("M_TD_Camp_Wood", (0.090, 0.060, 0.035), 0.75, 0.0),      # old stained timber
    ("M_TD_Camp_WoodDark", (0.050, 0.034, 0.022), 0.80, 0.0),
    ("M_TD_Camp_Paint", (0.200, 0.030, 0.022), 0.50, 0.5),     # the lantern's red enamel
    ("M_TD_Camp_Glass", (1.000, 0.080, 0.030), 0.15, 0.0),     # its red globe (glows in the game)
    ("M_TD_Camp_Olive", (0.070, 0.080, 0.045), 0.55, 0.5),     # the ammunition tin
    ("M_TD_Camp_Gas", (0.030, 0.085, 0.140), 0.42, 0.4),       # the stove's canister, blue paint
    ("M_TD_Camp_Alu", (0.560, 0.565, 0.570), 0.40, 1.0),       # its pot
    ("M_TD_Camp_Soot", (0.022, 0.019, 0.017), 0.88, 0.0),      # the pot's bottom
    ("M_TD_Camp_Enamel", (0.640, 0.630, 0.570), 0.26, 0.0),    # the mug
    ("M_TD_Camp_Tea", (0.085, 0.028, 0.010), 0.06, 0.0),
    ("M_TD_Camp_Flame", (0.050, 0.200, 1.000), 0.50, 0.0),     # glows in the game
]
CANVAS, WEB, ROPE, STEEL, IRON, WOOD, WOODDARK, PAINT, GLASS, OLIVE, GAS, ALU, SOOT, ENAMEL, TEA, FLAME = range(len(MATERIALS))


def material(name, color, rough, metal):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)
    m.roughness = rough
    m.metallic = metal
    return m


def paint(verts, mat, smooth=None):
    """Material (and shading) for the faces on these vertices: a piece's own, as the operator that made it returned
    them. (Counting faces from where the piece started doesn't work: bmesh reuses the slots a bevel frees.)"""
    faces = {f for v in verts if v.is_valid for f in v.link_faces}
    for f in faces:
        f.material_index = mat
        if smooth is not None:
            f.smooth = smooth
    return faces


def box(bm, x, y, z, mat, bevel=0.003, segments=2, taper=None):
    """A block from x[0]..x[1], y[0]..y[1], z[0]..z[1] with bevelled edges. taper = (z above which it narrows, scale)."""
    lo, hi = Vector((x[0], y[0], z[0])), Vector((x[1], y[1], z[1]))
    m = Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal((hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 1.0))
    verts = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        verts = bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type='OFFSET', segments=segments, profile=0.5,
                                affect='EDGES', clamp_overlap=True)["verts"]      # every corner is new
    faces = paint(verts, mat, smooth=bevel > 0.02)
    if taper is not None:
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        for v in {v for f in faces for v in f.verts}:
            if v.co.z > taper[0]:
                k = 1.0 - (1.0 - taper[1]) * (v.co.z - taper[0]) / max(1e-6, hi.z - taper[0])
                v.co.x, v.co.y = cx + (v.co.x - cx) * k, cy + (v.co.y - cy) * k


def tube(bm, a, b, radius, mat, segments=12, radius2=None):
    """A rod from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = Matrix.Translation((a + b) / 2) @ rot
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius,
                                  radius2=radius if radius2 is None else radius2, depth=d.length, matrix=m)["verts"]
    for f in paint(verts, mat):
        f.smooth = len(f.verts) == 4


def ball(bm, center, radii, mat, segs=14, rings=8):
    m = Matrix.Translation(center) @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    paint(bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)["verts"], mat, smooth=True)


def ring(bm, center, normal, major, minor, mat, segs=24, sides=8, arc=2 * math.pi, start=0.0):
    """A torus (or an arc of one) round `normal`: rope coils, a karabiner, a lantern's bail."""
    rot = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix()
    closed = abs(arc - 2 * math.pi) < 1e-6
    n = segs if closed else segs + 1
    loops = []
    for i in range(n):
        t = start + arc * i / segs
        c = Vector((math.cos(t), math.sin(t), 0.0))
        loop = []
        for j in range(sides):
            p = 2 * math.pi * j / sides
            loop.append(bm.verts.new(Vector(center) + rot @ (c * (major + minor * math.cos(p)) + Vector((0, 0, minor * math.sin(p))))))
        loops.append(loop)
    for i in range(segs if closed else segs):
        a, b = loops[i], loops[(i + 1) % n]
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    if not closed:
        bm.faces.new(loops[0])
        bm.faces.new(list(reversed(loops[-1])))
    paint([v for loop in loops for v in loop], mat, smooth=True)


def finish(name, bm, shift=(0.0, 0.0, 0.0)):
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(shift))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mat_name, *_ in MATERIALS:
        me.materials.append(bpy.data.materials[mat_name])
    me.uv_layers.new(name="UVMap")
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def kit_bag():
    bm = bmesh.new()
    box(bm, (-0.290, 0.290), (-0.190, 0.190), (0.02, 0.41), CANVAS, bevel=0.075, segments=4, taper=(0.24, 0.90))
    box(bm, (-0.296, 0.296), (-0.196, 0.196), (0.0, 0.075), WEB, bevel=0.030, segments=3)          # the wet end: a tough base
    box(bm, (-0.235, 0.235), (-0.150, 0.150), (0.385, 0.440), CANVAS, bevel=0.026, segments=3)      # the lid, buckled down
    for sx in (-0.150, 0.150):                                                                      # two straps right round
        box(bm, (sx - 0.022, sx + 0.022), (-0.199, -0.193), (0.05, 0.40), WEB, bevel=0.001, segments=1)
        box(bm, (sx - 0.022, sx + 0.022), (0.193, 0.199), (0.05, 0.40), WEB, bevel=0.001, segments=1)
        box(bm, (sx - 0.022, sx + 0.022), (-0.160, 0.160), (0.438, 0.444), WEB, bevel=0.001, segments=1)
        box(bm, (sx - 0.030, sx + 0.030), (-0.207, -0.197), (0.300, 0.345), STEEL, bevel=0.003, segments=1)   # buckles
    ring(bm, (0.0, 0.0, 0.444), (0, -1, 0), 0.075, 0.011, WEB, segs=12, sides=6, arc=math.pi, start=0.0)   # the haul loop
    for i, (dx, dy) in enumerate(((0.0, 0.0), (0.006, -0.004), (-0.004, 0.005), (0.003, 0.002))):       # a coil of rope on top
        ring(bm, (0.07 + dx, 0.015 + dy, 0.452 + i * 0.019), (0.02 * (i % 2), 0.03, 1.0), 0.105 - 0.004 * i, 0.0095, ROPE)
    tube(bm, (0.16, -0.07, 0.452), (0.25, -0.16, 0.446), 0.0095, ROPE)                                # its tail
    ring(bm, (-0.150, -0.205, 0.250), (1, 0, 0), 0.034, 0.0055, STEEL, segs=16, sides=6)               # a karabiner on a strap
    return finish("SM_TD_Camp_KitBag", bm)


def lantern():
    bm = bmesh.new()
    tube(bm, (0, 0, 0.0), (0, 0, 0.034), 0.056, PAINT, segments=20, radius2=0.050)
    ball(bm, (0, 0, 0.046), (0.058, 0.058, 0.026), PAINT, segs=20, rings=8)                 # the fount
    tube(bm, (0, 0, 0.066), (0, 0, 0.084), 0.026, STEEL, segments=14)                       # the burner
    ball(bm, (0, 0, 0.138), (0.043, 0.043, 0.060), GLASS, segs=18, rings=10)                # the globe
    for i in range(4):                                                                      # the cage
        a = math.pi / 4 + i * math.pi / 2
        tube(bm, (0.051 * math.cos(a), 0.051 * math.sin(a), 0.070), (0.051 * math.cos(a), 0.051 * math.sin(a), 0.200), 0.0022, STEEL, segments=6)
    ring(bm, (0, 0, 0.105), (0, 0, 1), 0.051, 0.0022, STEEL, segs=20, sides=5)
    ring(bm, (0, 0, 0.170), (0, 0, 1), 0.051, 0.0022, STEEL, segs=20, sides=5)
    tube(bm, (0, 0, 0.196), (0, 0, 0.222), 0.036, PAINT, segments=18, radius2=0.026)        # the chimney
    ball(bm, (0, 0, 0.228), (0.034, 0.034, 0.012), PAINT, segs=18, rings=6)                 # its cap
    ring(bm, (0, 0, 0.196), (0, -1, 0), 0.062, 0.0025, STEEL, segs=16, sides=5, arc=math.pi)   # the bail, up
    return finish("SM_TD_Camp_Lantern", bm)


def workbench():
    bm = bmesh.new()
    for y0, y1 in ((-0.300, -0.104), (-0.098, 0.098), (0.104, 0.300)):                      # three boards for a top
        box(bm, (-0.600, 0.600), (y0, y1), (0.860, 0.900), WOOD, bevel=0.004)
    for y in (-0.262, 0.262):                                                               # aprons, long stretchers
        box(bm, (-0.550, 0.550), (y - 0.012, y + 0.012), (0.765, 0.860), WOODDARK, bevel=0.003)
        box(bm, (-0.520, 0.520), (y - 0.018, y + 0.018), (0.180, 0.225), WOODDARK, bevel=0.003)
    for x in (-0.520, 0.520):
        box(bm, (x - 0.012, x + 0.012), (-0.262, 0.262), (0.765, 0.860), WOODDARK, bevel=0.003)
        box(bm, (x - 0.018, x + 0.018), (-0.262, 0.262), (0.180, 0.225), WOODDARK, bevel=0.003)
        for y in (-0.245, 0.245):                                                           # legs
            box(bm, (x - 0.032, x + 0.032), (y - 0.032, y + 0.032), (0.0, 0.860), WOOD, bevel=0.005)
    box(bm, (-0.500, 0.500), (-0.230, 0.230), (0.225, 0.243), WOODDARK, bevel=0.003)          # the shelf
    # on the shelf: an ammunition tin and what's left of a rope
    box(bm, (-0.400, -0.130), (-0.085, 0.045), (0.243, 0.415), OLIVE, bevel=0.006)
    box(bm, (-0.300, -0.230), (-0.030, -0.010), (0.415, 0.440), STEEL, bevel=0.003, segments=1)   # its handle
    for i in range(3):
        ring(bm, (0.240, 0.020, 0.254 + i * 0.019), (0.0, 0.02 * (i % 2), 1.0), 0.115 - 0.005 * i, 0.0095, ROPE)
    # the vice, on the front right corner
    box(bm, (0.360, 0.545), (-0.275, -0.130), (0.900, 0.928), IRON, bevel=0.006)
    box(bm, (0.385, 0.520), (-0.205, -0.170), (0.928, 1.005), IRON, bevel=0.006)             # the fixed jaw
    box(bm, (0.385, 0.520), (-0.300, -0.268), (0.928, 1.005), IRON, bevel=0.006)             # the moving jaw
    tube(bm, (0.4525, -0.372, 0.958), (0.4525, -0.170, 0.958), 0.0095, STEEL, segments=10)   # the screw
    tube(bm, (0.385, -0.366, 0.958), (0.520, -0.366, 0.958), 0.0055, STEEL, segments=8)      # the tommy bar
    # a tool roll laid open, and the tools in it
    box(bm, (-0.480, -0.110), (-0.060, 0.215), (0.900, 0.906), WEB, bevel=0.002, segments=1)
    for i, (length, width) in enumerate(((0.200, 0.014), (0.180, 0.012), (0.160, 0.011), (0.210, 0.008), (0.150, 0.016))):
        x = -0.445 + i * 0.066
        box(bm, (x - width / 2, x + width / 2), (-0.030, -0.030 + length), (0.906, 0.912), STEEL, bevel=0.002, segments=1)
        box(bm, (x - width, x + width), (-0.036 + length, -0.012 + length), (0.906, 0.913), STEEL, bevel=0.002, segments=1)
    # a hammer, left where it was last put down
    tube(bm, (-0.020, -0.200, 0.916), (0.250, -0.130, 0.916), 0.013, WOOD, segments=10)
    box(bm, (0.235, 0.275), (-0.185, -0.085), (0.902, 0.936), IRON, bevel=0.006)
    return finish("SM_TD_Camp_Workbench", bm, shift=(0.0, 0.0, -0.45))


def lathe(bm, profile, mat, at=(0.0, 0.0), segs=40):
    """A round thing: (radius, height) from the bottom outwards to the top."""
    loops = []
    for r, z in profile:
        if r <= 0.0:
            loops.append([bm.verts.new((at[0], at[1], z))])
        else:
            loops.append([bm.verts.new((at[0] + r * math.cos(2 * math.pi * i / segs), at[1] + r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for a, b in zip(loops, loops[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    paint([v for loop in loops for v in loop], mat, smooth=True)
    return [v for loop in loops for v in loop]


def stove():
    """A gas stove screwed onto its canister, a dented pot with its lid on it, and an enamel mug of tea on the ground beside."""
    bm = bmesh.new()
    lathe(bm, [(0, 0.004), (0.044, 0.004), (0.0455, 0.0), (0.0475, 0.0), (0.0515, 0.004), (0.0545, 0.012), (0.055, 0.020), (0.055, 0.062),
               (0.054, 0.070), (0.050, 0.078), (0.043, 0.0845), (0.033, 0.0885), (0.0235, 0.090)], GAS)
    lathe(bm, [(0.0235, 0.090), (0.0235, 0.0925), (0.020, 0.0945), (0.013, 0.095), (0.013, 0.101), (0, 0.101)], STEEL, segs=28)
    lathe(bm, [(0, 0.099), (0.0115, 0.099), (0.0125, 0.101), (0.0125, 0.113), (0.010, 0.116), (0.0065, 0.118), (0.0065, 0.136), (0.009, 0.139),
               (0.015, 0.146), (0.024, 0.150), (0.0255, 0.152), (0.0255, 0.158), (0.0235, 0.1595), (0, 0.1595)], STEEL, segs=28)
    for i in range(20):                                                                     # where the gas comes out
        a = 2 * math.pi * i / 20
        tube(bm, (0.0250 * math.cos(a), 0.0250 * math.sin(a), 0.1552), (0.0259 * math.cos(a), 0.0259 * math.sin(a), 0.1552), 0.0011, IRON, segments=6)
        tube(bm, (0.0262 * math.cos(a), 0.0262 * math.sin(a), 0.1556), (0.0400 * math.cos(a), 0.0400 * math.sin(a), 0.1735), 0.0030, FLAME, segments=8, radius2=0.0003)
    tube(bm, (0.0120, 0, 0.107), (0.041, 0, 0.107), 0.0028, STEEL, segments=10)             # the tap and its wire
    ring(bm, (0.058, 0, 0.107), (0, 0, 1), 0.017, 0.0013, STEEL, segs=24, sides=6)
    for i in range(3):                                                                      # what the pot stands on
        a = math.pi / 2 + i * 2 * math.pi / 3
        way = [(0.012, 0.141), (0.040, 0.150), (0.062, 0.166), (0.066, 0.1768), (0.028, 0.1768)]
        pts = [(r * math.cos(a), r * math.sin(a), z) for r, z in way]
        for p, q in zip(pts, pts[1:]):
            tube(bm, p, q, 0.0017, STEEL, segments=8)
        for p in pts[1:4]:
            ball(bm, p, (0.0018, 0.0018, 0.0018), STEEL, segs=8, rings=5)
    pot = lathe(bm, [(0, 0.1790), (0.060, 0.1785), (0.0675, 0.1805), (0.0715, 0.1860), (0.0725, 0.1930), (0.0726, 0.2000)], SOOT, segs=56)
    pot += lathe(bm, [(0.0726, 0.2000), (0.0728, 0.2200), (0.0729, 0.2400), (0.0730, 0.2560), (0.0745, 0.2575), (0.0750, 0.2590), (0.0740, 0.2605),
                      (0.0715, 0.2608), (0.0690, 0.2625), (0.0500, 0.2660), (0.0250, 0.2680), (0, 0.2685)], ALU, segs=56)
    for v in pot:                                                                           # it has been in a rope bag for years
        n = noise.noise(Vector((v.co.x * 28.0, v.co.y * 28.0, v.co.z * 34.0)))
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.001:
            k = 1.0 + 0.0011 * (n - 0.8 * max(0.0, n - 0.35) * 6.0) / r
            v.co.x, v.co.y = v.co.x * k, v.co.y * k
    ball(bm, (0, 0, 0.2745), (0.0095, 0.0095, 0.0065), WEB, segs=16, rings=8)
    c, s = math.cos(-2.2), math.sin(-2.2)
    turn = lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])
    for side in (-1, 1):                                                                    # its folding handles
        tube(bm, turn((0.072, side * 0.017, 0.236)), turn((0.150, side * 0.010, 0.244)), 0.0020, STEEL, segments=8)
        tube(bm, turn((0.098, side * 0.0147, 0.2387)), turn((0.150, side * 0.010, 0.244)), 0.0042, WEB, segments=10)
    x, y = -0.118, 0.066
    lathe(bm, [(0, 0.0), (0.036, 0.0), (0.039, 0.002), (0.0405, 0.006), (0.0405, 0.072), (0.0425, 0.074), (0.0425, 0.0755), (0.0408, 0.0762), (0.0392, 0.0745),
               (0.0390, 0.012), (0.036, 0.008), (0, 0.008)], ENAMEL, at=(x, y), segs=40)
    ring(bm, (x, y, 0.0752), (0, 0, 1), 0.0413, 0.0014, GAS, segs=40, sides=8)
    lathe(bm, [(0, 0.0560), (0.0388, 0.0560), (0.0391, 0.0566)], TEA, at=(x, y), segs=40)
    ring(bm, (x - 0.0395, y, 0.040), (0, 1, 0), 0.0205, 0.0036, ENAMEL, segs=16, sides=8, arc=1.24 * math.pi, start=0.38 * math.pi)
    return finish("SM_TD_Camp_Stove", bm)


def export(ob):
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
                             apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=False,
                             bake_anim=False)
    return path


def preview(path, obs):
    """The three laid out as a camp would be, from where you'd walk up to it."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 1100, 700
    keep = [(o, o.location.copy()) for o in obs]
    obs[0].location = (0.0, 0.0, 0.0)
    obs[1].location = (-0.55, -0.25, 0.0)
    obs[2].location = (-0.40, 1.70, 0.45)
    obs[3].location = (0.40, -0.30, 0.0)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    out = []
    for tag, loc, target in (("camp", Vector((2.3, -2.6, 1.5)), Vector((-0.25, 0.7, 0.45))),
                             ("bench", Vector((0.9, -0.2, 1.45)), Vector((-0.35, 1.70, 0.80)))):
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.splitext(path)[0] + "_" + tag + ".png"
        bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    bpy.data.objects.remove(cam)
    for o, loc in keep:
        o.location = loc
    return out


def main(argv):
    if bpy.app.background:                   # the start-up cube, lamp and camera: not ours, and in the way
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for spec in MATERIALS:
        material(*spec)
    obs = [kit_bag(), lantern(), workbench(), stove()]
    out = {"props": {}}
    for ob in obs:
        me = ob.data
        out["props"][ob.name] = {"fbx": export(ob), "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                                 "size_cm": [round(v * 100, 1) for v in ob.dimensions],
                                 "materials": sorted({me.materials[p.material_index].name for p in me.polygons})}
    if "--preview" in argv:
        path = argv[argv.index("--preview") + 1]
        out["preview"] = preview(path if os.path.isabs(path) else os.path.join(BASE, path), obs)
    if "--save" in argv:
        obs[1].location = (-0.55, -0.25, 0.0)
        obs[2].location = (-0.40, 1.70, 0.45)
        obs[3].location = (0.40, -0.30, 0.0)
        blend = os.path.join(HERE, "TD_Props_Camp_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        out["blend"] = blend
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
