# THE DROP - Low Bank's 20 mph repeater signs (the street's realism pass, signs): the small round sign strapped to a
# street lamp column in a British 20 mph zone, white with a red ring and a black 20, its back plain galvanised.
#   blender -b --factory-startup -P blender/td_city_sign20.py   ->  export/city/SM_City_Sign20.fbx
# A 300 mm disc 12 mm thick, two band clamps behind it. The face is +X and the origin is the lamp column's axis
# (SM_City_Lamp's column is 85 mm in radius), so it goes at a lamp's own spot. Materials M_City_SignWhite,
# M_City_SignRed, M_City_SignBlack, M_City_Galv. td_ue_city_signs20.py places them.
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city", "SM_City_Sign20.fbx")
SLOTS = ("M_City_SignWhite", "M_City_SignRed", "M_City_SignBlack", "M_City_Galv")
COL_R, R, T = 0.085, 0.15, 0.012
X0 = COL_R + 0.03          # the sign's back, clear of the column by the clamps


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def tag(geom, slot):
    for f in [g for g in geom if isinstance(g, bmesh.types.BMFace)] or {f for v in geom if isinstance(v, bmesh.types.BMVert) for f in v.link_faces}:
        f.material_index = SLOTS.index(slot)


def disc(bm, r, depth, x, slot, segs=24):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth)
    bmesh.ops.transform(bm, verts=res["verts"], matrix=Matrix.Translation((x, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = SLOTS.index(slot)


def face_layers(bm, x, segs=32):
    """The sign face as one-sided flat faces facing +X (winding set by hand, never recalculated: shells this thin
    come out inside-out): a red ring 36 mm wide just inside the edge, white inside it."""
    rin, rout = R - 0.04, R - 0.004
    ring_i = [bm.verts.new((x, rin * math.cos(2 * math.pi * i / segs), rin * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    ring_o = [bm.verts.new((x, rout * math.cos(2 * math.pi * i / segs), rout * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    c = bm.verts.new((x, 0.0, 0.0))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_i[i], ring_o[i], ring_o[j], ring_i[j])).material_index = SLOTS.index("M_City_SignRed")
        bm.faces.new((c, ring_i[i], ring_i[j])).material_index = SLOTS.index("M_City_SignWhite")


def build():
    bm = bmesh.new()
    disc(bm, R, T, X0 + T / 2, "M_City_Galv")                                 # the plate (back and edge galvanised)
    for z in (-0.07, 0.07):                                                   # the band clamps round the column
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, verts=r["verts"], matrix=Matrix.Translation(((COL_R + X0) / 2 - 0.01, 0.0, z)) @ Matrix.Diagonal((X0 - COL_R + 0.03, 0.05, 0.025, 1.0)))
        for f in {f for v in r["verts"] for f in v.link_faces}:
            f.material_index = SLOTS.index("M_City_Galv")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)                         # closed, thick shells only
    face_layers(bm, X0 + T + 0.003)    # 3 mm proud: finer gaps vanish on import
    cu = bpy.data.curves.new("txt", type="FONT")                              # the black 20
    cu.body = "20"
    cu.size = 0.15
    cu.extrude = 0.0015
    cu.resolution_u = 4
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    # letters stand up in the YZ plane and read from +X (Blender's own normals kept)
    me.transform(Matrix.Translation((X0 + T + 0.0075, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    n0 = len(bm.faces)
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = SLOTS.index("M_City_SignBlack")
    bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new("SM_City_Sign20")
    bm.to_mesh(out)
    bm.free()
    for s in SLOTS:
        out.materials.append(mat(s))
    o = bpy.data.objects.new(out.name, out)
    bpy.context.scene.collection.objects.link(o)
    uv = out.uv_layers.new(name="UV0")
    for poly in out.polygons:
        for li in poly.loop_indices:
            co = out.vertices[out.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z)
    return o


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
