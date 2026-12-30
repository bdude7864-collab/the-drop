"""THE DROP - pictures of the shop and house dressings on their buildings, to judge shapes before Unreal. Headless:

    blender -b --factory-startup -P blender/td_front_preview.py -- <out tag> SM_Front_Shops_A,SM_Front_Houses4_B ...

Each mesh stands on its own plain building from td_city_lowbank.py; two pictures each, from across the street and from the
pavement, go to review/q/<out tag>_<n>_front.png and _walk.png. The materials here are stand-ins (vertex colours and the
atlases); the game's own are in unreal/Python/td_ue_fronts.py.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_FRONTS_NO_RUN"] = "1"
import td_front_houses as houses  # noqa: E402
import td_front_kit as K  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
tag, names = args[0], args[1].split(",")
OUT = os.path.join(K.BASE, "review", "q")
src = open(os.path.join(HERE, "td_city_lowbank.py"), encoding="utf-8").read().split("\ndef main():")[0]
LB = {"__name__": "lowbank", "__file__": os.path.join(HERE, "td_city_lowbank.py")}
exec(compile(src, "td_city_lowbank", "exec"), LB)
BUILD = {"SM_City_ShopRow4": lambda: LB["shops"]("b4", 4, seed=31), "SM_City_ShopRow3": lambda: LB["shops"]("b3", 3, st=4, wall="M_HC_Plaster", seed=32),
         "SM_City_ShopCorner": lambda: LB["shops"]("bc", 2, D=12.0, corner=True, seed=33), "SM_City_Terrace4": lambda: LB["terrace"]("t4", 4, seed=21),
         "SM_City_Terrace5": lambda: LB["terrace"]("t5", 5, seed=23), "SM_City_Terrace6": lambda: LB["terrace"]("t6", 6, seed=22),
         "SM_City_Terrace3R": lambda: LB["terrace"]("t3", 3, hw=6.0, st=3, D=10.0, wall="M_HC_Plaster", seed=24)}


def material(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.6
    fin = b.outputs[0]
    flat = {K.GLASS: (0.03, 0.035, 0.04), K.WINDOW: (0.03, 0.035, 0.04), K.WALL: (0.20, 0.085, 0.058), "BODY": (0.20, 0.085, 0.058), "STUCCO": (0.45, 0.42, 0.35)}
    if n in (K.PAINT, K.WALL):
        a, mu = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeVectorMath")
        a.attribute_name, mu.operation = "Col", 'MULTIPLY'
        nt.links.new(a.outputs["Color"], mu.inputs[0])
        nt.links.new(a.outputs["Color"], mu.inputs[1])
        if n == K.WALL:
            mx = nt.nodes.new("ShaderNodeVectorMath")
            mx.operation = 'MAXIMUM'
            mx.inputs[1].default_value = flat[K.WALL]
            nt.links.new(mu.outputs[0], mx.inputs[0])
            mu = mx
        nt.links.new(mu.outputs[0], b.inputs["Base Color"])
    elif n in (K.SIGNS, K.PRINTS):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(K.OUT, "T_Front_Signs.png" if n == K.SIGNS else "T_Front_Prints.png"), check_existing=True)
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if n == K.PRINTS:
            tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(t.outputs[1], mx.inputs[0])
            nt.links.new(tr.outputs[0], mx.inputs[1])
            nt.links.new(fin, mx.inputs[2])
            fin = mx.outputs[0]
    else:
        b.inputs["Base Color"].default_value = flat.get(n, (0.36, 0.34, 0.30)) + (1.0,)
        if n in (K.GLASS, K.WINDOW):
            b.inputs["Roughness"].default_value = 0.05
    nt.links.new(fin, o.inputs[0])
    return m


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for n in (K.PAINT, K.SIGNS, K.PRINTS, K.GLASS, K.WALL, K.STONE, K.WINDOW, K.GALV, "BODY", "STUCCO"):
    material(n)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for dv in prefs.devices:
        dv.use = dv.type == 'OPTIX'
    sc.cycles.device = 'GPU'
except Exception as e:  # noqa
    print("[preview] on the CPU:", e)
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 48, True, 4
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'
s = bpy.data.lights.new("s", 'SUN')
s.energy, s.angle = 4.0, 0.01
so = bpy.data.objects.new("s", s)
so.rotation_euler = (math.radians(48), 0, math.radians(-38))
sc.collection.objects.link(so)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.6, 0.85, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
g = bpy.data.meshes.new("g")
g.from_pydata([(-60, -14, 0), (60, -14, 0), (60, -3, 0), (-60, -3, 0), (-60, -3, .15), (60, -3, .15), (60, 0, .15), (-60, 0, .15)], [], [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 5, 4)])
g.materials.append(bpy.data.materials[K.STONE])
sc.collection.objects.link(bpy.data.objects.new("g", g))
cd = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cd)
sc.collection.objects.link(co)
sc.camera = co


def shoot(path, loc, tgt, lens):
    cd.lens = lens
    co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("[preview]", path)


for k, (mb, base, at) in enumerate(K.build_shops(names) + houses.build(names)):
    ob, hulls = K.mesh_object(mb)
    for q in hulls:
        bpy.data.objects.remove(q, do_unlink=True)
    if base not in BUILD:                                            # a thing that stands on its own
        ob.location.z = K.PAVE
        ob.location.y = -1.0
        shoot(os.path.join(OUT, "%s_%s_front.png" % (tag, mb.name)), (1.5, -4.2, 1.7), (0, -1, 1.3), 30)
        bpy.data.objects.remove(ob, do_unlink=True)
        continue
    bo = LB["mesh_object"](BUILD[base](), sc.collection)
    for i, m in enumerate(bo.data.materials):
        bo.data.materials[i] = bpy.data.materials["BODY" if "Brick" in m.name else "STUCCO" if "Plaster" in m.name else K.WINDOW if "Window" in m.name else K.STONE]
    L = max(v.x for v in mb.v)
    shoot(os.path.join(OUT, "%s_%s_front.png" % (tag, mb.name)), (0, -13.5, 1.7), (0, 0, 4.2), 18 if L > 10 else 22)
    shoot(os.path.join(OUT, "%s_%s_walk.png" % (tag, mb.name)), (-L + 0.4, -3.1, 1.7), (-L + 6.5, 0, 1.9), 24)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.objects.remove(bo, do_unlink=True)
