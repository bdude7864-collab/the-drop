# THE DROP - Layer 2: the miner's tin box Michael Doyle's diary was kept in (paper P05, on the looters' cool box).
#   blender -b --factory-startup -P blender/td_l2_tinbox.py   ->  export/L2/SM_L2_TinBox.fbx
# A tinplate box of the 1890s, 19 x 12 x 5 cm with rounded corners and a rolled rim, its slip-over lid hinged at the
# back and standing open past upright, as the looter left it. Dented a little (seeded). One material, M_L2_Tin (the
# L2 rebuild makes it: tinplate gone dark, rust coming through). Origin at the middle of its base; the lid opens to -Y.
# Prints @@JSON@@ with its size.
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "L2", "SM_L2_TinBox.fbx")
LX, LY, H = 0.19, 0.12, 0.05        # the box
R = 0.012                           # corner radius
T = 0.0015                          # tinplate (drawn thicker than real, so it reads)
FLOOR = 0.004
LID_H, LID_GAP = 0.013, 0.0025      # the lid's skirt, and how far it stands off the box
OPEN = math.radians(112.0)          # past upright, leaning back
SEED = 1893


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def ring(lx, ly, r, z, segs=5):
    """A rounded rectangle, counter-clockwise from above."""
    pts = []
    for cx, cy, a0 in ((lx / 2 - r, ly / 2 - r, 0.0), (-lx / 2 + r, ly / 2 - r, 90.0),
                       (-lx / 2 + r, -ly / 2 + r, 180.0), (lx / 2 - r, -ly / 2 + r, 270.0)):
        for i in range(segs + 1):
            a = math.radians(a0 + 90.0 * i / segs)
            pts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    return pts


def skin(bm, a, b):
    """Quads between two rings of the same count."""
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))


def body(bm):
    base = [bm.verts.new(p) for p in ring(LX, LY, R, 0.0)]
    top = [bm.verts.new(p) for p in ring(LX, LY, R, H)]
    rim = [bm.verts.new(p) for p in ring(LX + 0.004, LY + 0.004, R + 0.002, H - 0.0025)]   # the rolled rim's bead
    inner_top = [bm.verts.new(p) for p in ring(LX - 2 * T, LY - 2 * T, R - T, H)]
    inner_floor = [bm.verts.new(p) for p in ring(LX - 2 * T, LY - 2 * T, R - T, FLOOR)]
    bm.faces.new(list(reversed(base)))
    skin(bm, base, rim)
    skin(bm, rim, top)
    skin(bm, top, inner_top)
    skin(bm, inner_top, inner_floor)
    bm.faces.new(inner_floor)


def lid(bm):
    lx, ly, r = LX + 2 * LID_GAP, LY + 2 * LID_GAP, R + LID_GAP
    low = [bm.verts.new(p) for p in ring(lx, ly, r, 0.0)]
    high = [bm.verts.new(p) for p in ring(lx, ly, r, LID_H)]
    crown = [bm.verts.new(p) for p in ring(lx * 0.9, ly * 0.86, r, LID_H + 0.0025)]   # pressed a little domed
    mid = bm.verts.new((0.0, 0.0, LID_H + 0.0035))
    in_low = [bm.verts.new(p) for p in ring(lx - 2 * T, ly - 2 * T, r - T, 0.0)]
    in_high = [bm.verts.new(p) for p in ring(lx - 2 * T, ly - 2 * T, r - T, LID_H - T)]
    skin(bm, low, high)
    skin(bm, high, crown)
    n = len(crown)
    for i in range(n):
        bm.faces.new((crown[i], crown[(i + 1) % n], mid))
    skin(bm, in_low, low)
    skin(bm, in_high, in_low)
    bm.faces.new(list(reversed(in_high)))
    vs = low + high + crown + [mid] + in_low + in_high
    # closed, the lid's top sits just over the box; it swings open about its back top edge, up and over to -Y
    hinge_local = Vector((0.0, -ly / 2, LID_H))
    hinge_world = Vector((0.0, -ly / 2, H + 0.002))
    m = Matrix.Translation(hinge_world) @ Matrix.Rotation(OPEN, 4, "X") @ Matrix.Translation(-hinge_local)
    for v in vs:
        v.co = m @ v.co
    return vs


def dents(bm, rng):
    """A few soft dents: old tin takes knocks on its corners and flats."""
    for _ in range(5):
        c = Vector((rng.uniform(-LX / 2, LX / 2), rng.uniform(-LY / 2, LY / 2), rng.uniform(0.0, H)))
        depth, rad = rng.uniform(0.0015, 0.003), rng.uniform(0.015, 0.03)
        for v in bm.verts:
            d = (v.co - c).length
            if d < rad:
                n = Vector((v.co.x, v.co.y, 0.0))
                if n.length > 1e-6:
                    v.co -= n.normalized() * depth * (1.0 - d / rad) ** 2


def build():
    rng = random.Random(SEED)
    bm = bmesh.new()
    body(bm)
    dents(bm, rng)
    lid(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_L2_TinBox")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat("M_L2_Tin"))
    ob = bpy.data.objects.new("SM_L2_TinBox", me)
    bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UV0")   # planar from above (the material is world-noise driven)
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x / LX + 0.5, co.y / LY + 0.5)
    return ob


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ob = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    print("@@JSON@@" + json.dumps({"dims": [round(d, 3) for d in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
                                   "mats": [m.name for m in ob.data.materials]}))


if __name__ == "__main__":
    main()
