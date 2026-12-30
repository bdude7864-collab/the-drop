"""THE DROP - re-import Layer 2's traffic signal (SM_L2_Signal) in place, so the level keeps its references.

Dec 16: blender/td_l2_dalton.py had the signal's lenses and hoods on the heads' inner faces, looking at each other
across the gap; they are on the backboards' faces now, with proper half-tube hoods. Run after td_l2_dalton.py:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_dalton_signal.py -unattended

Only the one mesh is touched (td_ue_dalton.py rebuilds the whole level and every L2 asset).
"""
import os

import unreal

TAG = "[TD dalton signal]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "L2", "SM_L2_Signal.fbx")
DIR = "/Game/TheDrop/Environment/L2"
NAME = "SM_L2_Signal"
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal = unreal.EditorAssetLibrary


def materials_by_name():
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    out = {}
    for a in reg.get_assets_by_path("/Game/TheDrop", recursive=True):
        n = str(a.asset_name)
        if n.startswith("M_") and str(a.asset_class_path.asset_name) == "Material":
            out.setdefault(n, str(a.package_name))
    return out


def main():
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("build_nanite", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(None, "%s 0" % CVAR)
    task = unreal.AssetImportTask()
    task.filename = SRC
    task.destination_path = DIR
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(None, "%s %s" % (CVAR, prev))
    m = eal.load_asset(DIR + "/" + NAME)
    if m is None:
        unreal.log_error("%s import FAILED" % TAG)
        return
    m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    have = materials_by_name()
    set_, missing = [], []
    for i, slot in enumerate(m.get_editor_property("static_materials")):
        sn = str(slot.get_editor_property("material_slot_name"))
        key = sn if sn in have else next((k for k in have if sn.startswith(k)), None)
        if key:
            m.set_material(i, eal.load_asset(have[key]))
            set_.append(key)
        else:
            missing.append(sn)
    eal.save_loaded_asset(m)
    unreal.log("%s re-imported %s: materials %s; missing %s" % (TAG, NAME, ", ".join(set_), ", ".join(missing) or "none"))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
