"""THE DROP - Callum's helmet in 5.1: the red one of the club that Theo had on in 3.6, with the wool cap under it, on Callum's head; and once more with its chin strap open, the two ends hanging down.

  blender -b --factory-startup -P blender/m51/td_m51_helmet.py -- [look] [write]     -> export/Callum/Rope/SM_Callum_Helmet.fbx, SM_Callum_Helmet_Open.fbx"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_m51_fit as F  # noqa: E402
import td_m51_callum as Kit  # noqa: E402

ROOT, OUT = F.ROOT, Kit.OUT
WORDS = sys.argv[sys.argv.index("--") + 1:]
# both heads measured 5 to 11 cm under their tops (his is a little smaller): the middle of the skull and its top
THEO, CALLUM, SIZE = np.array([0.0, -0.022, 1.755]), np.array([0.0, -0.023, 1.788]), 0.970


def plain(V, T, UV, N, S, slots):
    w = F.Worn()
    w.V, w.T, w.UV, w.N, w.S, w.slots, w.names = V, T, UV, N, S, list(slots), ["head"]
    w.B, w.W = np.zeros((len(V), 8), int), np.eye(8)[np.zeros(len(V), int)]
    return w


def part(w, points):
    """Only the triangles on these points."""
    on = np.zeros(len(w.V), bool)
    on[points] = True
    k = on[w.T].all(1)
    u = np.unique(w.T[k])
    at = -np.ones(len(w.V), int)
    at[u] = np.arange(len(u))
    return plain(w.V[u].copy(), at[w.T[k]], w.UV[k].copy(), w.N[k].copy(), w.S[k].copy(), w.slots)


def half(w, side):
    """The half of a buckle beyond its middle, along its longer way."""
    c = w.V.mean(0)
    a = np.linalg.svd(w.V - c, full_matrices=False)[2][0]
    a = a if a[2] > 0 else -a
    m = (w.V[w.T].mean(1) - c) @ a
    k = m > 0.001 if side > 0 else m < -0.001
    u = np.unique(w.T[k])
    at = -np.ones(len(w.V), int)
    at[u] = np.arange(len(u))
    return plain(w.V[u].copy(), at[w.T[k]], w.UV[k].copy(), w.N[k].copy(), w.S[k].copy(), w.slots), a


def laid(w, axis, to, along, out):
    """Turned so that axis points along, its flat side out, its top at to."""
    c = w.V.mean(0)
    n = np.linalg.svd(w.V - c, full_matrices=False)[2][2]
    A = np.column_stack([axis, np.cross(n, axis), n])
    n2 = out - (out @ along) * along
    n2 /= np.linalg.norm(n2)
    R = np.column_stack([along, np.cross(n2, along), n2]) @ np.linalg.inv(A)
    V = (w.V - c) @ R.T
    w.V = V - V[V @ along < (V @ along).min() + 0.004].mean(0) + to
    w.N = w.N @ R.T
    return w


def made():
    w = F.Worn(F.mesh_of(F.load("export/Theo/Cave/SM_TheoCave_Helmet.fbx")))
    w.V = CALLUM + (w.V - THEO) * SIZE
    w.names = ["head"]
    w.B, w.W = np.zeros((len(w.V), 8), int), np.eye(8)[np.zeros(len(w.V), int)]
    web, metal = F.pieces(w, "M_Theo_Webbing"), F.pieces(w, "M_Theo_Metal")
    low = lambda p: w.V[p][:, 2].min()          # noqa: E731
    chin = min(web, key=low)
    wide = w.V[chin][:, 0].max() - w.V[chin][:, 0].min()
    clasp = [p for p in metal if w.V[p][:, 2].max() < CALLUM[2] - 0.205]
    print("== the strap under his chin: z %.3f..%.3f, %.0f cm wide; its buckle: %d pieces" % (low(chin), w.V[chin][:, 2].max(), 100 * wide, len(clasp)))
    shut = plain(w.V, w.T, w.UV, w.N, w.S, w.slots)
    buckle = part(w, np.concatenate(clasp))
    strap = part(w, chin)
    open_ = F.without(plain(w.V.copy(), w.T.copy(), w.UV.copy(), w.N.copy(), w.S.copy(), w.slots), np.concatenate([chin] + clasp))
    more = [open_]
    from scipy.interpolate import CubicSpline
    for sg, long_, which in ((1, 0.085, 1), (-1, 0.150, -1)):
        ends = strap.V[(np.sign(strap.V[:, 0]) == sg) & (strap.V[:, 2] > strap.V[:, 2].max() - 0.010)]
        a = ends.mean(0)
        q = np.array([[0, 0, 0], [0.003, -0.002, -0.25], [0.007, -0.005, -0.5], [0.009, -0.010, -0.75], [0.008, -0.016, -1.0]])
        P = CubicSpline(np.linspace(0, 1, 5), q)(np.linspace(0, 1, 22)) * np.array([sg, 1.0, long_]) + a
        turn = np.radians(np.linspace(0, 38.0 * sg, 22))
        S = np.stack([np.sin(turn), -np.cos(turn), np.zeros(22)], 1)
        more.append(Kit.band(P, S, 0.0155, 0.0018, strap, "M_Theo_Webbing", ["head"]))
        h, ax = half(buckle, which)
        d = P[-1] - P[-3]
        d /= np.linalg.norm(d)
        more.append(laid(h, ax * (1.0 if which < 0 else -1.0) * (-1.0 if which < 0 else 1.0), P[-1] - d * 0.004, d, np.array([sg * 0.9, -0.4, 0.0])))
    return shut, F.joined(more)


def thing(w, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata(w.V.tolist(), [], w.T.tolist())
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", w.UV.reshape(-1).astype(np.float32))
    me.polygons.foreach_set("material_index", w.S.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(w.T), bool))
    for s in w.slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.normals_split_custom_set(w.N.reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shut, open_ = made()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    a, b = thing(shut, "SM_Callum_Helmet"), thing(open_, "SM_Callum_Helmet_Open")
    if "write" in WORDS:
        for o in (a, b):
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.export_scene.fbx(filepath=OUT + "/%s.fbx" % o.name, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
            print("== written", o.name, len(o.data.polygons), "triangles")
    if "look" in WORDS:
        F.load("export/Cast/MH_Callum_Face.fbx")
        Kit.PLAIN.update({"M_Theo_Webbing": (0.05, 0.05, 0.06), "M_Theo_Metal": (0.10, 0.10, 0.11), "M_Theo_Cap": (0.07, 0.09, 0.13)})
        Kit.COLOURS["M_Theo_Helmet"] = "Theo/Kit/T_Theo_Helmet"
        Kit.painted()
        Kit.studio()
        for o, n in ((b, "shut"), (a, "open")):
            o.hide_render = True
            (a if o is b else b).hide_render = False
            Kit.camera("helmet_" + n, (0.42, -0.92, 1.66), (0.0, -0.03, 1.62), 80, (700, 800))
            Kit.camera("helmet_%s_side" % n, (0.95, -0.20, 1.62), (0.0, -0.03, 1.62), 80, (700, 800))


main()