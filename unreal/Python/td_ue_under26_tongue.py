# THE DROP - the water that runs out of the level into the pump house (blender/under26/td_under26_tongue.py, run it first) into /Game/TheDrop/Props/Under26. No Nanite: its material moves it.
#   q.ue("unreal/Python/td_ue_under26_tongue.py", tag="[TD tongue]", who="lead")
import os

import unreal

TAG, NAME, DIR = "[TD tongue]", "SM_Under26_Tongue", "/Game/TheDrop/Props/Under26"
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "under26", NAME + ".fbx"))
eal = unreal.EditorAssetLibrary
ui = unreal.FbxImportUI()
for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False), ("import_animations", False),
             ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
    ui.set_editor_property(k, v)
d = ui.get_editor_property("static_mesh_import_data")
for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("build_nanite", False),
             ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
    d.set_editor_property(k, v)
t = unreal.AssetImportTask()
for k, v in dict(filename=SRC, destination_path=DIR, destination_name=NAME, replace_existing=True, automated=True, save=False, options=ui).items():
    t.set_editor_property(k, v)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
m = eal.load_asset(DIR + "/" + NAME)
paint = DIR + "/Materials/M_Under26_Flood"
if eal.does_asset_exist(paint):
    m.set_material(0, eal.load_asset(paint))
b = m.get_bounding_box()
eal.save_asset(DIR + "/" + NAME)
unreal.log("%s in: %.0f x %.0f cm, z %.0f to %.0f" % (TAG, b.max.x - b.min.x, b.max.y - b.min.y, b.min.z, b.max.z))
unreal.SystemLibrary.quit_editor()
