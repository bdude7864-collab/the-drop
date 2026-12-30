# THE DROP - Low Bank's TV aerials (the street's realism pass, roof clutter): the Yagi aerial on a short mast lashed to a
# chimney stack that most British terraced houses still carry.
#   blender -b --factory-startup -P blender/td_city_aerial.py   ->  export/city/SM_City_Aerial.fbx
# A 32 mm galvanised mast 2.4 m tall with two lashing brackets near its foot, and at the top a 1.3 m boom: a reflector at
# the back, a black dipole box, and ten directors getting shorter toward the front. The boom points along +X (at the
# transmitter); the origin is the mast's foot. Materials: M_City_Galv (the city's galvanised steel) and
# M_City_SignalBody (black plastic). td_ue_city_aerials.py puts them on the terraces' chimney stacks.
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city", "SM_City_Aerial.fbx")
SLOTS = ("M_City_Galv", "M_City_SignalBody")
MAST_H, MAST_R, BOOM_Z = 2.4, 0.016, 2.28


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def box(bm, c, size, slot, rot=None):
    r = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(c) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, verts=r["verts"], matrix=m)
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = SLOTS.index(slot)


def build():
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=MAST_R, radius2=MAST_R, depth=MAST_H)
    bmesh.ops.transform(bm, verts=res["verts"], matrix=Matrix.Translation((0.0, 0.0, MAST_H / 2)))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = 0
    for z in (0.25, 0.75):                                              # the lashing brackets against the stack
        box(bm, (0.0, -0.035, z), (0.09, 0.05, 0.05), "M_City_Galv")
    box(bm, (0.0, 0.0, BOOM_Z), (0.05, 0.05, 0.08), "M_City_Galv")      # the mast clamp
    box(bm, (0.35, 0.0, BOOM_Z), (1.3, 0.018, 0.018), "M_City_Galv")    # the boom, -0.3 to 1.0 m
    for dz in (-0.15, -0.05, 0.05, 0.15):                               # the reflector: four rods on an upright
        box(bm, (-0.29, 0.0, BOOM_Z + dz), (0.008, 0.5, 0.008), "M_City_Galv")
    box(bm, (-0.29, 0.0, BOOM_Z), (0.012, 0.012, 0.34), "M_City_Galv")
    box(bm, (-0.08, 0.0, BOOM_Z - 0.03), (0.09, 0.06, 0.05), "M_City_SignalBody")   # the dipole box
    box(bm, (-0.08, 0.0, BOOM_Z), (0.012, 0.26, 0.012), "M_City_Galv")              # and its dipole
    for k in range(10):                                                 # directors, 22 cm down to 17 cm
        box(bm, (0.04 + k * 0.105, 0.0, BOOM_Z), (0.008, 0.22 - k * 0.0055, 0.008), "M_City_Galv")
    me = bpy.data.meshes.new("SM_City_Aerial")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for s in SLOTS:
        me.materials.append(mat(s))
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UV0")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x + co.y, co.z)
    return ob


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ob = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    print("@@JSON@@" + json.dumps({"dims": [round(d, 3) for d in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons)}))


if __name__ == "__main__":
    main()
