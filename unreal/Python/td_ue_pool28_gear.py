"""THE DROP - the small things of mission 2.8 (Lena's Notes), see unreal/Setup/SPEC_M28_LenasNotes.md, and the piece of deck they stand on (SM_Pool28_Slab).

  q.ue("unreal/Python/td_ue_pool28_gear.py", tag="[TD pool28 gear]", who="garage", timeout=900)          imports what is newer than its asset
  TD_POOL28G=SM_Pool28_Label,Label does only the meshes and the texture sets named; TD_POOL28G=all does everything again.

Models and textures come out of blender/pool28/td_pool28_gear.py and td_pool28_slab.py (Linux side) into export/pool28. A mesh with a _Walk shape collides with that. The master is M_Under25G_Gear; what is made here is called ..._Pool28G_....
Another script can say `import td_ue_pool28_gear as P; P.assets()`.
"""
import os
import time
import traceback

import unreal

TAG = "[TD pool28 gear]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "pool28")
DEST = "/Game/TheDrop/Props/Pool28"
MATS, TEX = DEST + "/Materials", DEST + "/Textures"
CVAR = "Interchange.FeatureFlags.Import.FBX"
ONLY = [s for s in os.environ.get("TD_POOL28G", "").split(",") if s]

MASTER = "/Game/TheDrop/Props/Under25/Materials/M_Under25G_Gear"                # three textures and nothing else
SETS = ("Bag", "Shut", "Note1", "Note2", "Note3", "Label", "Case", "Ropes", "Haul", "Small", "SlabTop", "SlabWall")
MESHES = ["SM_Pool28_" + n for n in ("Slab_Walk", "Slab", "DryBag", "Notebook_Shut", "Notebook_1", "Notebook_2", "Notebook_3", "Label", "SampleBox", "SampleBox_Open", "RopeHeap", "HaulBag", "CutEnd", "Slings", "Krab", "Sock")]      # the shape one walks on comes before what it belongs to
FINE = ("Notebook", "Label", "DryBag", "SampleBox", "CutEnd", "Slings", "HaulBag", "Krab", "Sock")                     # seen from close by: their points are kept to a hundredth of a millimetre
PAGES = ("Note1", "Note2", "Note3")                                             # read from 35 cm: always as sharp as they are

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
def textures():
    todo = []
    for s, k in [(s, k) for s in SETS for k in ("BC", "N", "ORM")]:
        n = "T_Pool28G_%s_%s" % (s, k)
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
        if k == "BC" and any(p in n for p in PAGES):
            props(t, never_stream=True)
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


def materials():
    n, base = 0, eal.load_asset(MASTER)
    for s in SETS:
        tex = TEX + "/T_Pool28G_" + s
        if eal.does_asset_exist(tex + "_BC"):
            n += instance("MI_Pool28G_" + s, base, BC=tex + "_BC", ORM=tex + "_ORM", Normal=tex + "_N")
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
            if n.endswith("_Walk"):
                continue
            if eal.does_asset_exist(MATS + "/MI_Pool28G_" + k):
                s.set_material(i, eal.load_asset(MATS + "/MI_Pool28G_" + k))
            else:
                warn("%s: nothing for its slot %s" % (n, k))
        shape, solid = n.endswith("_Walk"), None
        if not shape and eal.does_asset_exist("%s/%s_Walk" % (DEST, n)):
            solid = eal.load_asset("%s/%s_Walk" % (DEST, n))
            props(s, complex_collision_mesh=solid)
        body, flags = s.get_editor_property("body_setup"), unreal.CollisionTraceFlag
        if body:
            props(body, collision_trace_flag=flags.CTF_USE_COMPLEX_AS_SIMPLE if shape or solid else flags.CTF_USE_DEFAULT)
        ns = s.get_editor_property("nanite_settings")
        fine = any(k in n for k in FINE)
        props(ns, enabled=not shape, position_precision=10 if fine else 6, normal_precision=14 if fine else 10)
        s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (n, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z) + (", walks on its own shape" if solid else ""))


def assets():
    t0 = time.time()
    textures()
    materials()
    meshes()
    log("assets done in %.0f s" % (time.time() - t0))


if __name__ == "__main__" or os.environ.get("TD_POOL28G_RUN") == "1":
    try:
        assets()
    except Exception:  # noqa
        warn(traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
