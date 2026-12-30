# THE DROP - the sounds of mission 4.4 (tools/make_storm44_sounds.py, run it first) into /Game/TheDrop/Audio/Storm44, only those whose WAV has changed.
#   q.ue("unreal/Python/td_ue_storm44_sounds.py", tag="[TD storm44 sounds]", who="lead")
import glob
import os

import unreal

TAG = "[TD storm44 sounds]"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", "storm44")
DST = "/Game/TheDrop/Audio/Storm44"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []
for src in sorted(glob.glob(os.path.join(SRC, "S_TD_Storm44_*.wav"))):
    src = os.path.normpath(src)
    name = os.path.splitext(os.path.basename(src))[0]
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = DST + "/" + name
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
        continue
    task = unreal.AssetImportTask()
    for k, v in dict(filename=src, destination_path=DST, destination_name=name, replace_existing=True, automated=True, save=False).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    wave = eal.load_asset(path)
    wave.set_editor_property("looping", name.rsplit("_", 1)[-1] in ("Lake", "Deep", "Rush", "Hum", "Burn", "Flood"))
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    done.append(name)
unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing new"))
unreal.SystemLibrary.quit_editor()
