"""THE DROP - loops for Dr Lena Ward on the rope and beside the pipe (missions 4.5 and 4.3), and two men at the edge, on the MetaHuman's skeleton.
python3 loops45.py <body.fbx> <kind> out.fbx        kinds: climbs hangs hoists holdsout walk (4.5), backs hugs holds points (4.3), leans (Ruiz), hauls (Hale)
The bones, the inverse kinematics and the way into a file are those of idle.py; what stands here is only what the people do. Her left is +x, she looks along -y, z is up; the engine turns that so that
she looks along its +x. climbs, hangs, hoists: the origin is the floor under her feet if she stood; the croll lies on the rope at 0.28 m before it. PLACES says where hands, feet and maillon are."""
import sys, os
import numpy as np
A_ = list(sys.argv); BODY, WAY, OUT_ = A_[1], A_[2], (A_[3] if len(A_) > 3 else "/tmp/none.fbx")
HOME = os.path.dirname(os.path.abspath(__file__)); src_ = open(os.path.join(HOME, "idle.py")).read()
sys.argv = ["idle.py", BODY, "dive_floats", OUT_]; exec(compile(src_[:src_.index('if __name__=="__main__":')], "idle.py", "exec"), globals())
LEN, FPS = {"climbs": (1.55, 40), "walk": (1.1, 30), "hangs": (4.0, 30), "hoists": (4.0, 30), "holdsout": (6.0, 30), "backs": (3.2, 30), "hugs": (4.0, 30), "holds": (5.0, 30), "points": (3.0, 30), "leans": (5.0, 30), "hauls": (3.0, 30)}[WAY]
N = int(round(LEN * FPS)); w = 2 * np.pi / LEN
NAME = {"climbs": "AS_TD_Lena_Climbs", "hangs": "AS_TD_Lena_Hangs", "hoists": "AS_TD_Lena_Hoists", "holdsout": "AS_TD_Lena_HoldsOut", "walk": "AS_TD_Lena_Walk", "backs": "A_Lena_Backs", "hugs": "A_Lena_Hugs", "holds": "A_Lena_Holds", "points": "A_Lena_Points",
        "leans": "AS_TD_Ruiz_Leans", "hauls": "AS_TD_Hale_Crew_Hauls"}[WAY]
s1 = lambda t, k=1, p=0.0: np.sin(2 * np.pi * k * t / LEN + p)
breathe = lambda t, k: 0.5 - 0.5 * np.cos(2 * np.pi * k * t / LEN)
v3 = lambda *a: np.array(a, float)
unit = lambda v: nz(np.asarray(v, float))
ORDER_ = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]
IT = {}                                                                                      # what the arms have to know


def chain(R):
    """The trunk alone, the hips where they are at rest: turn and shift of its bones."""
    G, T = {}, {}
    for n in ORDER_:
        p = PA[n]; Gp, Tp = (G[p], T[p]) if p in G else (np.eye(3), np.zeros(3)); g = Gp @ R.get(n, np.eye(3)); h = Gp @ H(n) + Tp; G[n] = g; T[n] = h - g @ H(n)
    return G, T


def trunk(R, tip, curl, turn=0.0, side=0.0, breath=0.0):
    """tip: how far she leans back from the hips; curl: how far each part of the back comes forward again; turn to her left, side to her left."""
    R["pelvis"] = rot(Z, turn * 0.4) @ rot(X, -tip) @ rot(Y, side * 0.4)
    for n, c, k in (("spine_01", 0.7, 0.10), ("spine_02", 1.0, 0.15), ("spine_03", 1.1, 0.20), ("spine_04", 1.1, 0.25), ("spine_05", 0.8, 0.30)):
        R[n] = rot(X, curl * c + (-1.3 if n in ("spine_04",) else 0.9 if n == "spine_05" else 0) * breath) @ rot(Z, turn * 0.6 * k) @ rot(Y, side * 0.6 * k)


def face(R, look):
    """The head looks where look points (a turn in the world), whatever the back does; the neck takes its share."""
    G, _ = chain({k: v for k, v in R.items() if k in ORDER_[:6]}); g = G["spine_05"].T @ look; q = Quaternion(Matrix(g.tolist()).to_quaternion()); part = lambda s: np.array(Quaternion((1, 0, 0, 0)).slerp(q, s).to_matrix())
    a, b = part(0.27), part(0.27); R["neck_01"], R["neck_02"] = a, b; R["head"] = (a @ b).T @ g


def legs(R, mv, ankle, knee, toe, sole, ball=(0.0, 0.0)):
    """Each leg from the hip to where the ankle has to be, in the world. ankle and the rest: for the left and the right leg, the right one's x already as it is."""
    for sd, i in (("l", 0), ("r", 1)):
        m = v3(1.0 if sd == "l" else -1.0, 1, 1); hip = R["pelvis"] @ (H("thigh_" + sd) - H("pelvis")) + H("pelvis") + mv
        o = free_leg(sd, hip, (np.asarray(ankle[i], float) - hip) * m, np.asarray(knee[i], float) * m, np.asarray(toe[i], float) * m, np.asarray(sole[i], float) * m)
        R["thigh_" + sd], R["calf_" + sd], R["foot_" + sd] = ("G", o[0]), ("G", o[1]), ("G", o[2]); R["ball_" + sd] = rot(X, ball[i]); IT["hip_" + sd], IT["knee_" + sd], IT["foot_" + sd] = hip, o[3], np.asarray(ankle[i], float)


def shoulders(R, up, fwd):
    for sd, sg, i in (("l", 1, 0), ("r", -1, 1)): R["clavicle_" + sd] = rot(Y, -sg * up[i]) @ rot(Z, sg * fwd[i])


def grip(h, F, P, far=0.078, deep=0.030):
    """The wrist for a hand that holds a bar at h: fingers along F, the palm looks along P."""
    F = unit(F); P = np.asarray(P, float); P = unit(P - (P @ F) * F); return np.asarray(h, float) - F * far - P * deep, F, P


ROPE_X = 0.28
CROLL = v3(0, -0.156, 1.186)                                                                  # where the rope runs through it, at rest (rope_lena.py)
MAILLON = v3(0, -0.129, 1.061)
BAR, ROUND, WRIST_ = [(56, 74, 38), (60, 78, 40), (62, 78, 40), (62, 74, 38), (0.42, 0.72, 0.36, 24, 26)], [(58, 76, 40), (62, 80, 42), (64, 80, 42), (64, 76, 40), (0.40, 0.74, 0.34, 26, 28)], [(40, 56, 30), (44, 58, 32), (46, 58, 32), (46, 56, 30), (0.55, 0.66, 0.40, 18, 20)]
PLACES = {}

# ------------------------------------------------------------------ on the rope
if WAY == "climbs":
    LIFT = tide((0.0, 0.0), (0.05, 0.02), (0.34, 1.0), (0.46, 1.0), (0.52, 0.985), (0.84, 0.0), (0.93, 0.0))
    TIP = tide((0.0, 9.0), (0.16, 17.0), (0.44, 16.0), (0.62, 9.0), (0.84, 3.0), (0.92, 5.0))
    CURL = tide((0.0, 2.0), (0.20, 4.6), (0.46, 5.4), (0.66, 3.4), (0.84, 0.6), (0.93, 1.0))
    BOB = tide((0.0, 0.004), (0.10, -0.024), (0.46, -0.020), (0.66, 0.006), (0.84, 0.026), (0.92, 0.018))
    NOD = tide((0.0, -14.0), (0.20, -30.0), (0.42, -26.0), (0.64, 2.0), (0.84, -4.0))                 # up to the ascender, down when she pushes
STROKE, LOW, FOOT = 0.40, 1.350, 0.090


def climbs(t):
    R = {}; q = float(LIFT(t)[0]); b = breathe(t, 1); IT["q"] = q
    trunk(R, float(TIP(t)[0]), float(CURL(t)[0]), turn=2.5 * s1(t, 1, 0.4), side=1.6 * s1(t, 1, 2.0), breath=b); face(R, rot(Z, 2.0 * s1(t, 1, 1.0)) @ rot(X, float(NOD(t)[0])))
    G, T = chain(R); mv = v3(0, -ROPE_X, CROLL[2] + float(BOB(t)[0])) - (G["spine_03"] @ CROLL + T["spine_03"])
    z = FOOT + STROKE * q; open_ = 0.20 + 0.62 * q
    legs(R, mv, (v3(0.052, -0.236 + 0.03 * q, z), v3(-0.052, -0.230 + 0.03 * q, z - 0.004)), (v3(open_, -1.0, 0.12), v3(-open_, -1.0, 0.12)), (v3(0.10, -0.98, -0.16), v3(-0.12, -0.98, -0.16)), (v3(0, 0.16, -1.0), v3(0, 0.16, -1.0)))
    shoulders(R, (6.0 + 15.0 * q, 5.0 + 17.0 * q), (4.0, 6.0)); PLACES.update(ascender=v3(0, -ROPE_X, LOW + STROKE * q + 0.090), feet=v3(0, -0.24, z)); return R, mv


def climbs_arm(sd, t, G, T):
    q = IT["q"]; z = LOW + STROKE * q
    if sd == "r": W, F, P = grip((-0.076, -ROPE_X - 0.006, z), (0.46, -0.86, 0.20), (0.87, 0.49, 0.05)); return W, unit((-0.66, 0.22 + 0.2 * q, -0.72)), F, P, BAR
    W, F, P = grip((0.006, -ROPE_X - 0.012, z + 0.082), (-0.52, -0.82, 0.26), (-0.85, 0.52, 0.06), 0.080, 0.034); return W, unit((0.70, 0.22 + 0.2 * q, -0.68)), F, P, BAR


BOLT, HANG_AT = v3(0.0, -0.435, 1.98), v3(0.0, -0.030, 1.085)


def hangs(t):
    """The bolt over her holds her by the ring in front of her belly; the boots stand against the rock."""
    R = {}; b = breathe(t, 2); sway_ = s1(t, 1, 0.7); up = 0.5 - 0.5 * np.cos(2 * np.pi * np.clip((t - 0.5) / 2.9, 0, 1)); up = up ** 0.7
    trunk(R, 21.0 + 0.9 * sway_, 6.2 + 0.5 * b, turn=-4.0 + 1.6 * sway_, side=1.5, breath=1.4 * b); face(R, rot(Z, -5.0 + 5.0 * up) @ rot(X, 15.0 - 44.0 * up) @ rot(Y, 3.0))
    G, T = chain(R); mv = HANG_AT + v3(0.004 * sway_, 0, -0.004 * b) - (G["pelvis"] @ MAILLON + T["pelvis"])
    legs(R, mv, (v3(0.140, -0.344, 0.665), v3(-0.125, -0.342, 0.490)), (v3(0.45, -0.60, 0.95), v3(-0.36, -0.70, 0.80)), (v3(0.18, -0.10, 1.0), v3(-0.16, -0.16, 1.0)), (v3(0.0, -1.0, -0.10), v3(0.0, -1.0, -0.16)), (3.0, 5.0))
    shoulders(R, (9.0 + b, 14.0 + b), (10.0, 12.0)); PLACES.update(maillon=HANG_AT, bolt=BOLT, hand=HANG_AT + unit(BOLT - HANG_AT) * 0.47); return R, mv


def hangs_arm(sd, t, G, T):
    h = HANG_AT + unit(BOLT - HANG_AT) * 0.47; W, F, P = grip(h, v3(0.62, -0.76, 0.20), v3(0.78, 0.62, 0.0))
    if sd == "r": return W, unit((-0.80, 0.10, -0.60)), F, P, ROUND
    f = unit(v3(-0.80, -0.34, 0.50)); p = v3(-0.44, -0.55, -0.72); w_, f, p = grip(W + v3(0.004, 0.030, -0.052), f, p, 0.076, 0.034); return w_, unit((0.86, 0.16, -0.50)), f, p, WRIST_


# ------------------------------------------------------------------ on her feet
if WAY == "walk":
    GO = 1.10 * LEN; ST = 0.62                                                                 # what she covers in the loop, how much of it a foot is on the ground


def step_(p):
    """A foot at part p of its own cycle, from the moment the heel comes down: how far it is before the hip, how high, how it is pitched, how the toes bend."""
    p = p % 1.0
    if p < ST: s = p / ST; y = GO * ST * (0.46 - s); heel = np.clip((s - 0.62) / 0.38, 0, 1) ** 1.6; pitch = 15.0 * np.clip(1 - s / 0.16, 0, 1) - 38.0 * heel; return y, 0.105 * heel + 0.010 * np.clip(1 - s / 0.16, 0, 1), pitch, 30.0 * heel
    s = (p - ST) / (1 - ST); e = s * s * (3 - 2 * s); y = GO * ST * (-0.54 + e); k = np.sin(np.pi * s); return y, 0.105 * (1 - s) ** 2 + 0.066 * k + 0.010 * s, -38.0 * (1 - s) ** 1.7 + 15.0 * s ** 1.5, 30.0 * (1 - s) ** 3


def walk(t):
    R = {}; p = t / LEN; c = 2 * np.pi * p; tw = 5.0 * np.cos(c); drop = np.cos(2 * c - 0.45)
    trunk(R, -4.5, 1.6 + 0.3 * drop, turn=0.0, side=0.0, breath=breathe(t, 1) * 0.5); R["pelvis"] = rot(Z, -tw) @ rot(X, 5.0 + 0.8 * drop) @ rot(Y, 2.6 * np.sin(c + 0.35)); R["spine_02"] = R["spine_02"] @ rot(Z, tw * 0.5) @ rot(Y, -1.3 * np.sin(c + 0.35)); R["spine_04"] = R["spine_04"] @ rot(Z, tw * 0.9) @ rot(Y, -1.3 * np.sin(c + 0.35))
    face(R, rot(Z, 1.2 * np.sin(c)) @ rot(X, 14.0 + 1.6 * drop) @ rot(Y, 1.0 * np.sin(c)))
    mv = v3(0.017 * np.sin(c + 0.35), 0.010 * np.cos(2 * c), -0.008 - 0.024 * drop); A, K_, Q, S_, Bl = [], [], [], [], []
    for sd, sg, ph in (("l", 1, 0.0), ("r", -1, 0.5)):
        y, z, pit, bl = step_(p + ph); f = rot(Z, sg * 9.0) @ rot(X, -pit); base = v3(sg * 0.082, 0.004, H("foot_l")[2] + 0.024)
        A.append(base + v3(0, -y, z)); K_.append(v3(sg * 0.10, -1.0, 0.1)); Q.append(f @ v3(0, -1.0, 0)); S_.append(f @ v3(0, 0, -1.0)); Bl.append(-bl)
    legs(R, mv, A, K_, Q, S_, Bl); shoulders(R, (-3.0, -3.0), (6.0, 6.0)); IT["c"] = c; return R, mv


def walk_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; c = IT["c"]; a = -sg * (15.0 * np.cos(c - 0.25)) + 5.0; C, at = G["spine_04"], T["spine_04"]; S = C @ H("upperarm_" + sd) + at
    d_ = rot(X, -a) @ unit(v3(sg * 0.20, -0.05, -1.0)); bend = 0.010 + 0.022 * np.sin(np.radians(np.clip(a, 0, 30)) * 3); W = S + d_ * (0.527 - bend) + v3(0, -0.012, 0)
    F = unit(d_ + v3(-sg * 0.10, -0.22, 0.0)); P = unit(v3(-sg * 0.92, 0.30, 0.0)); P = unit(P - (P @ F) * F); return W, unit(v3(sg * 0.40, 0.92, 0.0)), F, P, LOOSE


HOOK_AT, STROP = v3(0.0, -0.110, 2.02), v3(0.0, -0.150, 1.075)


def hoists(t):
    """On the hook of the winch: two strops go up from the ring at her belly, close before her face; both hands hold them, the legs hang and she turns a little and back."""
    R = {}; b = breathe(t, 2); turn = 7.0 * s1(t); sw = s1(t, 1, 0.9)
    trunk(R, 18.0 + 0.8 * sw, 4.2 + 0.4 * b, turn=0.0, side=1.0 * s1(t, 1, 2.0), breath=1.2 * b); R["pelvis"] = rot(Z, turn) @ R["pelvis"]; face(R, rot(Z, turn * 0.8 + 4.0 * s1(t, 1, 1.4)) @ rot(X, -13.0 + 5.0 * s1(t, 1, 0.4)))
    G, T = chain(R); mv = STROP - (G["pelvis"] @ MAILLON + T["pelvis"]); Q_ = rot(Z, turn + 3.0 * s1(t, 1, -0.7)); hip = {}
    A, K_, Q, S_ = [], [], [], []
    for sd, sg, k in (("l", 1, 0.0), ("r", -1, 0.8)):
        h = R["pelvis"] @ (H("thigh_" + sd) - H("pelvis")) + H("pelvis") + mv; w1 = 4.0 * s1(t, 1, 0.5 + k)
        A.append(h + Q_ @ rot(X, w1) @ v3(sg * (0.050 + 0.02 * (sg > 0)), -0.215 - 0.05 * (sg > 0), -0.795 + 0.055 * (sg > 0))); K_.append(Q_ @ v3(sg * 0.22, -1.0, 0.0)); f = Q_ @ rot(X, 27.0 + 3.0 * s1(t, 1, k)) @ rot(Z, sg * 9.0); Q.append(f @ v3(0, -1.0, 0)); S_.append(f @ v3(0, 0, -1.0))
    legs(R, mv, A, K_, Q, S_, (4.0, 4.0)); shoulders(R, (13.0 + b, 15.0 + b), (9.0, 9.0)); PLACES.update(maillon=STROP, hook=HOOK_AT); IT["Q"] = rot(Z, turn); return R, mv


def hoists_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; Q_ = IT["Q"]; u = unit(HOOK_AT - STROP); h = STROP + u * (0.400 if sd == "r" else 0.315) + Q_ @ v3(sg * 0.020, -0.004, 0)
    W, F, P = grip(h, Q_ @ v3(-sg * 0.58, -0.78, 0.24), Q_ @ v3(-sg * 0.80, 0.58, 0.0)); return W, Q_ @ unit(v3(sg * 0.52, 0.22, -0.82)), F, P, ROUND


def eased(t, *keys):
    from scipy.interpolate import PchipInterpolator
    return float(PchipInterpolator([a for a, _ in keys], [b for _, b in keys])(t))


def stands(R, t, mv, wide=0.095, front=(0.0, 0.0), out=(10.0, 14.0), soft=0.0):
    """Both boots flat on the ground."""
    A, K_, Q, S_ = [], [], [], []
    for i, (sd, sg) in enumerate((("l", 1), ("r", -1))):
        f = rot(Z, sg * out[i]); A.append(v3(sg * wide, 0.004 - front[i], H("foot_l")[2] + 0.024)); K_.append(f @ v3(0, -1.0, 0.0)); Q.append(f @ v3(0, -1.0, 0)); S_.append(v3(0, 0, -1.0))
    legs(R, mv, A, K_, Q, S_)


OUT_BY = 0.30
CORE = v3(0.0, -0.265, 1.035)                                                                  # the middle of what she holds, close to her belly; it lies across, 34 cm long, 9 cm thick


def holdsout(t):
    R = {}; b = breathe(t, 2); q = eased(t, (0, 0), (0.55, 0), (1.5, 1.0), (4.95, 1.0), (5.75, 0.0), (6.0, 0.0)); look = eased(t, (0, 0.0), (0.7, 0.0), (1.4, 1.0), (4.4, 1.0), (5.3, 0.0), (6.0, 0.0)); IT["q"] = q
    trunk(R, -1.0 - 6.0 * q, 1.4 + 1.8 * q + 0.3 * b, turn=1.5 * s1(t, 1, 0.3), side=0.8 * s1(t, 1, 1.0), breath=b)
    face(R, rot(Z, 1.5 * s1(t, 1, 0.8)) @ rot(X, 24.0 * (1 - look) + 1.0 * look + 1.0 * s1(t, 2, 0.4) + 5.0 * look * np.exp(-((t - 3.0) / 0.22) ** 2)))                      # she looks at it, then at him, and nods once
    mv = v3(0.006 * s1(t, 1, 0.5), 0.012 + 0.004 * q, 0.013 - 0.006 * q - 0.002 * b); stands(R, t, mv, front=(0.05, -0.04)); shoulders(R, (1.0 + 0.8 * b, 1.5 + 0.8 * b), (4.0 + 9.0 * q, 4.0 + 9.0 * q))
    c = CORE + v3(0.002 * s1(t, 1, 1.3), -OUT_BY * q, 0.060 * q + 0.003 * b + 0.028 * np.sin(np.pi * q)); IT["core"] = c; PLACES["core"] = c; return R, mv


def holdsout_arm(sd, t, G, T):
    """Both hands lie under its ends, the thumbs over it."""
    sg = 1 if sd == "l" else -1; c = IT["core"] + v3(sg * 0.095, 0, -0.045); F = unit(v3(-sg * 0.42, -0.86, 0.20)); P = v3(-sg * 0.30, 0.10, 0.95); P = unit(P - (P @ F) * F)
    return c - F * 0.082 - P * 0.022, unit(v3(sg * 0.62, 0.50, -0.60)), F, P, UNDER


UNDER = [(20, 34, 18), (22, 36, 20), (24, 36, 20), (26, 34, 20), (0.60, 0.62, 0.50, 10, 12)]


# ------------------------------------------------------------------ in the water of 4.3: the origin is the joint of spine_04, the surface 8 cm above it
SPINE = ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05")


def trimmed(R, give):
    G, T = chain(R); return np.asarray(give, float) - (G["spine_03"] @ H("spine_04") + T["spine_03"])


def hang_legs(R, mv, ank, knee, toe, sole, ball):
    legs(R, mv, [R["pelvis"] @ (H("thigh_" + sd) - H("pelvis")) + H("pelvis") + mv + np.asarray(a, float) for sd, a in zip("lr", ank)], knee, toe, sole, ball)


def treads(R, t, mv, wide=0.105, back=0.0):
    """Upright in the water: slow, wide strokes with the fins, one leg after the other."""
    A, K_, Q, S_, Bl = [], [], [], [], []
    for sg, p in ((1, 0.0), (-1, np.pi)):
        A.append(v3(sg * wide, back - 0.040 + 0.120 * s1(t, 1, p), -0.800 + 0.030 * s1(t, 2, p))); K_.append(v3(sg * 0.18, -1.0, 0)); Q.append(v3(sg * 0.16, -0.55 + 0.18 * s1(t, 1, p), -0.82)); S_.append(v3(0, 0.80, -0.56)); Bl.append(8.0 * s1(t, 1, p + 1.2))
    hang_legs(R, mv, A, K_, Q, S_, Bl)


def backs(t):
    """On her back, the head goes first; the legs hang a little deeper and beat from the hip."""
    R = {}; b = breathe(t, 1); flat = rot(Y, 180.0) @ rot(X, 90.0); R["pelvis"] = flat @ rot(X, 9.0 + 0.8 * s1(t, 1, 0.5)) @ rot(Z, 2.2 * s1(t, 1)) @ rot(Y, 1.0 * s1(t, 1, 1.0))
    for i, n in enumerate(SPINE): R[n] = rot(X, 1.6 - (0.6 * b if i > 1 else 0))
    face(R, flat @ rot(X, 12.0 + 1.2 * s1(t, 1, 0.4)) @ rot(Z, 3.0 * s1(t, 1, 1.9))); mv = trimmed(R, v3(0.004 * s1(t, 1, 0.5), 0.010 * s1(t, 2), 0.008 * b - 0.004)); D_ = R["pelvis"]
    A, K_, Q, S_, Bl = [], [], [], [], []
    for sg, p in ((1, 0.0), (-1, np.pi)):
        a = 15.0 * s1(t, 2, p); bend = 0.030 + 0.030 * (0.5 + 0.5 * s1(t, 2, p + 2.0)); f = D_ @ rot(X, a - 4.0); A.append(f @ v3(sg * 0.060, 0.0, -0.872 + bend)); K_.append(f @ v3(sg * 0.10, -1.0, 0.0)); g = D_ @ rot(X, a + 62.0 + 9.0 * s1(t, 2, p - 0.9)) @ rot(Z, -sg * 5.0); Q.append(g @ v3(0, -1.0, 0)); S_.append(g @ v3(0, 0, -1.0)); Bl.append(-7.0 * s1(t, 2, p - 0.5))
    hang_legs(R, mv, A, K_, Q, S_, Bl); shoulders(R, (3.0, 3.0), (12.0, 12.0)); IT["b"] = b; return R, mv


def backs_arm(sd, t, G, T):
    """Folded over the loop on her chest."""
    C, at = G["spine_04"], T["spine_04"]; b = IT["b"]; r_ = sd == "r"; lie = v3(0, -0.006 * b, 0)
    W = C @ (v3(0.075, -0.262, 1.205) if r_ else v3(-0.080, -0.236, 1.150)) + at + C @ lie; F = C @ unit(v3(0.90, 0.12, 0.10) if r_ else v3(-0.92, 0.16, -0.06)); P = C @ v3(0.10 if r_ else -0.10, 0.98, 0.0); P = unit(P - (P @ F) * F)
    return W, C @ unit(v3(-0.80 if r_ else 0.80, 0.16, -0.62)), F, P, WRIST_


PIPE_AT, PIPE_R = 0.31, 0.203


def hugs(t):
    """Both arms round the pipe, cheek and helmet against it; the pump runs and it shakes her."""
    R = {}; b = breathe(t, 2); sh = [s1(t, 34, 0.3) + 0.6 * s1(t, 37, 1.9), s1(t, 35, 2.2) + 0.7 * s1(t, 39, 0.2), s1(t, 33, 4.0) + 0.6 * s1(t, 36, 1.1)]; hard = 0.55 + 0.45 * (0.5 + 0.5 * s1(t, 1, 0.6)); IT["sh"] = [v * hard for v in sh]
    R["pelvis"] = rot(Z, -3.0) @ rot(X, 4.0 + 0.5 * s1(t, 1) + 0.18 * sh[0] * hard) @ rot(Y, 1.0)
    for i, n in enumerate(SPINE): R[n] = rot(X, 2.2 - (0.9 * b if i in (2, 3) else 0) + 0.08 * sh[1] * hard)
    face(R, rot(Z, 64.0) @ rot(X, 8.0 + 0.30 * sh[2] * hard) @ rot(Y, -6.0 + 0.25 * sh[0] * hard)); mv = trimmed(R, v3(0.0012 * sh[0] * hard, 0.022 + 0.0010 * sh[1] * hard, 0.004 * b + 0.0010 * sh[2] * hard)); A, K_, Q, S_, Bl = [], [], [], [], []
    for sg, p in ((1, 0.0), (-1, 1.9)):
        A.append(v3(sg * 0.120, 0.150 + 0.020 * s1(t, 1, p), -0.800 + 0.010 * s1(t, 1, p + 1))); K_.append(v3(sg * 0.42, -1.0, 0)); Q.append(v3(sg * 0.20, -0.30 + 0.06 * s1(t, 1, p), -0.93)); S_.append(v3(0, 0.93, -0.30)); Bl.append(5.0 * s1(t, 1, p + 1.2))
    hang_legs(R, mv, A, K_, Q, S_, Bl); shoulders(R, (8.0, 6.0), (22.0, 22.0)); return R, mv


def hugs_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; a = np.radians(128.0 if sd == "l" else 122.0); r_ = PIPE_R + 0.044; z = 0.225 if sd == "l" else 0.115; j = IT["sh"]; out = v3(sg * np.sin(a), np.cos(a), 0.0)
    W = v3(0, -PIPE_AT, z) + out * r_ + v3(0.0008 * j[0], 0.0008 * j[1], 0.0008 * j[2]); F = unit(v3(sg * np.cos(a), -np.sin(a), 0.10 if sd == "l" else -0.06) - out * 0.30); P = -out; P = unit(P - (P @ F) * F); return W, unit(v3(sg * 1.0, 0.10, -0.35)), F, P, FLAT_ON


FLAT_ON = [(16, 22, 14), (15, 22, 14), (16, 24, 15), (18, 26, 16), (0.62, 0.30, 0.66, 6, 10)]
BOX_AT = v3(0.0, -0.300, 0.030)                                                                # the middle of the lunch box: 23 cm across her, 16 deep, 7 high


def holds(t):
    R = {}; b = breathe(t, 2); up = eased(t, (0, 0.0), (1.85, 0.0), (2.25, 1.0), (3.05, 1.0), (3.6, 0.0), (5.0, 0.0)); IT["b"] = b
    R["pelvis"] = rot(Z, 2.0 * s1(t, 1)) @ rot(X, -7.0 + 1.2 * s1(t, 1, 0.8)) @ rot(Y, 1.2 * s1(t, 1, 2.1))
    for i, n in enumerate(SPINE): R[n] = rot(X, 3.2 - (1.5 * b if i in (2, 3) else 0) + (1.0 * b if i == 4 else 0))
    face(R, rot(Z, 3.0 * s1(t, 1, 1.2) * (1 - up) + 6.0 * up) @ rot(X, 37.0 * (1 - up) - 9.0 * up) @ rot(Y, 2.0 * s1(t, 1, 0.2))); mv = trimmed(R, v3(0.004 * s1(t, 1, 0.5), 0.004 * s1(t, 1), 0.010 * b - 0.005)); treads(R, t, mv, back=0.03)
    shoulders(R, (3.0 + b, 3.0 + b), (8.0, 8.0)); IT["box"] = BOX_AT + v3(0.004 * s1(t, 1, 0.9), 0.003 * s1(t, 2, 0.4), 0.008 * b - 0.004); PLACES["box"] = IT["box"]; return R, mv


def holds_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; h = IT["box"] + v3(sg * 0.121, 0.010, -0.012); F = unit(v3(-sg * 0.10, -0.93, -0.16)); P = v3(-sg * 0.90, 0.0, 0.42); P = unit(P - (P @ F) * F); return h - F * 0.070 - P * 0.026, unit(v3(sg * 0.66, 0.46, -0.60)), F, P, FLAT_ON


POINT_ = [(4, 5, 4), (60, 80, 40), (66, 82, 42), (68, 80, 42), (0.60, 0.70, 0.30, 26, 30)]


def points(t):
    R = {}; b = breathe(t, 1); q = eased(t, (0, 0.0), (0.12, 0.0), (0.80, 1.0), (1.95, 1.0), (2.75, 0.0), (3.0, 0.0)); IT["q"] = q
    R["pelvis"] = rot(Z, 2.5 * s1(t, 1) + 5.0 * q) @ rot(X, -9.0 - 3.0 * q) @ rot(Y, 1.5 * s1(t, 1, 2.1) - 3.0 * q)
    for i, n in enumerate(SPINE): R[n] = rot(X, 2.0 - (1.4 * b if i in (2, 3) else 0) - 0.8 * q) @ rot(Z, 0.8 * q)
    face(R, rot(Z, 3.0 * s1(t, 1, 1.2) * (1 - q)) @ rot(X, 1.0 - 30.0 * q) @ rot(Y, -3.0 * q)); mv = trimmed(R, v3(0.006 * s1(t, 1, 0.5), 0.006 * s1(t, 1), 0.010 * b - 0.005 + 0.012 * q)); treads(R, t, mv)
    shoulders(R, (2.0, 3.0 + 17.0 * q), (2.0, 4.0 + 6.0 * q)); return R, mv


def points_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; q = IT["q"]; p = 0.0 if sd == "l" else 0.5; W = v3(sg * (0.390 + 0.045 * s1(t, 2, p)), -0.200 + 0.050 * s1(t, 2, p + np.pi / 2), -0.035 + 0.012 * s1(t, 4, p)); F, P = unit(v3(sg * 0.62, -0.76, -0.05 + 0.10 * s1(t, 2, p))), v3(-sg * 0.12 * s1(t, 2, p), -0.18, -0.97)
    if sd == "l": return W, unit(v3(0.62, 0.40, -0.68)), F, unit(P - (P @ F) * F), SCULL
    C, at = G["spine_05"], T["spine_05"]; S = G["clavicle_r"] @ H("upperarm_r") + T["clavicle_r"] if "clavicle_r" in G else C @ H("upperarm_r") + at; d_ = unit(v3(0.02, -np.cos(np.radians(60.0)), np.sin(np.radians(60.0)))); W1 = S + d_ * 0.500; k = q * q * (3 - 2 * q); mid = np.sin(np.pi * k)
    W = W * (1 - k) + W1 * k + v3(-0.03, -0.10, 0.02) * mid; F = unit(F * (1 - k) + d_ * k + v3(0, -0.15, 0) * mid); P = P * (1 - k) + v3(0.70, -0.62, -0.36) * k; P = unit(P - (P @ F) * F); fi = [tuple(x * (1 - k) + y * k for x, y in zip(a_, b_)) for a_, b_ in zip(SCULL, POINT_)]
    return W, unit(v3(-0.62, 0.40, -0.68) * (1 - k) + v3(-0.60, 0.20, -0.60) * k), F, P, fi


# ------------------------------------------------------------------ two men at the edge
def leans(t):
    """Ruiz: down on his right heel, the right knee and the right hand on the ground, the left boot in front with its toes at the edge; he looks down past it."""
    R = {}; b = breathe(t, 2); sw = s1(t, 1, 0.4); yaw = 9.0 * s1(t, 1, 1.0) + 3.0 * s1(t, 2, 0.2)
    R["pelvis"] = rot(Z, -4.0 + 0.8 * sw) @ rot(X, 41.0 + 0.6 * b) @ rot(Y, 1.0)
    for n, c in zip(SPINE, (4.0, 5.0, 5.0, 4.0, 2.0)): R[n] = rot(X, c - 0.5 * b) @ rot(Z, 0.8 + 0.05 * yaw) @ rot(Y, -0.8)
    face(R, rot(Z, yaw) @ rot(X, 55.0 + 2.5 * s1(t, 1, 2.2)) @ rot(Y, 3.0 * sw)); kn = v3(-0.140, -0.175, 0.066); hr = kn + unit(v3(0.055, 0.830, 0.560)) * np.linalg.norm(H("calf_r") - H("thigh_r")); mv = hr - (R["pelvis"] @ (H("thigh_r") - H("pelvis")) + H("pelvis"))
    an = kn + unit(v3(0.02, 0.985, 0.075)) * np.linalg.norm(H("foot_r") - H("calf_r")); x0 = v3(1, 0, 0); R["thigh_r"] = ("G", pair(nz(H("calf_r") - H("thigh_r")), x0, nz(kn - hr), x0)); R["calf_r"] = ("G", pair(nz(H("foot_r") - H("calf_r")), x0, nz(an - kn), x0)); R["foot_r"] = ("G", rot(X, 60.0) @ rot(Z, -4.0)); R["ball_r"] = rot(X, -50.0)
    hl = R["pelvis"] @ (H("thigh_l") - H("pelvis")) + H("pelvis") + mv; a = v3(0.150, -0.330, H("foot_l")[2] + 0.022); o = free_leg("l", hl, a - hl, v3(0.26, -0.75, 0.90), v3(0.16, -0.985, 0), v3(0, 0, -1.0)); R["thigh_l"], R["calf_l"], R["foot_l"] = ("G", o[0]), ("G", o[1]), ("G", o[2]); IT["knee"] = o[3]
    shoulders(R, (2.0 + b, 3.0 + b), (8.0, 6.0)); PLACES.update(edge=v3(0, -0.52, 0), hand=v3(-0.262, -0.385, 0)); return R, mv


def leans_arm(sd, t, G, T):
    if sd == "r": F = unit(v3(-0.22, -0.97, -0.10)); P = v3(0.0, 0.10, -1.0); P = unit(P - (P @ F) * F); return v3(-0.250, -0.318, 0.050), unit(v3(-0.62, 0.55, 0.20)), F, P, SPREAD
    k = IT["knee"]; F = unit(v3(-0.72, -0.40, -0.55)); P = v3(-0.30, 0.45, -0.80); P = unit(P - (P @ F) * F); return k + v3(-0.030, -0.040, 0.078 + 0.002 * breathe(t, 2)), unit(v3(0.90, 0.30, -0.10)), F, P, WRIST_


SPREAD = [(4, 6, 4), (4, 6, 4), (5, 8, 5), (7, 10, 6), (0.55, 0.10, 0.80, 4, 6)]
CABLE_Z, FAR_, NEAR_ = 1.200, -0.545, -0.175


def hauls(t):
    """Hale: back on his heels, the cable runs at chest height from the hole to him and past his right side; one hand after the other goes out, grips and brings it in."""
    R = {}; b = breathe(t, 2); p = t / LEN; sw = np.cos(2 * np.pi * p); IT["p"] = p
    trunk(R, 12.0 + 1.2 * np.cos(4 * np.pi * p), 1.2 + 0.4 * b, turn=11.0 * sw, side=0.0, breath=0.6 * b); face(R, rot(Z, 2.0 * s1(t, 1)) @ rot(X, 9.0 + 1.5 * s1(t, 2, 0.6))); mv = v3(0.006 * sw, 0.110 + 0.010 * np.cos(4 * np.pi * p), -0.045 - 0.004 * b)
    A, K_, Q, S_ = [], [], [], []
    for sg, y, o_ in ((1, -0.170, 14.0), (-1, 0.060, 24.0)): f = rot(Z, sg * o_) @ rot(X, -7.0); A.append(v3(sg * 0.165, y, H("foot_l")[2] + 0.024)); K_.append(rot(Z, sg * o_) @ v3(0, -1.0, 0.05)); Q.append(f @ v3(0, -1.0, 0)); S_.append(f @ v3(0, 0, -1.0))
    legs(R, mv, A, K_, Q, S_); shoulders(R, (3.0 + b, 3.0 + b), (8.0 - 7.0 * sw, 8.0 + 7.0 * sw)); PLACES["cable"] = v3(0, FAR_, CABLE_Z); return R, mv


def hauls_arm(sd, t, G, T):
    sg = 1 if sd == "l" else -1; p = (IT["p"] + (0.0 if sd == "l" else 0.5)) % 1.0                                   # 0: this hand has just gripped it far out
    if p < 0.56: k = p / 0.56; k = k * k * (3 - 2 * k) * 0.35 + k * 0.65; y, lift, op = FAR_ + (NEAR_ - FAR_) * k, 0.0, 0.0
    else: k = (p - 0.56) / 0.44; e = k * k * (3 - 2 * k); y, lift, op = NEAR_ + (FAR_ - NEAR_) * e, 0.060 * np.sin(np.pi * k), np.sin(np.pi * k) ** 0.6
    h = v3(sg * 0.055 * op, y, CABLE_Z + lift); F = unit(v3(-sg * 0.88, -0.34, 0.16 + 0.25 * op)); P = v3(0.0, -0.40, -0.90) if sd == "l" else v3(0.0, -0.40, -0.90); P = unit(P - (P @ F) * F); W = h - F * 0.070 - P * 0.036
    return W, unit(v3(sg * 0.52, 0.42, -0.74)), F, P, [tuple(x * (1 - 0.55 * op) for x in f_) if len(f_) == 3 else f_ for f_ in ROUND]


def dive(t): return globals()[WAY](t)


def dive_arm(sd, t, S, G, T): return globals()[WAY + "_arm"](sd, t, G, T)


def write_():
    act = bpy.data.actions.new(NAME); arm.animation_data_create(); arm.animation_data.action = act; sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, N; pb = arm.pose.bones; last = {}
    for f in range(0, N + 1):
        o, G, T, mv = solve((f % N) / FPS)
        for n, R_ in o.items():
            if np.abs(R_ - np.eye(3)).max() < 1e-7 and n != "pelvis" and n not in last: continue
            m = M[n][:3, :3]; q = Matrix((m.T @ R_ @ m).tolist()).to_quaternion()
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q; p = pb[n]; p.rotation_mode = "QUATERNION"; p.rotation_quaternion = q; p.keyframe_insert("rotation_quaternion", frame=f)
            if n == "pelvis": p.location = (m.T @ mv / U).tolist(); p.keyframe_insert("location", frame=f)
    for o in bpy.data.objects: o.select_set(o is arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=OUT_, use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="LIMBNODE", bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                             bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0, use_armature_deform_only=False, apply_unit_scale=True)
    print("%s: %.3f s, %d frames at %d, %d KB" % (NAME, N / FPS, N + 1, FPS, os.path.getsize(OUT_) // 1024))
    for t in (0.0, LEN / 2):
        solve(t); print("t %.2f" % t, {k: np.round(np.array([-v[1], v[0], v[2]]) * 100, 1).tolist() for k, v in PLACES.items()}, "cm: ahead, to her left, up")


if __name__ == "__main__":
    write_()
