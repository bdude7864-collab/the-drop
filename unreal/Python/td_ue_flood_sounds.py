# THE DROP - the sounds of mission 2.6 (tools/make_flood_sounds.py, run it first) into /Game/TheDrop/Audio/Flood, only those whose WAV has changed.
#   q.ue("unreal/Python/td_ue_flood_sounds.py", tag="[TD flood sounds]", who="lead")
import glob
import os

import unreal

TAG = "[TD flood sounds]"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", "flood")
DST = "/Game/TheDrop/Audio/Flood"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []
for src in sorted(glob.glob(os.path.join(SRC, "S_TD_Flood_*.wav"))):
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
    wave.set_editor_property("looping", name.rsplit("_", 1)[-1] in ("Drip", "Trickle", "Wind", "Low", "Rush", "Lap", "River"))
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    done.append(name)
unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing new"))
unreal.SystemLibrary.quit_editor()
