"""THE DROP - a small level to look at the rock of mission 4.2 in: every piece of the passage, the bank and the shore stand at its origin, and nothing else. It is not part of the game and is not committed.

  q.ue("unreal/Python/td_ue_sump42_dev.py", tag="[TD sump42dev]", who="garage")          makes /Game/TheDrop/Dev/L_Dev_Sump42 anew
"""
import traceback

import unreal

TAG, LEVEL, HOME = "[TD sump42dev]", "/Game/TheDrop/Dev/L_Dev_Sump42", "/Game/TheDrop/Props/Sump42/SM_Sump42_"
eal, les, eas = unreal.EditorAssetLibrary, unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
try:
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
    else:
        les.new_level(LEVEL)
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor):
            eas.destroy_actor(a)
    n = 0
    for k in ["Rock_%02d" % i for i in range(12)] + ["Bank", "Shore"]:
        if not eal.does_asset_exist(HOME + k):
            continue
        a = eas.spawn_actor_from_object(eal.load_asset(HOME + k), unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0))
        a.set_actor_label("SM_Sump42_" + k)
        n += 1
    les.save_current_level()
    unreal.log("%s %d pieces stand in %s" % (TAG, n, LEVEL))
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
