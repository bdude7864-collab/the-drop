# THE DROP - looks at the hanging block's flats in Blender before anything goes into the engine: imports the exported
# meshes, puts them where TD_Home_Layout.json says, dresses them in stand-ins for the engine's materials and renders.
#   blender -b --factory-startup -P blender/td_home_look.py -- <out folder> <name:x,y,z,pitch,yaw[,fov]> [...]
# Views are in the level's own numbers (Unreal cm and degrees), so the same view can be asked of the game.
# Put the word all before the views to build and export the kit and the flats first.
#   blender -b --factory-startup -P blender/td_home_look.py -- <out folder> kit0      -> the kit in rows, forty a page
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import td_home_data as D  # noqa: E402

ROOT = os.path.dirname(HERE)
HOME = os.path.join(ROOT, "export", "home")
TEX = os.path.join(HOME, "tex")
HC = os.path.join(ROOT, "export", "HalloranCourt")


def lin(h):
    h = h.lstrip("#")
    return tuple(((int(h[i:i + 2], 16) / 255.0 + 0.055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (0, 2, 4))


def image(name, data=False):
    p = os.path.join(TEX, name + ".png")
    im = bpy.data.images.get(name) or bpy.data.images.load(p)
    im.name = name
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im


class N:
    def __init__(self, m):
        m.use_nodes = True
        self.nt = m.node_tree
        self.nt.nodes.clear()
        o = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self.b = self.nt.nodes.new("ShaderNodeBsdfPrincipled")
        self.nt.links.new(self.b.outputs[0], o.inputs[0])

    def n(self, kind, **kw):
        x = self.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def put(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, s)
        elif s.type == 'RGBA':
            s.default_value = (*v[:3], 1.0)
        else:
            s.default_value = v

    def mix(self, f, a, b, mode='MIX'):
        x = self.n("ShaderNodeMix", data_type='RGBA', blend_type=mode)
        self.put(x.inputs[0], f)
        self.put(x.inputs[6], a)
        self.put(x.inputs[7], b)
        return x.outputs[2]

    def m(self, op, a, b=0.0, clamp=False):
        x = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        return x.outputs[0]

    def tex(self, name, uv, s, data=False):
        x = self.n("ShaderNodeTexImage", image=image(name, data))
        if s:
            mp = self.n("ShaderNodeMapping")
            su, sv = s if isinstance(s, tuple) else (s, s)
            mp.inputs["Scale"].default_value = (1.0 / su, 1.0 / sv, 1.0)
            self.nt.links.new(uv, mp.inputs[0])
            uv = mp.outputs[0]
        self.nt.links.new(uv, x.inputs[0])
        return x.outputs[0]


def surface(name, d):
    m = bpy.data.materials.new(name + "_look")
    g = N(m)
    uv = g.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    t = g.tex("T_Home_%s_BC" % d["t"], uv, d["s"])
    rnd = g.n("ShaderNodeObjectInfo").outputs["Random"]
    tint = g.mix(rnd, lin(d["c"]), lin(d.get("c2", d["c"])))
    base = g.mix(1.0, tint, g.mix(d.get("k", 1.0), (1, 1, 1), t), 'MULTIPLY')
    vc = g.n("ShaderNodeVertexColor", layer_name="Col")
    sep = g.n("ShaderNodeSeparateColor")
    g.nt.links.new(vc.outputs[0], sep.inputs[0])
    gr = g.n("ShaderNodeSeparateColor")
    g.put(gr.inputs[0], g.tex("T_Home_Grunge_M", uv, 1.7, True))
    ao = g.m('MULTIPLY', g.m('SUBTRACT', 1.0, sep.outputs[0]), 1.5 * d.get("d", 0.7), True)
    dirt = g.m('MULTIPLY', g.m('ADD', ao, g.m('MULTIPLY', g.m('SUBTRACT', gr.outputs[0], 0.45), 0.9 * d.get("d", 0.7))), 1.0, True)
    base = g.mix(dirt, base, g.mix(1.0, base, (0.30, 0.24, 0.17), 'MULTIPLY'))
    if "e" in d:
        e = g.m('MULTIPLY', g.m('MULTIPLY', sep.outputs[1], g.m('MULTIPLY', g.m('SUBTRACT', gr.outputs[2], 0.46), 7.0, True)), d["e"][1], True)
        base = g.mix(e, base, lin(d["e"][0]))
    nz = g.n("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.n("ShaderNodeNewGeometry").outputs["Normal"], nz.inputs[0])
    dust = g.m('MULTIPLY', g.m('MULTIPLY', g.m('SUBTRACT', nz.outputs[2], 0.35), 1.7, True), g.m('MULTIPLY', gr.outputs[0], 1.1 * d.get("u", 0.8)), True)
    base = g.mix(dust, base, (0.52, 0.49, 0.44))
    g.put(g.b.inputs["Base Color"], base)
    g.put(g.b.inputs["Roughness"], g.m('ADD', d["r"], g.m('MULTIPLY', dust, 0.6), True))
    g.put(g.b.inputs["Metallic"], g.m('MULTIPLY', d.get("m", 0.0), g.m('SUBTRACT', 1.0, dust)))
    if "n" in d:
        nm = g.n("ShaderNodeNormalMap", uv_map="UVMap")
        g.put(nm.inputs[1], g.tex("T_Home_%s_N" % d["n"], uv, d["s"], True))
        g.put(g.b.inputs["Normal"], nm.outputs[0])
    return m


def lining(name, d):
    m = bpy.data.materials.new(name + "_look")
    g = N(m)
    uv = g.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    s = d.get("s", 0.53)
    t = g.mix(1.0, g.tex("T_Home_%s_BC" % d["t"], uv, s), lin(d.get("c", "#ffffff")), 'MULTIPLY')
    vc = g.n("ShaderNodeSeparateColor")
    g.nt.links.new(g.n("ShaderNodeVertexColor", layer_name="Col").outputs[0], vc.inputs[0])
    w = g.n("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.n("ShaderNodeUVMap", uv_map="Wear").outputs[0], w.inputs[0])
    gr = g.n("ShaderNodeSeparateColor")
    g.put(gr.inputs[0], g.tex("T_Home_Grunge_M", uv, 2.1, True))
    g2 = g.n("ShaderNodeSeparateColor")
    g.put(g2.inputs[0], g.tex("T_Home_Grunge_M", uv, 0.6, True))
    old = g.mix(1.0, t, g.mix(1.0, lin(d.get("f", "#ffffff")), (0.86, 0.86, 0.86), 'MULTIPLY'), 'MULTIPLY')
    base = g.mix(vc.outputs[0], old, g.mix(1.0, t, (1.06, 1.05, 1.03), 'MULTIPLY'))
    soot = g.m('MULTIPLY', vc.outputs[1], g.m('ADD', 0.45, gr.outputs[0]), True)
    base = g.mix(soot, base, g.mix(1.0, base, (0.17, 0.145, 0.12), 'MULTIPLY'))
    d0 = g.m('ADD', vc.outputs[2], g.m('MULTIPLY', g.m('SUBTRACT', gr.outputs[0], 0.5), 0.5))
    wet = g.m('MULTIPLY', g.m('SUBTRACT', d0, 0.42), 9.0, True)
    ring = g.m('SUBTRACT', 1.0, g.m('MULTIPLY', g.m('ABSOLUTE', g.m('SUBTRACT', d0, 0.46)), 13.0), True)
    base = g.mix(wet, base, g.mix(1.0, base, (0.66, 0.54, 0.36), 'MULTIPLY'))
    base = g.mix(g.m('MULTIPLY', ring, 0.75), base, (0.16, 0.09, 0.035))
    k0 = g.m('ADD', w.outputs[0], g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', gr.outputs[0], 0.5), 0.9), g.m('MULTIPLY', g.m('SUBTRACT', g2.outputs[2], 0.5), 0.35)))
    torn = g.m('MULTIPLY', g.m('SUBTRACT', k0, 0.62), 16.0, True)
    lip = g.m('SUBTRACT', 1.0, g.m('MULTIPLY', g.m('ABSOLUTE', g.m('SUBTRACT', k0, 0.62)), 22.0), True)
    raw = g.mix(1.0, g.tex("T_Home_Plaster_BC", uv, 1.3), (0.84, 0.81, 0.76), 'MULTIPLY')
    base = g.mix(torn, base, raw)
    base = g.mix(g.m('MULTIPLY', lip, 0.8), base, (0.72, 0.69, 0.62))
    dust = g.m('MULTIPLY', w.outputs[1], g.m('ADD', 0.35, g.m('MULTIPLY', gr.outputs[0], 1.0)), True)
    base = g.mix(dust, base, (0.52, 0.49, 0.44))
    g.put(g.b.inputs["Base Color"], base)
    r = d.get("g", 0.82)
    g.put(g.b.inputs["Roughness"], g.m('ADD', r, g.m('MULTIPLY', g.m('MAXIMUM', dust, torn), 0.9 - r), True))
    if "n" in d:
        nm = g.n("ShaderNodeNormalMap", uv_map="UVMap")
        g.put(nm.inputs[1], g.tex("T_Home_%s_N" % d["n"], uv, s, True))
        g.put(g.b.inputs["Normal"], nm.outputs[0])
    return m


MATS = {}


def mat(name):
    name = name.split(".")[0]
    if name not in MATS:
        if name in D.MATERIALS:
            MATS[name] = surface(name, D.MATERIALS[name])
        elif name in D.LININGS:
            MATS[name] = lining(name, D.LININGS[name])
        else:
            m = bpy.data.materials.new(name + "_look")
            c = {"M_HC_Brick": (0.34, 0.13, 0.08), "M_HC_Concrete": (0.36, 0.35, 0.32), "M_HC_Plaster": (0.55, 0.52, 0.45), "M_HC_BrokenCore": (0.4, 0.35, 0.3), "M_HC_Rebar": (0.2, 0.1, 0.05),
                 "M_HC_FramePaint": (0.7, 0.68, 0.6), "M_HC_SteelPaint": (0.03, 0.05, 0.04)}.get(name, (0.5, 0.0, 0.5))
            g = N(m)
            g.b.inputs["Base Color"].default_value = (*c, 1)
            g.b.inputs["Roughness"].default_value = 0.9
            if name == "M_HC_Glass":
                g.b.inputs["Base Color"].default_value = (0.8, 0.9, 0.85, 1)
                g.b.inputs["Transmission Weight"].default_value = 1.0
                g.b.inputs["Roughness"].default_value = 0.02
            MATS[name] = m
    return MATS[name]


MESHES = {}


def mesh(folder, name):
    if name not in MESHES:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, name + ".fbx"), colors_type='LINEAR')
        new = [o for o in bpy.data.objects if o not in before]
        me = None
        for o in new:
            if o.type == 'MESH' and not o.name.startswith("UCX"):
                me = o.data
                me.transform(o.matrix_world)
        for o in new:
            bpy.data.objects.remove(o)
        names = [m.name if m else "" for m in me.materials]
        MESHES[name] = (me, names)
        for i, n in enumerate(names):
            me.materials[i] = mat(n)
    return MESHES[name]


def add(folder, name, M, swap=None, base=None):
    me, names = mesh(folder, base or name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = M
    if swap:
        for i, n in enumerate(names):
            k = swap.get(n.split(".")[0])
            if k:
                ob.material_slots[i].link = 'OBJECT'
                ob.material_slots[i].material = mat(k)
    return ob


def world(strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.56, 0.80, 1)
    bg.inputs[1].default_value = strength


def sun(d, energy):
    s = bpy.data.lights.new("sun", 'SUN')
    s.energy, s.angle = energy, 0.01
    s.color = (1.0, 0.93, 0.82)
    ob = bpy.data.objects.new("sun", s)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(Vector(d))


def render(path, eye, look, fov, w=1280, h=720, samples=32):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("cam")
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.render.engine = 'CYCLES'
        pr = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = t
                pr.get_devices()
                for dv in pr.devices:
                    dv.use = dv.type == t
                sc.cycles.device = 'GPU'
                break
            except Exception:  # noqa
                pass
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 6
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.exposure = 1.1
    cam.data.angle = math.radians(fov)
    cam.data.clip_start = 0.05
    cam.location = eye
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = Vector(look).to_track_quat('-Z', 'Y')
    sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    bpy.ops.render.render(write_still=True)


def block():
    """The leaning block with the flats in it, its street corner at the origin."""
    X = Matrix.Rotation(math.radians(-10.0), 4, "X")
    with open(os.path.join(HC, "HC_Hanging_layout.json")) as f:
        for i in json.load(f)["instances"]:
            if "Rubble" in i["piece"] or "Balcony" == i["piece"][-7:]:
                continue
            M = Matrix.Translation(i["local_m"]) @ Matrix.Rotation(math.radians(i.get("rot_z_deg", 0)), 4, "Z")
            add(HC, i["piece"], X @ M)
    with open(os.path.join(HOME, "TD_Home_Layout.json")) as f:
        lay = json.load(f)
    for i in lay["items"] + lay["actors"]:
        s = i.get("s", 1.0)
        s = s if isinstance(s, list) else [s] * 3
        M = Matrix.Translation(i["p"]) @ Quaternion(i["q"]).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1.0))
        fin = lay["finishes"].get(i["mesh"])
        add(HOME, i["mesh"], X @ M, fin["swap"] if fin else None, fin["base"] if fin else None)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    out = a[0] if os.path.isabs(a[0]) else os.path.join(ROOT, a[0])
    os.makedirs(out, exist_ok=True)
    if a[1] == "all":                          # build and export everything first, in the same run
        import td_home_kit
        import td_home_rooms
        td_home_kit.export_all()
        td_home_rooms.build([0, 1, 2, 3, 4, 5])
        a.pop(1)
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        for m in list(bpy.data.materials):
            bpy.data.materials.remove(m)
    world(1.5)
    if a[1].startswith("kit"):
        sun((0.5, 0.6, -0.8), 2.5)
        names = sorted(n[:-4] for n in os.listdir(HOME) if n.startswith("SM_Home_") and n.endswith(".fbx") and not n.startswith(("SM_Home_Flat", "SM_Home_Wall_Cross", "SM_Home_Wall_ns", "SM_Home_Wall_Part", "SM_Home_SlabEdge")))
        page = int(a[1][3:] or 0)
        names = names[page * 40:page * 40 + 40]
        x = y = 0.0
        deep = 0.0
        for n in names:
            me, _ = mesh(HOME, n)
            lo = Vector([min(v.co[k] for v in me.vertices) for k in range(3)])
            hi = Vector([max(v.co[k] for v in me.vertices) for k in range(3)])
            if x + hi.x - lo.x > 9.5:
                x, y, deep = 0.0, y + deep + 0.8, 0.0
            add(HOME, n, Matrix.Translation((x - lo.x, y - lo.y, -lo.z)))
            x += hi.x - lo.x + 0.25
            deep = max(deep, hi.y - lo.y)
        bpy.ops.mesh.primitive_plane_add(size=60, location=(5, 5, 0))
        bpy.context.object.data.materials.append(mat("MH_PaperNews"))
        c = Vector((4.6, y / 2, 0.3))
        render(os.path.join(out, "kit%d.jpg" % page), c + Vector((0, -8.5 - y * 0.35, 7.5 + y * 0.3)), Vector((0, 8.5 + y * 0.35, -7.4 - y * 0.3)), 50, 1920, 1200, 48)
        print("@@JSON@@" + json.dumps(names))
        return
    sun((0.663, 0.383, -0.643), 4.0)
    block()
    done = []
    for v in a[1:]:
        n, q = v.split(":")
        q = [float(t) for t in q.split(",")]
        x, y, z, p, yaw = q[:5]
        p, yw = math.radians(p), math.radians(yaw)
        d = Vector((math.cos(p) * math.cos(yw), -math.cos(p) * math.sin(yw), math.sin(p)))
        render(os.path.join(out, n + ".jpg"), Vector((x / 100 - 70.0, -y / 100, z / 100)), d, q[5] if len(q) > 5 else 90)
        done.append(n)
    print("@@JSON@@" + json.dumps(done))


if __name__ == "__main__":
    main()
