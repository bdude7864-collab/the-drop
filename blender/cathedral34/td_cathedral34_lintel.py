"""Missions 3.4 and 3.6: the roof of the passage behind the window hung 1.83 to 1.90 m over the floor, from wall to wall, three metres
behind the sill. A standing player is 1.92 m high: something he could not see held him there, and the scripted run as well.

Lifts the roof there by up to 20 cm, fading out within a metre, in the shape one sees and in the one he bumps into. Everything else stays.
Does nothing when there is room already, so it can run again after td_cathedral34_rock.py.

  blender -b --factory-startup -P blender/cathedral34/td_cathedral34_lintel.py
  tools\\td ue unreal/Python/td_ue_cathedral34_rock.py --tag "[TD rock34]" --no-level --env TD_ONLY=Window
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import td_fbx  # noqa: E402

EXPORT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "cathedral34"))
AT, WIDE, LIFT, ROOM = -2.85, 0.75, 0.20, 1.98


def sm(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def room(V, x0=-3.15, x1=-2.35, y=0.5):
    """The lowest place of the roof over the way, over the highest of the floor under it."""
    q = (V[:, 0] > x0) & (V[:, 0] < x1) & (abs(V[:, 1]) < y)
    return V[q & (V[:, 2] > 1.2), 2].min() - np.median(V[q & (V[:, 2] < 0.6), 2])


for name in ("SM_Cathedral34_Window", "SM_Cathedral34_Window_Walk"):
    path = os.path.join(EXPORT, name + ".fbx")
    root, version, g = td_fbx.read(path)
    V = td_fbx.get(g, b"Vertices", 3).astype(float)
    was = room(V)
    if was < ROOM:
        V[:, 2] += LIFT * np.exp(-((V[:, 0] - AT) / WIDE) ** 2) * sm(1.10, 1.70, V[:, 2]) * sm(3.6, 2.9, V[:, 2])
        td_fbx.put(g, b"Vertices", V)
        td_fbx.write(path, root, version)
    print("[TD lintel] %s: %.2f m of room before, %.2f m now" % (name, was, room(V)))
