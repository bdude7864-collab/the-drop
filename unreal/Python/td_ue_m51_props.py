"""THE DROP - mission 5.1's things into the project: the chair, the stake and the clipboard of blender/m51/td_m51_props.py, and what two people do with them (blender/m51/td_m51_loops.py).

  tools\\td ue unreal/Python/td_ue_m51_props.py --tag "[TD m51 props]" --no-level [--env TD_ONLY=props | loops]

The things go to /Game/TheDrop/Props/First51 by td_ue_up45_props.py, what is newer than its asset; the loops beside the other loops of Theo and Lena."""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_people as W  # noqa: E402
import td_ue_up45_props as P  # noqa: E402

ONLY = [x for x in os.environ.get("TD_ONLY", "").split(",") if x]
CHARS = "/Game/TheDrop/Characters/"
try:
    if not ONLY or "props" in ONLY:
        P.TAG, P.FOLDER, P.DEST, P.MINE = "[TD m51 props]", "first51", "/Game/TheDrop/Props/First51", {n: (n,) for n in ("Chair", "Stake", "Clipboard")}
        P.assets()
    if not ONLY or "loops" in ONLY:
        W.stand(CHARS + "Theo/Kit", os.path.join(W.ROOT, "export", "Theo", "Cave", "AS_TD_Theo_Chair.fbx"), "AS_TD_Theo_Chair")
        W.stand(CHARS + "Lena/Kit", os.path.join(W.ROOT, "export", "Lena", "Kit", "AS_TD_Lena_Form.fbx"), "AS_TD_Lena_Form")
except Exception:  # noqa
    unreal.log_error("[TD m51 props] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()