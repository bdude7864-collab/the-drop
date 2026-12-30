# ==========================================================================
#  THE DROP  -  mission 1.1: a look at the bridge kit in Blender before it goes into the game (Cycles, on the PC).
#
#      blender -b --factory-startup -P blender/td_bridge_preview.py -- out=review/bridge_p1 [x0=-6 x1=24] [views=start,chord,side] [clay]
#
#  Imports the kit's FBX files, puts them where TD_Bridge_Layout.json says, gives the paint a rough copy of the game's material
#  and renders each view with a head lamp at the camera. Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
EXPORT = os.environ.get("TD_GB_OUT") or os.path.join(BASE, "export", "bridge")
VIEWS = {   # eye, looking at, lens, lamp
    "start": ((8.4, 10.45, 29.15), (8.4, 9.6, 29.05), 18, 1.0), "down": ((8.4, 10.45, 27.6), (9.3, 9.7, 26.2), 18, 1.0), "chord": ((8.4, 10.45, 25.6), (8.1, 9.7, 24.4), 20, 1.0),
    "node": ((9.6, 10.6, 25.5), (12.0, 9.7, 24.8), 24, 1.0), "side": ((6.0, 38.0, 25.0), (9.0, 9.6, 27.5), 35, 60.0), "under": ((8.4, 10.6, 25.4), (3.0, 0.0, 28.4), 18, 4.0),
    "left": ((8.4, 10.45, 26.6), (30.0, 9.0, 26.5), 18, 3.0), "deck": ((5.0, 7.6, 31.9), (9.6, 10.2, 30.4), 20, 4.0), "gear": ((8.4, 7.4, 31.9), (8.4, 9.9, 30.1), 18, 2.5),
    "gusset": ((7.6, 10.55, 25.3), (6.6, 9.7, 24.6), 22, 1.0), "clamp": ((8.75, 10.5, 24.75), (8.75, 9.8, 24.25), 24, 0.7), "deckfar": ((-3.0, 4.0, 31.9), (30.0, 6.0, 30.6), 22, 40.0),
    "lip": ((8.6, 10.75, 29.75), (7.9, 9.95, 29.95), 20, 1.2), "lipwide": ((10.6, 12.3, 29.6), (8.0, 9.9, 29.9), 24, 8.0),
    "tower": ((8.4, 26.0, 31.0), (-63.0, 0.0, 45.0), 24, 300.0), "wide": ((60.0, 70.0, 45.0), (-10.0, 0.0, 35.0), 24, 3000.0), "aft": ((8.4, 10.45, 26.6), (-12.0, 9.0, 26.8), 18, 3.0),
}


def marks(m):
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img("T_GB_Marks", False)
    c = nt.nodes.new("ShaderNodeMath")
    c.operation = 'GREATER_THAN'
    c.inputs[1].default_value = 0.42
    nt.links.new(t.outputs[1], c.inputs[0])
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    nt.links.new(c.outputs[0], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.9


def arg(argv, key, default):
    return next((a[len(key) + 1:] for a in argv if a.startswith(key + "=")), default)


def img(name, data):
    im = bpy.data.images.load(os.path.join(EXPORT, name + ".png"), check_existing=True)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return im


def paint(m, clay):
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Roughness"].default_value = 0.6
    if clay:
        b.inputs["Base Color"].default_value = (0.18, 0.18, 0.18, 1)
        return
    N, L = nt.nodes, nt.links
    uv = N.new("ShaderNodeUVMap")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / 1.2, 1 / 1.2, 1)
    L.new(uv.outputs[0], mp.inputs[0])

    def t(name, data):
        n = N.new("ShaderNodeTexImage")
        n.image = img(name, data)
        L.new(mp.outputs[0], n.inputs[0])
        return n
    pc, rc, fl = t("T_GB_Paint_BC", False), t("T_GB_Rust_BC", False), t("T_GB_Flake", True)
    vc = N.new("ShaderNodeVertexColor")
    sep, sf = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeSeparateColor")
    L.new(vc.outputs[0], sep.inputs[0])
    L.new(fl.outputs[0], sf.inputs[0])
    no = N.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 1.2
    ad = N.new("ShaderNodeMath")
    ad.operation = 'MULTIPLY_ADD'
    L.new(no.outputs[0], ad.inputs[0])
    ad.inputs[1].default_value = 1.25                 # the broad patches make the painted rust better or worse, as in the game
    ad.inputs[2].default_value = 0.42
    g = N.new("ShaderNodeMath")
    g.operation = 'MULTIPLY'
    L.new(ad.outputs[0], g.inputs[0])
    L.new(sep.outputs[0], g.inputs[1])
    lt = N.new("ShaderNodeMath")
    lt.operation = 'LESS_THAN'
    L.new(sf.outputs[2], lt.inputs[0])
    L.new(g.outputs[0], lt.inputs[1])
    mx = N.new("ShaderNodeMixRGB")
    L.new(lt.outputs[0], mx.inputs[0])
    L.new(pc.outputs[0], mx.inputs[1])
    L.new(rc.outputs[0], mx.inputs[2])
    dirt = N.new("ShaderNodeMixRGB")
    L.new(sep.outputs[1], dirt.inputs[0])
    L.new(mx.outputs[0], dirt.inputs[1])
    dirt.inputs[2].default_value = (0.04, 0.035, 0.028, 1)
    we = N.new("ShaderNodeMixRGB")
    L.new(sep.outputs[2], we.inputs[0])
    L.new(dirt.outputs[0], we.inputs[1])
    we.inputs[2].default_value = (0.12, 0.048, 0.018, 1)
    ao = N.new("ShaderNodeMixRGB")
    ao.blend_type = 'MULTIPLY'
    ao.inputs[0].default_value = 0.6
    L.new(we.outputs[0], ao.inputs[1])
    L.new(vc.outputs[1], ao.inputs[2])
    L.new(ao.outputs[0], b.inputs["Base Color"])


COL = {"M_GB_Concrete": (0.26, 0.25, 0.23), "M_GB_Galv": (0.42, 0.43, 0.43), "M_GB_Timber": (0.13, 0.095, 0.06), "M_GB_Twig": (0.06, 0.042, 0.026), "M_GB_Lime": (0.45, 0.43, 0.38),
       "M_GB_Drop": (0.02, 0.02, 0.02), "M_GB_Asphalt": (0.05, 0.05, 0.05), "M_GB_Stone": (0.16, 0.15, 0.13), "M_GB_Cable": (0.10, 0.11, 0.10), "M_GB_Rubber": (0.02, 0.02, 0.02),
       "M_GB_Sheet": (0.4, 0.4, 0.38), "M_GB_LampGlass": (1, 0.5, 0.1), "M_GB_Orange": (0.6, 0.12, 0.015), "M_GB_Webbing": (0.4, 0.04, 0.03), "M_GB_Line": (0.5, 0.49, 0.44)}


def main(argv):
    out = arg(argv, "out", "review/bridge_p")
    out = out if os.path.isabs(out) else os.path.join(BASE, out)
    x0, x1 = float(arg(argv, "x0", "-6")), float(arg(argv, "x1", "24"))
    clay = "clay" in argv
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    with open(os.path.join(EXPORT, "TD_Bridge_Layout.json")) as fh:
        batches = json.load(fh)["batches"]
    solo = arg(argv, "solo", "")                      # one piece by itself, seen from two corners
    if solo:
        batches = {solo: [[0, 0, 0, 0, 0, 1]]}
        x0, x1 = -1.0, 1.0
    n = 0
    for name, items in batches.items():
        items = [i for i in items if x0 - 0.01 <= i[0] - (6 if i[3] == 180 else 0) < x1]
        fbx = os.path.join(EXPORT, name + ".fbx")
        if not items or not os.path.exists(fbx):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fbx)
        src = next(o for o in bpy.data.objects if o not in before)
        me = src.data
        me.transform(src.matrix_world)
        for (x, y, z, yaw, pitch, sz) in items:
            o = bpy.data.objects.new(name, me)
            o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-pitch), 4, 'Y') @ Matrix.Diagonal((1, 1, sz, 1))
            sc.collection.objects.link(o)
            n += 1
        bpy.data.objects.remove(src)
    for m in bpy.data.materials:
        base = m.name.split(".")[0]
        if base == "M_GB_Paint":
            paint(m, clay)
        elif base == "M_GB_Marks":
            marks(m)
        elif m.node_tree:
            b = next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
            if b:
                b.inputs["Base Color"].default_value = (*COL.get(base, (0.2, 0.2, 0.2)), 1)
                b.inputs["Roughness"].default_value = 0.05 if base == "M_GB_Drop" else 0.75
    w = bpy.data.worlds.new("W")
    sc.world = w
    bg = next(q for q in w.node_tree.nodes if q.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.02, 0.022, 0.028, 1)
    bg.inputs[1].default_value = 1.0
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'
        pr.get_devices()
        for dv in pr.devices:
            dv.use = dv.type != 'CPU'
        sc.cycles.device = 'GPU'
    except Exception as e:  # noqa
        print("cpu", e)
    sc.cycles.samples = int(arg(argv, "samples", "48"))
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = 0.02
    cam.data.clip_end = 2000
    ld = bpy.data.lights.new("Lamp", 'SPOT')
    ld.spot_size, ld.spot_blend, ld.shadow_soft_size = math.radians(76), 0.75, 0.015
    lamp = bpy.data.objects.new("Lamp", ld)
    sc.collection.objects.link(lamp)
    files = []
    views = arg(argv, "views", "start,chord,node,side").split(",")
    if solo:
        co = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' for c in o.bound_box]
        lo, hi = Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])
        mid, d = (lo + hi) / 2, (hi - lo).length
        VIEWS["solo1"] = (tuple(mid + Vector((0.55, -0.85, 0.42)) * d), tuple(mid), 40, 8.0 * d * d / 25)
        VIEWS["solo2"] = (tuple(mid + Vector((-0.75, 0.75, 0.25)) * d), tuple(mid), 40, 8.0 * d * d / 25)
        views = ["solo1", "solo2"]
        bg.inputs[0].default_value = (0.2, 0.21, 0.23, 1)
    for v in views:
        eye, to, lens, k = VIEWS[v]
        q = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.location, cam.rotation_euler, cam.data.lens = eye, q, lens
        lamp.location, lamp.rotation_euler = Vector(eye) + Vector((0, 0, 0.09)), q
        ld.energy = 5.0 * k
        sc.view_settings.exposure = float(arg(argv, "ev", "0"))
        sc.render.filepath = out + "_" + v + ".png"
        bpy.ops.render.render(write_still=True)
        files.append(sc.render.filepath)
    print("@@JSON@@" + json.dumps({"instances": n, "files": files}))


main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
