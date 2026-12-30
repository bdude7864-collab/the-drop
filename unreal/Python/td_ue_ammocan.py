"""THE DROP - the ammunition tin that caches are kept in (ATDLootContainer), wherever one stands: imports the mesh of blender/td_prop_ammocan.py over
/Game/TheDrop/Props/SM_TD_AmmoCan, which the C++ class names, and gives it the textures of blender/td_prop_ammocan_textures.py. Opens no level. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_ammocan.py -unattended

The material is a new one, M_TD_AmmoTin: the old M_TD_AmmoCan is loaded with the class when the editor starts, and rebuilding such a material in place
has crashed the editor before (M_TD_Rope). td_ue_papers.py leaves the tin alone now.
"""
import os

import unreal

TAG = "[TD ammo can]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "props")
DST = "/Game/TheDrop/Props"
WEATHER = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()

TIN_HLSL = r"""
// rain: the paint shines a little and darkens, rust and cloth drink it
float w = saturate(Wet) * lerp(0.35, 1.0, saturate(N.z));
OutRough = lerp(ORM.g, lerp(0.22, 0.50, saturate((ORM.g - 0.55) * 3.0)), w * 0.8);
return BC * lerp(1.0, lerp(0.86, 0.60, saturate((ORM.g - 0.55) * 3.0)), w);
"""


def bring(name, options=None):
    t = unreal.AssetImportTask()
    ext = ".png" if options is None else ".fbx"
    for k, v in (("filename", os.path.join(SRC, name + ext)), ("destination_path", DST), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options is not None:
        t.set_editor_property("options", options)
    tools.import_asset_tasks([t])
    a = eal.load_asset(DST + "/" + name)
    if a is None:
        raise RuntimeError("no import: " + name)
    return a


def textures():
    out = {}
    for k in ("BC", "N", "ORM"):
        t = bring("T_TD_AmmoCan_" + k)
        t.set_editor_property("srgb", k == "BC")
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if k == "N" else unreal.TextureCompressionSettings.TC_BC7)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if k == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD)
        if k == "N":
            t.set_editor_property("flip_green_channel", False)
        eal.save_loaded_asset(t, False)
        out[k] = t
    return out


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def material(tex):
    """Made once and then left alone, for it is loaded with the class like the old one: whoever wants another look gives it another name here."""
    path = DST + "/M_TD_AmmoTin"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    m = tools.create_asset("M_TD_AmmoTin", DST, unreal.Material, unreal.MaterialFactoryNew())
    S = unreal.MaterialSamplerType
    bc = ex(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=tex["BC"], sampler_type=S.SAMPLERTYPE_COLOR)
    orm = ex(m, unreal.MaterialExpressionTextureSample, -900, 280, texture=tex["ORM"], sampler_type=S.SAMPLERTYPE_LINEAR_COLOR)
    nor = ex(m, unreal.MaterialExpressionTextureSample, -900, 560, texture=tex["N"], sampler_type=S.SAMPLERTYPE_NORMAL)
    c = ex(m, unreal.MaterialExpressionCustom, -400, 0, code=TIN_HLSL, description="TD tin", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for n in ("BC", "ORM", "N", "Wet"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    o = unreal.CustomOutput()
    o.set_editor_property("output_name", "OutRough")
    o.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c.set_editor_property("additional_outputs", [o])
    wet = ex(m, unreal.MaterialExpressionCollectionParameter, -900, 900, collection=eal.load_asset(WEATHER), parameter_name="Wetness") if eal.does_asset_exist(WEATHER) else ex(m, unreal.MaterialExpressionConstant, -900, 900)
    for a, out, pin in ((bc, "RGB", "BC"), (orm, "RGB", "ORM"), (ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 820), "", "N"), (wet, "", "Wet")):
        if not mel.connect_material_expressions(a, out, c, pin):
            unreal.log_warning("%s %s is not linked" % (TAG, pin))
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(orm, "B", MP.MP_METALLIC)
    mel.connect_material_property(orm, "R", MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(nor, "RGB", MP.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(world, "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_animations", False),
                 ("create_physics_asset", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False), ("auto_generate_collision", False),
                 ("one_convex_hull_per_ucx", True), ("build_nanite", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    mesh = bring("SM_TD_AmmoCan", ui)
    if prev:
        unreal.SystemLibrary.execute_console_command(world, "%s %s" % (CVAR, prev))
    m = material(textures())
    for i in range(len(mesh.get_editor_property("static_materials"))):
        mesh.set_material(i, m)
    eal.save_loaded_asset(mesh, False)
    b = mesh.get_bounding_box()
    unreal.log("%s %d triangles, box %.1f %.1f %.1f to %.1f %.1f %.1f, material %s" % (TAG, mesh.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, m.get_name()))


if not os.environ.get("TD_AMMOCAN_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
