# THE DROP - Low Bank's street name plates (the street's realism pass): the white cast-aluminium plate fixed to the
# corner buildings at every British junction, black capitals in a black border, the district below in red.
#   blender -b --factory-startup -P blender/td_city_streetname.py   ->  export/city/SM_City_StreetName_Halloran.fbx
# 1.10 x 0.27 m, 2 cm thick, four screw heads; "HALLORAN ROAD", and "LOW BANK" in small red letters. The face is -Y,
# the origin at the middle of its back, for the wall. Materials M_City_SignWhite, M_City_SignBlack, M_City_SignRed
# (td_ue_city_busstops.py makes them).
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city")
SLOTS = ("M_City_SignWhite", "M_City_SignBlack", "M_City_SignRed")
W, H, T = 1.10, 0.27, 0.02
PLATES = {"SM_City_StreetName_Halloran": ("HALLORAN ROAD", "LOW BANK")}


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def box(bm, x0, x1, y0, y1, z0, z1, slot):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = SLOTS.index(slot)


def text(bm, body, size, z, slot, y, res):
    """Letters standing up on the face at height z, reading from -Y."""
    cu = bpy.data.curves.new("txt", type="FONT")
    cu.body = body
    cu.size = size
    cu.extrude = 0.0012
    cu.resolution_u = res   # enough that the O's read round at arm's length
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = 1.06
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    me.transform(Matrix.Translation((0.0, y, z)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    n0 = len(bm.faces)
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = SLOTS.index(slot)
    bpy.data.meshes.remove(me)


def plate(name, line, district):
    bm = bmesh.new()
    face = -T
    box(bm, -W / 2, W / 2, face, 0.0, -H / 2, H / 2, "M_City_SignWhite")
    b, d = 0.012, 0.0008                          # the black border, inset 12 mm from the edge
    for (x0, x1, z0, z1) in ((-W / 2 + b, W / 2 - b, H / 2 - b - 0.008, H / 2 - b), (-W / 2 + b, W / 2 - b, -H / 2 + b, -H / 2 + b + 0.008),
                             (-W / 2 + b, -W / 2 + b + 0.008, -H / 2 + b, H / 2 - b), (W / 2 - b - 0.008, W / 2 - b, -H / 2 + b, H / 2 - b)):
        box(bm, x0, x1, face - d, face, z0, z1, "M_City_SignBlack")
    for sx in (-1, 1):                            # screw heads in the corners, painted over
        for sz in (-1, 1):
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.006, radius2=0.004, depth=0.003)
            bmesh.ops.transform(bm, verts=r["verts"], matrix=Matrix.Translation((sx * (W / 2 - 0.035), face - 0.0015, sz * (H / 2 - 0.035)))
                                @ Matrix.Rotation(math.radians(90.0), 4, "X"))
            for f in {f for v in r["verts"] for f in v.link_faces}:
                f.material_index = SLOTS.index("M_City_SignWhite")
    text(bm, line, 0.105, 0.03, "M_City_SignBlack", face - 0.0006, 6)
    text(bm, district, 0.038, -0.075, "M_City_SignRed", face - 0.0006, 4)
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for s in SLOTS:
        me.materials.append(mat(s))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UV0")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x, co.z)
    return ob


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.makedirs(OUT, exist_ok=True)
    report = {}
    for name, (line, district) in PLATES.items():
        ob = plate(name, line, district)
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUT, name + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                                 use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
        report[name] = {"dims": [round(v, 3) for v in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons)}
    print("@@JSON@@" + json.dumps(report))


if __name__ == "__main__":
    main()
