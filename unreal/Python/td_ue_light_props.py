"""THE DROP - the thrown lights' models in Unreal.

Run in the editor (Python console, or -ExecutePythonScript=...td_ue_light_props.py) after blender/td_light_props.py:

  export/Lights/SM_TD_Light_{RedFlare,Lure,RescueFlare}.fbx -> /Game/TheDrop/Props/Lights/
  /Game/TheDrop/Props/Lights/Materials/M_TD_Light_*

The red flare's tin, the lure and the mine-rescue flare (Inventory/TDThrownLight), each with simple collision so it
is thrown, bounces and rolls as itself. The lit end of each (RedLens, Bulb, Flame) has a Glow parameter, 0 as it
lies in the editor, that the game turns up while it burns.
"""
import os

import unreal

TAG = "[TD light props]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Lights")
DIR = "/Game/TheDrop/Props/Lights"
MAT_DIR = DIR + "/Materials"
MESHES = {"SM_TD_Light_RedFlare": True, "SM_TD_Light_Lure": True, "SM_TD_Light_RescueFlare": True}   # name: collides
CVAR = "Interchange.FeatureFlags.Import.FBX"
# name: base colour, metallic, roughness, roughness breakup, glows (the colours are blender/td_light_props.py's)
MATERIALS = {
    "M_TD_Light_Tin": ((0.200, 0.190, 0.170), 0.9, 0.50, 0.24, False),
    "M_TD_Light_Worn": ((0.420, 0.400, 0.360), 1.0, 0.40, 0.16, False),
    "M_TD_Light_RedLens": ((0.550, 0.020, 0.015), 0.0, 0.15, 0.0, True),
    "M_TD_Light_Tape": ((0.160, 0.170, 0.130), 0.0, 0.85, 0.10, False),
    "M_TD_Light_Dark": ((0.010, 0.010, 0.011), 0.0, 0.90, 0.0, False),
    "M_TD_Light_Wire": ((0.330, 0.200, 0.100), 1.0, 0.45, 0.14, False),
    "M_TD_Light_Cell": ((0.100, 0.140, 0.170), 0.1, 0.55, 0.16, False),
    "M_TD_Light_Steel": ((0.330, 0.330, 0.340), 1.0, 0.40, 0.18, False),
    "M_TD_Light_Bulb": ((0.900, 0.860, 0.740), 0.0, 0.15, 0.0, True),
    "M_TD_Light_Card": ((0.360, 0.280, 0.180), 0.0, 0.90, 0.08, False),
    "M_TD_Light_RedPaper": ((0.330, 0.035, 0.025), 0.0, 0.70, 0.16, False),
    "M_TD_Light_Flame": ((1.000, 0.300, 0.200), 0.0, 0.50, 0.0, True),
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
    if glows:                                       # the lit end: Glow is 0 until the game turns it up
        g = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1000, 650)
        g.set_editor_property("parameter_name", "Glow")
        g.set_editor_property("default_value", 0.0)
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
        unreal.log_warning("%s %s is missing: run blender/td_light_props.py" % (TAG, fbx))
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
            slots.append(slot_name.replace("M_TD_Light_", "") + ("" if mat else "?"))
        eal.save_loaded_asset(mesh)
        box = mesh.get_bounding_box()
        size = box.max - box.min
        done.append("%s: %s; %.1f x %.1f x %.1f cm, %.1f to %.1f up" % (name, ",".join(slots), size.x, size.y, size.z, box.min.z, box.max.z))
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))


main()
unreal.log("%s %s" % (TAG, "; ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
