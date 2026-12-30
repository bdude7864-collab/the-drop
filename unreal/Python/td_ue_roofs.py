"""THE DROP - Low Bank's roofs in the level: felt, slates, and everything that stands on them.

Headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_roofs.py -unattended

First, in Blender: td_roof_textures.py, td_roof_kit.py -- export, and td_roof_layout.py (plain Python). Then this script
1. imports export/roofs/T_Roof_Grunge.png and SM_Roof_*.fbx into /Game/TheDrop/City/Roofs (only files that changed);
2. builds the materials: M_Roof_Prop (one material for all the parts: colour, roughness, metal and a tint group travel in
   the mesh, see td_roof_lib.py), M_Yard_Brick, M_City_RoofFelt and M_City_Slate, with an instance of the last two for each
   building (its size, so that dirt and moss gather along the walls and every house has a roof of its own age);
3. puts those instances on the city's building meshes (the flat roofs still had the street's asphalt);
4. rebuilds the actor TD_Roofs from export/roofs/TD_Roofs_Placed.json. Safe to run again: it replaces, never adds twice.
TD_ROOFS_ONLY=nolevel does steps 1 to 3 (it touches no level, so it may run beside another helper's job), =place only step 4,
=materials the texture and step 2.
td_ue_yards.py imports the helpers and materials from here (TD_ROOFS_NO_RUN=1).
"""
import json
import os
import re
import sys

import unreal

TAG = "[TD roofs]"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "roofs")
DST = "/Game/TheDrop/City/Roofs"
MATS = DST + "/Materials"
CITY_MATS = "/Game/TheDrop/City/Materials"
CITY_MESHES = "/Game/TheDrop/City/Meshes"
HC = "/Game/TheDrop/Textures/HC/"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
OUTT = unreal.CustomMaterialOutputType
tools = unreal.AssetToolsHelpers.get_asset_tools()
# building mesh: (half width, depth, width of one owner's roof or 0) in metres, as td_city_lowbank.py builds them
FLAT = {"SM_City_ShopRow4": (12.0, 12.0, 6.0), "SM_City_ShopRow3": (9.0, 12.0, 6.0), "SM_City_ShopCorner": (6.0, 12.0, 6.0), "SM_City_Flats5": (15.3, 10.0, 0.0),
        "SM_City_Flats6": (9.3, 12.6, 0.0), "SM_City_Office8": (15.0, 20.0, 0.0), "SM_City_WarehouseFlat": (24.0, 24.0, 0.0), "SM_City_Modern10": (16.0, 16.0, 0.0),
        "SM_City_Tower16": (12.0, 18.0, 0.0), "SM_City_Tower22": (20.0, 14.0, 0.0)}
# building mesh: (half width, depth, house width, eaves height, rise)
PITCHED = {"SM_City_Terrace4": (10.0, 9.0, 5.0, 6.0, 2.5), "SM_City_Terrace5": (12.5, 9.0, 5.0, 6.0, 2.5), "SM_City_Terrace6": (15.0, 9.0, 5.0, 6.0, 2.5),
           "SM_City_Terrace3R": (9.0, 10.0, 6.0, 9.0, 2.9), "SM_City_Warehouse": (20.0, 20.0, 40.0, 16.8, 4.0)}


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def city():
    """td_ue_city.py's helpers (ex, link, lerp, wet_stage and so on), read without running the script."""
    before = os.environ.get("TD_CITY_NO_RUN")              # other scripts may follow in the same editor: leave no trace
    os.environ["TD_CITY_NO_RUN"] = "1"
    with open(os.path.join(HERE, "td_ue_city.py"), encoding="utf-8") as f:
        src = f.read().replace("\r\n", "\n")
    src = re.sub(r"\n(?:if [^\n]*\n[ \t]+)?main\(\)\s*$", "\n", src)
    if re.search(r"^main\(\)", src, re.M):
        raise RuntimeError("td_ue_city.py would run: its last lines have changed")
    ns = {"__file__": os.path.join(HERE, "td_ue_city.py"), "__name__": "td_ue_city_read"}
    try:
        exec(compile(src, "td_ue_city.py", "exec"), ns)
    finally:
        if before is None:
            os.environ.pop("TD_CITY_NO_RUN", None)
    return ns


def rain():
    """td_ue_rain.py, read without running it: its ground() puts standing water into broad hollows, with rings when it rains."""
    before = os.environ.get("TD_RAIN_NO_RUN")
    os.environ["TD_RAIN_NO_RUN"] = "1"
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        import td_ue_rain
        return td_ue_rain
    finally:
        if before is None:
            os.environ.pop("TD_RAIN_NO_RUN", None)


C = city()
ex, link, c1 = C["ex"], C["link"], C["c1"]


# ------------------------------------------------------------------ assets
def stamp_of(path, extra=""):
    st = os.stat(path)
    return "%d:%d:%s" % (st.st_size, int(st.st_mtime), extra)


def grunge():
    src, path = os.path.join(SRC, "T_Roof_Grunge.png"), DST + "/T_Roof_Grunge"
    stamp = stamp_of(src, "bc7")
    if eal.does_asset_exist(path):
        t = eal.load_asset(path)
        if eal.get_metadata_tag(t, "TD_SourceStamp") == stamp:
            return t
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", DST), ("destination_name", "T_Roof_Grunge"), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    t = eal.load_asset(path)
    t.set_editor_property("srgb", False)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
    eal.save_loaded_asset(t)
    return t


def import_meshes(src, dst, names, mats, collide=()):
    """FBX files -> static meshes with Nanite and their materials; files that have not changed since are left alone."""
    todo, stamps = [], {}
    for n in names:
        fbx = os.path.join(src, n + ".fbx")
        stamps[n] = stamp_of(fbx, "3")
        if eal.does_asset_exist(dst + "/" + n):
            if eal.get_metadata_tag(eal.load_asset(dst + "/" + n), "TD_SourceStamp") == stamps[n]:
                continue
        ui = unreal.FbxImportUI()
        for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True),
                     ("import_as_skeletal", False), ("import_animations", False), ("create_physics_asset", False),
                     ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
            ui.set_editor_property(k, v)
        d = ui.get_editor_property("static_mesh_import_data")
        for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                     ("auto_generate_collision", n in collide), ("one_convex_hull_per_ucx", True), ("build_nanite", True),
                     ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
            try:
                d.set_editor_property(k, v)
            except Exception as e:  # noqa
                unreal.log_warning("%s option %s: %s" % (TAG, k, e))
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = fbx, dst, n
        t.automated, t.replace_existing, t.save, t.options = True, True, False, ui
        todo.append((n, t))
    if todo:
        world = C["world"]()
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
        if prev:
            unreal.SystemLibrary.execute_console_command(world, "%s 0" % CVAR)
        tools.import_asset_tasks([t for _, t in todo])
        if prev:
            unreal.SystemLibrary.execute_console_command(world, "%s %s" % (CVAR, prev))
    out, missing = {}, set()
    fresh = {n for n, _ in todo}
    for n in names:
        mesh = eal.load_asset(dst + "/" + n) if eal.does_asset_exist(dst + "/" + n) else None
        if mesh is None:
            unreal.log_warning("%s no mesh %s after the import" % (TAG, n))
            continue
        out[n] = mesh
        sms = list(mesh.get_editor_property("static_materials"))
        change = False
        for sm in sms:
            slot = str(sm.get_editor_property("material_slot_name"))
            m = mats.get(slot) or mats.get(re.sub(r"_\d+$", "", slot))
            if m is None:
                missing.add(slot)
            elif sm.get_editor_property("material_interface") != m:
                sm.set_editor_property("material_interface", m)
                change = True
        if change:
            mesh.set_editor_property("static_materials", sms)
        if n in fresh:
            ns = mesh.get_editor_property("nanite_settings")
            if not ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", True)
                mesh.set_editor_property("nanite_settings", ns)
            eal.set_metadata_tag(mesh, "TD_SourceStamp", stamps[n])
        if change or n in fresh:
            eal.save_loaded_asset(mesh, False)
    log("%d meshes, %d of them new or changed%s" % (len(out), len(todo), "; no material for slots %s" % sorted(missing) if missing else ""))
    return out


# ------------------------------------------------------------------ material helpers
def material(name, folder):
    path = folder + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
        return m
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


def node(m, code, desc, inputs, outputs=(), out=None, x=-300, y=0):
    """A Custom node: inputs {name: (expression, output pin) or expression}, outputs [(name, type)]."""
    c = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, description=desc, output_type=out or OUTT.CMOT_FLOAT3)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", t)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    for n, e in inputs.items():
        src, pin = e if isinstance(e, tuple) else (e, "")
        if not mel.connect_material_expressions(src, pin, c, n):
            unreal.log_warning("%s %s: could not link %s (%s) to %s.%s" % (TAG, m.get_name(), src.get_name(), pin, desc, n))
    return c


def uv(m, scale, index=0, x=-1400, y=0):
    return ex(m, unreal.MaterialExpressionTextureCoordinate, x, y, coordinate_index=index, u_tiling=float(scale), v_tiling=float(scale))


def world_uv(m, metres, x=-1500, y=0):
    """World X and Y, one tile every so many metres."""
    xy = ex(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=True, g=True, b=False, a=False)
    link(ex(m, unreal.MaterialExpressionWorldPosition, x, y), xy, "")
    k = ex(m, unreal.MaterialExpressionMultiply, x + 300, y, const_b=1.0 / (100.0 * metres))
    link(xy, k, "A")
    return k


def tex(m, t, coords, kind="linear", x=-900, y=0):
    S = unreal.MaterialSamplerType
    e = ex(m, unreal.MaterialExpressionTextureSample, x, y, texture=t,
           sampler_type={"linear": S.SAMPLERTYPE_LINEAR_COLOR, "color": S.SAMPLERTYPE_COLOR, "masks": S.SAMPLERTYPE_MASKS, "normal": S.SAMPLERTYPE_NORMAL}[kind])
    link(coords, e, "UVs")
    return e


def local_position(m, x=-900, y=700):
    """Position in the instance's own frame, cm."""
    S = unreal.MaterialPositionTransformSource
    tp = ex(m, unreal.MaterialExpressionTransformPosition, x, y)
    tp.set_editor_property("transform_source_type", S.TRANSFORMPOSSOURCE_WORLD)
    tp.set_editor_property("transform_type", getattr(S, "TRANSFORMPOSSOURCE_INSTANCE", S.TRANSFORMPOSSOURCE_LOCAL))
    link(ex(m, unreal.MaterialExpressionWorldPosition, x - 200, y), tp, "")
    return tp


def scalar(m, name, value, x=-900, y=900):
    return ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(value))


def weather(m, name, x=-900, y=1100):
    path = C["WEATHER_MPC"]
    if eal.does_asset_exist(path):
        return ex(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=eal.load_asset(path), parameter_name=name)
    return c1(m, 0.0, x, y)


def finish(m, base, rough, porosity, puddles, metal=None, normal=None, emissive=None, spec=None):
    """Weather on top, then the outputs; flags for Nanite and instances. With puddles the surface gets the ground of
    td_ue_rain.py, whose water stands in broad hollows (the felt's tide marks follow the same hollows)."""
    g = None
    if puddles and eal.does_asset_exist(C["WEATHER_MPC"]):
        up = ex(m, unreal.MaterialExpressionComponentMask, -200, -520, r=False, g=False, b=True, a=False)
        link(ex(m, unreal.MaterialExpressionVertexNormalWS, -350, -520), up, "")
        g = rain().ground(m, base, rough, normal, up, porosity, c1(m, 0.0, -200, -600), False, 0, -400)
    if g is not None:
        b, r, normal = g, g, (g, "OutN")
    else:
        b, r = C["wet_stage"](m, base, rough, porosity, False)
    mel.connect_material_property(b, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(r, "OutRough" if r is b else "", MP.MP_ROUGHNESS)
    for src, prop in ((metal, MP.MP_METALLIC), (normal, MP.MP_NORMAL), (emissive, MP.MP_EMISSIVE_COLOR), (spec, MP.MP_SPECULAR)):
        if src is not None:
            e, pin = src if isinstance(src, tuple) else (src, "")
            mel.connect_material_property(e, pin, prop)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
        mel.set_material_usage(m, u)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def pick(m, node_, pin, x=0, y=0):
    """An extra output of a Custom node as an expression of its own (wet_stage links default outputs only)."""
    e = ex(m, unreal.MaterialExpressionMultiply, x, y, const_b=1.0)
    if not mel.connect_material_expressions(node_, pin, e, "A"):
        unreal.log_warning("%s %s: no output %s" % (TAG, m.get_name(), pin))
    return e


# ------------------------------------------------------------------ the parts
PROP_HLSL = r"""
// One material for every part on the roofs and in the yards. The mesh says what a surface is made of (vertex colour,
// roughness and metal in UV1), which family of colours it may take (UV2.x) and which part of the object it is (UV2.y);
// PerInstanceRandom then colours each part of each copy differently. Then the weather of twenty years.
float3 base = pow(saturate(VC), 2.2);
int g = (int)(TS.x + 0.5);
float seed = frac(1.0 - TS.y);
float h1 = frac(sin(dot(float2(Rnd * 7.13 + 0.31, seed * 3.7 + 0.17), float2(12.9898, 78.233))) * 43758.5453);
float h2 = frac(h1 * 57.31 + Rnd * 3.7);
float rough = RM.x, metal = 1.0 - RM.y;
static const float3 TIMB[7] = {float3(0.19,0.17,0.145), float3(0.145,0.125,0.10), float3(0.21,0.13,0.07), float3(0.075,0.052,0.036), float3(0.13,0.14,0.11), float3(0.15,0.085,0.05), float3(0.045,0.036,0.03)};
static const float3 DOOR[8] = {float3(0.02,0.058,0.035), float3(0.085,0.016,0.016), float3(0.014,0.014,0.015), float3(0.045,0.095,0.15), float3(0.34,0.315,0.25), float3(0.17,0.14,0.11), float3(0.10,0.11,0.115), float3(0.03,0.075,0.075)};
static const float3 CLOT[9] = {float3(0.58,0.58,0.56), float3(0.025,0.032,0.08), float3(0.20,0.20,0.21), float3(0.26,0.045,0.045), float3(0.15,0.25,0.35), float3(0.03,0.03,0.032), float3(0.45,0.36,0.25), float3(0.50,0.52,0.55), float3(0.10,0.17,0.10)};
static const float3 PLAS[8] = {float3(0.32,0.03,0.025), float3(0.03,0.085,0.27), float3(0.045,0.17,0.07), float3(0.50,0.33,0.04), float3(0.52,0.51,0.47), float3(0.02,0.02,0.022), float3(0.05,0.22,0.24), float3(0.36,0.12,0.03)};
static const float3 UNIT[6] = {float3(0.44,0.43,0.38), float3(0.33,0.34,0.34), float3(0.40,0.37,0.29), float3(0.20,0.21,0.22), float3(0.48,0.48,0.46), float3(0.27,0.27,0.25)};
static const float3 POTS[6] = {float3(0.29,0.115,0.055), float3(0.35,0.26,0.15), float3(0.20,0.085,0.045), float3(0.055,0.042,0.038), float3(0.31,0.15,0.08), float3(0.25,0.19,0.12)};
static const float3 TARP[5] = {float3(0.028,0.085,0.24), float3(0.035,0.10,0.055), float3(0.20,0.20,0.19), float3(0.03,0.075,0.21), float3(0.10,0.085,0.06)};
static const float3 PAIN[7] = {float3(0.09,0.125,0.15), float3(0.22,0.05,0.03), float3(0.27,0.245,0.19), float3(0.045,0.095,0.065), float3(0.33,0.33,0.31), float3(0.30,0.19,0.035), float3(0.05,0.052,0.055)};
if (g == 1) base *= TIMB[(int)(h1 * 6.999)];
else if (g == 2) base *= DOOR[(int)(h1 * 7.999)];
else if (g == 3) base *= CLOT[(int)(h1 * 8.999)];
else if (g == 4) base *= PLAS[(int)(h1 * 7.999)];
else if (g == 5) base *= UNIT[(int)(h1 * 5.999)];
else if (g == 6) base *= POTS[(int)(h1 * 5.999)];
else if (g == 7) base *= TARP[(int)(h1 * 4.999)];
else if (g == 10) base *= PAIN[(int)(h1 * 6.999)];
else if (g == 11)
{   // slates: one kind for the whole of a small roof, by the copy and not by the slate
    float k = frac(Rnd * 17.31 + 0.23);
    base *= k < 0.42 ? float3(1.0, 1.0, 1.0) : k < 0.60 ? float3(1.12, 0.95, 1.02) : k < 0.72 ? float3(1.00, 1.12, 0.95) : k < 0.84 ? float3(0.72, 0.70, 0.66) : k < 0.94 ? float3(1.95, 0.92, 0.55) : float3(1.9, 1.75, 1.45);
}
bool glass = g == 8 || g == 9;
if (g == 8) base *= float3(0.020, 0.026, 0.028);
if (g == 9) base = float3(0.30, 0.21, 0.10);
float up = saturate(N.z), wall = 1.0 - abs(N.z);
float cloud = GA.g, runs = GA.b, clump = GA.a, grain = GB.r, fine = GB.a;
float age = 0.45 + 0.75 * h2;                                                      // some copies are older than others
base *= lerp(0.82, 1.14, cloud) * lerp(0.92, 1.07, grain);
// wood: grain along the board
if (g == 1) base *= lerp(0.72, 1.12, runs);
// dirt sits where the rain does not reach, runs down the walls and lies on top
float dirt = saturate((1.0 - Sky) * 0.85 + wall * smoothstep(0.50, 0.92, runs) * 0.55 * age + up * smoothstep(0.42, 0.85, cloud) * 0.42 * age);
dirt = saturate(dirt * (glass ? 0.75 : 1.0));
float3 dcol = lerp(float3(0.045, 0.040, 0.032), float3(0.115, 0.105, 0.085), up * 0.75);
base = lerp(base, dcol, dirt * (metal > 0.3 ? 0.55 : 0.62));
rough = lerp(rough, 0.93, dirt * 0.75);
// rust: on steel and old paint, in patches that start at the bottom edges and seams
float iron = metal > 0.2 ? 1.0 : (g == 5 || g == 10) ? 0.65 : 0.0;
float rust = iron * smoothstep(0.80, 0.93, clump * 0.55 + (1.0 - Sky) * 0.35 + h2 * 0.32 + fine * 0.14);
base = lerp(base, lerp(float3(0.15, 0.055, 0.022), float3(0.075, 0.032, 0.018), grain), rust);
// moss and lichen on what is rough, faces the sky or the north and stays damp
float damp = saturate(up * 0.9 + saturate(-N.y) * 0.35) * (rough > 0.80 && g != 3 && !glass ? 1.0 : 0.0);
float moss = damp * smoothstep(0.86, 0.98, clump * 0.62 + (1.0 - Sky) * 0.30 + h2 * 0.26 + fine * 0.10);
base = lerp(base, lerp(float3(0.032, 0.046, 0.014), float3(0.085, 0.092, 0.03), fine), moss * 0.85);
float lichen = damp * smoothstep(0.955, 0.985, fine) * smoothstep(0.35, 0.7, cloud);
base = lerp(base, float3(0.36, 0.36, 0.29), lichen * 0.7);
OutMetal = metal * (1.0 - saturate(dirt * 0.9 + rust + moss));
OutRough = lerp(rough, 0.96, max(rust, moss));
// a lamp left on under a rooflight: warm through the dirty glass, faint by day, plain on a dark day
Lamp = g == 9 ? float3(1.0, 0.62, 0.30) * (0.35 + 3.0 * Gloom) * lerp(0.45, 1.0, cloud) * (1.0 - dirt * 0.8) : float3(0.0, 0.0, 0.0);
return base;
"""


def mat_prop(G):
    m = material("M_Roof_Prop", MATS)
    vc = ex(m, unreal.MaterialExpressionVertexColor, -1400, -400)
    ga, gb = tex(m, G, uv(m, 0.37, 0, -1400, -100), y=-100), tex(m, G, uv(m, 1.45, 0, -1400, 150), y=150)
    c = node(m, PROP_HLSL, "TD roof part",
             {"VC": vc, "Sky": (vc, "A"), "RM": uv(m, 1.0, 1, -1400, 300), "TS": uv(m, 1.0, 2, -1400, 400), "Rnd": ex(m, unreal.MaterialExpressionPerInstanceRandom, -1400, 500),
              "N": ex(m, unreal.MaterialExpressionVertexNormalWS, -1400, 600), "GA": (ga, "RGBA"), "GB": (gb, "RGBA"), "Gloom": weather(m, "Gloom")},
             (("OutRough", OUTT.CMOT_FLOAT1), ("OutMetal", OUTT.CMOT_FLOAT1), ("Lamp", OUTT.CMOT_FLOAT3)))
    return finish(m, c, pick(m, c, "OutRough"), 0.5, False, metal=(c, "OutMetal"), emissive=(c, "Lamp"))


BRICK_HLSL = r"""
// Old brickwork: chimney heads and party walls on the roofs, yard walls and outhouses below. Each copy has its own brick
// and soot; walls marked paintable (UV2.x = 1) are now and then limewashed or painted, and the paint is coming off.
float h1 = frac(sin(Rnd * 312.71 + 0.7) * 43758.5453), h2 = frac(h1 * 71.3 + 0.19), h3 = frac(h1 * 239.7 + 0.53);
float wall = 1.0 - abs(N.z), up = saturate(N.z);
float cloud = GA.g, runs = GA.b, clump = GA.a, fine = GB.a, grain = GB.r;
float lum = dot(Albedo, float3(0.3, 0.6, 0.1));
bool yard = TS.x > 0.5;
float3 tone = h1 < 0.34 ? float3(0.80, 0.76, 0.74) : h1 < 0.62 ? float3(0.62, 0.55, 0.52) : h1 < 0.84 ? float3(0.92, 0.80, 0.68) : float3(1.02, 0.92, 0.86);
float3 base = Albedo * tone * VC * lerp(0.80, 1.15, cloud);
float soot = yard ? 0.18 + 0.30 * h3 : 0.32 + 0.38 * h3;                            // coal smoke stays on the chimneys
base = lerp(base, float3(0.022, 0.020, 0.019) + base * 0.28, saturate(soot * lerp(0.35, 1.5, cloud) + wall * smoothstep(0.6, 0.95, runs) * 0.30));
float height = HL * 0.01;
if (yard && h2 < 0.34)
{
    float3 paint = h3 < 0.5 ? float3(0.52, 0.51, 0.46) : h3 < 0.68 ? float3(0.44, 0.39, 0.28) : h3 < 0.84 ? float3(0.22, 0.29, 0.33) : float3(0.30, 0.30, 0.29);
    float keep = smoothstep(0.80, 0.66, clump * 0.45 + (1.0 - Sky) * 0.30 + fine * 0.22 + saturate(0.55 - height) * 0.75 + (h1 - 0.5) * 0.3);
    base = lerp(base, paint * lerp(0.70, 1.12, saturate(lum * 6.0)) * lerp(0.72, 1.08, cloud) * lerp(1.0, 0.72, smoothstep(0.55, 0.95, runs)), keep * 0.94);
}
float dirt = saturate((1.0 - Sky) * 0.75);
base = lerp(base, float3(0.045, 0.040, 0.032), dirt * 0.6);
// the foot of a yard wall: splashed, damp and green, higher on the north side
if (yard)
{
    float foot = saturate(1.0 - height / (0.35 + 0.55 * cloud));
    base = lerp(base, base * float3(0.52, 0.52, 0.45), foot * wall);
    float green = foot * wall * smoothstep(0.45, 0.8, clump * 0.6 + fine * 0.3 + saturate(-N.y) * 0.3);
    base = lerp(base, float3(0.045, 0.062, 0.022), green * 0.75);
}
float moss = up * smoothstep(0.62, 0.85, clump * 0.75 + fine * 0.25 + (h3 - 0.5) * 0.3);
base = lerp(base, lerp(float3(0.035, 0.05, 0.016), float3(0.09, 0.095, 0.032), fine), moss * 0.85);
OutRough = saturate(lerp(Rough, 0.96, max(dirt, moss) * 0.7));
return base;
"""


def mat_brick(G):
    m = material("M_Yard_Brick", MATS)
    tc = uv(m, 0.25, 0, -1700, 0)                          # the kit's brick: one tile is 4 m, see td_ue_textured_materials.py
    off = ex(m, unreal.MaterialExpressionConstant2Vector, -1700, 120, r=0.0, g=0.75)
    co = ex(m, unreal.MaterialExpressionAdd, -1500, 40)
    link(tc, co, "A")
    link(off, co, "B")
    T = {k: eal.load_asset(HC + "T_HC_Brick_" + k) for k in ("BC", "ORM", "N")}
    bc, orm, nn = tex(m, T["BC"], co, "color", y=-500), tex(m, T["ORM"], co, "masks", y=-300), tex(m, T["N"], co, "normal", y=1500)
    ga, gb = tex(m, G, uv(m, 0.29, 0, -1400, -100), y=-100), tex(m, G, uv(m, 1.3, 0, -1400, 150), y=150)
    vc = ex(m, unreal.MaterialExpressionVertexColor, -1400, 350)
    hz = ex(m, unreal.MaterialExpressionComponentMask, -700, 700, r=False, g=False, b=True, a=False)
    link(local_position(m), hz, "")
    c = node(m, BRICK_HLSL, "TD yard brick",
             {"Albedo": (bc, "RGB"), "Rough": (orm, "G"), "VC": vc, "Sky": (vc, "A"), "TS": uv(m, 1.0, 2, -1400, 500), "Rnd": ex(m, unreal.MaterialExpressionPerInstanceRandom, -1400, 600),
              "N": ex(m, unreal.MaterialExpressionVertexNormalWS, -1400, 700), "GA": (ga, "RGBA"), "GB": (gb, "RGBA"), "HL": hz},
             (("OutRough", OUTT.CMOT_FLOAT1),))
    return finish(m, c, pick(m, c, "OutRough"), 0.7, False, normal=(nn, "RGB"))


# ------------------------------------------------------------------ the roofs themselves
FELT_HLSL = r"""
// An old flat roof. Mineral felt laid in rolls 0.92 m wide with the bitumen bled out at the laps, every owner's stretch
// (UnitW) of its own age and kind: grey or green mineral, bare black, silver paint coming off, stone chippings. Torched
// patches, silt and tide marks where water stands (in the hollows of td_ue_rain.py's ground, see the end of its
// GROUND_ROAD: Flow is its texture, HC the hole's centre in this world and the city's turn), moss along the walls.
float2 p = float2(PL.x, -PL.y) * 0.01;                                            // metres: along the front, front to back
float ux = p.x + HalfW;
float unit = UnitW > 0.1 ? floor(ux / UnitW) : 0.0;
float U = UnitW > 0.1 ? UnitW : 2.0 * HalfW;
float fx = ux - unit * U;
float seed = frac(sin(unit * 12.9898 + Rnd * 437.23 + 0.37) * 43758.5453);
float s2 = frac(seed * 91.7 + 0.13), s3 = frac(seed * 317.1 + 0.71), s4 = frac(seed * 733.3 + 0.29);
float edge = max(0.0, min(min(fx, U - fx), min(p.y, Depth - p.y)) - 0.24);
float cloud = GA.g, clump = GA.a, broad = GC.g, grain = GB.r, fine = GB.a;
float2 q = s2 > 0.4 ? p : p.yx;
float wob = (GB.g - 0.5) * 0.035;
float row = floor(q.y / 0.92), v = q.y - row * 0.92 + wob;
float rr = frac(sin(row * 78.233 + seed * 311.7) * 43758.5453);
float len = q.x / 7.6 + rr * 3.0, roll = floor(len), e = (len - roll) * 7.6 + wob;
float rc = frac(sin(roll * 39.35 + row * 11.135 + seed * 83.1) * 43758.5453);
int kind = seed < 0.40 ? 0 : seed < 0.58 ? 1 : seed < 0.72 ? 2 : seed < 0.84 ? 3 : 4;
float3 felt = kind == 0 ? float3(0.088, 0.090, 0.087) : kind == 1 ? float3(0.064, 0.080, 0.060) : kind == 2 ? float3(0.036, 0.036, 0.038) : kind == 3 ? float3(0.27, 0.27, 0.262) : float3(0.17, 0.155, 0.13);
float rough = 0.93;
float3 base = felt * lerp(0.80, 1.20, rc) * lerp(0.80, 1.16, cloud) * lerp(0.78, 1.18, grain);
if (kind == 3)
{   // solar paint: worn through to the felt in flakes and along the laps
    float worn = smoothstep(0.50, 0.70, clump * 0.45 + broad * 0.45 + 0.12 * (1.0 - saturate(v / 0.15)) + (s3 - 0.5) * 0.3);
    base = lerp(base, float3(0.05, 0.05, 0.05) * lerp(0.8, 1.2, grain), worn);
    rough = lerp(0.55, 0.92, worn);
}
if (kind == 4)
{   // chippings: pale stones on black bitumen, swept thin by wind and water
    float thin = smoothstep(0.55, 0.85, broad * 0.7 + cloud * 0.35);
    float stone = smoothstep(0.22, 0.42, grain - thin * 0.45);
    base = lerp(float3(0.026, 0.026, 0.027), base * lerp(0.75, 1.5, fine), stone);
}
float lap = 1.0 - smoothstep(0.004, 0.020, abs(v - 0.085));
lap = max(lap, 1.0 - smoothstep(0.004, 0.020, abs(e - 0.10)));
float over = v < 0.085 || e < 0.10 ? 1.0 : 0.0;                                    // the doubled strip
if (kind != 4)
{
    base = lerp(base, base * 0.86, over * 0.7);
    base = lerp(base, float3(0.013, 0.013, 0.014), lap * lerp(0.55, 0.95, rc));
    rough = lerp(rough, 0.42, lap * 0.8);
}
// patches torched on over old leaks, a bitumen edge round each
float2 cell = floor(p / 2.7), cp = p - (cell + 0.5) * 2.7;
float k1 = frac(sin(dot(cell, float2(127.1, 311.7)) + seed * 97.0) * 43758.5453), k2 = frac(k1 * 57.7 + 0.21), k3 = frac(k1 * 131.9 + 0.47);
if (k1 < 0.10 + 0.16 * s3)
{
    float2 hs = float2(lerp(0.25, 0.85, k2), lerp(0.18, 0.55, k3));
    float2 o = (float2(k3, k2) - 0.5) * 0.7;
    float a = (k2 - 0.5) * 0.3;
    float2 d2 = float2(cp.x * cos(a) + cp.y * sin(a), cp.y * cos(a) - cp.x * sin(a)) - o;
    float d = max(abs(d2.x) - hs.x, abs(d2.y) - hs.y) + wob * 0.6;
    float3 pc = k3 < 0.5 ? float3(0.032, 0.032, 0.034) : k3 < 0.8 ? float3(0.075, 0.093, 0.070) : float3(0.115, 0.115, 0.11);
    base = lerp(base, pc * lerp(0.85, 1.15, grain), 1.0 - smoothstep(-0.004, 0.006, d));
    float rim = 1.0 - smoothstep(0.02, 0.055, abs(d - 0.02) + (fine - 0.5) * 0.02);
    base = lerp(base, float3(0.012, 0.012, 0.013), rim * 0.85);
    rough = lerp(rough, 0.45, rim * 0.6);
}
// where water stands: silt inside, a tide line at its edge and older ones further in
float ty = HC.w * 0.01745329;
float2 tr = WP.xy - HC.xy, tp = float2(dot(tr, float2(cos(ty), sin(ty))) + 7930.0, dot(tr, float2(-sin(ty), cos(ty))) - 3126.0);
float Pn = 0.72 * Texture2DSampleLevel(Flow, FlowSampler, tp / float2(5200.0, 4700.0) + float2(0.21, 0.40), 0.0).b
         + 0.24 * Texture2DSampleLevel(Flow, FlowSampler, tp / float2(1900.0, 2100.0) + float2(0.70, 0.10), 0.0).b
         + 0.09 * (Texture2DSampleLevel(Flow, FlowSampler, tp / 310.0, 3.5).a - 0.5);
float silt = smoothstep(0.64, 0.80, Pn);
base = lerp(base, base * 0.55 + float3(0.050, 0.044, 0.035) * lerp(0.75, 1.15, cloud), silt * 0.55);
float tide = (1.0 - smoothstep(0.0, 0.007, abs(Pn - 0.66))) * 0.55 + (1.0 - smoothstep(0.0, 0.004, abs(Pn - 0.745))) * 0.35;
base = lerp(base, base * 0.42, tide * smoothstep(0.2, 0.6, cloud));
// dirt washed to the walls, and moss where it stays damp: along the parapets, in the laps, all over a roof nobody visits
float near = saturate(1.0 - edge / (0.55 + 0.9 * broad));
base = lerp(base, float3(0.050, 0.045, 0.036), near * 0.55);
float m = near * (0.30 + 0.32 * s3) + lap * 0.15 + (s4 > 0.80 ? 0.24 : 0.0) + (silt - 0.3) * 0.08;
float moss = smoothstep(0.86, 1.08, clump * 0.62 + m + (broad - 0.5) * 0.45);
base = lerp(base, lerp(float3(0.026, 0.036, 0.013), float3(0.080, 0.083, 0.030), fine), moss * 0.88);
OutRough = lerp(rough, 0.97, moss);
// the laps stand a few millimetres proud and catch the light
float2 tilt = float2(0.0, 0.0);
if (kind != 4)
{
    tilt.y = (1.0 - smoothstep(0.0, 0.03, abs(v - 0.085))) * 0.35;
    tilt.x = (1.0 - smoothstep(0.0, 0.03, abs(e - 0.10))) * 0.35;
}
if (s2 <= 0.4) tilt = tilt.yx;
OutN = normalize(float3(tilt.x + (grain - 0.5) * 0.16 + (fine - 0.5) * moss * 0.5, tilt.y + (GB.b - 0.5) * 0.10, 1.0));
return base;
"""


def mat_felt(G):
    m = material("M_City_RoofFelt", CITY_MATS)
    ga, gb = tex(m, G, world_uv(m, 2.7, y=-300), y=-300), tex(m, G, world_uv(m, 0.62, y=-50), y=-50)
    gc = tex(m, G, world_uv(m, 13.0, y=200), y=200)
    W = rain()
    c = node(m, FELT_HLSL, "TD roof felt",
             {"PL": local_position(m), "Rnd": ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 850), "GA": (ga, "RGBA"), "GB": (gb, "RGBA"), "GC": (gc, "RGBA"),
              "WP": ex(m, unreal.MaterialExpressionWorldPosition, -900, 1150), "HC": weather(m, "HoleCentre", y=1250), "Flow": W.tex_object(m, eal.load_asset(W.FLOW), -900, 1350),
              "HalfW": scalar(m, "HalfW", 1000.0, y=950), "Depth": scalar(m, "Depth", 1000.0, y=1000), "UnitW": scalar(m, "UnitW", 0.0, y=1050)},
             (("OutRough", OUTT.CMOT_FLOAT1), ("OutN", OUTT.CMOT_FLOAT3)))
    return finish(m, c, pick(m, c, "OutRough"), 0.55, True, normal=(c, "OutN"))


SLATE_HLSL = r"""
// Terrace roofs, house by house. Welsh slate in 0.22 m courses, each slate its own tone and lying a hair out of true, so
// that a sunlit roof glitters unevenly; some houses have been done again: in concrete tiles, in flat grey fibre slates, or
// slurried over with bitumen or cement. Lost and slipped slates, patches of odd ones, soot and lime below the stacks (which
// stand on the party walls), moss from the eaves up and most on the side that faces north.
float2 p = float2(PL.x, -PL.y) * 0.01;
float side = p.y > Depth * 0.5 ? 1.0 : 0.0;
float run = Depth * 0.5, L = sqrt(run * run + Rise * Rise);
float y = side > 0.5 ? Depth - p.y : p.y;
float v = y * L / run;                                                            // metres up the slope from the eaves
float ux = p.x + HalfW, house = floor(clamp(ux, 0.01, 2.0 * HalfW - 0.01) / HouseW);
float u = ux + side * 53.0;
float seed = frac(sin(house * 12.9898 + Rnd * 437.23 + 0.11) * 43758.5453);
float s2 = frac(seed * 91.7 + 0.13), s3 = frac(seed * 317.1 + 0.71), s4 = frac(seed * 733.3 + 0.29);
int kind = seed < 0.64 ? 0 : seed < 0.76 ? 1 : seed < 0.90 ? 2 : 3;                // slate, concrete tile, fibre slate, slurried slate
float cloud = GA.g, clump = GA.a, broad = GC.g, runs = GC.b, grain = GB.r, fine = GB.a;
float gauge = kind == 1 ? 0.30 : 0.22, w = kind == 1 ? 0.30 : 0.27;
float row = floor(v / gauge), fv = v - row * gauge;
float2 off = float2(frac(sin(row * 41.7 + seed * 19.0) * 4375.85), 0.0) * 0.03;
float col = floor((u + off.x) / w + (kind == 1 ? 0.0 : 0.5 * fmod(abs(row), 2.0)));
float fu = (u + off.x) - (col - (kind == 1 ? 0.0 : 0.5 * fmod(abs(row), 2.0))) * w;
float a1 = frac(sin(dot(float2(col, row), float2(12.9898, 78.233)) + seed * 57.0) * 43758.5453);
float a2 = frac(a1 * 57.31 + 0.17), a3 = frac(a1 * 131.7 + 0.61);
float far = saturate((Dist * 0.01 - 45.0) / 90.0);                                 // single slates blur out with distance
float3 base;
float rough;
float3 sl = s2 < 0.55 ? float3(0.078, 0.084, 0.096) : s2 < 0.80 ? float3(0.088, 0.078, 0.090) : float3(0.080, 0.092, 0.084);     // blue-grey, purple, green
// the Welsh ones are photographs: every slate is one of 64 cut out of roof_slates_03, some mirrored (T_HC_SlateFace)
float2 cell = floor(float2(a1, a2) * 7.999), lf = clamp(float2(fu / w, 1.0 - fv / gauge), 0.012, 0.988);
if (a3 > 0.5) lf.x = 1.0 - lf.x;
float2 fuv = (cell + lf) / 8.0, gx = ddx(float2(u / 0.27, v / 0.22)) / 8.0, gy = ddy(float2(u / 0.27, v / 0.22)) / 8.0;
float3 face = Texture2DSampleGrad(Face, FaceSampler, fuv, gx, gy).rgb / float3(0.0658, 0.0655, 0.0635);
float2 fn = (Texture2DSampleGrad(FaceN, FaceNSampler, fuv, gx, gy).rg * 2.0 - 1.0) * float2(a3 > 0.5 ? -1.0 : 1.0, 1.0);
if (kind == 0) { base = sl * lerp(float3(1.0, 1.0, 1.0), face, 1.0 - far * 0.75) * lerp(lerp(0.80, 1.26, a1 * a1 * 0.6 + a2 * 0.4), 1.0, far * 0.75); rough = lerp(0.46, 0.68, a2); }
else if (kind == 1) { float3 t = s3 < 0.45 ? float3(0.145, 0.072, 0.048) : s3 < 0.75 ? float3(0.11, 0.075, 0.055) : float3(0.12, 0.118, 0.11); base = t * lerp(lerp(0.82, 1.18, a1), 1.0, far * 0.6); rough = 0.88; }
else if (kind == 2) { base = float3(0.060, 0.063, 0.068) * lerp(lerp(0.88, 1.12, a1), 1.0, far * 0.6); rough = 0.52; }
else { base = (s3 < 0.5 ? float3(0.040, 0.040, 0.042) : float3(0.235, 0.23, 0.215)) * lerp(0.86, 1.12, a1) * lerp(0.75, 1.2, cloud); rough = 0.85; }
base *= lerp(0.84, 1.14, cloud) * lerp(0.92, 1.08, grain);
// the edges: a shadow under each tail, a joint each side
float sh = 1.0 - smoothstep(0.004, 0.022, fv + (a2 - 0.5) * 0.010);
float jo = kind == 1 ? 0.0 : 1.0 - smoothstep(0.002, 0.008, min(fu, w - fu));
base *= 1.0 - saturate(max(sh * 0.62, jo * 0.55)) * (kind == 3 ? 0.45 : 1.0) * (1.0 - far * 0.65);
// tiles: a double roll across each one
float roll = kind == 1 ? sin(fu / w * 12.566) : 0.0;
base *= 1.0 + roll * 0.10 * (1.0 - far);
// slates gone, slates slid, and patches of odd ones where somebody has been up
float neglect = kind == 0 ? smoothstep(0.35, 0.95, s4) : 0.0;
float gone = neglect * step(0.988 - 0.010 * neglect, a3) * step(0.35, broad);
base = lerp(base, float3(0.010, 0.009, 0.008), gone);
float2 pc = floor(float2(u / 1.9, v / 1.32));
float p1 = frac(sin(dot(pc, float2(127.1, 311.7)) + seed * 91.0) * 43758.5453);
if (kind == 0 && p1 < 0.05 + 0.05 * s3) base = lerp(base, float3(0.13, 0.135, 0.14) * lerp(0.8, 1.2, a1), 0.75 * step(0.25, a2));
// below the stacks: soot from above, lime out of the mortar, a rusty run from an aerial's bracket
float dx = abs(ux - round(ux / HouseW) * HouseW);
float below = saturate(1.0 - dx / 0.62) * saturate(v / L) * step(HouseW, 20.0);
base = lerp(base, float3(0.026, 0.024, 0.023), below * smoothstep(0.35, 0.8, runs) * 0.55);
base = lerp(base, float3(0.27, 0.262, 0.24), below * smoothstep(0.70, 0.95, 1.0 - runs) * 0.45);
base = lerp(base, float3(0.11, 0.05, 0.025), saturate(1.0 - abs(dx - 0.30) / 0.05) * step(0.72, frac(s3 * 7.0 + house * 0.37)) * saturate(v / L) * 0.6);
// long faint runs of dirt down the whole slope
base *= 1.0 - smoothstep(0.55, 0.95, runs) * 0.28;
// moss: in the joints and on the tails first, thick near the eaves and in the shade of the north side
float north = saturate(-N.y * 1.6);
float wetness = (1.0 - saturate(v / L)) * 0.30 + north * 0.34 + (sh + jo) * 0.16 + (s2 - 0.5) * 0.45 - (kind == 2 ? 0.35 : 0.0) + (kind == 1 ? 0.12 : 0.0);
float moss = smoothstep(0.80, 1.05, clump * 0.60 + wetness + (broad - 0.5) * 0.55);
base = lerp(base, lerp(float3(0.029, 0.040, 0.014), float3(0.083, 0.084, 0.031), fine), moss * 0.85);
float lichen = smoothstep(0.93, 0.985, fine) * smoothstep(0.45, 0.75, cloud) * (kind < 2 ? 1.0 : 0.25);
base = lerp(base, float3(0.33, 0.33, 0.26), lichen * 0.55);
OutRough = lerp(rough, 0.96, max(moss, lichen * 0.6));
// each slate lies a little out of true
float2 t = (float2(a1, a2) - 0.5) * (kind == 0 ? 0.16 : kind == 2 ? 0.05 : 0.07) * (1.0 - far * 0.6);
if (kind == 1) t.x += cos(fu / w * 12.566) * 0.42 * (1.0 - far);
t.y += (sh * 0.5) * (1.0 - far);
if (kind == 0) t += fn * 0.9 * (1.0 - far);
OutN = normalize(float3(t.x, t.y, 1.0));
return base;
"""


FACES = "/Game/TheDrop/Textures/HC/T_HC_SlateFace"            # 8 x 8 photographed slates (blender/td_scan_ground.py, imported by td_ue_scans.py)


def mat_slate(G):
    m = material("M_City_Slate", CITY_MATS)
    ga, gb = tex(m, G, uv(m, 0.41, 0, -1400, -300), y=-300), tex(m, G, uv(m, 1.7, 0, -1400, -50), y=-50)
    gc = tex(m, G, uv(m, 0.085, 0, -1400, 200), y=200)
    c = node(m, SLATE_HLSL, "TD slates",
             {"PL": local_position(m), "Rnd": ex(m, unreal.MaterialExpressionPerInstanceRandom, -900, 850), "N": ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 1150),
              "GA": (ga, "RGBA"), "GB": (gb, "RGBA"), "GC": (gc, "RGBA"), "Dist": ex(m, unreal.MaterialExpressionPixelDepth, -900, 1200),
              "Face": ex(m, unreal.MaterialExpressionTextureObject, -900, 1300, texture=eal.load_asset(FACES + "_BC"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
              "FaceN": ex(m, unreal.MaterialExpressionTextureObject, -900, 1500, texture=eal.load_asset(FACES + "_N"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
              "HalfW": scalar(m, "HalfW", 10.0, y=900), "Depth": scalar(m, "Depth", 9.0, y=950), "HouseW": scalar(m, "HouseW", 5.0, y=1000), "Rise": scalar(m, "Rise", 2.5, y=1050)},
             (("OutRough", OUTT.CMOT_FLOAT1), ("OutN", OUTT.CMOT_FLOAT3)))
    return finish(m, c, pick(m, c, "OutRough"), 0.35, False, normal=(c, "OutN"))


def instance(name, parent, values):
    path = MATS + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in values.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


def dress_buildings(felt, slate):
    """The city's building meshes take their own instance of the felt or the slate; a re-import of a mesh by td_ue_city.py
    puts the plain parents back, so run this script after it."""
    done = []
    for mesh_name, spec in list(FLAT.items()) + list(PITCHED.items()):
        path = CITY_MESHES + "/" + mesh_name
        if not eal.does_asset_exist(path):
            unreal.log_warning("%s no %s" % (TAG, mesh_name))
            continue
        if mesh_name in FLAT:
            mi = instance("MI_RoofFelt_" + mesh_name[8:], felt, {"HalfW": spec[0], "Depth": spec[1], "UnitW": spec[2]})
            slots = ("M_City_RoofFelt", "M_REF_Asphalt")
        else:
            mi = instance("MI_Slate_" + mesh_name[8:], slate, {"HalfW": spec[0], "Depth": spec[1], "HouseW": spec[2], "Rise": spec[4]})
            slots = ("M_City_Slate",)
        mesh = eal.load_asset(path)
        sms = list(mesh.get_editor_property("static_materials"))
        hit = change = False
        for sm in sms:
            if re.sub(r"_\d+$", "", str(sm.get_editor_property("material_slot_name"))) in slots:
                hit = True
                if sm.get_editor_property("material_interface") != mi:
                    sm.set_editor_property("material_interface", mi)
                    change = True
        if change:
            mesh.set_editor_property("static_materials", sms)
            eal.save_loaded_asset(mesh, False)
        done.append("%s%s" % (mesh_name[8:], "" if hit else " (no roof slot!)"))
    log("roofs of: %s" % ", ".join(done))


# ------------------------------------------------------------------ the level
def transform(it):
    if len(it) == 5:
        return unreal.Transform(location=unreal.Vector(it[0], it[1], it[2]), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=it[3]), scale=unreal.Vector(it[4], it[4], it[4]))
    q = unreal.Quat(it[3], it[4], it[5], it[6])
    return unreal.Transform(location=unreal.Vector(it[0], it[1], it[2]), rotation=q.rotator(), scale=unreal.Vector(it[7], it[8], it[9]))


def place(label, placed, meshes):
    """One TDInstancedSet from a *_Placed.json; replaces the actor of the same label. Call with the level loaded."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label(label)
    act.set_folder_path("City")
    batches, total = [], 0
    for name, b in sorted(placed["batches"].items()):
        name = name.split("|")[0]                          # "|near": the same mesh again, solid
        mesh = meshes.get(name)
        for folder in (CITY_MESHES, DST):
            if mesh is None and eal.does_asset_exist(folder + "/" + name):
                mesh = eal.load_asset(folder + "/" + name)
        if mesh is None:
            unreal.log_warning("%s no mesh for %s" % (TAG, name))
            continue
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", mesh), ("collision", bool(b["collision"])), ("cull_distance", float(b["cull"])), ("cast_shadow", bool(b["shadow"])), ("lumen_scene", bool(b["lumen"]))):
            tb.set_editor_property(k, v)
        tb.set_editor_property("transforms", [transform(it) for it in b["items"]])
        batches.append(tb)
        total += len(b["items"])
    act.set_editor_property("batches", batches)
    act.rebuild()
    log("%s: %d batches, %d instances (%d in components)" % (label, len(batches), total, act.num_instances()))
    return act


def materials():
    G = grunge()
    out = {"M_Roof_Prop": mat_prop(G), "M_Yard_Brick": mat_brick(G), "M_City_RoofFelt": mat_felt(G), "M_City_Slate": mat_slate(G)}
    log("materials: %s" % ", ".join(sorted(out)))
    return out


def load_materials():
    out = {}
    for n, d in (("M_Roof_Prop", MATS), ("M_Yard_Brick", MATS), ("M_City_RoofFelt", CITY_MATS), ("M_City_Slate", CITY_MATS)):
        out[n] = eal.load_asset(d + "/" + n)
    return out


def main():
    only = os.environ.get("TD_ROOFS_ONLY", "").lower()
    with open(os.path.join(SRC, "TD_Roofs_Placed.json")) as f:
        placed = json.load(f)
    mats = load_materials() if only == "place" else materials()
    if only == "materials":
        log("done (materials only)")
        return
    names = [n[:-4] for n in sorted(os.listdir(SRC)) if n.startswith("SM_Roof_") and n.endswith(".fbx")]
    meshes = import_meshes(SRC, DST, names, mats, collide=("SM_Roof_MotorRoom",))
    court = instance("MI_RoofFelt_Court", mats["M_City_RoofFelt"], {"HalfW": 9.3, "Depth": 12.6, "UnitW": 0.0})
    skin = meshes.get("SM_Roof_SkinCourt")
    if skin:
        for i, sm in enumerate(skin.get_editor_property("static_materials")):
            if str(sm.get_editor_property("material_slot_name")).startswith("M_City_RoofFelt") and skin.get_material(i) != court:
                skin.set_material(i, court)
                eal.save_loaded_asset(skin, False)
    if only != "place":
        dress_buildings(mats["M_City_RoofFelt"], mats["M_City_Slate"])
    if only == "nolevel":
        log("done (level untouched)")
        return
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    place("TD_Roofs", placed, meshes)
    log("saved %s; done" % les.save_current_level())


if not os.environ.get("TD_ROOFS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
