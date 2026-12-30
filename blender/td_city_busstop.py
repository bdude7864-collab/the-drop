# NOT PLACED ANY MORE: blender/td_front_stop.py makes Halloran Road's stops now.
# THE DROP - Low Bank's bus stops (the street's realism pass): a bus shelter and the stop's flag, of the kind on any
# British high street, with no operator's branding.
#   blender -b --factory-startup -P blender/td_city_busstop.py   ->  export/city/SM_City_BusShelter.fbx, SM_City_BusFlag.fbx
# SM_City_BusShelter: 3.0 x 1.3 m, 2.45 m tall, its back to the buildings and open to the road (+Y). Four 80 mm
#   anthracite steel posts, a roof of a steel fascia round a clear panel, three toughened glass back panels and a
#   glass end panel on its left, each with a white frit band at eye height, a perch seat on two brackets, and a
#   timetable case on the end panel.
# SM_City_BusFlag: a 3 m grey pole with the flag at the top (a white plate, a red band, BUS STOP in black) and a
#   timetable case at eye height.
# Origins at ground level (the pavement), materials M_City_ShelterSteel, M_City_ShelterGlass, M_City_ShelterFrit,
# M_City_SignWhite, M_City_SignRed, M_City_SignBlack; UCX boxes for collision. Prints @@JSON@@ with the sizes.
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city")
L, D, H = 3.0, 1.3, 2.45        # shelter length (X), depth (Y), height
POST = 0.08
GLASS_T = 0.01
MATS = ("M_City_ShelterSteel", "M_City_ShelterGlass", "M_City_ShelterFrit", "M_City_SignWhite", "M_City_SignRed",
        "M_City_SignBlack")


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


class MB:
    """Boxes into one bmesh, each with a material slot."""

    def __init__(self, slots):
        self.bm = bmesh.new()
        self.slots = list(slots)

    def box(self, x0, x1, y0, y1, z0, z1, m, rot=None, pivot=None):
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = res["verts"]
        for v in vs:
            v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
        if rot is not None:
            bmesh.ops.rotate(self.bm, verts=vs, cent=pivot, matrix=rot)
        idx = self.slots.index(m)
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = idx
        return vs

    def obj(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(mat(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        uv = me.uv_layers.new(name="UV0")
        for poly in me.polygons:   # box-projected UVs, 1 m = 1 UV unit
            n = poly.normal
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                if abs(n.z) > 0.7:
                    uv.data[li].uv = (co.x, co.y)
                elif abs(n.x) > 0.7:
                    uv.data[li].uv = (co.y, co.z)
                else:
                    uv.data[li].uv = (co.x, co.z)
        return ob


def ucx(name, i, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    me = bpy.data.meshes.new("UCX_%s_%02d" % (name, i))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shelter():
    mb = MB(MATS[:3] + ("M_City_SignWhite", "M_City_SignBlack"))
    S, G, F = "M_City_ShelterSteel", "M_City_ShelterGlass", "M_City_ShelterFrit"
    x0, x1, y0, y1 = -L / 2, L / 2, 0.0, D
    # posts at the four corners, and a middle pair at the back
    for px in (x0, x1):
        for py in (y0, y1):
            mb.box(px - POST / 2 + (POST / 2 if px == x0 else -POST / 2), px + POST / 2 + (POST / 2 if px == x0 else -POST / 2),
                   py + (0.0 if py == y0 else -POST), py + (POST if py == y0 else 0.0), 0.0, H - 0.12, S)
    # roof: a steel fascia round a clear panel, falling 3 cm to the back for the rain
    rx0, rx1, ry0, ry1 = x0 - 0.08, x1 + 0.08, y0 - 0.06, y1 + 0.12
    for a, b, c, d in ((rx0, rx1, ry0, ry0 + 0.06), (rx0, rx1, ry1 - 0.06, ry1), (rx0, rx0 + 0.06, ry0, ry1), (rx1 - 0.06, rx1, ry0, ry1)):
        mb.box(a, b, c, d, H - 0.14, H, S)
    mb.box(rx0 + 0.06, rx1 - 0.06, ry0 + 0.06, ry1 - 0.06, H - 0.05, H - 0.035, G)
    for k in (1, 2):   # two roof purlins
        xk = x0 + L * k / 3.0
        mb.box(xk - 0.025, xk + 0.025, ry0 + 0.06, ry1 - 0.06, H - 0.11, H - 0.05, S)
    # back: three glass panels in a steel frame, 15 cm off the ground
    bx0, bx1 = x0 + POST, x1 - POST
    mb.box(bx0, bx1, 0.0, 0.05, 0.10, 0.15, S)              # bottom rail
    mb.box(bx0, bx1, 0.0, 0.05, H - 0.20, H - 0.14, S)      # top rail
    for k in (1, 2):
        xk = x0 + L * k / 3.0
        mb.box(xk - 0.03, xk + 0.03, 0.0, 0.05, 0.10, H - 0.14, S)   # glazing mullions
    mb.box(bx0, bx1, 0.02, 0.02 + GLASS_T, 0.15, H - 0.20, G)
    mb.box(bx0, bx1, 0.02 + GLASS_T, 0.022 + GLASS_T, 1.38, 1.43, F)   # frit band at eye height, inside face
    # left end panel (glass), with a rail and the frit
    mb.box(x0, x0 + 0.05, POST, y1 - POST, 0.10, 0.15, S)
    mb.box(x0, x0 + 0.05, POST, y1 - POST, H - 0.20, H - 0.14, S)
    mb.box(x0 + 0.02, x0 + 0.02 + GLASS_T, POST, y1 - POST, 0.15, H - 0.20, G)
    mb.box(x0 + 0.02 + GLASS_T, x0 + 0.022 + GLASS_T, POST, y1 - POST, 1.38, 1.43, F)
    # timetable case on the end panel's inside face
    mb.box(x0 + 0.035, x0 + 0.075, 0.45, 0.95, 1.25, 1.85, S)
    mb.box(x0 + 0.075, x0 + 0.078, 0.48, 0.92, 1.28, 1.82, "M_City_SignWhite")
    # perch seat on two brackets along the back
    for xk in (-0.85, 0.85):
        mb.box(xk - 0.03, xk + 0.03, 0.05, 0.32, 0.62, 0.68, S)
        mb.box(xk - 0.03, xk + 0.03, 0.05, 0.09, 0.30, 0.68, S)
    seat = mb.box(-1.15, 1.15, 0.06, 0.34, 0.68, 0.72, S)
    bmesh.ops.rotate(mb.bm, verts=seat, cent=Vector((0.0, 0.06, 0.70)), matrix=Matrix.Rotation(math.radians(-8.0), 3, "X"))
    ob = mb.obj("SM_City_BusShelter")
    cols = [ucx("SM_City_BusShelter", 0, x0, x1, 0.0, 0.05, 0.0, H - 0.14),                 # the back
            ucx("SM_City_BusShelter", 1, x0, x0 + 0.06, 0.05, y1, 0.0, H - 0.14),            # the end panel
            ucx("SM_City_BusShelter", 2, x1 - POST, x1, y1 - POST, y1, 0.0, H - 0.14),       # the open end's front post
            ucx("SM_City_BusShelter", 3, x1 - POST, x1, 0.0, POST, 0.0, H - 0.14),
            ucx("SM_City_BusShelter", 4, x0, x0 + POST, y1 - POST, y1, 0.0, H - 0.14),
            ucx("SM_City_BusShelter", 5, rx0, rx1, ry0, ry1, H - 0.14, H),                    # the roof
            ucx("SM_City_BusShelter", 6, -1.15, 1.15, 0.05, 0.34, 0.6, 0.72)]                 # the seat
    return ob, cols


def text_mesh(body, size, front):
    """Black letters, centred at the origin, standing up and reading from +Y (front) or from -Y."""
    cu = bpy.data.curves.new("txt", type="FONT")
    cu.body = body
    cu.size = size
    cu.extrude = 0.0015
    cu.resolution_u = 3   # letters 11 cm tall need few segments per curve
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    m = Matrix.Rotation(math.radians(90.0), 4, "X")            # letters up, reading from -Y
    if front:
        m = Matrix.Rotation(math.radians(180.0), 4, "Z") @ m   # reading from +Y
    me.transform(m)
    return me


def flag():
    mb = MB(("M_City_ShelterSteel", "M_City_SignWhite", "M_City_SignRed", "M_City_SignBlack"))
    S, W, R = "M_City_ShelterSteel", "M_City_SignWhite", "M_City_SignRed"
    # the pole: a round 76 mm post (12 sides)
    res = bmesh.ops.create_cone(mb.bm, cap_ends=True, segments=12, radius1=0.038, radius2=0.038, depth=3.0)
    for v in res["verts"]:
        v.co.z += 1.5
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = 0
    mb.box(-0.06, 0.06, -0.06, 0.06, 3.0, 3.03, S)                 # cap
    # the flag: a plate 45 x 60 cm, both faces, beside the top of the pole (the stop's sign faces along the kerb)
    px0, px1, pz0, pz1 = 0.05, 0.50, 2.30, 2.90
    mb.box(px0, px1, -0.012, 0.012, pz0, pz1, W)
    mb.box(px0, px1, -0.013, 0.013, pz1 - 0.12, pz1, R)            # red band along the top
    mb.box(0.03, 0.06, -0.02, 0.02, pz0 + 0.05, pz0 + 0.10, S)     # brackets
    mb.box(0.03, 0.06, -0.02, 0.02, pz1 - 0.10, pz1 - 0.05, S)
    # timetable case on the pole at eye height, facing the pavement (-Y)
    mb.box(-0.20, 0.20, -0.10, -0.045, 1.20, 1.75, S)
    mb.box(-0.18, 0.18, -0.103, -0.10, 1.23, 1.72, W)
    # BUS STOP on both faces of the plate, in black, in the white below the band
    black = mb.slots.index("M_City_SignBlack")
    for y, front in ((0.0135, True), (-0.0135, False)):
        me = text_mesh("BUS\nSTOP", 0.11, front)
        me.transform(Matrix.Translation(Vector(((px0 + px1) / 2.0, y, (pz0 + pz1 - 0.12) / 2.0))))
        before = len(mb.bm.faces)
        mb.bm.from_mesh(me)
        mb.bm.faces.ensure_lookup_table()
        for f in mb.bm.faces[before:]:
            f.material_index = black
        bpy.data.meshes.remove(me)
    ob = mb.obj("SM_City_BusFlag")
    cols = [ucx("SM_City_BusFlag", 0, -0.04, 0.04, -0.04, 0.04, 0.0, 3.0)]
    return ob, cols


def export(ob, cols, path):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob or o in cols)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.makedirs(OUT, exist_ok=True)
    info = {}
    for build in (shelter, flag):
        ob, cols = build()
        export(ob, cols, os.path.join(OUT, ob.name + ".fbx"))
        info[ob.name] = {"dims": [round(d, 3) for d in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
                         "mats": [m.name for m in ob.data.materials], "ucx": len(cols)}
    print("@@JSON@@" + json.dumps(info))


if __name__ == "__main__":
    main()
