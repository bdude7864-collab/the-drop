# THE DROP - Layer 2: the stones a debris slide brings down (World/TDSlideZone spills them; they were cubes).
#   blender -b --factory-startup -P blender/td_l2_stones.py   ->  export/L2/SM_L2_Stone_01..06.fbx
# Broken limestone and concrete from the street that fell: angular chunks of flat fracture faces meeting at sharp edges,
# flatter than they are long (stone breaks along its beds), a few with a corner knocked off. Each is 1 m across its
# longest side and centred on its middle: the game scales it to the stone's size and lets it tumble. Each is convex, so
# Unreal makes its collision hull from it on import (unreal/Python/td_ue_l2_stones.py). Seeded, so they're the same each
# run. Prints @@JSON@@ with their sizes and tris.
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.join(ROOT, "export", "L2")
COUNT = 6
SEEDS = (5101, 5113, 5147, 5171, 5189, 5197)


def chunk_points(rng):
    """Points for the hull: biased out toward the corners of a squashed box, so the faces come out broad and flat."""
    ax = (1.0, rng.uniform(0.55, 0.85), rng.uniform(0.32, 0.6))
    pts = []
    for _ in range(rng.randint(16, 24)):
        v = Vector((rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0))).normalized()
        v = Vector([math.copysign(abs(c) ** 0.55, c) for c in v])
        pts.append(Vector((v.x * ax[0], v.y * ax[1], v.z * ax[2])) * 0.5)
    return pts


def knock_corner(bm, rng):
    """Knock a corner off: cut the hull with a plane near its furthest point and cap the cut."""
    far = max(bm.verts, key=lambda v: v.co.length + rng.uniform(0.0, 0.08))
    n = (far.co + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)))).normalized()
    co = far.co * rng.uniform(0.72, 0.86)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=n, clear_outer=True)
    cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut:
        try:
            bmesh.ops.edgeloop_fill(bm, edges=cut)
        except RuntimeError:
            bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)


def build(i, seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    for p in chunk_points(rng):
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    drop = [g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
    for _ in range(rng.choice((0, 1, 1, 2))):
        knock_corner(bm, rng)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # 1 m across the longest side, centred
    lo = Vector([min(v.co[k] for v in bm.verts) for k in range(3)])
    hi = Vector([max(v.co[k] for v in bm.verts) for k in range(3)])
    mid, size = (lo + hi) * 0.5, max(hi - lo)
    for v in bm.verts:
        v.co = (v.co - mid) / size
    name = "SM_L2_Stone_%02d" % i
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False   # broken stone: every fracture face flat, every edge sharp
    if "M_L2_Debris" not in bpy.data.materials:
        bpy.data.materials.new("M_L2_Debris")
    me.materials.append(bpy.data.materials["M_L2_Debris"])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    dims = [round(d, 3) for d in ob.dimensions]
    return ob, dims, len(me.polygons)


def export_fbx(obs, path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)


def main():
    os.makedirs(EXPORT, exist_ok=True)
    out = {}
    for i, seed in enumerate(SEEDS[:COUNT], 1):
        ob, dims, tris = build(i, seed)
        export_fbx([ob], os.path.join(EXPORT, ob.name + ".fbx"))
        out[ob.name] = {"dims_m": dims, "tris": tris}
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
