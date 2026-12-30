"""THE DROP - review sheets of the roof and yard kits, and of a furnished block (Cycles on the graphics card).

  blender -b --factory-startup -P blender/td_roof_preview.py -- kit <roof|yard> <out.png> <columns> <name part> ...
  blender -b --factory-startup -P blender/td_roof_preview.py -- block <out.png> <x> <y> <z> <tx> <ty> <tz> <lens> <radius> [roofs] [yards]
      a view of the city with the layouts on it; Blender metres, everything within radius of the target

Faces seen from behind are magenta: the game would not draw them.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_roof_lib as lib  # noqa: E402

PAL = {1: [(0.20, 0.17, 0.13), (0.26, 0.15, 0.07), (0.075, 0.05, 0.035), (0.15, 0.16, 0.12)], 2: [(0.02, 0.06, 0.035), (0.09, 0.015, 0.015), (0.012, 0.012, 0.013), (0.05, 0.10, 0.16), (0.42, 0.39, 0.30)],
       3: [(0.60, 0.60, 0.58), (0.03, 0.04, 0.09), (0.22, 0.22, 0.23), (0.30, 0.05, 0.05), (0.16, 0.26, 0.36)], 4: [(0.35, 0.03, 0.025), (0.03, 0.09, 0.30), (0.05, 0.20, 0.07), (0.55, 0.38, 0.04), (0.55, 0.54, 0.50)],
       5: [(0.50, 0.49, 0.44), (0.36, 0.37, 0.37), (0.45, 0.42, 0.33), (0.22, 0.23, 0.24)], 6: [(0.34, 0.14, 0.07), (0.40, 0.30, 0.17), (0.06, 0.045, 0.04), (0.24, 0.10, 0.06)],
       7: [(0.03, 0.09, 0.26), (0.04, 0.12, 0.06), (0.24, 0.24, 0.22)], 8: [(0.02, 0.026, 0.03)], 9: [(0.55, 0.38, 0.16)], 10: [(0.10, 0.14, 0.17), (0.25, 0.05, 0.03), (0.30, 0.27, 0.20), (0.05, 0.10, 0.07)]}


def tint(ob, rnd):
    me = ob.data
    ca, u2 = me.color_attributes["Col"], me.uv_layers["UV2"]
    n = len(me.loops)
    c = [0.0] * (4 * n)
    ca.data.foreach_get("color", c)
    g = [0.0] * (2 * n)
    u2.uv.foreach_get("vector", g)
    for i in range(n):
        k = int(round(g[2 * i]))
        if k in PAL:
            p = PAL[k]
            q = p[int((math.sin((rnd * 91.7 + g[2 * i + 1] * 37.3) * 12.9898) * 43758.5453) % 1.0 * len(p)) % len(p)]
            for j in range(3):
                c[4 * i + j] *= q[j]
    ca.data.foreach_set("color", c)


def materials():
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (1, 0, 0.8, 1)
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        n = m.name.split(".")[0]
        if n in ("M_Roof_Prop", "M_Yard_Brick", "M_Yard_Ground"):
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = "Col"
            mul = nt.nodes.new("ShaderNodeMixRGB")
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1.0
            nt.links.new(vc.outputs[0], mul.inputs[1])
            if n == "M_Roof_Prop":
                ao = nt.nodes.new("ShaderNodeMath")
                ao.operation = "MULTIPLY_ADD"
                ao.inputs[1].default_value, ao.inputs[2].default_value = 0.6, 0.4
                nt.links.new(vc.outputs[1], ao.inputs[0])
                nt.links.new(ao.outputs[0], mul.inputs[2])
                uv = nt.nodes.new("ShaderNodeUVMap")
                uv.uv_map = "UV1"
                sep = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(uv.outputs[0], sep.inputs[0])
                nt.links.new(sep.outputs[0], b.inputs["Roughness"])
                nt.links.new(sep.outputs[1], b.inputs["Metallic"])
            elif n == "M_Yard_Brick":
                uv = nt.nodes.new("ShaderNodeUVMap")
                uv.uv_map = "UV0"
                br = nt.nodes.new("ShaderNodeTexBrick")
                br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (0.17, 0.07, 0.045, 1), (0.11, 0.045, 0.03, 1), (0.22, 0.2, 0.17, 1)
                br.inputs["Scale"].default_value = 1.0
                br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 0.225, 0.075, 0.006
                nt.links.new(uv.outputs[0], br.inputs["Vector"])
                nt.links.new(br.outputs[0], mul.inputs[2])
            else:
                mul.inputs[2].default_value = (0.16, 0.15, 0.13, 1)
            nt.links.new(mul.outputs[0], b.inputs["Base Color"])
        else:
            col = {"M_HC_Brick": (0.15, 0.065, 0.045), "M_HC_Plaster": (0.42, 0.40, 0.35), "M_HC_Concrete": (0.22, 0.21, 0.19), "M_City_Slate": (0.075, 0.08, 0.09), "M_City_Window": (0.03, 0.035, 0.04),
                   "M_City_RoofFelt": (0.055, 0.055, 0.053), "M_City_Garden": (0.06, 0.07, 0.03), "M_City_Paving": (0.17, 0.165, 0.155), "M_REF_Asphalt": (0.075, 0.075, 0.073), "M_HC_FramePaint": (0.5, 0.48, 0.4)}.get(n, (0.2, 0.2, 0.2))
            b.inputs["Base Color"].default_value = (*col, 1)
            b.inputs["Roughness"].default_value = 0.8 if n != "M_City_Window" else 0.1


def light(strength=3.2):
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle = strength, 0.01
    s.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
    bpy.context.scene.collection.objects.link(s)
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8


def render(path, cam, size=(1920, 1080), samples=40):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "OPTIX"
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU"
        sc.cycles.denoiser = "OPTIX"
    except Exception as e:  # noqa: no card here, so on the processor
        print("cpu:", e)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def camera(loc, target, lens=50):
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    c.data.lens = lens
    c.data.clip_end = 3000
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(c)
    return c


def kit_sheet(which, path, cols, sel, zrot=-28.0):
    mod = __import__("td_%s_kit" % which)
    names = [n for n in mod.MESHES if not sel or any(s in n for s in sel)]
    x = y = 0.0
    row_h = 0.0
    placed = []
    for i, n in enumerate(names):
        ob = mod.MESHES[n]().build()
        tint(ob, 0.13 + 0.217 * i)
        lo = [min(v.co[a] for v in ob.data.vertices) for a in range(3)]
        hi = [max(v.co[a] for v in ob.data.vertices) for a in range(3)]
        if i % cols == 0 and i:
            y -= row_h + 1.0
            x = row_h = 0.0
        ob.location = (x - lo[0], y - hi[1], -min(lo[2], 0.0) if lo[2] < -0.4 else 0.0)
        x += hi[0] - lo[0] + 0.7
        row_h = max(row_h, hi[1] - lo[1])
        placed.append((n, ob, lo, hi))
    P = [ob.matrix_basis @ Vector((q[0], q[1], q[2])) for n, ob, lo, hi in placed for q in ((lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], lo[2]), (hi[0], lo[1], hi[2]))]
    c = Vector([(min(p[a] for p in P) + max(p[a] for p in P)) / 2 for a in range(3)])
    size = max(max(p.x for p in P) - min(p.x for p in P), (max(p.y for p in P) - min(p.y for p in P)) * 1.2, 1.0)
    g = bpy.data.meshes.new("floor")
    g.from_pydata([(c.x - size * 3, c.y - size * 3, -0.002), (c.x + size * 3, c.y - size * 3, -0.002), (c.x + size * 3, c.y + size * 3, -0.002), (c.x - size * 3, c.y + size * 3, -0.002)], [], [(0, 1, 2, 3)])
    g.materials.append(bpy.data.materials.new("M_City_Floor"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("floor", g))
    materials()
    light()
    d = Vector((math.sin(math.radians(zrot)), -math.cos(math.radians(zrot)), 0.85)).normalized()
    cam = camera(c + d * size * 2.0, c, 62)
    render(path, cam)
    print("@@JSON@@" + json.dumps({"names": names}))


DIMS = None


def block(path, loc, target, lens, radius, layers):
    root = os.path.dirname(HERE)
    want = [n for n in ("roofs", "yards") if n in layers]
    with bpy.data.libraries.load(os.path.join(HERE, "TD_City_LowBank.blend"), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("SM_City_") and not n.endswith("_i") and "_i." not in n]
    city = {o.name: o for o in dst.objects if o is not None and o.type == "MESH"}
    lay = json.load(open(os.path.join(root, "export", "city", "TD_City_Layout.json")))
    n = 0
    sc = bpy.context.scene.collection
    T = Vector(target)
    for key, b in lay["batches"].items():
        o = city.get(b["mesh"])
        if o is None or key.endswith("|far") or b["mesh"] in ("SM_City_Crater", "SM_City_Lamp"):
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            p = Vector((x / 100, -y / 100, z / 100))
            if len(b["items"]) > 1 and (p - T).length > radius:
                continue
            i = bpy.data.objects.new("i", o.data)
            i.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-yaw), 4, "Z") @ Matrix.Diagonal((1, 1, sz, 1))
            sc.objects.link(i)
    kits = [__import__("td_roof_kit"), __import__("td_yard_kit")] if want else []
    made = {}
    for w in want:
        d = json.load(open(os.path.join(root, "export", w, "TD_%s_Placed.json" % w.capitalize())))
        for key, b in d["batches"].items():
            mesh = key.split("|")[0]
            for j, it in enumerate(b["items"]):
                p = Vector((it[0] / 100, -it[1] / 100, it[2] / 100))
                if (p - T).length > radius:
                    continue
                v = (mesh, j % 3)                          # three colourings of each part
                if v not in made:
                    mod = next((m for m in kits if mesh in m.MESHES), None)
                    if mod is None:
                        made[v] = city[mesh].data if mesh in city else None
                    else:
                        ob = mod.MESHES[mesh]().build(bake=False)
                        tint(ob, 0.37 + 0.31 * v[1])
                        made[v] = ob.data
                        bpy.data.objects.remove(ob)
                if made[v] is None:
                    continue
                i = bpy.data.objects.new("r", made[v])
                q = Quaternion((it[6], -it[3], it[4], -it[5])) if len(it) > 5 else Euler((0, 0, math.radians(-it[3]))).to_quaternion()
                s = it[7:10] if len(it) > 5 else (it[4],) * 3
                i.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
                sc.objects.link(i)
                n += 1
    materials()
    light(3.6)
    render(path, camera(loc, target, lens), samples=32)
    print("@@JSON@@" + json.dumps({"placed": n}))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    lib.clear_scene()
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    root = os.path.dirname(HERE)
    if a[0] == "kit":
        kit_sheet(a[1], a[2] if os.path.isabs(a[2]) else os.path.join(root, a[2]), int(a[3]), a[4:])
    else:
        v = [float(q) for q in a[2:10]]
        block(a[1] if os.path.isabs(a[1]) else os.path.join(root, a[1]), v[0:3], v[3:6], v[6], v[7], a[10:])
