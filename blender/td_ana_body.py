"""THE DROP - Ana's body: a real person's proportions, her face, its expressions, and the solver that puts her into a pose.

The base is Epic's archetype person, which ships with Unreal 5.8's MetaHuman plugin (MetaHumanCoreTechLib/Content/ArchetypeDNA)
and is licensed for use in Unreal projects: a body and head mesh with skin weights (body_head_combined.dna) and the face with its
expression rig (SKM_Face.dna). This file reads both DNA files itself, so neither the editor nor the plugin has to run. She is
scaled to 1.68 m, gets her own features (features()) and an expression worked out by the face rig (moves()).

Her own space: metres, Z up, origin on the floor under the hips, lying with the head towards -X and her right side towards -Y; the
wall is at +Y 0.307, the heating pipe at +Y 0.272 and 0.20 up. The rest pose stands upright, faces -Y and has her left at +X.

A pose (td_ana_poses.py) says where the limbs go: the trunk's directions, wrists, elbows, ankles, knees, the hands' directions, finger
curls. solve() turns that into a rotation and a place for every joint, skin() moves the vertices, settle() presses the soft parts
flat on the floor, against the wall and under the wardrobe.
"""
import math
import os
import pickle
import struct

import numpy as np

import td_ana_poses as poses

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("TD_ANA_WORK") or os.path.join(HERE, "..", "export", "ana", "work")
DNA_DIR = os.environ.get("TD_ANA_DNA") or ("C:/Program Files/Epic Games/UE_5.8/Engine/Plugins/MetaHuman/MetaHumanCoreTechLib/Content/"
                                           "ArchetypeDNA/")
SCALE = 1.68 / 1.597
os.makedirs(WORK, exist_ok=True)


# --------------------------------------------------------------- the DNA files
class Reader:
    def __init__(s, d, o=0): s.d, s.o = d, o
    def u16(s): v = struct.unpack_from('>H', s.d, s.o)[0]; s.o += 2; return v
    def u32(s): v = struct.unpack_from('>I', s.d, s.o)[0]; s.o += 4; return v
    def arr(s, t):
        n = s.u32(); a = np.frombuffer(s.d, '>' + t, n, s.o); s.o += a.nbytes; return a.astype(t)
    def st(s): n = s.u32(); v = s.d[s.o:s.o + n].decode('latin1'); s.o += n; return v
    def strs(s): return [s.st() for _ in range(s.u32())]
    def v3(s): return np.stack([s.arr('f4'), s.arr('f4'), s.arr('f4')], 1)
def load(p):
    d = open(p, 'rb').read()
    n = struct.unpack_from('>I', d, 7)[0]
    sec, o = {}, 11
    for _ in range(n):
        name = d[o:o + 4].decode(); off, size = struct.unpack_from('>II', d, o + 8); sec[name] = (off, size); o += 16
    r = Reader(d, sec['defn'][0]); out = {}
    def lodmap():
        l = r.arr('u2'); idx = [r.arr('u2') for _ in range(r.u32())]; return l, idx
    out['lodJ'], out['lodB'], out['lodA'], out['lodM'] = lodmap(), lodmap(), lodmap(), lodmap()
    out['gui'], out['raw'], out['joints'], out['bs'], out['am'], out['meshes'] = (r.strs() for _ in range(6))
    out['mbs'] = (r.arr('u2'), r.arr('u2')); out['hier'] = r.arr('u2'); out['T'] = r.v3(); out['Rt'] = r.v3()
    r = Reader(d, sec['geom'][0]); ms = []
    for _ in range(r.u32()):
        mark = r.o; off = r.u32()
        m = dict(P=r.v3()); m['uv'] = np.stack([r.arr('f4'), r.arr('f4')], 1); m['N'] = r.v3()
        m['lp'], m['lt'], m['ln'] = r.arr('u4'), r.arr('u4'), r.arr('u4')
        m['faces'] = [r.arr('u4') for _ in range(r.u32())]
        m['maxinf'] = r.u16()
        m['sw'] = [(r.arr('f4'), r.arr('u2')) for _ in range(r.u32())]
        bt = []
        for _ in range(r.u32()):
            dl = r.v3(); vi = r.arr('u4'); ch = r.u16(); bt.append((ch, vi, dl))
        m['bs'] = bt; ms.append(m)
    out['mesh'] = ms; out['sec'] = sec
    return out


def behaviour(p, sec):
    r = Reader(open(p, 'rb').read(), sec['bhvr'][0])
    c = dict(psd=r.u16())
    c['cond'] = [r.arr('u2'), r.arr('u2'), r.arr('f4'), r.arr('f4'), r.arr('f4'), r.arr('f4')]
    c['psdm'] = [r.arr('u2'), r.arr('u2'), r.arr('f4')]
    c['rows'], c['cols'] = r.u16(), r.u16()
    g = []
    for _ in range(r.u32()):
        g.append(dict(lods=r.arr('u2'), inp=r.arr('u2'), out=r.arr('u2'), val=r.arr('f4'), joints=r.arr('u2')))
    c['groups'] = g
    return c

def euler(d):
    a, b, c = np.radians(d)
    cx, sx, cy, sy, cz, sz = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X

class FaceRig:
    def __init__(s, path):
        s.d = load(path); s.b = behaviour(path, s.d['sec']); s.names = s.d['joints']; s.par = s.d['hier'].astype(int)
        s.ctrl = {n.replace('CTRL_expressions.', ''): i for i, n in enumerate(s.d['raw'])}
        n = len(s.names)
        s.L0 = np.array([euler(e) for e in s.d['Rt'].astype(float)]); s.T0 = s.d['T'].astype(float)
        s.M0 = s.world(np.zeros((n, 9)))
    def world(s, delta):
        n = len(s.names); M = np.zeros((n, 4, 4)); done = np.zeros(n, bool)
        def go(k):
            if done[k]: return
            p = s.par[k]
            R = s.L0[k] @ euler(delta[k, 3:6]) @ np.diag(1 + delta[k, 6:9])
            m = np.eye(4); m[:3, :3] = R; m[:3, 3] = s.T0[k] + delta[k, :3]
            if p != k:
                go(p); m = M[p] @ m
            M[k] = m; done[k] = True
        for k in range(n): go(k)
        return M
    def deltas(s, **e):
        raw = np.zeros(len(s.d['raw']))
        q = [i for i, n in enumerate(s.d['raw']) if n.endswith('.qw')]
        raw[q] = 1.0
        for k, v in e.items(): raw[s.ctrl[k]] = v
        c = np.zeros(1200); c[:len(raw)] = raw
        rows, cols, vals = s.b['psdm']
        prod = {}
        for a, b_, v in zip(rows, cols, vals): prod[a] = prod.get(a, 1.0) * c[b_] * v
        for a, v in prod.items(): c[a] = min(max(v, 0.0), 1.0)
        s.last = c
        out = np.zeros(len(s.names) * 9)
        for g in s.b['groups']:
            if not len(g['out']): continue
            m = g['val'].reshape(len(g['out']), len(g['inp']))
            out[g['out']] += m @ c[g['inp']]
        return out.reshape(-1, 9)
    def move(s, mesh, M):
        """Vertex positions of a mesh under joint matrices M (cm, DNA space)."""
        S = M @ np.linalg.inv(s.M0)
        P = mesh['P'].astype(float); out = np.zeros_like(P)
        for i, (w, j) in enumerate(mesh['sw']):
            for a, k in zip(w, j): out[i] += a * (S[k, :3, :3] @ P[i] + S[k, :3, 3])
        return out


# --------------------------------------------------------------- the base person
z = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1) / 100 * SCALE
def world_joints(d):
    L = np.array([euler(e) for e in d['Rt'].astype(float)]); T = d['T'].astype(float); par = d['hier'].astype(int); n = len(par)
    M = [None] * n
    def go(k):
        if M[k] is None:
            m = np.eye(4); m[:3, :3] = L[k]; m[:3, 3] = T[k]
            M[k] = m if par[k] == k else go(par[k]) @ m
        return M[k]
    for k in range(n): go(k)
    return np.array(M)
def quads(m):
    return [tuple(int(x) for x in m['lp'][f]) for f in m['faces']], [tuple(int(x) for x in m['lt'][f]) for f in m['faces']]
def tri(Q):
    return np.array([(q[0], q[k], q[k + 1]) for q in Q for k in range(1, len(q) - 1)])
def weights(m, k=12):
    n = len(m['sw']); J, W = np.zeros((n, k), int), np.zeros((n, k))
    for i, (w, j) in enumerate(m['sw']):
        o = np.argsort(-w)[:k]; J[i, :len(o)] = j[o]; W[i, :len(o)] = w[o]
    return J, W / W.sum(1, keepdims=True)
def build():
    b = load(DNA_DIR + 'body_head_combined.dna'); m = b['mesh'][0]
    M = world_joints(b); par = b['hier'].astype(int); par[0] = -1
    Q, QT = quads(m); J, W = weights(m)
    out = dict(V=z(m['P'].astype(float)), Q=Q, QT=QT, UV=m['uv'].astype(float), F=tri(Q), FT=tri(QT), J=J, W=W, names=b['joints'], parent=par, P=z(M[:, :3, 3]), nhead=24049)
    out['axes'] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ M[:, :3, :3]
    return out


def g(P, c, r):
    d = (P - np.array(c)) / np.array(r)
    return np.exp(-np.sum(d * d, 1) * 1.6)
def features(P):
    """What makes the average head Ana's: small warps of the space round it (rest pose, face towards -Y)."""
    P = P.copy(); X = P.copy(); ax = np.abs(P[:, 0]); s = np.sign(P[:, 0]); S = np.stack([ax, P[:, 1], P[:, 2]], 1)
    o = np.zeros_like(P)                     # in mirrored space: x is outwards
    def move(c, r, d, w=None):
        k = g(S, c, r) if w is None else w
        nonlocal o
        o += k[:, None] * np.array(d)
    # narrower head and lower face
    k = np.clip((P[:, 2] - 1.44) / 0.05, 0, 1)
    o[:, 0] += -0.028 * ax * k
    move((0.052, -0.045, 1.505), (0.030, 0.045, 0.026), (-0.0030, 0.0, 0.0))        # jaw corner in
    move((0.045, -0.085, 1.527), (0.020, 0.024, 0.020), (-0.0026, 0.0022, 0.0))     # hollow under the cheekbone
    move((0.056, -0.082, 1.560), (0.018, 0.022, 0.012), (0.0014, -0.0010, 0.0010))  # cheekbone
    # nose: slimmer, a straight high bridge with a hint of a bump, the tip a little longer
    k = g(S, (0.0, -0.122, 1.540), (0.026, 0.022, 0.022)); o[:, 0] += -0.17 * ax * k
    k = g(S, (0.0, -0.112, 1.566), (0.014, 0.016, 0.022)); o[:, 0] += -0.10 * ax * k
    move((0.0, -0.119, 1.566), (0.010, 0.014, 0.014), (0, -0.0026, 0))
    move((0.0, -0.127, 1.556), (0.009, 0.012, 0.007), (0, -0.0012, 0))
    move((0.0, -0.133, 1.541), (0.012, 0.014, 0.010), (0, -0.0012, -0.0012))
    # mouth: less full, a touch wider
    k = g(S, (0.0, -0.118, 1.512), (0.034, 0.020, 0.012)); o[:, 1] += 0.0022 * k; o[:, 0] += 0.035 * ax * k
    move((0.0, -0.120, 1.518), (0.020, 0.014, 0.005), (0, 0.0006, -0.0009))
    # chin: longer, squarer
    move((0.0, -0.105, 1.478), (0.026, 0.026, 0.018), (0, -0.0012, -0.0026))
    move((0.017, -0.100, 1.476), (0.012, 0.018, 0.012), (0.0012, 0, 0))
    # 38 and tired: folds beside the mouth, a little weight under the jaw, bags under the eyes
    move((0.030, -0.112, 1.524), (0.006, 0.014, 0.012), (0.0, 0.0012, 0.0))
    move((0.037, -0.098, 1.500), (0.010, 0.016, 0.010), (0.0008, -0.0008, -0.0012))
    move((0.030, -0.105, 1.553), (0.014, 0.012, 0.0045), (0.0, -0.0009, -0.0004))
    move((0.030, -0.104, 1.5455), (0.014, 0.012, 0.0035), (0.0, 0.0008, 0.0))
    # brows a little lower and straighter
    move((0.032, -0.108, 1.592), (0.022, 0.016, 0.008), (0, -0.0008, -0.0012))
    X[:, 0] += s * o[:, 0]; X[:, 1:] += o[:, 1:]
    return X


_FACE = None
def face_rig():
    global _FACE
    if _FACE is None:
        _FACE = FaceRig(DNA_DIR + 'SKM_Face.dna')
    return _FACE


def tris(m):
    return np.array([(v[0], v[k], v[k + 1]) for f in m['faces'] for v in [m['lp'][f]] for k in range(1, len(v) - 1)]), np.array([(v[0], v[k], v[k + 1]) for f in m['faces'] for v in [m['lt'][f]] for k in range(1, len(v) - 1)])
def moves(which, meshes=('head_lod0_mesh', 'teeth_lod1_mesh', 'eyeLeft_lod1_mesh', 'eyeRight_lod1_mesh', 'eyelashes_lod0_mesh')):
    """For every mesh: rest places and moved places, metres, Z up."""
    c = os.path.join(WORK, 'expr_%s.pkl' % which)
    key = repr(sorted(poses.EXPR[which].items())) + repr(meshes)
    if os.path.exists(c):
        k, o = pickle.load(open(c, 'rb'))
        if k == key: return o
    f = face_rig(); M = f.world(f.deltas(**poses.EXPR[which])); out = {}
    for n in meshes:
        m = f.d['mesh'][f.d['meshes'].index(n)]
        out[n] = (z(m['P'].astype(float)), z(f.move(m, M)))
    pickle.dump((key, out), open(c, 'wb'))
    return out


V = lambda *a: np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def frame(d, s):
    """A right-handed frame: first axis d, second as near to s as it can be."""
    x = unit(d)
    y = unit(np.asarray(s, float) - x * np.dot(s, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def rot(axis, ang):
    a = unit(axis)
    c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) * c + s * K + (1 - c) * np.outer(a, a)


def rotvec(R):
    """Axis times angle of a rotation matrix."""
    c = max(-1.0, min(1.0, (np.trace(R) - 1) / 2))
    a = math.acos(c)
    if a < 1e-7:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a > math.pi - 1e-4:
        w = np.sqrt(np.maximum(np.diag(R) + 1, 0) / 2) * 1.0
        return unit(w) * a
    return unit(w) * a


def part(R, t):
    """The rotation R done by the share t."""
    v = rotvec(R)
    a = np.linalg.norm(v)
    return rot(v, a * t) if a > 1e-9 else np.eye(3)


def twist_about(R, axis):
    """The angle of R about axis (swing-twist)."""
    axis = unit(axis)
    ref = unit(np.cross(axis, [0.123, 0.456, 0.789]))
    r2 = R @ ref
    a2 = R @ axis
    # take the swing out
    c = np.clip(np.dot(axis, a2), -1, 1)
    if c < 0.999999:
        sw = rot(np.cross(axis, a2), math.acos(c))
        r2 = sw.T @ r2
    return math.atan2(np.dot(np.cross(ref, r2), axis), np.dot(ref, r2))


# --------------------------------------------------------------- joints
SPINE = ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05")
FINGERS = ("thumb", "index", "middle", "ring", "pinky")


class Rig:
    """The rest joints and the bookkeeping to pose them."""

    def __init__(self, names, parent, P):
        self.names, self.parent, self.P = list(names), np.asarray(parent), np.asarray(P, float)
        self.i = {n: k for k, n in enumerate(self.names)}
        order, seen = [], set()
        def walk(k):
            if k in seen:
                return
            if self.parent[k] >= 0:
                walk(self.parent[k])
            seen.add(k)
            order.append(k)
        for k in range(len(self.names)):
            walk(k)
        self.order = order

    def p(self, n):
        return self.P[self.i[n]]

    def has(self, n):
        return n in self.i

    def body_axes(self):
        """right, front, up of the standing rest pose."""
        right = unit(self.p("upperarm_r") - self.p("upperarm_l"))
        up = unit(self.p("neck_01") - self.p("pelvis"))
        right = unit(right - up * np.dot(right, up))
        front = np.cross(up, right)          # right-handed: right x front = up
        return right, front, up


def solve(rig, pose):
    """World rotation (from rest) and new place of every joint. pose: see the poses in td_ana.py."""
    n = len(rig.names)
    R, Q, done = [None] * n, [None] * n, {}
    right, front, up = rig.body_axes()
    rest_body = np.stack([right, front, up], 1)

    def body_rot(right_, front_, up_):
        u = unit(up_)
        f = unit(np.asarray(front_, float) - u * np.dot(front_, u))
        r = np.cross(f, u)
        return np.stack([r, f, u], 1) @ rest_body.T

    given = {}                                          # joint -> absolute rotation
    Rp = body_rot(None, pose["pelvis"]["front"], pose["pelvis"]["up"])
    Rc = body_rot(None, pose["chest"]["front"], pose["chest"]["up"])
    Rh = body_rot(None, pose["head"]["front"], pose["head"]["up"])
    given["pelvis"] = Rp
    D = Rc @ Rp.T
    bend = pose.get("spine", (0.12, 0.34, 0.6, 0.85, 1.0))
    for s, t in zip(SPINE, bend):
        if rig.has(s):
            given[s] = part(D, t) @ Rp
    D = Rh @ Rc.T
    for s, t in zip(("neck_01", "neck_02", "head"), pose.get("neck", (0.3, 0.62, 1.0))):
        if rig.has(s):
            given[s] = part(D, t) @ Rc

    pelvis_to = np.asarray(pose["pelvis"]["at"], float)

    def place(k):
        """Rotation and place of joint k after its parent."""
        if R[k] is not None:
            return
        pa = rig.parent[k]
        name = rig.names[k]
        if pa < 0:
            R[k], Q[k] = np.eye(3), rig.P[k].copy()
            return
        place(pa)
        Q[k] = Q[pa] + R[pa] @ (rig.P[k] - rig.P[pa])
        R[k] = given.get(name, R[pa])
        if name == "pelvis":
            Q[k] = pelvis_to

    # trunk first
    for s in ("pelvis",) + SPINE + ("neck_01", "neck_02", "head"):
        if rig.has(s):
            place(rig.i[s])

    for side in ("l", "r"):
        arm = pose.get("arm_" + side)
        if arm:
            cl = rig.i["clavicle_" + side]
            place(rig.parent[cl])
            Rcl = R[rig.parent[cl]]
            for ax, ang in arm.get("clavicle", ()):              # extra turns of the shoulder girdle, in the chest's own axes
                a = Rcl @ {"right": right, "front": front, "up": up}[ax]
                Rcl = rot(a, math.radians(ang)) @ Rcl
            given["clavicle_" + side] = Rcl
            place(cl)
            u, l, h = (rig.i[x + "_" + side] for x in ("upperarm", "lowerarm", "hand"))
            Q[u] = Q[cl] + Rcl @ (rig.P[u] - rig.P[cl])
            a, b = np.linalg.norm(rig.P[l] - rig.P[u]), np.linalg.norm(rig.P[h] - rig.P[l])
            if "over_eyes" in arm:                                # the forearm lies across the brow: find where elbow and wrist go
                W, arm = over_eyes(rig, R, Q, Q[u], a, b, arm, front, up)
            W = np.asarray(arm["wrist"], float)
            d = W - Q[u]
            L = np.linalg.norm(d)
            Lm = min(L, (a + b) * 0.998)
            W = Q[u] + unit(d) * Lm
            x = (a * a - b * b + Lm * Lm) / (2 * Lm)
            hgt = math.sqrt(max(a * a - x * x, 0.0))
            pole = np.asarray(arm["elbow"], float) - Q[u]
            pole = unit(pole - unit(d) * np.dot(pole, unit(d)))
            E = Q[u] + unit(d) * x + pole * hgt
            # the hinge: normal of the arm's plane
            r_up, r_lo = rig.P[l] - rig.P[u], rig.P[h] - rig.P[l]
            nr = np.cross(r_up, r_lo)
            if np.linalg.norm(nr) < 1e-3 * a * b:
                nr = np.cross(r_up, front)
            nt = np.cross(E - Q[u], W - E)
            if np.linalg.norm(nt) < 0.02 * a * b:
                nt = np.cross(E - Q[u], -pole)
            R[u] = frame(E - Q[u], nt) @ frame(r_up, nr).T
            R[l] = frame(W - E, nt) @ frame(r_lo, nr).T
            Q[l], Q[h] = E, W
            # the hand: fingers' direction and the palm's normal
            mid, idx, pnk = (rig.P[rig.i[f + "_01_" + side]] for f in ("middle", "index", "pinky"))
            hd = mid - rig.P[h]
            pn = unit(np.cross(idx - rig.P[h], pnk - rig.P[h])) * (1.0 if side == "l" else -1.0)
            # pn points out of the palm: checked against the thumb, which sits on the palm's side
            th = rig.P[rig.i["thumb_03_" + side]] - rig.P[h]
            if np.dot(pn, th) < 0:
                pn = -pn
            R[h] = frame(arm["fingers"], arm["palm"]) @ frame(hd, pn).T
            done["elbow_" + side], done["wrist_" + side] = E, W
            done["reach_" + side] = L / (a + b)
            # twist of the forearm and the upper arm, spread along their helper joints
            tw = twist_about(R[h] @ R[l].T, R[l] @ unit(r_lo))
            swing_only = R[cl]
            tu = twist_about(R[u] @ swing_only.T, R[u] @ unit(r_up))
            done["twist_" + side] = (math.degrees(tw), math.degrees(tu))
            for k, nme in enumerate(rig.names):
                if nme.endswith("_" + side) and R[k] is None and "twist" in nme:
                    if nme.startswith("lowerarm"):
                        t = np.dot(rig.P[k] - rig.P[l], unit(r_lo)) / b
                        Q[k] = Q[l] + R[l] @ (rig.P[k] - rig.P[l])
                        R[k] = rot(R[l] @ unit(r_lo), tw * float(np.clip(t, 0, 1))) @ R[l]
                    elif nme.startswith("upperarm"):
                        t = np.dot(rig.P[k] - rig.P[u], unit(r_up)) / a
                        Q[k] = Q[u] + R[u] @ (rig.P[k] - rig.P[u])
                        R[k] = rot(R[u] @ unit(r_up), -tu * 0.75 * (1 - float(np.clip(t, 0, 1)))) @ R[u]
            curls(rig, R, Q, side, arm.get("curl", {}), pn, hd)
        leg = pose.get("leg_" + side)
        if leg:
            t_, c_, f_ = (rig.i[x + "_" + side] for x in ("thigh", "calf", "foot"))
            pv = rig.i["pelvis"]
            Q[t_] = Q[pv] + R[pv] @ (rig.P[t_] - rig.P[pv])
            a, b = np.linalg.norm(rig.P[c_] - rig.P[t_]), np.linalg.norm(rig.P[f_] - rig.P[c_])
            W = np.asarray(leg["ankle"], float)
            d = W - Q[t_]
            L = np.linalg.norm(d)
            Lm = min(L, (a + b) * 0.998)
            W = Q[t_] + unit(d) * Lm
            x = (a * a - b * b + Lm * Lm) / (2 * Lm)
            hgt = math.sqrt(max(a * a - x * x, 0.0))
            pole = np.asarray(leg["knee"], float) - Q[t_]
            pole = unit(pole - unit(d) * np.dot(pole, unit(d)))
            K = Q[t_] + unit(d) * x + pole * hgt
            r_th, r_ca = rig.P[c_] - rig.P[t_], rig.P[f_] - rig.P[c_]
            nr = right                                           # the knee's hinge in the rest pose
            nt = np.cross(pole, unit(d))                         # knee forwards, shin back: thigh axis x hinge
            if np.dot(np.cross(front, unit(r_th)), right) < 0:
                nt = -nt
            R[t_] = frame(K - Q[t_], nt) @ frame(r_th, nr).T
            R[c_] = frame(W - K, nt) @ frame(r_ca, nr).T
            Q[c_], Q[f_] = K, W
            ball = rig.P[rig.i["ball_" + side]] - rig.P[f_]
            toes = unit(ball - up * np.dot(ball, up))
            R[f_] = frame(leg["toes"], leg["sole"]) @ frame(toes, -up).T
            done["knee_" + side], done["ankle_" + side] = K, W
            tu = twist_about(R[t_] @ R[pv].T, R[t_] @ unit(r_th))
            tf = twist_about(R[f_] @ R[c_].T, R[c_] @ unit(r_ca))
            done["legtwist_" + side] = (math.degrees(tu), math.degrees(tf))
            for k, nme in enumerate(rig.names):
                if nme.endswith("_" + side) and R[k] is None and "twist" in nme:
                    if nme.startswith("thigh"):
                        t = np.dot(rig.P[k] - rig.P[t_], unit(r_th)) / a
                        Q[k] = Q[t_] + R[t_] @ (rig.P[k] - rig.P[t_])
                        R[k] = rot(R[t_] @ unit(r_th), -tu * 0.7 * (1 - float(np.clip(t, 0, 1)))) @ R[t_]
                    elif nme.startswith("calf"):
                        t = np.dot(rig.P[k] - rig.P[c_], unit(r_ca)) / b
                        Q[k] = Q[c_] + R[c_] @ (rig.P[k] - rig.P[c_])
                        R[k] = rot(R[c_] @ unit(r_ca), tf * 0.8 * float(np.clip(t, 0, 1))) @ R[c_]
    for k in rig.order:
        place(k)
    return np.array(R), np.array(Q), done


EYES = np.array([0.0, -0.0875, 0.0625])          # between the eyes, from the head joint, in the rest pose (metres)


def over_eyes(rig, R, Q, S, a, b, arm, front, up):
    """Elbow and wrist of a forearm (length b) laid over the eyes by an upper arm of length a from the shoulder S."""
    o = arm["over_eyes"]
    h = rig.i["head"]
    E = Q[h] + R[h] @ (EYES + np.array([0, 0, o.get("up", 0.0)]))
    f, u = R[h] @ front, R[h] @ up
    side = np.cross(f, u)                                # her right
    C = E + f * o["gap"]
    best = None
    for k in np.linspace(-0.9, 0.9, 91):                   # turn in the plane of the face
        for e in np.linspace(-0.45, 0.45, 31):             # tilt out of it
            d = unit(-side * math.cos(k) + u * math.sin(k) + f * e)     # from the elbow to the wrist
            for t in np.linspace(o["share"][0], o["share"][1], 9):
                L = C - d * b * t
                err = abs(np.linalg.norm(L - S) - a)
                cost = err * 60 + (k - o["slope"]) ** 2 * 1.2 + (e - 0.08) ** 2 * 3.0 + (t - 0.52) ** 2
                if best is None or cost < best[0]:
                    best = (cost, L, L + d * b, k, e, t, err)
    arm = dict(arm, elbow=best[1], wrist=best[2], found=best[3:])
    return best[2], arm


def curls(rig, R, Q, side, spec, pn, hd):
    """Bend the fingers: spec[finger] = (a1, a2, a3, spread) in degrees; the thumb also takes a turn towards the palm."""
    h = rig.i["hand_" + side]
    lateral = unit(np.cross(pn, hd))                    # across the palm, rest pose
    for f in FINGERS:
        a = spec.get(f, spec.get("all", (12, 16, 10, 0)))
        chain = [rig.i[x] for x in (f + "_metacarpal_" + side, f + "_01_" + side, f + "_02_" + side, f + "_03_" + side) if rig.has(x)]
        first = [k for k in chain if "metacarpal" not in rig.names[k]]
        acc = np.eye(3)
        for k in chain:
            pa = rig.parent[k]
            base = R[pa] if R[pa] is not None else R[h]
            Q[k] = (Q[pa] if Q[pa] is not None else Q[h]) + base @ (rig.P[k] - rig.P[pa])
            if k not in first:
                R[k] = base
                continue
            j = first.index(k)
            nxt = first[j + 1] if j + 1 < len(first) else None
            dr = unit(rig.P[nxt] - rig.P[k]) if nxt is not None else unit(rig.P[k] - rig.P[first[j - 1]])
            if f == "thumb":
                axis = unit(np.cross(dr, unit(pn * 0.55 + lateral * (0.8 if np.dot(rig.P[rig.i["pinky_01_" + side]] - rig.P[rig.i["index_01_" + side]], lateral) > 0 else -0.8))))
            else:
                axis = unit(np.cross(dr, pn))
            Rl = rot(axis, math.radians(a[j]))
            if j == 0 and len(a) > 3 and a[3]:
                Rl = rot(pn, math.radians(a[3])) @ Rl
            R[k] = base @ Rl
    return R


def skin(V_, J, W, R, Q, P):
    """Linear blend skinning."""
    out = np.zeros_like(V_)
    for a in range(J.shape[1]):
        w = W[:, a]
        m = w > 0
        j = J[m, a]
        out[m] += w[m, None] * (np.einsum("nij,nj->ni", R[j], V_[m] - P[j]) + Q[j])
    return out


def blended(J, W, R, Q, P):
    """The 3x4 matrix of every vertex."""
    n = len(J)
    M = np.zeros((n, 3, 4))
    T = Q - np.einsum("nij,nj->ni", R, P)
    for a in range(J.shape[1]):
        M[:, :, :3] += W[:, a, None, None] * R[J[:, a]]
        M[:, :, 3] += W[:, a, None] * T[J[:, a]]
    return M


def normals(V_, F):
    n = np.zeros_like(V_)
    a, b, c = V_[F[:, 0]], V_[F[:, 1]], V_[F[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


# --------------------------------------------------------------- the finished figure
BASE = RIG = None
def figure():
    """Loads the base person once."""
    global BASE, RIG
    if BASE is None:
        BASE = build()
        RIG = Rig(BASE['names'], BASE['parent'], BASE['P'])
    return BASE, RIG


def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def rest(which, lying):
    figure()
    """Rest-pose vertices with her features, the expression and (lying) the chest flattened by its own weight; plus the head's extra meshes."""
    mv = moves(which); V = BASE['V'].copy()
    r0, r1 = mv['head_lod0_mesh']
    k = smooth((r0[:, 2] - 1.43) / 0.04)[:, None]
    H = V[:BASE['nhead']] * (1 - k) + r0 * k
    V[:BASE['nhead']] = features(H) + (r1 - r0)
    extra = {n: features(a) + (c - a) for n, (a, c) in mv.items() if n != 'head_lod0_mesh'}
    body = np.arange(len(V)) >= BASE['nhead']
    if lying is not None:
        # breasts: centres in the rest pose; lying down they spread and sink towards the ribs and the shoulders
        for s in (-1, 1):
            c = np.array([s * 0.078, -0.115, 1.195])
            d = (V - c) / np.array([0.078, 0.085, 0.080])
            w = smooth(1.35 - np.linalg.norm(d, axis=1)) * body
            flat = lying
            y0 = -0.062
            V[:, 1] = np.where(V[:, 1] < y0, y0 + (V[:, 1] - y0) * (1 - 0.42 * w * flat), V[:, 1])
            V[:, 0] += s * 0.012 * w * flat
            V[:, 2] += 0.010 * w * flat
        # belly sinks
        c = np.array([0, -0.12, 1.00]); d = (V - c) / np.array([0.13, 0.08, 0.13]); w = smooth(1.2 - np.linalg.norm(d, axis=1)) * body
        V[:, 1] += 0.012 * w * lying
    return V, extra
def settle(V, floor=0.0, wall=0.307, rounds=3, bulge=0.35, room=None):
    """The floor and the wall press the soft parts flat; what is pushed in goes out sideways a little."""
    V = V.copy()
    for ax, sgn, lim in ((2, 1, floor), (1, -1, wall)):
        pen = np.maximum(0, (lim - V[:, ax]) * sgn)
        V[:, ax] += sgn * pen
    if room == "pinned":                       # the wardrobe lies on her legs: the flesh gives, swells at its edge
        free = 0.006 + (1.58 + V[:, 1]) * 0.0752 - 0.007 + np.maximum(0, 0.215 - V[:, 0]) * 0.75 + np.maximum(0, 0.17 - V[:, 0]) ** 2 * 14
        on = V[:, 0] > 0.02
        V[:, 2] = np.where(on & (V[:, 2] > free), free, V[:, 2])
    return V
def posed(which, lying=1.0):
    figure()
    R, Q, done = solve(RIG, poses.ALL[which])
    V, extra = rest(which, lying if which != 'sitting' else None)
    P = skin(V, BASE['J'], BASE['W'], R, Q, RIG.P)
    h = RIG.i['head']
    X = {n: (v - RIG.P[h]) @ R[h].T + Q[h] for n, v in extra.items()}
    return dict(V=settle(P, room=which if which != 'sitting' else None), raw=P, rest=V, extra=X, R=R, Q=Q, done=done)
