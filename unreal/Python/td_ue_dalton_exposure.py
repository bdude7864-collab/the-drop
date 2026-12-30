"""THE DROP - add Layer 2's exposure volume to the saved level, without rebuilding it (td_ue_dalton.py does it on a
rebuild). The level is dark but for the camp's two work lights: meter on the brightest part of the frame, as an eye
does when it looks at a light, so the lit ground isn't burnt white. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_dalton_exposure.py -unattended
"""
import os
import sys

import unreal

os.environ["TD_UE_IMPORT_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_import as tdi  # noqa: E402

TAG = "[TD dalton exposure]"
LEVEL = tdi.MAPS_DIR + "/L_L2_DaltonStreet"
EXPOSURE = {"low": 70.0, "high": 97.0, "bias": -0.3}      # keep in step with td_ue_dalton.py


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    old = [a for a in acts.get_all_level_actors() if a.get_actor_label() == "L2_Exposure"]
    if old:
        acts.destroy_actors(old)
    b = tdi.LevelBuilder()
    v = b.spawn_class(unreal.PostProcessVolume, "L2_Exposure", (0.0, 0.0, -9000.0), folder="Lighting")
    tdi._set(v, "unbound", True, "exposure")
    s = v.get_editor_property("settings")
    for k, val in (("override_auto_exposure_low_percent", True), ("auto_exposure_low_percent", EXPOSURE["low"]),
                   ("override_auto_exposure_high_percent", True), ("auto_exposure_high_percent", EXPOSURE["high"]),
                   ("override_auto_exposure_bias", True), ("auto_exposure_bias", EXPOSURE["bias"])):
        tdi._set(s, k, val, "exposure settings")
    v.set_editor_property("settings", s)
    ok = les.save_current_level()
    s = v.get_editor_property("settings")
    unreal.log("%s %s: replaced %d, low %.0f%%, high %.0f%%, bias %.1f, unbound %s, saved %s" % (
        TAG, LEVEL, len(old), s.get_editor_property("auto_exposure_low_percent"), s.get_editor_property("auto_exposure_high_percent"),
        s.get_editor_property("auto_exposure_bias"), v.get_editor_property("unbound"), ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
