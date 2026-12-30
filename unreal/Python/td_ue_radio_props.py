"""THE DROP - the radio's props in Unreal.

Run in the editor (Python console, or -ExecutePythonScript=...td_ue_radio_props.py) after blender/td_radio_props.py:

  export/Radio/SM_TD_Radio_{Relay,Base}.fbx -> /Game/TheDrop/Props/Radio/
  /Game/TheDrop/Props/Radio/Materials/M_TD_Radio_*   flat, worn colours

ATDRadioRelay and ATDRadioBase (Radio/TDRadioStations) wear them over their plain collision shapes, which stay (hidden)
so what you bump into is the case and the pole, not the whip or the tripod's spread.
"""
import os

import unreal

TAG = "[TD radio props]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Radio")
DIR = "/Game/TheDrop/Props/Radio"
MAT_DIR = DIR + "/Materials"
MESHES = {"SM_TD_Radio_Relay": False, "SM_TD_Radio_Base": False}   # name: collides (the actors keep their own shapes)
CVAR = "Interchange.FeatureFlags.Import.FBX"
# name: base colour, metallic, roughness, roughness breakup, glow (the colours are blender/td_radio_props.py's)
MATERIALS = {
    "M_TD_Radio_Olive": ((0.085, 0.090, 0.045), 0.3, 0.60, 0.20, 0.0),
    "M_TD_Radio_Black": ((0.014, 0.014, 0.016), 0.0, 0.75, 0.10, 0.0),
    "M_TD_Radio_Steel": ((0.300, 0.300, 0.310), 1.0, 0.38, 0.18, 0.0),
    "M_TD_Radio_Alloy": ((0.420, 0.430, 0.440), 1.0, 0.45, 0.20, 0.0),
    "M_TD_Radio_Lens": ((0.550, 0.030, 0.020), 0.0, 0.20, 0.0, 0.6),
    "M_TD_Radio_Panel": ((0.035, 0.037, 0.035), 0.2, 0.55, 0.12, 0.0),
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
    if glows > 0.0:                                 # lit from inside: the pilot lamp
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
        unreal.log_warning("%s %s is missing: run blender/td_radio_props.py" % (TAG, fbx))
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
            slots.append(slot_name.replace("M_TD_Radio_", "") + ("" if mat else "?"))
        eal.save_loaded_asset(mesh)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        done.append("%s: %s; %.0f x %.0f x %.0f cm, %.0f to %.0f up" % (name, ",".join(slots), size.x, size.y, size.z, box.min.z, box.max.z))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))


main()
unreal.log("%s %s" % (TAG, "; ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
