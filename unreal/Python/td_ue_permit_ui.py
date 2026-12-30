"""THE DROP - the map table's picture (export/permit/T_Plan_Table.png) as a texture for the screen: sharp, without mips, never streamed."""
import os
import unreal

ROOT = os.path.abspath(os.path.join(unreal.SystemLibrary.get_project_directory(), ".."))
TAG = "[TD permit ui]"
try:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(ROOT, "export", "permit", "T_Plan_Table.png")
    t.destination_path, t.destination_name = "/Game/TheDrop/UI/Plan", "T_Plan_Table"
    t.automated = t.replace_existing = t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    x = unreal.load_asset("/Game/TheDrop/UI/Plan/T_Plan_Table")
    for k, v in (("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("compression_settings", unreal.TextureCompressionSettings.TC_BC7),
                 ("never_stream", True), ("srgb", True)):
        x.set_editor_property(k, v)
    unreal.log("%s %s x %s, saved %s" % (TAG, x.blueprint_get_size_x(), x.blueprint_get_size_y(), unreal.EditorAssetLibrary.save_loaded_asset(x, False)))
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s" % (TAG, e))
finally:
    unreal.SystemLibrary.quit_editor()
