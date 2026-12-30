"""THE DROP - the things of mission 3.7 "The Story Breaks": the core, the telly, three sheets with a sentence each, the news camera, the council's letter, the cup, see unreal/Setup/SPEC_M37_TheStoryBreaks.md.

  q.ue("unreal/Python/td_ue_story37_gear.py", tag="[TD story37 gear]", who="garage", timeout=900)          imports what is newer than its asset
  TD_STORY37G=SM_Story37_Core,Telly does only the meshes and the texture sets named; TD_STORY37G=all does everything again.

Models and textures come out of blender/story37/td_story37_gear.py (Linux side) into export/story37: whatever lies there is brought in. The master is M_Under25G_Gear. SM_Story37_Sheet wears MI_Story37_Sheet1;
MI_Story37_Sheet2 and MI_Story37_Sheet3 are for the other two. M_Story37_Screen is the glass of the telly: the texture parameter Picture (a render target will do), the scalar Brightness (cd/m2 of its white),
Lines, Bulge, Flicker. M_Story37_Drip lets the drops of SM_Story37_AwningDrip fall from the hem, M_Story37_Jar is the thin glass of the jars. M_Story37_Lamp is the glass of the camera's lamp: the scalar Luminance (cd/m2), custom primitive data 0 as well.
Another script can say `import td_ue_story37_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD story37 gear]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "story37")
DEST = "/Game/TheDrop/Props/Story37"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_STORY37G", "").split(",") if s]

MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"                # three textures and nothing else
OWN = {"Screen": MATS + "/M_Story37_Screen", "Lamp": MATS + "/M_Story37_Lamp", "Drip": MATS + "/M_Story37_Drip", "Flame": "/Game/TheDrop/Props/Crypt31/Materials/M_Crypt31_Flame", "Jar": MATS + "/M_Story37_Jar"}    # slots with a material that is no instance
PLAIN = ("Core", "Sheet", "Letter", "Cup", "AwningDrip", "ListJars")            # small, thin, or moved by their material: no Nanite

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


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
def sets():
    return sorted(f[len("T_Story37_"):-len("_BC.png")] for f in os.listdir(SRC) if f.startswith("T_Story37_") and f.endswith("_BC.png"))


def textures():
    todo = []
    for s, k in [(s, k) for s in sets() for k in ("BC", "N", "ORM")]:
        n = "T_Story37_%s_%s" % (s, k)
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
        if "_Core_" in n:
            props(t, never_stream=True)                                       # he holds it before his eyes
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))


# ------------------------------------------------------------------ materials
def instance(name, base, **pictures):
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1], "master")) and eal.load_asset(path).get_editor_property("parent") == base:
        return 0
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, base)
    for p, t in pictures.items():
        mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(t))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return 1


def ex(m, cls, x, y, **kw):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    props(e, **kw)
    return e


def custom(m, x, y, code, kind, **inputs):
    c = ex(m, "Custom", x, y, code=code, output_type=kind)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for n, (node, pin) in inputs.items():
        if not mel.connect_material_expressions(node, pin, c, n):
            warn("no link to " + n)
    return c


SCREEN = """// a tube of fourteen inches seen from the front. Uv: 0 to 1 from corner to corner of what it shows; the picture bulges a little and is drawn a little larger than the glass
float2 c = Uv * 2.0 - 1.0;
float2 b = c * (1.0 + Bulge * float2(c.y * c.y, c.x * c.x)) * 0.985;
float2 uv = b * 0.5 + 0.5;
float edge = smoothstep(1.0, 0.975, abs(b.x)) * smoothstep(1.0, 0.97, abs(b.y));
float3 col = float3(Texture2DSampleLevel(Picture, PictureSampler, uv + float2(0.0011, 0.0), 0).r, Texture2DSampleLevel(Picture, PictureSampler, uv, 0).g, Texture2DSampleLevel(Picture, PictureSampler, uv - float2(0.0013, 0.0), 0).b);
float3 wide = 0.25 * (Texture2DSampleLevel(Picture, PictureSampler, uv + float2(0.006, 0.0), 1).rgb + Texture2DSampleLevel(Picture, PictureSampler, uv - float2(0.006, 0.0), 1).rgb + Texture2DSampleLevel(Picture, PictureSampler, uv + float2(0.0, 0.007), 1).rgb + Texture2DSampleLevel(Picture, PictureSampler, uv - float2(0.0, 0.007), 1).rgb);
col = lerp(col, wide, 0.30);
float per = 288.0, thin = saturate(1.0 - 1.6 * per * fwidth(Uv.y));                      // the lines go away before they can shimmer
col *= 1.0 - Lines * thin * (0.5 + 0.5 * cos(6.2832 * per * uv.y));
float bar = frac(uv.y * 0.8 - Now * 0.31);
col *= 1.0 + Flicker * (0.5 * smoothstep(0.0, 0.12, bar) * smoothstep(0.35, 0.12, bar) + 0.35 * sin(Now * 71.0));
col = col * lerp(1.0, 0.80, saturate(dot(c, c) * 0.5)) + 0.010;
return max(col, 0.0) * edge * Brightness;"""


DRIP = """// a drop hangs at the hem, swells, lets go and is gone. The card's corners all lie where it hangs; it is never thinner than two thirds of a pixel. L is not needed: 2 m take 0.64 seconds
float seed = 1.0 - Big.y, wide = -Big.x, wait = 0.95 + 2.4 * frac(7.7 * seed), t0 = frac(Now / wait + 13.7 * seed) * wait, hold = wait - 0.64;
float swell = saturate(t0 / hold), t = max(t0 - hold, 0.0), v = 981.0 * t;
float3 at = float3(0.0, 0.0, -490.5 * t * t), to = Here + at;
float pixel = 2.0 * length(to) / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float w = max(0.21 * wide * lerp(0.35, 1.0, swell), 0.40 * pixel), len = max(1.3 * w, 0.0085 * v);
float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
return at + normalize(cross(float3(0.0, 0.0, 1.0), to)) * c.x * w + float3(0.0, 0.0, 1.0) * c.y * len;"""

BEAD = """float2 c = float2(Uv.x, 1.0 - Uv.y) * 2.0 - 1.0;
float2 px = floor(Parameters.SvPosition.xy) + 5.588238 * float(View.StateFrameIndexMod8);
return saturate(1.25 - dot(c, c)) - 0.94 * frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))) - 0.03 + 0.3333;"""


def fresh(name, made):
    """An empty material, or nothing if it is there and was made by this version of its recipe."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1])) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return None
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return m


def finish(m, wires):
    for node, pin, prop in wires:
        if not mel.connect_material_property(node, pin, prop):
            warn("%s: cannot wire %s" % (m.get_name(), prop))
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    st = mel.get_statistics(m)
    log("%s: %d pixel instructions" % (m.get_name(), st.num_pixel_shader_instructions))


def shining():
    p, k, f3 = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    m = fresh("M_Story37_Screen", "1")
    if m:
        props(m, used_with_nanite=True)
        pic = ex(m, "TextureObjectParameter", -1300, 0, parameter_name="Picture", texture=eal.load_asset("/Engine/EngineResources/DefaultTexture"), sampler_type=k.SAMPLERTYPE_COLOR)
        num = {n: (ex(m, "ScalarParameter", -1300, 200 + 100 * i, parameter_name=n, default_value=v), "") for i, (n, v) in enumerate((("Brightness", 110.0), ("Lines", 0.16), ("Bulge", 0.030), ("Flicker", 0.035)))}
        c = custom(m, -700, 0, SCREEN, f3, Uv=(ex(m, "TextureCoordinate", -1300, -150), ""), Picture=(pic, ""), Now=(ex(m, "Time", -1300, 700), ""), **num)
        finish(m, [(ex(m, "Constant3Vector", -300, -200, constant=unreal.LinearColor(0.018, 0.021, 0.020, 0.0)), "", p.MP_BASE_COLOR), (ex(m, "Constant", -300, 200, r=0.09), "", p.MP_ROUGHNESS), (c, "", p.MP_EMISSIVE_COLOR)])
    m = fresh("M_Story37_Drip", "1")
    if m:
        f1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
        uv, two, now = ex(m, "TextureCoordinate", -1300, 0), ex(m, "TextureCoordinate", -1300, 150, coordinate_index=1), ex(m, "Time", -1300, 300)
        here = ex(m, "WorldPosition", -1300, 450)
        props(here, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
        props(m, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=True, tangent_space_normal=False, has_pixel_animation=True)
        finish(m, [(ex(m, "Constant3Vector", -300, -200, constant=unreal.LinearColor(0.85, 0.88, 0.90, 0.0)), "", p.MP_BASE_COLOR), (ex(m, "Constant3Vector", -300, -100, constant=unreal.LinearColor(0.55, 0.58, 0.60, 0.0)), "", p.MP_SUBSURFACE_COLOR),
                   (custom(m, -700, 0, BEAD, f1, Uv=(uv, "")), "", p.MP_OPACITY_MASK), (ex(m, "Constant", -300, 200, r=0.4), "", p.MP_ROUGHNESS), (ex(m, "CameraVectorWS", -700, 200), "", p.MP_NORMAL),
                   (custom(m, -700, 400, DRIP, f3, Uv=(uv, ""), Big=(two, ""), Now=(now, ""), Here=(here, "")), "", p.MP_WORLD_POSITION_OFFSET)])
    m = fresh("M_Story37_Jar", "1")
    if m:                                                                       # thin glass: only what shines on it is seen, and a little of its own grey
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        rim = ex(m, "Fresnel", -700, 100, exponent=3.0, base_reflect_fraction=0.10)
        o = custom(m, -500, 100, "return saturate(0.07 + 0.55 * R);", unreal.CustomMaterialOutputType.CMOT_FLOAT1, R=(rim, ""))
        finish(m, [(ex(m, "Constant3Vector", -300, -200, constant=unreal.LinearColor(0.16, 0.18, 0.17, 0.0)), "", p.MP_BASE_COLOR), (ex(m, "Constant", -300, 200, r=0.10), "", p.MP_ROUGHNESS), (o, "", p.MP_OPACITY)])
    m = fresh("M_Story37_Lamp", "1")
    if m:
        props(m, used_with_nanite=True)
        e = ex(m, "ScalarParameter", -900, 0, parameter_name="Luminance", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
        finish(m, [(ex(m, "Constant3Vector", -300, -200, constant=unreal.LinearColor(0.42, 0.41, 0.38, 0.0)), "", p.MP_BASE_COLOR), (ex(m, "Constant", -300, 200, r=0.30), "", p.MP_ROUGHNESS),
                   (custom(m, -500, 0, "return max(E, 0.0) * float3(1.0, 0.93, 0.82);", f3, E=(e, "")), "", p.MP_EMISSIVE_COLOR)])


def materials():
    n, base = 0, eal.load_asset(MASTER)
    for s in sets():
        tex = TEX + "/T_Story37_" + s
        if eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_Story37_" + s, base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
    log("%d material instances" % n)
    shining()


# ------------------------------------------------------------------ meshes
def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    names = sorted((f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Story37_") and f.endswith(".fbx") and "_Person_" not in f))      # the people have an import of their own
    todo = [n for n in names if wanted(n) and stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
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
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            path = OWN.get(k, MATS + "/MI_Story37_" + k)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=n[len("SM_Story37_"):] not in PLAIN, position_precision=10, normal_precision=14)
        s.set_editor_property("nanite_settings", ns)
        if n.endswith("AwningDrip"):                                            # its drops fall to the ground
            props(s, positive_bounds_extension=unreal.Vector(10.0, 10.0, 10.0), negative_bounds_extension=unreal.Vector(10.0, 10.0, 215.0))
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_STORY37G_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
