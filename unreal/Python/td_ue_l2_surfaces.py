"""THE DROP - Layer 2 (Dalton Street, 90 m down) in photographed ground: the cone, the shaft wall, the dust on the street, the small rubble,
Bus 41 and the crossing's signal.

  q.ue("unreal/Python/td_ue_l2_surfaces.py", tag="[TD l2]", who="...", env={"TD_L2_SURF": "assets"})
  q.ue("unreal/Python/td_ue_l2_surfaces.py", tag="[TD l2]", who="...", env={"TD_L2_SURF": "level"})           (both without TD_L2_SURF)

Needs, in this order: tools/td_polyhaven.py's concrete_debris, rocks_ground_09, marble_cliff_03, rock_boulder_dry (4k), bark_brown_02,
weathered_brown_planks (2k); blender/td_l2_dalton.py -- --ground; blender/td_l2_scatter.py; blender/td_fire_bake.py -- dalton.

assets (/Game/TheDrop/Environment/L2):
  T_L2_*                        the photographs: colour, DirectX normal, and AO, roughness, metal in one picture
  M_L2_Debris                   the cone: broken concrete and brick over grit, seen from above, 2 m and 3 m of it at a time, big slow
                                changes of tone from the same pictures read far larger; pale dust on what faces up
  M_L2_Stone                    a limestone boulder by three sides in the mesh's own space, for the stones that slide (World/TDSlideZone) and the rubble's rocks
  M_L2_Rock                     the shaft wall: a limestone face laid round the arc, 5.7 m of it at a time, stone grain near by, dark runs of water,
                                dust on the ledges
  M_L2_Wood, M_L2_Timber        bark for the trees, planks for the joists
  SM_L2_Dalton                  the ground again, cut finer; its collision keeps within 2 cm of it
  SM_L2_Bus, SM_L2_Signal, SM_L2_ShopSign, SM_L2_NewsBoard     with their baked sets (M_Fire_Bus41, _BusUnder, _Signal, _ShopSign)
level (L_L2_DaltonStreet):
  the city's fronts on the terrace and on Mr. Okafor's shop, his own board over one of them, a phone box and a letter box (tag TD_L2_Fronts); the
  dust on the street's materials again (td_ue_l2_dust.py, now from the photographs); the small rubble, actor TD_L2_Scatter.
Safe to run again. The level's own things are placed by td_ue_dalton.py; run this after it.
"""
import json
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["TD_UE_FIRE_NO_RUN"] = "1"
os.environ["TD_UE_L2_DUST_NO_RUN"] = "1"
import td_ue_fire_engine as F  # noqa: E402
import td_ue_l2_dust as DUST  # noqa: E402
import td_ue_l2_shore as SHORE  # noqa: E402

TAG = "[TD l2]"
F.TAG = TAG
ROOT = F.ROOT
PH = os.path.join(ROOT, "source", "polyhaven")
SRC = os.path.join(ROOT, "export", "L2")
DIR = "/Game/TheDrop/Environment/L2"
MATS, TEX = DIR + "/Materials", DIR + "/Textures"
LEVEL = "/Game/TheDrop/Maps/L_L2_DaltonStreet"
WATER_Z = -10260.0                       # the hollow's still water (blender/td_l2_dalton.py: DEPTH + 12.6 m); the level's own zone counts where it is loaded
PHOTOS = {"Debris": ("concrete_debris", "4k"), "Grit": ("rocks_ground_09", "4k"), "Cliff": ("marble_cliff_03", "4k"), "Grain": ("rock_boulder_dry", "4k"),
          "Bark": ("bark_brown_02", "2k"), "Planks": ("weathered_brown_planks", "2k")}
KIND = {"BC": "diff", "N": "nor_dx", "ORM": "arm"}
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
ST = unreal.MaterialSamplerType


def log(m):
    unreal.log("%s %s" % (TAG, m))


# ------------------------------------------------------------------ the photographs
def photos():
    n = kept = 0
    for name, (src, res) in PHOTOS.items():
        for t, k in KIND.items():
            jpg = os.path.join(PH, src, "%s_%s_%s.jpg" % (src, k, res))
            asset = "T_L2_%s_%s" % (name, t)
            if not os.path.exists(jpg):
                log("missing " + jpg)
                continue
            if F.current(jpg, TEX + "/" + asset):
                kept += 1
                continue
            a = F.run_import(jpg, TEX, asset)
            if a is None:
                raise RuntimeError("could not import " + jpg)
            if t == "N":                                              # nor_dx: green already points Unreal's way
                F.put(a, "srgb", False)
                F.put(a, "compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                F.put(a, "flip_green_channel", False)
            elif t == "ORM":
                F.put(a, "srgb", False)
                F.put(a, "compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            eal.save_loaded_asset(a)
            n += 1
    log("photographs: %d imported, %d unchanged" % (n, kept))


def tex(name, t):
    return eal.load_asset("%s/T_L2_%s_%s" % (TEX, name, t))


# ------------------------------------------------------------------ materials
def uv_node(m, code, pins, x, y, name):
    c = F.custom(m, code, tuple(p for p, _ in pins), (), x, y, name)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    for p, node in pins:
        F.link(node, c, p)
    return c


def photo(m, name, uv, x, y, maps=("BC", "N", "ORM")):
    out = {}
    for i, t in enumerate(maps):
        kind = {"BC": ST.SAMPLERTYPE_COLOR, "N": ST.SAMPLERTYPE_NORMAL, "ORM": ST.SAMPLERTYPE_MASKS}[t]
        e = F.ex(m, unreal.MaterialExpressionTextureSample, x, y + 260 * i, texture=tex(name, t), sampler_type=kind)
        F.link(uv, e, "UVs")
        out[t] = e
    return out


def wire(c, table):
    for pin, (node, o) in table.items():
        F.link(node, c, pin, o)


def finish(m, c, x=0):
    """The custom node's results into the material, by way of the wet line at the water's edge."""
    (b, bo), (r, ro) = SHORE.wet_line(m, c, "OutBase", c, "OutRough")
    mel.connect_material_property(b, bo, MP.MP_BASE_COLOR)
    mel.connect_material_property(r, ro, MP.MP_ROUGHNESS)
    F.out(m, c, ("return", ""), MP.MP_NORMAL)
    F.out(m, c, ("OutAO",), MP.MP_AMBIENT_OCCLUSION)
    F.out(m, F.ex(m, unreal.MaterialExpressionConstant, x, 900, r=0.0), ("",), MP.MP_METALLIC)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


DEBRIS_HLSL = r"""
// Two photographs of rubble seen from above. Which of them lies where goes by a slow pattern and by which stands higher; both change
// tone over metres, so no tile shows. Dust, the colour of the block's own, lies where it is flat and between the stones.
float m1 = dot(M1, 0.3333) / 0.170, m2 = dot(M2, 0.3333) / 0.170;
float hA = dot(A, 0.3333) / 0.236, hB = dot(B, 0.3333) / 0.180;
float k = saturate(0.5 + (m1 - 1.0) * 2.2 + (m2 - 1.0) * 1.3 + (hA - hB) * 0.45);
k = smoothstep(0.12, 0.88, k);
float3 c = lerp(B * 1.12, A, k);
float l = dot(c, float3(0.30, 0.59, 0.11));
c = lerp(l * float3(1.045, 1.0, 0.925), c, 0.62);                                  // closer to limestone, bits of brick keep their red
c *= lerp(0.74, 1.20, saturate((m1 * 0.6 + m2 * 0.4 - 0.55) * 1.1));
float ao = lerp(Bm.r, Am.r, k);
float flat_ = saturate((Nw.z - 0.60) * 2.6);
float fines = saturate((1.02 - l / 0.215) * 1.6) * (1.0 - k * 0.45);
float dust = flat_ * saturate(0.14 + fines * 0.55 + (m2 - 1.0) * 1.1);
float3 pale = float3(0.330, 0.314, 0.280) * lerp(0.82, 1.08, saturate(l * 3.4));
c = lerp(c, pale, dust * 0.72);
// gentler with the distance: Eli's lamp looks along the ground, and strong relief turned every far slope of it black
float2 n = lerp(Bn.xy * 1.25, An.xy * 1.35, k) * (1.0 - dust * 0.45) * lerp(0.72, 0.20, saturate((Dist - 200.0) / 800.0));
OutBase = c;
OutRough = lerp(clamp(lerp(Bm.g, Am.g, k) + 0.06, 0.55, 1.0), 0.95, dust);
OutAO = lerp(ao, 1.0, 0.25);
// laid on the ground's own normal: the pictures' x is the world's x, their y (down) the world's y
return normalize(Nw + float3(n.x, n.y, 0.0) * saturate(Nw.z * 1.2));
"""
STONE_HLSL = r"""
// A stone in the photograph of a limestone boulder, laid on it from its three sides in its own space; each a little lighter or darker, dust on its back
float3 w = pow(abs(Nl), 4.0);
w /= dot(w, 1.0);
float3 c = X * w.x + Y * w.y + Z * w.z;
float l = dot(c, float3(0.30, 0.59, 0.11));
float tone = lerp(0.48, 0.92, frac(Rnd * 7.31 + 0.42));
c = lerp(l * lerp(float3(1.0, 1.0, 1.0), float3(1.10, 1.0, 0.86), frac(Rnd * 3.7)), c, 0.45) * tone * lerp(0.75, 1.2, saturate(l * 2.2));
float dust = saturate((Nw.z - 0.35) * 1.7) * (0.30 + 0.55 * saturate(1.3 - l * 2.4));
OutBase = lerp(c, float3(0.330, 0.314, 0.280), dust * 0.8);
OutRough = lerp(0.84, 0.95, dust);
OutAO = 1.0;
float3 p = (float3(0.0, Xn.x, Xn.y) * w.x + float3(Yn.x, 0.0, Yn.y) * w.y + float3(Zn.x, Zn.y, 0.0) * w.z) * lerp(1.0, 0.35, saturate((Dist - 200.0) / 800.0)) * (1.0 - dust * 0.4);
p -= Nl * dot(p, Nl);
return normalize(Nw + AX * p.x + AY * p.y + AZ * p.z);
"""
ROCK_HLSL = r"""
// The shaft's wall: a photographed rock face laid round the arc, its beds level; the grain of dry limestone near by. On ledges lies what fell.
float m1 = dot(M1, 0.3333) / 0.235;
float3 c = C * lerp(0.72, 1.16, saturate(m1 * 0.55));
float l = dot(c, float3(0.30, 0.59, 0.11));
float near = saturate(1.0 - (Dist - 300.0) / 1500.0);
float g = dot(G, 0.3333) / 0.45;
l *= lerp(1.0, lerp(0.62, 1.30, saturate(g * 0.62)), 0.35 + 0.50 * near);
c = lerp(l * float3(1.02, 1.0, 0.95), c, 0.24) * 0.92;                                // grey limestone, a breath of the picture's ochre
// water has run down it for as long as it has been open: dark, a little shiny, in long streaks
float st = dot(S, 0.3333) / 0.235;
float runs = saturate((st - 1.06) * 3.2) * (1.0 - 0.6 * saturate(Nw.z));
c *= lerp(1.0, 0.46, runs);
float rough = lerp(clamp(Cm.g + 0.05, 0.6, 1.0), 0.42, runs * 0.8);
float2 n = Cn.xy * 1.5 + Gn.xy * lerp(0.25, 0.75, near);
// ledges
float led = smoothstep(0.45, 0.75, Nw.z);
float3 e = lerp(dot(E, float3(0.30, 0.59, 0.11)) * float3(1.045, 1.0, 0.925), E, 0.6);
c = lerp(c, e * 1.05, led);
rough = lerp(rough, 0.93, led);
OutBase = c;
OutRough = rough;
OutAO = lerp(lerp(Cm.r, 1.0, 0.2), 1.0, led);
float3 T = normalize(float3(-Nw.y, Nw.x, 0.0001));                                   // along the wall
float3 r = T * n.x * -1.0 + float3(0, 0, -1) * n.y;
return normalize(Nw + lerp(r, float3(En.xy, 0.0), led));
"""


def white(m, name):
    m.set_editor_property("tangent_space_normal", False)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    return m


OUTS = (("OutBase", 3), ("OutRough", 1), ("OutAO", 1))


def debris():
    m = white(F.fresh("M_L2_Debris", MATS), "M_L2_Debris")
    P = F.ex(m, unreal.MaterialExpressionWorldPosition, -2400, 0)
    u = lambda code, y: uv_node(m, code, (("P", P),), -2000, y, "TD ground")
    a = photo(m, "Debris", u("return P.xy / 205.0;", 0), -1500, 0)
    b = photo(m, "Grit", u("return P.xy / 305.0 + 0.37;", 800), -1500, 800)
    m1 = photo(m, "Grit", u("return float2(P.x * 0.8 + P.y * 0.6, P.y * 0.8 - P.x * 0.6) / 4100.0;", 1600), -1500, 1600, ("BC",))["BC"]
    m2 = photo(m, "Grit", u("return float2(P.x * 0.6 - P.y * 0.8, P.y * 0.6 + P.x * 0.8) / 1370.0 + 0.21;", 1900), -1500, 1900, ("BC",))["BC"]
    c = F.custom(m, DEBRIS_HLSL, ("A", "An", "Am", "B", "Bn", "Bm", "M1", "M2", "Nw", "Dist"), OUTS, -700, 300, "TD the cone")
    n = F.ex(m, unreal.MaterialExpressionVertexNormalWS, -1100, 1300)
    wire(c, {"A": (a["BC"], "RGB"), "An": (a["N"], "RGB"), "Am": (a["ORM"], "RGB"), "B": (b["BC"], "RGB"), "Bn": (b["N"], "RGB"), "Bm": (b["ORM"], "RGB"), "M1": (m1, "RGB"), "M2": (m2, "RGB"), "Nw": (n, ""), "Dist": (F.ex(m, unreal.MaterialExpressionPixelDepth, -1100, 1400), "")})
    return finish(m, c)


def stone():
    m = white(F.fresh("M_L2_Stone", MATS), "M_L2_Stone")
    P = F.ex(m, unreal.MaterialExpressionLocalPosition, -2400, 0)
    t = {}
    for i, (k, code) in enumerate((("X", "return P.yz / 62.0;"), ("Y", "return P.xz / 62.0 + 0.3;"), ("Z", "return P.xy / 62.0 + 0.6;"))):
        ph = photo(m, "Grain", uv_node(m, code, (("P", P),), -2000, 560 * i, "TD side"), -1500, 560 * i, ("BC", "N"))
        t[k], t[k + "n"] = (ph["BC"], "RGB"), (ph["N"], "RGB")
    c = F.custom(m, STONE_HLSL, ("X", "Y", "Z", "Xn", "Yn", "Zn", "Nw", "Nl", "AX", "AY", "AZ", "Rnd", "Dist"), OUTS, -700, 300, "TD a loose stone")
    F.axes(m, c, -1500, 1800)
    wire(c, dict(t, Nw=(F.ex(m, unreal.MaterialExpressionVertexNormalWS, -1100, 1700), ""), Rnd=(F.ex(m, unreal.MaterialExpressionPerInstanceRandom, -1100, 1500), ""),
                 Dist=(F.ex(m, unreal.MaterialExpressionPixelDepth, -1100, 1600), "")))
    return finish(m, c)


def rock():
    m = white(F.fresh("M_L2_Rock", MATS), "M_L2_Rock")
    P = F.ex(m, unreal.MaterialExpressionWorldPosition, -2600, 0)
    # round the arc: its middle is at x 8500, its radius 150 m (blender/td_l2_dalton.py: build_wall)
    arc = "float a = atan2(-P.y, 8500.0 - P.x); float2 q = float2(a * 15000.0, -P.z); "
    u = lambda code, y: uv_node(m, arc + code, (("P", P),), -2100, y, "TD round the shaft")
    cl = photo(m, "Cliff", u("return q / 570.0;", 0), -1600, 0)
    gr = photo(m, "Grain", u("return float2(q.x * 0.94 + q.y * 0.34, q.y * 0.94 - q.x * 0.34) / 172.0;", 800), -1600, 800, ("BC", "N"))
    m1 = photo(m, "Cliff", u("return q / 5300.0 + 0.4;", 1400), -1600, 1400, ("BC",))["BC"]
    st = photo(m, "Cliff", u("return float2(q.x / 730.0, q.y / 9000.0);", 1700), -1600, 1700, ("BC",))["BC"]
    e = photo(m, "Debris", uv_node(m, "return P.xy / 205.0;", (("P", P),), -2100, 2000, "TD ledges"), -1600, 2000, ("BC", "N"))
    c = F.custom(m, ROCK_HLSL, ("C", "Cn", "Cm", "G", "Gn", "M1", "S", "E", "En", "Nw", "Dist"), OUTS, -700, 300, "TD the shaft's wall")
    n = F.ex(m, unreal.MaterialExpressionVertexNormalWS, -1100, 1300)
    wire(c, {"C": (cl["BC"], "RGB"), "Cn": (cl["N"], "RGB"), "Cm": (cl["ORM"], "RGB"), "G": (gr["BC"], "RGB"), "Gn": (gr["N"], "RGB"), "M1": (m1, "RGB"), "S": (st, "RGB"),
             "E": (e["BC"], "RGB"), "En": (e["N"], "RGB"), "Nw": (n, ""), "Dist": (F.ex(m, unreal.MaterialExpressionPixelDepth, -1100, 1400), "")})
    return finish(m, c)


def plain(name, ph, tile, tint, dust):
    """A photograph on the mesh's own UVs (metres), with the dust on what faces up."""
    m = F.fresh(name, MATS)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    uv = F.ex(m, unreal.MaterialExpressionTextureCoordinate, -1500, 0, coordinate_index=0, u_tiling=1.0 / tile, v_tiling=1.0 / tile)
    t = photo(m, ph, uv, -1200, 0)
    c = F.custom(m, r"""
float up = saturate((Nw.z - 0.35) * 1.5) * Dust * saturate(0.35 + (1.0 - dot(A, 0.3333) * 3.0));
OutBase = lerp(A * Tint, float3(0.36, 0.345, 0.31), up);
OutRough = lerp(clamp(M.g + 0.05, 0.5, 1.0), 0.94, up);
OutAO = M.r;
return normalize(lerp(N * float3(1.2, 1.2, 1.0), float3(0, 0, 1), up * 0.5));
""", ("A", "N", "M", "Nw", "Tint", "Dust"), OUTS, -600, 0, "TD wood")
    wire(c, {"A": (t["BC"], "RGB"), "N": (t["N"], "RGB"), "M": (t["ORM"], "RGB"), "Nw": (F.ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 800), ""),
             "Tint": (F.ex(m, unreal.MaterialExpressionConstant3Vector, -900, 900, constant=unreal.LinearColor(*tint, 1.0)), ""), "Dust": (F.ex(m, unreal.MaterialExpressionConstant, -900, 1000, r=dust), "")})
    return finish(m, c)


def materials():
    SHORE.WATER_Z = WATER_Z
    for fn in (debris, stone, rock):
        m = fn()
        log("%s: %d pixel instructions" % (m.get_name(), mel.get_statistics(m).num_pixel_shader_instructions))
    plain("M_L2_Wood", "Bark", 1.0, (0.95, 0.92, 0.90), 0.75)
    plain("M_L2_Timber", "Planks", 1.8, (0.80, 0.78, 0.76), 0.85)


# ------------------------------------------------------------------ meshes
def ground():
    """SM_L2_Dalton again. It is walked on: its collision is its own fallback mesh, kept close to the full one."""
    fbx = os.path.join(SRC, "SM_L2_Dalton.fbx")
    path = DIR + "/SM_L2_Dalton"
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("auto_generate_collision", False),
                 ("generate_lightmap_u_vs", False), ("build_nanite", True), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        F.put(d, k, v)
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(F.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s 0" % F.CVAR)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)                                                       # a reimport would keep the old slots
    mesh = F.run_import(fbx, DIR, "SM_L2_Dalton", ui)
    if prev:
        unreal.SystemLibrary.execute_console_command(F.world(), "%s %s" % (F.CVAR, prev))
    if mesh is None:
        raise RuntimeError("could not import " + fbx)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    have = {str(a.asset_name): str(a.package_name) for a in reg.get_assets_by_path("/Game/TheDrop", recursive=True) if str(a.asset_name).startswith("M_") and str(a.asset_class_path.asset_name) == "Material"}
    have.update({n: MATS + "/" + n for n in ("M_L2_Debris", "M_L2_Rock", "M_L2_Wood", "M_L2_Timber")})
    sm, lost = list(mesh.get_editor_property("static_materials")), []
    for s in sm:
        sn = str(s.get_editor_property("material_slot_name"))
        if sn in have:
            s.set_editor_property("material_interface", eal.load_asset(have[sn]))
        else:
            lost.append(sn)
    ns = mesh.get_editor_property("nanite_settings")
    F.put(ns, "enabled", True)
    F.put(ns, "position_precision", 2)                                              # a quarter of a cm over 190 m
    if hasattr(unreal, "NaniteFallbackTarget"):
        F.put(ns, "fallback_target", unreal.NaniteFallbackTarget.RELATIVE_ERROR)
    F.put(ns, "fallback_relative_error", 0.012)                                     # percent of its size: about 2 cm, which is what is walked on
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, ns, False)
    mesh.set_editor_property("static_materials", sm)
    mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh, False)
    log("SM_L2_Dalton: %d triangles to walk on, slots without a material: %s" % (mesh.get_num_triangles(0), lost or "none"))


def props():
    """The bus and the signal, over the plain ones."""
    with open(os.path.join(F.SRC, "TD_Fire_dalton.json")) as f:
        man = json.load(f)
    sets = {"Bus41": (0.7, 0.35), "BusUnder": (0.8, 0.3), "Signal": (0.7, 0.3), "ShopSign": (0.6, 0.3)}
    F.textures(list(sets))
    worn = eal.load_asset(F.MAT_DIR + "/M_Fire_Worn")
    for s, (det, wet) in sets.items():
        mi = F.instance("M_Fire_" + s, worn)
        for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
            mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_%s_%s" % (s, t)))
        for p, v in (("TreadAmt", 0.0), ("DetailAmt", det), ("WetAmt", wet)):
            mel.set_material_instance_scalar_parameter_value(mi, p, v)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    F.DIRS["dalton"] = DIR
    F.meshes("dalton", man)
    for name in man["meshes"]:
        m = eal.load_asset(DIR + "/" + name)
        for i, s in enumerate(m.get_editor_property("static_materials")):
            slot = str(s.get_editor_property("material_slot_name"))
            if slot.startswith("M_L2_") and eal.does_asset_exist(MATS + "/" + slot):
                m.set_material(i, eal.load_asset(MATS + "/" + slot))
                eal.save_loaded_asset(m, False)
    for i in range(1, 7):                                                            # the stones a slide brings down
        m = eal.load_asset(DIR + "/SM_L2_Stone_%02d" % i) if eal.does_asset_exist(DIR + "/SM_L2_Stone_%02d" % i) else None
        if m is not None:
            m.set_material(0, eal.load_asset(MATS + "/M_L2_Stone"))
            eal.save_loaded_asset(m, False)


# ------------------------------------------------------------------ the level
def scatter(eas):
    path = os.path.join(SRC, "TD_L2_Scatter.json")
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TD_L2_Scatter":
            eas.destroy_actor(a)
    with open(path) as f:
        data = json.load(f)
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label("TD_L2_Scatter")
    act.set_folder_path("L2")
    batches, n = [], 0
    for b in data["batches"]:
        folder = "/Game/TheDrop/Environment/Hole/Meshes/" if b["mesh"].startswith("SM_Hole_") else "/Game/TheDrop/Environment/Rim/Meshes/"
        mesh = eal.load_asset(folder + b["mesh"]) if eal.does_asset_exist(folder + b["mesh"]) else None
        if mesh is None:
            unreal.log_warning("%s no mesh %s%s" % (TAG, folder, b["mesh"]))
            continue
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", mesh), ("collision", False), ("cull_distance", float(b["cull"])), ("cast_shadow", not b["mesh"].startswith("SM_Rim_Crumbs")), ("lumen_scene", False)):
            tb.set_editor_property(k, v)
        tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(i[0], i[1], i[2]), rotation=unreal.Rotator(roll=i[5], pitch=i[3], yaw=i[4]), scale=unreal.Vector(i[6], i[7], i[8])) for i in b["items"]])
        batches.append(tb)
        n += len(b["items"])
    act.set_editor_property("batches", batches)
    act.rebuild()
    stone_, k = eal.load_asset(MATS + "/M_L2_Stone"), 0                                  # the hole's own rocks, in Layer 2's limestone; saved with the level
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        sm = c.get_editor_property("static_mesh")
        if sm is not None and sm.get_name().startswith("SM_Hole_Rock") and "Brick" not in sm.get_name():
            for i in range(c.get_num_materials()):
                c.set_material(i, stone_)
            k += 1
    log("%d kinds of rock in M_L2_Stone" % k)
    log("scatter: %d pieces in %d batches" % (n, len(batches)))


FRONTS = "/Game/TheDrop/City/Fronts/Meshes/"
MARK = "TD_L2_Fronts"
# what stands at the houses: mesh, folder in the level ("L2/Block" gets the dust laid on it), the building whose place it takes or whose block it
# is on, and there its x, y (metres in the block's own frame, y north) and yaw. The first three stand exactly where their building does.
DRESS = [
    (FRONTS + "SM_Front_Houses5_C", "L2/Block", "SM_City_Terrace5", None),
    (FRONTS + "SM_Front_Corner_B", "L2/Block", "SM_City_ShopCorner", None),
    (DIR + "/SM_L2_ShopSign", "L2/Props", "SM_City_ShopCorner", None),
    (DIR + "/SM_L2_NewsBoard", "L2/Props", "SM_City_ShopCorner", (12.60, 4.05, 14.0)),
    (FRONTS + "SM_Front_PhoneBox", "L2/Block", "SM_City_ShopCorner", (6.35, 4.35, 0.0)),
    (FRONTS + "SM_Front_PillarBox", "L2/Block", "SM_City_Terrace5", (-8.35, 4.12, 180.0)),
]
ORIGIN = {"SM_City_Terrace5": (-15.0, 5.65), "SM_City_ShopCorner": (10.5, 5.65)}        # where those two stand on their halves of the block


def fronts(eas):
    """The city's shopfront, doors, pipes and boxes on Layer 2's two buildings, Mr. Okafor's board, a phone box and a letter box."""
    every = eas.get_all_level_actors()
    old = [a for a in every if MARK in [str(t) for t in a.tags]]
    if old:
        eas.destroy_actors(old)
    with open(os.path.join(SRC, "TD_L2_Dalton_layout.json")) as f:
        lay = {c["mesh"]: c for c in json.load(f)["city"] if c["mesh"] in ORIGIN}
    n = 0
    for path, folder, base, at in DRESS:
        m = eal.load_asset(path) if eal.does_asset_exist(path) else None
        if m is None:
            unreal.log_warning("%s no mesh %s" % (TAG, path))
            continue
        c = lay[base]
        t = unreal.Transform(location=unreal.Vector(*c["loc_cm"]), rotation=unreal.Quat(*c["quat"]).rotator(), scale=unreal.Vector(1.0, 1.0, 1.0))
        if at is not None:
            ox, oy = ORIGIN[base]
            here = unreal.Transform(location=unreal.Vector(100.0 * (at[0] - ox), -100.0 * (at[1] - oy), 0.0), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-at[2]), scale=unreal.Vector(1.0, 1.0, 1.0))
            t = unreal.MathLibrary.compose_transforms(here, t)
        a = eas.spawn_actor_from_object(m, t.translation, t.rotation.rotator())
        a.set_actor_label("Front_" + path.rsplit("_", 2)[-2] + "_" + path.rsplit("_", 1)[-1] if "Front" in path else path.rsplit("/", 1)[-1][3:])
        a.set_folder_path(folder)
        a.set_editor_property("tags", [unreal.Name(MARK)])
        k = a.get_component_by_class(unreal.StaticMeshComponent)
        if "Houses" in path or "ShopSign" in path:
            k.set_collision_profile_name("NoCollision")
        n += 1
    log("fronts: %d pieces" % n)


def level():
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    every = eas.get_all_level_actors()
    wade = next((a for a in every if isinstance(a, unreal.TDWadeZone)), None)
    if wade is not None:
        SHORE.WATER_Z = float(wade.get_editor_property("surface_z"))
        log("water at %.1f" % SHORE.WATER_Z)
    fronts(eas)                                                   # before the dust, which lies on them too
    n, k, skipped = DUST.dust_level(eas.get_all_level_actors())
    log("dust: %d actors on %d dusty materials%s" % (n, k, (" (left clean: %s)" % ", ".join(skipped)) if skipped else ""))
    scatter(eas)
    log("saved %s" % les.save_current_level())


if not os.environ.get("TD_L2_SURF_NO_RUN"):
    try:
        what = os.environ.get("TD_L2_SURF", "assets,level").split(",")
        if "assets" in what or "photos" in what:
            photos()
        if "assets" in what or "materials" in what:
            materials()
        if "assets" in what or "ground" in what:
            ground()
        if "assets" in what or "props" in what:
            props()
        if "level" in what:
            level()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
