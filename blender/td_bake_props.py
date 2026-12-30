# ==========================================================================
#  THE DROP  -  bake the props' ageing into game textures (Blender 5.3, Cycles)
#  For each prop of a set: UV unwrap, age its flat materials (blender/td_aged.py), bake one texture set,
#  and export the mesh with one baked material in place of its flat ones:
#    T_<mesh>_BC.png   base colour (sRGB)
#    T_<mesh>_ORM.png  R ambient occlusion, G roughness, B metallic (linear)
#    T_<mesh>_N.png    tangent-space normal, OpenGL (+Y); the bevel's rounded edges and fine surface wear
#  Glowing slots (the lantern's globe, sight dots, lenses) keep their own material and name, because the game
#  finds them by name to light them.
#
#      blender -b --factory-startup -P blender/td_bake_props.py -- --set camp|stove|roofbox|pistol|lights|radio|l2 [--size 1024]
#
#  Writes export/Baked/<set>/ (SM_*.fbx and T_*.png; unreal/Python/td_ue_baked.py imports them) and prints
#  @@JSON@@{...}.
# ==========================================================================
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))

GLOW = {"M_TD_Camp_Glass", "M_TD_Camp_Flame", "M_TD_Pistol_Dot", "M_TD_Light_RedLens", "M_TD_Light_Bulb", "M_TD_Light_Flame", "M_TD_Radio_Lens",
        "M_L2_LED", "M_L2_SigRed", "M_L2_SigAmber", "M_L2_SigGreen"}     # Layer 2: the work lights' faces, the signal's lenses (TDBlinker)
DUST = {"M_TD_Camp_Canvas": 0.45, "M_TD_Camp_Gas": 0.3, "M_TD_Camp_Alu": 0.12, "M_TD_Camp_Soot": 0.05, "M_TD_Camp_Enamel": 0.1, "M_TD_Camp_Tea": 0.0,
        "M_TD_Camp_Rope": 0.4, "M_TD_Camp_Wood": 0.5, "M_TD_Camp_WoodDark": 0.5,
        "M_TD_Radio_Olive": 0.45, "M_TD_Pistol_Steel": 0.08, "M_TD_Pistol_Worn": 0.05, "M_TD_Pistol_Grip": 0.04,   # handled every day: polished, not dusty
        "M_TD_Light_Tin": 0.4, "M_TD_Light_Tape": 0.45, "M_TD_Light_Card": 0.45, "M_TD_Light_RedPaper": 0.4,
        # Layer 2, 90 m down in the collapse's dust: the bus came down with the street, the camp has stood a few days
        "M_L2_BusPaint": 0.6, "M_L2_BusCream": 0.6, "M_L2_BusGlass": 0.55, "M_L2_BusDisplay": 0.35, "M_L2_Black": 0.45,
        "M_L2_Yellow": 0.45, "M_L2_Alu": 0.35, "M_L2_Red": 0.4, "M_L2_Fabric": 0.45, "M_L2_Canvas": 0.5, "M_L2_White": 0.5,
        "M_City_Galv": 0.45, "M_City_Rubber": 0.45}
DUST_COL = {"l2": (0.40, 0.385, 0.35)}          # what settles: deep rock dust by default, the collapse's limestone on Layer 2
dust_col = (0.20, 0.18, 0.155)


# how much finish is rubbed off the edges: the pistol's parts are thin, so the full amount reads as bare steel all over
EDGE = {"M_TD_Pistol_Steel": 0.4, "M_TD_Pistol_Worn": 0.6, "M_TD_Pistol_Dark": 0.4}


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


aged_lib = load("td_aged")


def build(which):
    """The set's meshes, built by their own scripts with their own materials."""
    if which == "camp":
        m = load("td_camp_props")
        for spec in m.MATERIALS:
            m.material(*spec)
        return [m.kit_bag(), m.lantern(), m.workbench()]
    if which == "stove":                          # the camp's stove, a set of its own: the others stay as they are
        m = load("td_camp_props")
        for spec in m.MATERIALS:
            m.material(*spec)
        return [m.stove()]
    if which == "roofbox":                        # the locker on the British fire engine's roof
        m = load("td_camp_props")
        for spec in m.MATERIALS:
            m.material(*spec)
        return [load("td_roof_box").roof_box(m)]
    if which == "pistol":
        return load("td_pistol").build()
    if which == "lights":
        m = load("td_light_props")
        for spec in m.MATERIALS:
            m.kit.material(*spec)
        return [m.red_flare(), m.lure(), m.rescue_flare()]
    if which == "radio":
        m = load("td_radio_props")
        for spec in m.MATERIALS:
            m.kit.material(*spec)
        return [m.relay(), m.base()]
    if which == "l2":
        m = load("td_l2_dalton")
        def bus_text(disp):
            return m.text_mesh("41", 0.26, disp, (math.radians(90), 0, math.radians(90)), "M_L2_BusDisplay")
        obs = []
        for name, fn, extra in (("SM_L2_WorkLight", m.work_light, None), ("SM_L2_Generator", m.generator, None),
                                ("SM_L2_Holdall", m.holdall, None), ("SM_L2_Chair", m.chair, None),
                                ("SM_L2_CoolBox", m.cool_box, None), ("SM_L2_BoltCutters", m.bolt_cutters, None),
                                ("SM_L2_Signal", m.signal, None), ("SM_L2_Bus", m.bus, bus_text)):
            ob, _ = m.prop(name, fn, extra)
            obs.append(ob)
        for mat in bpy.data.materials:            # the aluminium mast and the galvanised steel are metal
            if mat.name in ("M_L2_Alu", "M_City_Galv"):
                mat.metallic = 1.0
        return obs
    raise SystemExit("unknown set " + which)


def select_only(ob):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def unwrap(ob):
    select_only(ob)
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    me.uv_layers.active = me.uv_layers[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.006, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def target(nt, img):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    n.name = "BakeTarget"
    for x in nt.nodes:
        x.select = False
    n.select = True
    nt.nodes.active = n
    return n


def bake(ob, kind, img, mats, **kw):
    """Bakes into img: every material on the mesh gets img as its active node."""
    for m in mats:
        nt = m.node_tree
        t = nt.nodes.get("BakeTarget") or target(nt, img)
        t.image = img
        nt.nodes.active = t
    select_only(ob)
    bpy.ops.object.bake(type=kind, margin=8, margin_type='EXTEND', use_clear=True, **kw)


def pixels(img):
    a = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def metallic_as_emission(m):
    """For the metallic bake: what drives Metallic, sent to Emission. Returns how to put it back."""
    nt, b = aged_lib.principled(m)
    src = b.inputs["Metallic"].links[0].from_socket if b.inputs["Metallic"].links else None
    val = b.inputs["Metallic"].default_value
    old = [(l.from_socket, l.to_socket) for l in nt.links if l.to_node == b and l.to_socket.name in ("Emission Color", "Emission Strength")]
    old_col = tuple(b.inputs["Emission Color"].default_value)
    old_str = b.inputs["Emission Strength"].default_value
    for l in list(nt.links):
        if l.to_node == b and l.to_socket.name in ("Emission Color", "Emission Strength"):
            nt.links.remove(l)
    if src is not None:
        nt.links.new(src, b.inputs["Emission Color"])
    else:
        b.inputs["Emission Color"].default_value = (val, val, val, 1.0)
    b.inputs["Emission Strength"].default_value = 1.0

    def restore():
        for l in list(nt.links):
            if l.to_node == b and l.to_socket.name in ("Emission Color", "Emission Strength"):
                nt.links.remove(l)
        b.inputs["Emission Color"].default_value = old_col
        b.inputs["Emission Strength"].default_value = old_str
        for f, t in old:
            nt.links.new(f, t)
    return restore


def to_srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)


def without_metal(m):
    """For the colour bake: Cycles bakes a metal's diffuse colour as black (a metal has none), so metallic is off
    while the colour bakes. Returns how to put it back."""
    nt, b = aged_lib.principled(m)
    src = b.inputs["Metallic"].links[0].from_socket if b.inputs["Metallic"].links else None
    val = b.inputs["Metallic"].default_value
    for l in list(b.inputs["Metallic"].links):
        nt.links.remove(l)
    b.inputs["Metallic"].default_value = 0.0

    def restore():
        b.inputs["Metallic"].default_value = val
        if src is not None:
            nt.links.new(src, b.inputs["Metallic"])
    return restore


def save(path, data, size, srgb=False):
    """An 8-bit PNG of data (h, w, 4 floats, linear). Settings first, pixels last: changing a generated image's
    settings regenerates it, which blanked every map in the first try."""
    img = bpy.data.images.new(os.path.basename(path), size, size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    img.filepath_raw = path
    img.file_format = 'PNG'
    d = data.copy()
    if srgb:
        d[..., :3] = to_srgb(d[..., :3])
    d[..., 3] = 1.0
    img.pixels.foreach_set(d.ravel())
    img.save()
    return float(d[..., :3].mean())


def baked_material(name, bc, orm, nrm):
    m = bpy.data.materials.new(name)
    nt, b = aged_lib.principled(m)
    def tex(img, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        if data:
            img.colorspace_settings.name = 'Non-Color'
        return n
    tb, to, tn = tex(bc, False), tex(orm, True), tex(nrm, True)
    nt.links.new(tb.outputs["Color"], b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


# the slide rides on the frame for good: each shades the other; the magazine comes out, so it bakes alone
BAKE_WITH = {"SM_TD_Pistol": ("SM_TD_Pistol_Slide",), "SM_TD_Pistol_Slide": ("SM_TD_Pistol",)}


def process(ob, out_dir, size):
    me = ob.data
    # triangles before anything: the normal map's tangents are then the same in the bake, the FBX and the engine
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(me)
    bm.free()
    unwrap(ob)
    flat = [m for m in me.materials if m and m.name not in GLOW]
    glow = [m for m in me.materials if m and m.name in GLOW]
    for m in flat:
        aged_lib.aged(m, 0.0, dust=DUST.get(m.name, 0.25), edge=EDGE.get(m.name, 1.0), dust_col=dust_col)
    used = flat + glow
    mk = lambda tag: bpy.data.images.new("T_%s_%s" % (ob.name, tag), size, size, alpha=False, float_buffer=True)
    bc, rough, metal, nrm, ao = mk("BC"), mk("R"), mk("M"), mk("N"), mk("AO")
    for im in (rough, metal, nrm, ao):
        im.colorspace_settings.name = 'Non-Color'
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    diag = {"uv_min": float(uv.min()), "uv_max": float(uv.max()), "uv_layers": len(me.uv_layers)}
    undo = [without_metal(m) for m in flat]
    bake(ob, 'DIFFUSE', bc, used, pass_filter={'COLOR'})
    for u in undo:
        u()
    diag["bc_mean"] = float(pixels(bc)[..., :3].mean())
    bake(ob, 'ROUGHNESS', rough, used)
    bake(ob, 'NORMAL', nrm, used, normal_space='TANGENT')
    bake(ob, 'AO', ao, used)
    undo = [metallic_as_emission(m) for m in flat]
    bake(ob, 'EMIT', metal, used)
    for u in undo:
        u()
    # pack ORM
    a, r, m_ = pixels(ao), pixels(rough), pixels(metal)
    orm = np.ones_like(a)
    orm[..., 0] = a[..., 0] * 0.6 + 0.4           # AO kept gentle: the engine's own GI does the rest
    orm[..., 1] = r[..., 0]
    orm[..., 2] = m_[..., 0]
    paths = {}
    for tag, data, srgb in (("BC", pixels(bc), True), ("N", pixels(nrm), False), ("ORM", orm, False)):
        p = os.path.join(out_dir, "T_%s_%s.png" % (ob.name, tag))
        diag[tag + "_saved_mean"] = save(p, data, size, srgb)
        paths[tag] = p
    # the mesh, with one baked material where the flat ones were
    baked = baked_material("M_%s_Baked" % ob.name, bpy.data.images.load(paths["BC"]), bpy.data.images.load(paths["ORM"]),
                           bpy.data.images.load(paths["N"]))
    for i, m in enumerate(me.materials):
        if m is not None and m.name not in GLOW:
            me.materials[i] = baked
    # drop the now-duplicate slots so each mesh has one baked section plus its glow slots
    select_only(ob)
    bpy.ops.object.material_slot_remove_unused()
    seen = {}
    for i, slot in enumerate(ob.material_slots):
        seen.setdefault(slot.material.name, []).append(i)
    keep = {name: idx[0] for name, idx in seen.items()}
    for p in me.polygons:
        p.material_index = keep[ob.material_slots[p.material_index].material.name]
    bpy.ops.object.material_slot_remove_unused()
    fbx = os.path.join(out_dir, ob.name + ".fbx")
    select_only(ob)
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
                             apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=True,
                             bake_anim=False, path_mode='STRIP')
    return {"diag": diag, "fbx": fbx, "textures": paths, "slots": [s.material.name for s in ob.material_slots],
            "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


def main(argv):
    which = argv[argv.index("--set") + 1]
    size = int(argv[argv.index("--size") + 1]) if "--size" in argv else 1024
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                break
        except TypeError:
            continue
    sc.cycles.samples = 48
    sc.cycles.use_denoising = False
    w = bpy.data.worlds.new("Bake")
    sc.world = w
    w.light_settings.distance = 0.05      # AO bake: what's within 5 cm, the scale of a prop's creases
    global dust_col
    dust_col = DUST_COL.get(which, dust_col)
    out_dir = os.path.join(BASE, "export", "Baked", which.capitalize())
    os.makedirs(out_dir, exist_ok=True)
    obs = build(which)
    report = {}
    for ob in obs:
        # Alone in the render while it bakes. A set's props are all built at the origin, one inside the other, and
        # Cycles' AO (the AO bake, and the AO nodes that drive the ageing) traces every visible object: the lantern
        # baked as if shut in the kit bag, and the magazine black inside the grip. Parts that stay assembled in the
        # game keep each other (BAKE_WITH).
        keep = BAKE_WITH.get(ob.name, ())
        hidden = [(o, o.hide_render) for o in bpy.context.scene.objects if o is not ob and o.name not in keep]
        for o, _ in hidden:
            o.hide_render = True
        try:
            report[ob.name] = process(ob, out_dir, size * 2 if ob.name == "SM_L2_Bus" else size)   # the bus is 11.6 m long
        finally:
            for o, was in hidden:
                o.hide_render = was
    print("@@JSON@@" + json.dumps({"set": which, "size": size, "meshes": report}))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
