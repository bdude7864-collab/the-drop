"""THE DROP - the pump and the small things of mission 2.6 (Flood Pulse), part B of unreal/Setup/SPEC_M26_FloodPulse.md.

  q.ue("unreal/Python/td_ue_under26_gear.py", tag="[TD under26 gear]", who="garage", timeout=900)          imports what is newer than its asset
  TD_UNDER26G=SM_Under26_Pump,Pump does only the meshes and the texture sets named; TD_UNDER26G=all does everything again.

Models and textures come out of blender/under26/td_under26_gear.py (Linux side) into export/under26. The master is M_Under26_Baked of td_ue_under26_rock.py, with the water line MF_Under26_Water in it; what
is made here is called ..._Under26G_..., and MI_Under26_Scratch and MI_Under26_Chalk. Another script can say `import td_ue_under26_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD under26 gear]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "under26")
DEST = "/Game/TheDrop/Props/Under26"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_UNDER26G", "").split(",") if s]

MASTER = MATS + "/M_Under26_Baked"                                               # carrick's: three textures and the water over them
SETS = ("Ladder", "Bags", "Pump", "Pipes", "Gauge", "Tin", "Tuft", "Foil", "Pack")
OLD = "/Game/TheDrop/Props/Under23/Textures/T_Under23_Brick"                    # the pump stands on the old street's brick
DECALS = {"Scratch": 0.86, "Chalk": 0.95}                                       # and how rough they are
MESHES = {"SM_Under26_" + n: k for n, k in [("Water", "none"), ("Ladder", "boxes"), ("BagCamp", "boxes"), ("BagRope", "boxes"), ("Pump", "boxes"), ("RisingMain", "none"), ("SteamPipe", "none"), ("GaugeBoard", "none"),
          ("FoilBag", "none"), ("FoilPack", "none"), ("Tuft", "none"), ("Tin", "none")]}
FINE = ("Bag", "Foil", "Tuft", "Tin", "Ladder", "Gauge")                         # seen from close by: their points are kept to a hundredth of a millimetre
FLAT = ("Water", "FoilBag")                                                     # no Nanite: the one waves, light goes through the other
SOCKETS = {}
# what stops a body, cm: the lowest and the highest corner of each box
BOXES = {"SM_Under26_Ladder": [((-21, -4, 10), (21, 3, 490))], "SM_Under26_BagCamp": [((-14, -14, 0), (14, 14, 62))], "SM_Under26_BagRope": [((-14, -14, 0), (14, 14, 62))],
         "SM_Under26_Pump": [((-166, -61, 0), (166, 61, 47)), ((-158, -53, 47), (-70, 53, 126)), ((-70, -45, 47), (33, 45, 125)), ((33, -53, 47), (152, 53, 118)), ((74, -30, 117), (140, 33, 148)), ((82, -25, 148), (132, 25, 230)),
                             ((152, -14, 52), (215, 14, 80)), ((205, -62, 50), (262, -6, 80)), ((252, -104, 20), (326, -55, 75))]}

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
    for s, k in [(s, k) for s in SETS + tuple(DECALS) for k in ("BC", "N", "ORM")]:
        n = "T_Under26G_%s_%s" % (s, k)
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


def ink_master():
    """Something drawn or cut into limewash, thrown onto it by a decal. A decal's U runs up its Z and its V along its Y; whoever stands before it reads along Y, from the top down."""
    path, made = MATS + "/M_Under26G_Ink", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    if eal.does_asset_exist(path):
        m = fresh("M_Under26G_Ink")
    else:
        m = tools.create_asset("M_Under26G_Ink", MATS, unreal.Material, unreal.MaterialFactoryNew())
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)                 # under Substrate it must be translucent before it becomes a decal
        props(m, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL)
    first = "Chalk"
    t = ex(m, "TextureSampleParameter2D", -600, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_Under26G_%s_BC" % first), sampler_type=S.SAMPLERTYPE_COLOR)
    at = custom(m, -900, 0, "return float2(T.y, 1.0 - T.x);", C.CMOT_FLOAT2, T=(ex(m, "TextureCoordinate", -1100, 0), ""))
    link(at, "", t, "UVs")
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(t, "RGB", P.MP_BASE_COLOR), (t, "A", P.MP_OPACITY), (ex(m, "ScalarParameter", -400, 300, parameter_name="Rough", default_value=0.9), "", P.MP_ROUGHNESS)])


def cut_master():
    """The same for what is cut in: it has a relief of its own."""
    path, made = MATS + "/M_Under26G_Cut", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    if eal.does_asset_exist(path):
        m = fresh("M_Under26G_Cut")
    else:
        m = tools.create_asset("M_Under26G_Cut", MATS, unreal.Material, unreal.MaterialFactoryNew())
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
        props(m, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL)
    at = custom(m, -900, 0, "return float2(T.y, 1.0 - T.x);", C.CMOT_FLOAT2, T=(ex(m, "TextureCoordinate", -1100, 0), ""))
    t = ex(m, "TextureSampleParameter2D", -600, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_Under26G_Scratch_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    n = ex(m, "TextureSampleParameter2D", -600, 400, parameter_name="Normal", texture=eal.load_asset(TEX + "/T_Under26G_Scratch_N"), sampler_type=S.SAMPLERTYPE_NORMAL)
    link(at, "", t, "UVs")
    link(at, "", n, "UVs")
    eal.set_metadata_tag(m, "TDMadeOf", made)
    # the picture lies on its side in a decal's own axes, so its slopes are turned with it
    turned = custom(m, -300, 400, "return float3(-N.y, N.x, N.z);", C.CMOT_FLOAT3, N=(n, "RGB"))
    return finish(m, [(t, "RGB", P.MP_BASE_COLOR), (t, "A", P.MP_OPACITY), (turned, "", P.MP_NORMAL), (ex(m, "ScalarParameter", -400, 300, parameter_name="Rough", default_value=0.9), "", P.MP_ROUGHNESS)])


def foil_master():
    """Thin orange plastic: it shines a little in its creases, and a light behind it comes through."""
    path, made = MATS + "/M_Under26G_Foil", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_Under26G_Foil")
    props(m, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_Under26G_Foil_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=eal.load_asset(TEX + "/T_Under26G_Foil_ORM"), sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=eal.load_asset(TEX + "/T_Under26G_Foil_N"), sampler_type=S.SAMPLERTYPE_NORMAL)
    through = ex(m, "ScalarParameter", -900, 900, parameter_name="Through", default_value=0.55)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    glow = custom(m, -500, 200, "return Col * float3(1.0, 0.72, 0.45) * K;", C.CMOT_FLOAT3, Col=(bc, "RGB"), K=(through, ""))
    return finish(m, [(bc, "RGB", P.MP_BASE_COLOR), (orm, "G", P.MP_ROUGHNESS), (orm, "R", P.MP_AMBIENT_OCCLUSION), (n, "RGB", P.MP_NORMAL), (glow, "", P.MP_SUBSURFACE_COLOR)])


def instance(name, base, **pictures):
    path = MATS + "/" + name
    if eal.does_asset_exist(path) and not (ONLY and wanted(name.split("_")[-1], "master")) and eal.load_asset(path).get_editor_property("parent") == base:
        return 0
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, base)
    for p, t in pictures.items():
        mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(t))
    if name.split("_")[-1] in DECALS:
        mel.set_material_instance_scalar_parameter_value(i, "Rough", DECALS[name.split("_")[-1]])
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return 1


def materials():
    n, base = 0, eal.load_asset(MASTER) if eal.does_asset_exist(MASTER) else None
    if base is None:                                                            # until the water line is there
        warn("M_Under26_Baked is missing: M_Under25G_Gear stands in, run this again when it is there")
        base = eal.load_asset("/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear")
    for s in SETS:
        tex = TEX + "/T_Under26G_" + s
        if eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_Under26G_" + s, foil_master() if s == "Foil" else base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
    if eal.does_asset_exist(OLD + "_BC"):
        n += instance("MI_Under26G_Brick", base, BC=OLD + "_BC", ORM=OLD + "_ORM", Normal=OLD + "_N")
    for s in DECALS:
        if eal.does_asset_exist(TEX + "/T_Under26G_%s_BC" % s):
            if s == "Scratch":
                n += instance("MI_Under26_Scratch", cut_master(), BC=TEX + "/T_Under26G_Scratch_BC", Normal=TEX + "/T_Under26G_Scratch_N")
            else:
                n += instance("MI_Under26_" + s, ink_master(), BC=TEX + "/T_Under26G_%s_BC" % s)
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
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            if k == "Water":                                                    # the level gives it its material
                continue
            if eal.does_asset_exist(MATS + "/MI_Under26G_" + k):
                s.set_material(i, eal.load_asset(MATS + "/MI_Under26G_" + k))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if MESHES[n] == "boxes" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not any(k in n for k in FLAT), position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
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


if __name__ == "__main__" or os.environ.get("TD_UNDER26G_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
