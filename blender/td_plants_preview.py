# ==========================================================================
#  THE DROP  -  the plants in their street, without Unreal (Blender 5.3)
#    blender -b --factory-startup -P blender/td_plants_preview.py -- <out folder> <name:x,y,z,pitch,yaw> [...]
#  Puts the city's own FBX pieces and the plants' FBX files where td_ue_trees.py and td_ue_plants.py put them (it calls their
#  placement code), within 45 m of each view, and renders each view as the game sees it: Unreal centimetres, 90 degrees wide.
#  Materials are stand-ins: it is for scale, position and which way round, while the Unreal queue is busy.
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_ROOT"] = ROOT
sys.path[:0] = [os.path.join(ROOT, "unreal", "Python"), os.path.join(ROOT, "blender")]
import td_ue_plants as pl  # noqa: E402
import td_tree_planes as tp  # noqa: E402

tr = pl.tr
CITY = {"M_HC_Brick": (0.21, 0.075, 0.045), "M_HC_Concrete": (0.30, 0.29, 0.27), "M_HC_Plaster": (0.55, 0.53, 0.48), "M_City_Paving": (0.19, 0.185, 0.175),
        "M_REF_Asphalt": (0.085, 0.083, 0.08), "M_City_Garden": (0.06, 0.07, 0.03), "M_City_Window": (0.02, 0.025, 0.03), "M_City_Slate": (0.09, 0.095, 0.105),
        "M_HC_SteelPaint": (0.03, 0.03, 0.032), "M_HC_FramePaint": (0.6, 0.58, 0.52), "M_City_Fascia": (0.05, 0.09, 0.07), "M_City_Galv": (0.5, 0.5, 0.5),
        "M_City_RoofFelt": (0.05, 0.05, 0.053), "M_Plant_Soil": (0.05, 0.037, 0.027), "M_Plant_Gravel": (0.19, 0.145, 0.10), "M_Plant_Sett": (0.17, 0.17, 0.165),
        "M_Plant_Iron": (0.03, 0.024, 0.02), "M_Plant_Mush": (0.035, 0.024, 0.016), "M_City_Soil": (0.09, 0.07, 0.05)}
MESH = {}


def mesh_of(path):
    """The FBX as one mesh with its own transforms applied; read once."""
    if path in MESH:
        return MESH[path]
    if not os.path.exists(path):
        MESH[path] = []
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    out = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == "MESH" and not o.name.startswith(("UCX", "UBX")):
            o.data.transform(o.matrix_world)
            if o.matrix_world.determinant() < 0:
                o.data.flip_normals()
            out.append(o.data)
        bpy.data.objects.remove(o)
    MESH[path] = out
    return out


def matrix(x, y, z, pitch=0.0, roll=0.0, yaw=0.0, sx=1.0, sy=1.0, sz=1.0):
    """An Unreal transform (cm, degrees, left-handed) as a Blender matrix (m)."""
    cp, sp, cy, s_y, cr, sr = [f(math.radians(a)) for a in (pitch, yaw, roll) for f in (math.cos, math.sin)]
    X = (cp * cy, cp * s_y, sp)
    Y = (sr * sp * cy - cr * s_y, sr * sp * s_y + cr * cy, -sr * cp)
    Z = (-(cr * sp * cy + sr * s_y), cy * sr - cr * sp * s_y, cr * cp)
    f = lambda v, k: (v[0] * k, -v[1] * k, v[2] * k)
    a, b, c = f(X, sx), f(Y, -sy), f(Z, sz)
    return Matrix(((a[0], b[0], c[0], x / 100), (a[1], b[1], c[1], -y / 100), (a[2], b[2], c[2], z / 100), (0, 0, 0, 1)))


def put(path, m):
    for me in mesh_of(path):
        o = bpy.data.objects.new(me.name, me)
        o.matrix_world = m
        bpy.context.scene.collection.objects.link(o)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, views = argv[0], [(a.split(":")[0], [float(q) for q in a.split(":")[1].split(",")]) for a in argv[1:]]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    layout = json.load(open(os.path.join(tr.CITY, "TD_City_Layout.json")))
    yards = json.load(open(os.path.join(ROOT, "export", "yards", "TD_Yards_Layout.json")))
    near = lambda x, y, r: any(math.hypot(x - v[0], y - v[1]) < r for _, v in views)
    plants = {}
    leaves, mush = pl.leaf_items(layout, random.Random(pl.SEED))
    for part in (tr.plan(layout), leaves, pl.weed_items(layout, yards, random.Random(pl.SEED + 1)), pl.garden_items(yards, random.Random(pl.SEED + 2))):
        for k, v in part.items():
            plants.setdefault(k, []).extend(v)
    n = 0
    for k, v in plants.items():
        r = 6000.0 if k.startswith(("Plane", "Birch", "Cherry", "Conifer", "Apple")) else 3000.0
        for q in v:
            if near(q[0], q[1], r):
                put(os.path.join(tr.SRC, "SM_Plant_%s.fbx" % k), matrix(q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8]))
                n += 1
    for key, b in layout["batches"].items():
        if key.endswith("|far") or b["mesh"] in ("SM_City_Crater", "SM_City_River", "SM_City_Crane", "SM_City_Heras"):
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            if near(x, y, 7000.0) or b["mesh"] in ("SM_City_Ground", "SM_City_Slabs", "SM_City_Markings"):
                put(os.path.join(tr.CITY, b["mesh"] + ".fbx"), matrix(x, y, z, 0, 0, yaw, 1, 1, sz))
                n += 1
    sc = bpy.context.scene
    e = bpy.data.objects.new("E", None)
    tp.OUT = tr.SRC
    tp.review(os.path.join(out, "_"), e, samples=1, size=(64, 64))
    bpy.data.objects.remove(bpy.data.objects["G"])
    for m in bpy.data.materials:
        nt = m.node_tree
        base = m.name.split(".")[0]
        bs = next((q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"), None)
        if bs is None:
            continue
        if base in CITY:
            bs.inputs["Base Color"].default_value = (*CITY[base], 1)
        elif base in ("M_Plant_Green", "M_Plant_Bits"):
            vc, sq = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix")
            vc.layer_name = "Col"
            sq.data_type, sq.blend_type = "RGBA", "MULTIPLY"
            sq.inputs[0].default_value = 1.0 if base == "M_Plant_Green" else 0.0
            nt.links.new(vc.outputs[0], sq.inputs[6])
            nt.links.new(vc.outputs[0], sq.inputs[7])
            nt.links.new(sq.outputs[2], bs.inputs["Base Color"])
        elif base == "M_Plant_Leaf":                         # each leaf's own tint, as in the game
            tx = next(q for q in nt.nodes if q.type == "TEX_IMAGE")
            vc, sp, mr, sl = [nt.nodes.new("ShaderNode" + q) for q in ("VertexColor", "SeparateColor", "MapRange", "VectorMath")]
            vc.layer_name, sl.operation = "Col", "SCALE"
            mr.inputs[3].default_value, mr.inputs[4].default_value = 0.50, 1.12
            nt.links.new(vc.outputs[0], sp.inputs[0])
            nt.links.new(sp.outputs[2], mr.inputs[0])
            nt.links.new(tx.outputs[0], sl.inputs[0])
            nt.links.new(mr.outputs[0], sl.inputs[3])
            nt.links.new(sl.outputs[0], bs.inputs["Base Color"])
        elif base.startswith(("MC_", "M_City_Car")):
            bs.inputs["Base Color"].default_value = (0.25, 0.27, 0.30, 1)
            bs.inputs["Roughness"].default_value = 0.3
    cam = sc.camera
    cam.data.angle = math.radians(90.0)
    cam.data.clip_end = 2000.0
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.cycles.samples = 40
    for name, v in views:
        p, y = math.radians(v[3]), math.radians(v[4])
        d = Vector((math.cos(p) * math.cos(y), -math.cos(p) * math.sin(y), math.sin(p)))
        cam.location = (v[0] / 100, -v[1] / 100, v[2] / 100)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
    print("@@JSON@@" + json.dumps({"placed": n, "views": [v[0] for v in views]}))


if __name__ == "__main__":
    main()
