"""THE DROP - import the first-person suit sleeves and gloves (UE 5.8).

Imports export/Gear/SKM_SuitArms.fbx (blender/td_suit_arms.py) onto the mannequin skeleton as
/Game/TheDrop/Gear/SKM_SuitArms, with fabric and rubber materials. Skeletal import wants the full editor:
  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="<this file>" -unattended -nosplash -nop4
(the editor closes when done).
"""
import os

import unreal

SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "Gear", "SKM_SuitArms.fbx")
DEST = "/Game/TheDrop/Gear"
MAT_DIR = DEST + "/Materials"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
# name: (base colour, darker mud colour, roughness, noise scale per cm: 0.12 = mud blotches a few cm across, noise
# floor: lower = less mud)
MATERIALS = {
    "M_Suit_Sleeve": ((0.30, 0.11, 0.05), (0.09, 0.07, 0.05), 0.88, 0.12, -0.2),
    "M_Suit_Glove": ((0.035, 0.037, 0.034), (0.085, 0.07, 0.05), 0.55, 0.2, -1.4),
}

mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("[TD suit] " + msg)


def make_material(name, spec):
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.EditorAssetLibrary.load_asset(path)
        for _ in range(8):   # delete_all_material_expressions leaves nodes behind in 5.8
            left = list(mel.get_material_expressions(mat))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(mat, e)
    else:
        mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    col, mud, rough, scale, floor = spec
    # mud and wear: a noise blends the clean colour towards dried mud, rougher where muddy. It reads the mesh's
    # pre-skinned position so the mud stays on the suit as the arms move (world position would swim).
    n = mel.create_material_expression(mat, unreal.MaterialExpressionNoise, -900, 0)
    pos = mel.create_material_expression(mat, unreal.MaterialExpressionPreSkinnedPosition, -1100, 0)
    mel.connect_material_expressions(pos, "", n, "Position")
    n.set_editor_property("scale", scale)
    n.set_editor_property("levels", 4)
    n.set_editor_property("output_min", floor)
    n.set_editor_property("output_max", 1.0)
    a = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -900, 200)
    a.set_editor_property("constant", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    b = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -900, 320)
    b.set_editor_property("constant", unreal.LinearColor(mud[0], mud[1], mud[2], 1.0))
    sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -700, 0)
    mel.connect_material_expressions(n, "", sat, "")
    lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    mel.connect_material_expressions(a, "", lerp, "A")
    mel.connect_material_expressions(b, "", lerp, "B")
    mel.connect_material_expressions(sat, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r0 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -700, 450)
    r0.set_editor_property("r", rough)
    r1 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -700, 520)
    r1.set_editor_property("r", min(1.0, rough + 0.1))
    rl = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -450, 450)
    mel.connect_material_expressions(r0, "", rl, "A")
    mel.connect_material_expressions(r1, "", rl, "B")
    mel.connect_material_expressions(sat, "", rl, "Alpha")
    mel.connect_material_property(rl, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(path)
    return mat


def main():
    mats = {k: make_material(k, v) for k, v in MATERIALS.items()}
    skeleton = unreal.load_asset(SKELETON)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("skeleton", skeleton)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("create_physics_asset", False)
    sk = ui.skeletal_mesh_import_data
    sk.set_editor_property("import_morph_targets", False)
    sk.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", "SKM_SuitArms")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", ui)
    # the legacy FBX importer: Interchange cannot merge this bone tree into the mannequin skeleton, the legacy one
    # skips Blender's "Armature" node and binds to the same bones
    world = unreal.EditorLevelLibrary.get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        tools.import_asset_tasks([task])
    finally:
        unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 1")
    mesh = unreal.load_asset(DEST + "/SKM_SuitArms")
    if mesh is None:
        log("import failed")
        return
    slots = mesh.get_editor_property("materials")
    names = []
    for slot in slots:
        name = str(slot.get_editor_property("material_slot_name"))
        names.append(name)
        for k, m in mats.items():
            if name.startswith(k):
                slot.set_editor_property("material_interface", m)
    mesh.set_editor_property("materials", slots)
    unreal.EditorAssetLibrary.save_asset(DEST + "/SKM_SuitArms")
    skel = mesh.get_editor_property("skeleton")
    log("imported: slots %s, skeleton %s" % (names, skel.get_path_name() if skel else None))


try:
    main()
finally:
    unreal.SystemLibrary.quit_editor()
