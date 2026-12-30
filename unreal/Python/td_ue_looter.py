"""THE DROP - the looter's stand-in body in Unreal.

Run in the editor (Python console, or -ExecutePythonScript=...td_ue_looter.py) after blender/td_looter_cast.py:

  export/Looter/SK_Looter.fbx                    -> /Game/TheDrop/Characters/Looter/SK_Looter (own skeleton)
  export/Looter/Anim/A_Looter_{Idle,Walk,Run}.fbx -> /Game/TheDrop/Characters/Looter/Anims/
  /Game/TheDrop/Characters/Materials/M_TD_Cast_Flat  a plain cloth material (Color, Roughness, Glow), skinned
  /Game/TheDrop/Characters/Looter/Materials/MI_Looter_*  one colour per part, as in the Blender file

ATDLooter (Creature/TDLooter) wears it. The cast's other bodies are imported by td_ue_import.py without materials;
this one gets its colours so a stand-in still reads as a man in work clothes with a torch on his head.
"""
import os

import unreal

TAG = "[TD looter body]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CAST = os.path.join(ROOT, "export", "Looter")
DIR = "/Game/TheDrop/Characters/Looter"
ANIM_DIR = DIR + "/Anims"
MAT_DIR = DIR + "/Materials"
FLAT_DIR = "/Game/TheDrop/Characters/Materials"
FLAT = "M_TD_Cast_Flat"
NAME = "SK_Looter"
CLIPS = ("Idle", "Walk", "Run")
CVAR = "Interchange.FeatureFlags.Import.FBX"
# slot (the Blender material's name) -> colour, roughness, glow; the colours are td_looter_cast.py's and td_cast.py's
PARTS = {
    "M_Cast_Skin": ((0.42, 0.40, 0.37), 0.6, 0.0),
    "M_Cast_Looter_Top": ((0.085, 0.075, 0.055), 0.8, 0.0),
    "M_Cast_Looter_Pants": ((0.050, 0.052, 0.058), 0.8, 0.0),
    "M_Cast_Boots": ((0.035, 0.03, 0.028), 0.55, 0.0),
    "M_Cast_Looter_Helmet": ((0.5, 0.5, 0.5), 0.35, 0.0),
    "M_Cast_Looter_Pack": ((0.075, 0.085, 0.060), 0.85, 0.0),
    "M_Cast_Looter_Hat": ((0.060, 0.045, 0.040), 0.95, 0.0),
    "M_Cast_Looter_Mask": ((0.300, 0.300, 0.280), 0.7, 0.0),
    "M_Cast_Looter_Lamp": ((0.900, 0.860, 0.700), 0.25, 6.0),
}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []


def world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:  # noqa
        return None


def flat_material():
    path = FLAT_DIR + "/" + FLAT
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mat = tools.create_asset(FLAT, FLAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.3, 0.3, 0.3, 1.0))
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 250)
    rough.set_editor_property("parameter_name", "Roughness")
    rough.set_editor_property("default_value", 0.8)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    glow = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 400)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 0.0)
    lit = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 330)
    mel.connect_material_expressions(col, "", lit, "A")
    mel.connect_material_expressions(glow, "", lit, "B")
    mel.connect_material_property(lit, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mat.set_editor_property("used_with_skeletal_mesh", True)   # or a skinned mesh renders grey in the game
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    done.append(FLAT)
    return mat


def part_material(parent, slot):
    spec = next((v for k, v in PARTS.items() if slot.startswith(k)), None)
    if spec is None:
        return None
    name = "MI_Looter_" + slot.replace("M_Cast_Looter_", "").replace("M_Cast_", "")
    path = MAT_DIR + "/" + name
    mic = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mic, parent)
    (r, g, b), rough, glow = spec
    mel.set_material_instance_vector_parameter_value(mic, "Color", unreal.LinearColor(r, g, b, 1.0))
    mel.set_material_instance_scalar_parameter_value(mic, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(mic, "Glow", glow)
    mel.update_material_instance(mic)
    eal.save_loaded_asset(mic)
    return mic


def fbx_ui(kind, skeleton=None):
    ui = unreal.FbxImportUI()
    mesh = kind == "mesh"
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False),
                 ("import_mesh", mesh), ("import_as_skeletal", True), ("import_animations", not mesh),
                 ("create_physics_asset", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh else unreal.FBXImportType.FBXIT_ANIMATION)):
        ui.set_editor_property(k, v)
    if skeleton is not None:
        ui.set_editor_property("skeleton", skeleton)
    d = ui.get_editor_property("skeletal_mesh_import_data" if mesh else "anim_sequence_import_data")
    opts = (("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True))   # Blender FBX is in metres
    opts += ((("use_t0_as_ref_pose", False), ("import_morph_targets", False),
              ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)) if mesh else
             (("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME), ("import_bone_tracks", True),
              ("remove_redundant_keys", False), ("import_meshes_in_bone_hierarchy", False)))
    for k, v in opts:
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    return ui


def import_fbx(fbx, dest, name, ui):
    task = unreal.AssetImportTask()
    task.filename = fbx
    task.destination_path = dest
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    return eal.load_asset(dest + "/" + name) if eal.does_asset_exist(dest + "/" + name) else None


def main():
    fbx = os.path.join(CAST, NAME + ".fbx")
    if not os.path.exists(fbx):
        unreal.log_warning("%s %s is missing: run blender/td_looter_cast.py" % (TAG, fbx))
        return
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:                                   # the old FBX importer: its options are the ones set here
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    old = eal.load_asset(DIR + "/" + NAME + "_Skeleton") if eal.does_asset_exist(DIR + "/" + NAME + "_Skeleton") else None
    mesh = import_fbx(fbx, DIR, NAME, fbx_ui("mesh", old))
    if mesh is None:
        unreal.log_warning("%s %s didn't import" % (TAG, NAME))
        return
    parent = flat_material()
    slots = list(mesh.get_editor_property("materials"))
    worn = []
    for s in slots:
        slot = str(s.get_editor_property("material_slot_name"))
        mic = part_material(parent, slot)
        if mic is not None:
            s.set_editor_property("material_interface", mic)
        worn.append("%s=%s" % (slot, mic.get_name() if mic else "?"))
    mesh.set_editor_property("materials", slots)
    eal.save_loaded_asset(mesh)
    skeleton = mesh.get_editor_property("skeleton")
    if skeleton is not None:
        eal.save_loaded_asset(skeleton)
    done.append("%s (%d parts: %s)" % (NAME, len(slots), ", ".join(worn)))
    for clip in CLIPS:
        src = os.path.join(CAST, "Anim", "A_Looter_%s.fbx" % clip)
        if skeleton is None or not os.path.exists(src):
            unreal.log_warning("%s no skeleton or no %s" % (TAG, src))
            continue
        anim = import_fbx(src, ANIM_DIR, "A_Looter_" + clip, fbx_ui("anim", skeleton))
        if anim is not None:
            eal.save_loaded_asset(anim)
            done.append("A_Looter_%s %.2f s" % (clip, anim.get_play_length()))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))


main()
unreal.log("%s %s" % (TAG, "; ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
