# THE DROP - Low Bank's satellite dishes (the street's realism pass, roof clutter): the small offset dish on a wall bracket
# that many British terraced houses have, all aimed the same way at the satellite in the south-south-east.
#   blender -b --factory-startup -P blender/td_city_dish.py   ->  export/city/SM_City_Dish.fbx
# A 45 x 50 cm dish, slightly cupped and nearly upright (an offset dish looks vertical), on an arm 30 cm out from a
# galvanised wall plate, the black LNB held in front of it on a boom from its bottom edge. The dish faces +X; the origin
# is the wall plate's back, for the wall. Materials: M_City_SignWhite (the dish), M_City_Galv (plate, arm, boom),
# M_City_SignalBody (the LNB). td_ue_city_aerials.py puts them on the terraces' walls that face the satellite.
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city", "SM_City_Dish.fbx")
SLOTS = ("M_City_SignWhite", "M_City_Galv", "M_City_SignalBody")
ARM = 0.30


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def box(bm, c, size, slot, rot=None):
    r = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(c) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, verts=r["verts"], matrix=m)
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = SLOTS.index(slot)


def dish(bm, cx):
    """An elliptical cap 0.45 wide, 0.50 tall, 4 cm deep, facing +X, tilted 4 degrees down; a back skin so it reads
    from behind."""
    seg, rings = 16, 3
    tilt = Matrix.Rotation(math.radians(4.0), 4, "Y")
    rows = [[bm.verts.new(Vector((cx - 0.04, 0.0, 0.0)))]]
    for r in range(1, rings + 1):
        t = r / rings
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            p = Vector((cx - 0.04 * (1 - t * t), 0.225 * t * math.cos(a), 0.25 * t * math.sin(a)))
            row.append(bm.verts.new((tilt @ p.to_4d()).to_3d()))
        rows.append(row)
    rows[0][0].co = (tilt @ rows[0][0].co.to_4d()).to_3d()
    faces = []
    for i in range(seg):
        faces.append(bm.faces.new((rows[0][0], rows[1][i], rows[1][(i + 1) % seg])))
    for r in range(1, rings):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append(bm.faces.new((rows[r][i], rows[r + 1][i], rows[r + 1][j], rows[r][j])))
    back = bmesh.ops.duplicate(bm, geom=faces)
    bverts = [g for g in back["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=bverts, vec=(-0.004, 0.0, 0.0))
    bmesh.ops.reverse_faces(bm, faces=[g for g in back["geom"] if isinstance(g, bmesh.types.BMFace)])
    for f in faces + [g for g in back["geom"] if isinstance(g, bmesh.types.BMFace)]:
        f.material_index = SLOTS.index("M_City_SignWhite")


def build():
    bm = bmesh.new()
    box(bm, (0.005, 0.0, 0.0), (0.01, 0.14, 0.18), "M_City_Galv")                 # the wall plate
    box(bm, (ARM / 2, 0.0, 0.0), (ARM, 0.03, 0.03), "M_City_Galv")                # the arm out to the dish's back
    dish(bm, ARM + 0.02)
    boom = Matrix.Rotation(math.radians(-38.0), 4, "Y")                           # from the dish's bottom edge, forward and up
    box(bm, (ARM + 0.17, 0.0, -0.13), (0.36, 0.018, 0.018), "M_City_Galv", boom)
    box(bm, (ARM + 0.33, 0.0, -0.02), (0.08, 0.05, 0.05), "M_City_SignalBody")    # the LNB
    me = bpy.data.meshes.new("SM_City_Dish")
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index != 0])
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
            uv.data[li].uv = (co.y, co.z)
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
