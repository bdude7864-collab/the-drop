"""THE DROP - the gear of mission 2.5 (Bad Air), part B of unreal/Setup/SPEC_M25_BadAir.md: the blower, its blades and its duct, the candle stubs, the survey bolts, the line of paint on the rock, the bag
and the box in the niche.

  q.ue("unreal/Python/td_ue_under25_gear.py", tag="[TD under25 gear]", who="garage", timeout=900)          imports what is newer than its asset
  TD_UNDER25G=SM_Under25_Fan,Fan does only the meshes and the texture sets named; TD_UNDER25G=all does everything again; TD_UNDER25G=master writes the materials again.

Models and textures come out of blender/under25/td_under25_gear.py (Linux side) into export/under25. +y is the side one looks at and the way the air blows. The rock and the timber in the same folder are
td_ue_under25_drift.py's: everything of this script but the meshes is called ..._Under25G_..., and MI_Under25_GasLine. Another script can say `import td_ue_under25_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD under25 gear]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "under25")
DEST = "/Game/TheDrop/Props/Under25"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_UNDER25G", "").split(",") if s]

SETS = ("Fan", "Duct", "Stub", "Bolts", "Left")
MESHES = {"SM_Under25_" + n: k for n, k in [("Fan", "boxes"), ("FanBlades", "none"), ("DuctFull", "none"), ("DuctFlat", "none"), ("DuctGoing", "none"), ("DuctNeck", "none"), ("DuctNeckFlat", "none"), ("DuctEnd", "none"),
          ("DuctEndFlat", "none"), ("Stub", "none"), ("Bolt_112", "none"), ("Bolt_113", "none"), ("Bolt_114", "none"), ("Bag", "boxes"), ("Box", "boxes"), ("BoxLid", "none")]}
FINE = ("Stub", "Bolt", "Box")                                                  # seen from close by: their points are kept to a hundredth of a millimetre
SOCKETS = {"SM_Under25_Fan": {"Axle": ((0.0, 0.0, 26.0), (0.0, 1.0, 0.0)), "Collar": ((0.0, 15.5, 26.0), (0.0, 1.0, 0.0))}, "SM_Under25_Stub": {"Wick": ((0.0, 6.0, 7.0), (0.0, 1.0, 0.0))}}
# what stops a body, cm: the lowest and the highest corner of each box
BOXES = {"SM_Under25_Fan": [((-23, -21, 0), (23, 21, 48))], "SM_Under25_Bag": [((-15, -14, 0), (15, 14, 50))],
         "SM_Under25_Box": [((-17.5, -13.5, 0), (17.5, 13.5, 3)), ((-17.5, -13.5, 0), (-15.5, 13.5, 12)), ((15.5, -13.5, 0), (17.5, 13.5, 12)), ((-17.5, -13.5, 0), (17.5, -11.5, 12)), ((-17.5, 11.5, 0), (17.5, 13.5, 12))]}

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
    for s, k in [(s, k) for s in SETS + ("GasLine",) for k in ("BC", "N", "ORM")]:
        n = "T_Under25G_%s_%s" % (s, k)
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


def master():
    """Everything stands in three textures. The duct is bent by spline meshes, so the material has to be told of them."""
    path, made = MATS + "/M_Under25G_Gear", "1"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    m = fresh("M_Under25G_Gear")
    f1 = C.CMOT_FLOAT1
    first = {k: eal.load_asset(TEX + "/T_Under25G_%s_%s" % (next(s for s in SETS if eal.does_asset_exist(TEX + "/T_Under25G_%s_BC" % s)), k)) for k in ("BC", "N", "ORM")}
    bc = ex(m, "TextureSampleParameter2D", -900, 0, parameter_name="BC", texture=first["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, "TextureSampleParameter2D", -900, 300, parameter_name="ORM", texture=first["ORM"], sampler_type=S.SAMPLERTYPE_MASKS)
    n = ex(m, "TextureSampleParameter2D", -900, 600, parameter_name="Normal", texture=first["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    props(m, used_with_nanite=True, used_with_instanced_static_meshes=True, used_with_spline_meshes=True)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    # a hollow does not shine: the painted occlusion takes the reflection away as well
    return finish(m, [(bc, "RGB", P.MP_BASE_COLOR), (orm, "G", P.MP_ROUGHNESS), (custom(m, -400, 420, "return 0.5 * saturate(O.r * 1.6 - 0.1);", f1, O=(orm, "RGB")), "", P.MP_SPECULAR),
                      (orm, "B", P.MP_METALLIC), (orm, "R", P.MP_AMBIENT_OCCLUSION), (n, "RGB", P.MP_NORMAL)])


def ink_master():
    """Paint on rock, thrown onto it by a decal. A decal's U runs up its Z and its V along its Y; whoever stands before it reads along Y, from the top down."""
    path, made = MATS + "/M_Under25G_Ink", "2"
    if eal.does_asset_exist(path) and not ("master" in ONLY or "all" in ONLY) and str(eal.get_metadata_tag(eal.load_asset(path), "TDMadeOf")) == made:
        return eal.load_asset(path)
    if eal.does_asset_exist(path):
        m = fresh("M_Under25G_Ink")
    else:
        m = tools.create_asset("M_Under25G_Ink", MATS, unreal.Material, unreal.MaterialFactoryNew())
        props(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)                 # under Substrate it must be translucent before it becomes a decal
        props(m, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL)
    t = ex(m, "TextureSampleParameter2D", -600, 0, parameter_name="BC", texture=eal.load_asset(TEX + "/T_Under25G_GasLine_BC"), sampler_type=S.SAMPLERTYPE_COLOR)
    at = custom(m, -900, 0, "return float2(T.y, 1.0 - T.x);", C.CMOT_FLOAT2, T=(ex(m, "TextureCoordinate", -1100, 0), ""))
    link(at, "", t, "UVs")
    eal.set_metadata_tag(m, "TDMadeOf", made)
    return finish(m, [(t, "RGB", P.MP_BASE_COLOR), (t, "A", P.MP_OPACITY), (ex(m, "ScalarParameter", -400, 300, parameter_name="Rough", default_value=0.55), "", P.MP_ROUGHNESS)])


def materials():
    n, base = 0, master()
    for s in SETS:
        path, tex = MATS + "/MI_Under25G_" + s, TEX + "/T_Under25G_" + s
        if not eal.does_asset_exist(tex + "_BC") or (eal.does_asset_exist(path) and not (ONLY and wanted(s, "master")) and eal.load_asset(path).get_editor_property("parent") == base):
            continue
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Under25G_" + s, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        for k, p in (("BC", "BC"), ("ORM", "ORM"), ("N", "Normal")):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset("%s_%s" % (tex, k)))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    path = MATS + "/MI_Under25_GasLine"
    if eal.does_asset_exist(TEX + "/T_Under25G_GasLine_BC"):
        base = ink_master()
        if not eal.does_asset_exist(path):
            i = tools.create_asset("MI_Under25_GasLine", MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(i, base)
            mel.update_material_instance(i)
            eal.save_loaded_asset(i, False)
            n += 1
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
            if eal.does_asset_exist(MATS + "/MI_Under25G_" + k):
                s.set_material(i, eal.load_asset(MATS + "/MI_Under25G_" + k))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if MESHES[n] == "boxes" else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=True, position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def whole():
    """The duct is bent along the drift. Where the renderer takes a mesh's fallback for that, the fallback must have all its rings."""
    for n in MESHES:
        s = eal.load_asset(DEST + "/" + n) if "Duct" in n and eal.does_asset_exist(DEST + "/" + n) else None
        if s is None:
            continue
        ns, full = s.get_editor_property("nanite_settings"), unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
        if ns.get_editor_property("fallback_target") != full or ns.get_editor_property("fallback_percent_triangles") < 0.99:
            props(ns, fallback_target=full, fallback_percent_triangles=1.0)
            s.set_editor_property("nanite_settings", ns)
            eal.save_loaded_asset(s, False)
            log("%s: its fallback has %d triangles now" % (n, s.get_num_triangles(0)))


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
    whole()
    sockets()
    walls()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_UNDER25G_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
