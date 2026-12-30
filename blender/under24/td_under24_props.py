"""THE DROP - what stands and lies in Old Low Bank (mission 2.4): the inspector's papers, the pit office and its furniture, the lamp room's boards, the chapel's rail and pews.
python3 blender/under24/td_under24_props.py [Blotter ReportA ReportB Rail Office Desk ...]

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y, the side one looks at, is -y here. Whoever stands there reads from -x to +x, and a
sheet that lies flat has its upper edge at +y. The workbench is blender/garage/td_garage_lib.py, the kit blender/below22/td_below22_kit.py, some joinery comes out of blender/under23.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under24")))
os.environ["TD_KIT_PREFIX"] = "Under24"
for d in ("below22", "under23"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import G  # noqa: E402

K.SLOTS.clear()
GROUPS = {}
for part in ("paper", "chapel", "office", "lamps", "room"):
    if os.path.exists(os.path.join(HERE, "td_under24_%s.py" % part)):
        GROUPS.update(__import__("td_under24_" + part).GROUPS)

if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far, cut = GROUPS[g][:6]
        M = G.Mesh(cut=cut)
        make(M)
        keep = G.pack
        if far == 0:                                                 # a tile fills its sheet to the last texel
            G.pack = lambda isl, W, H, gutter=0: [i.update(tex=i["UV"] / cut, mmpp=cut / W) for i in isl] and W / cut
        A = G.Atlas(M, W, H, gutter=4, rays=28, far=far or 50, name=g)
        G.pack = keep
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        clear = (A.a < 0.999).any()                                  # panes: how thick the dirt on them is stands in the alpha
        A.a = np.clip(A.a, 0.02, 1.0)
        K.save(A, g, alpha=clear)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            if not o.startswith("_"):
                K.export(A, o, g)
        del A, M
