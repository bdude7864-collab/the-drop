"""Mission 2.7, the rib with the bolt, twelve to fourteen metres over the river: how it ends.

td_river27_rock.py lets a round column stand before the bulge of the wall and gives it a round end. The bulge goes back under the bolt and the column does not: two metres of it
hang down free, and whoever stands on the shelf and looks up along the rope sees a ball at the end of a sausage. A rib is a part of its wall: below the bolt this one now
follows the overhang back, gets lower and dies out in it, and its end is broken along the joints. Only that part of the export is changed, and of the mesh he touches; the
bolt, the tag and all rock above them stay. Run it once after the rock was cut anew; a file that has it already is left alone.

  blender -b --factory-startup -P blender/river27/td_river27_rib.py -- [--dry] [picture.png]
  tools\\td ue unreal/Python/td_ue_river27_rock.py --tag "[TD rock27]" --no-level --env TD_ONLY=Gallery
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import td_fbx  # noqa: E402
from td_river27_lip import noise, normals, sm  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "river27"))
X, Y, R = -3.18, -2.11, 0.70                                         # its axis and radius, as in td_river27_rock.py
HIGH, FOOT = 14.2, 12.2                                              # from here down it is changed; its lowest point


def bulge(z):
    """Where the wall behind it stands (y at the rib's x), as the rock was cut."""
    return -2.567 - 1.4 * (np.clip(18.0 - z, 0, 9) / 5.6) ** 4


def bent(P):
    """P: points of the rock (x, y, z in the mission's metres). Gives where they go, and which of them moved."""
    x, y, z = P.T
    mine = (np.abs(x - X) < 1.05) & (y > bulge(z) + 0.10) & (y < Y + 1.05) & (z < HIGH) & (z > FOOT - 0.2)
    w = mine * sm(1.05, 0.85, np.abs(x - X)) * sm(0.10, 0.28, y - bulge(z))
    k = np.clip((HIGH - z) / (HIGH - FOOT), 0, 1)
    back = bulge(z) - bulge(HIGH) - 0.72 * sm(0.30, 1.0, k)
    Q = P.copy()
    Q[:, 1] += w * back
    # no lathe made it: the lower it is the more has broken off, in steps along two joints that cross
    a, b = 0.86 * x + 0.51 * z, -0.62 * x + 0.55 * y + 0.56 * z
    step = lambda t, wide: (np.floor(t / wide) + sm(0.62, 0.98, t / wide - np.floor(t / wide)) + 0.5) * wide - t
    off = 0.42 * step(a + 0.10 * noise(P, 0.7, 3), 0.47) + 0.34 * step(b + 0.08 * noise(P, 0.6, 5), 0.33) + 0.075 * noise(P, 0.42, 7) + 0.028 * noise(P, 0.17, 11)
    out = np.stack([x - X, y - Y, 0 * z], 1)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 0.25)
    Q += (w * off * sm(0.05, 0.45, k))[:, None] * (out * [1.0, 0.7, 1.0] - [0, 0, 0.35])
    return Q, w > 0.001


def change(name, dry):
    path = os.path.join(OUT, name + ".fbx")
    root, version, g = td_fbx.read(path)
    V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    P = V * [1, -1, 1]                                               # the export's y has the other sign
    end = (np.hypot(P[:, 0] - X, P[:, 1] - Y) < 0.45) & (P[:, 2] < 12.6) & (P[:, 2] > 12.0)
    if not end.any():
        print("[TD rib] %s has it already" % name)
        return V, T
    Q, moved = bent(P)
    W = Q * [1, -1, 1]
    N, old = normals(W, T), normals(V, T)
    n, ni = td_fbx.get(g, b"Normals", 3, b"LayerElementNormal").astype(float), td_fbx.get(g, b"NormalsIndex", 0, b"LayerElementNormal")
    side = np.sign((n[ni] * old[T.ravel()]).sum(1).mean())
    print("[TD rib] %s: %d of %d points moved, up to %.2f m" % (name, moved.sum(), len(V), np.linalg.norm(W - V, axis=1).max()))
    # the corners of every triangle that has a moved point get the new normal: each a row of its own at the end
    corner = moved[T].any(1).repeat(3)
    ni = ni.copy()
    ni[corner] = len(n) + np.arange(corner.sum())
    n = np.vstack([n, side * N[T.ravel()[corner]]])
    if not dry:
        td_fbx.put(g, b"Vertices", W)
        td_fbx.put(g, b"Normals", n, b"LayerElementNormal")
        td_fbx.put(g, b"NormalsIndex", ni, b"LayerElementNormal")
        td_fbx.write(path, root, version)
    return W, T


def picture(V, T, path):
    """As he sees it from the shelf, with the lamp at his eyes, and from the side."""
    import bpy
    from mathutils import Vector
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    M = V[T].mean(1)
    near = (np.hypot(M[:, 0] - X, M[:, 1] + Y) < 6) & (M[:, 2] > 5)
    ids, t = np.unique(T[near], return_inverse=True)
    me = bpy.data.meshes.new("Rock")
    me.from_pydata(V[ids].tolist(), [], t.reshape(-1, 3).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    sc = bpy.context.scene
    sc.collection.objects.link(bpy.data.objects.new("Rock", me))
    mat = bpy.data.materials.new("Rock")
    mat.use_nodes = True
    next(q for q in mat.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.4, 0.34, 0.25, 1)
    me.materials.append(mat)
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 24, False
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    sc.world = bpy.data.worlds.new("W")
    for i, (a, b, lens) in enumerate((((-3.2, 2.6, 1.6), (-3.1, 2.3, 13.0), 60), ((1.2, -1.2, 12.0), (-3.2, 2.6, 13.6), 40))):
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        sc.collection.objects.link(cam)
        cam.location, cam.data.lens = a, lens
        cam.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler()
        lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
        sc.collection.objects.link(lamp)
        lamp.location, lamp.data.energy = Vector(a) + Vector((0.12, 0.05, 0.2)), 9000 if i == 0 else 1500
        sc.camera = cam
        sc.render.filepath = path.replace(".png", "_%d.png" % i)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(lamp, do_unlink=True)


if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    DRY = "--dry" in ARGS
    v, t = change("SM_River27_Gallery", DRY)
    change("SM_River27_Gallery_Walk", DRY)
    for a in ARGS:
        if a.endswith(".png"):
            picture(v, t, os.path.abspath(a))