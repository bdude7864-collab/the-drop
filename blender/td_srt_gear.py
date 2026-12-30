# ==========================================================================
#  THE DROP  -  SRT gear for the first-person view (Blender 5.3)
#  Descender (bobbin type), hand ascender, chest ascender. Generic shapes,
#  no brand marks. Real sizes in metres.
#
#  Run headless:
#    blender -b --factory-startup --python blender/td_srt_gear.py -- [--review out.png]
#  Writes export/Gear/SM_Gear_<Name>.fbx and blender/TD_Gear_v001.blend.
#
#  Local frame of every piece (what the game expects):
#    the rope runs along +Z through the origin (up the rope = +Z),
#    +X is the face you look at, the hand ascender's handle is on +Y
#    (Unreal flips Y on import, so the handle ends up on the left, in the left hand).
# ==========================================================================
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
EXPORT_DIR = os.path.join(BASE_DIR, "export", "Gear")
BLEND_PATH = os.path.join(BASE_DIR, "blender", "TD_Gear_v001.blend")

# name: (base colour, metallic, roughness)
MATERIALS = {
    "M_Gear_AluGrey": ((0.42, 0.42, 0.43), 1.0, 0.42),   # worn anodised aluminium
    "M_Gear_AluBlue": ((0.10, 0.16, 0.28), 1.0, 0.38),   # dull blue anodising, hand ascender frame
    "M_Gear_Steel": ((0.62, 0.62, 0.62), 1.0, 0.30),     # bobbins, cams, karabiner
    "M_Gear_Black": ((0.025, 0.025, 0.025), 0.0, 0.75),  # handle and grip plastic / rubber
}


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    col, metal, rough = MATERIALS[name]
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*col, 1.0)
    return m


# ---------------------------------------------------------------- primitives
def _apply(bm, geom_verts, matrix):
    bmesh.ops.transform(bm, matrix=matrix, verts=geom_verts)


def cylinder(r, length, axis="Z", centre=(0, 0, 0), segs=24):
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=length)
    rot = {"Z": Matrix.Identity(4), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
    _apply(bm, res["verts"], Matrix.Translation(Vector(centre)) @ rot)
    return bm


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    res = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    _apply(bm, res["verts"], m)
    return bm


def slab(outline_yz, x0, x1):
    """A flat plate: a closed outline in the YZ plane, extruded from x0 to x1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y, z)) for (y, z) in outline_yz]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    moved = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(x1 - x0, 0, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def stadium(w, h, cy=0.0, cz=0.0, segs=10):
    """Rounded-end plate outline (y, z): w wide, h tall, semicircular ends."""
    r = w / 2
    pts = []
    for i in range(segs + 1):  # top arc
        a = math.pi * i / segs
        pts.append((cy + r * math.cos(a), cz + h / 2 - r + r * math.sin(a)))
    for i in range(segs + 1):  # bottom arc
        a = math.pi + math.pi * i / segs
        pts.append((cy + r * math.cos(a), cz - h / 2 + r + r * math.sin(a)))
    return pts


def rounded_poly(pts, r, segs=4):
    """Round every corner of a closed polygon (y, z) with radius r."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        d0, d1 = (p0 - p1).normalized(), (p2 - p1).normalized()
        rr = min(r, (p0 - p1).length / 2.2, (p2 - p1).length / 2.2)
        a, b = p1 + d0 * rr, p1 + d1 * rr
        for k in range(segs + 1):  # quadratic Bezier through the corner
            t = k / segs
            q = a * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + b * t * t
            out.append((q.x, q.y))
    return out


def oval_ring(rx, rz, tube, centre=(0, 0, 0), segs=28, tsegs=10):
    """Karabiner-like oval ring in the XZ plane."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c = Vector((rx * math.cos(a), 0.0, rz * math.sin(a)))
        tangent = Vector((-rx * math.sin(a), 0.0, rz * math.cos(a))).normalized()
        normal = Vector((tangent.z, 0.0, -tangent.x))
        ring = []
        for j in range(tsegs):
            b = 2 * math.pi * j / tsegs
            off = normal * math.cos(b) * tube + Vector((0, 1, 0)) * math.sin(b) * tube
            ring.append(bm.verts.new(Vector(centre) + c + off))
        rings.append(ring)
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(tsegs):
            bm.faces.new((r0[j], r0[(j + 1) % tsegs], r1[(j + 1) % tsegs], r1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bent_bar(points_yz, x, thickness, depth):
    """A flat lever following a polyline in the YZ plane at x (a handle)."""
    left, right = [], []
    for i, p in enumerate(points_yz):
        p = Vector(p)
        a = Vector(points_yz[max(i - 1, 0)])
        b = Vector(points_yz[min(i + 1, len(points_yz) - 1)])
        t = (b - a).normalized()
        n = Vector((-t.y, t.x)) * thickness / 2
        left.append(tuple(p + n))
        right.append(tuple(p - n))
    return slab(left + right[::-1], x, x + depth)


# ---------------------------------------------------------------- assembly
def with_holes(bm, holes, name):
    """Cut round holes (centre y, z, radius; through X) out of a plate bmesh with an exact boolean."""
    me = bpy.data.meshes.new(name + "_tmp")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name + "_tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    cutters = []
    for (y, z, r) in holes:
        cbm = cylinder(r, 0.2, "X", (0, y, z), segs=20)
        cme = bpy.data.meshes.new(name + "_cut")
        cbm.to_mesh(cme)
        cbm.free()
        cob = bpy.data.objects.new(name + "_cut", cme)
        bpy.context.scene.collection.objects.link(cob)
        mod = ob.modifiers.new("Hole", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cob
        cutters.append(cob)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    out = bmesh.new()
    out.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    for o in cutters + [ob]:
        data = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(data)
    return out


class Piece:
    def __init__(self, name, mats):
        self.name = name
        self.mats = mats
        self.bm = bmesh.new()

    def add(self, part_bm, mat):
        me = bpy.data.meshes.new("tmp")
        part_bm.to_mesh(me)
        part_bm.free()
        before = len(self.bm.faces)
        self.bm.from_mesh(me)
        self.bm.faces.ensure_lookup_table()
        idx = self.mats.index(mat)
        for f in self.bm.faces[before:]:
            f.material_index = idx
        bpy.data.meshes.remove(me)

    def finish(self, coll):
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(material(m))
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        bev = ob.modifiers.new("Edges", "BEVEL")
        bev.width = 0.0007
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(35)
        bev.harden_normals = True
        return ob


def descender(coll):
    p = Piece("SM_Gear_Descender", ["M_Gear_AluGrey", "M_Gear_Steel", "M_Gear_Black"])
    hole = [(0.0, -0.062, 0.0105)]
    p.add(with_holes(slab(stadium(0.072, 0.165), -0.022, -0.017), hole, "desc_back"), "M_Gear_AluGrey")
    p.add(with_holes(slab(stadium(0.066, 0.150, cz=-0.006), 0.017, 0.022), hole, "desc_front"), "M_Gear_AluGrey")
    for (y, z) in ((0.011, 0.028), (-0.011, -0.022)):              # the two bobbins the rope S-bends round
        p.add(cylinder(0.0125, 0.034, "X", (0, y, z)), "M_Gear_Steel")
        p.add(cylinder(0.0045, 0.006, "X", (0.024, y, z), segs=16), "M_Gear_Steel")   # rivet heads
        p.add(cylinder(0.0045, 0.006, "X", (-0.024, y, z), segs=16), "M_Gear_Steel")
    p.add(cylinder(0.006, 0.05, "X", (0, 0.0, -0.062), segs=16), "M_Gear_Steel")      # the hole's bushing
    p.add(bent_bar([(0.018, 0.062), (0.036, 0.050), (0.046, 0.020), (0.050, -0.030), (0.046, -0.058)], 0.022, 0.012, 0.007),
          "M_Gear_Black")                                                                 # the brake handle
    p.add(oval_ring(0.026, 0.046, 0.0055, (0.0, 0.0, -0.104)), "M_Gear_Steel")        # karabiner through the hole
    return p.finish(coll)


def hand_ascender(coll):
    p = Piece("SM_Gear_HandAscender", ["M_Gear_AluBlue", "M_Gear_Steel", "M_Gear_Black"])
    outline = rounded_poly([(-0.018, 0.075), (0.022, 0.090), (0.080, 0.062), (0.090, 0.0), (0.090, -0.150),
                            (0.025, -0.150), (0.025, -0.025), (0.0, -0.010), (-0.018, 0.010)], 0.012)
    # the finger slot between the frame's inner bar and the handle bar, two clip-in holes below, one by the channel
    holes = [(0.052, -0.058, 0.015), (0.052, -0.098, 0.015), (0.052, -0.078, 0.015), (0.040, -0.138, 0.0055), (0.070, -0.138, 0.0055), (0.004, 0.006, 0.006)]
    p.add(with_holes(slab(outline, -0.015, -0.010), holes, "asc_frame"), "M_Gear_AluBlue")
    p.add(slab(rounded_poly([(-0.018, 0.010), (-0.018, 0.075), (-0.011, 0.075), (-0.011, 0.010)], 0.002), -0.015, 0.011),
          "M_Gear_AluBlue")                                                               # rope channel wall
    p.add(box(-0.023, -0.002, 0.066, 0.094, -0.122, -0.020), "M_Gear_Black")          # moulded grip on the handle bar
    p.add(box(-0.010, 0.010, 0.010, 0.024, 0.018, 0.052), "M_Gear_Steel")             # the toothed cam
    for k in range(6):                                                                  # cam teeth
        z = 0.022 + k * 0.0055
        p.add(box(-0.008, 0.008, 0.004, 0.010, z, z + 0.0025), "M_Gear_Steel")
    p.add(cylinder(0.005, 0.03, "X", (0.0, 0.020, 0.054), segs=16), "M_Gear_Steel")   # cam axle
    p.add(box(0.000, 0.006, 0.020, 0.040, 0.060, 0.072), "M_Gear_Black")             # safety catch
    return p.finish(coll)


def chest_ascender(coll):
    p = Piece("SM_Gear_Croll", ["M_Gear_AluGrey", "M_Gear_Steel"])
    holes = [(0.004, 0.040, 0.0075), (0.004, -0.040, 0.0075)]
    p.add(with_holes(slab(rounded_poly([(-0.022, -0.052), (0.030, -0.052), (0.030, 0.052), (-0.022, 0.052)], 0.018),
                          -0.016, -0.011), holes, "croll_plate"), "M_Gear_AluGrey")
    p.add(slab(rounded_poly([(-0.022, -0.030), (-0.022, 0.036), (-0.017, 0.036), (-0.017, -0.030)], 0.002), -0.016, 0.012),
          "M_Gear_AluGrey")                                                               # rope channel wall
    p.add(box(-0.010, 0.012, 0.008, 0.021, -0.006, 0.030), "M_Gear_Steel")             # cam
    for k in range(5):
        z = -0.002 + k * 0.006
        p.add(box(-0.008, 0.010, 0.003, 0.009, z, z + 0.0028), "M_Gear_Steel")
    p.add(cylinder(0.0045, 0.03, "X", (-0.001, 0.016, 0.034), segs=16), "M_Gear_Steel")
    return p.finish(coll)


def review(objs, path):
    scene = bpy.context.scene
    for i, ob in enumerate(objs):
        ob.location = (0.0, (i - 1) * 0.16, 0.0)
    cam_data = bpy.data.cameras.new("ReviewCam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("ReviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (1.05, 0.10, 0.12)
    cam.rotation_euler = (Vector((0, 0, -0.02)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    for (loc, energy) in (((0.6, 0.4, 0.5), 60.0), ((0.2, -0.6, 0.3), 25.0)):
        ld = bpy.data.lights.new("Key", "AREA")
        ld.energy = energy
        ld.size = 0.4
        lo = bpy.data.objects.new("Key", ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    world = bpy.data.worlds.new("Review")
    world.color = (0.05, 0.05, 0.055)
    scene.world = world
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        pass
    scene.render.resolution_x, scene.render.resolution_y = 1000, 560
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for i, ob in enumerate(objs):
        ob.location = (0.0, 0.0, 0.0)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    coll = bpy.data.collections.new("TD_Gear")
    bpy.context.scene.collection.children.link(coll)
    objs = [descender(coll), hand_ascender(coll), chest_ascender(coll)]
    os.makedirs(EXPORT_DIR, exist_ok=True)
    report = {}
    for ob in objs:
        path = os.path.join(EXPORT_DIR, ob.name + ".fbx")
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        res = bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True,
                                       mesh_smooth_type="FACE", add_leaf_bones=False, apply_scale_options="FBX_SCALE_UNITS")
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        ob.evaluated_get(dg).to_mesh_clear()
        used = {}
        for poly in ob.data.polygons:
            used[ob.data.materials[poly.material_index].name] = used.get(ob.data.materials[poly.material_index].name, 0) + 1
        report[ob.name] = {"tris": tris, "dims_cm": [round(d * 100, 1) for d in ob.dimensions], "fbx": list(res), "faces_by_mat": used}
    if "--review" in argv:
        review(objs, argv[argv.index("--review") + 1])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("[gear]", report)


main()
