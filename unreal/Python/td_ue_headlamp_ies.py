"""THE DROP - the head lamp's light profile: export/Gear/TD_HeadLamp.ies -> /Game/TheDrop/Gear/IES_TD_HeadLamp.

A tight hot spot (half brightness at about 5 degrees), a soft middle, a dim flood that is gone by 66 degrees and the faint
ring every reflector throws, instead of an even disc with a hard edge. UTDHeadLampComponent puts it on the white beam. The
profile is normalised to its peak: for L lumens the peak is L * 6.4 candela. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_headlamp_ies.py -unattended
"""
import os

import unreal

TAG = "[TD lamp profile]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
try:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(ROOT, "export", "Gear", "TD_HeadLamp.ies")
    t.destination_path = "/Game/TheDrop/Gear"
    t.destination_name = "IES_TD_HeadLamp"
    t.replace_existing = True
    t.automated = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    a = unreal.EditorAssetLibrary.load_asset("/Game/TheDrop/Gear/IES_TD_HeadLamp")
    unreal.log("%s %s: %s" % (TAG, a.get_name() if a else "import FAILED", a.get_class().get_name() if a else "nothing"))
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("%s FAILED: %s" % (TAG, e))
finally:
    unreal.SystemLibrary.quit_editor()
