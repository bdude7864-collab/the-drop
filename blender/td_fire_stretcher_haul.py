# ==========================================================================
#  THE DROP  -  the two stretchers of mission 1.3 as they lie on the ground and are hauled (mission 1.4, Blender 5.3)
#    SM_Rescue_Stretcher_Haul         empty, its pad and blanket strapped in
#    SM_Rescue_Stretcher_HaulLoaded   somebody in it, under the blankets
#  They are cut out of the finished FBX files of td_fire_stretcher.py, so they keep its baked textures: everything that hangs over the rail
#  (pulleys, plate, ring, the four legs of the bridle) goes, and the origin moves from the guide line to the ground under the middle.
#      blender -b --factory-startup -P blender/td_fire_stretcher_haul.py
# ==========================================================================
import json
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FIRE = os.path.join(HERE, "..", "export", "fire")
RAIL = -1.32
OUT = {}


def islands(bm):
    seen, found = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, part = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        found.append(part)
    return found


for src, dst in (("SM_Rescue_Stretcher", "SM_Rescue_Stretcher_Haul"), ("SM_Rescue_Stretcher_Loaded", "SM_Rescue_Stretcher_HaulLoaded")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FIRE, src + ".fbx"), use_custom_normals=True)
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    mesh = next(o for o in obs if o.name == src or o.name.startswith(src) and "UCX" not in o.name)
    for o in list(bpy.data.objects):
        if o is not mesh and o.parent is not mesh and o is not mesh.parent:
            bpy.data.objects.remove(o, do_unlink=True)
    M = mesh.matrix_world.copy()
    mesh.parent = None
    mesh.data.transform(M)
    mesh.matrix_world = Matrix()
    zs = [v.co.z for v in mesh.data.vertices]
    unit = 100.0 if max(zs) - min(zs) > 20 else 1.0
    me = mesh.data
    normals = [n.vector.copy() for n in me.corner_normals]
    # the parts, welded across uv seams by place only to find what belongs together
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.index_update()
    key, root = {}, list(range(len(bm.verts)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    for v in bm.verts:
        k = tuple(round(c / unit, 4) for c in v.co)
        j = key.setdefault(k, v.index)
        root[find(v.index)] = find(j)
    for e in bm.edges:
        root[find(e.verts[0].index)] = find(e.verts[1].index)
    top, low = {}, {}
    for v in bm.verts:
        r, z = find(v.index), v.co.z / unit
        top[r] = max(top.get(r, -9), z)
        low[r] = min(low.get(r, 9), z)
    # everything that hangs over the basket, and what sits on one of the four legs on their way down to the rail: eyes, sleeves, prusiks, links
    boxes = {}
    for v in bm.verts:
        b = boxes.setdefault(find(v.index), [[9, 9, 9], [-9, -9, -9]])
        for i in range(3):
            b[0][i], b[1][i] = min(b[0][i], v.co[i] / unit), max(b[1][i], v.co[i] / unit)

    def on_leg(r):
        c = Vector([(boxes[r][0][i] + boxes[r][1][i]) / 2 for i in range(3)])
        for x in (0.70, -0.70):
            for s in (1, -1):
                foot, ring = Vector((x, s * 0.29, RAIL)), Vector((0.02 if x > 0 else -0.02, 0.0, -0.45))
                d = ring - foot
                u = max(0.0, min(1.0, (c - foot).dot(d) / d.length_squared))
                if (c - foot - d * u).length < 0.060:
                    return True
        return False

    away = {r for r in top if top[r] > RAIL + 0.60 or (top[r] > RAIL + 0.05 and on_leg(r))}
    gone = [f.index for f in bm.faces if find(f.verts[0].index) in away]
    bm.free()
    keep = [i for i in range(len(me.polygons)) if i not in set(gone)]
    loops = [l for i in keep for l in me.polygons[i].loop_indices]
    corner = [normals[l] for l in loops]
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context="FACES")
    bm.to_mesh(me)
    bm.free()
    if len(me.loops) == len(corner):
        me.normals_split_custom_set(corner)
    lowest = min(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation((0, 0, -lowest)) if unit == 1.0 else Matrix.Scale(1.0 / unit, 4) @ Matrix.Translation((0, 0, -lowest)))
    mesh.name = me.name = dst
    bpy.context.view_layer.update()
    zs = sorted((round(low[r], 3), round(top[r], 3)) for r in top if r not in away and top[r] > RAIL + 0.13)
    OUT[dst] = dict(unit=unit, faces=len(me.polygons), cut=len(gone), parts=len(top), away=len(away), high=zs[-6:], size=[round(d, 3) for d in mesh.dimensions], mats=[m.name for m in me.materials], loops_ok=len(me.loops) == len(corner))
    # a hull of its own, for the crew's boots and for traces
    for i, (a, b) in enumerate([((-1.07, -0.31, 0.0), (1.07, 0.31, 0.24 if dst.endswith("Loaded") else 0.21))]):
        hull = bpy.data.meshes.new("UCX_%s_%02d" % (dst, i))
        vs = [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]
        hull.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(hull.name, hull))
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.export_scene.fbx(filepath=os.path.join(FIRE, dst + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, bake_anim=False)
    OUT[dst]["mb"] = round(os.path.getsize(os.path.join(FIRE, dst + ".fbx")) / 1e6, 1)
print("@@JSON@@" + json.dumps(OUT))
