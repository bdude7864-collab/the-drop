"""THE DROP - what is in the way? Sweeps the player's capsule from one place to another in a level and names what stops it.

  q.ue("unreal/Python/td_ue_blocks.py", tag="[TD blocks]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M2_Permit", "TD_SWEEPS": "x,y,z>x,y,z;.."}, timeout=300)

z is where his feet are (cm). Each sweep is made at walking height, and again 45 cm higher, as td_ue_walkmap.py tries a step.
"""
import os

import unreal

try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ["TD_LEVEL"])
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for k in os.environ["TD_SWEEPS"].split(";"):
        a, b = ([float(x) for x in p.split(",")] for p in k.split(">"))
        for up in (4.0, 45.0):
            hit = unreal.SystemLibrary.capsule_trace_single_by_profile(w, unreal.Vector(a[0], a[1], a[2] + 92.0 + up), unreal.Vector(b[0], b[1], b[2] + 92.0 + up), 34.0, 88.0, "Pawn", False, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit is not None else None
            if t and t[0]:
                who = t[9]
                unreal.log("[TD blocks] %s +%d: stopped at %s by %s (%s)" % (k, up, [round(x) for x in (t[4].x, t[4].y, t[4].z)], who.get_actor_label() if who else None, t[10].get_name() if t[10] else None))
            else:
                unreal.log("[TD blocks] %s +%d: free" % (k, up))
except Exception as e:  # noqa
    unreal.log_error("[TD blocks] FAILED: %s" % e)
finally:
    unreal.SystemLibrary.quit_editor()
