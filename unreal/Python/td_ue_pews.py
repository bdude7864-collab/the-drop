"""THE DROP - the chapel's benches in the levels that have the chapel (2.4, 2.5 and 4.5; TD_PEWS=L_M2_BadAir does only that one): their models exist (SM_Under24_Pew_A, _B), but the level script asked for a name that does not. Only the benches change."""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_LOWBANK_NO_RUN"] = "1"
import td_ue_oldlowbank as K  # noqa: E402

TAG = "[TD pews]"
PLACES = ((24.45, -35.5, 0.0), (24.42, -36.75, 1.2), (24.50, -38.0, -0.8), (27.86, -35.45, 0.6), (27.90, -36.8, -1.5), (27.95, -38.0, 7.0))
try:
    for level in os.environ.get("TD_PEWS", "L_M2_OldLowBank,L_M2_BadAir,L_M4_OldStreet").split(","):
        K.LEVEL = K.S.LEVEL = K.C.LEVEL = K.E.LEVEL = K.S.B.LEVEL = "/Game/TheDrop/Maps/" + level
        if not K.les.load_level(K.LEVEL):
            raise RuntimeError("could not load " + K.LEVEL)
        old = [a for a in K.eas.get_all_level_actors() if str(a.get_actor_label()).startswith("Pew_")]
        folder = str(old[0].get_folder_path()) if old else K.THINGS
        for a in old:
            K.eas.destroy_actor(a)
        for i, (s, q, w) in enumerate(PLACES):
            a = K.put("Pew_A" if i % 2 == 0 else "Pew_B", "Pew_%d" % i, K.low(s, q, K.DOWN), yaw=180.0 + w)
            if a is None:
                raise RuntimeError("no model for the benches")
            a.set_folder_path(folder)
        unreal.log("%s %s: %d pieces out, 6 benches in (%s), saved %s" % (TAG, level, len(old), folder, K.les.save_current_level()))
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
