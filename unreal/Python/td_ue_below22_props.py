"""THE DROP - the things of mission 2.2, "The Street Below": the levelling staff, the old optical level on its tripod, the tarpaulin with its mats, the two sleeping bags, the pressure ridge across
the footway, and four small things that somebody left behind (glasses, a door key, a child's school bag, a hearing aid in its case).

  q.ue("unreal/Python/td_ue_below22_props.py", tag="[TD below22]", who="garage", timeout=900)              imports what is newer than its asset
  TD_BELOW22=SM_Below22_Staff,Staff does only the meshes and the texture sets named; TD_BELOW22=all does everything again; TD_BELOW22=master writes the materials again.

Models and textures come out of blender/below22 (Linux side) into export/below22. Another script can say `import td_ue_below22_props as B; B.assets()`.
The ridge (SM_Below22_Crack) belongs to one place, ground(12.25, 3.35) turned by 78 in td_ue_streetbelow.py: its kerb and joints are the street's own. Nothing is cut out of the street: the ridge
carries a skin over the gap, and M_Below22_Deep follows the look through it into 60 cm of crack.
Every mesh has its pivot on the floor and looks along +X. Socket `Dot` of the staff: the middle of its face, 1.55 m up. Socket `Lens` of the level: the front lens, 1.42 m up. Both X look out.
"""
import os
import sys
import time
import traceback

import unreal

TAG = "[TD below22]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "below22")
DEST = "/Game/TheDrop/Props/Below22"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_BELOW22", "").split(",") if s]

# texture set: how much of the rain it takes (the street below is dry but for its low end, where nothing of this stands)
SETS = {"Staff": 0.5, "Level": 0.4, "Camp": 0.5, "Crack": 0.6, "Left": 0.3}
# mesh: its collision. shape: the mesh itself; none: one walks through it (the staff and the level get theirs from the mission, which moves them about)
MESHES = {"SM_Below22_Staff": "none", "SM_Below22_Level": "none", "SM_Below22_Tarp": "shape", "SM_Below22_Bags": "shape", "SM_Below22_Crack": "shape", "SM_Below22_Glasses": "none", "SM_Below22_Key": "none",
          "SM_Below22_Satchel": "none", "SM_Below22_HearingAid": "none"}
FINE = ("Staff", "Level", "Crack", "Glasses", "Key", "Satchel", "HearingAid")          # seen from close by: their points are kept to a hundredth of a millimetre
SOCKETS = {"SM_Below22_Staff": {"Dot": ((1.24, 0.0, 155.0), (1.0, 0.0, 0.0))}, "SM_Below22_Level": {"Lens": ((10.9, 0.0, 142.0), (1.0, 0.0, 0.0))}}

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
    for s, k in [(s, k) for s in SETS for k in ("BC", "N", "ORM")] + [("Deep", k) for k in ("BC", "N", "S")]:
        n = "T_Below22_%s_%s" % (s, k)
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
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS, "S": c.TC_GRAYSCALE}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        if "_Deep_" in n:
            props(t, never_stream=True)                                       # sampled by a look, not by coordinates: the streamer could not know how fine it has to be
        elif k == "N":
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


def master():
    """Everything stands in three textures; rain darkens what soaks it up and makes it shine."""
    path = MATS + "/M_Below22_Baked"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY):
        return eal.load_asset(path)
    m = fresh("M_Below22_Baked")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    first = {k: eal.load_asset(TEX + "/T_Below22_%s_%s" % (next(s for s in SETS if eal.does_asset_exist(TEX + "/T_Below22_%s_BC" % s)), k)) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    wet = ex(m, "CollectionParameter", -900, 900, collection=eal.load_asset(WEATHER), parameter_name="Wetness")
    rain = ex(m, "ScalarParameter", -900, 1000, parameter_name="Rain", default_value=0.0)
    w = ex(m, "Multiply", -700, 950)
    link(wet, "", w, "A")
    link(rain, "", w, "B")
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True)
    return finish(m, [
        (custom(m, -400, 0, "return Col * lerp(1.0, lerp(0.62, 0.95, O.b), saturate(W));", f3, Col=(bc, "RGB"), O=(orm, "RGB"), W=(w, "")), "", P.MP_BASE_COLOR),
        (custom(m, -400, 200, "return lerp(O.g, max(O.g * 0.45, 0.12), saturate(W) * 0.8);", f1, O=(orm, "RGB"), W=(w, "")), "", P.MP_ROUGHNESS),
        # a hollow does not shine: the painted occlusion takes the reflection away as well
        (custom(m, -400, 420, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR),
        (orm, "B", P.MP_METALLIC), (orm, "R", P.MP_AMBIENT_OCCLUSION), (n, "RGB", P.MP_NORMAL)])


def lens():
    """The two lenses of the glasses: clear, with a film of limestone dust that the lamp finds."""
    path = MATS + "/M_Below22_Lens"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY):
        return eal.load_asset(path)
    m = fresh("M_Below22_Lens")
    f1 = C.CMOT_FLOAT1
    props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=False, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    at = ex(m, "WorldPosition", -900, 0)
    dust = custom(m, -600, 0, """float3 q = P * 2.3; float s = 0, a = 0.5;
for (int k = 0; k < 4; k++) { float3 i = floor(q), f = frac(q); f = f * f * (3 - 2 * f);
  float v[8]; for (int c = 0; c < 8; c++) v[c] = frac(sin(dot(i + float3(c & 1, (c >> 1) & 1, (c >> 2) & 1), float3(12.99, 78.23, 37.72))) * 43758.55);
  s += a * lerp(lerp(lerp(v[0], v[1], f.x), lerp(v[2], v[3], f.x), f.y), lerp(lerp(v[4], v[5], f.x), lerp(v[6], v[7], f.x), f.y), f.z); q *= 2.1; a *= 0.5; }
return saturate((s - 0.38) * 2.2);""", f1, P=(at, ""))
    col = ex(m, "Constant3Vector", -600, 300, constant=unreal.LinearColor(0.42, 0.40, 0.36, 1.0))
    return finish(m, [(col, "", P.MP_BASE_COLOR), (custom(m, -300, 100, "return 0.05 + 0.20 * D;", f1, D=(dust, "")), "", P.MP_OPACITY),
                      (custom(m, -300, 200, "return 0.06 + 0.30 * D;", f1, D=(dust, "")), "", P.MP_ROUGHNESS)])


MARCH = """// from the skin along the look until the solid stands higher than the look is. Centimetres, the mesh's own frame
float3 v = normalize(V);
float len = min(66.0 / max(-v.z, 1e-3), 48.0 / max(length(v.xy), 1e-3));
const int N = 44;
float st = len / N, a = 0, b = len;
#define SOLID(q) (-64.0 + 66.0 * Texture2DSampleLevel(Shape, ShapeSampler, float2((q.x + 130.0) / 260.0, (q.y + 32.5) / 65.0), 0).r)
[loop] for (int i = 1; i <= N; i++) { float3 q = P + v * (st * i); if (q.z <= SOLID(q)) { a = st * (i - 1); b = st * i; break; } }
for (int k = 0; k < 6; k++) { float c = 0.5 * (a + b); float3 q = P + v * c; if (q.z <= SOLID(q)) b = c; else a = c; }
return float4(P + v * b, b);"""
WALL = """float2 uv = float2((H.x + 130.0) / 260.0, (H.y + 32.5) / 65.0);
float g = Texture2DSampleLevel(Shape, ShapeSampler, uv + float2(0, 0.034), 0).r - Texture2DSampleLevel(Shape, ShapeSampler, uv - float2(0, 0.034), 0).r;
float2 w = float2(uv.x, clamp((1.2 - H.z) / 65.2, 0.004, 0.996) * 0.5 + (g > 0 ? 0.0 : 0.5));     // which of the two walls: the solid rises towards it
float mip = max(0.0, log2((D + H.w) * 0.011));
"""


def deep():
    """The gap of the ridge: 60 cm of crack behind a skin, its walls dark and damp, black at the bottom."""
    path = MATS + "/M_Below22_Deep"
    if not eal.does_asset_exist(TEX + "/T_Below22_Deep_S") or (eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY or "Deep" in ONLY)):
        return None
    m = fresh("M_Below22_Deep")
    f1, f3, f4 = C.CMOT_FLOAT1, C.CMOT_FLOAT3, C.CMOT_FLOAT4
    props(m, tangent_space_normal=False, used_with_nanite=True)
    tex = {k: ex(m, "TextureObject", -1300, 200 * i, texture=eal.load_asset(TEX + "/T_Below22_Deep_" + k), sampler_type=s)
           for i, (k, s) in enumerate((("S", S.SAMPLERTYPE_LINEAR_GRAYSCALE), ("BC", S.SAMPLERTYPE_COLOR), ("N", S.SAMPLERTYPE_NORMAL)))}
    src, dst = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    at = ex(m, "TransformPosition", -1300, 700, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(ex(m, "WorldPosition", -1500, 700), "", at, "")
    back = ex(m, "Transform", -1300, 850, transform_source_type=src.TRANSFORMSOURCE_WORLD, transform_type=dst.TRANSFORM_LOCAL)
    link(ex(m, "CameraVectorWS", -1500, 850), "", back, "")
    look = custom(m, -1100, 850, "return -V;", f3, V=(back, ""))
    far = ex(m, "PixelDepth", -1300, 1000)
    hit = custom(m, -900, 600, MARCH, f4, P=(at, ""), V=(look, ""), Shape=(tex["S"], ""))
    fade = custom(m, -600, 900, "float d = max(P.z - H.z, 0.0); return exp(-pow(d / 17.0, 1.2)) * saturate((58.0 - d) / 20.0);", f1, P=(at, ""), H=(hit, ""))
    ins = dict(H=(hit, ""), D=(far, ""), Shape=(tex["S"], ""))
    col = custom(m, -600, 0, WALL + "return Walls.SampleLevel(WallsSampler, w, mip).rgb * Fade;", f3, Walls=(tex["BC"], ""), Fade=(fade, ""), **ins)
    rough = custom(m, -600, 200, WALL + "return Walls.SampleLevel(WallsSampler, w, mip).a;", f1, Walls=(tex["BC"], ""), **ins)
    nor = custom(m, -600, 400, WALL + """float2 e = float2(0.7 / 260.0, 0.7 / 65.0);
float gx = Texture2DSampleLevel(Shape, ShapeSampler, uv + float2(e.x, 0), 0).r - Texture2DSampleLevel(Shape, ShapeSampler, uv - float2(e.x, 0), 0).r;
float gy = Texture2DSampleLevel(Shape, ShapeSampler, uv + float2(0, e.y), 0).r - Texture2DSampleLevel(Shape, ShapeSampler, uv - float2(0, e.y), 0).r;
float2 t = Bump.SampleLevel(BumpSampler, w, mip).rg * 2 - 1;
return normalize(normalize(float3(-gx * 47.0, -gy * 47.0, 1.0)) + float3(t.x, 0, -t.y) * 0.9);""", f3, Bump=(tex["N"], ""), **ins)
    out = ex(m, "Transform", -300, 400, transform_source_type=src.TRANSFORMSOURCE_LOCAL, transform_type=dst.TRANSFORM_WORLD)
    link(nor, "", out, "")
    return finish(m, [(col, "", P.MP_BASE_COLOR), (rough, "", P.MP_ROUGHNESS), (out, "", P.MP_NORMAL), (custom(m, -300, 900, "return 0.35 * F;", f1, F=(fade, "")), "", P.MP_SPECULAR)])


def materials():
    n = 0
    for s, rain in SETS.items():
        if not eal.does_asset_exist(TEX + "/T_Below22_%s_BC" % s):
            continue
        path = MATS + "/MI_Below22_" + s
        if eal.does_asset_exist(path) and not (ONLY and wanted(s, "master")):
            continue
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Below22_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, master())
        for k, p in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(TEX + "/T_Below22_%s_%s" % (s, k)))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", rain)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    lens()
    deep()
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
            mi = MATS + ("/M_Below22_" if k in ("Lens", "Deep") else "/MI_Below22_") + k
            if eal.does_asset_exist(mi):
                s.set_material(i, eal.load_asset(mi))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
            clear |= k == "Lens"
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if MESHES[n] == "shape" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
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


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    sockets()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_BELOW22_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
