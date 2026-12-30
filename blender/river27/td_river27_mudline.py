"""Mission 2.7, the natural passage behind the hole in the heading: how high the mud lies on its walls.

td_river27_rock.py asked "does this corner look up by more than so much?" with a hard yes or no. Along that line the clay stopped at
the edges of triangles, and the floor met the walls in torn pale scraps, like paper. A corner every seven centimetres cannot draw such
a line, however softly it is asked. So the colour is no longer the mud itself but the height over the floor, which is the same between
the corners as on them, and the material draws the line in every pixel: clean on what stands out, muddy in the hollows (clay in
td_ue_river27_rock.py). Only that one colour of the corners is written again, straight in the exported file: the shape, and with it
everything that hangs or lies on this rock, stays where it is. Needs nothing but Blender itself.

  blender -b --factory-startup -P blender/river27/td_river27_mudline.py -- SM_River27_ShellPassage SM_River27_Gap
  tools\\td ue unreal/Python/td_ue_river27_rock.py --tag "[TD rock27]" --no-level --env TD_ONLY=ShellPassage,Gap
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import td_fbx  # noqa: E402

EXPORT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "river27"))
MUD = 2                                                              # the colours of a corner: hollow, water, mud, dark


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def way_floor(x):                                                     # as in td_river27_rock.py
    a = np.where(x < 17, -1.2 - 0.3 * np.clip((x - 13.5) / 3.5, 0, 1), -1.5 - 7.6 * np.clip((x - 17) / 24.0, 0, 1))
    q = np.clip((x - 41.0) / 5.0, 0, 1) * 8
    return a - 1.9 / 8 * (np.floor(q) + sm(0.0, 0.25, q - np.floor(q))) * (x > 41)


def noise(P, size, seed):
    """Smooth, between -1 and 1."""
    p = P / size + seed * 17.31
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        c = i + o
        h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
        h = ((h ^ h >> 15) * 2246822519) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 3266489917) & 0xFFFFFFFF
        out = out + ((h ^ h >> 16) & 0xFFFFFFFF) / 0xFFFFFFFF * np.prod(np.where(o, f, 1 - f), 1)
    return 2 * out - 1


def paint(name):
    path = os.path.join(EXPORT, name + ".fbx")
    root, version, g = td_fbx.read(path)
    V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    P = T.ravel()
    h = V[:, 2] - way_floor(V[:, 0])
    mud = np.clip(1.0 - 1.35 * (h + 0.13 * noise(V, 2.6, 5) + 0.05 * noise(V, 1.1, 7)), 0, 1)
    C, I = td_fbx.get(g, b"Colors", 4, b"LayerElementColor"), td_fbx.get(g, b"ColorIndex", 0, b"LayerElementColor")
    new = np.zeros((len(V), 4))
    new[P] = C[I]
    old = new[:, MUD].copy()
    new[:, MUD] = mud
    if "--dry" not in sys.argv:
        td_fbx.put(g, b"Colors", new, b"LayerElementColor")
        td_fbx.put(g, b"ColorIndex", P, b"LayerElementColor")
        td_fbx.write(path, root, version)
    print("[TD mudline] %s: %d corners, x %.1f to %.1f; mud on the average %.3f before, %.3f now; between 0.2 and 0.4 m high %.2f before, %.2f now" % (
        name, len(V), V[:, 0].min(), V[:, 0].max(), old.mean(), new[:, MUD].mean(), old[(h > 0.2) & (h < 0.4)].mean(), new[(h > 0.2) & (h < 0.4), MUD].mean()))


for a in sys.argv[sys.argv.index("--") + 1:]:
    if not a.startswith("--"):
        paint(a)
