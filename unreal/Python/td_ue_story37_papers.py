# THE DROP - pictures of mission 3.7 into /Game/TheDrop/Props/Story37/Textures: the three sheets (tools/make_story37_papers.py) and what the telly shows (tools/make_story37_telly.py).
#   q.ue("unreal/Python/td_ue_story37_papers.py", tag="[TD story37 papers]", who="lead", level=False)
import os

import unreal

SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "export", "story37"))
DST = "/Game/TheDrop/Props/Story37/Textures"
eal = unreal.EditorAssetLibrary
TV = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith("T_Story37_Tv_") and f.endswith(".png"))
for name in ["T_Story37_Names", "T_Story37_Gauge", "T_Story37_Slate"] + TV:
    task = unreal.AssetImportTask()
    for k, v in dict(filename=os.path.join(SRC, name + ".png"), destination_path=DST, destination_name=name, replace_existing=True, automated=True, save=False).items():
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = eal.load_asset(DST + "/" + name)
    t.set_editor_property("srgb", True)
    t.set_editor_property("power_of_two_mode", unreal.TexturePowerOfTwoSetting.STRETCH_TO_SQUARE if hasattr(unreal.TexturePowerOfTwoSetting, "STRETCH_TO_SQUARE") else unreal.TexturePowerOfTwoSetting.NONE)
    eal.save_asset(DST + "/" + name)
    unreal.log("[TD story37 papers] %s: %s x %s" % (name, t.blueprint_get_size_x(), t.blueprint_get_size_y()))
unreal.log("[TD story37 papers] done")
unreal.SystemLibrary.quit_editor()
