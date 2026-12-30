# THE DROP - imports the cutscene's sounds (tools/make_cut_sounds.py makes the WAVs) into /Game/TheDrop/Audio/Cut.
#   q.ue("unreal/Python/td_ue_cut_sounds.py", tag="[TD cut sounds]", who="lead", level=False)
import glob
import os
import unreal

DST = "/Game/TheDrop/Audio/Cut"
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio"))
eal = unreal.EditorAssetLibrary
done = []
try:
    for path in sorted(glob.glob(os.path.join(SRC, "S_TD_Cut_*.wav"))):
        name = os.path.splitext(os.path.basename(path))[0]
        task = unreal.AssetImportTask()
        for k, v in (("filename", path), ("destination_path", DST), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
            task.set_editor_property(k, v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        wave = eal.load_asset(DST + "/" + name)
        done.append("%s %.1f s %s" % (name[9:], wave.get_editor_property("duration"), eal.save_asset(DST + "/" + name)))
    unreal.log("[TD cut sounds] " + ", ".join(done))
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("[TD cut sounds] FAILED: %s" % e)
finally:
    unreal.SystemLibrary.quit_editor()
