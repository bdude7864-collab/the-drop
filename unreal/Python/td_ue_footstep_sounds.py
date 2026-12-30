# THE DROP - imports the placeholder footsteps made by tools/make_footstep_sounds.py (run it first) into
# /Game/TheDrop/Audio/Footsteps, re-importing only the ones whose WAV changed.
#   py "C:/THE_DROP/unreal/Python/td_ue_footstep_sounds.py"
# The player's Footsteps component (UTDFootstepComponent) finds them by these names.
import os
import unreal

TAG = "[TD footsteps]"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio")
DST = "/Game/TheDrop/Audio/Footsteps"
NAMES = ["S_TD_Step_%s_%02d" % (kind, i) for kind in ("Walk", "Jog") for i in range(1, 7)]

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []
fresh = 0
for name in NAMES:
    src = os.path.join(SRC, name + ".wav")
    if not os.path.exists(src):
        unreal.log_warning("%s %s.wav is missing: run tools/make_footstep_sounds.py" % (TAG, name))
        continue
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = DST + "/" + name
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
        done.append(name)
        continue
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src)
    task.set_editor_property("destination_path", DST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    wave = eal.load_asset(path)
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    done.append(name)
    fresh += 1
unreal.log("%s %d of %d in %s (%d imported now)" % (TAG, len(done), len(NAMES), DST, fresh))
