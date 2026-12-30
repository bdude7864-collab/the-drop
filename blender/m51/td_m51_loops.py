"""THE DROP - what Callum does in 5.1, as loops on his own bones.

  blender -b --factory-startup -P blender/m51/td_m51_loops.py -- <way> [look]      ways: down frozen climbs sits works walk stands; chair (Theo) form (Lena)

The bones, the inverse kinematics and the way into a file are those of blender/cast/idle.py and loops45.py; what stands here is only what he does. His left is +x, he looks along -y, z is up,
metres; the engine turns that so that he looks along its +x. On the rope (down, frozen, climbs) the ring at his belt is 26 cm before the origin and 108 cm over the floor he does not touch:
ATDMissionPupil's RingOut and RingUp. look: pictures of him in his suit into review/q/m51_loop_<way>_<n>.png (needs the kept fit of td_m51_callum.py)."""
import os
import pickle
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..")).replace("\\", "/")
sys.path.insert(0, ROOT + "/tools/pylib")
WORDS = sys.argv[sys.argv.index("--") + 1:]
WAY51 = WORDS[0]
WHO51 = {"chair": "Theo", "form": "Lena"}.get(WAY51, "Callum")
LENGTHS = {"chair": 11.0, "form": 10.0, "down": 4.0, "frozen": 5.0, "climbs": 1.55, "sits": 12.0, "works": 6.0, "walk": 1.1, "stands": 9.0}
os.makedirs(ROOT + "/export/Callum/Rope", exist_ok=True)
OUT51 = ROOT + "/export/%s/AS_TD_%s_%s.fbx" % ({"Theo": "Theo/Cave", "Lena": "Lena/Kit"}.get(WHO51, "Callum/Rope"), WHO51, WAY51.capitalize())
CAST = ROOT + "/blender/cast/loops45.py"
_src = open(CAST, encoding="utf-8").read()
_file, __file__ = __file__, CAST
sys.argv = ["loops45.py", ROOT + "/export/Cast/MH_%s_Body.fbx" % WHO51, "climbs" if WAY51 == "climbs" else "walk", OUT51]
exec(compile(_src[:_src.index('if __name__ == "__main__":')], CAST, "exec"), globals())
__file__ = _file
WAY, NAME, LEN, FPS = WAY51, "AS_TD_%s_%s" % (WHO51, WAY51.capitalize()), LENGTHS[WAY51], 40 if WAY51 == "climbs" else 30
N = int(round(LEN * FPS))
w = 2 * np.pi / LEN
ROPE_X = 0.26
RING = v3(0.004, -0.165, 1.035)                       # the ring at his belt, at rest (td_m51_callum.py)
CROLL = v3(0.012, -0.176, 1.146)
RING_AT = v3(0.0, -ROPE_X, 1.080)
STRAP = [(44, 66, 34), (48, 70, 36), (52, 72, 36), (54, 70, 34), (0.46, 0.70, 0.40, 20, 24)]
SOFT51 = [(16, 24, 14), (20, 28, 16), (24, 32, 18), (28, 34, 18), (0.62, 0.42, 0.62, 8, 10)]
HANGING = [(24, 32, 18), (28, 36, 20), (32, 40, 22), (36, 42, 22), (0.70, 0.36, 0.60, 10, 12)]
PINCH = [(38, 46, 22), (46, 52, 26), (54, 58, 30), (60, 60, 30), (0.70, 0.62, 0.16, 14, 18)]


def on_ring(R):
    G, T = chain(R)
    return RING_AT - (G["pelvis"] @ RING + T["pelvis"])


def free_legs(R, mv, t, bend, wide, ahead, toes=20.0, calm=1.0):
    """Both legs hang from the hips: how far the ankles are ahead of them and under them, and which way the boots point."""
    A, K_, Q, S_ = [], [], [], []
    for i, (sd, sg) in enumerate((("l", 1), ("r", -1))):
        h = R["pelvis"] @ (H("thigh_" + sd) - H("pelvis")) + H("pelvis") + mv
        sway51 = calm * v3(0.010 * s1(t, 1, 0.8 * i), 0.022 * s1(t, 1, 1.1 + 1.7 * i), 0.006 * s1(t, 2, 0.4 + i))
        A.append(h + v3(sg * wide[i], -ahead[i], -bend[i]) + sway51)
        K_.append(v3(sg * 0.24, -1.0, 0.25))
        f = rot(X, toes) @ rot(Z, sg * 11.0)
        Q.append(f @ v3(0, -1.0, 0))
        S_.append(f @ v3(0, 0, -1.0))
    legs(R, mv, A, K_, Q, S_, (4.0, 4.0))


# ------------------------------------------------------------------ on the rope
def down(t):
    """He sits in his harness as somebody sits on a chair he does not trust: the left hand over the descender, the right one at the loose rope by his hip, the eyes on both."""
    R = {}
    b = breathe(t, 2)
    sw = s1(t, 1, 0.5)
    glance = np.clip(1.6 * s1(t, 1, -0.6) - 0.7, 0, 1)                                             # once in the loop he looks where he is going
    trunk(R, 19.0 + 0.7 * sw, 5.4 + 0.5 * b, turn=-3.0 + 1.0 * sw, side=-2.0, breath=1.3 * b)
    face(R, rot(Z, 4.0 - 26.0 * glance) @ rot(X, 27.0 + 17.0 * glance + 1.5 * s1(t, 2, 0.3)) @ rot(Y, 2.0))
    mv = on_ring(R) + v3(0.003 * sw, 0, 0.003 * b)
    free_legs(R, mv, t, (0.640, 0.700), (0.075, 0.095), (0.420, 0.330), 16.0)
    shoulders(R, (12.0 + b, 4.0 + b), (12.0, 2.0))
    PLACES.update(ring=RING_AT, hand=RING_AT + v3(0, 0, 0.40))
    return R, mv


def down_arm(sd, t, G, T):
    if sd == "l":
        W, F, P = grip(RING_AT + v3(0.004, 0.0, 0.395 + 0.004 * s1(t, 2)), v3(-0.52, -0.82, 0.22), v3(-0.84, 0.52, 0.02))
        return W, unit(v3(0.80, 0.10, -0.62)), F, P, ROUND
    h = RING_AT + v3(-0.215, 0.105, -0.195 + 0.010 * s1(t, 2, 0.9))                                # the brake hand, low and out
    W, F, P = grip(h, v3(0.20, -0.72, -0.66), v3(0.93, 0.10, 0.34))
    return W, unit(v3(-0.66, 0.70, -0.20)), F, P, ROUND


def frozen(t):
    """Both arms round the rope, the forehead at it, the knees up. Nothing moves but what trembles."""
    R = {}
    b = breathe(t, 5)                                                                              # five breaths in five seconds
    shake = 0.35 * np.sin(2 * np.pi * 37 * t / LEN) + 0.25 * np.sin(2 * np.pi * 29 * t / LEN + 1.0)
    trunk(R, 17.0 + 0.25 * shake, 6.0 + 0.9 * b, turn=5.0, side=8.0 + 0.2 * shake, breath=2.0 * b)
    face(R, rot(Z, 24.0 + 2.0 * s1(t, 1)) @ rot(X, 26.0 + 0.5 * shake + 2.0 * s1(t, 1, 0.8)) @ rot(Y, -12.0))
    mv = on_ring(R) + v3(0.001 * shake, 0, 0.002 * b)
    free_legs(R, mv, t, (0.455, 0.480), (-0.010, 0.000), (0.560, 0.520), 24.0, 0.18)
    shoulders(R, (17.0 + 1.5 * b, 17.0 + 1.5 * b), (17.0, 17.0))
    PLACES.update(ring=RING_AT)
    return R, mv


def frozen_arm(sd, t, G, T):
    k = 0.0012 * np.sin(2 * np.pi * 37 * t / LEN)
    if sd == "l":
        W, F, P = grip(RING_AT + v3(0.004 + k, 0.0, 0.475), v3(-0.60, -0.74, 0.30), v3(-0.79, 0.61, 0.02))
        return W, unit(v3(0.62, -0.10, -0.80)), F, P, ROUND
    W, F, P = grip(RING_AT + v3(-0.004 + k, 0.0, 0.385), v3(0.60, -0.76, 0.24), v3(0.79, 0.61, 0.02))
    return W, unit(v3(-0.62, -0.10, -0.80)), F, P, ROUND


# ------------------------------------------------------------------ on the ground
def sits(t):
    """On the ground where a seat was: the knees up, the forearms on them, the hands hanging between. He looks about: up to the edge, down between his boots, and along the shelf."""
    R = {}
    b = breathe(t, 3)
    up = eased(t, (0, 0.0), (1.0, 0.0), (2.4, 1.0), (4.4, 1.0), (5.8, 0.0), (12.0, 0.0))
    aside = eased(t, (0, 0.0), (6.2, 0.0), (7.4, 1.0), (9.4, 1.0), (10.8, 0.0), (12.0, 0.0))
    IT["b"] = b
    R["pelvis"] = rot(X, -19.0)
    for n, c in zip(SPINE, (9.0, 11.0, 11.0, 8.0, 4.0)):
        R[n] = rot(X, c - 0.7 * b - 2.4 * up) @ rot(Z, 1.6 * aside)
    face(R, rot(Z, 8.0 - 7.0 * up - 46.0 * aside) @ rot(X, 34.0 - 74.0 * up - 24.0 * aside + 1.2 * s1(t, 3)) @ rot(Y, 2.0))
    mv = v3(0.0, 0.0, 0.135) - v3(0, 0, H("pelvis")[2])
    A = (v3(0.150, -0.500, H("foot_l")[2] + 0.024), v3(-0.165, -0.560, H("foot_l")[2] + 0.024))
    legs(R, mv, A, (v3(0.16, -0.35, 1.0), v3(-0.18, -0.35, 1.0)), (rot(Z, 13.0) @ v3(0, -1.0, 0), rot(Z, -16.0) @ v3(0, -1.0, 0)), (v3(0, 0, -1.0), v3(0, 0, -1.0)))
    shoulders(R, (3.0 + b, 3.0 + b), (12.0, 12.0))
    return R, mv


def sits_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1
    k = IT["knee_" + sd]
    W = k + v3(-sg * 0.085, -0.145, 0.030 + 0.002 * IT["b"])
    F = unit(v3(-sg * 0.40, -0.42, -0.82))
    P = v3(-sg * 0.45, 0.80, -0.20)
    return W, unit(v3(sg * 0.92, 0.10, -0.30)), F, unit(P - (P @ F) * F), HANGING


def works(t):
    """Before the rope, the hands at the steel on it, the head bent over them; now and then he looks up along it, as if it could have changed."""
    R = {}
    b = breathe(t, 2)
    up = eased(t, (0, 0.0), (3.4, 0.0), (4.1, 1.0), (4.8, 1.0), (5.5, 0.0), (6.0, 0.0))
    trunk(R, -4.0 + 0.4 * s1(t, 1), 2.6 + 0.4 * b - 1.0 * up, turn=2.0 * s1(t, 1, 0.7), side=1.0 * s1(t, 1, 0.2), breath=b)
    face(R, rot(Z, 3.0 * s1(t, 1, 1.0)) @ rot(X, 36.0 - 58.0 * up + 1.5 * s1(t, 3)) @ rot(Y, 3.0))
    mv = v3(0.006 * s1(t, 1, 0.5), 0.012, 0.010 - 0.002 * b)
    stands51(R, t, mv, 0.105, (0.09, -0.05), (12.0, 18.0))
    shoulders(R, (4.0 + b, 5.0 + b), (12.0, 13.0))
    return R, mv


def works_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1
    c = v3(0.0, -0.335, 1.215)
    if sd == "l":
        h = c + v3(0.030 + 0.010 * s1(t, 2), 0.0, -0.045 + 0.012 * s1(t, 1, 0.4))                    # this one holds
        W, F, P = grip(h, v3(-0.72, -0.62, 0.30), v3(-0.60, 0.72, -0.30), 0.090, 0.034)
        return W, unit(v3(0.70, 0.30, -0.64)), F, P, STRAP
    h = c + v3(-0.022 + 0.016 * s1(t, 3, 0.6), 0.008 * s1(t, 4), 0.050 + 0.020 * s1(t, 2, 1.2))      # and this one turns the sleeve
    W, F, P = grip(h, v3(0.74, -0.58, 0.30), v3(0.56, 0.74, -0.34), 0.105, 0.022)
    return W, unit(v3(-0.72, 0.30, -0.62)), F, P, PINCH


def stands51(R, t, mv, wide, front, out):
    A, K_, Q, S_ = [], [], [], []
    for i, (sd, sg) in enumerate((("l", 1), ("r", -1))):
        f = rot(Z, sg * out[i])
        A.append(v3(sg * wide, 0.004 - front[i], H("foot_l")[2] + 0.024))
        K_.append(f @ v3(0, -1.0, 0.0))
        Q.append(f @ v3(0, -1.0, 0))
        S_.append(v3(0, 0, -1.0))
    legs(R, mv, A, K_, Q, S_)


def stands(t):
    """He waits, in somebody else's suit: the weight on the left leg, one hand round the strap over his chest, the other one rubbing its thumb. He has not looked down once, and he does not do it now."""
    R = {}
    b = breathe(t, 3)
    a = eased(t, (0, 0.0), (0.8, 0.0), (1.9, 1.0), (4.2, 1.0), (5.2, 0.0), (9.0, 0.0))
    c = eased(t, (0, 0.0), (5.6, 0.0), (6.6, 1.0), (7.7, 1.0), (8.6, 0.0), (9.0, 0.0))
    IT["b"] = b
    trunk(R, 0.6, 1.2 + 0.3 * b, turn=3.0 * a - 3.0 * c + 0.6 * s1(t, 1), side=2.6 + 0.5 * s1(t, 1, 0.8), breath=1.2 * b)
    face(R, rot(Z, 4.0 + 30.0 * a - 24.0 * c) @ rot(X, 7.0 - 4.0 * a + 13.0 * c + 1.0 * s1(t, 2)) @ rot(Y, 2.0 - 3.0 * a))
    mv = v3(0.030 + 0.004 * s1(t, 1, 0.4), 0.006, 0.010 - 0.002 * b)
    stands51(R, t, mv, 0.100, (0.01, 0.05), (9.0, 21.0))
    shoulders(R, (4.0 + 1.2 * b, 3.0 + 1.2 * b), (7.0, 3.0))
    return R, mv


def stands_arm(sd, t, G, T):
    C, at_ = G["spine_04"], T["spine_04"]
    if sd == "l":
        h = C @ v3(-0.042, -0.172, 1.300) + at_ + v3(0, 0, 0.004 * s1(t, 2))
        W, F, P = grip(h, C @ v3(-0.80, -0.36, 0.48), C @ v3(-0.42, 0.90, 0.02), 0.082, 0.026)
        return W, unit(v3(0.72, 0.28, -0.64)), F, P, STRAP
    S = C @ H("upperarm_r") + at_
    d_ = unit(v3(-0.150, -0.035, -1.0))
    W = S + d_ * 0.512 + v3(0, -0.012, 0)
    F = unit(d_ + v3(0.10, -0.24, 0.0))
    P = v3(0.90, 0.34, 0.0)
    rub = [tuple(x + 5.0 * s1(t, 5, 0.6 * i) for x in f_) if len(f_) == 3 else f_ for i, f_ in enumerate(HANGING)]
    return W, unit(v3(-0.42, 0.90, 0.0)), F, unit(P - (P @ F) * F), rub


# ------------------------------------------------------------------ Theo in his folding chair, Lena with her form
def chair(t):
    """The bad leg out before him on its heel, the other one drawn up; one arm on the chair's arm, a hand on the good knee. He looks from one to the other, and past them at the hole."""
    R = {}
    b = breathe(t, 3)
    a = eased(t, (0, 0.0), (1.2, 0.0), (2.6, 1.0), (4.9, 1.0), (6.2, 0.0), (11.0, 0.0))
    c = eased(t, (0, 0.0), (6.6, 0.0), (7.9, 1.0), (9.2, 1.0), (10.6, 0.0), (11.0, 0.0))
    IT["b"] = b
    R["pelvis"] = rot(X, -24.0)
    for n, k in zip(SPINE, (3.0, 5.0, 6.0, 5.0, 3.0)):
        R[n] = rot(X, k - 0.7 * b) @ rot(Z, 1.0 * a - 1.4 * c)
    face(R, rot(Z, 5.0 + 24.0 * a - 32.0 * c) @ rot(X, 5.0 + 3.0 * a + 10.0 * c + 1.0 * s1(t, 2)) @ rot(Y, 2.0 - 3.0 * a))
    mv = v3(0.0, 0.085, 0.475) - v3(0, 0, H("pelvis")[2])
    foot = H("foot_l")[2] + 0.024
    legs(R, mv, (v3(0.170, -0.760, foot + 0.006), v3(-0.185, -0.430, foot)), (v3(0.10, -0.40, 1.0), v3(-0.16, -0.70, 0.9)), (rot(Z, 14.0) @ rot(X, -22.0) @ v3(0, -1.0, 0), rot(Z, -15.0) @ v3(0, -1.0, 0)),
         (rot(Z, 14.0) @ rot(X, -22.0) @ v3(0, 0, -1.0), v3(0, 0, -1.0)))
    shoulders(R, (5.0 + b, 3.0 + b), (4.0, 7.0))
    return R, mv


def chair_arm(sd, t, G, T):
    if sd == "l":                                                  # over the end of the chair's arm
        F = unit(v3(-0.06, -0.90, -0.42))
        P = v3(0.0, 0.30, -0.95)
        return v3(0.268, -0.118, 0.688 + 0.001 * IT["b"]), unit(v3(0.72, 0.66, -0.22)), F, unit(P - (P @ F) * F), HANGING
    k = IT["knee_r"]
    F = unit(v3(0.26, -0.80, -0.54))
    P = v3(0.05, 0.42, -0.90)
    return k + v3(0.020, 0.115, 0.098 + 0.002 * IT["b"]), unit(v3(-0.80, 0.50, -0.20)), F, unit(P - (P @ F) * F), SOFT51


BOARD_AT, BOARD_TILT = v3(0.045, -0.330, 1.100), 40.0              # the middle of the clipboard, and how far its top end is lifted


def form(t):
    """The clipboard on her left arm, the pen in her right hand: she writes, looks up at whoever is next, and writes again."""
    R = {}
    b = breathe(t, 3)
    up = eased(t, (0, 0.0), (4.6, 0.0), (5.5, 1.0), (8.2, 1.0), (9.3, 0.0), (10.0, 0.0))
    IT["b"], IT["up"] = b, up
    trunk(R, -1.5, 1.6 + 0.4 * b, turn=2.0 + 1.5 * s1(t, 1), side=-2.0, breath=b)
    face(R, rot(Z, 3.0 + 6.0 * up) @ rot(X, 35.0 * (1 - up) + 2.0 * up + 1.0 * s1(t, 2)) @ rot(Y, 2.0))
    mv = v3(-0.022 + 0.004 * s1(t, 1, 0.4), 0.008, 0.010 - 0.002 * b)
    stands51(R, t, mv, 0.092, (0.05, 0.0), (17.0, 10.0))
    shoulders(R, (3.0 + b, 3.0 + b), (7.0, 9.0))
    PLACES.update(board=BOARD_AT)
    return R, mv


def form_arm(sd, t, G, T):
    if sd == "l":
        F = unit(v3(-0.62, -0.74, 0.26))
        P = v3(-0.10, 0.44, 0.90)
        P = unit(P - (P @ F) * F)
        return BOARD_AT + v3(0.052, 0.045, -0.052) - F * 0.050, unit(v3(0.62, 0.45, -0.64)), F, P, UNDER
    q = IT["up"]
    wr = (1 - q) * v3(0.006 * s1(t, 9), 0.0025 * s1(t, 23), 0.0)
    h = BOARD_AT + v3(-0.030 - 0.020 * ((t * 0.21) % 1.0) * (1 - q), 0.010, 0.036) + wr + q * v3(-0.045, 0.020, 0.030)
    W, F, P = grip(h, v3(0.62, -0.62, -0.48), v3(0.30, 0.66, -0.69), 0.105, 0.020)
    return W, unit(v3(-0.70, 0.42, -0.58)), F, P, PINCH


# ------------------------------------------------------------------ pictures
def looks51(times):
    """The suit on the bones as they stand at these moments: as the engine does it, without the engine."""
    import math
    import bpy
    sys.path.insert(0, HERE)
    import td_m51_fit as Fit
    import td_m51_callum as Kit
    if WHO51 == "Callum":
        suit, gloves = pickle.load(open(os.path.join(tempfile.gettempdir(), "td_m51_fitted.pkl"), "rb"))
        kit = Fit.joined(Kit.finished(suit, gloves))
    else:
        kit = Fit.Worn(Fit.mesh_of(Fit.load({"Theo": "export/Theo/Cave/SKM_TheoCrypt_Kit.fbx", "Lena": "export/Lena/Kit/SKM_Lena_Kit.fbx"}[WHO51])))
        for s, g in ((s, s[2:]) for s in kit.slots):
            Kit.COLOURS.setdefault(s, {"Theo": "Theo/Cave/T_", "Lena": "Lena/Kit/T_"}[WHO51] + g)
    face_ = Fit.Worn(Fit.mesh_of(Fit.load("export/Cast/MH_%s_Face.fbx" % WHO51)))
    poses = [solve(t)[1:3] for t in times]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    show = []
    for worn, name in ((kit, "Kit"), (face_, "Face")):
        me = bpy.data.meshes.new(name)
        me.from_pydata(worn.V.tolist(), [], worn.T.tolist())
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", worn.UV.reshape(-1).astype(np.float32))
        me.polygons.foreach_set("material_index", worn.S.astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(worn.T), bool))
        for s in worn.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        show.append((worn, me))
    Kit.painted(Kit.BAD)
    Kit.studio()
    rope = bpy.data.objects.new("Rope", bpy.data.meshes.new("Rope"))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=4.0, location=(0, -ROPE_X, 1.6))
    line = bpy.context.object
    line.hide_render = WAY not in ("down", "frozen", "climbs", "works")
    if WAY == "works":
        line.location = (0, -0.38, 1.6)
    del rope
    if WAY in ("chair", "form"):
        extra = Fit.load("export/first51/SM_First51_%s.fbx" % ("Chair" if WAY == "chair" else "Clipboard"))
        for o in extra:
            if o.name.startswith("UCX"):
                o.hide_render = True
            elif WAY == "chair":
                o.rotation_euler = (0, 0, -math.pi / 2)              # it looks along +x, he along -y
            else:
                o.location = tuple(BOARD_AT)
                o.rotation_euler = (math.radians(BOARD_TILT), 0, math.pi)
    for i, (G, T) in enumerate(poses):
        for worn, me in show:
            V = np.zeros_like(worn.V)
            for k in range(worn.B.shape[1]):
                for b in np.unique(worn.B[:, k]):
                    n = worn.names[b]
                    while n not in G and PA.get(n):
                        n = PA[n]
                    n = n if n in G else "head"                                                  # the face has bones of its own
                    f = np.flatnonzero((worn.B[:, k] == b) & (worn.W[:, k] > 0))
                    if len(f) and n in G:
                        V[f] += worn.W[f, k, None] * (worn.V[f] @ G[n].T + T[n])
            me.vertices.foreach_set("co", V.reshape(-1))
            me.update()
        far = 2.9 if WAY not in ("sits",) else 2.4
        a = math.radians(35 if i % 2 == 0 else -70)
        Kit.camera("loop_%s_%d" % (WAY, i), (far * math.sin(a), -far * math.cos(a), 1.35), (0.0, -0.12, 0.95 if WAY != "sits" else 0.45), 46, (620, 860))


def in_rest(bone, at, turn, t=1.0):
    """Where a thing has to sit on the body at rest so that this bone carries it there: what UTDHumanComponent::Fix wants, centimetres, the face along +Y."""
    _, G, T, _ = solve(t)
    p, m = G[bone].T @ (np.asarray(at) - T[bone]), G[bone].T @ turn
    flip = np.diag([1.0, -1.0, 1.0])                               # right-handed, looking along -y, into left-handed, looking along +y
    q = Quaternion(Matrix((flip @ m @ flip).tolist()).to_quaternion())
    print("%s on %s: FTransform(FQuat(%.4f, %.4f, %.4f, %.4f), FVector(%.2f, %.2f, %.2f))" % (NAME, bone, q.x, q.y, q.z, q.w, 100 * p[0], -100 * p[1], 100 * p[2]))


if __name__ == "__main__":
    if WAY == "form":
        in_rest("hand_l", BOARD_AT, rot(Z, 180.0) @ rot(X, BOARD_TILT))
    if WAY == "climbs":                                            # the ascender in his right hand: its own rope along z, its x to the climber
        solve(0.55)
        in_rest("hand_r", PLACES["ascender"], np.column_stack([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), 0.55)
    if "look" not in WORDS or "write" in WORDS:
        write_()
    if "look" in WORDS:
        looks51({"down": (0.0, 1.3), "frozen": (0.0, 2.2), "climbs": (0.55, 1.35), "sits": (0.5, 3.4), "works": (0.6, 4.4), "walk": (0.0, 0.3), "stands": (0.3, 3.0), "chair": (0.5, 3.5), "form": (1.0, 6.5)}[WAY])