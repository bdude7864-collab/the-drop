"""THE DROP - what stops somebody who walks from one place to another, asked of the level in the editor, without a game.

TD_PROBE: "<level name>|<module with the frame>|s,q,u;s,q,u;..." The frame is a script of a level with low(s, q, u) in metres (its _NO_RUN variable is set here); without a module the numbers are metres in the world.
It goes along the way in steps of 4 cm as the walker does: straight on, else up by at most 45 cm, on, and down again; and says what it meets where it cannot. Nothing is saved.
"""
import importlib
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
TAG = "[TD probe]"
HALF, RADIUS, STEP, UP = float(os.environ.get("TD_PROBE_HALF", "90")), float(os.environ.get("TD_PROBE_RADIUS", "34")), 4.0, 45.0
L = unreal.SystemLibrary
V = unreal.Vector


def log(m):
    unreal.log("%s %s" % (TAG, m))


def sweep(world, a, b, shrink=0.0):
    r = L.capsule_trace_single_by_profile(world, a, b, RADIUS - shrink, HALF - shrink, "Pawn", False, [], unreal.DrawDebugTrace.NONE, True)
    if r is None:
        return None
    t = r.to_tuple()
    return t if t[0] else None


def says(t):
    actor, part = t[9], t[10]
    return "%s / %s, at %s, face %s%s" % (actor.get_actor_label() if actor else "?", part.get_name() if part else "?", "(%.0f, %.0f, %.0f)" % (t[5].x, t[5].y, t[5].z), "(%.2f, %.2f, %.2f)" % (t[7].x, t[7].y, t[7].z), ", inside it" if t[1] else "")


def ground(world, p, up=60.0, down=400.0):
    t = sweep(world, V(p.x, p.y, p.z + HALF + up), V(p.x, p.y, p.z + HALF - down), 1.0)
    return None if t is None or t[1] else V(p.x, p.y, t[4].z - HALF + 1.0)


def way(world, points, name):
    at = ground(world, points[0]) or points[0]
    log("%s: begins at (%.0f, %.0f, %.0f)" % (name, at.x, at.y, at.z))
    stuck = 0
    for goal in points[1:]:
        for _ in range(4000):
            flat = V(goal.x - at.x, goal.y - at.y, 0.0)
            left = flat.length()
            if left < STEP:
                break
            on = flat * (STEP / left)
            c = V(at.x, at.y, at.z + HALF + 1.5)
            t = sweep(world, c, c + on, 0.5)
            if t is None:
                nxt = V(at.x + on.x, at.y + on.y, at.z)
                at = ground(world, nxt, 1.5) or nxt
                continue
            # up as far as there is room, on, and down
            head = sweep(world, c, c + V(0.0, 0.0, UP), 0.5)
            room = UP if head is None else max(0.0, head[4].z - c.z - 0.5)
            high = c + V(0.0, 0.0, room)
            over = sweep(world, high, high + on, 0.5)
            if over is None:
                nxt = V(at.x + on.x, at.y + on.y, at.z + room)
                at = ground(world, nxt, 0.5) or nxt
                continue
            stuck += 1
            log("%s: STOPPED at (%.0f, %.0f, %.0f), %.2f m from the goal; %.0f cm of room to step up" % (name, at.x, at.y, at.z, left / 100.0, room))
            log("   before him: %s" % says(t))
            if head is not None:
                log("   over him:   %s" % says(head))
            log("   higher up:  %s" % says(over))
            if stuck > 6:
                return
            # carry him 30 cm on, so that the rest of the way is asked too
            nxt = V(at.x + on.x * 8.0, at.y + on.y * 8.0, at.z + 25.0)
            at = ground(world, nxt, 80.0) or nxt
    log("%s: %s at (%.0f, %.0f, %.0f)" % (name, "arrives, stopped %d times" % stuck if stuck else "walks through", at.x, at.y, at.z))


def main():
    try:
        level, module, line = (os.environ.get("TD_PROBE", "") + "||").split("|")[:3]
        if module:
            for k in ("TD_UP_NO_RUN", "TD_LOWBANK_NO_RUN", "TD_DAY_NO_RUN", "TD_LAKE_NO_RUN", "TD_STORM_NO_RUN", "TD_SUMP_NO_RUN"):
                os.environ[k] = "1"
            frame = importlib.import_module(module)
            low = getattr(frame, "low", None) or (lambda s, q, u=0.0: frame.at(s, q, u))
        else:
            low = lambda s, q, u=0.0: (100.0 * s, 100.0 * q, 100.0 * u)
        path = level if level.startswith("/") else "/Game/TheDrop/Maps/" + level
        if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path):
            raise RuntimeError("could not load " + path)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if module and hasattr(frame, "settle"):
            frame.settle()                                             # its origin is wherever this finds it
        points = [V(*low(*[float(x) for x in p.split(",")])) for p in line.split(";") if p]
        way(world, points, "there")
        way(world, points[::-1], "and back")
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


main()
