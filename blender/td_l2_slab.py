# THE DROP - Layer 2: the slab that tips (World/TDTipSlab), as a broken piece of the street instead of a clean block.
#   blender -b --factory-startup -P blender/td_l2_slab.py   ->  export/L2/SM_L2_TipSlab.fbx
# A 3.2 x 2.0 m piece of pavement torn out of the street: 22 cm of concrete with the paving on top, its outline broken
# along the cracks (jagged, a bite or two out of it), the top edge chipped back to bare concrete, rubble-rough below,
# and the mesh's rebar sticking out of the torn edges, bent where it was pulled. Centred like the engine cube it
# replaces (the game places it by its middle), +X is the end that overhangs. Seeded; prints @@JSON@@ with its size.
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "L2", "SM_L2_TipSlab.fbx")
L, W, T = 3.2, 2.0, 0.22
SEED = 6113


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def outline(rng):
    """The broken outline: points round the rectangle, pushed in along the cracks, with a couple of bites."""
    pts = []
    n_long, n_short = 26, 16
    corners = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    for e in range(4):
        (x0, y0), (x1, y1) = corners[e], corners[(e + 1) % 4]
        n = n_long if e % 2 == 0 else n_short
        for i in range(n):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            nx, ny = (y1 - y0), -(x1 - x0)
            ln = math.hypot(nx, ny)
            nx, ny = nx / ln, ny / ln                    # outward normal of this side
            d = 0.03 + 0.05 * (0.5 + 0.5 * noise.noise(Vector((x * 2.3, y * 2.3, SEED * 0.01))))
            d += rng.uniform(0.0, 0.025)
            pts.append((x - nx * d, y - ny * d))
    # two bites out of the edges, where pieces broke away
    for cx, cy, r in ((L * 0.18, -W / 2, 0.22), (-L * 0.42, W / 2, 0.16)):
        out = []
        for (x, y) in pts:
            dx, dy = x - cx, y - cy
            dd = math.hypot(dx, dy)
            if dd < r:   # pushed in toward the middle of the slab
                k = (r - dd) / r
                y = y + (r * 0.8 * k if cy < 0 else -r * 0.8 * k)
            out.append((x, y))
        pts = out
    return pts


def build():
    rng = random.Random(SEED)
    pts = outline(rng)
    bm = bmesh.new()
    top = [bm.verts.new((x, y, T / 2)) for x, y in pts]
    bot = [bm.verts.new((x * 0.985, y * 0.985, -T / 2)) for x, y in pts]
    ftop = bm.faces.new(top)
    fbot = bm.faces.new(list(reversed(bot)))
    n = len(pts)
    sides = []
    for i in range(n):
        j = (i + 1) % n
        sides.append(bm.faces.new((top[i], bot[i], bot[j], top[j])))
    # broken faces aren't flat: jitter the side and bottom vertices a little, chip the top edge back
    for v in bot:
        v.co.z += rng.uniform(-0.02, 0.03)
        v.co.x += rng.uniform(-0.015, 0.015)
        v.co.y += rng.uniform(-0.015, 0.015)
    bmesh.ops.triangulate(bm, faces=[ftop, fbot])
    for f in bm.faces:   # the paving on top, broken concrete everywhere else
        f.material_index = 0 if f.normal.z > 0.9 and all(abs(v.co.z - T / 2) < 1e-5 for v in f.verts) else 1
    # the paving's edge broken back to concrete: a narrow chamfer round the top, dropped a little, unevenly
    edge_top = [e for e in bm.edges if len(e.link_faces) == 2 and all(abs(v.co.z - T / 2) < 1e-5 for v in e.verts)
                and len({f.material_index for f in e.link_faces}) == 2]
    res = bmesh.ops.bevel(bm, geom=edge_top, offset=0.018, segments=1, profile=0.5, affect='EDGES')
    for f in res.get("faces", []):
        f.material_index = 1
        for v in f.verts:
            if v.co.z < T / 2 - 1e-4:
                v.co.z -= rng.uniform(0.0, 0.012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("SM_L2_TipSlab")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat("M_City_Paving"))   # 0: the paving on top
    me.materials.append(mat("M_L2_Rock"))       # 1: broken concrete
    me.materials.append(mat("M_L2_Black"))      # 2: rebar
    ob = bpy.data.objects.new("SM_L2_TipSlab", me)
    bpy.context.scene.collection.objects.link(ob)
    # UVs for the paving: planar from above, 1 unit = 1 m (the paving material may be world-aligned anyway)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x, co.y) if abs(poly.normal.z) > 0.5 else (co.x + co.y, co.z)
    rebar(ob, rng, pts)
    return ob


def rebar(ob, rng, pts):
    """Mesh rebar (12 mm) torn out of the broken edges: short bent stubs, joined into the slab."""
    bars = []
    n = len(pts)
    for k in range(9):
        i = rng.randrange(n)
        x, y = pts[i]
        out = Vector((x, y, 0.0)).normalized() * 1.0
        start = Vector((x, y, rng.uniform(-0.03, 0.03))) - out * 0.06
        length = rng.uniform(0.08, 0.32)
        bend = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(-0.6, 0.2)))
        mid = start + out * length * 0.55
        end = mid + (out + bend).normalized() * length * 0.5
        for a, b in ((start, mid), (mid, end)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.006, depth=(b - a).length, location=(a + b) / 2)
            c = bpy.context.active_object
            c.rotation_mode = 'QUATERNION'
            c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
            bars.append(c)
    for c in bars:
        c.data.materials.clear()
        c.data.materials.append(mat("M_L2_Black"))
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for c in bars:
        c.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()


def main():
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
