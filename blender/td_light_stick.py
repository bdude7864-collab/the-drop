# ==========================================================================
#  THE DROP  -  a chemical light stick (mission 1.5, Blender 5.3)
#    SM_Light_Stick   15 cm of clear tube with the glowing liquid in it, the welded shoulder and the flat hook it hangs by
#  Slots: M_Fire_LensStick (the liquid behind the plastic), M_Fire_LensStickEnd (shoulder, foot and hook: plastic that only passes light on).
#      blender -b --factory-startup -P blender/td_light_stick.py
# ==========================================================================
import json
import math
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "export", "fire", "SM_Light_Stick.fbx")
N = 20
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")


def lathe(profile, slot):
    """profile: (z, radius) in mm from the foot up; radius 0 closes it."""
    rings = []
    for z, r in profile:
        if r <= 0.0:
            rings.append([bm.verts.new((0.0, 0.0, z / 1000.0))])
        else:
            rings.append([bm.verts.new((r / 1000.0 * math.cos(2 * math.pi * i / N), r / 1000.0 * math.sin(2 * math.pi * i / N), z / 1000.0)) for i in range(N)])
    for a, b in zip(rings, rings[1:]):
        for i in range(N):
            j = (i + 1) % N
            if len(a) == 1:
                f = bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                f = bm.faces.new((a[i], a[j], b[0]))
            else:
                f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = slot
            f.smooth = True


# the foot is a moulded dome, the tube bulges a little where it was filled, the cap is welded on with a bead
lathe([(-75.0, 0.0), (-74.6, 3.4), (-73.4, 5.8), (-71.2, 7.0), (-68.0, 7.35)], 1)
lathe([(-68.0, 7.35), (-60.0, 7.5), (-30.0, 7.62), (10.0, 7.6), (38.0, 7.5), (47.0, 7.45)], 0)
lathe([(47.0, 7.45), (47.6, 8.25), (49.4, 8.5), (51.2, 8.2), (52.0, 7.4), (55.0, 6.2), (57.5, 4.6), (59.5, 3.3), (61.5, 2.9)], 1)
# the hook: a flat ring
R, r, flat, K = 6.0, 2.3, 0.62, 10
ring = []
for i in range(N):
    a = 2 * math.pi * i / N
    ring.append([bm.verts.new((((R + r * math.cos(b)) * math.cos(a)) / 1000.0, flat * r * math.sin(b) / 1000.0, (67.6 + (R + r * math.cos(b)) * math.sin(a)) / 1000.0)) for b in (2 * math.pi * k / K for k in range(K))])
for i in range(N):
    for k in range(K):
        f = bm.faces.new((ring[i][k], ring[(i + 1) % N][k], ring[(i + 1) % N][(k + 1) % K], ring[i][(k + 1) % K]))
        f.material_index, f.smooth = 1, True
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    for l in f.loops:
        p = l.vert.co
        l[uv].uv = (0.5 + math.atan2(p.y, p.x) / (2 * math.pi), 0.5 + p.z / 0.16)
me = bpy.data.meshes.new("SM_Light_Stick")
bm.to_mesh(me)
bm.free()
for m in ("M_Fire_LensStick", "M_Fire_LensStickEnd"):
    me.materials.append(bpy.data.materials.new(m))
ob = bpy.data.objects.new("SM_Light_Stick", me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, bake_anim=False)
me.calc_loop_triangles()
print("@@JSON@@" + json.dumps({"tris": len(me.loop_triangles), "size_mm": [round(d * 1000, 1) for d in ob.dimensions], "kb": os.path.getsize(OUT) // 1024}))
