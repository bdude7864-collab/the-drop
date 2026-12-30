"""THE DROP - the pistol's model in Unreal.

Run it headless with the project closed, after blender/rope_gear/pistol.py:

  q.ue("unreal/Python/td_ue_pistol.py", tag="[TD pistol model]", who="lead", timeout=900)

  export/Gear/SM_TD_Pistol.fbx, SM_TD_Pistol_Slide.fbx, SM_TD_Pistol_Mag.fbx, SM_TD_Pistol_Round.fbx, SM_TD_Pistol_Case.fbx -> /Game/TheDrop/Gear/Pistol/
      (the frame and barrel, the slide, the magazine, the cartridge on top of it: one origin, laid over each other in the game;
      the spent case has its own, in its middle)
  export/Gear/T_TD_Pistol_{BC,N,ORM}.png -> /Game/TheDrop/Gear/Pistol/Materials/, worn by MI_TD_Pistol (a M_TD_Gear)
  M_TD_Pistol_Dot: the sight dots, with a Glow parameter that the workbench's glow sights turn up

Worn blued steel, checkered walnut, clay in the corners: all of it is in the textures. The meshes' origin is the middle of the grip.
"""
import os

import unreal

TAG = "[TD pistol model]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Gear")
DIR = "/Game/TheDrop/Gear/Pistol"
MATS = DIR + "/Materials"
PARENT = "/Game/TheDrop/Gear/Materials/M_TD_Gear"
NAMES = ("SM_TD_Pistol", "SM_TD_Pistol_Slide", "SM_TD_Pistol_Mag", "SM_TD_Pistol_Round", "SM_TD_Pistol_Case")
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def bring_in(name, ext, dest, options=None):
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, name + ext)), ("destination_path", dest), ("destination_name", name), ("automated", True),
                 ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    if options:
        t.set_editor_property("options", options)
    tools.import_asset_tasks([t])
    return eal.load_asset(dest + "/" + name)


def texture(kind):
    t = bring_in("T_TD_Pistol_" + kind, ".png", MATS)
    c = unreal.TextureCompressionSettings
    for k, v in (("srgb", kind == "BC"), ("compression_settings", {"BC": c.TC_BC7, "N": c.TC_NORMALMAP, "ORM": c.TC_MASKS}[kind]),
                 ("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD)):
        t.set_editor_property(k, v)
    eal.save_loaded_asset(t, False)
    return t


def wear():
    path = MATS + "/MI_TD_Pistol"
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_TD_Pistol", MATS, unreal.MaterialInstanceConstant,
                                                                                  unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, eal.load_asset(PARENT))
    for k, p in (("BC", "BC"), ("N", "Normal"), ("ORM", "ORM")):
        mel.set_material_instance_texture_parameter_value(i, p, texture(k))
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return i


def dot():
    path = MATS + "/M_TD_Pistol_Dot"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    m = tools.create_asset("M_TD_Pistol_Dot", MATS, unreal.Material, unreal.MaterialFactoryNew())
    P = unreal.MaterialProperty

    def ex(cls, x, y, **props):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    mel.connect_material_property(ex("Constant3Vector", -700, 0, constant=unreal.LinearColor(0.78, 0.82, 0.70, 1.0)), "", P.MP_BASE_COLOR)
    mel.connect_material_property(ex("Constant", -700, 200, r=0.4), "", P.MP_ROUGHNESS)
    glow = ex("ScalarParameter", -1000, 400, parameter_name="Glow", default_value=0.0)
    lit = ex("Multiply", -700, 400)
    mel.connect_material_expressions(ex("Constant3Vector", -1000, 520, constant=unreal.LinearColor(0.35, 1.0, 0.45, 1.0)), "", lit, "A")   # tritium green
    mel.connect_material_expressions(glow, "", lit, "B")
    mel.connect_material_property(lit, "", P.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def mesh(name, steel, dots):
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    s = bring_in(name, ".fbx", DIR, ui)
    # A mesh that is imported again keeps the slots of its old model beside the new ones: only those that a face uses matter.
    slots = [str(k.get_editor_property("material_slot_name")) for k in s.get_editor_property("static_materials")]
    for i, slot in enumerate(slots):
        s.set_material(i, dots if slot.endswith("_Dot") else steel)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: slots %s, %d triangles, %.1f to %.1f along X, %.1f to %.1f across, %.1f to %.1f up" % (
        name, slots, s.get_num_triangles(0), b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z))


try:
    a, b = wear(), dot()
    for n in NAMES:
        mesh(n, a, b)
    log("done")
finally:
    unreal.SystemLibrary.quit_editor()
