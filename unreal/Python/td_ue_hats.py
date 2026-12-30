# Whoever goes down with him wears a helmet with a lamp: puts it on Dr Shah in the levels named in TD_LEVELS (comma) and saves them.
import os
import sys
import traceback
import unreal
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_UNDER_NO_RUN"] = "1"
import td_ue_underpavement as U  # noqa: E402
S, E = U.S, U.E
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
try:
    for path in os.environ.get("TD_LEVELS", "/Game/TheDrop/Maps/L_M2_StreetBelow,/Game/TheDrop/Maps/L_M2_UnderPavement,/Game/TheDrop/Maps/L_M2_OldLowBank").split(","):
        les.load_level(path)
        n = 0
        for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
            if isinstance(a, unreal.TDPerson) and a.get_actor_label() == "Priya" and a.get_outermost().get_name() == path:
                S.helmet(a)
                n += 1
        unreal.log("[TD hats] %s: %d, saved %s" % (path.rsplit("/", 1)[-1], n, n > 0 and les.save_current_level()))
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("[TD hats] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
