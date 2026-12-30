# THE DROP - imports the loading screen key art. Run once in the editor (not during Play):
#   py "C:/THE_DROP/unreal/Python/td_ue_loading_screen.py"
# export/ui/T_TD_Loading_*.png -> /Game/TheDrop/UI/Loading/, set up as UI textures: no mips, never streamed (they
# must be fully in memory while a map loads), UserInterface2D compression. Re-running skips art that hasn't changed.
import os
import unreal

TAG = "[TD loading]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "ui")
DEST = "/Game/TheDrop/UI/Loading"
STAMP = "TD_SourceStamp"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done, skipped = [], []
for name in sorted(os.listdir(SRC)):
    if not (name.startswith("T_TD_Loading_") and name.lower().endswith(".png")):
        continue
    path = os.path.join(SRC, name)
    asset_name = os.path.splitext(name)[0]
    asset_path = "%s/%s" % (DEST, asset_name)
    st = os.stat(path)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    if eal.does_asset_exist(asset_path):
        existing = eal.load_asset(asset_path)
        if existing and eal.get_metadata_tag(existing, STAMP) == stamp:
            skipped.append(asset_name)
            continue
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = DEST
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    tex = eal.load_asset(asset_path)
    if tex is None:
        unreal.log_warning("%s import failed: %s" % (TAG, path))
        continue
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("never_stream", True)
    eal.set_metadata_tag(tex, STAMP, stamp)
    eal.save_loaded_asset(tex)
    done.append(asset_name)

unreal.log("%s imported %s, unchanged %s" % (TAG, done or "none", skipped or "none"))
