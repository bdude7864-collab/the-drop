"""THE DROP - the camp's props in Unreal.

Run in the editor (Python console, or -ExecutePythonScript=...td_ue_camp_props.py) after blender/td_camp_props.py:

  export/Camp/SM_TD_Camp_{KitBag,Lantern,Workbench}.fbx -> /Game/TheDrop/Props/Camp/
  /Game/TheDrop/Props/Camp/Materials/M_TD_Camp_*           flat, worn colours; the lantern's globe glows

ATDCamp (Camp/TDCamp) and ATDWorkbench (Inventory/TDWorkbenchActor) wear them in place of the coloured boxes.
The bag and the bench get a simple collision box; the lantern has none.
"""
import os

import unreal

TAG = "[TD camp props]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Camp")
DIR = "/Game/TheDrop/Props/Camp"
MAT_DIR = DIR + "/Materials"
MESHES = {"SM_TD_Camp_KitBag": True, "SM_TD_Camp_Lantern": False, "SM_TD_Camp_Workbench": True}   # name: collides
CVAR = "Interchange.FeatureFlags.Import.FBX"
# name: base colour, metallic, roughness, roughness breakup, glow (the colours are blender/td_camp_props.py's)
MATERIALS = {
    "M_TD_Camp_Canvas": ((0.320, 0.120, 0.020), 0.0, 0.85, 0.10, 0.0),
    "M_TD_Camp_Webbing": ((0.030, 0.030, 0.035), 0.0, 0.70, 0.10, 0.0),
    "M_TD_Camp_Rope": ((0.420, 0.450, 0.480), 0.0, 0.80, 0.0, 0.0),
    "M_TD_Camp_Steel": ((0.300, 0.300, 0.310), 1.0, 0.38, 0.18, 0.0),
    "M_TD_Camp_Iron": ((0.035, 0.035, 0.040), 1.0, 0.60, 0.20, 0.0),
    "M_TD_Camp_WoodDark": ((0.050, 0.034, 0.022), 0.0, 0.80, 0.14, 0.0),
    "M_TD_Camp_Wood": ((0.090, 0.060, 0.035), 0.0, 0.75, 0.16, 0.0),
    "M_TD_Camp_Paint": ((0.200, 0.030, 0.022), 0.5, 0.50, 0.20, 0.0),
    "M_TD_Camp_Glass": ((1.000, 0.080, 0.030), 0.0, 0.15, 0.0, 5.0),
    "M_TD_Camp_Olive": ((0.070, 0.080, 0.045), 0.5, 0.55, 0.18, 0.0),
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


def make_material(name, spec):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)                 # delete the asset to have it rebuilt
    col, metal, rough, breakup, glows = spec
    mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -700, 0)
    c.set_editor_property("constant", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    m = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -700, 150)
    m.set_editor_property("r", metal)
    mel.connect_material_property(m, "", unreal.MaterialProperty.MP_METALLIC)
    if breakup > 0.0:
        n = mel.create_material_expression(mat, unreal.MaterialExpressionNoise, -1000, 300)
        n.set_editor_property("scale", 60.0)
        n.set_editor_property("levels", 3)
        lo = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -1000, 450)
        lo.set_editor_property("r", rough - breakup / 2)
        hi = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -1000, 520)
        hi.set_editor_property("r", rough + breakup / 2)
        lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -700, 300)
        mel.connect_material_expressions(lo, "", lerp, "A")
        mel.connect_material_expressions(hi, "", lerp, "B")
        mel.connect_material_expressions(n, "", lerp, "Alpha")
        mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -700, 300)
        r.set_editor_property("r", rough)
        mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if glows > 0.0:                                 # lit from inside: the lantern's globe
        g = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -1000, 650)
        g.set_editor_property("r", glows)
        lit = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -700, 700)
        mel.connect_material_expressions(c, "", lit, "A")
        mel.connect_material_expressions(g, "", lit, "B")
        mel.connect_material_property(lit, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    done.append(name)
    return mat


def import_mesh(name, collides):
    fbx = os.path.join(SRC, name + ".fbx")
    if not os.path.exists(fbx):
        unreal.log_warning("%s %s is missing: run blender/td_camp_props.py" % (TAG, fbx))
        return None
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("auto_generate_collision", collides), ("generate_lightmap_u_vs", False), ("build_nanite", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    task = unreal.AssetImportTask()
    task.filename = fbx
    task.destination_path = DIR
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    return eal.load_asset(DIR + "/" + name) if eal.does_asset_exist(DIR + "/" + name) else None


def main():
    mats = {k: make_material(k, v) for k, v in MATERIALS.items()}
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:                                   # the old FBX importer: its options are the ones set here
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    for name, collides in MESHES.items():
        mesh = import_mesh(name, collides)
        if mesh is None:
            continue
        slots = []
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            mat = mats.get(slot_name) or next((m for k, m in mats.items() if slot_name.startswith(k)), None)
            if mat is not None:
                mesh.set_material(i, mat)
            slots.append(slot_name.replace("M_TD_Camp_", "") + ("" if mat else "?"))
        eal.save_loaded_asset(mesh)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        done.append("%s: %s; %.0f x %.0f x %.0f cm, %.0f to %.0f up" % (name, ",".join(slots), size.x, size.y, size.z, box.min.z, box.max.z))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))


main()
unreal.log("%s %s" % (TAG, "; ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
