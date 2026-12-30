# THE DROP - imports the rigged Glim and its crawl (export/creature/SK_TD_Glim.fbx, from blender/td_glim_rig.py) as
# /Game/TheDrop/Creatures/Glim/SK_TD_Glim (skeletal mesh and skeleton) and A_TD_Glim_Crawl (the 0.5 s loop for about
# 1.4 m/s), with the Glim materials (td_ue_glim_scare.py) on its slots by name.
# Full editor (not a commandlet), then it quits:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="C:/THE_DROP/unreal/Python/td_ue_glim_rig.py"
import os

import unreal

TAG = "[TD glim rig]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FBX = os.path.join(ROOT, "export", "creature", "SK_TD_Glim.fbx")
DIR = "/Game/TheDrop/Creatures/Glim"
MAT_DIR = DIR + "/Materials"
NAME = "SK_TD_Glim"
CRAWL = "A_TD_Glim_Crawl"
CVAR = "Interchange.FeatureFlags.Import.FBX"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def import_rig():
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", True), ("import_as_skeletal", True), ("import_animations", True),
                 ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("skeletal_mesh_import_data")
    for k, v in (("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("import_morph_targets", False), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    an = ui.get_editor_property("anim_sequence_import_data")
    for k, v in (("convert_scene", True), ("import_bone_tracks", True), ("remove_redundant_keys", False)):
        try:
            an.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s anim option %s: %s" % (TAG, k, e))
    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DIR
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    return [str(p) for p in task.get_editor_property("imported_object_paths")]


if not os.path.exists(FBX):
    unreal.log_warning("%s %s is missing: run blender/td_glim_rig.py" % (TAG, FBX))
else:
    paths = import_rig()
    mesh = eal.load_asset(DIR + "/" + NAME)
    mats = {n: eal.load_asset(MAT_DIR + "/" + n) for n in ("M_TD_Glim_Skin", "M_TD_Glim_Eye", "M_TD_Glim_Teeth", "M_TD_Glim_Photophore")}
    for m in mats.values():                                  # a skinned mesh needs the usage flag, or it renders grey
        if m is not None and not m.get_editor_property("used_with_skeletal_mesh"):
            m.set_editor_property("used_with_skeletal_mesh", True)
            unreal.MaterialEditingLibrary.recompile_material(m)
            eal.save_loaded_asset(m)
    slots = []
    if mesh is not None:
        ms = list(mesh.get_editor_property("materials"))
        for m in ms:
            name = str(m.get_editor_property("material_slot_name"))
            mat = next((v for k, v in mats.items() if name.startswith(k) and v is not None), None)
            if mat is not None:
                m.set_editor_property("material_interface", mat)
            slots.append((name, mat.get_name() if mat else None))
        mesh.set_editor_property("materials", ms)
        eal.save_loaded_asset(mesh)
    # the gaits: each imported on its own onto the skeleton (FBXIT_ANIMATION): the crawl from the mesh's file, the
    # charge and the idle from theirs (td_glim_rig.py --gait charge | idle)
    skeleton = eal.load_asset(DIR + "/" + NAME + "_Skeleton")

    def import_anim(fbx, name):
        if skeleton is None or not os.path.exists(fbx):
            unreal.log_warning("%s no skeleton or no %s" % (TAG, fbx))
            return None
        ui = unreal.FbxImportUI()
        for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                     ("import_mesh", False), ("import_as_skeletal", True), ("import_animations", True),
                     ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION),
                     ("skeleton", skeleton)):
            ui.set_editor_property(k, v)
        an = ui.get_editor_property("anim_sequence_import_data")
        # the file is in metres: convert like the mesh, or the bones come in a hundredth of the size
        for k, v in (("convert_scene", True), ("convert_scene_unit", True), ("import_bone_tracks", True),
                     ("remove_redundant_keys", False)):
            try:
                an.set_editor_property(k, v)
            except Exception as e:  # noqa
                unreal.log_warning("%s anim option %s: %s" % (TAG, k, e))
        task = unreal.AssetImportTask()
        task.filename = fbx
        task.destination_path = DIR
        task.destination_name = name
        task.automated = True
        task.replace_existing = True
        task.save = False
        task.options = ui
        prev = ""
        try:
            prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
        except Exception:  # noqa
            pass
        if prev:
            unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
        tools.import_asset_tasks([task])
        if prev:
            unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
        a = eal.load_asset(DIR + "/" + name)
        if isinstance(a, unreal.AnimSequence):
            eal.save_loaded_asset(a)
            return a
        return None

    crawl = import_anim(FBX, CRAWL)
    others = [import_anim(os.path.join(ROOT, "export", "creature", n + ".fbx"), n) for n in ("A_TD_Glim_Charge", "A_TD_Glim_Idle")]
    unreal.log("%s gaits: %s" % (TAG, ", ".join("%s %.2f s" % (a.get_name(), a.get_play_length()) for a in [crawl] + others if a)))
    if crawl is not None:
        eal.save_loaded_asset(crawl)
    for asset in (DIR + "/" + NAME + "_Skeleton",):
        if eal.does_asset_exist(asset):
            eal.save_asset(asset)
    unreal.log("%s imported %s; slots %s; crawl %s (%.2f s)" % (TAG, paths, slots, crawl.get_name() if crawl else None,
                                                             crawl.get_play_length() if crawl else 0.0))
unreal.SystemLibrary.quit_editor()
