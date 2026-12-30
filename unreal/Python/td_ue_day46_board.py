"""THE DROP - the notice board of the last mission, from blender/day46/td_day46_board.py.

  q.ue("unreal/Python/td_ue_day46_board.py", tag="[TD day46 board]", who="garage", timeout=600)          imports what is newer than its asset

It is done by td_ue_up45_props.py with another folder: SM_Day46_Board, T_Day46_Board_* and MI_Day46T_Board, nothing else in /Game/TheDrop/Props/Day46 is touched.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_up45_props as P  # noqa: E402

try:
    P.TAG, P.FOLDER, P.DEST, P.MINE = "[TD day46 board]", "day46", "/Game/TheDrop/Props/Day46", {"Board": ("Board",)}
    P.assets()
except Exception:  # noqa
    unreal.log_error("[TD day46 board] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
