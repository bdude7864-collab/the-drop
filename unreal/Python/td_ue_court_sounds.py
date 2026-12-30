# THE DROP - mission 1.3's stand-in sounds: imports export/audio/court/S_TD_*.wav (tools/make_court_sounds.py makes them)
# into /Game/TheDrop/Audio/Court. The gas hiss loops. Full editor, then it quits:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="C:/THE_DROP/unreal/Python/td_ue_court_sounds.py"
import os

import unreal

TAG = "[TD court sounds]"
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", "court"))
DST = "/Game/TheDrop/Audio/Court"
LOOPS = ("S_TD_Gas_Hiss",)
eal = unreal.EditorAssetLibrary

names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav"))
tasks = []
for name in names:
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, name + ".wav")), ("destination_path", DST), ("destination_name", name), ("replace_existing", True),
                 ("automated", True), ("save", False)):
        t.set_editor_property(k, v)
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
done = []
for name in names:
    path = DST + "/" + name
    if not eal.does_asset_exist(path):
        unreal.log_warning("%s %s did not import" % (TAG, name))
        continue
    w = eal.load_asset(path)
    w.set_editor_property("looping", name in LOOPS)
    eal.save_asset(path)
    done.append("%s %.1f s" % (name, w.get_editor_property("duration")))
unreal.log("%s %d of %d: %s" % (TAG, len(done), len(names), ", ".join(done)))
unreal.SystemLibrary.quit_editor()
