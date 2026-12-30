"""THE DROP - the rain's meshes: export/weather/SM_TD_Rain*.fbx.

    q.blender("blender/td_rain_meshes.py", who="rain")

None of them looks like anything by itself: the materials (unreal/Python/td_ue_rain.py) put every corner where it belongs with
world position offset. What a corner needs to know is in its UVs:

  SM_TD_RainStreaks  16000 quads. UV0 the corner (0..1 across, 0..1 along), UV1 and UV2 four random numbers of the drop
  SM_TD_RainSplash    9000 quads, the same layout
  SM_TD_RainSheets   four open cylinders round the camera. UV0 (turn 0..1, height -1..1 as 0..1), UV1 (which cylinder 0..3 / 4, 0)

The numbers come from a low-discrepancy sequence, not from a die: drops then fill the box evenly, without the clumps and holes
that a small number of truly random ones would show.
"""
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.environ.get("TD_RAIN_OUT") or os.path.join(ROOT, "export", "weather")


def sequence(n, dims, seed):
    """R-sequence (Roberts): n points in `dims` dimensions, shifted by a seed."""
    g = 2.0
    for _ in range(40):
        g = (1.0 + g) ** (1.0 / (dims + 1))
    a = np.array([(1.0 / g) ** (k + 1) for k in range(dims)])
    s = np.random.default_rng(seed).random(dims)
    return (s + np.arange(1, n + 1)[:, None] * a) % 1.0


def build(name, verts, faces, uvs):
    """uvs: a list of (loops, 2) arrays."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    for i, uv in enumerate(uvs):
        layer = me.uv_layers.new(name="UV%d" % i)
        layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32).ravel())
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new("M_" + name[3:])
    me.materials.append(mat)
    return ob


def quads(name, n, seed):
    r = sequence(n, 4, seed)
    # a real quad of 2 cm at the drop's place in a 1 m box, so that no importer throws it away as empty
    c = np.array([[-0.01, 0.0, -0.01], [0.01, 0.0, -0.01], [0.01, 0.0, 0.01], [-0.01, 0.0, 0.01]])
    v = (r[:, None, :3] - 0.5 + c[None, :, :]).reshape(-1, 3)
    f = np.arange(n * 4).reshape(-1, 4)
    corner = np.tile(np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]), (n, 1))
    # the importer turns V over: store 1 - V, so the material reads the number itself
    a = np.stack([r[:, 0], 1.0 - r[:, 1]], 1).repeat(4, axis=0)
    b = np.stack([r[:, 2], 1.0 - r[:, 3]], 1).repeat(4, axis=0)
    corner[:, 1] = 1.0 - corner[:, 1]
    return build(name, v, f, [corner, a, b])


def sheets(name, rings=4, turns=48, rows=8):
    verts, faces, uv0, uv1 = [], [], [], []
    for k in range(rings):
        base = len(verts)
        for j in range(rows + 1):
            for i in range(turns + 1):
                a = 2.0 * math.pi * i / turns
                verts.append((math.cos(a) * (1.0 + 0.2 * k), math.sin(a) * (1.0 + 0.2 * k), 2.0 * j / rows - 1.0))
        w = turns + 1
        for j in range(rows):
            for i in range(turns):
                q = [base + j * w + i, base + j * w + i + 1, base + (j + 1) * w + i + 1, base + (j + 1) * w + i]
                faces.append(q)
                for (ii, jj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    uv0.append((ii / turns, 1.0 - jj / rows))
                    uv1.append(((k + 0.5) / rings, 0.5))
    return build(name, np.array(verts), np.array(faces), [np.array(uv0), np.array(uv1)])


def export(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    return "%s %d quads %.1f MB" % (ob.name, len(ob.data.polygons), os.path.getsize(path) / 1e6)


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    done = [export(ob) for ob in (quads("SM_TD_RainStreaks", 16000, 1), quads("SM_TD_RainSplash", 9000, 2), sheets("SM_TD_RainSheets"))]
    import json
    print("@@JSON@@" + json.dumps({"done": done}))


if __name__ == "__main__":
    sys.exit(main())
