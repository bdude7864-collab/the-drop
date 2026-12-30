"""Finds how Eli's hand holds something flat by its edge: four fingers side by side behind it, the thumb in front.

    tools\\td model blender/eli_arms/fit_sheet.py -- [picture.png]

Prints the angles for TDHands::Angles[HoldSheet] and its seat (Body/TDHandsComponent.cpp). It needs neither SciPy nor the old
machine: the hand comes from review/q/MH_EliLow_Body.fbx.
"""
import os, pickle, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
ROOT = os.path.dirname(os.path.dirname(HERE)) + "/"
sys.path.insert(0, HERE)
import rigdata

_load, KEPT = rigdata.load, os.path.join(os.environ.get("TEMP", "."), "td_hand_low.pkl")


def load(path, cache):
    """The same as rigdata.load, kept in this machine's own folder for things that may go."""
    if os.path.exists(KEPT):
        return pickle.load(open(KEPT, "rb"))
    real = pickle.dump
    pickle.dump = lambda d, f: None
    keep, rigdata.open = getattr(rigdata, "open", None), lambda *a: None
    try:
        d = _load(path, cache)
    finally:
        pickle.dump = real
        del rigdata.open
    pickle.dump(d, open(KEPT, "wb"))
    return d


rigdata.U, rigdata.load = ROOT, load
import fit
from fit import H, FINGERS, TB, deltas, norm, normals, part, posed

F, T, P = H.B.T
GLOVE, THICK = 0.0018, 0.0006                        # the glove's leather on either side, and the sheet
TURN = 58.0                                          # how far the fingertips have turned from the back of the hand towards the palm
BENDS = {"index": (22.0, 10.0), "middle": (24.0, 11.0), "ring": (25.0, 12.0), "pinky": (24.0, 12.0)}
SPREAD = {"index": 3.0, "middle": 0.0, "ring": -1.0, "pinky": -4.0}
s, c = np.sin(np.radians(TURN)), np.cos(np.radians(TURN))
AWAY, POINTS = s * F - c * P, c * F + s * P          # from the thumb to the fingers, and the way that the fingers lie behind the sheet


def simplex(f, x, step, turns=500):
    """Nelder and Mead, as short as it goes."""
    S = [np.array(x, float)] + [np.array(x, float) + np.eye(len(x))[i] * step[i] for i in range(len(x))]
    V = [f(q) for q in S]
    for _ in range(turns):
        o = np.argsort(V)
        S, V = [S[i] for i in o], [V[i] for i in o]
        if V[-1] - V[0] < 1e-5:
            break
        m = np.mean(S[:-1], 0)
        r = 2 * m - S[-1]
        fr = f(r)
        if fr < V[0]:
            e = 3 * m - 2 * S[-1]
            fe = f(e)
            S[-1], V[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < V[-2]:
            S[-1], V[-1] = r, fr
        else:
            k = 0.5 * (m + S[-1])
            fk = f(k)
            if fk < V[-1]:
                S[-1], V[-1] = k, fk
            else:
                S = [S[0]] + [0.5 * (S[0] + q) for q in S[1:]]
                V = [V[0]] + [f(q) for q in S[1:]]
    return S[0], V[0]


pose = {f: [(TURN - sum(BENDS[f]), SPREAD[f], 0.0), (BENDS[f][0], 0.0, 0.0), (BENDS[f][1], 0.0, 0.0)] for f in FINGERS[:4]}
pose["thumb"] = [(0.0, 0.0, 0.0)] * 3
tips = {f: part(f + "_03") for f in FINGERS}
last = {f: part(f + "_02", f + "_03") for f in FINGERS}

# the four pads lie in one plane: the middle finger's says where that is, the others bend at the knuckle until they reach it
plane = (posed(pose)[tips["middle"]] @ AWAY).min()
for f in ("index", "ring", "pinky"):
    lo, hi = pose[f][0][0] - 26.0, pose[f][0][0] + 26.0
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        p = dict(pose)
        p[f] = [(mid, SPREAD[f], 0.0)] + pose[f][1:]
        here = (posed(p)[last[f]] @ AWAY).min()
        lo, hi = (mid, hi) if here > plane else (lo, mid)
    pose[f] = [(0.5 * (lo + hi), SPREAD[f], 0.0)] + pose[f][1:]

V = posed(pose)
back = [V[tips[f]].mean(0) for f in ("index", "middle")]
front = plane - 2 * GLOVE - THICK                    # where the ball of the thumb has to be
mean = 0.55 * back[0] + 0.45 * back[1] - POINTS * 0.004
target = mean + AWAY * (front - mean @ AWAY)
others = part("index", "middle", "ring", "pinky", "hand") & ~part("thumb")
N = normals(V)
tree = fit.cKDTree(V[others])
oV, oN = V[others], N[others]
m = part("thumb_02", "thumb_03")
t3 = part("thumb_03")
pad0 = (H.V[t3] - H.h("thumb_03")) @ TB[:, 2]
pad = np.flatnonzero(t3)[pad0 > np.percentile(pad0, 72)]
BOUNDS = np.array([(-25, 60), (-60, 30), (-60, 60), (0, 40), (-8, 45)], float)
NATURAL, EASE = np.array([12.0, -14.0, -12.0, 12.0, 14.0]), np.array([3.0, 3.0, 2.6, 1.6, 1.6])


def cost(x, full=False):
    x = np.clip(x, BOUNDS[:, 0], BOUNDS[:, 1])
    D = deltas(dict(pose, thumb=[(x[0], x[1], x[2]), (x[3], 0, 0), (x[4], 0, 0)]))
    W = H.skin(D)
    ball = W[pad]
    off = (ball.mean(0) - target) * 1000
    deep = (ball @ AWAY).max() * 1000 - front * 1000
    faces = D["thumb_03_l"][0] @ TB[:, 2] @ AWAY     # 1: the ball presses straight against the sheet
    dd, i = tree.query(W[m])
    gap = ((W[m] - oV[i]) * oN[i]).sum(1) * 1000 - 2000 * GLOVE
    inside = np.minimum(np.where(dd < 0.02, gap, 0), 0)
    through = np.maximum((W[m] @ AWAY - front) * 1000, 0)
    side = off - (off @ AWAY) * AWAY
    v = 0.05 * (side ** 2).sum() + 1.2 * deep ** 2 + 22 * (1 - faces) + (inside ** 2).sum() / 50 + (through ** 2).sum() / 30
    v += 0.012 * (((x - NATURAL) / EASE) ** 2).sum()
    return (v, deep, np.linalg.norm(side), faces, x, W) if full else v


starts = [NATURAL, (30, -30, 10, 15, 20), (5, -40, -20, 20, 10), (35, 0, -20, 10, 25), (20, -20, -45, 15, 20)]
best = min((simplex(cost, a, (10, -10, 12, 8, 8)) for a in starts), key=lambda r: r[1])
v, deep, side, faces, x, W = cost(best[0], True)
pose["thumb"] = [(x[0], x[1], x[2]), (x[3], 0.0, 0.0), (x[4], 0.0, 0.0)]
print("thumb: cost %.1f, %.1f mm off the sheet, %.1f mm beside its place, presses %.2f" % (v, deep, side, faces))
held = W[pad].mean(0) + AWAY * (GLOVE + 0.5 * THICK) - H.wrist
print("seat: %.1f along, %.1f deep, %.1f towards the thumb; the fingertips turn by %.0f degrees" % (held @ F * 100, held @ P * 100, held @ T * 100, TURN))
for f in FINGERS:
    print(f + ": {" + ", ".join("{%.1ff, %.1ff, %.1ff}" % tuple(a) for a in pose[f]) + "}")

out = [a for a in sys.argv if a.endswith(".png")]
if out:
    from handlib import render
    at = H.wrist + held
    up = norm(0.8 * T + 0.25 * POINTS)
    up = norm(up - AWAY * (up @ AWAY))
    along = np.cross(AWAY, up) * (1 if np.cross(AWAY, up) @ POINTS > 0 else -1)
    edge = at - along * 0.024
    a, b = edge - up * 0.17, edge + up * 0.10
    sheet = np.array([a, b, b + along * 0.21, a + along * 0.21])
    skin = (0.42, 0.30, 0.20)
    render([(W, H.F, skin, 0.6), (sheet, [(0, 1, 2, 3)], (0.8, 0.78, 0.7), 0.8, False)], out[0], at - AWAY * 0.55 + along * 0.05 + up * 0.10, at + along * 0.03, lens=70,
           res=(700, 600), up=tuple(up), light=tuple(-AWAY * 0.5 + up * 0.5))
    render([(W, H.F, skin, 0.6), (sheet, [(0, 1, 2, 3)], (0.8, 0.78, 0.7), 0.8, False)], out[0].replace(".png", "_b.png"), at + T * 0.5 - along * 0.2 - AWAY * 0.12, at, lens=70,
           res=(700, 600), up=tuple(norm(AWAY)), light=tuple(T * 0.6 - AWAY * 0.3))
