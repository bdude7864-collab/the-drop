"""THE DROP - who floats and who has sunk in: every person of the levels named in TD_FEET (separated by commas; empty: all of the missions), with what is really under the feet, as a line down through whatever can be stood on.
Says only who is more than 4 cm off, unless TD_FEET_ALL=1. Nothing is saved, but for TD_FEET_SET."""
import os
import traceback

import unreal

TAG = "[TD feet]"
L, V = unreal.SystemLibrary, unreal.Vector
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
every = os.environ.get("TD_FEET_ALL") == "1"
SET = [n.strip() for n in os.environ.get("TD_FEET_SET", "").split(",") if n.strip()]     # level:person, who is to be put down


def names():
    want = [n.strip() for n in os.environ.get("TD_FEET", "").split(",") if n.strip()]
    if want:
        return want
    return sorted(p.split(".")[0].rsplit("/", 1)[-1] for p in unreal.EditorAssetLibrary.list_assets("/Game/TheDrop/Maps", recursive=False) if p.rsplit("/", 1)[-1].startswith("L_M"))


def main():
    for n in names():
        if not les.load_level("/Game/TheDrop/Maps/" + n):
            unreal.log_warning("%s %s could not be loaded" % (TAG, n))
            continue
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        people = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.TDPerson)]
        off = moved = 0
        for a in people:
            p = a.get_actor_location()
            foot = p.z - 90.0
            h = L.line_trace_single(world, V(p.x, p.y, foot + 75.0), V(p.x, p.y, foot - 600.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, people, unreal.DrawDebugTrace.NONE, True)
            t = h.to_tuple() if h is not None else None
            gap = foot - t[4].z if t is not None and t[0] else None
            if gap is None or abs(gap) > 4.0:
                off += 1
            if gap is not None and "%s:%s" % (n, a.get_actor_label()) in SET:
                a.set_actor_location(V(p.x, p.y, p.z - gap), False, False)
                moved += 1
            if every or gap is None or abs(gap) > 4.0:
                kit = a.get_editor_property("kit")
                unreal.log("%s %s: %s %s, on %s; kit %s, %s" % (TAG, n, a.get_actor_label(), "over nothing" if gap is None else "%.0f cm %s" % (abs(gap), "over the ground" if gap > 0 else "in the ground"),
                                                               t[9].get_actor_label() if t is not None and t[0] and t[9] else "-", kit.get_name() if kit else "none", a.get_folder_path()))
        unreal.log("%s %s: %d people, %d off%s" % (TAG, n, len(people), off, ", %d put down, saved %s" % (moved, les.save_current_level()) if moved else ""))


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
