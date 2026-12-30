"""THE DROP - the things of mission 2.1, "Permit": the map table, five ropes in coils and on pegs, the weather mast, the string of bulbs, the prints on the wall.

  q.ue("unreal/Python/td_ue_permit_props.py", tag="[TD permit props]", who="lead", timeout=900)       imports what is newer than its asset; TD_PERMIT=all does everything again

Models and textures come out of blender/permit/td_permit_props.py and tools/make_permit_prints.py into export/permit, sounds out of tools/make_permit_sounds.py into
export/audio/permit. The materials are instances of the baked master of mission 1.8's props. Another script can say `import td_ue_permit_props as PP; PP.assets()`.
"""
import os
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
TAG = "[TD permit props]"
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "export", "permit")
WAVS = os.path.join(ROOT, "export", "audio", "permit")
DEST = "/Game/TheDrop/Props/Permit"
MATS, TEX, SOUNDS = DEST + "/Materials", DEST + "/Textures", "/Game/TheDrop/Audio/Permit"
MASTER = "/Game/TheDrop/Props/Cordon/Materials/M_Cordon_Baked"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ALL = "all" in os.environ.get("TD_PERMIT", "")

# material: its textures (BC, N, ORM) and how much rain it takes
ROPE = lambda c: ("Rope_%s_BC" % c, "Rope_N", "Rope_ORM", 0.0)      # noqa: E731
LOOKS = {"Table": ("Table_BC", "Table_N", "Table_ORM", 0.0), "Things": ("Things_BC", "Things_N", "Things_ORM", 0.0), "Sheet": ("Sheet_BC", "Flat_N", "Paper_ORM", 0.0), "Mast": ("Mast_BC", "Mast_N", "Mast_ORM", 0.7),
         "Bulbs": ("Bulbs_BC", "Bulbs_N", "Bulbs_ORM", 0.0), "Proof": ("Proof_BC", "Flat_N", "Paper_ORM", 0.0), "Pin": ("Pin_BC", "Flat_N", "Paper_ORM", 0.0),
         "Rope_White": ROPE("White"), "Rope_Red": ROPE("Red"), "Rope_Green": ROPE("Green"), "Rope_Black": ROPE("Black"), "Rope_Orange": ROPE("Orange")}
SOLID = ("SM_Permit_Table",)

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("%s.%s: %s" % (o.get_name() if hasattr(o, "get_name") else o, k, e))


def stale(path, src):
    d = os.path.join(ROOT, "TheDrop", "Content", path[len("/Game/"):]) + ".uasset"
    return ALL or not eal.does_asset_exist(path) or os.path.getmtime(src) > os.path.getmtime(d)


def task(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    props(t, filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        t.set_editor_property("options", options)
    return t


def textures():
    c, g = unreal.TextureCompressionSettings, unreal.TextureGroup
    todo = [(os.path.join(SRC, "T_Permit_%s.png" % n), "T_Permit_" + n) for n in sorted({n for v in LOOKS.values() for n in v[:3]})]
    for f, n in todo:
        if not os.path.exists(f):
            warn("no file " + f)
    todo = [(f, n) for f, n in todo if os.path.exists(f) and stale(TEX + "/" + n, f)]
    if todo:
        tools.import_asset_tasks([task(f, TEX, n) for f, n in todo])
    for f, n in todo:
        t = eal.load_asset(TEX + "/" + n)
        k = n.rsplit("_", 1)[1]
        props(t, srgb=k == "BC", compression_settings={"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[k], lod_group=g.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else g.TEXTUREGROUP_WORLD)
        eal.save_loaded_asset(t, False)      # normal maps are baked with green down already
    log("%d textures" % len(todo))


def materials():
    parent = eal.load_asset(MASTER)
    for name, (bc, n, orm, rain) in LOOKS.items():
        path = MATS + "/MI_Permit_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Permit_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, parent)
        for p, t in (("BC", bc), ("Normal", n), ("ORM", orm)):
            x = TEX + "/T_Permit_" + t
            if eal.does_asset_exist(x):
                mel.set_material_instance_texture_parameter_value(i, p, eal.load_asset(x))
        mel.set_material_instance_scalar_parameter_value(i, "Rain", rain)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    # the kitchen's steam, for a darker room and a bigger spout
    steam, path = eal.load_asset("/Game/TheDrop/Environment/Cut/Materials/M_Cut_Steam"), MATS + "/MI_Permit_Steam"
    if steam is not None:
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Permit_Steam", MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, steam)
        mel.set_material_instance_scalar_parameter_value(i, "Glow", 0.10)
        mel.set_material_instance_scalar_parameter_value(i, "Share", 0.34)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    # the bulbs' glass: its light is the parameter "Glow", which the mission turns up
    path = MATS + "/MI_Permit_BulbGlass"
    if not eal.does_asset_exist(path) or ALL or "bulb" in os.environ.get("TD_PERMIT", ""):
        import td_ue_edge as E
        if eal.does_asset_exist(E.MATS + "/M_Permit_BulbGlass"):
            eal.delete_asset(E.MATS + "/M_Permit_BulbGlass")
        m = E.glow_material("M_Permit_BulbGlass", (255, 206, 146), 24.0)
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Permit_BulbGlass", MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        log("bulb glass from %s: Glow %s" % (m.get_path_name(), mel.get_material_instance_scalar_parameter_value(i, "Glow")))


def fbx():
    ui = unreal.FbxImportUI()
    props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False,
          mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
    props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
          normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui


def meshes():
    names = [f[:-4] for f in sorted(os.listdir(SRC)) if f.startswith("SM_Permit_") and f.endswith(".fbx")]
    todo = [n for n in names if stale(DEST + "/" + n, os.path.join(SRC, n + ".fbx"))]
    if not todo:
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
        for i, k in enumerate(slots):
            if eal.does_asset_exist(MATS + "/" + k):
                s.set_material(i, eal.load_asset(MATS + "/" + k))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        body = s.get_editor_property("body_setup")
        if body:
            props(body, collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if n in SOLID else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=n != "SM_Permit_Bulbs", position_precision=9, normal_precision=12)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))


def sounds():
    todo = [f[:-4] for f in sorted(os.listdir(WAVS)) if f.endswith(".wav") and stale(SOUNDS + "/" + f[:-4], os.path.join(WAVS, f))] if os.path.isdir(WAVS) else []
    if todo:
        tools.import_asset_tasks([task(os.path.join(WAVS, n + ".wav"), SOUNDS, n) for n in todo])
    for n in todo:
        s = eal.load_asset(SOUNDS + "/" + n)
        if s is None:
            warn("FAILED: sound " + n)
            continue
        if n.endswith("_Hum"):
            props(s, looping=True)
        eal.save_loaded_asset(s, False)
    log("%d sounds" % len(todo))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    sounds()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_PERMIT_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa: the editor must still quit
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
