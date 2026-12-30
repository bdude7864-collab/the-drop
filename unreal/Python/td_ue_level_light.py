"""THE DROP - sets the strength of single lamps in a finished level, without building the level anew. The script that makes the level has to say the same, or the next run of it undoes this.

    tools/td ue unreal/Python/td_ue_level_light.py --tag "[TD light]" --env TD_LEVEL=/Game/TheDrop/Maps/L_M1_DeadAir --env TD_LIGHTS=Flood_2_Light:2400

TD_LIGHTS: name in the outliner, colon, strength in the unit the lamp has; several with commas between them. Without TD_LIGHTS it lists the lamps.
"""
import os
import traceback

import unreal

TAG = "[TD light]"
LEVEL = os.environ.get("TD_LEVEL", "")
WANT = dict((s.split(":")[0], float(s.split(":")[1])) for s in os.environ.get("TD_LIGHTS", "").split(",") if ":" in s)

try:
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    assert LEVEL and levels.load_level(LEVEL), "cannot load " + LEVEL
    left = dict(WANT)
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.Light):
            continue
        c, name = a.get_component_by_class(unreal.LightComponent), a.get_actor_label()
        was = c.get_editor_property("intensity")
        if not WANT:
            unreal.log("%s %s: %.0f at %s" % (TAG, name, was, [round(v) for v in a.get_actor_location().to_tuple()]))
        elif name in left:
            a.modify()
            c.modify()
            c.set_editor_property("intensity", left[name])
            unreal.log("%s %s: %.0f, was %.0f" % (TAG, name, left.pop(name), was))
    if WANT and not left:
        unreal.log("%s saved %s" % (TAG, levels.save_current_level()))
    elif left:
        unreal.log_error("%s NOT saved: no lamp named %s" % (TAG, ", ".join(left)))
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
