"""THE DROP - brings the rock and the falling water of mission 2.8's pool into the project: export/pool28 (blender/pool28/td_pool28_rock.py) -> /Game/TheDrop/Props/Pool28.

  q.ue("unreal/Python/td_ue_pool28_rock.py", tag="[TD pool28 rock]", who="lead", level=False, timeout=900)

The rock wears mission 2.7's MI_River27_Rock; Fall and Boil get their water from the level script (td_ue_pool.py). A seen piece carries its _Walk shape as complex collision.
"""
import os
import traceback

import unreal

TAG = "[TD pool28 rock]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST, ROCK = os.path.join(ROOT, "export", "pool28"), "/Game/TheDrop/Props/Pool28", "/Game/TheDrop/Props/River27/Materials/MI_River27_Rock"
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def props(o, **kw):
    for k, v in kw.items():
        o.set_editor_property(k, v)


def bring(names):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(w, CVAR + " 0")
    for n in names:
        ui, t = unreal.FbxImportUI(), unreal.AssetImportTask()
        props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
              vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        props(t, filename=os.path.join(SRC, n + ".fbx"), destination_path=DEST, destination_name=n, automated=True, replace_existing=True, save=False, options=ui)
        tools.import_asset_tasks([t])
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (CVAR, prev))


def finish(n, solid, water):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    if not water:
        for i in range(len(s.get_editor_property("static_materials"))):
            s.set_material(i, eal.load_asset(ROCK))
        props(s, complex_collision_mesh=solid)
        props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=not water and not n.endswith("_Walk"))
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    unreal.log("%s %s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, walks on %s" % (TAG, n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, solid.get_name() if solid else "itself"))


def main():
    names = sorted((f[:-4] for f in os.listdir(SRC) if f.startswith("SM_Pool28_") and f.endswith(".fbx") and f[10:-4].split("_")[0] in ("Ledge", "Wall", "LastLedge", "Pool", "Fall", "Boil")), key=lambda n: (not n.endswith("_Walk"), n))
    bring(names)
    for n in names:
        water = n in ("SM_Pool28_Fall", "SM_Pool28_Boil")
        finish(n, None if water or n.endswith("_Walk") else eal.load_asset("%s/%s_Walk" % (DEST, n)), water)


try:
    main()
    unreal.log(TAG + " done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
