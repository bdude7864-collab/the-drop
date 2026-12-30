"""THE DROP - Ana Kowalczyk, pinned in her flat (mission 1.3): the build, step by step.

    blender -b --factory-startup -P blender/td_ana.py -- pinned clothes trousers shirt cardigan parts look
    q.blender("blender/td_ana.py", who="ana", args=["pinned", "clothes", "trousers", "shirt", "cardigan", "parts", "look"], timeout=1800)

The first word is the pose (pinned, reach, sitting), the rest are steps, done in the order given:
  clothes                  T-shirt, pyjama trousers and cardigan as patterns round the standing body (20 s)
  trousers shirt cardigan  each simulated into the pose, over the ones before it (1 to 3 minutes each)
  parts                    clothes smoothed and laid outside each other, flat pattern pieces, weights to a small skeleton (10 s)
  look                     review/ana_<pose>.png: grey clay in one lamp, from the kneeling place, her head, the ceiling and the floor
Between the steps everything lies in export/ana/work (pickles, not for git).

What there is so far: her body, her face with its expression, the pose, the draped clothes and the hair's ribbons, all as meshes in
the pose. The clothes also have flat pattern pieces and weights. Still to come: textures (knit, print, skin, dust), the game mesh, the
clips, export/ana/SK_Ana.fbx and unreal/Python/td_ue_ana.py. Nothing of her is in /Game yet.
Files: td_ana_body.py (person, face, solver), td_ana_poses.py, td_ana_cloth.py, td_ana_hair.py, td_ana_parts.py,
td_ana_look.py (renderer), td_ana_prints.py (knit and pyjama print, for the textures).
"""
import json
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_ana_body as B  # noqa: E402
import td_ana_cloth as C  # noqa: E402
import td_ana_hair as H  # noqa: E402
import td_ana_look as L  # noqa: E402
import td_ana_parts as T  # noqa: E402

COLOURS = dict(shirt=(.62, .62, .64), trousers=(.30, .40, .48), cardigan=(.22, .32, .25))


def look(which):
    p = B.posed(which)
    f = B.face_rig()
    parts = [("skin", p["V"], B.BASE["F"], (.72, .56, .48))]
    for n, x in p["extra"].items():
        parts.append((n, x, B.tris(f.d["mesh"][f.d["meshes"].index(n)])[0], (.12, .08, .06) if "lash" in n else (.8, .77, .7)))
    h = H.make(which) if which != "sitting" else H.make(which, gdir=(0, 0, -1))
    parts.append(("hair", h["V"], np.array([t for a, b, c, d in h["F"] for t in ((a, b, c), (a, c, d))]), (.30, .12, .06)))
    for n, col in COLOURS.items():
        fn, made = (os.path.join(B.WORK, f) for f in ("drape_%s_%s.pkl" % (which, n), "parts_%s.pkl" % which))
        if os.path.exists(made):
            d = pickle.load(open(made, "rb"))["parts"][n]
        elif os.path.exists(fn):
            d = pickle.load(open(fn, "rb"))
        else:
            continue
        parts.append((n, d["V"], B.tri(d["F"]), col))
    if which == "sitting":
        views = [((0, -1.7, .95), (0, 0, .42), 42), ((-1.3, -1.0, .9), (0, 0, .42), 42), ((1.3, -1.0, .9), (0, 0, .42), 42)]
    else:
        views = [((-.24, -.85, .95), (-.40, .02, .12), 56), ((-1.05, -.75, .95), (-.45, 0, .12), 52), ((-.35, -.02, 1.75), (-.10, 0, 0), 55),
                 ((-.55, -1.6, .12), (-.2, 0, .12), 45)]
    room, ims = L.room(ward=which != "sitting"), []
    for eye, at, fov in views:
        rm = room if eye[2] < 1.5 else [r for r in room if r[0] != "ward"]
        ims.append(L.render(rm + parts, L.cam(eye, at, fov=fov, w=960, h=660), power=.8, amb=.13))
    path = os.path.join(os.environ.get("TD_ANA_REVIEW") or os.path.join(HERE, "..", "review"), "ana_%s.png" % which)
    L.save_png(L.sheet(ims, 2), path)
    return path


def main(argv):
    which, steps, out = argv[0], argv[1:], {}
    for s in steps:
        t = time.time()
        if s == "clothes":
            out[s] = {n: len(f) for n, (v, f) in C.garments(which).items()}
        elif s == "parts":
            out[s] = T.parts(which)
        elif s == "look":
            out[s] = look(which)
        else:
            C.drape(which, s)
            out[s] = "draped"
        print("[TD ana]", s, round(time.time() - t, 1), "s", flush=True)
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
