# THE DROP - imports Eli's frightened breath (tools/make_breath_sounds.py makes the WAV) as /Game/TheDrop/Audio/Body/S_TD_Eli_BreathScared, a loop.
# Full editor (not a commandlet), then it quits:   q.ue("unreal/Python/td_ue_breath_sound.py", tag="[TD breath]", who="lead", level=False)
import os
import unreal

NAME, DST = "S_TD_Eli_BreathScared", "/Game/TheDrop/Audio/Body"
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", NAME + ".wav"))
eal = unreal.EditorAssetLibrary
try:
    task = unreal.AssetImportTask()
    for k, v in (("filename", SRC), ("destination_path", DST), ("destination_name", NAME), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    wave = eal.load_asset(DST + "/" + NAME)
    wave.set_editor_property("looping", True)
    unreal.log("[TD breath] %s: %.2f s, saved %s" % (NAME, wave.get_editor_property("duration"), eal.save_asset(DST + "/" + NAME)))
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("[TD breath] FAILED: %s" % e)
finally:
    unreal.SystemLibrary.quit_editor()
