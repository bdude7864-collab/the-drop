"""THE DROP - Callum on the rope, mission 5.1: one of the caving club's suits (they all say T. MERCER), its harness, gloves and boots, on his own body.

  blender -b --factory-startup -P blender/m51/td_m51_callum.py -- [look] [write]

look: pictures into review/q/m51_*.png; write: export/Callum/Rope/SKM_Callum_Rope.fbx. The suit and the harness are Theo's of 3.6 (export/Theo/Cave), the gloves Eli's, fitted by td_m51_fit.py.
What can be wrong with him when he is checked is in the kit twice, in slots of its own, and the game shows one of the two: M_Callum_WaistGood / WaistBad, LegGood / LegBad, GateShut / GateOpen."""
import math
import os
import pickle
import sys
import tempfile

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_m51_fit as F  # noqa: E402

ROOT = F.ROOT
WORDS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ROOT + "/export/Callum/Rope"
NOT = ("M_Theo_Brace", "M_Theo_Glasses", "M_Theo_Lens", "M_Skin")
STEEL = ("M_Theo_Metal",)
WHOLE = ("M_Theo_RingOpen", "M_Theo_RingShut", "M_Gear_Croll", "M_Gear_HandAscender", "M_Gear_Descender")


def fitted():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kept = os.path.join(tempfile.gettempdir(), "td_m51_fitted.pkl")
    his = F.load("export/Callum/Kit/SKM_Callum_Kit.fbx")
    bones = {b.name for b in F.rig_of(his).data.bones}
    his = F.load("export/Cast/MH_Callum_Body.fbx")
    like, rig = F.mesh_of(his), F.rig_of(his)
    skin = F.Worn(like)
    F.fewer(rig, bones)
    to = F.rests(rig)

    def girth(V, r):
        # a club suit is cut for everybody: about the belly it stays wide, at neck, wrists and ankles it fits
        z = V[:, 2]
        g = np.where(r == 0, 0.97, np.where(r <= 2, 0.92, 0.95))
        return np.where((r == 0) & (z > 1.36), 1.0, g)

    def loose(V, r):
        return np.where(r == 0, np.where(V[:, 2] > 1.30, 0.95, 0.72), np.where(r <= 2, 0.80, 0.78))

    if "kept" in WORDS and os.path.exists(kept):                              # the fit takes most of a minute, and the rest is quicker tried without it
        suit, gloves = pickle.load(open(kept, "rb"))
        return finished(suit, gloves), rig, like, skin
    theo = F.load("export/Theo/Cave/SKM_TheoCave_Kit.fbx")
    suit = F.Worn(F.mesh_of(theo))
    suit = suit.only([s for s in suit.slots if s not in NOT])
    body = F.Worn(F.mesh_of(F.load("export/Cast/MH_Theo_Body.fbx")))
    for s in ("M_Theo_Metal", "M_Theo_Webbing"):                              # what is left of the brace on Theo's bad leg
        F.without(suit, np.concatenate([p for p in F.pieces(suit, s) if suit.V[p, 2].mean() < 0.715] or [np.zeros(0, int)]))
    way = F.carry(suit, body, skin.V, F.rests(F.rig_of(theo)), to, girth, 28, loose)
    way = F.stiff(suit, way, STEEL, WHOLE)
    V = suit.V + way
    suit.N = F.turned(suit, V)
    suit.V = V

    eli = F.load("export/Eli/Kit/SKM_Eli_Kit.fbx")
    gloves = F.Worn(F.mesh_of(eli)).only(["M_Eli_Gloves"])
    body = F.Worn(F.mesh_of(F.load("export/Cast/MH_Eli_Body.fbx")))
    V = gloves.V + F.carry(gloves, body, skin.V, F.rests(F.rig_of(eli)), to, 1.0, 12)
    gloves.N = F.turned(gloves, V)
    gloves.V = V
    pickle.dump((suit, gloves), open(kept, "wb"))
    return finished(suit, gloves), rig, like, skin


def finished(suit, gloves):
    in_front(suit)
    more = faults(suit)
    suit.slots = [{"M_Theo_RingOpen": "M_Callum_GateOpen", "M_Theo_RingShut": "M_Callum_GateShut"}.get(s, s.replace("M_Theo_Cave", "M_Callum_Suit").replace("M_Theo_", "M_Callum_")) for s in suit.slots]
    return [suit, gloves] + more


def slices(P, n):
    """Middle, width and direction of a strap, slice by slice from its top to its bottom."""
    c = P.mean(0)
    ax = np.linalg.svd(P - c, full_matrices=False)[2][0]
    ax = ax if ax[2] < 0 else -ax
    s = (P - c) @ ax
    mid, wide = [], []
    for a in np.linspace(s.min() + 0.004, s.max() - 0.004, n):
        q = P[np.abs(s - a) < 0.011]
        m = 0.5 * (q.min(0) + q.max(0)) if len(q) < 4 else q.mean(0)
        w = np.linalg.svd(q - q.mean(0) - ((q - q.mean(0)) @ ax)[:, None] * ax, full_matrices=False)[2][0]
        wide.append(w if not wide or w @ wide[-1] > 0 else -w)
        mid.append(m)
    return np.array(mid), np.array(wide)


def band(P, S, width, thick, like, slot, names, u=(0.505, 0.745)):
    """Webbing along P; S: the way across it; width and thick may change along it. It hangs on the same bones as what lies next to it in like."""
    P = np.asarray(P, float)
    n = len(P)
    width, thick = np.broadcast_to(width, n), np.broadcast_to(thick, n)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    S = S - (S * d).sum(1, keepdims=True) * d
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    N = np.cross(d, S)
    ring = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] * (u[1] - u[0]) / 0.030
    V, T, UV, NN = [], [], [], []

    def quad(a, b, c, e, ua, ub, uc, ue, normal, further=None):
        i = len(V)
        V.extend((a, b, c, e))
        face = np.cross(b - a, c - a)
        one = [(0, 1, 2), (0, 2, 3)] if face @ normal > 0 else [(0, 2, 1), (0, 3, 2)]
        uv, nn = (ua, ub, uc, ue), (normal, normal, normal if further is None else further, normal if further is None else further)
        for q in one:
            T.append([i + k for k in q])
            UV.append([uv[k] for k in q])
            NN.append([nn[k] for k in q])
    at = lambda i, k: P[i] + S[i] * ring[k][0] * width[i] + N[i] * ring[k][1] * thick[i]      # noqa: E731
    for i in range(n - 1):
        for k in range(4):
            j = (k + 1) % 4
            normal, further = (-N[i], S[i], N[i], -S[i])[k], (-N[i + 1], S[i + 1], N[i + 1], -S[i + 1])[k]
            a, b = (u if k == 0 else (u[1], u[1]) if k == 1 else (u[1], u[0]) if k == 2 else (u[0], u[0]))
            quad(at(i, k), at(i, j), at(i + 1, j), at(i + 1, k), (a, along[i]), (b, along[i]), (b, along[i + 1]), (a, along[i + 1]), normal, further)
    for i, sg in ((0, -1.0), (n - 1, 1.0)):
        quad(at(i, 0), at(i, 1), at(i, 2), at(i, 3), (u[0], along[i]), (u[1], along[i]), (u[1], along[i] + 0.01), (u[0], along[i] + 0.01), sg * d[i])
    w = F.Worn()
    w.V, w.T, w.UV, w.N = np.array(V), np.array(T), np.array(UV, float), np.array(NN, float)
    w.S, w.slots, w.names = np.zeros(len(T), int), [slot], list(names)
    k = F.cKDTree(like.V).query(w.V)[1]
    w.B, w.W = like.B[k].copy(), like.W[k].copy()
    return w


def faults(suit):
    """The four things that can be wrong with him, as far as they are in the kit: a leg loop's strap with a twist in it, and the end of the belt that does not go back through its buckle."""
    more = []
    web = suit.slots.index("M_Theo_Webbing")
    every = F.pieces(suit, "M_Theo_Webbing")
    box = [(suit.V[p].min(0), suit.V[p].max(0)) for p in every]
    riser = next(p for p, (lo, hi) in zip(every, box) if lo[0] > 0.0 and hi[0] < 0.13 and lo[2] > 0.78 and hi[2] < 1.08 and hi[2] - lo[2] > 0.18)
    belt = next(p for p, (lo, hi) in zip(every, box) if hi[0] - lo[0] > 0.28 and lo[2] > 0.95 and hi[2] < 1.10)
    # the strap itself is the good one
    mine = np.zeros(len(suit.V), bool)
    mine[riser] = True
    suit.slots.append("M_Callum_LegGood")
    suit.S[(suit.S == web) & mine[suit.T].all(1)] = len(suit.slots) - 1
    mid, wide = slices(suit.V[riser], 40)
    s = np.linspace(0, 1, 90)
    even = lambda q, d: np.stack([np.polyval(np.polyfit(np.linspace(0, 1, len(q)), q[:, k], d), s) for k in range(3)], 1)      # noqa: E731
    mid, wide = even(mid, 5), even(wide, 3)
    wide /= np.linalg.norm(wide, axis=1, keepdims=True)
    k = np.clip((s - 0.24) / 0.46, 0, 1)
    a = 2 * np.pi * k * k * (3 - 2 * k)
    d = np.gradient(mid, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = np.cross(d, wide)
    out *= np.sign((out @ np.array([0.0, -1.0, 0.0])))[:, None]
    across = np.cos(a)[:, None] * wide + np.sin(a)[:, None] * out
    turn = np.sin(np.pi * k)
    more.append(band(mid + out * (0.013 * turn)[:, None], across, 0.030 * (1.0 - 0.30 * turn), 0.0026 + 0.0022 * turn, _of(suit, riser), "M_Callum_LegBad", suit.names))
    # the belt's end, left of its buckle
    B = suit.V[belt]
    xs = np.linspace(0.078, 0.150, 14)
    face = []
    for x in xs:
        q = B[B[:, 1] < -0.02]
        q = q[np.argsort(np.abs(q[:, 0] - x))[:60]]
        o = q[q[:, 1] < q[:, 1].min() + 0.010]
        face.append((x, q[:, 1].min(), 0.5 * (o[:, 2].min() + o[:, 2].max())))
    face = np.array(face)
    face[:, 1] = np.convolve(np.pad(face[:, 1], 2, "edge"), np.ones(5) / 5, "valid")
    face[:, 2] = np.convolve(np.pad(face[:, 2], 2, "edge"), np.ones(5) / 5, "valid")
    away = np.gradient(face, axis=0)
    away = np.c_[away[:, 1], -away[:, 0], np.zeros(len(away))]
    away /= np.linalg.norm(away, axis=1, keepdims=True)
    away *= np.where(away[:, 1] < 0, 1.0, -1.0)[:, None]
    up = np.tile([0.0, 0.0, 1.0], (len(face), 1))
    like = _of(suit, belt)
    good = face + away * np.linspace(0.0052, 0.0034, len(face))[:, None]
    more.append(band(good, up, 0.040, 0.0024, like, "M_Callum_WaistGood", suit.names))
    keeper = np.array([good[9] + away[9] * h + np.array([0, 0, z]) for z, h in ((-0.027, -0.004), (-0.0245, 0.0015), (-0.018, 0.0032), (0.0, 0.0034), (0.018, 0.0032), (0.0245, 0.0015), (0.027, -0.004))])
    more.append(band(keeper, np.tile(good[10] - good[8], (7, 1)), 0.014, 0.0016, like, "M_Callum_WaistGood", suit.names, (0.77, 0.86)))
    # it comes out of the buckle, falls over its own edge, and hangs
    o, a0 = face[0] + away[0] * 0.0052, away[2]
    q = np.array([[0.0, 0.000, 0.0], [0.012, 0.004, -0.001], [0.024, 0.011, -0.008], [0.031, 0.016, -0.026], [0.033, 0.018, -0.052], [0.032, 0.018, -0.085], [0.030, 0.021, -0.120], [0.031, 0.027, -0.152], [0.034, 0.036, -0.176]])
    from scipy.interpolate import CubicSpline
    q = CubicSpline(np.linspace(0, 1, len(q)), q)(np.linspace(0, 1, 34))
    side = np.array([-a0[1], a0[0], 0.0]) * np.sign(-a0[1])
    P = o + q[:, :1] * side + q[:, 1:2] * a0 + q[:, 2:] * np.array([0.0, 0.0, 1.0])
    # it hangs before the cloth and not in it
    cloth = np.unique(suit.T[np.isin(suit.S, [suit.slots.index("M_Theo_CaveTop"), suit.slots.index("M_Theo_CaveLegs"), web])])
    lies = F.cKDTree(suit.V[cloth][:, [0, 2]])
    front = np.array([min(suit.V[cloth][lies.query_ball_point((x, z), 0.024)][:, 1], default=0.0) if z < o[2] - 0.004 else 0.0 for x, z in P[:, [0, 2]]])
    P[:, 1] = np.minimum(P[:, 1], front - 0.007)
    P[4:-1, 1] = np.minimum(P[4:-1, 1], np.convolve(np.pad(P[:, 1], 3, "edge"), np.ones(7) / 7, "valid")[4:-1])
    f = np.clip(np.linspace(0, 1, 34) / 0.30, 0, 1)
    f = f * f * (3 - 2 * f)
    S = (1 - f)[:, None] * np.array([0.0, 0.0, 1.0]) + f[:, None] * (0.94 * side + 0.34 * a0)
    more.append(band(P, S, 0.040, 0.0024, like, "M_Callum_WaistBad", suit.names))
    return more


def _of(suit, points):
    w = F.Worn()
    w.V, w.B, w.W = suit.V[points], suit.B[points], suit.W[points]
    return w


def in_front(suit):
    """His descender: on Theo's belt it hung at the side; here it hangs from the ring before his belly, where it is looked at."""
    i = np.unique(suit.T[suit.S == suit.slots.index("M_Gear_Descender")])
    v, ring = suit.V[i], suit.V[np.unique(suit.T[suit.S == suit.slots.index("M_Theo_RingShut")])]
    top = v[v[:, 2] > v[:, 2].max() - 0.012].mean(0)
    # its flat side looks forward: it looked to his left
    a = -np.pi / 2
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]])
    to = np.array([ring[:, 0].mean(), ring[:, 1].min() - 0.012, ring[:, 2].min() + 0.016])
    suit.V[i] = (v - top) @ R.T + to
    f = suit.S == suit.slots.index("M_Gear_Descender")
    suit.N[f] = suit.N[f] @ R.T
    b = suit.names.index("pelvis")
    suit.B[i], suit.W[i] = 0, 0.0
    suit.B[i, 0], suit.W[i, 0] = b, 1.0
    back = suit.V[i][:, 1].max()
    print("== the descender hangs from z %.3f to %.3f, y %.3f..%.3f" % (suit.V[i][:, 2].max(), suit.V[i][:, 2].min(), suit.V[i][:, 1].min(), back))


COLOURS = {"M_Callum_SuitTop": "Theo/Cave/T_Theo_CaveTop", "M_Callum_SuitLegs": "Theo/Cave/T_Theo_CaveLegs", "M_Callum_SuitBoots": "Theo/Cave/T_Theo_CaveBoots", "M_Eli_Gloves": "Eli/T_Eli_Gloves"}
BAD, GOOD = ("M_Callum_LegBad", "M_Callum_WaistBad", "M_Callum_GateOpen"), ("M_Callum_LegGood", "M_Callum_WaistGood", "M_Callum_GateShut")
PLAIN = {"M_Callum_Webbing": (0.09, 0.10, 0.13), "M_Callum_LegGood": (0.09, 0.10, 0.13), "M_Callum_LegBad": (0.09, 0.10, 0.13), "M_Callum_WaistGood": (0.09, 0.10, 0.13), "M_Callum_WaistBad": (0.09, 0.10, 0.13),
         "M_Callum_Metal": (0.42, 0.42, 0.43), "M_Callum_GateOpen": (0.42, 0.42, 0.43), "M_Callum_GateShut": (0.42, 0.42, 0.43), "M_Gear_Croll": (0.55, 0.30, 0.05), "M_Gear_HandAscender": (0.55, 0.30, 0.05),
         "M_Gear_Descender": (0.10, 0.18, 0.40), "M_Skin": (0.55, 0.38, 0.30)}


def painted(hidden=()):
    for m in list(bpy.data.materials):
        if m.name.split(".")[0] in hidden:
            m.use_nodes = True
            m.node_tree.nodes.clear()
            o, c = m.node_tree.nodes.new("ShaderNodeOutputMaterial"), m.node_tree.nodes.new("ShaderNodeBsdfTransparent")
            m.node_tree.links.new(c.outputs[0], o.inputs[0])
            continue
        s = m.name.split(".")[0]
        m.use_nodes = True
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        b.inputs["Roughness"].default_value = 0.75
        if s in COLOURS and os.path.exists(ROOT + "/export/" + COLOURS[s] + "_BC.png"):
            own = OUT + "/T_" + s[2:] + "_BC.png"
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(own if os.path.exists(own) else ROOT + "/export/" + COLOURS[s] + "_BC.png", check_existing=True)
            m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        elif s in PLAIN:
            b.inputs["Base Color"].default_value = PLAIN[s] + (1.0,)
            b.inputs["Metallic"].default_value = 0.8 if "Metal" in s or "Ring" in s else 0.0


def camera(name, at, look, lens=60, size=(700, 1000)):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    from mathutils import Vector
    cam.location = at
    cam.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = ROOT + "/review/q/m51_%s.png" % name
    bpy.ops.render.render(write_still=True)


def studio():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.threads_mode, sc.render.threads = "FIXED", 8
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.75, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    s = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    s.data.energy, s.data.angle = 3.2, 0.03
    s.rotation_euler = (math.radians(48), 0, math.radians(-35))
    sc.collection.objects.link(s)
    sc.view_settings.view_transform = "AgX"


def main():
    parts, rig, like, skin = fitted()
    kit = F.joined(parts)
    for i, s in enumerate(kit.slots):
        k = kit.S == i
        v = kit.V[np.unique(kit.T[k])]
        print("== %-22s %6d triangles, x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (s, k.sum(), v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min(), v[:, 2].max()))
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o is not like]:
        bpy.data.objects.remove(o)
    ob = F.built(kit, rig, like, "SKM_Callum_Rope")
    like.hide_render = True
    face = F.mesh_of(F.load("export/Cast/MH_Callum_Face.fbx"))
    print("== built", len(ob.data.vertices), "points", len(ob.data.polygons), "triangles")
    if "pieces" in WORDS:
        for s in ("M_Theo_Webbing", "M_Theo_Metal"):
            for i, p in enumerate(F.pieces(kit, s)):
                v = kit.V[p]
                if v[:, 1].mean() < 0.02:
                    print("== piece %s %d: %d points, x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (s[7:], i, len(p), v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min(), v[:, 2].max()))
    if "look" in WORDS:
        painted(BAD)
        studio()
        camera("front", (0.55, -3.1, 1.25), (0.0, 0.0, 0.92))
        camera("back", (-0.9, 3.0, 1.35), (0.0, 0.0, 0.92))
        camera("belt", (0.16, -1.00, 1.08), (0.03, 0.0, 0.95), 74, (900, 900))
        for m, c in zip(BAD, GOOD):
            ob.data.materials[ob.data.materials.find(m)], ob.data.materials[ob.data.materials.find(c)] = bpy.data.materials[c], bpy.data.materials[m]
        camera("wrong", (0.16, -1.00, 1.08), (0.03, 0.0, 0.95), 74, (900, 900))
    if "write" in WORDS:
        os.makedirs(OUT, exist_ok=True)
        bpy.data.objects.remove(face)
        F.write(ob, rig, OUT + "/SKM_Callum_Rope.fbx")
        print("== written, %.1f MB" % (os.path.getsize(OUT + "/SKM_Callum_Rope.fbx") / 1e6))


if __name__ == "__main__":
    main()