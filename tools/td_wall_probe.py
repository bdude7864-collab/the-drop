"""THE DROP - where the sinkhole's wall is at some heights (run in Blender, headless): rays from its axis outwards.

    blender -b --factory-startup -P tools/td_wall_probe.py -- <mesh names,comma> <z in m,comma> <first angle> <last angle> <step>
Prints @@JSON@@ {z: [[angle, distance in cm, inward normal's angle], ...]}; angles as in the level (0 = +X, 90 = +Y), distances from (7930, -3126).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
vs, fs, box = [], [], {}
for n in a[0].split(","):
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "export", "hole", n + ".fbx"))
    for o in bpy.context.selected_objects:
        if o.type != 'MESH':
            continue
        o.data.calc_loop_triangles()
        base = len(vs)
        w = [o.matrix_world @ v.co for v in o.data.vertices]
        vs += w
        fs += [[base + i for i in t.vertices] for t in o.data.loop_triangles]
        box[o.name] = [[round(min(p[i] for p in w), 2), round(max(p[i] for p in w), 2)] for i in range(3)]
tree = BVHTree.FromPolygons(vs, fs, all_triangles=True)
out = {"box": box}
for z in (float(v) for v in a[1].split(",")):
    row = []
    d = float(a[2])
    while d <= float(a[3]) + 1e-6:
        r = math.radians(d)
        o = Vector((79.30, 31.26, z))                    # the FBX has Y the other way round and metres
        h = tree.ray_cast(o, Vector((math.cos(r), -math.sin(r), 0.0)), 80.0)
        row.append([d, None if h[0] is None else round(h[3] * 100), None if h[0] is None else round(math.degrees(math.atan2(-h[1].y, h[1].x)))])
        d += float(a[4])
    out[str(z)] = row
print("@@JSON@@" + json.dumps(out))
