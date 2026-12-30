"""THE DROP - the hanging block's flats: furniture, wallpaper, floors and everything the drop did to them.

Two short jobs, chosen by the environment variable TD_ROOMS:
  assets  (loads and saves no level) export/home -> /Game/TheDrop/Props/Home: the textures, two materials
          (M_Home_Surface for things, M_Home_Lining for wallpaper, tiles, carpets and ceilings) with one instance per
          entry of blender/td_home_data.py, the meshes, and a copy of a mesh for every finish the layout uses.
          Textures and meshes older than their asset are skipped, and so are materials and finishes whose settings are
          the ones noted in export/home/assets_done.json; TD_ROOMS_FORCE=mats, meshes, tex or all does them again.
  place   waits for an import that is still running, does whatever it left, then puts export/home/TD_Home_Layout.json into L_HalloranCourt as one TDInstancedSet, TD_HomeRooms, standing at
          PIV_HC_Hinge with the block's lean, so the numbers in the layout stay the upright block's own metres. The
          things a mission moves or asks about (the layout's "actors") become actors of their own, movable and tagged,
          named TD_Home_<flat>_<thing>. The painted room behind each of the block's own windows is switched off: there is
          a real one now.
Both can be run again at any time; they replace what they made. The layout's "mission" holds places in level coordinates.

  q.ue("unreal/Python/td_ue_rooms.py", tag="[TD rooms]", who="rooms", env={"TD_ROOMS": "assets"}, level=False)
  q.ue("unreal/Python/td_ue_rooms.py", tag="[TD rooms]", who="rooms", env={"TD_ROOMS": "place"})
"""
import hashlib
import json
import os
import sys
import time

import unreal

TAG = "[TD rooms]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOME = os.path.join(ROOT, "export", "home")
LAYOUT = os.path.join(HOME, "TD_Home_Layout.json")
LOCK = os.path.join(HOME, "assets.lock")                # there while an import runs
DONE = os.path.join(HOME, "assets_done.json")          # what every material and finish was last set to
DEST = "/Game/TheDrop/Props/Home"
TEX, MATS, MESH = DEST + "/Textures", DEST + "/Materials", DEST + "/Meshes"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
CVAR = "Interchange.FeatureFlags.Import.FBX"
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
sys.path.insert(0, os.path.join(ROOT, "blender"))
import td_home_data as D  # noqa: E402  (plain data, no Blender in it)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()
FORCE = os.environ.get("TD_ROOMS_FORCE", "")


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def disk(path):
    """An asset's file on disk."""
    return os.path.join(ROOT, "TheDrop", "Content", *path[len("/Game/"):].split("/")) + ".uasset"


def stale(path, *sources):
    """True if the asset is missing or older than what it is made from."""
    f = disk(path)
    return not os.path.exists(f) or os.path.getmtime(f) < max(os.path.getmtime(s) for s in sources)


def lin(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


# ------------------------------------------------------------------ textures
def textures():
    src = os.path.join(HOME, "tex")
    todo = []
    for fn in sorted(os.listdir(src)):
        if not fn.endswith(".png"):
            continue
        name = fn[:-4]
        if FORCE in ("tex", "all") or stale(TEX + "/" + name, os.path.join(src, fn)):
            t = unreal.AssetImportTask()
            t.filename, t.destination_path, t.destination_name = os.path.join(src, fn), TEX, name
            t.automated, t.replace_existing, t.save = True, True, False
            todo.append(t)
    if todo:
        tools.import_asset_tasks(todo)
    for t in todo:
        name = str(t.destination_name)
        tx = eal.load_asset(TEX + "/" + name)
        if tx is None:
            unreal.log_error("%s FAILED: texture %s" % (TAG, name))
            continue
        if name.endswith("_N"):
            tx.set_editor_property("srgb", False)
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tx.set_editor_property("flip_green_channel", True)
        elif name.endswith("_M"):
            tx.set_editor_property("srgb", False)
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        eal.save_loaded_asset(tx, False)
    log("%d textures imported" % len(todo))


# ------------------------------------------------------------------ the two materials
SURFACE_HLSL = r"""
// THE DROP - furniture and belongings. Vc: r how open the spot is to the air, g an edge that rubs, b a number per part.
// Gr: r broad stains, g runs, b speckle; G2 the same mask finer. P1: texture strength, roughness, metal, edge wear. P2: grime, dust.
// TexA: how dull the photographed surface is at this spot, 0.5 as a whole (1: the picture says nothing about it). Nothing in
// these flats shines evenly: fingers and a film of dust lie on it in patches. What takes no dust at all (water) stays clear.
float3 tint = lerp(Tint, Tint2, saturate(Rnd * 1.3 - 0.15));
float shade = 1.0 + (Vc.b - 0.5) * 0.16;
float3 base = tint * lerp(float3(1.0, 1.0, 1.0), Tex, P1.x) * shade;
float ao = saturate((1.0 - Vc.r) * 1.5 * P2.x);
float dirt = saturate(ao + (Gr.r - 0.45) * 0.45 * P2.x);
base = lerp(base, base * float3(0.30, 0.24, 0.17), dirt);
// chips along the edges, each a finger's breadth wide, with a broken outline
float e = Vc.g * saturate((G2.r * 0.72 + Gr.b * 0.28 - (0.96 - 0.38 * P1.w)) * 9.0) * step(0.01, P1.w) * min(1.0, 0.45 + P1.w);
base = lerp(base, Edge, e);
// fallen plaster lies on whatever faces up: an even pale film, grainy, hardly thinner here than there, with a few crumbs in it
float film = 0.58 + (Gr.r - 0.45) * 0.18 + (G2.r - 0.45) * 0.15 + (Gr.b - 0.5) * 0.24 + (G2.b - 0.5) * 0.16;
float upward = saturate((Nz - 0.35) * 1.7) * P2.y;
float dust = saturate(upward * saturate(film));
base = lerp(base, float3(0.46, 0.43, 0.38), dust);
base = lerp(base, float3(0.62, 0.59, 0.53), upward * smoothstep(0.970, 0.995, G2.b) * step(0.55, Gr.b));
float live = step(0.001, P2.y);
float vary = (TexA > 0.985 ? 0.0 : (TexA - 0.5) * 0.60) + (Gr.g - 0.5) * 0.16;
float rough = P1.y + max(vary, -0.07) * live + dirt * 0.12;                 // old things have dull places, not polished ones
rough = lerp(rough, max(rough, 0.72), saturate(Gr.r * 1.2 - 0.20) * 0.5 * live);
OutRough = clamp(lerp(rough, 0.95, dust), 0.03, 1.0);
OutMetal = P1.z * (1.0 - dust) * (1.0 - 0.6 * dirt);
return base;
"""

LINING_HLSL = r"""
// THE DROP - wallpaper, paint, tiles, carpets and ceilings. Vc: r a patch a picture or a cupboard kept fresh, g soot and
// grime, b damp. Wear: x torn away, y (stored upside down) plaster dust. Gr broad, G2 the same mask finer.
float3 t = Tex * Tint;
float dustIn = 1.0 - Wear.y;
float3 old = t * Fade * 0.86;
float3 base = lerp(old, t * float3(1.06, 1.05, 1.03), saturate(Vc.r));
float soot = saturate(Vc.g * (0.45 + Gr.r));
base = lerp(base, base * float3(0.17, 0.145, 0.12), soot);
// damp dries from its edge inwards and leaves its brown line there
float d0 = Vc.b + (Gr.r - 0.5) * 0.5 * step(0.02, Vc.b);
float wet = saturate((d0 - 0.42) * 9.0);
float ring = saturate(1.0 - abs(d0 - 0.46) * 13.0) * step(0.02, Vc.b);
base = lerp(base, base * float3(0.66, 0.54, 0.36), wet);
base = lerp(base, float3(0.16, 0.09, 0.035), ring * 0.75);
// torn away down to the plaster, with the paper's pale edge
float k0 = Wear.x + (Gr.r - 0.5) * 0.9 + (G2.b - 0.5) * 0.35;
float torn = saturate((k0 - 0.62) * 16.0);
float lip = saturate(1.0 - abs(k0 - 0.62) * 22.0);
base = lerp(base, Raw * float3(0.84, 0.81, 0.76), torn);
base = lerp(base, float3(0.72, 0.69, 0.62), lip * 0.8);
float dust = saturate(dustIn * (0.35 + Gr.r * 0.62 + G2.r * 0.38 + (Gr.b - 0.5) * 0.45));
base = lerp(base, float3(0.46, 0.43, 0.38), dust);
float dull = max(max(dust, torn), soot * 0.5);
// TexA as in the furniture's shader: worn dull here, still smooth there, and a film of dust over all of it in patches
float rough = Rough + max((TexA > 0.985 ? 0.0 : (TexA - 0.5) * 0.56) + (Gr.g - 0.5) * 0.12, -0.08);
rough = lerp(rough, max(rough, 0.80), saturate(Gr.r * 1.2 - 0.20) * 0.5);
OutRough = lerp(rough, 0.93, dull);
// rain blows in over the broken edge, where the dust lies thickest, and makes paste of it
float w = saturate(Wet) * saturate((dustIn - 0.34 + (Gr.r - 0.5) * 0.3) * 4.0);
base *= lerp(1.0, 0.5, w);
OutRough = lerp(OutRough, 0.30, w * 0.80);
OutFlat = 1.0 - max(max(torn, dust * 0.7), w * 0.6);
return base;
"""


def new_material(name):
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
        return m
    return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, pin, out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_warning("%s could not link %s.%s -> %s.%s" % (TAG, a.get_name(), out, b.get_name(), pin))


def vec(m, name, v, y):
    return ex(m, unreal.MaterialExpressionVectorParameter, -1100, y, parameter_name=name, default_value=unreal.LinearColor(*v))


def link4(m, p, c, pin, y):
    """All four numbers of a vector parameter into one pin."""
    if mel.connect_material_expressions(p, "RGBA", c, pin):
        return
    a = ex(m, unreal.MaterialExpressionAppendVector, -800, y)
    link(p, a, "A")
    link(p, a, "B", "A")
    link(a, c, pin)


def custom(m, code, inputs, outs):
    c = ex(m, unreal.MaterialExpressionCustom, -300, 0, code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="TD home")
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    ao = []
    for n in outs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        ao.append(co)
    c.set_editor_property("additional_outputs", ao)
    return c


def tiled(m, scale_from, y, coord=0):
    """UV0 (metres) times a two-number parameter or a constant."""
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1900, y, coordinate_index=coord)
    if isinstance(scale_from, float):
        k = ex(m, unreal.MaterialExpressionMultiply, -1700, y, const_b=scale_from)
        link(tc, k, "A")
        return k
    k = ex(m, unreal.MaterialExpressionMultiply, -1700, y)
    mask = ex(m, unreal.MaterialExpressionComponentMask, -1800, y + 80, r=True, g=True, b=False, a=False)
    link(scale_from, mask, "")
    link(tc, k, "A")
    link(mask, k, "B")
    return k


def sampler(m, uv, name, tex, kind, y, param=True):
    cls = unreal.MaterialExpressionTextureSampleParameter2D if param else unreal.MaterialExpressionTextureSample
    s = ex(m, cls, -1450, y)
    if param:
        s.set_editor_property("parameter_name", name)
    s.set_editor_property("texture", tex)
    s.set_editor_property("sampler_type", kind)
    s.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    link(uv, s, "UVs")
    return s


COLOR, NORMAL, MASKS = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS


def bent(m, n, strength, y):
    """The normal map, flattened by a factor."""
    up = ex(m, unreal.MaterialExpressionConstant3Vector, -900, y, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
    l = ex(m, unreal.MaterialExpressionLinearInterpolate, -200, y)
    link(up, l, "A")
    link(n, l, "B", "RGB")
    link(strength[0], l, "Alpha", strength[1])
    mel.connect_material_property(l, "", MP.MP_NORMAL)


def masters():
    base, nrm = eal.load_asset(TEX + "/T_Home_Paint_BC"), eal.load_asset(TEX + "/T_Home_Weave_N")
    grunge, raw = eal.load_asset(TEX + "/T_Home_Ph_Grunge_M"), eal.load_asset(TEX + "/T_Home_Ph_Plaster_BC")
    # things
    m = new_material("M_Home_Surface")
    tile = vec(m, "Tile", (1.0, 1.0, 0.0, 0.0), -700)
    uv = tiled(m, tile, -700)
    t = sampler(m, uv, "BC", base, COLOR, -700)
    n = sampler(m, uv, "N", nrm, NORMAL, -450)
    rnd = ex(m, unreal.MaterialExpressionPerInstanceRandom, -1900, 200)
    gv = tiled(m, 0.59, -150)
    off = ex(m, unreal.MaterialExpressionAdd, -1600, -100)
    k = ex(m, unreal.MaterialExpressionMultiply, -1750, 120, const_b=7.3)
    link(rnd, k, "A")
    link(gv, off, "A")
    link(k, off, "B")
    g = sampler(m, off, "", grunge, MASKS, -150, param=False)
    turned = custom(m, "return float3(U.x * 1.9 + U.y * 0.9, U.y * 1.9 - U.x * 0.9, 0.0);", ("U",), ())          # turned, so that its repeat does not line up with anything
    link(off, turned, "U")
    flat = ex(m, unreal.MaterialExpressionComponentMask, -1600, 60, r=True, g=True, b=False, a=False)
    link(turned, flat, "")
    g2 = sampler(m, flat, "", grunge, MASKS, 50, param=False)
    c = custom(m, SURFACE_HLSL, ("Tex", "TexA", "Gr", "G2", "Vc", "Rnd", "Nz", "Tint", "Tint2", "Edge", "P1", "P2"), ("OutRough", "OutMetal"))
    link(t, c, "Tex", "RGB")
    link(t, c, "TexA", "A")
    link(g, c, "Gr", "RGB")
    link(g2, c, "G2", "RGB")
    vc = ex(m, unreal.MaterialExpressionVertexColor, -1450, 100)
    link(vc, c, "Vc")
    link(rnd, c, "Rnd")
    nz = ex(m, unreal.MaterialExpressionComponentMask, -1300, 300, r=False, g=False, b=True, a=False)
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -1450, 300), nz, "")
    link(nz, c, "Nz")
    for i, (nm, v) in enumerate((("Tint", (0.5, 0.5, 0.5, 1)), ("Tint2", (0.5, 0.5, 0.5, 1)), ("Edge", (0.5, 0.5, 0.5, 1)))):
        link(vec(m, nm, v, 380 + 130 * i), c, nm)
    p1, p2 = vec(m, "P1", (1.0, 0.6, 0.0, 0.0), 800), vec(m, "P2", (0.7, 0.8, 0.0, 0.0), 930)
    link4(m, p1, c, "P1", 800)
    link4(m, p2, c, "P2", 930)
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(c, "OutMetal", MP.MP_METALLIC)
    bent(m, n, (p2, "B"), -450)
    finish(m)
    # what is on the walls, the floors and the ceilings
    m = new_material("M_Home_Lining")
    tile = vec(m, "Tile", (1.9, 1.9, 0.0, 0.0), -700)
    uv = tiled(m, tile, -700)
    t = sampler(m, uv, "BC", base, COLOR, -700)
    n = sampler(m, uv, "N", nrm, NORMAL, -450)
    g = sampler(m, tiled(m, 0.476, -150), "", grunge, MASKS, -150, param=False)
    g2 = sampler(m, tiled(m, 1.67, 50), "", grunge, MASKS, 50, param=False)
    r = sampler(m, tiled(m, 0.77, 250), "", raw, COLOR, 250, param=False)
    c = custom(m, LINING_HLSL, ("Tex", "TexA", "Gr", "G2", "Raw", "Vc", "Wear", "Tint", "Fade", "Rough", "Wet"), ("OutRough", "OutFlat"))
    for s, pin in ((t, "Tex"), (g, "Gr"), (g2, "G2"), (r, "Raw")):
        link(s, c, pin, "RGB")
    link(t, c, "TexA", "A")
    link(ex(m, unreal.MaterialExpressionVertexColor, -1450, 420), c, "Vc")
    link(ex(m, unreal.MaterialExpressionTextureCoordinate, -1450, 520, coordinate_index=1), c, "Wear")
    link(vec(m, "Tint", (1, 1, 1, 1), 620), c, "Tint")
    link(vec(m, "Fade", (1, 1, 1, 1), 750), c, "Fade")
    p1 = vec(m, "P1", (0.82, 0.0, 0.0, 0.0), 880)
    link(p1, c, "Rough", "R")
    if eal.does_asset_exist(WEATHER_MPC):
        link(ex(m, unreal.MaterialExpressionCollectionParameter, -1100, 1010, collection=eal.load_asset(WEATHER_MPC), parameter_name="Wetness"), c, "Wet")
    else:
        link(ex(m, unreal.MaterialExpressionConstant, -1100, 1010, r=0.0), c, "Wet")
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    k = ex(m, unreal.MaterialExpressionMultiply, -100, 500)
    link(c, k, "A", "OutFlat")
    link(p1, k, "B", "G")
    bent(m, n, (k, ""), -450)
    finish(m)
    log("M_Home_Surface and M_Home_Lining built")


def finish(m):
    m.set_editor_property("used_with_instanced_static_meshes", True)
    try:
        m.set_editor_property("used_with_nanite", True)
    except Exception as e:  # noqa
        unreal.log_warning("%s nanite usage: %s" % (TAG, e))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)


def instance(name, parent):
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mi = tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    return mi


def noted():
    """What was set last time. Without a note, whatever exists counts as right and is noted now."""
    if not os.path.exists(DONE):
        return {}
    with open(DONE) as f:
        return json.load(f)


def note(done):
    with open(DONE, "w") as f:
        json.dump(done, f, indent=0, sort_keys=True)


def due(done, kind, name, path, want):
    """True if the asset is missing or was last set to something else. Notes the new setting either way."""
    was = done.setdefault(kind, {}).get(name, want)
    done[kind][name] = want
    return was != want or not os.path.exists(disk(path))


def materials():
    force = FORCE in ("mats", "all")
    done = noted()
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        src = f.read()
    code = hashlib.sha1(src[src.index("SURFACE_HLSL = "):src.index("def finish(m)")].encode("utf-8")).hexdigest()
    if any([force] + [due(done, "masters", m, MATS + "/" + m, code) for m in ("M_Home_Lining", "M_Home_Surface")]):
        masters()
    ps, pl = eal.load_asset(MATS + "/M_Home_Surface"), eal.load_asset(MATS + "/M_Home_Lining")
    n = 0

    def col(mi, nm, v):
        mel.set_material_instance_vector_parameter_value(mi, nm, unreal.LinearColor(*v))

    def tex(mi, nm, key, suffix):
        t = eal.load_asset("%s/T_Home_%s_%s" % (TEX, key, suffix))
        if t is None:
            unreal.log_warning("%s no texture T_Home_%s_%s" % (TAG, key, suffix))
            return
        mel.set_material_instance_texture_parameter_value(mi, nm, t)
    for table, parent in ((D.MATERIALS, ps), (D.LININGS, pl)):
        for name, d in table.items():
            if not due(done, "materials", name, MATS + "/" + name, json.dumps(d, sort_keys=True)) and not force:
                continue
            mi = instance(name, parent)
            s = d.get("s", 0.53)
            su, sv = (s if isinstance(s, tuple) else (s, s)) if s else (1.0, 1.0)
            col(mi, "Tile", (1.0 / su, 1.0 / sv, 0.0, 0.0))
            tex(mi, "BC", d["t"], "BC")
            if "n" in d:
                tex(mi, "N", d["n"], "N")
            c = lin(d.get("c", "#ffffff"))
            col(mi, "Tint", (*c, 1.0))
            if table is D.MATERIALS:
                col(mi, "Tint2", (*lin(d.get("c2", d["c"])), 1.0))
                e, amt = d.get("e", ("#808080", 0.0))
                col(mi, "Edge", (*lin(e), 1.0))
                col(mi, "P1", (d.get("k", 1.0), d["r"], d.get("m", 0.0), amt))
                col(mi, "P2", (d.get("d", 0.7), d.get("u", 0.8), 1.0 if "n" in d else 0.0, 0.0))
            else:
                col(mi, "Fade", (*lin(d.get("f", "#ffffff")), 1.0))
                col(mi, "P1", (d.get("g", 0.82), 1.0 if "n" in d else 0.0, 0.0, 0.0))
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi, False)
            n += 1
    note(done)
    log("%d material instances set" % n)


# ------------------------------------------------------------------ meshes
def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def fbx_task(name):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True),
                 ("import_as_skeletal", False), ("import_animations", False), ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                 ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True), ("build_nanite", True), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = os.path.join(HOME, name + ".fbx"), MESH, name
    t.automated, t.replace_existing, t.save, t.options = True, True, False, ui
    return t


def dress(mesh, swap):
    """Every slot of a mesh gets its material instance (or its finish's), Nanite on."""
    sms = list(mesh.get_editor_property("static_materials"))
    missing = []
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        path = MATS + "/" + swap.get(slot, slot)
        if eal.does_asset_exist(path):
            sm.set_editor_property("material_interface", eal.load_asset(path))
        else:
            missing.append(slot)
    mesh.set_editor_property("static_materials", sms)
    ns = mesh.get_editor_property("nanite_settings")
    if not ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", True)
        mesh.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(mesh, False)
    if missing:
        unreal.log_warning("%s %s: no material for %s" % (TAG, mesh.get_name(), missing))


def meshes(lay):
    used = {i["mesh"] for i in lay["items"] + lay["actors"]}
    fins = lay["finishes"]
    bases = sorted({fins[m]["base"] if m in fins else m for m in used})
    force = FORCE in ("meshes", "all")
    todo = [b for b in bases if force or stale(MESH + "/" + b, os.path.join(HOME, b + ".fbx"))]
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    t0 = time.time()
    for i in range(0, len(todo), 40):
        tools.import_asset_tasks([fbx_task(b) for b in todo[i:i + 40]])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    log("%d of %d meshes imported in %.0f s" % (len(todo), len(bases), time.time() - t0))
    t0 = time.time()
    for b in todo:
        mesh = eal.load_asset(MESH + "/" + b)
        if mesh is None:
            unreal.log_error("%s FAILED: mesh %s" % (TAG, b))
            continue
        dress(mesh, {})
    n, done = 0, noted()
    for m in sorted(used & set(fins)):
        f = fins[m]
        if m == f["base"]:                      # the piece itself in other clothes
            dress(eal.load_asset(MESH + "/" + m), f["swap"])
            continue
        base = MESH + "/" + f["base"]
        if due(done, "finishes", m, MESH + "/" + m, json.dumps(f, sort_keys=True)) or force or f["base"] in todo or stale(MESH + "/" + m, disk(base)):
            if eal.does_asset_exist(MESH + "/" + m):
                eal.delete_asset(MESH + "/" + m)
            eal.duplicate_asset(base, MESH + "/" + m)
            dress(eal.load_asset(MESH + "/" + m), f["swap"])
            n += 1
    note(done)
    log("%d finishes made; dressed in %.0f s" % (n, time.time() - t0))


def wait_for_import():
    """The import may still be running in an editor beside this one: never write the same files at once."""
    t0 = time.time()
    while os.path.exists(LOCK) and time.time() - os.path.getmtime(LOCK) < 900 and time.time() - t0 < 600:
        time.sleep(2)
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([DEST], True)
    log("waited %.0f s for the import" % (time.time() - t0))


# ------------------------------------------------------------------ the level
def place(lay):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    hinge, glass = None, []
    for a in eas.get_all_level_actors():
        label = a.get_actor_label()
        if label == "TD_HomeRooms" or label.startswith("TD_Home_"):
            eas.destroy_actor(a)
        elif label == "PIV_HC_Hinge":
            hinge = a
        elif label.startswith("Glass_Hanging_"):
            glass.append(a)
    if hinge is None:
        raise RuntimeError("no PIV_HC_Hinge in the level")
    clear = eal.load_asset("/Game/TheDrop/Materials/M_TD_Invisible")
    for g in glass:                       # there is a real room behind these panes now
        g.set_editor_property("room_material", clear)
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, hinge.get_actor_location(), hinge.get_actor_rotation())
    act.set_actor_label("TD_HomeRooms")
    act.set_folder_path("HalloranCourt")
    def local(i, s=(1.0, 1.0, 1.0)):
        # Blender metres to Unreal centimetres with Y mirrored: a turn about an axis mirrors with it
        x, y, z = i["p"]
        w, qx, qy, qz = i["q"]
        return unreal.Transform(location=unreal.Vector(100.0 * x, -100.0 * y, 100.0 * z), rotation=unreal.Quat(-qx, qy, -qz, w).rotator(), scale=unreal.Vector(*s))
    groups = {}
    for i in lay["items"]:
        t = local(i, i["s"] if isinstance(i["s"], list) else [i["s"]] * 3)
        groups.setdefault((i["mesh"], i["col"], i["lumen"], i["cull"], i["shadow"]), []).append(t)
    lean = unreal.Transform(location=hinge.get_actor_location(), rotation=hinge.get_actor_rotation(), scale=unreal.Vector(1.0, 1.0, 1.0))
    own = 0
    for i in lay["actors"]:
        m = eal.load_asset(MESH + "/" + i["mesh"]) if eal.does_asset_exist(MESH + "/" + i["mesh"]) else None
        if m is None:
            unreal.log_error("%s FAILED: no mesh %s for %s" % (TAG, i["mesh"], i["label"]))
            continue
        t = unreal.MathLibrary.compose_transforms(local(i), lean)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, t.translation, t.rotation.rotator())
        a.set_actor_label(i["label"])
        a.set_folder_path("HalloranCourt/Rooms")
        a.tags = [i["tag"]]
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE if i["move"] else unreal.ComponentMobility.STATIC)
        c.set_static_mesh(m)
        c.set_collision_profile_name("BlockAllDynamic" if i["move"] else "BlockAll")
        own += 1
    batches, lost, count = [], [], 0
    for (mesh, col, lumen, cull, shadow), tfs in sorted(groups.items(), key=lambda g: str(g[0])):
        a = eal.load_asset(MESH + "/" + mesh) if eal.does_asset_exist(MESH + "/" + mesh) else None
        if a is None:
            lost.append(mesh)
            continue
        b = unreal.TDInstanceBatch()
        for k, v in (("mesh", a), ("collision", col), ("cull_distance", float(cull)), ("cast_shadow", shadow), ("lumen_scene", lumen), ("transforms", tfs)):
            b.set_editor_property(k, v)
        batches.append(b)
        count += len(tfs)
    act.set_editor_property("batches", batches)
    act.rebuild()
    ok = les.save_current_level()
    log("TD_HomeRooms: %d things in %d batches on floors %s, %d actors of their own, %d panes look into real rooms; missing %s; saved %s" % (count, len(batches), lay["floors"], own, len(glass), lost, ok))


def main():
    with open(LAYOUT) as f:
        lay = json.load(f)
    what = os.environ.get("TD_ROOMS", "")
    if what not in ("assets", "place"):
        raise RuntimeError("set TD_ROOMS to assets or place")
    if what == "place":
        wait_for_import()
    t0 = time.time()
    with open(LOCK, "w") as f:
        f.write(what)
    try:
        textures()
        materials()
        meshes(lay)
    finally:
        os.remove(LOCK)
    log("assets done in %.0f s" % (time.time() - t0))
    if what == "place":
        place(lay)


if not os.environ.get("TD_ROOMS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
