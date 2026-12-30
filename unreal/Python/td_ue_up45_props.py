"""THE DROP - the things of mission 4.5 "The Way Back Up" that come from blender/up45: the arm over the hole, its hook, the sawn rope, the pram, the board, the sling, the post for the lantern.

  q.ue("unreal/Python/td_ue_up45_props.py", tag="[TD up45 props]", who="garage", timeout=900)          imports what is newer than its asset
  TD_UP45=Boom,Arm does only the meshes and the texture sets named; TD_UP45=all does everything of this list again.

Only what is named in MINE is touched: M_Up45_* and MI_Up45_* in the same folder belong to the scripts of the level, the loops of rope to their own script. The materials made here are called MI_Up45T_*,
instances of M_Under25G_Gear with three textures; M_Up45T_Lamp is the same with a light of its own (scalar Glow, 0 is off).
"""
import os
import time
import traceback

import unreal

TAG = "[TD up45 props]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FOLDER, DEST = "up45", "/Game/TheDrop/Props/Up45"
MINE = {"Boom": ("Arm", "Rear", "Body"), "Hook": ("Hook",), "RopeEnd": ("RopeEnd",), "Pram": ("Pram",), "Sign": ("Sign",), "Sling": ("Sling",),
        "Lantern_Post": ("Lantern_Post",)}      # a mesh and its sheets of textures
MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_UP45", "").split(",") if s]

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def src(name):
    return os.path.join(ROOT, "export", FOLDER, name)


def kind(what, name):
    """T_Up45_, SM_Up45_ and so on."""
    return "%s_%s_%s" % (what, FOLDER.capitalize(), name)


def stale(path, f, *names):
    if not os.path.exists(f) or (ONLY and "all" not in ONLY and not any(n in ONLY for n in names)):
        return False
    return "all" in ONLY or not eal.does_asset_exist(path) or os.path.getmtime(f) > os.path.getmtime(os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset")


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def task(f, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=f, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def textures():
    todo = []
    for mesh, sheets in MINE.items():
        for s in sheets:
            for k in ("BC", "N", "ORM"):
                n = kind("T", s) + "_" + k
                if stale(DEST + "/Textures/" + n, src(n + ".png"), mesh, s):
                    todo.append((n, k))
    if todo:
        tools.import_asset_tasks([task(src(n + ".png"), DEST + "/Textures", n) for n, _ in todo])
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    for n, k in todo:
        t = eal.load_asset(DEST + "/Textures/" + n)
        if t is None:
            warn("FAILED: texture " + n)
            continue
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        if k == "N":
            props(t, flip_green_channel=True)                                 # painted with green up, Unreal wants it down
        eal.save_loaded_asset(t, False)
    log("%d textures" % len(todo))


def lamp():
    """The gear's material with a light of its own: what is painted there, times Glow."""
    path = DEST + "/Materials/M_%sT_Lamp" % FOLDER.capitalize()
    made = "2"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        if str(eal.get_metadata_tag(m, "TDMadeOf")) == made:
            return
    else:
        m = tools.create_asset(path.split("/")[-1], DEST + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    eal.set_metadata_tag(m, "TDMadeOf", made)
    props(m, used_with_nanite=True)
    st, p = unreal.MaterialSamplerType, unreal.MaterialProperty
    pic = {}
    for i, (n, s, k) in enumerate((("BC", st.SAMPLERTYPE_COLOR, "BC"), ("ORM", st.SAMPLERTYPE_MASKS, "ORM"), ("Normal", st.SAMPLERTYPE_NORMAL, "N"))):
        e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 260 * i)
        props(e, parameter_name=n, texture=eal.load_asset(DEST + "/Textures/" + kind("T", "Arm") + "_" + k), sampler_type=s)
        pic[n] = e
    glow = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 820)
    props(glow, parameter_name="Glow", default_value=0.0)
    x = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 700)
    mel.connect_material_expressions(pic["BC"], "RGB", x, "A")
    mel.connect_material_expressions(glow, "", x, "B")
    for node, pin, prop in ((pic["BC"], "RGB", p.MP_BASE_COLOR), (pic["ORM"], "R", p.MP_AMBIENT_OCCLUSION), (pic["ORM"], "G", p.MP_ROUGHNESS), (pic["ORM"], "B", p.MP_METALLIC), (pic["Normal"], "RGB", p.MP_NORMAL),
                            (x, "", p.MP_EMISSIVE_COLOR)):
        if not mel.connect_material_property(node, pin, prop):
            warn("lamp: cannot wire %s" % prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("%s: %d pixel instructions" % (m.get_name(), mel.get_statistics(m).num_pixel_shader_instructions))


def materials():
    n, base = 0, eal.load_asset(MASTER)
    for s in [s for sheets in MINE.values() for s in sheets]:
        name, t = "MI_%sT_%s" % (FOLDER.capitalize(), s), DEST + "/Textures/" + kind("T", s)
        path = DEST + "/Materials/" + name
        if not eal.does_asset_exist(t + "_BC") or eal.does_asset_exist(path):
            continue
        i = tools.create_asset(name, DEST + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        for p, k in (("BC", "BC"), ("ORM", "ORM"), ("Normal", "N")):
            mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(t + "_" + k))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        n += 1
    log("%d new material instances" % n)
    if "Boom" in MINE and eal.does_asset_exist(DEST + "/Textures/" + kind("T", "Arm") + "_BC"):
        lamp()


def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          one_convex_hull_per_ucx=True, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return ui


def meshes():
    todo = [n for n in MINE if stale(DEST + "/" + kind("SM", n), src(kind("SM", n) + ".fbx"), n)]
    if not todo:
        log("0 meshes")
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    tools.import_asset_tasks([task(src(kind("SM", n) + ".fbx"), DEST, kind("SM", n), fbx()) for n in todo])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in todo:
        s = eal.load_asset(DEST + "/" + kind("SM", n))
        if s is None:
            warn("FAILED: mesh " + n)
            continue
        slots = [str(k.get_editor_property("imported_material_slot_name")).split(".")[0] for k in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            path = DEST + "/Materials/%s_%sT_%s" % ("M" if k == "Lamp" else "MI", FOLDER.capitalize(), k)
            if eal.does_asset_exist(path):
                s.set_material(i, eal.load_asset(path))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=True, position_precision=10, normal_precision=14)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, %d hulls to bump into, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), sme.get_convex_collision_count(s) + sme.get_simple_collision_count(s),
                                                                                                          b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
