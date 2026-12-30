"""THE DROP - Graybridge Fire Department's RESCUE 1 and the rescue kit round it, in Unreal (mission 1.2 "The Edge").

Run after blender/td_fire_tiles.py and blender/td_fire_bake.py (engine, kit):

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_fire_engine.py -unattended

  TD_FIRE_WHAT   engine, kit, hero (default: all, whichever is exported; hero is mission 1.3's stretcher and what goes with it)
  TD_FIRE_STEPS  textures,materials,meshes (the default: only its own assets, no level is opened) and level
  TD_FIRE_FORCE  1 imports every file again; otherwise a file older than its asset is skipped

  export/fire/T_Fire_*.png   -> /Game/TheDrop/Props/FireEngine/Textures
  M_Fire_Worn                   the master for the baked sets: base colour, occlusion/roughness/metal and normal on UV0, and
                                on UV1 (metres) what 30 cm asks for: hairlines, the diamond plate's relief, rain in beads.
                                It wets with TD_Weather (MPC_TD_Weather's Wetness): film darkens and shines, beads stand
  M_Fire_<set>, M_Fire_Tread    its instances, named like the meshes' slots
  M_Fire_WornAlive              the same with a chest that rises and sinks (Breath, cm): M_Fire_Load, the woman in the stretcher
  M_Fire_Lens                   the lenses' master (Colour, Glow, and Lights: the rows of small lights behind them). M_Fire_LensRed, Blue, White and Amber are its instances
                                that ATDEmergencyLights pulses (actors tagged TD_Emergency); Head, Tail, Work, Scene,
                                Marker and Reverse just burn, or do not. All are dark; the same with _On behind are lit
  M_Fire_Tape, M_Fire_TapeWind  the printed barrier tape; the second one flutters between its two ends (3 m apart along X)
  M_Fire_Glass                  the cab's windows, translucent (its own mesh: Nanite does not draw glass)
  export/fire/SM_*.fbx       -> /Game/TheDrop/Props/FireEngine and /Game/TheDrop/Props/Rescue, Nanite, their UCX boxes as
                                collision, sockets from export/fire/TD_Fire_<what>.json (Anchor_FL, _FR, _RL, _RR are the
                                four tow eyes, X pointing out of the vehicle)
  /Game/TheDrop/Dev/L_Dev_FireEngine and L_Dev_FireEngine_Day   a piece of wet road to look at them on, not for the game

For a level script: os.environ["TD_UE_FIRE_NO_RUN"] = "1", import this and call place_engine(...).
"""
import json
import math
import os
import sys
import traceback

import unreal

os.environ["TD_UE_IMPORT_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TAG = "[TD fire]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "fire")
DIRS = {"engine": "/Game/TheDrop/Props/FireEngine", "kit": "/Game/TheDrop/Props/Rescue", "hero": "/Game/TheDrop/Props/Rescue"}
TEX_DIR = DIRS["engine"] + "/Textures"
MAT_DIR = DIRS["engine"] + "/Materials"
MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
LEVELS = {"night": "/Game/TheDrop/Dev/L_Dev_FireEngine", "day": "/Game/TheDrop/Dev/L_Dev_FireEngine_Day"}
CVAR = "Interchange.FeatureFlags.Import.FBX"
TILES = ("Tread", "Detail", "Drops")
FORCE = os.environ.get("TD_FIRE_FORCE", "") == "1"
# per baked set: how strongly hairlines show, how wet it gets in the rain
SETS = {"Body": (0.8, 1.0), "Metal": (1.0, 1.0), "Gear": (0.6, 0.45), "Wheel": (0.5, 0.9), "KitHard": (1.0, 1.0), "KitSoft": (0.5, 0.8), "Hero": (0.8, 0.9)}
LENSES = {"Red": ((0.90, 0.012, 0.006), 30.0), "Blue": ((0.010, 0.055, 1.0), 30.0), "White": ((0.92, 0.95, 1.0), 30.0), "Amber": ((1.0, 0.30, 0.008), 20.0),
          "Head": ((0.94, 0.97, 1.0), 60.0), "Tail": ((0.90, 0.012, 0.006), 6.0), "Work": ((1.0, 0.95, 0.86), 14.0), "Scene": ((0.94, 0.97, 1.0), 60.0),
          "Marker": ((1.0, 0.30, 0.008), 5.0), "Reverse": ((0.92, 0.95, 1.0), 12.0)}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def put(o, k, v):
    try:
        o.set_editor_property(k, v)
        return True
    except Exception as e:  # noqa
        log("could not set %s.%s: %s" % (type(o).__name__, k, str(e)[:120]))
        return False


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def current(source, asset):
    """True if the asset is there and was saved after its source file was written."""
    f = os.path.join(ROOT, "TheDrop", "Content", asset[len("/Game/"):] + ".uasset")
    return not FORCE and os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(source) and eal.does_asset_exist(asset)


def run_import(filename, dest, name, options=None):
    t = unreal.AssetImportTask()
    for k, v in (("filename", filename), ("destination_path", dest), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options is not None:
        t.options = options
    tools.import_asset_tasks([t])
    p = dest + "/" + name
    return eal.load_asset(p) if eal.does_asset_exist(p) else None


# ------------------------------------------------------------------ textures
def textures(sets):
    n = kept = 0
    for name, tag in [("T_Fire_%s_%s" % (s, t), t) for s in sets for t in ("BC", "ORM", "N")] + [("T_Fire_" + s, "tile") for s in TILES] + [("T_Fire_Tape", "colour")]:
        png = os.path.join(SRC, name + ".png")
        if not os.path.exists(png):
            log("missing " + png)
            continue
        if current(png, TEX_DIR + "/" + name):
            kept += 1
            continue
        t = run_import(png, TEX_DIR, name)
        if tag == "N":
            put(t, "srgb", False)
            put(t, "compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            put(t, "flip_green_channel", True)                  # Blender bakes OpenGL (+Y), Unreal wants DirectX
        elif tag == "ORM":
            put(t, "srgb", False)
            put(t, "compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        elif tag == "tile":
            put(t, "srgb", False)
            put(t, "compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        eal.save_loaded_asset(t)
        n += 1
    log("textures: %d imported, %d unchanged" % (n, kept))


# ------------------------------------------------------------------ materials
WORN_HLSL = r"""
// Nw: the baked normal in world space. The tiling relief is laid on along the axes its UVs were projected on (UV1 is a box
// projection in the mesh's own space, in metres), so it needs no tangents of its own.
float3 An = abs(Nl);
float3 U, V;
if (An.x >= An.y && An.x >= An.z) { U = -AY; V = AZ; }
else if (An.y >= An.z) { U = AX; V = AZ; }
else { U = AX; V = -AY; }
float wet = saturate(Wet) * WetAmt;
float up = saturate(Nw.z);
float drop = saturate(DropsT.b * 5.0) * step(DropsT.a, wet * 0.95);
float matte = saturate((Rough - 0.22) * 2.2);
float2 r = (TreadT.xy * 2.0 - 1.0) * TreadAmt * 1.25 + (DetailT.xy * 2.0 - 1.0) * DetailAmt;
r = lerp(r, (DropsT.xy * 2.0 - 1.0) * 1.1, drop * (1.0 - 0.55 * matte));
float3 n = normalize(Nw + U * r.x + V * r.y);
float3 b = Base;
float ro = Rough + (DetailT.b - 0.5) * 0.22 * DetailAmt + DetailT.a * 0.10 * DetailAmt;
// diamond plate: dirt lies between the lozenges, soles keep their tops bright
b *= lerp(1.0, lerp(0.60, 1.15, TreadT.b), TreadAmt);
ro = lerp(ro, lerp(ro + 0.10, ro * 0.68, TreadT.b), TreadAmt);
OutMetal = lerp(Metal, lerp(Metal * 0.75, saturate(Metal + 0.25), TreadT.b), TreadAmt);
// rain: what is matt soaks it up and darkens, everything shines, beads stand on it
b *= lerp(1.0, lerp(1.0, 0.60, matte * (1.0 - Metal)), wet);
ro = lerp(ro, lerp(ro * 0.60, 0.14, up * 0.6), wet * 0.85);
ro = lerp(ro, 0.05, drop);
OutRough = clamp(ro, 0.035, 1.0);
OutBase = b;
return n;
"""
GLASS_HLSL = r"""
float3 An = abs(Nl);
float3 U, V;
if (An.x >= An.y && An.x >= An.z) { U = -AY; V = AZ; }
else if (An.y >= An.z) { U = AX; V = AZ; }
else { U = AX; V = -AY; }
float wet = saturate(Wet);
float drop = saturate(DropsT.b * 5.0) * step(DropsT.a, wet * 0.95);
float2 r = (DropsT.xy * 2.0 - 1.0) * 1.0 * drop;
float film = saturate(DetailT.b * 1.5 - 0.62);                      // dust and wiped smears
OutRough = lerp(lerp(0.035, 0.22, film), 0.03, max(drop, wet * 0.6));
OutOpacity = lerp(0.24 + film * 0.12, 0.42, drop);
OutBase = lerp(float3(0.010, 0.013, 0.012), float3(0.10, 0.092, 0.080), film * 0.35 * (1.0 - wet * 0.6));
return normalize(Nw + U * r.x + V * r.y);
"""


def fresh(name, folder=MAT_DIR):
    """The material, emptied if it is there already (its instances and the meshes keep pointing at it)."""
    p = folder + "/" + name
    if eal.does_asset_exist(p):
        m = eal.load_asset(p)
        for _ in range(8):
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
        return m
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        put(e, k, v)
    return e


def link(a, b, pin, out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        log("could not link %s.%s -> %s.%s" % (a.get_name(), out, b.get_name(), pin))


def sampler(m, name, tex, kind, x, y, uv=None):
    e = ex(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name, texture=tex, sampler_type=kind)
    if uv is not None:
        link(uv, e, "UVs")
    return e


def tile_uv(m, size, x, y):
    return ex(m, unreal.MaterialExpressionTextureCoordinate, x, y, coordinate_index=1, u_tiling=1.0 / size, v_tiling=1.0 / size)


def direction(m, v, src, dst, x, y):
    t = ex(m, unreal.MaterialExpressionTransform, x + 180, y, transform_source_type=src, transform_type=dst)
    link(v, t, "")
    return t


def axes(m, c, x, y):
    """The mesh's own axes and its normal, for the custom nodes above."""
    S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    for i, (pin, v) in enumerate((("AX", (1, 0, 0)), ("AY", (0, 1, 0)), ("AZ", (0, 0, 1)))):
        k = ex(m, unreal.MaterialExpressionConstant3Vector, x, y + 90 * i, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))
        link(direction(m, k, S.TRANSFORMSOURCE_LOCAL, T.TRANSFORM_WORLD, x, y + 90 * i), c, pin)
    link(direction(m, ex(m, unreal.MaterialExpressionVertexNormalWS, x, y + 280), S.TRANSFORMSOURCE_WORLD, T.TRANSFORM_LOCAL, x, y + 280), c, "Nl")


def custom(m, code, ins, outs, x, y, name):
    c = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description=name)
    a = []
    for n in ins:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        a.append(ci)
    c.set_editor_property("inputs", a)
    o = []
    for n, dim in outs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3 if dim == 3 else unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        o.append(co)
    c.set_editor_property("additional_outputs", o)
    return c


def wetness(m, x, y):
    if eal.does_asset_exist(MPC):
        return ex(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=eal.load_asset(MPC), parameter_name="Wetness")
    return ex(m, unreal.MaterialExpressionConstant, x, y, r=0.0)


def scalar(m, name, v, x, y):
    return ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(v))


def tex(name):
    return eal.load_asset(TEX_DIR + "/" + name)


def out(m, node, pins, prop):
    """The first of a node's outputs that exists, to a material property (a custom node's main output has gone by two names)."""
    if not any(mel.connect_material_property(node, p, prop) for p in pins):
        log("could not connect %s to %s" % (pins, prop))


BREATH_HLSL = r"""
// she breathes: the chest, the blankets on it and the strap across it rise and sink (P is the stretcher's own space in cm, its origin on
// the guide line), quicker in than out, sixteen times a minute
float3 q = (P - float3(31.0, 0.0, -126.0)) / float3(24.0, 19.0, 16.0);
float m = exp(-dot(q, q));
float t = frac(T / 3.7);
float w = t < 0.42 ? smoothstep(0.0, 1.0, t / 0.42) : 1.0 - smoothstep(0.0, 1.0, (t - 0.42) / 0.58);
return AZ * (m * w * Amt);
"""


def worn(name="M_Fire_Worn", breath=False):
    ST = unreal.MaterialSamplerType
    S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    m = fresh(name)
    put(m, "tangent_space_normal", False)
    for k in ("used_with_instanced_static_meshes", "used_with_nanite"):
        put(m, k, True)
    c = custom(m, WORN_HLSL, ("Nw", "Nl", "AX", "AY", "AZ", "Base", "Rough", "Metal", "TreadT", "DetailT", "DropsT", "Wet", "WetAmt", "TreadAmt", "DetailAmt"),
               (("OutBase", 3), ("OutRough", 1), ("OutMetal", 1)), -300, 0, "TD fire worn")
    first = next(s for s in SETS if eal.does_asset_exist(TEX_DIR + "/T_Fire_%s_BC" % s))
    bc = sampler(m, "BaseColor", tex("T_Fire_%s_BC" % first), ST.SAMPLERTYPE_COLOR, -1400, -500)
    orm = sampler(m, "ORM", tex("T_Fire_%s_ORM" % first), ST.SAMPLERTYPE_MASKS, -1400, -200)
    nrm = sampler(m, "Normal", tex("T_Fire_%s_N" % first), ST.SAMPLERTYPE_NORMAL, -1400, 100)
    link(bc, c, "Base", "RGB")
    link(orm, c, "Rough", "G")
    link(orm, c, "Metal", "B")
    t = ex(m, unreal.MaterialExpressionTransform, -1050, 100, transform_source_type=S.TRANSFORMSOURCE_TANGENT, transform_type=T.TRANSFORM_WORLD)
    link(nrm, t, "", "RGB")
    link(t, c, "Nw")
    axes(m, c, -1400, 1100)
    for i, (n, size) in enumerate((("Tread", 0.22), ("Detail", 0.25), ("Drops", 0.20))):
        s = sampler(m, n, tex("T_Fire_" + n), ST.SAMPLERTYPE_LINEAR_COLOR, -1400, 350 + 250 * i, tile_uv(m, size, -1700, 350 + 250 * i))
        link(s, c, n + "T", "RGBA")
    link(wetness(m, -700, 500), c, "Wet")
    link(scalar(m, "WetAmt", 1.0, -700, 600), c, "WetAmt")
    link(scalar(m, "TreadAmt", 0.0, -700, 700), c, "TreadAmt")
    link(scalar(m, "DetailAmt", 1.0, -700, 800), c, "DetailAmt")
    out(m, c, ("OutBase",), MP.MP_BASE_COLOR)
    out(m, c, ("OutRough",), MP.MP_ROUGHNESS)
    out(m, c, ("OutMetal",), MP.MP_METALLIC)
    out(m, c, ("return", ""), MP.MP_NORMAL)
    out(m, orm, ("R",), MP.MP_AMBIENT_OCCLUSION)
    if breath:
        w = custom(m, BREATH_HLSL, ("P", "T", "AZ", "Amt"), (), -300, 900, "TD fire breath")
        link(ex(m, unreal.MaterialExpressionLocalPosition, -700, 950), w, "P")
        link(ex(m, unreal.MaterialExpressionTime, -700, 1050), w, "T")
        k = ex(m, unreal.MaterialExpressionConstant3Vector, -900, 1150, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
        link(direction(m, k, S.TRANSFORMSOURCE_LOCAL, T.TRANSFORM_WORLD, -900, 1150), w, "AZ")
        link(scalar(m, "Breath", 0.7, -700, 1250), w, "Amt")
        out(m, w, ("", "return"), MP.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def instance(name, parent):
    p = MAT_DIR + "/" + name
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    return mi


LENS_HLSL = r"""
// what sits behind a clear lens: rows of small lights in the lens's own plane, dark between them. From far off they run together.
float3 n = abs(Nl);
float3 f = abs(frac(P / Cell) - 0.5) * 2.0;
float3 w = saturate((n - 0.55) / 0.2);
float3 d = f * (1.0 - w);
float spot = smoothstep(0.95, 0.10, length(d));
float seam = 1.0 - smoothstep(0.84, 0.96, max(d.x, max(d.y, d.z)));
float far = saturate((Dist - 700.0) / 1100.0);
float k = lerp((0.025 + 2.3 * spot * spot) * lerp(0.35, 1.0, seam), 0.80, far);
Shade = lerp(1.0, lerp(lerp(0.40, 1.25, spot) * lerp(0.6, 1.0, seam), 1.0, far), Amt);
return lerp(1.0, k, Amt).xxx;
"""


def lens():
    if kept("M_Fire_Lens", *["M_Fire_Lens%s%s" % (k, on) for k in LENSES for on in ("", "_On")]):
        return
    S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    m = fresh("M_Fire_Lens")
    for k in ("used_with_instanced_static_meshes", "used_with_nanite"):
        put(m, k, True)
    c = custom(m, LENS_HLSL, ("P", "Nl", "Dist", "Cell", "Amt"), (("Shade", 1),), -700, 500, "TD lights behind a lens")
    link(ex(m, unreal.MaterialExpressionLocalPosition, -1200, 450), c, "P")
    link(direction(m, ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 560), S.TRANSFORMSOURCE_WORLD, T.TRANSFORM_LOCAL, -1300, 560), c, "Nl")
    link(ex(m, unreal.MaterialExpressionPixelDepth, -1200, 680), c, "Dist")
    link(scalar(m, "Cell", 2.3, -1200, 780), c, "Cell")
    link(scalar(m, "Lights", 1.0, -1200, 860), c, "Amt")
    col = ex(m, unreal.MaterialExpressionVectorParameter, -800, 0, parameter_name="Colour", default_value=unreal.LinearColor(1, 1, 1, 1))
    dark = ex(m, unreal.MaterialExpressionMultiply, -500, 0, const_b=0.42)          # unlit, a lens is its colour in the shade
    link(col, dark, "A", "")
    dark2 = ex(m, unreal.MaterialExpressionMultiply, -350, 0)
    link(dark, dark2, "A")
    link(c, dark2, "B", "Shade")
    out(m, dark2, ("",), MP.MP_BASE_COLOR)
    out(m, ex(m, unreal.MaterialExpressionConstant, -500, 150, r=0.09), ("",), MP.MP_ROUGHNESS)
    lit = ex(m, unreal.MaterialExpressionMultiply, -500, 300)
    link(col, lit, "A", "")
    link(scalar(m, "Glow", 0.0, -800, 300), lit, "B")
    lit2 = ex(m, unreal.MaterialExpressionMultiply, -350, 300)
    link(lit, lit2, "A")
    if not mel.connect_material_expressions(c, "return", lit2, "B"):
        link(c, lit2, "B", "")
    out(m, lit2, ("",), MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    for n, (c_, on) in LENSES.items():
        for suffix, glow in (("", 0.0), ("_On", on)):
            mi = instance("M_Fire_Lens%s%s" % (n, suffix), m)
            mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(c_[0], c_[1], c_[2], 1.0))
            mel.set_material_instance_scalar_parameter_value(mi, "Glow", glow)
            mel.set_material_instance_scalar_parameter_value(mi, "Lights", 0.0 if n in ("Head", "Marker") else 1.0)       # a headlamp is one lamp
            mel.set_material_instance_scalar_parameter_value(mi, "Cell", 3.4 if n in ("Scene", "Work") else 2.3)
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi)


def glass():
    if kept("M_Fire_Glass"):
        return
    ST = unreal.MaterialSamplerType
    m = fresh("M_Fire_Glass")
    put(m, "blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    put(m, "translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    put(m, "two_sided", True)
    put(m, "tangent_space_normal", False)
    c = custom(m, GLASS_HLSL, ("Nw", "Nl", "AX", "AY", "AZ", "DetailT", "DropsT", "Wet"), (("OutBase", 3), ("OutRough", 1), ("OutOpacity", 1)), -300, 0, "TD fire glass")
    link(ex(m, unreal.MaterialExpressionVertexNormalWS, -900, -100), c, "Nw")
    axes(m, c, -1400, 700)
    for i, (n, size) in enumerate((("Detail", 0.9), ("Drops", 0.20))):
        link(sampler(m, n, tex("T_Fire_" + n), ST.SAMPLERTYPE_LINEAR_COLOR, -1100, 100 + 250 * i, tile_uv(m, size, -1400, 100 + 250 * i)), c, n + "T", "RGBA")
    link(wetness(m, -700, 600), c, "Wet")
    out(m, c, ("OutBase",), MP.MP_BASE_COLOR)
    out(m, c, ("OutRough",), MP.MP_ROUGHNESS)
    out(m, c, ("OutOpacity",), MP.MP_OPACITY)
    out(m, c, ("return", ""), MP.MP_NORMAL)
    out(m, ex(m, unreal.MaterialExpressionConstant, -500, 450, r=0.4), ("",), MP.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)


WIND_HLSL = r"""
// a length of tape in the wind: tied at both ends, so it moves most in the middle; gusts come and go, no two lengths together
float x = saturate(P.x / 300.0);
float m = pow(max(sin(x * 3.14159), 0.0), 0.7);
float r = frac(O.x * 0.0131 + O.y * 0.0217) * 6.28;
float gust = 0.55 + 0.45 * sin(T * 0.62 + r) * sin(T * 0.23 + 1.7 * r);
float a = 2.6 * sin(T * 5.3 + P.x * 0.047 + r) + 1.3 * sin(T * 9.1 - P.x * 0.105 + 2.0 * r) + 0.5 * sin(T * 17.0 + P.x * 0.24);
float b = 0.9 * sin(T * 4.1 + P.x * 0.035 + 1.3 * r) + 0.5 * sin(T * 11.0 + P.x * 0.13);
return (AY * a + AZ * b) * m * gust * Amt;
"""


def tape():
    if kept("M_Fire_Tape", "M_Fire_TapeWind"):
        return
    ST = unreal.MaterialSamplerType
    m = fresh("M_Fire_Tape")
    for k in ("used_with_instanced_static_meshes", "used_with_nanite"):
        put(m, k, True)
    t = sampler(m, "Print", tex("T_Fire_Tape"), ST.SAMPLERTYPE_COLOR, -700, 0)
    out(m, t, ("RGB",), MP.MP_BASE_COLOR)
    dry = ex(m, unreal.MaterialExpressionLinearInterpolate, -300, 200, const_a=0.34, const_b=0.12)
    link(wetness(m, -600, 250), dry, "Alpha")
    out(m, dry, ("",), MP.MP_ROUGHNESS)
    S, T = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    c = custom(m, WIND_HLSL, ("P", "O", "T", "AY", "AZ", "Amt"), (), -300, 500, "TD fire tape in the wind")
    link(ex(m, unreal.MaterialExpressionLocalPosition, -900, 450), c, "P")
    link(ex(m, unreal.MaterialExpressionObjectPositionWS, -900, 550), c, "O")
    link(ex(m, unreal.MaterialExpressionTime, -900, 650), c, "T")
    for i, (pin, v) in enumerate((("AY", (0, 1, 0)), ("AZ", (0, 0, 1)))):
        k = ex(m, unreal.MaterialExpressionConstant3Vector, -1100, 750 + 100 * i, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))
        link(direction(m, k, S.TRANSFORMSOURCE_LOCAL, T.TRANSFORM_WORLD, -1100, 750 + 100 * i), c, pin)
    link(scalar(m, "Flutter", 0.0, -900, 950), c, "Amt")
    out(m, c, ("", "return"), MP.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    mi = instance("M_Fire_TapeWind", m)
    mel.set_material_instance_scalar_parameter_value(mi, "Flutter", 1.0)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)


def kept(*names):
    """True if these materials are there already and stay as they are. The game's classes load some of them when the editor starts (the lenses of
    TDEmergencyLights), and emptying a material that was loaded then stops the editor. After a change to their code here: TD_FIRE_FORCE=1, with that class
    not loading them."""
    return not FORCE and all(eal.does_asset_exist(MAT_DIR + "/" + n) for n in names)


def materials():
    parent = eal.load_asset(MAT_DIR + "/M_Fire_Worn") if kept("M_Fire_Worn") else worn()
    n = 0
    for s, (det, wet) in SETS.items():
        if not eal.does_asset_exist(TEX_DIR + "/T_Fire_%s_BC" % s):
            continue
        for name, tr in [("M_Fire_" + s, 0.0)] + ([("M_Fire_Tread", 1.0)] if s == "Metal" else []) + ([("M_Fire_Load", 0.0)] if s == "Hero" else []):
            mi = instance(name, parent if name != "M_Fire_Load" else eal.load_asset(MAT_DIR + "/M_Fire_WornAlive") if kept("M_Fire_WornAlive") else worn("M_Fire_WornAlive", True))
            for p, tag in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
                mel.set_material_instance_texture_parameter_value(mi, p, tex("T_Fire_%s_%s" % (s, tag)))
            for p, v in (("TreadAmt", tr), ("DetailAmt", det), ("WetAmt", wet)):
                mel.set_material_instance_scalar_parameter_value(mi, p, v)
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi)
            n += 1
    lens()
    glass()
    if eal.does_asset_exist(TEX_DIR + "/T_Fire_Tape"):
        tape()
    log("materials: M_Fire_Worn with %d instances, %d lenses dark and lit, glass" % (n, len(LENSES)))


# ------------------------------------------------------------------ meshes
def mesh_options():
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False),
                 ("import_textures", False), ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        put(ui, k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("auto_generate_collision", False),
                 ("one_convex_hull_per_ucx", True), ("generate_lightmap_u_vs", False), ("build_nanite", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        put(d, k, v)
    return ui


def meshes(what, manifest):
    folder = DIRS[what]
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)       # the old FBX importer reads UCX_ hulls the way we name them
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    same, blank = [], False
    for name, info in manifest["meshes"].items():
        path, fbx = folder + "/" + name, os.path.join(SRC, name + ".fbx")
        if current(fbx, path):
            same.append(name)
            continue
        if eal.does_asset_exist(path):
            if not blank:                                                                # with a level open that uses it, the delete would empty its places there
                unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
                blank = True
            eal.delete_asset(path)                                                   # a reimport would keep the old slots
        mesh = run_import(fbx, folder, name, mesh_options())
        if mesh is None:
            log("FAILED to import " + name)
            continue
        slots, lost = [], []
        sm = list(mesh.get_editor_property("static_materials"))
        for s in sm:
            sn = str(s.get_editor_property("material_slot_name"))
            key = sn if eal.does_asset_exist(MAT_DIR + "/" + sn) else sn.split(".")[0]
            if eal.does_asset_exist(MAT_DIR + "/" + key):
                s.set_editor_property("material_interface", eal.load_asset(MAT_DIR + "/" + key))
            else:
                lost.append(sn)
            slots.append(sn)
        mesh.set_editor_property("static_materials", sm)
        if not any("Glass" in s for s in slots) and info["tris"] > 300:
            ns = mesh.get_editor_property("nanite_settings")
            put(ns, "enabled", True)
            put(ns, "position_precision", 7)                                         # 1/128 cm: gauge ticks stand 0.1 mm off their dials
            put(ns, "normal_precision", 10)
            mesh.set_editor_property("nanite_settings", ns)
        sockets = []
        for sn, v in (manifest.get("sockets", {}).get(name) or {}).items():
            so = unreal.new_object(unreal.StaticMeshSocket, mesh)
            so.set_editor_property("socket_name", sn)
            so.set_editor_property("relative_location", unreal.Vector(100.0 * v[0], -100.0 * v[1], 100.0 * v[2]))
            so.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-v[3]))
            mesh.add_socket(so)
            sockets.append(sn)
        eal.save_loaded_asset(mesh, False)
        b = mesh.get_bounding_box()
        d = b.max - b.min
        log("%s: %.0f x %.0f x %.0f cm, %d triangles, %d slots%s, %d hulls, %d sockets" % (
            name, d.x, d.y, d.z, info["tris"], len(slots), (" (no material: %s)" % ", ".join(lost)) if lost else "", sms.get_simple_collision_count(mesh) + sms.get_convex_collision_count(mesh), len(sockets)))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    if same:
        log("unchanged: " + ", ".join(same))


# ------------------------------------------------------------------ placing it (also for the mission's level script)
def _at(loc, yaw, v):
    """A point in the vehicle's own Unreal space (cm) as a place in the level."""
    a = math.radians(yaw)
    return (loc[0] + v[0] * math.cos(a) - v[1] * math.sin(a), loc[1] + v[0] * math.sin(a) + v[1] * math.cos(a), loc[2] + v[2])


def place_engine(b, loc, yaw, name="Rescue1", folder="FireEngine", mast=True, lit=("Head", "Tail", "Work", "Scene", "Marker"), tags=("TD_Emergency",), lights=True):
    """Stands RESCUE 1 at loc (Unreal cm, on the ground) nose along yaw, with the LevelBuilder b of td_ue_import: the engine, its glass and
    its light mast, each its own actor. lit: the lenses that simply burn. tags: TD_Emergency hands the red, blue, white and amber
    lenses to the level's ATDEmergencyLights. lights: the light its lamps give. Returns the actors by name."""
    with open(os.path.join(SRC, "TD_Fire_engine.json")) as f:
        man = json.load(f)
    so = man["sockets"]["SM_FireEngine"]
    made = {}
    todo = [("SM_FireEngine", (0, 0, 0)), ("SM_FireEngine_Glass", (0, 0, 0))]
    if mast:
        m = so["Mast"]
        todo.append(("SM_FireEngine_Mast", (100 * m[0], -100 * m[1], 100 * m[2])))
    for mesh, off in todo:
        a = b.spawn_mesh(eal.load_asset(DIRS["engine"] + "/" + mesh), name + mesh[len("SM_FireEngine"):], _at(loc, yaw, off), (0.0, 0.0, yaw), 1.0, folder, tuple(tags))
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if mesh.endswith("_Glass"):
            c.set_collision_profile_name("NoCollision")
            c.set_editor_property("cast_shadow", False)
        for k in lit:
            i = c.get_material_index("M_Fire_Lens" + k)
            if i >= 0:
                c.set_material(i, eal.load_asset(MAT_DIR + "/M_Fire_Lens%s_On" % k))
        made[mesh] = a
    if not lights:
        return made
    def lamp(sock, kind, lumens, col, inner=20.0, outer=40.0, radius=3000.0, pitch=0.0, tag="", src=6.0, shadows=True, turn=0.0):
        v = so[sock] if isinstance(sock, str) else sock
        label = sock if isinstance(sock, str) else "Light_Mast"
        p = _at(loc, yaw, (100 * v[0], -100 * v[1], 100 * v[2]))
        cls, comp = (unreal.SpotLight, unreal.SpotLightComponent) if kind == "spot" else (unreal.PointLight, unreal.PointLightComponent)
        a = b.spawn_class(cls, "%s_%s" % (name, label), p, (0.0, pitch, yaw - v[3] + turn), folder + "/Lights", (tag,) if tag else ())
        c = a.get_component_by_class(comp)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k, q in (("intensity_units", unreal.LightUnits.LUMENS), ("intensity", lumens), ("light_color", unreal.Color(r=col[0], g=col[1], b=col[2], a=255)),
                     ("attenuation_radius", radius), ("source_radius", src), ("cast_shadows", shadows), ("volumetric_scattering_intensity", 0.4)):
            put(c, k, q)
        if kind == "spot":
            put(c, "inner_cone_angle", inner)
            put(c, "outer_cone_angle", outer)
        made[label] = a
        return a
    white = (232, 240, 255)
    if "Head" in lit:
        lamp("Light_HeadL", "spot", 2600.0, white, 12.0, 34.0, 6000.0, -3.0)
        lamp("Light_HeadR", "spot", 2600.0, white, 12.0, 34.0, 6000.0, -3.0)
    if "Work" in lit:
        lamp("Light_Panel", "spot", 260.0, (255, 240, 214), 40.0, 72.0, 350.0, -62.0)
        lamp("Light_CompL", "point", 90.0, (255, 244, 224), radius=220.0, shadows=False)
        lamp("Light_CompR", "point", 90.0, (255, 244, 224), radius=220.0, shadows=False)
        if "Light_Cab" in so:
            lamp("Light_Cab", "point", 45.0, (255, 236, 208), radius=320.0)
    if "Scene" in lit:
        for s in ("Light_SceneL", "Light_SceneR"):
            lamp(s, "spot", 5200.0, white, 45.0, 72.0, 2600.0, -32.0, src=18.0)
        lamp("Light_SceneRear", "spot", 4200.0, white, 45.0, 72.0, 2600.0, -35.0, src=18.0)
        if mast:
            m = so["Mast"]
            lamp((m[0] + 0.25, m[1], m[2] + 2.75, 0.0), "spot", 14000.0, white, 45.0, 70.0, 5000.0, -32.0, src=25.0)
    # turning beams on the light bar and the rear beacons, for ATDEmergencyLights
    if "TD_Emergency" in tags:
        for sock, col, t in (("Light_BarL", (255, 22, 10), 0.0), ("Light_BarR", (18, 60, 255), 180.0), ("Light_BeaconL", (255, 22, 10), 90.0), ("Light_BeaconR", (18, 60, 255), 270.0)):
            lamp(sock, "spot", 2400.0, col, 4.0, 17.0, 4200.0, -4.0, tag="TD_Emergency", shadows=False, src=5.0, turn=t)
    return made


# ------------------------------------------------------------------ the review level
def level(when):
    import td_ue_import as tdi
    b = tdi.LevelBuilder()
    b.open_or_create(LEVELS[when])
    night = when == "night"
    road = b.spawn_mesh(eal.load_asset("/Engine/BasicShapes/Plane"), "Road", (0, 0, 0), (0, 0, 0), 80.0, "Ground")
    road.get_component_by_class(unreal.StaticMeshComponent).set_material(0, eal.load_asset("/Game/TheDrop/Materials/HC/M_REF_Asphalt"))
    if night:
        a = b.spawn_class(unreal.DirectionalLight, "Moon", (0, 0, 2000), (0.0, -50.0, 200.0), "Lighting")
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        put(c, "intensity", 0.15)
        put(c, "light_color", unreal.Color(r=175, g=190, b=255, a=255))
        put(c, "atmosphere_sun_light", True)
    else:
        a = b.spawn_class(unreal.DirectionalLight, "Sun", (0, 0, 2000), (0.0, -40.0, 215.0), "Lighting")
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        put(c, "atmosphere_sun_light", True)
    s = b.spawn_class(unreal.SkyLight, "SkyLight", (0, 0, 1000), folder="Lighting").get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    put(s, "real_time_capture", True)
    put(s, "intensity", 0.25 if night else 1.0)
    b.spawn_class(unreal.SkyAtmosphere, "SkyAtmosphere", (0, 0, 0), folder="Lighting")
    f = b.spawn_class(unreal.ExponentialHeightFog, "Fog", (0, 0, 0), folder="Lighting").get_component_by_class(unreal.ExponentialHeightFogComponent)
    put(f, "fog_density", 0.012 if night else 0.004)
    if night:
        put(f, "enable_volumetric_fog", True)
        v = b.spawn_class(unreal.PostProcessVolume, "Exposure", (0, 0, 0), folder="Lighting")
        put(v, "unbound", True)
        st = v.get_editor_property("settings")
        for k, val in (("override_auto_exposure_low_percent", True), ("auto_exposure_low_percent", 70.0), ("override_auto_exposure_high_percent", True),
                       ("auto_exposure_high_percent", 97.0), ("override_auto_exposure_bias", True), ("auto_exposure_bias", -0.3)):
            put(st, k, val)
        v.set_editor_property("settings", st)
    b.spawn_class(unreal.PlayerStart, "PlayerStart", (1100.0, -700.0, 100.0), (0.0, 0.0, 148.0), "Gameplay")
    got = place_engine(b, (0.0, 0.0, 0.0), 0.0, lit=("Head", "Tail", "Work", "Scene", "Marker") if night else ("Tail", "Work", "Marker"), lights=night)
    if hasattr(unreal, "TDEmergencyLights"):
        b.spawn_class(unreal.TDEmergencyLights, "TD_Beacons", (0, 0, 400.0), folder="FireEngine")
    n = 0
    for what in ("kit", "hero"):
        man = os.path.join(SRC, "TD_Fire_%s.json" % what)
        if not os.path.exists(man):
            continue
        with open(man) as fh:
            for p in json.load(fh).get("review", []):
                path = DIRS[what] + "/" + p["mesh"]
                if not eal.does_asset_exist(path):
                    continue
                a = b.spawn_mesh(eal.load_asset(path), p.get("name", p["mesh"]), (100 * p["at"][0], -100 * p["at"][1], 100 * p["at"][2]), (0.0, 0.0, -p.get("yaw", 0.0)), 1.0, "Kit", ())
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                i = c.get_material_index("M_Fire_LensScene")
                if i >= 0 and night:
                    c.set_material(i, eal.load_asset(MAT_DIR + "/M_Fire_LensScene_On"))
                n += 1
    b.save(LEVELS[when])
    log("%s: %d actors for the engine, %d pieces of kit, %s" % (LEVELS[when], len(got), n, b.rows[-1]["status"]))


def main():
    what = [w for w in os.environ.get("TD_FIRE_WHAT", "engine,kit,hero").split(",") if os.path.exists(os.path.join(SRC, "TD_Fire_%s.json" % w))]
    steps = os.environ.get("TD_FIRE_STEPS", "textures,materials,meshes").split(",")
    man = {}
    for w in what:
        with open(os.path.join(SRC, "TD_Fire_%s.json" % w)) as f:
            man[w] = json.load(f)
    if "textures" in steps:
        textures([s for w in what for s in man[w]["sets"]])
    if "materials" in steps:
        materials()
    if "meshes" in steps:
        for w in what:
            meshes(w, man[w])
        # The ground stretcher was first imported under the name that belongs to the hanging one of mission 1.3. Its picture no longer
        # matches the new texture set, so it goes as soon as nothing refers to it and the hanging one has not been exported yet.
        stale = DIRS["kit"] + "/SM_Rescue_Stretcher"
        if "kit" in what and not os.path.exists(os.path.join(SRC, "TD_Fire_hero.json")) and unreal.EditorAssetLibrary.does_asset_exist(stale):
            users = unreal.EditorAssetLibrary.find_package_referencers_for_asset(stale, False)
            if users:
                log("SM_Rescue_Stretcher is out of date but in use by %s" % ", ".join(str(u) for u in users))
            else:
                log("SM_Rescue_Stretcher (the ground stretcher under its old name) removed: %s" % unreal.EditorAssetLibrary.delete_asset(stale))
    if "level" in steps:
        for when in LEVELS:
            level(when)


if not os.environ.get("TD_UE_FIRE_NO_RUN"):
    try:
        main()
        log("done")
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s" % (TAG, e))
        for ln in traceback.format_exc().splitlines()[-12:]:
            unreal.log_error("%s %s" % (TAG, ln))
    finally:
        unreal.SystemLibrary.quit_editor()
