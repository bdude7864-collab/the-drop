"""THE DROP - SM_Sump42_Motes: 900 little squares without a size, each with three sets of UVs: its corner, and a seed of its own. The material puts them where they are (td_ue_sump_water.py).

    blender -b -P tools/make_sump42_motes.py -- export/sump42/SM_Sump42_Motes.fbx      (or python with bpy)
"""
import random
import sys

import bpy

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(42)
N = 900
verts, faces, seeds = [], [], []
for i in range(N):
    s = [random.random() for _ in range(4)]
    x, y, z = (2.0 * s[0] - 1.0) * 0.5, (2.0 * s[1] - 1.0) * 0.5, (2.0 * s[2] - 1.0) * 0.5
    verts += [(x, y, z), (x + 0.002, y, z), (x + 0.002, y, z + 0.002), (x, y, z + 0.002)]
    faces.append((4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3))
    seeds.append(s)
me = bpy.data.meshes.new("SM_Sump42_Motes")
me.from_pydata(verts, [], faces)
for name in ("Corner", "SeedA", "SeedB"):
    me.uv_layers.new(name=name)
for i, (a, b, c, d) in enumerate(seeds):
    for k, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        me.uv_layers["Corner"].data[4 * i + k].uv = uv
        me.uv_layers["SeedA"].data[4 * i + k].uv = (a, b)
        me.uv_layers["SeedB"].data[4 * i + k].uv = (c, d)
ob = bpy.data.objects.new("SM_Sump42_Motes", me)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, bake_space_transform=False, use_triangles=True, mesh_smooth_type="FACE")
print("motes", len(verts), len(faces))
