"""THE DROP - the whole of td_ue_fronts.py: materials, changed meshes, the city's meshes and the placement. It is here only because
jobs in the queue were started under this name; use td_ue_fronts.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("TD_FRONTS_ONLY", None)
import td_ue_fronts  # noqa: E402,F401  (it runs on import)
