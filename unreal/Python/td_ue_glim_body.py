# THE DROP - imports the Glim's body (export/creature/SM_TD_Glim_Body.fbx, from blender/td_glim_body_export.py) as
# /Game/TheDrop/Creatures/Glim/SM_TD_Glim_Body and puts the Glim materials the jumpscare head made
# (td_ue_glim_scare.py: M_TD_Glim_Skin, _Eye, _Teeth, _Photophore) on its slots by name. Static, in its crawl pose.
# Full editor (not a commandlet), then it quits:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="C:/THE_DROP/unreal/Python/td_ue_glim_body.py"
import os

import unreal

TAG = "[TD glim body]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FBX = os.path.join(ROOT, "export", "creature", "SM_TD_Glim_Body.fbx")
MESH_DIR = "/Game/TheDrop/Creatures/Glim"
MAT_DIR = MESH_DIR + "/Materials"
NAME = "SM_TD_Glim_Body"
CVAR = "Interchange.FeatureFlags.Import.FBX"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def import_mesh():
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", True), ("import_as_skeletal", False), ("import_animations", False),
                 ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False),
                 ("convert_scene_unit", True), ("generate_lightmap_u_vs", False), ("auto_generate_collision", False),
                 ("build_nanite", False), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = MESH_DIR
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    return eal.load_asset(MESH_DIR + "/" + NAME)


if not os.path.exists(FBX):
    unreal.log_warning("%s %s is missing: run blender/td_glim_body_export.py" % (TAG, FBX))
else:
    mesh = import_mesh()
    mats = {n: eal.load_asset(MAT_DIR + "/" + n) for n in ("M_TD_Glim_Skin", "M_TD_Glim_Eye", "M_TD_Glim_Teeth", "M_TD_Glim_Photophore")}
    if mesh is None:
        unreal.log_warning("%s mesh import failed" % TAG)
    else:
        slots = []
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            name = str(sm.get_editor_property("material_slot_name"))
            mat = next((v for k, v in mats.items() if name.startswith(k) and v is not None), None)
            if mat is not None:
                mesh.set_material(i, mat)
            slots.append((name, mat.get_name() if mat else None))
        eal.save_loaded_asset(mesh)
        bb = mesh.get_bounding_box()
        unreal.log("%s mesh ok: slots %s, bounds min %s max %s" % (TAG, slots, bb.min, bb.max))
unreal.SystemLibrary.quit_editor()
