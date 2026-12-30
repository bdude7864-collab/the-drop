"""THE DROP - mission 1.1 in Unreal: the Graybridge bridge at two in the morning, over the real Low Bank.

  /Game/TheDrop/Maps/L_M1_Graybridge   the bridge (kit meshes from export/bridge, placed from TD_Bridge_Layout.json), the river, the
                                       night, the crew's van and gear, the rope's anchors, the player hanging under the deck.
                                       L_HalloranCourt (the city and its river) is streamed in as an always-loaded sublevel, turned
                                       so that Low Bank lies ahead along the bridge's +X. Never saved from here.

Before it: blender/td_bridge_textures.py, td_bridge_kit.py (and the other td_bridge_*.py), td_bridge_layout.py, td_m1_graybridge.py
(the collision and the anchors). Run it in the editor:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_graybridge.py -unattended

TD_GB_LEVEL=/Game/... builds another level than L_M1_Graybridge (it is made if it is not there), TD_GB_ALSO=/Game/... saves the level a
second time under that name. TD_GB_ONLY=textures,materials,meshes,sounds,level picks steps (all of them by default). Textures and meshes are only imported again when
their file has changed; TD_GB_FORCE=1 imports everything. Re-running replaces what this script placed (tag TD_GB) and nothing else.

The rope and the player touch SM_GB_Shell (from export/TD_M1_Graybridge.fbx), a plain mesh of flat boxes that is never drawn (complex as simple): the rivets and
lacing bars of the kit have no collision, so the rope runs over clean edges exactly where the flanges are.
"""
import json
import math
import os

import unreal

TAG = "[TD graybridge]"
MARK = "TD_GB"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
EXPORT = os.path.join(ROOT, "export", "bridge")
FBX = os.path.join(ROOT, "export", "TD_M1_Graybridge.fbx")
ANCHORS = os.path.join(ROOT, "export", "TD_M1_Graybridge_anchors.json")
DIR = "/Game/TheDrop/Environment/Graybridge"
MAT_DIR, MESH_DIR, TEX_DIR = DIR + "/Materials", DIR + "/Meshes", DIR + "/Textures"
SHELL = "SM_GB_Shell"
LEVEL = os.environ.get("TD_GB_LEVEL") or "/Game/TheDrop/Maps/L_M1_Graybridge"
# Slots whose name a material of the first grey box already has: what is built here goes under another name, so the old level and its
# SM_TD_M1_Graybridge stay as they were.
OWN_NAME = {"M_GB_Concrete": "M_GB_ConcreteWet", "M_GB_Cable": "M_GB_CableRope", "M_GB_Beacon": "M_GB_BeaconLens"}
CITY = "/Game/TheDrop/Maps/L_HalloranCourt"
CVAR = "Interchange.FeatureFlags.Import.FBX"
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
DECK_CM = 3000.0
TILE_M = 1.2
AUDIO_DIR = "/Game/TheDrop/Audio/Graybridge"
SOUNDS = ("S_TD_GB_Rumble", "S_TD_GB_CableHum")
VAN_MESH = "/Game/TheDrop/City/Meshes/SM_City_CarMinivan"     # the parked minivan from the city (Sketchfab, CC BY: CREDITS.md)
BAR_MESH = "/Game/TheDrop/Props/Rescue/SM_Rescue_LightBar_Amber"
BEACON_TAG = "TD_Beacon"                                      # ATDMissionBridge flashes lights and meshes that carry it

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
CMOT = unreal.CustomMaterialOutputType
tools = unreal.AssetToolsHelpers.get_asset_tools()
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def warn(msg):
    unreal.log_warning("%s %s" % (TAG, msg))


def put_prop(o, k, v):
    try:
        o.set_editor_property(k, v)
        return True
    except Exception as e:  # noqa: a renamed setting must not stop the level
        warn("%s.%s: %s" % (type(o).__name__, k, e))
        return False


def stamp(path):
    st = os.stat(path)
    return "%d:%d" % (st.st_size, int(st.st_mtime))


def fresh(asset, src):
    return not os.environ.get("TD_GB_FORCE") and asset is not None and eal.get_metadata_tag(asset, "TD_SourceStamp") == stamp(src)


# ------------------------------------------------------------------ textures
KINDS = {"BC": (True, unreal.TextureCompressionSettings.TC_DEFAULT), "ORM": (False, unreal.TextureCompressionSettings.TC_MASKS),
         "N": (False, unreal.TextureCompressionSettings.TC_NORMALMAP), "Flake": (False, unreal.TextureCompressionSettings.TC_BC7),
         "Masks": (False, unreal.TextureCompressionSettings.TC_BC7), "Marks": (True, unreal.TextureCompressionSettings.TC_BC7),
         "Signs": (True, unreal.TextureCompressionSettings.TC_BC7)}


def textures():
    n = 0
    for f in sorted(os.listdir(EXPORT)):
        if not (f.startswith("T_GB_") and f.endswith(".png")):
            continue
        name, src = f[:-4], os.path.join(EXPORT, f)
        path = TEX_DIR + "/" + name
        if eal.does_asset_exist(path) and fresh(eal.load_asset(path), src):
            continue
        task = unreal.AssetImportTask()
        for k, v in (("filename", src), ("destination_path", TEX_DIR), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])
        t = eal.load_asset(path)
        srgb, comp = KINDS[name.split("_")[-1]]
        put_prop(t, "srgb", srgb)
        put_prop(t, "compression_settings", comp)
        put_prop(t, "flip_green_channel", False)
        eal.set_metadata_tag(t, "TD_SourceStamp", stamp(src))
        eal.save_loaded_asset(t)
        n += 1
    log("textures: %d imported" % n)


def tex(name):
    p = TEX_DIR + "/" + name
    return eal.load_asset(p) if eal.does_asset_exist(p) else None


# ------------------------------------------------------------------ materials
def new_material(name, **props):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):                  # delete_all_material_expressions leaves some behind: one by one until none are left
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
    else:
        m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    # the usage flags while the graph is empty: each change compiles the material again
    solid = props.get("blend_mode", unreal.BlendMode.BLEND_OPAQUE) in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)
    for flag in ("used_with_nanite", "used_with_instanced_static_meshes") if solid else ("used_with_instanced_static_meshes",):
        if not m.get_editor_property(flag):
            put_prop(m, flag, True)
    for k, v in props.items():
        put_prop(m, k, v)
    return m


def wanted(name):
    """TD_GB_MATS=Paint,MoonSmear builds only those again (what is missing is always built)."""
    pick = [p for p in os.environ.get("TD_GB_MATS", "").split(",") if p]
    return not pick or name[5:] in pick or not eal.does_asset_exist(MAT_DIR + "/" + name)


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        put_prop(e, k, v)
    return e


def link(a, b, pin="", out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        warn("could not link %s.%s -> %s.%s" % (a.get_name(), out, b.get_name(), pin))


def c1(m, v, x, y):
    return ex(m, "Constant", x, y, r=float(v))


def c3(m, v, x, y):
    return ex(m, "Constant3Vector", x, y, constant=unreal.LinearColor(v[0], v[1], v[2], 1.0))


def scalar(m, name, v, x, y):
    return ex(m, "ScalarParameter", x, y, parameter_name=name, default_value=float(v))


def weather(m, name, x, y):
    return ex(m, "CollectionParameter", x, y, collection=eal.load_asset(WEATHER_MPC), parameter_name=name)


def custom(m, code, desc, inputs, outs, x, y, kind=None):
    """inputs {name: node or (node, output)}; outs {name: CMOT_*}"""
    c = ex(m, "Custom", x, y, code=code, description=desc, output_type=kind or CMOT.CMOT_FLOAT3)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    ao = []
    for n, t in outs.items():
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", n)
        o.set_editor_property("output_type", t)
        ao.append(o)
    c.set_editor_property("additional_outputs", ao)
    for n, src in inputs.items():
        node, pin = src if isinstance(src, tuple) else (src, "")
        link(node, c, n, pin)
    return c


def sample(m, name, uv, x, y, uv_out=""):
    kind = name.split("_")[-1]
    st = {"BC": "COLOR", "Marks": "COLOR", "Signs": "COLOR", "N": "NORMAL", "ORM": "MASKS", "Flake": "LINEAR_COLOR", "Masks": "LINEAR_COLOR"}[kind]
    s = ex(m, "TextureSample", x, y, texture=tex(name), sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + st),
           sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    link(uv, s, "UVs", uv_out)
    return s


def finish(m, base=None, rough=None, normal=None, ao=None, metal=None, spec=None, glow=None, opacity=None):
    for src, prop in ((base, MP.MP_BASE_COLOR), (rough, MP.MP_ROUGHNESS), (normal, MP.MP_NORMAL), (ao, MP.MP_AMBIENT_OCCLUSION), (metal, MP.MP_METALLIC),
                      (spec, MP.MP_SPECULAR), (glow, MP.MP_EMISSIVE_COLOR), (opacity, MP.MP_OPACITY_MASK)):
        if src is not None:
            node, pin = src if isinstance(src, tuple) else (src, "")
            mel.connect_material_property(node, pin, prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


WORLD_UV_HLSL = r"""
// XY: upright on every wall, for what runs down it; ZW: broad patches that do not follow the members, so no two panels match
float3 P = WPos;
float3 a = abs(N);
float h = a.x > a.y ? P.y : P.x;
return float4(h / 120.0, -P.z / 620.0, (P.x * 0.83 + P.y * 0.55) / 540.0, (P.z + 0.45 * P.y + 0.21 * P.x) / 540.0);
"""

PAINT_HLSL = r"""
// Ninety years of bridge paint. VC: R how far the paint has gone, G dirt, B rust weeping down, A open to the air.
// Flake.b is spread evenly over 0..1, so "Flake.b < gone" takes off exactly that share of the coat; its slope (rg) lifts the edge.
float up = saturate(N.z);
float dn = saturate(-N.z);
float side = saturate(1.0 - abs(N.z) * 1.5);
// it goes where water sits (VC.r: under the heads, at the edges, in the corners); the broad patches only make that better or worse,
// so the middle of a plate keeps its paint but for a scatter of small chips
float gone = saturate(VC.r * (0.52 + 1.05 * Broad.b + 0.30 * (Pir - 0.5)) + 0.05 * (Broad.g - 0.4) + 0.03 * dn + Age);
float d = Flake.b - gone;                                  // above 0 the paint still holds
float w = 0.003 + Depth * 0.000018;                       // no derivatives in Nanite's compute shading: blur the edge with distance instead
float paint = smoothstep(-w, w, d);
float under = saturate(-d);
// under it: a rim of red lead where the top coats went first, then rust
float lead = (1.0 - paint) * (1.0 - smoothstep(0.018, 0.06, under + (Broad.g - 0.5) * 0.04));
float3 c = lerp(RustC, float3(0.215, 0.060, 0.030) * (0.7 + 0.6 * Broad.g), lead * 0.85);
float3 p = PaintC * lerp(0.84, 1.14, Pir) * lerp(float3(1.0, 1.0, 1.0), float3(0.90, 1.02, 0.98), step(0.6, Pir));
float lift = paint * (1.0 - smoothstep(0.0, 0.055, d));    // stained and loose where it is about to go
p = lerp(p, p * float3(0.86, 0.68, 0.52), lift * 0.75);
c = lerp(c, p, paint);
float rough = lerp(RustM.g, PaintM.g, paint);
float ao = lerp(RustM.r, PaintM.r, paint) * lerp(0.35, 1.0, VC.a);
// rust and dirty water running down the walls
float st = smoothstep(0.30, 0.95, Streak.r);
float weep = side * saturate(VC.b * (0.30 + 1.25 * st));
c = lerp(c, float3(0.118, 0.047, 0.018) * (0.65 + 0.8 * Streak.r), weep * 0.85);
float run = side * smoothstep(0.52, 1.0, Streak.r) * smoothstep(0.25, 0.75, Broad.g);
c *= 1.0 - 0.42 * run;
// what settles: soot, grit, pigeon; on ledges and in the corners
float dirt = saturate(VC.g * (0.45 + 1.0 * Broad.g) + 0.25 * up);
c = lerp(c, float3(0.030, 0.027, 0.021) * (0.7 + 0.8 * Broad.g), dirt * 0.80);
rough = lerp(rough, 0.93, dirt * 0.7);
c *= lerp(0.40, 1.0, VC.a);
// a week of rain, dry for the moment: the runs and the undersides are still wet
float damp = saturate(Wet * (0.55 * st * side + 0.75 * VC.b + 0.55 * dn + 0.35 * dirt) * (0.45 + 0.9 * Broad.g));
c *= 1.0 - 0.38 * damp;
rough = lerp(rough, 0.16, damp * 0.8);
float3 n = lerp(RustN, PaintN, paint);
float2 g = Flake.rg * 2.0 - 1.0;
n.xy = n.xy * lerp(1.0, 0.45, saturate(damp + dirt * 0.5)) - g * exp(-(d * d) / 0.00022) * 1.15;
OutNormal = normalize(n);
OutRough = saturate(rough);
OutAO = ao;
return c;
"""

STAIN_HLSL = r"""
// Bridge concrete: the kit's tile, with lime leached out of the joints, rust off the steel and the wet of a week's rain.
float up = saturate(N.z);
float dn = saturate(-N.z);
float side = saturate(1.0 - abs(N.z) * 1.5);
float st = smoothstep(0.30, 0.95, Streak.r);
float3 c = Tile * lerp(0.42, 0.80, Broad.g) * lerp(0.75, 1.1, Broad.b);
float grime = saturate(VC.g * (0.5 + Broad.g) + 0.35 * side * st);
c = lerp(c, float3(0.030, 0.029, 0.025), grime * 0.62);
float lime = saturate(VC.r * (0.4 + 1.3 * Broad.g) - 0.15);
c = lerp(c, float3(0.42, 0.40, 0.35) * (0.7 + 0.5 * Streak.r), lime * 0.8);
float weep = saturate(VC.b * (0.35 + 1.1 * lerp(Broad.g, st, side)));
c = lerp(c, float3(0.105, 0.045, 0.018), weep * 0.75);
c *= lerp(0.45, 1.0, VC.a);
float damp = saturate(Wet * (0.45 * up + 0.35 * dn + 0.4 * st * side + 0.5 * VC.b) * (0.4 + Broad.g));
c *= 1.0 - 0.45 * damp;
OutRough = lerp(lerp(TileM.g, 0.95, grime * 0.5), 0.14, damp * 0.75);
OutAO = TileM.r * lerp(0.4, 1.0, VC.a);
return c;
"""


def tiled_uv(m, per_m, x, y):
    uv = ex(m, "TextureCoordinate", x, y, coordinate_index=0)
    k = ex(m, "Multiply", x + 150, y, const_b=float(per_m))
    link(uv, k, "A")
    return k


def world_masks(m, x, y):
    uv = custom(m, WORLD_UV_HLSL, "TD bridge world uv", {"WPos": ex(m, "WorldPosition", x - 220, y), "N": ex(m, "VertexNormalWS", x - 220, y + 80)}, {}, x, y,
                CMOT.CMOT_FLOAT4)
    a = ex(m, "ComponentMask", x + 160, y, r=True, g=True, b=False, a=False)
    b = ex(m, "ComponentMask", x + 160, y + 90, r=False, g=False, b=True, a=True)
    link(uv, a)
    link(uv, b)
    return sample(m, "T_GB_Masks", a, x + 330, y), sample(m, "T_GB_Masks", b, x + 330, y + 220)


def vertex_colour(m, x, y):
    """RGBA of the vertex colour as one float4."""
    vc = ex(m, "VertexColor", x, y)
    ap = ex(m, "AppendVector", x + 160, y)
    link(vc, ap, "A", "")
    link(vc, ap, "B", "A")
    return ap


def mat_paint():
    m = new_material("M_GB_Paint")
    uv = tiled_uv(m, 1.0 / TILE_M, -1500, 0)
    t = {k: sample(m, "T_GB_" + n, uv, -1100, i * 230 - 700) for i, (k, n) in enumerate((("PaintC", "Paint_BC"), ("PaintN", "Paint_N"), ("PaintM", "Paint_ORM"),
                                                                                    ("RustC", "Rust_BC"), ("RustN", "Rust_N"), ("RustM", "Rust_ORM"), ("Flake", "Flake")))}
    streak, broad = world_masks(m, -1500, 1000)
    ins = dict(t)
    ins.update({"Streak": streak, "Broad": broad, "VC": vertex_colour(m, -1100, 1500), "N": ex(m, "VertexNormalWS", -1100, 1650),
                "Pir": ex(m, "PerInstanceRandom", -1100, 1730), "Depth": ex(m, "PixelDepth", -1100, 1980), "Wet": weather(m, "Wetness", -1100, 1810), "Age": scalar(m, "Age", 0.0, -1100, 1900)})
    c = custom(m, PAINT_HLSL, "TD bridge paint", ins, {"OutRough": CMOT.CMOT_FLOAT1, "OutNormal": CMOT.CMOT_FLOAT3, "OutAO": CMOT.CMOT_FLOAT1}, -400, 0)
    return finish(m, c, (c, "OutRough"), (c, "OutNormal"), (c, "OutAO"), spec=c1(m, 0.42, -400, 500))


def hc(name):
    return eal.load_asset("/Game/TheDrop/Textures/HC/" + name)


def mat_concrete(name="M_GB_ConcreteWet", tile="T_HC_Concrete", per_m=0.25):
    m = new_material(name)
    uv = tiled_uv(m, per_m, -1500, 0)
    st = unreal.MaterialSamplerType
    t = {}
    for i, (k, s, ty) in enumerate((("Tile", "_BC", st.SAMPLERTYPE_COLOR), ("TileN", "_N", st.SAMPLERTYPE_NORMAL), ("TileM", "_ORM", st.SAMPLERTYPE_MASKS))):
        t[k] = ex(m, "TextureSample", -1100, i * 230 - 300, texture=hc(tile + s), sampler_type=ty, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        link(uv, t[k], "UVs")
    streak, broad = world_masks(m, -1500, 700)
    c = custom(m, STAIN_HLSL, "TD bridge concrete", {"Tile": t["Tile"], "TileM": t["TileM"], "Streak": streak, "Broad": broad, "VC": vertex_colour(m, -1100, 1200),
                                                    "N": ex(m, "VertexNormalWS", -1100, 1350), "Wet": weather(m, "Wetness", -1100, 1430)},
               {"OutRough": CMOT.CMOT_FLOAT1, "OutAO": CMOT.CMOT_FLOAT1}, -400, 0)
    return finish(m, c, (c, "OutRough"), t["TileN"], (c, "OutAO"))


# plain ones: colour, roughness, metallic, how much the broad patches vary it
FLAT = {
    "M_GB_Galv": ((0.30, 0.31, 0.31), 0.48, 0.85, 0.5), "M_GB_Timber": ((0.125, 0.092, 0.060), 0.86, 0.0, 0.8), "M_GB_Twig": ((0.060, 0.042, 0.026), 0.92, 0.0, 0.8),
    "M_GB_Lime": ((0.44, 0.42, 0.37), 0.72, 0.0, 0.5), "M_GB_Rubber": ((0.018, 0.018, 0.019), 0.78, 0.0, 0.4), "M_GB_Cable": ((0.105, 0.118, 0.108), 0.62, 0.0, 0.8),
    "M_GB_Orange": ((0.62, 0.115, 0.012), 0.55, 0.0, 0.45), "M_GB_Webbing": ((0.42, 0.035, 0.022), 0.88, 0.0, 0.4), "M_GB_Line": ((0.50, 0.49, 0.44), 0.62, 0.0, 0.7),
    "M_GB_Sheet": ((0.30, 0.31, 0.27), 0.55, 0.0, 0.7), "M_GB_LineYellow": ((0.50, 0.31, 0.025), 0.62, 0.0, 0.7),
}
FLAT_HLSL = r"""
float k = lerp(1.0, 0.55 + 0.9 * Broad.g, Vary);
float3 c = Col * k * lerp(0.4, 1.0, VC.a);
c = lerp(c, float3(0.032, 0.028, 0.022), saturate(VC.g * (0.4 + Broad.g)) * 0.7);
c = lerp(c, float3(0.115, 0.046, 0.018), saturate(VC.b * (0.4 + 1.1 * Streak.r) + (VC.r - 0.35) * Broad.b) * 0.7);
float damp = saturate(Wet * (0.35 + 0.65 * Streak.r) * (0.3 + 0.9 * Broad.g));
OutRough = lerp(Rough, 0.18, damp * 0.6);
OutMetal = Metal * (1.0 - saturate(VC.g + VC.b));
return c * (1.0 - 0.30 * damp * (1.0 - Metal));
"""


def mat_flat(name, spec):
    col, rough, metal, vary = spec
    m = new_material(name, two_sided=name == "M_GB_Sheet")
    streak, broad = world_masks(m, -1200, 300)
    c = custom(m, FLAT_HLSL, "TD bridge plain", {"Col": c3(m, col, -700, -200), "Rough": c1(m, rough, -700, -80), "Metal": c1(m, metal, -700, 0), "Vary": c1(m, vary, -700, 80),
                                                "Streak": streak, "Broad": broad, "VC": vertex_colour(m, -1000, 800), "Wet": weather(m, "Wetness", -700, 900)},
               {"OutRough": CMOT.CMOT_FLOAT1, "OutMetal": CMOT.CMOT_FLOAT1}, -300, 0)
    return finish(m, c, (c, "OutRough"), metal=(c, "OutMetal"))


CLOTH = ("M_GB_Orange", "M_GB_Sheet", "M_GB_Webbing")
CLOTH_HLSL = r"""
// Coated cloth (the canvas over the edge, the tackle bags, sheets and slings): a weave that shows close by, scuffed and grubby, a dark track
// down the middle of the canvas where the ropes run. UV: metres
float close = saturate(1.0 - (Dist - 50.0) / 220.0);
float2 a = UV * 6.2832 / 0.0034;
float2 slope = float2(cos(a.x) * sin(a.y), sin(a.x) * cos(a.y)) * 0.34 * close;
float fine = Flake.b;
float3 c = Col * lerp(0.72, 1.10, fine) * (0.62 + 0.66 * Broad.g) * lerp(0.4, 1.0, VC.a);
c *= 1.0 - 0.16 * close * saturate(sin(a.x) * sin(a.y));                              // the hollows between the threads
c = lerp(c, dot(c, 0.3333) * 0.55 + Col * 0.5, 0.35 * smoothstep(0.80, 0.97, fine));  // where the coat is rubbed thin
float track = exp(-UV.x * UV.x / 0.0009) * (0.45 + 0.75 * fine);
float dirt = saturate(VC.g * (0.35 + Broad.g) * (0.4 + 0.9 * fine) + 0.7 * track);
c = lerp(c, float3(0.030, 0.027, 0.023), dirt * 0.72);
c = lerp(c, float3(0.115, 0.046, 0.018), saturate(VC.b * (0.4 + 1.1 * Streak.r)) * 0.6);
float damp = saturate(Wet * (0.35 + 0.65 * Streak.r) * (0.3 + 0.9 * Broad.g));
OutRough = lerp(lerp(Rough, 0.85, dirt), 0.22, damp * 0.55);
OutNormal = normalize(float3(slope * (1.0 - 0.5 * damp) + (Flake.rg * 2.0 - 1.0) * 0.18, 1.0));
return c * (1.0 - 0.28 * damp);
"""


def mat_cloth(name, spec):
    col, rough = spec[:2]
    m = new_material(name, two_sided=name == "M_GB_Sheet")
    streak, broad = world_masks(m, -1200, 300)
    c = custom(m, CLOTH_HLSL, "TD bridge cloth", {"Col": c3(m, col, -700, -200), "Rough": c1(m, rough, -700, -80), "UV": ex(m, "TextureCoordinate", -700, -20, coordinate_index=0),
                                                 "Flake": sample(m, "T_GB_Flake", tiled_uv(m, 1.0 / 0.55, -1200, -400), -900, -400), "Streak": streak, "Broad": broad,
                                                 "VC": vertex_colour(m, -1000, 800), "Wet": weather(m, "Wetness", -700, 900), "Dist": ex(m, "PixelDepth", -700, 1000)},
               {"OutRough": CMOT.CMOT_FLOAT1, "OutNormal": CMOT.CMOT_FLOAT3}, -300, 0)
    return finish(m, c, (c, "OutRough"), (c, "OutNormal"))


BOARD_UV_HLSL = r"""
// Each scaffold board is one board of the photograph (thirteen lie across it, their grain along u). The UVs are metres along and across the
// board; blender/td_bridge_core.py's box() starts each face at a place of its own across, which is taken off again here
float v = 1.0 - UV.y;                                       // the import turned it over
float c = v > 1.365 ? 1.51 : v > 1.02 ? 1.22 : v > 0.76 ? 0.92 : v > 0.45 ? 0.63 : 0.31;
return float2(UV.x / 3.05 + 0.31 * c, (v > 1.365 ? 0.3083 : 0.7689) + (v - c) / 3.05);
"""
TIMBER_HLSL = r"""
// scaffold boards that have lain out for years: silver grey over the photograph's brown, old paint and dirt on them, wet
float g = dot(A, float3(0.30, 0.59, 0.11));
float3 c = lerp(A, g.xxx * float3(1.06, 1.0, 0.92), 0.45) * 1.55 * lerp(0.75, 1.2, Broad.g) * lerp(0.4, 1.0, VC.a);
c = lerp(c, float3(0.032, 0.028, 0.022), saturate(VC.g * (0.4 + Broad.g)) * 0.6);
c = lerp(c, float3(0.40, 0.44, 0.40), smoothstep(0.72, 0.78, Broad.b * 0.6 + Streak.r * 0.4) * 0.7);         // drips off the painters' brushes
float damp = saturate(Wet * (0.45 + 0.65 * Streak.r) * (0.3 + 0.9 * Broad.g));
OutRough = lerp(clamp(M.g, 0.55, 1.0), 0.24, damp * 0.6);
OutAO = M.r * lerp(0.5, 1.0, VC.a);
return c * (1.0 - 0.45 * damp);
"""
PLANKS = "/Game/TheDrop/Environment/L2/Textures/T_L2_Planks_"          # tools/td_polyhaven.py's weathered_brown_planks, imported by td_ue_l2_surfaces.py


def mat_timber(name="M_GB_Timber"):
    """The painters' boards from a photograph; None while its pictures are not in the project."""
    if not all(eal.does_asset_exist(PLANKS + k) for k in ("BC", "N", "ORM")):
        return None
    m = new_material(name)
    uv = custom(m, BOARD_UV_HLSL, "TD one board of the photograph", {"UV": ex(m, "TextureCoordinate", -1800, 0, coordinate_index=0)}, {}, -1550, 0, CMOT.CMOT_FLOAT2)
    t = {}
    for i, (k, tag_, ty) in enumerate((("A", "BC", "COLOR"), ("Nt", "N", "NORMAL"), ("M", "ORM", "MASKS"))):
        t[k] = ex(m, "TextureSample", -1100, i * 230 - 300, texture=eal.load_asset(PLANKS + tag_), sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + ty),
                  sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        link(uv, t[k], "UVs")
    streak, broad = world_masks(m, -1500, 700)
    c = custom(m, TIMBER_HLSL, "TD scaffold board", {"A": t["A"], "M": t["M"], "Streak": streak, "Broad": broad, "VC": vertex_colour(m, -1100, 1200), "Wet": weather(m, "Wetness", -1100, 1430)},
               {"OutRough": CMOT.CMOT_FLOAT1, "OutAO": CMOT.CMOT_FLOAT1}, -400, 0)
    return finish(m, c, (c, "OutRough"), t["Nt"], (c, "OutAO"))


def mat_glow(name, colour, glow, param="Glow"):
    """A lamp's face or a lit pane: its colour times the parameter Glow."""
    m = new_material(name)
    c = c3(m, colour, -500, 0)
    x = ex(m, "Multiply", -250, 100)
    link(c, x, "A")
    link(scalar(m, param, glow, -500, 200), x, "B")
    return finish(m, c, c1(m, 0.4, -300, 250), glow=x)


def mat_drop():
    """Hanging drops: near black, mirror smooth, so all you see is the lamp in them."""
    m = new_material("M_GB_Drop")
    return finish(m, c3(m, (0.012, 0.013, 0.014), -300, 0), c1(m, 0.03, -300, 150), spec=c1(m, 0.6, -300, 250))


def mat_marks():
    """Chalk, stencils, bird lime: cut out of the atlas, lying a millimetre over the steel."""
    m = new_material("M_GB_Marks", blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=0.42)
    t = sample(m, "T_GB_Marks", ex(m, "TextureCoordinate", -900, 0, coordinate_index=0), -700, 0)
    k = ex(m, "Multiply", -400, 0, const_b=0.62)
    link(t, k, "A", "RGB")
    return finish(m, k, c1(m, 0.92, -400, 200), opacity=(t, "A"))


def mat_signs():
    m = new_material("M_GB_Signs")
    t = sample(m, "T_GB_Signs", ex(m, "TextureCoordinate", -900, 0, coordinate_index=0), -700, 0)
    k = ex(m, "Multiply", -400, 0, const_b=0.80)
    link(t, k, "A", "RGB")
    return finish(m, k, c1(m, 0.38, -400, 200))


WATER_HLSL = r"""
// A slow brown river at night: a long swell and wind ripples, drifting downstream; far off the ripples blur into roughness
float2 p = WPos.xy / 100.0;
float2 dir = float2(-0.4617, -0.8870);                      // downstream, in this level
float2 q = float2(dot(p, dir), dot(p, float2(-dir.y, dir.x)));
float dist = length(WPos - Cam) / 100.0;
float2 a = q / 7.3 - float2(T * 0.085, T * 0.006);
float2 b = q.yx / 3.1 + float2(T * 0.045, -T * 0.110);
float2 c = q / 1.23 - float2(T * 0.330, T * -0.120);
float2 n = (Texture2DSample(Nrm, NrmSampler, a).rg * 2.0 - 1.0) * 0.50;
n += (Texture2DSample(Nrm, NrmSampler, b).rg * 2.0 - 1.0) * 0.42;
n += (Texture2DSample(Nrm, NrmSampler, c).rg * 2.0 - 1.0) * 0.30 * saturate(1.0 - dist / 160.0);
float calm = Texture2DSample(Broad, BroadSampler, q / 95.0 - float2(T * 0.003, 0.0)).b;      // slicks, where the wind does not reach
n *= lerp(0.35, 1.0, smoothstep(0.25, 0.65, calm)) * Rippled;
float3 w = normalize(float3(n.x * dir.x - n.y * dir.y, n.x * dir.y + n.y * dir.x, 1.0));
OutRough = lerp(0.045, 0.20, saturate(dist / 420.0));
return w;
"""


def mat_water():
    m = new_material("M_GB_River", tangent_space_normal=False)
    nrm = ex(m, "TextureObject", -900, 0, texture=tex("T_GB_Water_N"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    br = ex(m, "TextureObject", -900, 150, texture=tex("T_GB_Masks"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    c = custom(m, WATER_HLSL, "TD bridge river", {"WPos": ex(m, "WorldPosition", -900, 300), "Cam": ex(m, "CameraPositionWS", -900, 380), "T": ex(m, "Time", -900, 460),
                                                 "Nrm": nrm, "Broad": br, "Rippled": scalar(m, "Ripples", 0.55, -900, 540)}, {"OutRough": CMOT.CMOT_FLOAT1}, -500, 0)
    return finish(m, c3(m, (0.0085, 0.0100, 0.0080), -300, -200), (c, "OutRough"), c, spec=c1(m, 0.32, -300, 300))


def mat_moon():
    """The moon behind a kilometre of cloud: a pale smear, no disc."""
    m = new_material("M_GB_MoonSmear", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    put_prop(m, "use_translucency_vertex_fog", False)         # "Apply Fogging" in the editor
    uv = ex(m, "TextureCoordinate", -900, 0, coordinate_index=0)
    br = ex(m, "TextureObject", -900, 150, texture=tex("T_GB_Masks"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    c = custom(m, """float2 p = UV * 2.0 - 1.0;
float r = length(p * float2(1.0, 1.25));
float cloud = Texture2DSample(Broad, BroadSampler, UV * 0.55 + float2(T * 0.0011, 0.13)).b * 0.6 + Texture2DSample(Broad, BroadSampler, UV * 1.7 + float2(T * 0.0019, 0.4)).g * 0.4;
float g = (0.75 * exp(-r * r * 26.0) + 0.42 * exp(-r * r * 5.5)) * smoothstep(1.0, 0.7, r);
return float3(0.80, 0.90, 1.05) * g * lerp(0.35, 1.25, smoothstep(0.25, 0.8, cloud)) * Glow;""", "TD moon smear",
               {"UV": uv, "Broad": br, "T": ex(m, "Time", -900, 300), "Glow": scalar(m, "Glow", 0.010, -900, 380)}, {}, -500, 0)
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def mat_pool():
    """The light a street lamp puts on the road, for the hundreds of lamps too far away to be real lights."""
    m = new_material("M_GB_LampPool", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    br = ex(m, "TextureObject", -900, 150, texture=tex("T_GB_Masks"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    c = custom(m, """float2 p = UV * 2.0 - 1.0;
float r = length(p);
float g = exp(-r * r * 5.0) * smoothstep(1.0, 0.55, r);
float wet = Texture2DSample(Broad, BroadSampler, WPos.xy / 900.0).g;
return float3(1.0, 0.33, 0.055) * g * lerp(0.45, 1.5, wet * wet) * Glow;""", "TD lamp pool",
               {"UV": ex(m, "TextureCoordinate", -900, 0, coordinate_index=0), "Broad": br, "WPos": ex(m, "WorldPosition", -900, 300), "Glow": scalar(m, "Glow", 0.42, -900, 380)}, {}, -500, 0)
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


GLOWS = {"M_GB_Beacon": ((1.0, 0.45, 0.04), 0.3), "M_GB_LampGlass": ((1.0, 0.36, 0.06), 45.0), "M_GB_StreetLamp": ((1.0, 0.33, 0.055), 40.0), "M_GB_NavRed": ((1.0, 0.012, 0.004), 60.0),
         "M_GB_NavGreen": ((0.01, 1.0, 0.22), 40.0), "M_GB_SignRed": ((1.0, 0.030, 0.012), 7.0), "M_GB_Bulkhead": ((0.66, 0.90, 0.62), 9.0),
         "M_GB_Cabin": ((1.0, 0.52, 0.20), 1.6)}


def materials():
    todo = [("M_GB_Paint", mat_paint), ("M_GB_ConcreteWet", mat_concrete), ("M_GB_Stone", lambda: mat_concrete("M_GB_Stone", "T_HC_Concrete", 0.31)), ("M_GB_Drop", mat_drop),
            ("M_GB_Marks", mat_marks), ("M_GB_Signs", mat_signs), ("M_GB_River", mat_water), ("M_GB_MoonSmear", mat_moon), ("M_GB_LampPool", mat_pool)]
    own = lambda k: OWN_NAME.get(k, k)  # noqa: E731
    todo += [(own(k), lambda k=own(k), v=v: (k == "M_GB_Timber" and mat_timber(k)) or (mat_cloth if k in CLOTH else mat_flat)(k, v)) for k, v in FLAT.items()] + [(own(k), lambda k=own(k), v=v: mat_glow(k, *v)) for k, v in GLOWS.items()]
    made = [k for k, fn in todo if wanted(k) and fn() is not None]
    log("materials: %d (%s)" % (len(made), ", ".join(k[5:] for k in made)))


def mats():
    out = {}
    for p in eal.list_assets(MAT_DIR, recursive=False):
        a = eal.load_asset(p)
        out[a.get_name()] = a
    out["M_GB_Asphalt"] = eal.load_asset("/Game/TheDrop/Materials/HC/M_REF_Asphalt") or out.get("M_GB_Asphalt")
    out["M_GB_Collision"] = eal.load_asset("/Game/TheDrop/Materials/M_TD_Invisible")
    for slot, name in OWN_NAME.items():
        out[slot] = out.get(name) or out.get(slot)
    return out


# ------------------------------------------------------------------ meshes
def import_fbx(src, folder, name, nanite=True):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True),
                 ("import_as_skeletal", False), ("import_animations", False), ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                 ("auto_generate_collision", False), ("build_nanite", nanite), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        put_prop(d, k, v)
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", folder), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    return eal.load_asset(folder + "/" + name) if eal.does_asset_exist(folder + "/" + name) else None


def for_slot(slot, table):
    return table.get(slot) or next((v for k, v in table.items() if slot.startswith(k)), None)


def dress(mesh, table):
    sms = list(mesh.get_editor_property("static_materials"))
    lost = []
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name"))
        mat = for_slot(slot, table)
        if mat is None:
            lost.append(slot)
        else:
            sm.set_editor_property("material_interface", mat)
    mesh.set_editor_property("static_materials", sms)
    return lost


def undressed(mesh, table):
    """True if a slot does not carry its material, as after an import that ran before that material was built."""
    for sm in mesh.get_editor_property("static_materials"):
        mat, has = for_slot(str(sm.get_editor_property("material_slot_name")), table), sm.get_editor_property("material_interface")
        if mat is not None and (has is None or has.get_path_name() != mat.get_path_name()):
            return True
    return False


def fine(mesh, step=5):
    """Nanite on, its vertices kept to 1/32 cm: the plates' bevels are 1.6 mm and Eli has his nose on them. True if that changed it."""
    ns = mesh.get_editor_property("nanite_settings")
    if ns.get_editor_property("enabled") and ns.get_editor_property("position_precision") == step:
        return False
    ns.set_editor_property("enabled", True)
    ns.set_editor_property("position_precision", step)
    mesh.set_editor_property("nanite_settings", ns)
    return True


def meshes():
    table = mats()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, CVAR + " 0")
    n, tris = 0, 0
    try:
        for f in sorted(os.listdir(EXPORT)):
            if not (f.startswith("SM_GB_") and f.endswith(".fbx")):
                continue
            name, src = f[:-4], os.path.join(EXPORT, f)
            path = MESH_DIR + "/" + name
            old = eal.load_asset(path) if eal.does_asset_exist(path) else None
            if fresh(old, src):
                late = undressed(old, table)
                if late:
                    dress(old, table)
                if fine(old) or late:
                    eal.save_loaded_asset(old)
                continue
            mesh = import_fbx(src, MESH_DIR, name)
            if mesh is None:
                warn("import failed: " + name)
                continue
            lost = dress(mesh, table)
            fine(mesh)
            eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp(src))
            eal.save_loaded_asset(mesh)
            n += 1
            if lost:
                warn("%s: no material for %s" % (name, lost))
        # the shell the rope and the player touch
        path = DIR + "/" + SHELL
        old = eal.load_asset(path) if eal.does_asset_exist(path) else None
        if not fresh(old, FBX):
            shell = import_fbx(FBX, DIR, SHELL, nanite=False)
            ns = shell.get_editor_property("nanite_settings")
            ns.set_editor_property("enabled", False)
            shell.set_editor_property("nanite_settings", ns)
            dress(shell, table)
            shell.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            eal.set_metadata_tag(shell, "TD_SourceStamp", stamp(FBX))
            eal.save_loaded_asset(shell)
            n += 1
    finally:
        unreal.SystemLibrary.execute_console_command(world, CVAR + " 1")
    log("meshes: %d imported" % n)


def sounds():
    for name in SOUNDS:
        wav = os.path.join(ROOT, "export", "audio", name + ".wav")
        if eal.does_asset_exist(AUDIO_DIR + "/" + name) or not os.path.exists(wav):
            continue
        task = unreal.AssetImportTask()
        for k, v in (("filename", wav), ("destination_path", AUDIO_DIR), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", True)):
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])


# ------------------------------------------------------------------ the level
def mine(a):
    return a.get_outermost().get_name() == LEVEL


def tag(a, label, folder, tags=()):
    if a is None:
        raise RuntimeError("could not place " + label)
    if not mine(a):
        eas.destroy_actor(a)
        raise RuntimeError("%s went into %s, not into this level" % (label, a.get_outermost().get_name()))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.set_editor_property("tags", [unreal.Name(t) for t in (MARK,) + tuple(tags) if t])
    return a


def put(cls, label, loc, rot=(0.0, 0.0, 0.0), folder="Bridge", tags=()):
    """rot: roll, pitch, yaw"""
    return tag(eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])), label, folder, tags)


def put_mesh(mesh, label, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), folder="Bridge", tags=(), mats_by_slot=None, collide=True, shadow=True):
    a = tag(eas.spawn_actor_from_object(mesh, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])), label, folder, tags)
    a.set_actor_scale3d(unreal.Vector(*scale))
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    for i, mm in (mats_by_slot or {}).items():
        c.set_material(i, mm)
    if not collide:
        c.set_collision_profile_name("NoCollision")       # not set_collision_enabled: that keeps "use the mesh's own collision", which comes back on load
    if not shadow:
        c.set_editor_property("cast_shadow", False)
    return a


def ue(p):
    return (100.0 * p[0], -100.0 * p[1], 100.0 * p[2])


def open_level():
    if eal.does_asset_exist(LEVEL):
        if not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
    elif not les.new_level(LEVEL):
        raise RuntimeError("could not create " + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    old = [a for a in eas.get_all_level_actors() if mine(a) and set(str(t) for t in a.tags) & {MARK, "TD_AutoPlaced"}]
    if old:
        eas.destroy_actors(old)
    log("%s opened, %d old actors out" % (LEVEL, len(old)))
    return world


# The city under the bridge. Its river runs along its own x between y -30300 and -19700 and Low Bank lies south of it (+y); turned
# by CITY_YAW and moved by CITY_AT, the river passes under the rig at a slant, Low Bank's quay is 75 m ahead along the bridge's +X and
# 62 m off at the nearest, and nothing taller than a terrace stands under the deck beyond the river. The low street bridge is
# 100 m upstream. Found by trying every place and angle against TD_City_Layout.json for clashes with the deck and the towers' piers.
CITY_YAW = -117.5
CITY_AT = (16627.25, -26763.94, 0.0)
HOLE = (7930.0, -3126.5)
WATER_Z = -444.0


def city_to_level(x, y):
    c, q = math.cos(math.radians(CITY_YAW)), math.sin(math.radians(CITY_YAW))
    return c * x - q * y + CITY_AT[0], q * x + c * y + CITY_AT[1]


def stream_city(world):
    """L_HalloranCourt as an always-loaded sublevel with the transform above; put in again if the transform has changed."""
    want = unreal.Transform(location=unreal.Vector(*CITY_AT), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=CITY_YAW), scale=unreal.Vector(1.0, 1.0, 1.0))
    elu = unreal.EditorLevelUtils
    for l in elu.get_levels(world):
        if l.get_outermost().get_name() == CITY:
            s = next((x for x in unreal.ObjectIterator(unreal.LevelStreamingAlwaysLoaded) if x.get_outermost().get_name() == LEVEL), None)
            if s is not None:
                at = s.get_editor_property("level_transform")
                if abs(at.translation.x - CITY_AT[0]) < 1.0 and abs(at.translation.y - CITY_AT[1]) < 1.0:
                    log("the city is in already, at %s" % str(at.translation))
                    return
            elu.remove_level_from_world(l)
            log("the city was in at another place: taken out")
            break
    if hasattr(elu, "add_level_to_world_with_transform"):
        s = elu.add_level_to_world_with_transform(world, CITY, unreal.LevelStreamingAlwaysLoaded, want)
    else:
        s = elu.add_level_to_world(world, CITY, unreal.LevelStreamingAlwaysLoaded)
        s.set_editor_property("level_transform", want)
    log("streams %s: %s, transform %s" % (CITY, s is not None, s.get_editor_property("level_transform").translation if s else None))


def home():
    if not les.set_current_level_by_name(LEVEL.split("/")[-1]):
        warn("could not make %s the current level by name" % LEVEL)


def street_lamps(glow, pool):
    """Low Bank's street lamps as points of light over their pools on the road, in two sets: the ones that go out at 2:14 (tag TD_Blackout)
    and the rest. The ones nearest the bridge are real lights, for the quays and the water."""
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as fh:
        layout = json.load(fh)
    heads = {True: [], False: []}
    for b in layout["batches"].values():
        if b["mesh"] != "SM_City_Lamp":
            continue
        for (x, y, z, yaw, sc) in b["items"]:
            r = math.radians(yaw)
            cx, cy = x - 155.0 * math.sin(r), y + 155.0 * math.cos(r)
            lx, ly = city_to_level(cx, cy)
            heads[y > -19800.0].append((lx, ly, z + 751.0, yaw + CITY_YAW))
    cube, plane = eal.load_asset("/Engine/BasicShapes/Cube"), eal.load_asset("/Engine/BasicShapes/Plane")
    for dark, hs in heads.items():
        act = put(unreal.TDInstancedSet, "StreetLamps_LowBank" if dark else "StreetLamps_NorthBank", (0.0, 0.0, 0.0), folder="Bridge/City", tags=("TD_Blackout",) if dark else ())
        hs.sort(key=lambda h: math.hypot(h[0] - 840.0, h[1] + 1045.0))
        near = hs[:14 if dark else 5]
        tbs = []
        for m, rows in ((cube, [(x, y, z, yw, (0.16, 0.42, 0.03)) for x, y, z, yw in hs]), (plane, [(x, y, 17.0, yw, (19.0, 15.0, 1.0)) for x, y, z, yw in hs[len(near):]])):
            tb = unreal.TDInstanceBatch()
            for k, v in (("mesh", m), ("collision", False), ("cast_shadow", False), ("lumen_scene", False),
                         ("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw), scale=unreal.Vector(*sc)) for x, y, z, yw, sc in rows])):
                tb.set_editor_property(k, v)
            tbs.append(tb)
        act.set_editor_property("batches", tbs)
        act.rebuild()
        for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
            c.set_material(0, pool if c.get_editor_property("static_mesh").get_name() == "Plane" else glow)
        for i, (x, y, z, yw) in enumerate(near):
            light(unreal.SpotLight, "%s_%02d" % ("LowBankLamp" if dark else "NorthLamp", i + 1), (x, y, z - 6.0), (0.0, -90.0, 0.0), 1500.0, SODIUM, 4200.0, folder="Bridge/City",
                  tags=("TD_Blackout",) if dark else (), outer=76.0, inner=40.0, shadows=False, size=14.0, haze=1.2)
        log("%s: %d lamps, %d of them light the street" % (act.get_actor_label(), len(hs), len(near)))


def river(table):
    cx, cy = city_to_level(-14400.0, -25000.0)
    plane = eal.load_asset("/Engine/BasicShapes/Plane")
    put_mesh(plane, "River", (cx, cy, WATER_Z), (0.0, 0.0, CITY_YAW), (2600.0, 106.0, 1.0), folder="Bridge/City", mats_by_slot={0: table["M_GB_River"]}, collide=False, shadow=False)


NEAR = (-60.0, 72.0)           # x in metres: the panels that cast shadows and are in Lumen's scene


def bridge():
    with open(os.path.join(EXPORT, "TD_Bridge_Layout.json")) as fh:
        batches = json.load(fh)["batches"]
    sets = {True: [], False: []}
    for name, items in sorted(batches.items()):
        path = MESH_DIR + "/" + name
        if not eal.does_asset_exist(path):
            warn("no mesh " + name)
            continue
        mesh = eal.load_asset(path)
        for near in (True, False):
            tf = [unreal.Transform(location=unreal.Vector(*ue((x, y, z))), rotation=unreal.Rotator(roll=0.0, pitch=pi, yaw=-yaw), scale=unreal.Vector(1.0, 1.0, sz))
                  for (x, y, z, yaw, pi, sz) in items if (NEAR[0] <= x <= NEAR[1]) == near]
            if not tf:
                continue
            tb = unreal.TDInstanceBatch()
            for k, v in (("mesh", mesh), ("collision", False), ("cast_shadow", near), ("lumen_scene", near), ("transforms", tf)):
                tb.set_editor_property(k, v)
            sets[near].append(tb)
    for near, tbs in sets.items():
        if tbs:
            a = put(unreal.TDInstancedSet, "Bridge_Near" if near else "Bridge_Far", (0.0, 0.0, 0.0))
            a.set_editor_property("batches", tbs)
            a.rebuild()
            log("%s: %d instances of %d meshes" % (a.get_actor_label(), a.num_instances(), len(tbs)))


def shell():
    a = put_mesh(eal.load_asset(DIR + "/" + SHELL), SHELL, (0.0, 0.0, 0.0), folder="Bridge", shadow=False)
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    for k, v in (("hidden_in_game", True), ("affect_distance_field_lighting", False), ("affect_dynamic_indirect_lighting", False)):
        put_prop(c, k, v)


def light(cls, label, loc, rot, candela, colour, reach, folder="Bridge/Lights", tags=(), inner=None, outer=None, shadows=True, size=6.0, haze=1.0):
    a = put(cls, label, loc, rot, folder, tags)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", candela), ("light_color", unreal.Color(r=colour[0], g=colour[1], b=colour[2], a=255)),
                 ("attenuation_radius", reach), ("source_radius", size), ("cast_shadows", shadows), ("volumetric_scattering_intensity", haze)):
        put_prop(c, k, v)
    if outer is not None:
        put_prop(c, "outer_cone_angle", outer)
        put_prop(c, "inner_cone_angle", outer * 0.55 if inner is None else inner)
    return a


SODIUM = (255, 150, 62)
WHITE = (255, 236, 205)


def night(table):
    """What is left of the light at two in the morning: the city's glow under the cloud (the dome that comes with the city), the lamps on
    the deck, the moon as a smear; mist on the river. ATDNightLevel puts out the city's own day and sets the weather."""
    n = put(unreal.TDNightLevel, "TD_Night", (0.0, 0.0, 6000.0), folder="Bridge/Gameplay")
    for k, v in (("rain", 0.0), ("wetness", 0.85), ("puddles", 0.6), ("gloom", 1.0), ("night", 1.0), ("blackout", 0.0)):
        put_prop(n, k, v)
    put_prop(n, "hole_centre", unreal.Vector(*(city_to_level(*HOLE) + (0.0,))))          # where the windows measure the blackout from; newer than the rest: a warning if this build has not got it
    put_prop(n, "city_yaw", CITY_YAW)
    moon = put(unreal.DirectionalLight, "Moon", (0, 0, 8000), (0.0, -38.0, 118.0), "Bridge/Lights")
    c = moon.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("intensity", 0.012), ("light_color", unreal.Color(r=190, g=208, b=255, a=255)), ("atmosphere_sun_light", False), ("light_source_angle", 25.0), ("light_source_soft_angle", 20.0),
                 ("volumetric_scattering_intensity", 0.4)):
        put_prop(c, k, v)
    sky = put(unreal.SkyLight, "NightSky", (0, 0, 8000), folder="Bridge/Lights")
    s = sky.get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    put_prop(s, "real_time_capture", True)
    put_prop(s, "intensity", 1.6)
    fog = put(unreal.ExponentialHeightFog, "RiverMist", (0, 0, -400), folder="Bridge/Lights")
    f = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    glow = unreal.LinearColor(0.0050, 0.0034, 0.0024, 1.0)
    for k, v in (("fog_density", 0.028), ("fog_height_falloff", 0.2), ("fog_max_opacity", 0.97), ("start_distance", 0.0), ("enable_volumetric_fog", True), ("volumetric_fog_distance", 9000.0),
                 ("volumetric_fog_scattering_distribution", 0.45), ("volumetric_fog_extinction_scale", 1.5), ("volumetric_fog_albedo", unreal.Color(r=205, g=212, b=222, a=255))):
        put_prop(f, k, v)
    if not any(put_prop(f, k, glow) for k in ("fog_inscattering_luminance", "fog_inscattering_color")):
        warn("the fog has no colour")
    with open(os.path.join(EXPORT, "TD_Bridge_Layout.json")) as fh:
        lamps = json.load(fh)["lamps"]
    for i, (x, y, z) in enumerate(l for l in lamps if -65.0 < l[0] < 95.0):          # every one casts shadows: the deck has to keep them off the steel under it
        light(unreal.SpotLight, "DeckLamp_%02d" % (i + 1), ue((x, y, z - 0.10)), (0.0, -90.0, 0.0), 2100.0, SODIUM, 3600.0, outer=78.0, inner=46.0, size=12.0, haze=1.6)
    # light that gets through where water does: the scuppers by the kerb on Eli's side
    for x in (-3.0, 3.0, 9.0, 15.0, 21.0):
        light(unreal.SpotLight, "Scupper_%d" % x, ue((x, 6.90, 28.30)), (0.0, -90.0, 0.0), 26.0, SODIUM, 700.0, outer=9.0, inner=2.0, size=4.0, haze=6.0, shadows=False)
    # a pale smear where the moon is, 9 km off, out over the river to the left of Low Bank
    d, el, az = 900000.0, math.radians(31.0), math.radians(-71.0)
    p = (d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el))
    a = put_mesh(eal.load_asset("/Engine/BasicShapes/Plane"), "MoonSmear", p, (0.0, 90.0 - 31.0, -71.0 + 180.0), (3600.0, 3600.0, 1.0), folder="Bridge/Lights", mats_by_slot={0: table["M_GB_MoonSmear"]},
                 collide=False, shadow=False)
    put_prop(a.get_component_by_class(unreal.StaticMeshComponent), "affect_dynamic_indirect_lighting", False)


def mist():
    """Banks of mist lying on the water, thickest along the quays; they catch the city's glow."""
    if not hasattr(unreal, "LocalFogVolume"):
        return
    # place on the river in the city's own coordinates (its x downstream, y across), size in metres, how thick
    for i, (x, y, sx, sy, sz, k) in enumerate(((-15200.0, -21800.0, 95.0, 34.0, 9.0, 1.0), (-9200.0, -27600.0, 80.0, 30.0, 7.0, 0.8), (-22500.0, -26200.0, 110.0, 40.0, 8.0, 0.9),
                                               (-3500.0, -23200.0, 90.0, 38.0, 8.0, 1.0), (-32000.0, -23000.0, 130.0, 42.0, 10.0, 1.0), (6500.0, -26000.0, 140.0, 42.0, 9.0, 1.0))):
        lx, ly = city_to_level(x, y)
        a = put(unreal.LocalFogVolume, "Mist_%d" % (i + 1), (lx, ly, WATER_Z + 60.0), (0.0, 0.0, CITY_YAW), "Bridge/Lights")
        a.set_actor_scale3d(unreal.Vector(sx / 10.0, sy / 10.0, sz / 10.0))          # the volume is a sphere 10 m across at scale 1
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        for key, v in (("radial_fog_extinction", 0.55 * k), ("height_fog_extinction", 0.9 * k), ("height_fog_falloff", 2.6), ("height_fog_offset", -0.35), ("fog_phase_g", 0.3),
                       ("fog_albedo", unreal.LinearColor(0.62, 0.66, 0.72, 1.0)), ("fog_emissive", unreal.LinearColor(0.00042, 0.00030, 0.00022, 1.0))):
            put_prop(c, key, v)


def bulkheads(table):
    """The gantry's own lamps, far along the truss either way: most have been dead for years, none near the rig, where Eli has only his
    own. They give the dark its depth."""
    cube = eal.load_asset("/Engine/BasicShapes/Cube")
    for i, (x, cd) in enumerate(((-48.0, 42.0), (-30.0, 26.0), (48.0, 34.0), (66.0, 42.0), (90.0, 34.0), (114.0, 0.0), (144.0, 0.0), (168.0, 0.0), (210.0, 0.0))):
        p = ue((x + 0.20, 8.05, 28.42))
        put_mesh(cube, "Bulkhead_%d" % (i + 1), p, scale=(0.09, 0.22, 0.09), folder="Bridge/Lights", mats_by_slot={0: table["M_GB_Bulkhead"]}, collide=False, shadow=False)
        if cd:
            light(unreal.PointLight, "Bulkhead_%d_Light" % (i + 1), (p[0] + 14.0, p[1], p[2] - 10.0), (0.0, 0.0, 0.0), cd, (214, 238, 206), 1500.0, size=8.0, haze=2.5, shadows=i < 4)


def barges(table):
    """Two work barges laid up along Low Bank's quay (city x, which way she points)."""
    path = MESH_DIR + "/SM_GB_Barge"
    if not eal.does_asset_exist(path):
        return
    m = eal.load_asset(path)
    slots = {str(q.get_editor_property("material_slot_name")): i for i, q in enumerate(m.get_editor_property("static_materials"))}
    for i, (x, turn, cd) in enumerate(((-12600.0, 0.0, 22.0), (-8900.0, 0.0, 0.0))):
        lx, ly = city_to_level(x, -20050.0)
        yaw = CITY_YAW + turn                                             # her +Y side in Blender is Unreal's -Y: at turn 180 her lines would run to the river
        put_mesh(m, "Barge_%d" % (i + 1), (lx, ly, WATER_Z), (0.0, 0.0, yaw + 180.0), folder="Bridge/City", mats_by_slot={slots["M_GB_LampGlass"]: table["M_GB_Cabin" if cd else "M_GB_Rubber"]}, collide=False)
        if cd:
            c, q = math.cos(math.radians(yaw + 180.0)), math.sin(math.radians(yaw + 180.0))
            light(unreal.PointLight, "Barge_%d_Light" % (i + 1), (lx - 1060.0 * c, ly - 1060.0 * q, WATER_Z + 690.0), (0.0, 0.0, 0.0), cd, (255, 214, 160), 1400.0, folder="Bridge/City", size=8.0, shadows=False)


def navigation_lights(table):
    """Steady red on the towers for aircraft; under the middle of the span a green light for the boats, a red one by each pier."""
    ball = eal.load_asset("/Engine/BasicShapes/Sphere")
    red, green = (255, 26, 12), (60, 255, 130)
    for i, (x, y, z, c, cd) in enumerate(((-63.0, 9.6, 80.25, red, 30.0), (-63.0, -9.6, 80.25, red, 30.0), (183.0, 9.6, 80.25, red, 0.0), (183.0, -9.6, 80.25, red, 0.0),
                                          (60.0, 10.1, 23.6, green, 14.0), (60.0, -10.1, 23.6, green, 14.0), (-54.0, 10.1, 23.6, red, 14.0), (174.0, 10.1, 23.6, red, 0.0))):
        put_mesh(ball, "NavLight_%d" % (i + 1), ue((x, y, z)), scale=(0.20, 0.20, 0.24), folder="Bridge/Lights", mats_by_slot={0: table["M_GB_NavRed" if c is red else "M_GB_NavGreen"]}, collide=False, shadow=False)
        if cd:
            light(unreal.PointLight, "NavLight_%d_Glow" % (i + 1), ue((x, y, z)), (0.0, 0.0, 0.0), cd, c, 1400.0, size=10.0, haze=3.0, shadows=False)
    # the developer's name on the roof of the office block nearest the bridge (SM_City_Office8 at -7264, -18300, 32.3 m tall)
    if eal.does_asset_exist(MESH_DIR + "/SM_GB_RoofSign"):
        sign = eal.load_asset(MESH_DIR + "/SM_GB_RoofSign")
        slots = {str(m.get_editor_property("material_slot_name")): i for i, m in enumerate(sign.get_editor_property("static_materials"))}
        x, y = city_to_level(-7264.0, -18240.0)
        put_mesh(sign, "RoofSign", (x, y, 3150.0), (0.0, 0.0, 180.0 + CITY_YAW), (1.6, 1.6, 1.6), folder="Bridge/City", tags=("TD_Blackout",), mats_by_slot={slots["M_GB_LampGlass"]: table["M_GB_SignRed"]}, collide=False, shadow=False)
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as fh:
        cranes = json.load(fh)["batches"]["SM_City_Crane"]["items"]
    for i, (x, y, z, yaw, sc) in enumerate(cranes):                       # the tower cranes on the riverside site: one on the mast's head, one at the end of the jib
        for k, (dx, h) in enumerate(((0.0, 6515.0), (4850.0, 5650.0))):
            r = math.radians(yaw)
            lx, ly = city_to_level(x + dx * math.cos(r), y + dx * math.sin(r))
            put_mesh(ball, "CraneLight_%d%s" % (i + 1, "ab"[k]), (lx, ly, z + h), scale=(0.34, 0.34, 0.34), folder="Bridge/City", tags=("TD_Blackout",), mats_by_slot={0: table["M_GB_NavRed"]},
                     collide=False, shadow=False)


def light_bar():
    """The amber bar of blender/td_fire_site.py with its lens in slot 0, because ATDMissionBridge flashes slot 0 of what carries TD_Beacon.
    None when the bar (td_ue_edge_site.py, assets) is not imported."""
    path = MESH_DIR + "/SM_GB_LightBar"
    if not eal.does_asset_exist(BAR_MESH):
        return None
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    m = eal.duplicate_asset(BAR_MESH, path)
    slots = list(m.get_editor_property("static_materials"))
    i = [str(x.get_editor_property("material_slot_name")) for x in slots].index("M_Fire_LensAmber")
    if i:
        sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        was = {(lod, sec): sms.get_lod_material_slot(m, lod_index=lod, section_index=sec) for lod in range(sms.get_lod_count(m)) for sec in range(m.get_num_sections(lod))}
        slots[0], slots[i] = slots[i], slots[0]
        m.set_editor_property("static_materials", slots)
        for (lod, sec), k in was.items():
            sms.set_lod_material_slot(m, material_slot_index={0: i, i: 0}.get(k, k), lod_index=lod, section_index=sec)
    eal.save_loaded_asset(m, False)
    log("light bar: slots %s" % [str(x.get_editor_property("material_slot_name")) for x in m.get_editor_property("static_materials")])
    return m


def crew_van(data, table):
    if not eal.does_asset_exist(VAN_MESH):
        warn("no crew van: %s is not imported (run td_ue_city.py)" % VAN_MESH)
        return
    van = eal.load_asset(VAN_MESH)
    at = ue(data["van_blender_m"])
    put_mesh(van, "CrewVan", at, (0.0, 0.0, 0.0))             # British: traffic keeps left, so on Eli's side it heads for Low Bank, and so does the van
    box = van.get_bounding_box()
    roof = at[2] + box.max.z
    bar_x = at[0] + (box.max.x - box.min.x) * 0.12        # the bar sits a third of the way back from the windscreen
    own = any("CarPlate" in str(s.get_editor_property("material_slot_name")) for s in van.get_editor_property("static_materials"))      # blender/td_car_dress.py gives the city's cars plates
    for name, x, z, yaw in (("PlateFront", box.max.x + 0.8, 43.0, -90.0), ("PlateRear", box.min.x - 0.8, 60.0, 90.0)):
        if not own and eal.does_asset_exist(MESH_DIR + "/SM_GB_" + name):
            put_mesh(eal.load_asset(MESH_DIR + "/SM_GB_" + name), "CrewVan_" + name, (at[0] + x, at[1], at[2] + z), (0.0, 0.0, yaw), collide=False, shadow=False)
    bar = light_bar()
    if bar is not None:
        put_mesh(bar, "CrewVan_LightBar", (bar_x, at[1], roof - 1.0), tags=(BEACON_TAG,), collide=False)
    else:
        put_mesh(eal.load_asset("/Engine/BasicShapes/Cube"), "CrewVan_LightBar", (bar_x, at[1], roof + 3.5), scale=(0.20, 0.95, 0.07), tags=(BEACON_TAG,),
                 mats_by_slot={0: table["M_GB_Beacon"]}, collide=False, shadow=False)
    light(unreal.PointLight, "CrewVan_Beacon", (bar_x, at[1], roof + 25.0), (0.0, 0.0, 0.0), 0.0, (255, 150, 30), 2500.0, tags=(BEACON_TAG,), size=6.0)
    # the end of the job: ATDMissionBridge switches this on once Eli is off the rope. The passenger's door of a British van is on its
    # left, which here is the side of the open bay.
    spot = put(unreal.TDMissionSpot, "Spot_Van", (at[0] + (box.max.x - box.min.x) * 0.16, at[1] + box.min.y - 10.0, at[2] + 100.0), folder="Bridge/Gameplay")
    for k, v in (("spot_id", "Van"), ("verb", unreal.Text("Get in")), ("spot_name", unreal.Text("Van")), ("hold_seconds", 1.0),
                 ("box_half", unreal.Vector(60.0, 60.0, 60.0)), ("enabled", False), ("open_level", "L_C_Collapse")):
        put_prop(spot, k, v)
    # their work light, on its stand by the open bay
    stand = "/Game/TheDrop/Environment/L2/SM_L2_WorkLight"
    if eal.does_asset_exist(stand):
        put_mesh(eal.load_asset(stand), "WorkLight", ue((12.15, 8.35, 30.18)), (0.0, 0.0, 215.0))
        light(unreal.SpotLight, "WorkLight_Beam", ue((12.0, 8.45, 32.2)), (0.0, -24.0, 203.0), 650.0, WHITE, 1800.0, outer=48.0, inner=20.0, size=10.0, haze=1.5)


def body():
    """Logs the size of the player's capsule: the start hangs 53 cm off the chord, and a start the capsule does not fit counts as taken."""
    c = unreal.load_class(None, "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C")
    if c is not None:
        cap = unreal.get_default_object(c).get_editor_property("capsule_component")
        log("the player's capsule: radius %.0f, half height %.0f" % (cap.get_unscaled_capsule_radius(), cap.get_unscaled_capsule_half_height()))


def gameplay(data):
    for a in data["anchors"]:
        n = a["blender_normal"]
        rot = (0.0, math.degrees(math.atan2(n[2], math.hypot(n[0], n[1]))), math.degrees(math.atan2(-n[1], n[0])) if math.hypot(n[0], n[1]) > 1e-6 else 0.0)
        put(unreal.TargetPoint, a["name"], ue(a["blender_m"]), rot, "Bridge/Anchors", ("TD_Anchor", a["type"], a["station"]))
    spawn = ue(data["hang_blender_m"])                    # 1.1 opens on rope, under the deck, facing the truss
    put(unreal.PlayerStart, "PlayerStart_OnRope", spawn, (0.0, 0.0, 90.0), "Bridge/Gameplay")
    # The PlayerStart that comes in with the city is taken out by ATDNightLevel before the player is spawned.
    h = put(unreal.TDRopeTestHarness, "TD_RopeTestHarness", (spawn[0], spawn[1] + 400.0, spawn[2]), folder="Bridge/Gameplay")
    put_prop(h, "clip_in_at_start", True)
    m = put(unreal.TDMissionBridge, "TD_Mission_1_1", (spawn[0], spawn[1] + 800.0, DECK_CM + 200.0), folder="Bridge/Gameplay")
    put_prop(m, "deck_z_cm", DECK_CM + 18.0)


def level():
    world = open_level()
    stream_city(world)
    home()
    table = mats()
    with open(ANCHORS) as fh:
        data = json.load(fh)
    night(table)
    mist()
    street_lamps(table["M_GB_StreetLamp"], table["M_GB_LampPool"])
    river(table)
    barges(table)
    bridge()
    shell()
    navigation_lights(table)
    bulkheads(table)
    crew_van(data, table)
    gameplay(data)
    try:
        body()
    except Exception as e:  # noqa: only a note in the log
        warn("no capsule size: %s" % e)
    log("the hole is at %s in this level" % str([round(v) for v in city_to_level(*HOLE)]))
    log("%d actors; saved %s" % (len([a for a in eas.get_all_level_actors() if mine(a)]), les.save_current_level()))
    also = os.environ.get("TD_GB_ALSO")                   # the same level once more under another name
    if also:
        log("saved as %s too: %s" % (also, unreal.EditorLoadingAndSavingUtils.save_map(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), also)))


STEPS = (("textures", textures), ("materials", materials), ("meshes", meshes), ("sounds", sounds), ("level", level))

try:
    want = [s for s in os.environ.get("TD_GB_ONLY", "").split(",") if s]
    for key, fn in STEPS:
        if not want or key in want:
            fn()
    log("done: %s" % (",".join(want) or "everything"))
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
