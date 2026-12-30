"""THE DROP - Low Bank Row, the old street under Dalton Street (missions 2.3 and 2.4): boards and the bearers under them, two house fronts, signs with their skins of mud, a gas lamp.

  q.ue("unreal/Python/td_ue_under23_street.py", tag="[TD under23]", who="garage", timeout=900)              imports what is newer than its asset
  TD_UNDER23=SM_Under23_Plank_A,Wood does only the meshes and the texture sets named; TD_UNDER23=all does everything again; TD_UNDER23=master writes the materials again.

Models and textures come out of blender/under23 (Linux side) into export/under23. x along the boardwalk, +y towards the mud street, z = 0 the top of the boards. Another script can say
`import td_ue_under23_street as U; U.assets()`.
"""
import os
import sys
import time
import traceback

import unreal

TAG = "[TD under23]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "under23")
DEST = "/Game/TheDrop/Props/Under23"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_UNDER23", "").split(",") if s]

# texture set: how much of the weather it takes: none, it is wet already
SETS = {"Wood": 0.0, "Brick": 0.0, "Webb": 0.0, "House": 0.0, "Signs": 0.0, "Lamp": 0.0}
# mesh: its collision. boxes: those of BOXES; none: one walks through it (what carries a foot on the boards is Mission/TDBoards)
MESHES = {"SM_Under23_" + n: k for n, k in [("Plank_" + c, "none") for c in "ABCDEF"] + [("PlankHole", "none"), ("Bearer", "none"), ("Front_Webb", "boxes"), ("Front_House", "boxes")]
          + [("Sign_" + a + b, "none") for a in ("Shop", "Row", "Notice") for b in ("", "_Mud")] + [("Lamp", "none")]}
FINE = ("Plank", "Sign", "Lamp")                                              # seen from close by: their points are kept to a hundredth of a millimetre
SOCKETS = {}
# what stops a body, cm: the lowest and the highest corner of each box. The boxes in the files do not survive the importer, so they stand here
BOXES = {"SM_Under23_Front_Webb": [((-270, -35, 0), (-48, 6, 323)), ((48, -35, 0), (270, 6, 323)), ((-48, -38, 0), (48, -31, 248)), ((-48, -35, 248), (48, 1, 323)), ((-270, -35, 323), (270, 2, 640))],
         "SM_Under23_Front_House": [((-225, -35, 0), (-173, 3, 323)), ((-173, -35, 0), (-77, -10, 323)), ((-77, -35, 0), (225, 3, 323)), ((-225, -35, 323), (225, 2, 640))]}

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S, C = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def disk(path):
    return os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"


def wanted(*names):
    return not ONLY or "all" in ONLY or any(n in ONLY for n in names)


def stale(path, src):
    return "all" in ONLY or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(disk(path))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


# ------------------------------------------------------------------ textures
def textures():
    todo = []
    for s, k in [(s, k) for s in SETS for k in ("BC", "N", "ORM")]:
        n = "T_Under23_%s_%s" % (s, k)
        f = os.path.join(SRC, n + ".png")
        if os.path.exists(f) and wanted(s) and stale(TEX + "/" + n, f):
            todo.append((f, n, k))
    if todo:
        tools.import_asset_tasks([task(f, TEX, n) for f, n, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for f, n, k in todo:
        t = eal.load_asset(TEX + "/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        if k == "N":
            props(t, flip_green_channel=True)                                 # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))


# ------------------------------------------------------------------ materials
def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def link(a, pin, b, to):
    if not mel.connect_material_expressions(a, pin, b, to):
        warn("no link to " + to)


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        link(node, pin, c, n)
    return c


def finish(m, wires):
    for node, pin, prop in wires:
        if not mel.connect_material_property(node, pin, prop):
            warn("%s: cannot wire %s" % (m.get_name(), prop))
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions, %d samplers" % (m.get_name(), st.num_pixel_shader_instructions, st.num_samplers))
    return m


def fresh(name):
    path = MATS + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    return m


def master(front=False):
    """Everything stands in three textures; rain darkens what soaks it up and makes it shine. The two house fronts have a material of their own that holds their flood lines down."""
    name = "M_Under23_Front" if front else "M_Under23_Baked"
    path = MATS + "/" + name
    if name in MADE:
        return MADE[name]
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY):
        return eal.load_asset(path)
    m = MADE[name] = fresh(name)
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    first = {k: eal.load_asset(TEX + "/T_Under23_%s_%s" % (next(s for s in SETS if eal.does_asset_exist(TEX + "/T_Under23_%s_BC" % s)), k)) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    wet = ex(m, "CollectionParameter", -900, 900, collection=eal.load_asset(WEATHER), parameter_name="Wetness")
    rain = ex(m, "ScalarParameter", -900, 1000, parameter_name="Rain", default_value=0.0)
    w = ex(m, "Multiply", -700, 950)
    link(wet, "", w, "A")
    link(rain, "", w, "B")
    # old sawn wood is dry fibre and no varnish: Dull takes that much of the painted shine away
    dull = ex(m, "ScalarParameter", -900, 1100, parameter_name="Dull", default_value=0.0)
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
    paint, relief = (bc, "RGB"), (n, "RGB")
    if front:
        at = ex(m, "TransformPosition", -900, 1300, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(ex(m, "WorldPosition", -1100, 1300), "", at, "")
        paint = (custom(m, -650, 0, LINES, f3, Col=(bc, "RGB"), L=(at, "")), "")
        relief = (custom(m, -400, 700, "return normalize(lerp(N, float3(0, 0, 1), 0.45));", f3, N=(n, "RGB")), "")        # blistered paint, not hammered tin
    return finish(m, [
        (custom(m, -400, 0, "return Col * lerp(1.0, lerp(0.62, 0.95, O.b), saturate(W));", f3, Col=paint, O=(orm, "RGB"), W=(w, "")), "", P.MP_BASE_COLOR),
        (custom(m, -400, 200, "float r = lerp(O.g, 1.0, D); return lerp(r, max(r * 0.45, 0.12), saturate(W) * 0.8);", f1, O=(orm, "RGB"), W=(w, ""), D=(dull, "")), "", P.MP_ROUGHNESS),
        # a hollow does not shine: the painted occlusion takes the reflection away as well
        (custom(m, -400, 420, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR),
        (orm, "B", P.MP_METALLIC), (orm, "R", P.MP_AMBIENT_OCCLUSION), relief + (P.MP_NORMAL,)])


DULL = {"Wood": 0.45, "Webb": 0.45, "House": 0.45}        # old paint that lay in mud for a lifetime is chalk and no enamel
MADE = {}
LINES = """// four flood lines are painted on the fronts, side by side like chalk. Water leaves one clear edge and only here and there an older one: the others are held down to the tone of the mud round them
float3 p = L * 10.0;
float t = p.x * 6.28318 / 2940.0;
float hz = p.z - (785.0 + 62.0 * sin(t + 1.1) + 24.0 * sin(3.0 * t + 0.4) + 11.0 * sin(8.0 * t + 2.0) + 6.0 * sin(19.0 * t));
float2 q = float2((p.x + p.y) / 460.0, p.z / 110.0 + 7.3); float n = 0, a = 0.5;
for (int o = 0; o < 3; o++) { float2 i = floor(q), f = frac(q); f = f * f * (3 - 2 * f);
  float4 h = frac(sin(float4(dot(i, float2(127.1, 311.7)), dot(i + float2(1, 0), float2(127.1, 311.7)), dot(i + float2(0, 1), float2(127.1, 311.7)), dot(i + 1, float2(127.1, 311.7)))) * 43758.545);
  n += a * (lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y) * 2 - 1); q = q * 2.07 + 3.1; a *= 0.5; }
float4 held = smoothstep(28, 17, abs(hz - float4(6, -64, -122, 54))) * saturate(float4(0.45, 0.80, 0.85, 0.90) + float4(-1.2, -1.4, 1.4, -1.0) * n);
float4 k = lerp(1.0, saturate(float4(0.088, 0.080, 0.073, 0.050) / max(dot(Col, float3(0.30, 0.59, 0.11)), 1e-4)), held);
return Col * min(min(k.x, k.y), min(k.z, k.w));"""
MUD = """// the mud on a brick wall: the same line that blender/under23/td_under23_fronts.py paints on doors and stone, worked out from the place on the front
float3 p = L * 10.0;
float t = p.x * 6.28318 / 2940.0;
float tide = 785.0 + 62.0 * sin(t + 1.1) + 24.0 * sin(3.0 * t + 0.4) + 11.0 * sin(8.0 * t + 2.0) + 6.0 * sin(19.0 * t);
float3 n = 0; float2 q[3]; q[0] = (p.xz + p.y) / 95.0; q[1] = (p.xz + p.y) / 13.0; q[2] = float2((p.x + p.y) / 460.0, p.z / 110.0 + 7.3);
for (int k = 0; k < 3; k++) { float a = 0.5; for (int o = 0; o < 3; o++) { float2 i = floor(q[k]), f = frac(q[k]); f = f * f * (3 - 2 * f);
  float4 h = frac(sin(float4(dot(i, float2(127.1, 311.7)), dot(i + float2(1, 0), float2(127.1, 311.7)), dot(i + float2(0, 1), float2(127.1, 311.7)), dot(i + 1, float2(127.1, 311.7)))) * 43758.545);
  n[k] += a * (lerp(lerp(h.x, h.y, f.x), lerp(h.z, h.w, f.x), f.y) * 2 - 1); q[k] = q[k] * 2.07 + 3.1; a *= 0.5; } }
float hz = p.z - tide + 10.0 * n.x;
float coat = smoothstep(14, -14, hz) * saturate(0.84 + 0.45 * n.x + 0.35 * smoothstep(-60, -600, hz));
float3 mud = float3(0.060, 0.047, 0.033) * (1 + 0.35 * n.x + 0.30 * n.y);
mud = lerp(mud, float3(0.122, 0.101, 0.074) * (1 + 0.3 * n.x), 0.6 * smoothstep(-330, -30, hz + 60 * n.x));
float3 c = lerp(Col * float3(0.62, 0.68, 0.74), float3(0.054, 0.042, 0.030), (hz > 0) * smoothstep(1500, 0, hz + 260 * n.x) * saturate(0.36 + 0.55 * n.x) * 0.58);
c = lerp(c, mud, coat);
float4 g = float4(hz - 6, hz + 64, hz + 122, hz - 54) / float4(5, 5, 6, 4);
float4 e = exp(-g * g) * float4(0.95, 0.45, 0.35, 0.35) * saturate(float4(0.80, 0.45, 0.35, 0.30) + float4(0.7, 1.5, -1.5, 1.3) * n.z);        // each line comes and goes by itself
c = lerp(c, float3(0.211, 0.175, 0.128), max(max(e.x, e.y), max(e.z, e.w)));
return float4(c, max(coat, e.x));"""


def brick():
    """The tile of the house walls, with the mud laid on by height."""
    path, made = MATS + "/M_Under23_Brick", "3"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_Under23_Brick")
    f1, f3, f4 = C.CMOT_FLOAT1, C.CMOT_FLOAT3, C.CMOT_FLOAT4
    first = {k: eal.load_asset(TEX + "/T_Under23_Brick_" + k) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    at = ex(m, "TransformPosition", -900, 900, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(ex(m, "WorldPosition", -1100, 900), "", at, "")
    ex(m, "ScalarParameter", -900, 1100, parameter_name="Rain", default_value=0.0)
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    mud = custom(m, -600, 0, MUD, f4, Col=(bc, "RGB"), L=(at, ""))
    return finish(m, [
        (custom(m, -300, 0, "return M.rgb;", f3, M=(mud, "")), "", P.MP_BASE_COLOR),
        (custom(m, -300, 200, "return lerp(lerp(O.g, 1.0, 0.35), 0.46, M.a);", f1, O=(orm, "RGB"), M=(mud, "")), "", P.MP_ROUGHNESS),        # damp, not glazed
        (custom(m, -300, 400, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR),
        (custom(m, -300, 600, "return normalize(lerp(N, float3(0, 0, 1), 0.72 * M.a));", f3, N=(n, "RGB"), M=(mud, "")), "", P.MP_NORMAL), (orm, "R", P.MP_AMBIENT_OCCLUSION)])


def glass():
    """Panes that lay in mud: dark, wet, and as thick with it as the texture says (alpha)."""
    path, made = MATS + "/M_Under23_Glass", "4"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    t = next((TEX + "/T_Under23_%s_BC" % k for k in ("Webb", "House", "Lamp") if eal.does_asset_exist(TEX + "/T_Under23_%s_BC" % k)), None)
    if t is None:
        return None
    m = fresh("M_Under23_Glass")
    props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=eal.load_asset(t), sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=eal.load_asset(t[:-2] + "ORM"), sampler_type=S.SAMPLERTYPE_MASKS)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    # no shine at all: down there nothing covers the level's sky light, and a pane that reflects would glow white with it. Clean glass is nearly black, the streaks on it are dull grey-brown
    return finish(m, [(custom(m, -400, 0, "float l = dot(Col, float3(0.30, 0.50, 0.20)); float3 c = lerp(Col, l * float3(1.10, 1.0, 0.86), 0.35); return lerp(float3(0.010, 0.010, 0.009), c * min(1.0, 0.050 / max(l, 1e-4)), smoothstep(0.30, 0.60, A));", f3, Col=(bc, "RGB"), A=(bc, "A")), "", P.MP_BASE_COLOR),
                      (custom(m, -400, 600, "return max(A, 0.35);", f1, A=(bc, "A")), "", P.MP_OPACITY), (custom(m, -400, 200, "return lerp(max(O.g, 0.16), 0.95, smoothstep(0.30, 0.60, A));", f1, O=(orm, "RGB"), A=(bc, "A")), "", P.MP_ROUGHNESS),
                      (custom(m, -400, 400, "return 0.0;", f1), "", P.MP_SPECULAR)])


def materials():
    n = 0
    for s, rain in SETS.items():
        if not eal.does_asset_exist(TEX + "/T_Under23_%s_BC" % s):
            continue
        path = MATS + "/MI_Under23_" + s
        base = brick() if s == "Brick" else master(s in ("Webb", "House"))
        if eal.does_asset_exist(path) and not (ONLY and wanted(s, "master")) and eal.load_asset(path).get_editor_property("parent") == base:
            continue
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under23_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        for k, p in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(TEX + "/T_Under23_%s_%s" % (s, k)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", rain)
        if s != "Brick":
            mel.set_material_instance_scalar_parameter_value(i, "Dull", DULL.get(s, 0.0))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    if glass() is not None:
        for s in SETS:
            path = MATS + "/MI_Under23_%s_Glass" % s
            if s in ("Webb", "House", "Lamp") and eal.does_asset_exist(TEX + "/T_Under23_%s_BC" % s) and not eal.does_asset_exist(path):
                i = tools.create_asset("MI_Under23_%s_Glass" % s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(i, glass())
                for k in ("BC", "ORM"):
                    mel.set_material_instance_texture_parameter_value(i, k, eal.load_asset(TEX + "/T_Under23_%s_%s" % (s, k)))
                mel.update_material_instance(i)
                eal.save_loaded_asset(i, False)
    log("%d material instances" % n)


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui


def meshes():
    todo = [n for n in MESHES if os.path.exists(os.path.join(SRC, n + ".fbx")) and wanted(n) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if not todo:
        log("0 meshes")
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    tools.import_asset_tasks([task(os.path.join(SRC, n + ".fbx"), DEST, n, fbx()) for n in todo])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    for n in todo:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("static_materials")]
        clear = False
        for i, k in enumerate(slots):
            k = k.split(".")[0]
            mi = MATS + "/MI_Under23_" + (slots[0].split(".")[0] + "_Glass" if k == "Glass" else k)
            if eal.does_asset_exist(mi):
                s.set_material(i, eal.load_asset(mi))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
            clear |= k == "Glass"
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if MESHES[n] == "boxes" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not clear, position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def sockets():
    for n, points in SOCKETS.items():
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        changed = False
        for name, (at, out) in points.items():
            at, turn = unreal.Vector(*at), unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*out), unreal.Vector(0.0, 0.0, 1.0))
            k = s.find_socket(name)
            if k is not None and k.get_editor_property("relative_location").is_near_equal(at, 0.001) and k.get_editor_property("relative_rotation").is_near_equal(turn, 0.01):
                continue
            if k is None:
                k = unreal.new_object(unreal.StaticMeshSocket, s)
                k.set_editor_property("socket_name", name)
                s.add_socket(k)
            props(k, relative_location=at, relative_rotation=turn)
            changed = True
            log("%s: socket %s at %s, X looks to %s" % (n, name, at, out))
        if changed:
            eal.save_loaded_asset(s, False)


def walls():
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n, boxes in BOXES.items():
        s = eal.load_asset(DEST + "/" + n) if eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        body = s.get_editor_property("body_setup")
        agg = body.get_editor_property("agg_geom")
        if len(agg.get_editor_property("box_elems")) != len(boxes):
            ed.remove_collisions(s)
            body = s.get_editor_property("body_setup")
            agg = body.get_editor_property("agg_geom")
            out = []
            for lo, hi in boxes:
                e = unreal.KBoxElem()
                props(e, center=unreal.Vector(*[0.5 * (a + b) for a, b in zip(lo, hi)]), x=float(hi[0] - lo[0]), y=float(hi[1] - lo[1]), z=float(hi[2] - lo[2]))
                out.append(e)
            props(agg, box_elems=out)
            props(body, agg_geom=agg, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            eal.save_loaded_asset(s, False)
        log("%s: %d boxes to walk into" % (n, ed.get_simple_collision_count(s)))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    sockets()
    walls()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_UNDER23_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
