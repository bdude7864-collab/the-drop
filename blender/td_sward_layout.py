"""THE DROP - where every square metre of the estate's grass lies (td_plants_weeds.py's Sward meshes, and what grows or lies along the lawns).

    blender -b --factory-startup -P blender/td_sward_layout.py            ->  export/plants/TD_Sward_Layout.json, TD_Sag.json

What goes where is unreal/Python/td_ue_plants.py's sward_items(); this script puts it on the ground. The ground round the hole is broken and
tilted (export/rim, made by td_rim_ground.py in the city's own coordinates), so each thing is dropped on those meshes: grass stays only on faces
of M_Rim_Grass, thins out where the mesh says that people walk (red of the vertex colour), and leans with the piece of lawn it stands on.
Then td_ue_plants.py with TD_PLANTS_ONLY=sward places it. Run this again when the rim's meshes or the rules change.

TD_Sag.json says how far the road and the pavement have sunk towards the hole (up to 22 cm): td_ue_plants.py lowers by it the leaves and weeds that
it lays on road and pavement, which would otherwise hang in the air there.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = os.environ.get("TD_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIM = os.path.join(ROOT, "export", "rim")
OUT = os.path.join(ROOT, "export", "plants", "TD_Sward_Layout.json")
sys.path.insert(0, os.path.join(ROOT, "unreal", "Python"))
os.environ["TD_PLANTS_NO_RUN"] = "1"
import td_ue_plants as pl  # noqa: E402

GRASSY = ("Sward", "LeavesFew", "GrassKerb", "Dandelion")


def lowbank():
    """td_city_lowbank.py's functions. It has no guard: imported as it is, it builds and exports the whole city, so its last line stays out."""
    path = os.path.join(ROOT, "blender", "td_city_lowbank.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read().replace("\r\n", "\n")
    ns = {"__name__": "td_city_lowbank_lib", "__file__": path}
    exec(compile(src[:src.rindex("\nmain()")], path, "exec"), ns)
    return ns


def sag(tree):
    """Heights of the road (td_city_lowbank.ground_z) and of the pavement in front of the hole (export/rim/SM_Rim_Paving), each metre; cm."""
    ground_z = lowbank()["ground_z"]
    x0, y0, step, n = 900, -10200, 100, 143
    road, pave = [], []
    for j in range(n):
        for i in range(n):
            x, y = x0 + step * i, y0 + step * j
            road.append(round(100.0 * ground_z(x / 100.0, -y / 100.0), 1))
            p, nn, _f, _d = tree.ray_cast(Vector((x / 100.0, -y / 100.0, 3.0)), Vector((0, 0, -1)), 4.0)
            pave.append(round(100.0 * p.z, 1) if p is not None and nn.z > 0.8 else None)
    with open(os.path.join(ROOT, "export", "plants", "TD_Sag.json"), "w") as fh:
        json.dump({"note": "THE DROP: heights of road and pavement round the hole, cm. Made by blender/td_sward_layout.py", "x0": x0, "y0": y0, "step": step, "n": n, "road": road, "pave": pave}, fh)
    print("[sward] road %.1f .. %.1f cm; pavement known at %d places" % (min(road), max(road), sum(q is not None for q in pave)))


def ground(prefixes=("SM_Rim_Estate_", "SM_Rim_Edge_")):
    """The broken ground's faces in metres: a tree to drop things on, each face's material and how trodden it is."""
    verts, faces, mats, reds = [], [], [], []
    for n in sorted(os.listdir(RIM)):
        if not (n.startswith(prefixes) and n.endswith(".fbx")):
            continue
        old = set(bpy.data.objects)
        if hasattr(bpy.ops.import_scene, "fbx"):
            bpy.ops.import_scene.fbx(filepath=os.path.join(RIM, n), use_anim=False, colors_type='LINEAR')
        else:
            bpy.ops.wm.fbx_import(filepath=os.path.join(RIM, n))
        bpy.context.view_layer.update()
        for ob in [o for o in bpy.data.objects if o not in old]:
            if ob.type == 'MESH' and not ob.name.startswith("UCX"):
                me, M, i0 = ob.data, ob.matrix_world.copy(), len(verts)
                verts.extend(M @ v.co for v in me.vertices)
                names = [m.name.split(".")[0] if m else "" for m in me.materials]
                ca = me.color_attributes[0] if len(me.color_attributes) else None
                corner = ca is not None and ca.domain == 'CORNER'
                for p in me.polygons:
                    faces.append([i0 + i for i in p.vertices])
                    mats.append(names[p.material_index] if names else "")
                    reds.append(0.0 if ca is None else sum(ca.data[k].color[0] for k in (p.loop_indices if corner else p.vertices)) / len(p.vertices))
            bpy.data.objects.remove(ob, do_unlink=True)
    print("[sward] ground: %d faces, %s" % (len(faces), {m: mats.count(m) for m in sorted(set(mats))}))
    return BVHTree.FromPolygons(verts, faces), mats, reds


def main():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    sag(ground(("SM_Rim_Paving",))[0])
    tree, mats, reds = ground()
    hit = lambda x, y: tree.ray_cast(Vector((x / 100.0, -y / 100.0, 6.0)), Vector((0, 0, -1)), 12.0)       # noqa: E731
    out, count = {}, {"placed": 0, "not grass": 0, "bare": 0, "no ground": 0, "steep": 0}
    for name, qs in pl.sward_items(random.Random(pl.SEED + 3)).items():
        if name.startswith("RimKerb"):                                                                  # stones know their own height
            out[name] = [[round(v, 3) for v in q] for q in qs]
            count["placed"] += len(qs)
            continue
        grassy = name.startswith(GRASSY)
        for (x, y, z, pitch, roll, yaw, sx, sy, sz) in qs:
            p, n, f, _d = hit(x, y)
            if p is None:
                count["no ground"] += 1
                if grassy:
                    continue
                out.setdefault(name, []).append([round(v, 3) for v in (x, y, z, 0.0, 0.0, yaw, sx, sy, sz)])
                continue
            if grassy and mats[f] != "M_Rim_Grass":
                count["not grass"] += 1
                continue
            if name.startswith("Sward"):
                trod = min(1.0, reds[f] * 1.25)
                if trod > 0.62:
                    count["bare"] += 1
                    continue
                if trod > 0.22 and name != "SwardLong":
                    name_ = "SwardThin"
                else:
                    name_ = name
                r = 35 if min(sx, sy) > 0.45 else 8                                                    # a tuft at a post or a path's edge is small
                pts = [hit(x + a, y + b)[0] for a, b in ((-r, 0), (r, 0), (0, -r), (0, r))]
                if any(q is None for q in pts) or max(abs(q.z - p.z) for q in pts) > 0.16:             # over a crack or the edge of a plate
                    count["steep"] += 1
                    continue
                gx, gy = (pts[1].z - pts[0].z) / (0.02 * r), (pts[3].z - pts[2].z) / (0.02 * r)
                if r < 35:                                                                             # and beside the step to the path it stands on the lawn
                    gx, gy = 0.0, 0.0
                a, c, s = math.radians(yaw), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                pitch, roll = math.degrees(math.atan(gx * c + gy * s)), -math.degrees(math.atan(-gx * s + gy * c))
                zz = 100.0 * (p.z + sum(q.z for q in pts)) / 5.0 - 0.2 if r == 35 else 100.0 * p.z - 0.4
            elif name == "LeavesFew":                                                                  # two metres of them: none over the hole, and on the slope that lies there
                r = 80.0 * max(sx, sy)
                at = [(0.0, 0.0)] + [(q * r * math.cos(k * math.pi / 4), q * r * math.sin(k * math.pi / 4)) for q in (0.5, 1.0) for k in range(8)]
                pts = [hit(x + a, y + b)[0] for a, b in at]
                if any(q is None for q in pts):
                    count["over the hole"] = count.get("over the hole", 0) + 1
                    continue
                A = np.array([(a / 100.0, b / 100.0, 1.0) for a, b in at])
                h = np.array([q.z for q in pts])
                gx, gy, mid = np.linalg.lstsq(A, h, rcond=None)[0]
                if np.abs(A @ (gx, gy, mid) - h).max() > 0.10:                                          # over a crack or the edge of a plate
                    count["steep"] += 1
                    continue
                a, c, s = math.radians(yaw), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                pitch, roll = math.degrees(math.atan(gx * c + gy * s)), -math.degrees(math.atan(-gx * s + gy * c))
                name_, zz = name, 100.0 * mid + 1.2
            else:
                name_, zz = name, 100.0 * p.z + (0.4 if name.startswith("LeavesWall") else -0.3)
            out.setdefault(name_, []).append([round(v, 3) for v in (x, y, zz, pitch, roll, yaw, sx, sy, sz)])
            count["placed"] += 1
    with open(OUT, "w") as fh:
        json.dump({"note": "THE DROP: the estate's lawns, blade by blade; Unreal cm: [x, y, z, pitch, roll, yaw, sx, sy, sz]. Made by blender/td_sward_layout.py", "items": out}, fh)
    zs = [q[2] for v in out.values() for q in v]
    print("[sward]", count, {k: len(v) for k, v in sorted(out.items())}, "z %.1f .. %.1f" % (min(zs), max(zs)))
    print("@@JSON@@" + json.dumps(count))


main()
