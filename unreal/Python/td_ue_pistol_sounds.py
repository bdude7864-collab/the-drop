# THE DROP - imports the pistol sounds made by tools/make_pistol_sounds.py (run it first) into
# /Game/TheDrop/Audio/Pistol, re-importing only the ones whose WAV changed.
# Full editor (not a commandlet), then it quits:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="C:/THE_DROP/unreal/Python/td_ue_pistol_sounds.py"
import os
import unreal

TAG = "[TD pistol sounds]"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio")
DST = "/Game/TheDrop/Audio/Pistol"
SOUNDS = {"S_TD_Pistol_" + n: False for n in ("Shot", "Dry", "MagOut", "MagStart", "MagIn", "Slide", "MagDrop", "Draw")}   # name: loops

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []
for name, loops in SOUNDS.items():
    src = os.path.join(SRC, name + ".wav")
    if not os.path.exists(src):
        unreal.log_warning("%s %s.wav is missing: run tools/make_pistol_sounds.py" % (TAG, name))
        continue
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = DST + "/" + name
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
        done.append(name + " (up to date)")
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
    wave.set_editor_property("looping", loops)
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    done.append(name + (" (loops)" if loops else ""))
unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing imported"))
unreal.SystemLibrary.quit_editor()
