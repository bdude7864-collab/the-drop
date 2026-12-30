"""THE DROP - mission 3.7 "The Story Breaks": what lies on the table in the crypt and what stands at the stall, see unreal/Setup/SPEC_M37_TheStoryBreaks.md.
python3 blender/story37/td_story37_gear.py [Core Telly Sheet1 Sheet2 Sheet3 RopeEnd Camera Letter Cup]          writes export/story37/SM_Story37_*.fbx and T_Story37_*.png

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here. The workbench is blender/garage/td_garage_lib.py, the kit
blender/below22/td_below22_kit.py. td_story37_paper.py has the sheets, the letter and the cup, td_story37_telly.py the set, td_story37_core.py the core, td_story37_rope.py the cut end of the haul line, td_story37_camera.py the camera.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "story37")))
os.environ["TD_KIT_PREFIX"] = "Story37"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

GROUPS, SLOTS = {}, {}
for part in ("core", "telly", "paper", "rope", "camera", "veg", "awning", "list", "mast"):
    if os.path.exists(os.path.join(HERE, "td_story37_%s.py" % part)):
        mod = __import__("td_story37_" + part)
        GROUPS.update(mod.GROUPS)
        SLOTS.update(getattr(mod, "SLOTS", {}))
K.SLOTS.clear()
K.SLOTS.update(SLOTS)
K.TILES.clear()


def main():
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        keep = G.pack
        if len(GROUPS[g]) > 6:                                       # a page that lies in its texture as it is: this says where
            G.pack = GROUPS[g][6]
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        G.pack = keep
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        K.save(A, g)
        own = np.isin(A.isl, [k for k, i in enumerate(M.isl) if i["part"] == "screen"])
        if own.any():                                                # the picture of the telly is not ours: its glass is measured from corner to corner
            A.uv[own] = np.concatenate([i["UV"] for i in M.isl if i["part"] == "screen"])
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M


if __name__ == "__main__":
    main()
