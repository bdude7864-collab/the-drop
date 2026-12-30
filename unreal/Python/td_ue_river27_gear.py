"""THE DROP - the small things of mission 2.7 (The River), part B of unreal/Setup/SPEC_M27_TheRiver.md, and the flat grid of its water.

  q.ue("unreal/Python/td_ue_river27_gear.py", tag="[TD river27 gear]", who="garage", timeout=900)          imports what is newer than its asset
  TD_RIVER27G=SM_River27_Staff,Staff does only the meshes and the texture sets named; TD_RIVER27G=all does everything again; TD_RIVER27G=master writes the tag's materials again.

Models and textures come out of blender/river27/td_river27_gear.py (Linux side) into export/river27. The master is M_Under25G_Gear; what is made here is called ..._River27G_.... The tag has two materials:
MI_River27G_Tag stamps the number of custom primitive data 0 into the metal, M_River27G_Dot shines with custom primitive data 1 (cd/m2) and never gets smaller than one and a half pixels.
Another script can say `import td_ue_river27_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD river27 gear]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "river27")
DEST = "/Game/TheDrop/Props/River27"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_RIVER27G", "").split(",") if s]

MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"                # three textures and nothing else
SETS = ("Tag", "Bolt", "Staff", "Twigs", "Camp", "Wash", "Sheet", "Rope")
MESHES = {"SM_River27_" + n: k for n, k in [("Water", "none"), ("Tag", "none"), ("Bolt", "none"), ("Staff", "none"), ("Twigs", "none"), ("GroundSheet", "none"), ("Stove", "none"), ("WashingLine", "none"), ("Lantern", "none"),
          ("Loop", "none"), ("Pulley", "none")]}
FINE = ("Tag", "Bolt", "Stove", "Lantern", "Pulley", "Loop", "Wash", "Sheet", "Twigs")                 # seen from close by: their points are kept to a hundredth of a millimetre
FLAT = ("Water", "Tag", "GroundSheet")                                          # no Nanite: the first waves, the dot of the second grows, light goes through the third
WIDER = {"SM_River27_Tag": 12.0}                                                # cm: the dot may grow beyond the disc, and must not be thought hidden then
SOCKETS = {}
BOXES = {}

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
    for s, k in [(s, k) for s in SETS for k in ("BC", "N", "ORM")] + [("Digits", "")]:
        n = "T_River27G_" + s + ("_" + k if k else "")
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
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS, "": c.TC_VECTOR_DISPLACEMENTMAP}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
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


STAMP = """// the number of custom primitive data 0, struck into the front of the disc, digit by digit. L: place in the tag's own space, cm; its front looks along x, a reader's right hand is at -y
float3 p = L * 10.0;
float n = clamp(round(Number), 0.0, 99.0), two = n > 9.5 ? 1.0 : 0.0;
float2 q = float2(-p.y, p.z - 1.9), slope = 0;
float deep = 0;
for (int i = 0; i < 2; i++)
{
  if (i == 0 && two < 0.5) { continue; }
  float d = i == 0 ? floor(n / 10.0) : fmod(n, 10.0);
  float3 h = frac(sin(float3(12.99, 78.23, 37.72) * (n + 1.0) + 5.17 * i) * 43758.5453) - 0.5;              // no two blows fall alike
  float2 r = q - float2(two * (i == 0 ? -2.45 : 2.45), 0) - h.xy * float2(0.5, 0.7);
  float a = h.z * 0.16, c = cos(a), s = sin(a);
  r = float2(c * r.x + s * r.y, -s * r.x + c * r.y);
  float2 uv = r / 8.0 + 0.5;
  if (all(uv > 0.02) && all(uv < 0.98))
  {
    float2 g = float2(fmod(d, 4.0), floor(d / 4.0));
    float3 t = Texture2DSampleGrad(Tex, TexSampler, (g + float2(uv.x, 1.0 - uv.y)) * 0.25, ddx(q) / 32.0 * float2(1, -1), ddy(q) / 32.0 * float2(1, -1)).rgb;
    float2 k = (t.rg - 0.5) / 0.35;
    slope += float2(c * k.x - s * k.y, s * k.x + c * k.y) * (0.8 + 0.4 * h.y);
    deep = max(deep, t.b);
  }
}
float front = step(0.6, p.x) * step(length(q + float2(0, 1.9)), 11.6);
slope *= front; deep *= front;
Dark = deep;
return normalize(N + AY * -slope.x + AZ * slope.y);"""

GROW = """// a dot that is never smaller than one and a half pixels: near by it lies in its disc, further off it turns to the eye and grows. Returns how far a point of it moves, cm of the world
float3 to = -Mid;                                                                                                                       // Mid is taken from the camera
float far = length(to);
float pixel = 2.0 * far / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float want = 0.75 * pixel, own = 0.45;
float3 o = L - float3(0.162, 0.0, -0.62);
float2 k = float2(-o.y, o.z) / own;
float3 there = Mid + (View.ViewRight * k.x + View.ViewUp * k.y) * max(want, own) + to / max(far, 1.0) * min(0.3 + 2.5 * want, 0.2 * far);
return (there - Here) * saturate((want / own - 0.85) / 0.35);"""


def tag_master():
    """Three textures and a number struck in."""
    path, made = MATS + "/M_River27G_Tag", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_River27G_Tag")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    props(m, tangent_space_normal=False)
    bc = ex(m, "TextureSampleParameter2D", -1200, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_River27G_Tag_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -1200, 300, parameter_name="ORM", texture=eal.load_asset(TEX + "/T_River27G_Tag_ORM"), sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -1200, 600, parameter_name="Normal", texture=eal.load_asset(TEX + "/T_River27G_Tag_N"), sampler_type=S.SAMPLERTYPE_NORMAL)
    src, way = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
    world = ex(m, "Transform", -900, 600, transform_source_type=src.TRANSFORMSOURCE_TANGENT, transform_type=way.TRANSFORM_WORLD)
    link(n, "RGB", world, "")
    axis = []
    for i, v in enumerate(((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))):
        t = ex(m, "Transform", -900, 760 + 120 * i, transform_source_type=src.TRANSFORMSOURCE_LOCAL, transform_type=way.TRANSFORM_WORLD)
        link(ex(m, "Constant3Vector", -1150, 760 + 120 * i, constant=unreal.LinearColor(v[0], v[1], v[2], 0.0)), "", t, "")
        axis.append(t)
    number = ex(m, "ScalarParameter", -1200, 1050, parameter_name="Number", default_value=23.0, use_custom_primitive_data=True, primitive_data_index=0)
    tex = ex(m, "TextureObject", -1200, 1150, texture=eal.load_asset(TEX + "/T_River27G_Digits"), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR)
    where = ex(m, "LocalPosition", -1200, 1300)
    c = custom(m, -500, 700, STAMP, f3, L=(where, ""), Number=(number, ""), Tex=(tex, ""), N=(world, ""), AY=(axis[0], ""), AZ=(axis[1], ""))
    more = unreal.CustomOutput()
    props(more, output_name="Dark", output_type=f1)
    props(c, additional_outputs=[more])
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(custom(m, -200, 0, "return Col * lerp(1.0, 0.16, Dark);", f3, Col=(bc, "RGB"), Dark=(c, "Dark")), "", P.MP_BASE_COLOR),
                      (custom(m, -200, 200, "return lerp(O.g, 0.85, 0.7 * Dark);", f1, O=(orm, "RGB"), Dark=(c, "Dark")), "", P.MP_ROUGHNESS), (orm, "B", P.MP_METALLIC),
                      (custom(m, -200, 400, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR), (orm, "R", P.MP_AMBIENT_OCCLUSION), (c, "", P.MP_NORMAL)])


def dot_master():
    """White road-sign sheeting: what the mission says it throws back, custom primitive data 1, in cd/m2."""
    path, made = MATS + "/M_River27G_Dot", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_River27G_Dot")
    f1, f3 = C.CMOT_FLOAT1, C.CMOT_FLOAT3
    light = ex(m, "ScalarParameter", -900, 0, parameter_name="Luminance", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=1)
    where = ex(m, "LocalPosition", -900, 200)
    cells = custom(m, -600, 200, "float2 q = L.yz * 10.0 / 1.5; float2 r = float2(1.0, 1.7320508), h = r * 0.5; float2 a = fmod(q + 40.0 * r, r) - h, b = fmod(q + 40.0 * r - h, r) - h;"
                   " float2 g = dot(a, a) < dot(b, b) ? a : b; g = abs(g); return lerp(0.30, 0.62, smoothstep(0.50, 0.42, max(g.x, dot(g, float2(0.5, 0.8660254)))));", f1, L=(where, ""))
    side = unreal.MaterialPositionTransformSource
    eye = next(getattr(side, n) for n in dir(side) if "TRANSLATED" in n and "FIRST" not in n)                                          # the world, measured from the camera
    mid = ex(m, "TransformPosition", -900, 500, transform_source_type=side.TRANSFORMPOSSOURCE_LOCAL, transform_type=eye)
    link(ex(m, "Constant3Vector", -1150, 500, constant=unreal.LinearColor(0.162, 0.0, -0.62, 0.0)), "", mid, "")
    here = ex(m, "TransformPosition", -900, 640, transform_source_type=side.TRANSFORMPOSSOURCE_LOCAL, transform_type=eye)
    link(where, "", here, "")
    grow = custom(m, -500, 500, GROW, f3, L=(where, ""), Mid=(mid, ""), Here=(here, ""))
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(cells, "", P.MP_BASE_COLOR), (ex(m, "Constant", -300, 100, r=0.55), "", P.MP_ROUGHNESS), (custom(m, -300, 0, "return max(E, 0.0).xxx;", f3, E=(light, "")), "", P.MP_EMISSIVE_COLOR),
                      (grow, "", P.MP_WORLD_POSITION_OFFSET)])


def glow_master():
    """The window of the lantern: matt plastic that shines with custom primitive data 1, cd/m2."""
    path, made = MATS + "/M_River27G_Glow", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_River27G_Glow")
    light = ex(m, "ScalarParameter", -900, 0, parameter_name="Luminance", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=1)
    props(m, used_with_nanite=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(ex(m, "Constant3Vector", -400, -200, constant=unreal.LinearColor(0.42, 0.40, 0.35, 0.0)), "", P.MP_BASE_COLOR), (ex(m, "Constant", -300, 100, r=0.5), "", P.MP_ROUGHNESS),
                      (custom(m, -300, 0, "return max(E, 0.0) * float3(1.0, 0.80, 0.55);", C.CMOT_FLOAT3, E=(light, "")), "", P.MP_EMISSIVE_COLOR)])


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


def materials():
    n, base, foil = 0, eal.load_asset(MASTER), eal.load_asset("/Game/TheDrop/Props/Under26/Materials/M_Under26G_Foil")
    for s in SETS:
        tex = TEX + "/T_River27G_" + s
        if eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_River27G_" + s, tag_master() if s == "Tag" else foil if s == "Sheet" and foil is not None else base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
    if eal.does_asset_exist(TEX + "/T_River27G_Digits"):
        dot_master()
    glow_master()
    log("%d material instances" % n)


OWN = {"Dot": MATS + "/M_River27G_Dot", "Glow": MATS + "/M_River27G_Glow"}      # slots with a material that is no instance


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
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            if k == "Water":                                                    # the level gives it its material
                continue
            if eal.does_asset_exist(OWN.get(k, MATS + "/MI_River27G_" + k)):
                s.set_material(i, eal.load_asset(OWN.get(k, MATS + "/MI_River27G_" + k)))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if MESHES[n] == "boxes" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not any(k in n for k in FLAT), position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        if n in WIDER:
            props(s, positive_bounds_extension=unreal.Vector(*[WIDER[n]] * 3), negative_bounds_extension=unreal.Vector(*[WIDER[n]] * 3))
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


if __name__ == "__main__" or os.environ.get("TD_RIVER27G_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
