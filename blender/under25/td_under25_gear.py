"""THE DROP - the gear of mission 2.5 (Bad Air), part B of unreal/Setup/SPEC_M25_BadAir.md: the blower and its duct, the candle stubs, the survey bolts, and what somebody has left in the niche.
python3 blender/under25/td_under25_gear.py [Fan Duct Stub ...]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y, the way the air blows and the side one looks at, is -y here. The workbench is
blender/garage/td_garage_lib.py, the kit blender/below22/td_below22_kit.py. The rock and the timber beside it (td_under25_drift.py) are another hand's; these textures are called T_Under25G_*.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under25")))
os.environ["TD_KIT_PREFIX"] = "Under25G"
for d in ("below22", "under23", "under24"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS = {}
for part in ("air", "left"):
    if os.path.exists(os.path.join(HERE, "td_under25_%s.py" % part)):
        GROUPS.update(__import__("td_under25_" + part).GROUPS)
K.SLOTS.clear()
K.TILES.clear()

if __name__ == "__main__":
    for g in sys.argv[1:] or [*GROUPS, "GasLine"]:
        if g == "GasLine":                                           # no mesh: a decal
            __import__("td_under25_left").gas_line()
            continue
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        clear = (A.a < 0.999).any()
        A.a = np.clip(A.a, 0.0, 1.0)
        K.save(A, g, alpha=clear)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M
