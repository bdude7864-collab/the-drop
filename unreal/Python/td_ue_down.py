"""THE DROP - what lies under a place in a level: every surface on a straight line down, with the thing it belongs to. Changes nothing.

  q.ue("unreal/Python/td_ue_down.py", tag="[TD down]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M2_StreetBelow", "TD_AT": "x,y;x,y", "TD_FROM": "-8500", "TD_TO": "-12500"})
"""
import os

import unreal

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ["TD_LEVEL"])
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
top, end = float(os.environ.get("TD_FROM", "-8500")), float(os.environ.get("TD_TO", "-12500"))
for at in os.environ["TD_AT"].split(";"):
    x, y = [float(v) for v in at.split(",")]
    unreal.log("[TD down] at %.0f %.0f" % (x, y))
    z, seen = top, []
    for _ in range(40):
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z), unreal.Vector(x, y, end), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if hit is None:
            break
        t = hit.to_tuple()
        a = next((v for v in t if isinstance(v, unreal.Actor)), None)
        p = t[4] if isinstance(t[4], unreal.Vector) else t[5]
        seen.append("%.0f %s" % (p.z, a.get_actor_label() if a else "?"))
        z = p.z - 2.0
    unreal.log("[TD down]   " + "; ".join(seen))
unreal.log("[TD down] done")
