"""THE DROP - give Layer 2's flooded hollow its own water (M_L2_Water: near-black, with drifts of limestone dust lying on
it) in the saved level, without a rebuild (td_ue_dalton.py does the same on a rebuild). Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_dalton_water.py -unattended
"""
import os
import sys

import unreal

os.environ["TD_UE_DALTON_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_dalton as tdd  # noqa: E402

TAG = "[TD dalton water]"


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(tdd.LEVEL):
        raise RuntimeError("could not load " + tdd.LEVEL)
    mat = tdd.water_material()
    hit = [a for a in acts.get_all_level_actors() if a.get_actor_label() == "Dalton_Water"]
    for a in hit:
        a.get_component_by_class(unreal.StaticMeshComponent).set_material(0, mat)
    ok = les.save_current_level()
    unreal.log("%s %s on %d actor(s); saved %s" % (TAG, mat.get_name(), len(hit), ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
