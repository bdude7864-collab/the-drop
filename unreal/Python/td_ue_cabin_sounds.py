# THE DROP - the sounds of mission 3.3 (tools/make_cabin_sounds.py, run it first) into /Game/TheDrop/Audio/Cabin, only those whose WAV has changed.
#   q.ue("unreal/Python/td_ue_cabin_sounds.py", tag="[TD cabin sounds]", who="lead")
import glob
import os

import unreal

TAG = "[TD cabin sounds]"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", "cabin")
DST = "/Game/TheDrop/Audio/Cabin"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []
for src in sorted(glob.glob(os.path.join(SRC, "S_TD_Cabin_*.wav"))):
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
    wave.set_editor_property("looping", name.rsplit("_", 1)[-1] in ("Birds", "River", "Reeds", "Channel", "Channel2", "Stove"))
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    done.append(name)
unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing new"))
unreal.SystemLibrary.quit_editor()
