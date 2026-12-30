"""THE DROP - quick pictures of the shop's pieces with materials that come near the engine's. Only for looking while one works.

    import td_shop_look as K; K.dress(texture folders); K.shot("x.png", eye, target, lens=24, size=(960, 540), spp=24)
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

import td_shop_data as D

TEX = [p for p in (os.environ.get("TD_TEX", "").split(os.pathsep)) if p]


def lin(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


def find(key, end):
    n = "T_Shop_%s_%s" % (key[5:], end) if key.startswith("Shop:") else "T_HC_%s_%s" % (key[3:], end) if key.startswith("HC:") else "T_Home_%s_%s" % (key, end)
    for d in TEX:
        for x in (".png", ".jpg"):
            p = os.path.join(d, n + x)
            if os.path.exists(p):
                im = bpy.data.images.load(p, check_existing=True)
                if end != "BC":
                    im.colorspace_settings.name = "Non-Color"
                im.alpha_mode = "CHANNEL_PACKED"
                return im
    return None


def surface(m, d, lining=False):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, b = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled")
    L(b.outputs[0], out.inputs[0])
    uv, mp = N("ShaderNodeUVMap"), N("ShaderNodeMapping")
    uv.uv_map = "UVMap"
    s = d.get("s", 0.53)
    s = s if isinstance(s, tuple) else (s, s)
    mp.inputs["Scale"].default_value = (1 / s[0] if s[0] else 1, 1 / s[1] if s[1] else 1, 1)
    L(uv.outputs[0], mp.inputs[0])
    col, vc = N("ShaderNodeMix"), N("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    col.data_type, col.blend_type = "RGBA", "MULTIPLY"
    col.inputs["Factor"].default_value = 1.0
    c = lin(d.get("c", "#ffffff"))
    if lining:
        f = lin(d.get("f", "#ffffff"))
        c = [c[i] * f[i] * 0.9 for i in range(3)]
    col.inputs["B"].default_value = (*c, 1)
    im = find(d["t"], "BC")
    k = d.get("k", 1.0)
    if im:
        t = N("ShaderNodeTexImage")
        t.image = im
        L(mp.outputs[0], t.inputs[0])
        q = N("ShaderNodeMix")
        q.data_type = "RGBA"
        q.inputs["Factor"].default_value = k
        q.inputs["A"].default_value = (1, 1, 1, 1)
        L(t.outputs[0], q.inputs["B"])
        L(q.outputs["Result"], col.inputs["A"])
        if d.get("p"):
            w = N("ShaderNodeMix")
            w.data_type = "RGBA"
            L(t.outputs[1], w.inputs["Factor"])
            L(t.outputs[0], w.inputs["A"])
            L(col.outputs["Result"], w.inputs["B"])
            last = w.outputs["Result"]
        else:
            last = col.outputs["Result"]
    else:
        col.inputs["A"].default_value = (1, 1, 1, 1)
        last = col.outputs["Result"]
    if not lining:                                                          # grime in the creases, rust where the alpha says
        sep = N("ShaderNodeSeparateColor")
        L(vc.outputs[0], sep.inputs[0])
        g = N("ShaderNodeMix")
        g.data_type, g.blend_type = "RGBA", "MULTIPLY"
        mth = N("ShaderNodeMapRange")
        mth.inputs["From Min"].default_value, mth.inputs["From Max"].default_value, mth.inputs["To Min"].default_value, mth.inputs["To Max"].default_value = 1.0, 0.3, 0.0, min(1.0, d.get("d", 0.7))
        L(sep.outputs[0], mth.inputs["Value"])
        L(mth.outputs[0], g.inputs["Factor"])
        L(last, g.inputs["A"])
        g.inputs["B"].default_value = (0.34, 0.27, 0.2, 1)
        r = N("ShaderNodeMix")
        r.data_type = "RGBA"
        inv, no = N("ShaderNodeMath"), N("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 26
        geo = N("ShaderNodeNewGeometry")
        L(geo.outputs["Position"], no.inputs[0])
        inv.operation = "SUBTRACT"
        L(no.outputs[0], inv.inputs[0])
        L(vc.outputs[1], inv.inputs[1])
        st = N("ShaderNodeMapRange")
        st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = -0.12, 0.02
        L(inv.outputs[0], st.inputs["Value"])
        L(st.outputs[0], r.inputs["Factor"])
        L(g.outputs["Result"], r.inputs["A"])
        r.inputs["B"].default_value = (0.12, 0.045, 0.018, 1)
        last = r.outputs["Result"]
    else:
        g = N("ShaderNodeMix")
        g.data_type, g.blend_type = "RGBA", "MULTIPLY"
        sep = N("ShaderNodeSeparateColor")
        L(vc.outputs[0], sep.inputs[0])
        L(sep.outputs[1], g.inputs["Factor"])
        L(last, g.inputs["A"])
        g.inputs["B"].default_value = (0.25, 0.2, 0.15, 1)
        last = g.outputs["Result"]
        o = N("ShaderNodeMix")
        o.data_type, o.blend_type = "RGBA", "MULTIPLY"
        o.inputs["Factor"].default_value = 1
        L(last, o.inputs["A"])
        L(vc.outputs[1], o.inputs["B"])
        last = o.outputs["Result"]
    L(last, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = d.get("r", d.get("g", 0.8))
    b.inputs["Metallic"].default_value = d.get("m", 0.0)
    nm = find(d["n"], "N") if d.get("n") else None
    if nm:
        t, x = N("ShaderNodeTexImage"), N("ShaderNodeNormalMap")
        t.image = nm
        x.inputs["Strength"].default_value = 0.8
        L(mp.outputs[0], t.inputs[0])
        L(t.outputs[0], x.inputs["Color"])
        L(x.outputs[0], b.inputs["Normal"])


def dress(*folders):
    TEX.extend(folders)
    for m in bpy.data.materials:
        n = m.name
        if n in D.THINGS:
            surface(m, D.THINGS[n])
        elif n in D.LININGS:
            surface(m, D.LININGS[n], True)
        elif n in D.BRICKS:                                                    # the engine has the terraces' bricks for it; here the kit's do
            surface(m, dict(t="HC:Brick", n="HC:Brick", s=4.0, c="#a89a8e", f="#d8cfc0", g=0.92, w=1), True)
        else:
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            if n in D.GLOWS:
                e = nt.nodes.new("ShaderNodeEmission")
                c, k, _ = D.GLOWS[n]
                e.inputs[0].default_value = (*[(v / 255) ** 2.2 for v in c], 1)
                e.inputs[1].default_value = k * 0.15 + 0.02
                nt.links.new(e.outputs[0], out.inputs[0])
            elif n in D.CLEAR:
                mix, tr, gl = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy")
                gl.inputs["Roughness"].default_value = 0.08
                fr = nt.nodes.new("ShaderNodeFresnel")
                nt.links.new(fr.outputs[0], mix.inputs[0])
                nt.links.new(tr.outputs[0], mix.inputs[1])
                nt.links.new(gl.outputs[0], mix.inputs[2])
                nt.links.new(mix.outputs[0], out.inputs[0])
            else:
                b = nt.nodes.new("ShaderNodeBsdfPrincipled")
                b.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1) if n.startswith("M_Shop_Phone") else (1.0, 0.0, 1.0, 1)
                if n in ("M_Shop_LostWords", "M_Shop_PhoneScreen", "M_Shop_PhoneScreen_On", *D.LIT):
                    im = find("Shop:Signs", "BC")
                    if im:
                        t = nt.nodes.new("ShaderNodeTexImage")
                        t.image = im
                        nt.links.new(t.outputs[0], b.inputs["Base Color"])
                        if n in D.LIT:
                            nt.links.new(t.outputs[0], b.inputs["Emission Color"])
                            b.inputs["Emission Strength"].default_value = 1.5
                        if n == "M_Shop_LostWords":
                            nt.links.new(t.outputs[1], b.inputs["Alpha"])
                nt.links.new(b.outputs[0], out.inputs[0])


def light(kind, at, power, size=0.3, to=None, col=(1, 1, 1), size_y=None):
    l = bpy.data.lights.new("l", kind)
    l.energy, l.color = power, col
    if kind == "AREA":
        l.size = size
        if size_y:
            l.shape, l.size_y = "RECTANGLE", size_y
    elif kind != "SUN":
        l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l)
    o.location = at
    if to is not None:
        o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def shot(path, eye, target, lens=24.0, size=(960, 540), spp=24, sky=0.05, exposure=0.0, gpu=False, roll=0.0):
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lens, 0.02, 400
    cam.matrix_world = Matrix.Translation(Vector(eye)) @ (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.6, 0.7, 0.9, 1)
    bg.inputs[1].default_value = sky
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.use_adaptive_sampling = spp, True, 5, True
    c.transparent_max_bounces = 12
    if gpu:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = t
                break
            except Exception:  # noqa
                pass
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type != "CPU"
        c.device = "GPU"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = exposure
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = size[0], size[1], 100
    sc.render.filepath = path
    sc.render.image_settings.file_format = "JPEG" if path.endswith(".jpg") else "PNG"
    bpy.ops.render.render(write_still=True)
