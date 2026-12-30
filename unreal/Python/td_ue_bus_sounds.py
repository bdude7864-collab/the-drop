"""THE DROP - mission 1.4's sounds: imports export/audio/bus/S_TD_*.wav (tools/make_bus_sounds.py makes them) into /Game/TheDrop/Audio/Bus.
The scraping of the stretcher and the hum of the tubes loop. Full editor, then it quits:
    q.ue("unreal/Python/td_ue_bus_sounds.py", tag="[TD bus sounds]", who="...", level=False)
"""
import os

import unreal

TAG = "[TD bus sounds]"
SET = os.environ.get("TD_SOUNDS", "bus")                                  # shop: mission 1.7's, from tools/make_shop_sounds.py; cordon: 1.8's, from make_cordon_sounds.py
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "audio", SET))
DST = "/Game/TheDrop/Audio/" + SET.capitalize()
LOOPS = ("S_TD_Haul_Scrape", "S_TD_Bus_Hum", "S_TD_Shop_Winch", "S_TD_Cordon_Van")
eal = unreal.EditorAssetLibrary

ONLY = [n for n in os.environ.get("TD_ONLY", "").split(",") if n]      # with commas: just these
names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav") and (not ONLY or f[:-4] in ONLY))
tasks = []
for name in names:
    t = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, name + ".wav")), ("destination_path", DST), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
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
