"""THE DROP - the water that runs out of the level into the pump house (mission 2.6): a tongue over the sill that falls, heaps up once and spreads. The mission scales it: length,
breadth of the mouth, height of the fall. Runs in Blender or with the bpy module:   python blender/under26/td_under26_tongue.py [out.fbx]
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[-1] if sys.argv[-1].endswith(".fbx") else os.path.join(HERE, "..", "..", "export", "under26", "SM_Under26_Tongue.fbx")
NU, NV = 56, 48


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def wobble(x, seed):
    return sum(math.sin(x * f + seed * p) / f for f, p in ((3.1, 1.7), (7.3, 2.9), (13.7, 4.1), (23.0, 0.6))) * 1.6


def point(i, j):
    u, v = i / NU, 2.0 * j / NV - 1.0
    side = 1 if v > 0 else -1
    # the rim: straight where the walls of the mouth are, ragged where it runs out
    wide = 0.5 * (1.0 + 1.05 * smooth(0.10, 0.80, u)) + 0.055 * wobble(u * 6.0, 1.0 + side) * smooth(0.15, 0.6, u)
    far = 1.0 - 0.20 * abs(v) ** 2.2 + 0.05 * wobble(v * 3.0, 5.0)
    x = u * (1.0 + (far - 1.0) * smooth(0.35, 1.0, u))
    fall = 1.0 - (u / 0.36) ** 2 if u < 0.36 else 0.0
    lip = 0.05 * math.exp(-((u - 0.05) / 0.05) ** 2)
    heap = 0.30 * math.exp(-((u - 0.50 - 0.05 * abs(v)) / 0.085) ** 2) * (1.0 - 0.45 * v * v)
    second = 0.10 * math.exp(-((u - 0.72) / 0.07) ** 2)
    z = fall + lip + heap + second + 0.03 * math.sin(9.0 * v + 11.0 * u)
    # ends lower than what stands in the room, so that nobody sees an edge
    z -= 0.75 * smooth(0.70, 1.0, u) + 0.55 * smooth(0.62, 1.0, abs(v)) * smooth(0.22, 0.55, u) + 0.18 * abs(v) ** 6 * (1.0 - smooth(0.2, 0.5, u))
    return x, wide * v, z


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    verts = [point(i, j) for i in range(NU + 1) for j in range(NV + 1)]
    faces = [(i * (NV + 1) + j, (i + 1) * (NV + 1) + j, (i + 1) * (NV + 1) + j + 1, i * (NV + 1) + j + 1) for i in range(NU) for j in range(NV)]
    me = bpy.data.meshes.new("SM_Under26_Tongue")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            k = me.loops[li].vertex_index
            uv.data[li].uv = ((k // (NV + 1)) / NU, (k % (NV + 1)) / NV)
    me.materials.append(bpy.data.materials.new("M_Under26_Flood"))
    ob = bpy.data.objects.new("SM_Under26_Tongue", me)
    bpy.context.scene.collection.objects.link(ob)
    up = sum(p.normal.z for p in me.polygons) / len(me.polygons)
    if up < 0:
        me.flip_normals()
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    with bpy.context.temp_override(selected_objects=[ob], active_object=ob, object=ob):
        ob.select_set(True)
        bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, bake_anim=False)
    print("tongue", len(verts), "verts, normals up %.2f, z %.2f to %.2f" % (abs(up), min(v[2] for v in verts), max(v[2] for v in verts)), os.path.getsize(OUT))


main()
