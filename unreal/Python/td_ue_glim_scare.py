# THE DROP - imports the Glim jumpscare head and shriek and builds its materials. Re-runnable.
#   Editor console:  py "C:/THE_DROP/unreal/Python/td_ue_glim_scare.py"
#   or headless:     UnrealEditor-Cmd TheDrop.uproject -run=pythonscript -script=".../td_ue_glim_scare.py"
# export/creature/SM_TD_Glim_ScareHead.fbx -> /Game/TheDrop/Creatures/Glim/SM_TD_Glim_ScareHead (one mesh, four slots;
# the skin colour arrives as vertex colour), export/audio/S_TD_Glim_Jumpscare.wav -> /Game/TheDrop/Audio/Horror.
# Materials (no gloss anywhere):
#   M_TD_Glim_Skin        subsurface, colour from the baked vertex colour, rough and matte
#   M_TD_Glim_Eye         matte black; eyeshine glows only where the eye faces the camera, scaled by EyeGlow
#   M_TD_Glim_Teeth       translucent-looking ivory, matte
#   M_TD_Glim_Photophore  blue-green light organs, scaled by PhotoGlow
import os
import unreal

TAG = "[TD scare]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FBX = os.path.join(ROOT, "export", "creature", "SM_TD_Glim_ScareHead.fbx")
WAV = os.path.join(ROOT, "export", "audio", "S_TD_Glim_Jumpscare.wav")
MESH_DIR = "/Game/TheDrop/Creatures/Glim"
MAT_DIR = MESH_DIR + "/Materials"
SOUND_DIR = "/Game/TheDrop/Audio/Horror"
CVAR = "Interchange.FeatureFlags.Import.FBX"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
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
    task.destination_name = "SM_TD_Glim_ScareHead"
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.options = ui
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    return eal.load_asset(MESH_DIR + "/SM_TD_Glim_ScareHead")


def import_sound():
    task = unreal.AssetImportTask()
    task.filename = WAV
    task.destination_path = SOUND_DIR
    task.destination_name = "S_TD_Glim_Jumpscare"
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    s = eal.load_asset(SOUND_DIR + "/S_TD_Glim_Jumpscare")
    if s is not None:
        eal.save_loaded_asset(s)
    return s


def material(name):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    return m


def const(m, v, x, y):
    if isinstance(v, (tuple, list)):
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, x, y)
        e.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 1.0))
    else:
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant, x, y)
        e.set_editor_property("r", float(v))
    return e


def param(m, name, default, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", float(default))
    return e


def mul(m, a, b, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y)
    mel.connect_material_expressions(a, "", e, "A")
    mel.connect_material_expressions(b, "", e, "B")
    return e


def finish(m):
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def skin():
    m = material("M_TD_Glim_Skin")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE)
    vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -700, 0)
    lin = mel.create_material_expression(m, unreal.MaterialExpressionPower, -500, 0)    # baked as sRGB bytes: to linear
    lin.set_editor_property("const_exponent", 2.2)
    mel.connect_material_expressions(vc, "", lin, "Base")
    mel.connect_material_property(lin, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.66, -300, 120), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.28, -300, 200), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(const(m, (0.72, 0.20, 0.16), -300, 280), "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(const(m, 0.55, -300, 380), "", unreal.MaterialProperty.MP_OPACITY)
    return finish(m)


def eye():
    m = material("M_TD_Glim_Eye")
    mel.connect_material_property(const(m, (0.004, 0.004, 0.005), -300, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.38, -300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    fr = mel.create_material_expression(m, unreal.MaterialExpressionFresnel, -900, 300)
    fr.set_editor_property("exponent", 1.0)
    fr.set_editor_property("base_reflect_fraction", 0.0)
    inv = mel.create_material_expression(m, unreal.MaterialExpressionOneMinus, -750, 300)
    mel.connect_material_expressions(fr, "", inv, "")
    pw = mel.create_material_expression(m, unreal.MaterialExpressionPower, -600, 300)
    pw.set_editor_property("const_exponent", 10.0)
    mel.connect_material_expressions(inv, "", pw, "Base")
    glow = mul(m, pw, param(m, "EyeGlow", 5.0, -600, 450), -450, 350)
    mel.connect_material_property(mul(m, glow, const(m, (0.5, 0.8, 0.24), -450, 520), -300, 400), "",
                                  unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def photophore():
    m = material("M_TD_Glim_Photophore")
    mel.connect_material_property(const(m, (0.45, 0.62, 0.62), -300, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.55, -300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(mul(m, const(m, (0.22, 0.92, 0.80), -500, 250), param(m, "PhotoGlow", 6.0, -500, 350), -300, 300),
                                  "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return finish(m)


def teeth():
    m = material("M_TD_Glim_Teeth")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE)
    mel.connect_material_property(const(m, (0.66, 0.61, 0.49), -300, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.5, -300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, (0.8, 0.7, 0.5), -300, 200), "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(const(m, 0.4, -300, 300), "", unreal.MaterialProperty.MP_OPACITY)
    return finish(m)


mesh = import_mesh()
sound = import_sound()
mats = {"M_TD_Glim_Skin": skin(), "M_TD_Glim_Eye": eye(), "M_TD_Glim_Teeth": teeth(), "M_TD_Glim_Photophore": photophore()}
slots = []
if mesh is not None:
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        name = str(sm.get_editor_property("material_slot_name"))
        mat = next((v for k, v in mats.items() if name.startswith(k)), None)
        if mat is not None:
            mesh.set_material(i, mat)
        slots.append((name, mat.get_name() if mat else None))
    eal.save_loaded_asset(mesh)
    bb = mesh.get_bounding_box()
    unreal.log("%s mesh ok: slots %s, bounds min %s max %s, sound %s" % (TAG, slots, bb.min, bb.max, sound is not None))
else:
    unreal.log_warning("%s mesh import failed" % TAG)
