"""THE DROP - put Layer 2's later additions into the saved level without rebuilding it (td_ue_dalton.py places them
on a rebuild): the debris slopes (World/TDSlideZone, every "slide" in export/L2/TD_L2_Dalton_layout.json, with the
trickle they shed first, export/audio/S_TD_L2_Trickle.wav from tools/synth/td_l2_slide_sounds.py) and Camp 1 (Camp/TDCamp,
the "camp" actors). Each run replaces what an earlier run placed. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_dalton_place.py -unattended
"""
import json
import os
import sys

import unreal

os.environ["TD_UE_IMPORT_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_import as tdi  # noqa: E402

TAG = "[TD dalton place]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
LAYOUT = os.path.join(ROOT, "export", "L2", "TD_L2_Dalton_layout.json")
WAV = os.path.join(ROOT, "export", "audio", "S_TD_L2_Trickle.wav")
AUDIO_DIR = "/Game/TheDrop/Audio/L2"
LEVEL = tdi.MAPS_DIR + "/L_L2_DaltonStreet"
eal = unreal.EditorAssetLibrary


def main():
    task = unreal.AssetImportTask()
    task.filename = WAV
    task.destination_path = AUDIO_DIR
    task.destination_name = "S_TD_L2_Trickle"
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    sound = eal.does_asset_exist(AUDIO_DIR + "/S_TD_L2_Trickle")
    with open(LAYOUT) as fh:
        L = json.load(fh)
    slides = [a for a in L["actors"] if a.get("kind") == "slide"]
    camps = [a for a in L["actors"] if a.get("kind") == "camp"]
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    names = {a["name"] for a in slides + camps}
    old = [a for a in acts.get_all_level_actors() if a.get_actor_label() in names]
    if old:
        acts.destroy_actors(old)
    b = tdi.LevelBuilder()
    made = []
    for item in slides:
        q = item["quat"]
        r = unreal.Quat(q[0], q[1], q[2], q[3]).rotator()
        a = b.spawn_class(unreal.TDSlideZone, item["name"], tuple(item["loc_cm"]), (r.roll, r.pitch, r.yaw), "L2/Hazards")
        tdi._set(a, "trigger_half_extent", unreal.Vector(*item["half_cm"]), "slide")
        made.append("%s at %s yaw %.0f" % (item["name"], ", ".join("%.0f" % v for v in item["loc_cm"]), r.yaw))
    for item in camps:
        q = item["quat"]
        r = unreal.Quat(q[0], q[1], q[2], q[3]).rotator()
        loc = item["loc_cm"]
        a = b.spawn_class(unreal.TDCamp, item["name"], (loc[0], loc[1], loc[2] + 2.0), (r.roll, r.pitch, r.yaw), "L2/Camps")
        tdi._set(a, "camp_name", unreal.Text(item["display"]), "camp")
        tdi._set(a, "with_bench", True, "camp")
        made.append("%s at %s yaw %.0f" % (item["name"], ", ".join("%.0f" % v for v in loc), r.yaw))
    ok = les.save_current_level()
    unreal.log("%s trickle sound %s; replaced %d; placed %s; saved %s" % (TAG, "imported" if sound else "MISSING", len(old), "; ".join(made), ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
