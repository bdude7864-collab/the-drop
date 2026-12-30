"""THE DROP - boxes nobody sees right behind the wall of the hole. Its tiles overlap like scales, and where rubble lies against them a man can haul himself up at a
seam, get behind the wall and out of the world. td_ue_walkmap.py finds such places.

  q.ue("unreal/Python/td_ue_ring.py", tag="[TD ring]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M1_Bus41", "TD_MARK": "TD_M14", "TD_Z": "-6500,-5250",
       "TD_SKIP": "123.5,6.5"})

The level scripts call ring() themselves, so that the boxes come back when a level is built again.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
MID = (7930.0, -3126.0)                      # the hole's middle, cm
V, SL = unreal.Vector, unreal.SystemLibrary


def ring(E, tag, bottom, top, folder="Ring", n=96, high=420.0, skip=None):
    """Rows of boxes from bottom to top (cm), each where the wall stands at its height. skip: (degrees, half width) where none may stand, the way of the ropes."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    rest = [a for a in eas.get_all_level_actors() if not a.get_actor_label().startswith("Hole_Wall_")]
    rows = max(1, int(math.ceil((top - bottom) / high)))
    way = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
    made, lost, seen = 0, 0, []
    for r in range(rows):
        z = bottom + (r + 0.5) * high
        far = []
        for c, s in way:
            d = []
            for up in (-170.0, -85.0, 0.0, 85.0, 170.0):
                h = SL.sphere_trace_single_by_profile(world, V(MID[0] + c * 1900.0, MID[1] + s * 1900.0, z + up), V(MID[0] + c * 3400.0, MID[1] + s * 3400.0, z + up), 14.0, "Pawn", False, rest,
                                                      unreal.DrawDebugTrace.NONE, True)
                if h:
                    p = h.to_tuple()[4]
                    d.append(math.hypot(p.x - MID[0], p.y - MID[1]))
            far.append(sorted(d))
        for k, (c, s) in enumerate(way):
            if skip and abs((360.0 * k / n - skip[0] + 180.0) % 360.0 - 180.0) < skip[1]:
                continue
            near = sorted(v for j in (-1, 0, 1) for v in far[(k + j) % n])
            if not near:
                lost += 1
                continue
            d = near[int(0.85 * (len(near) - 1))]
            seen.append(d)
            a = E.mesh("/Engine/BasicShapes/Cube", "Ring_%d_%02d" % (r, k), (MID[0] + c * (d + 45.0), MID[1] + s * (d + 45.0), z), 360.0 * k / n, folder, scale=(0.6, 2.3, high / 100.0 + 0.1))
            a.set_actor_hidden_in_game(True)
            q = a.get_component_by_class(unreal.StaticMeshComponent)
            q.set_collision_profile_name("InvisibleWall")
            for name, v in (("cast_shadow", False), ("affect_distance_field_lighting", False), ("affect_dynamic_indirect_lighting", False), ("visible_in_ray_tracing", False)):
                q.set_editor_property(name, v)
            made += 1
    unreal.log("%s ring: %d boxes in %d rows, the wall is %.1f to %.1f m from the middle, %d places without a wall" % (tag, made, rows, min(seen or [0]) / 100.0, max(seen or [0]) / 100.0, lost))
    return made


def main():
    os.environ["TD_EDGE_NO_RUN"] = "1"
    import td_ue_edge as E
    TAG = "[TD ring]"
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(os.environ["TD_LEVEL"])
    old = [a for a in eas.get_all_level_actors() if a.get_actor_label().startswith("Ring_")]
    for a in old:
        eas.destroy_actor(a)
    E.LEVEL = os.environ["TD_LEVEL"]
    E.MARK = os.environ["TD_MARK"]                    # of the script that built the level, so that it takes them out before it builds again
    bottom, top = (float(v) for v in os.environ["TD_Z"].split(","))
    skip = tuple(float(v) for v in os.environ["TD_SKIP"].split(",")) if os.environ.get("TD_SKIP") else None
    ring(E, TAG, bottom, top, skip=skip)
    unreal.log("%s %s: %d old ones out, mark %s, saved %s" % (TAG, os.environ["TD_LEVEL"].rsplit("/", 1)[-1], len(old), E.MARK, les.save_current_level()))


if os.environ.get("TD_LEVEL") and os.environ.get("TD_Z"):
    try:
        main()
    except Exception as e:  # noqa: BLE001
        unreal.log_error("[TD ring] FAILED: %s\n%s" % (e, traceback.format_exc()))
