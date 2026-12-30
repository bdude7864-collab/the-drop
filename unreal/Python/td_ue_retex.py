"""THE DROP - brings painted textures in once more over the ones that are there, with the settings that those have.

    tools\\td ue unreal/Python/td_ue_retex.py --tag "[TD retex]" --no-level --env "TD_TEX=export/Priya/Kit/T_Priya_Trousers_*.png@/Game/TheDrop/Characters/Priya/Kit"

TD_TEX: path or pattern under the project's folder, @, the folder in the game; several with semicolons. Names that the game does not know yet are left out, and so are the *_raw pictures.
"""
import glob
import os
import traceback

import unreal

TAG = "[TD retex]"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
eal = unreal.EditorAssetLibrary
KEEP = ("srgb", "compression_settings", "lod_group", "flip_green_channel", "never_stream", "mip_gen_settings", "max_texture_size", "filter")

try:
    for job in os.environ["TD_TEX"].split(";"):
        what, folder = job.split("@")
        for path in sorted(glob.glob(os.path.join(ROOT, what))):
            name = os.path.splitext(os.path.basename(path))[0]
            at = folder + "/" + name
            if name.endswith("_raw"):
                continue
            if not eal.does_asset_exist(at):
                unreal.log_warning("%s %s is not in the game" % (TAG, at))
                continue
            was = {k: eal.load_asset(at).get_editor_property(k) for k in KEEP}
            t = unreal.AssetImportTask()
            for k, v in (("filename", path), ("destination_path", folder), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
                t.set_editor_property(k, v)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
            x = eal.load_asset(at)
            for k, v in was.items():
                x.set_editor_property(k, v)
            eal.save_loaded_asset(x, False)
            unreal.log("%s %s: %d x %d" % (TAG, at, x.blueprint_get_size_x(), x.blueprint_get_size_y()))
    unreal.log(TAG + " done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()