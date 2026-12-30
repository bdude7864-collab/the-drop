# ==========================================================================
#  THE DROP  -  the Glim (light hunter), hero sculpt and shots (Blender 5.3)
#
#  A pale, translucent predator from a cave system sealed below the 1890s
#  workings, where the only light is living light (glow-worms, fungi). Its
#  prey glows, so it hunts LIGHT:
#   - huge eyes with a reflective tapetum that throw your lamp back at you
#   - like deep-sea animals it has no red-sensitive cells: a red lamp is
#     invisible to it
#   - blue-green photophores it signals with, which is also how you can watch
#     one in the dark with your own lamp off
#   - flattened body, very long limbs with hooked claws and a stiff tail
#     brace: it lives on walls and ceilings
#   - viperfish-like needle fangs too long to fit inside its mouth
#
#  Sculpt approach, the way a creature team blocks a hero asset:
#   - anatomy first: flattened spine sections, ribs, vertebrae, shoulder
#     blades, hip bones; limbs as muscle-profiled tubes plus muscle bellies,
#     tendons, knuckles; skull, jaws with the mouth slightly open, eye
#     sockets, lids, brows, cheekbones
#   - surface forms in the volume (dorsal tubercles, raised veins), one voxel
#     remesh, a light relax, then skin folds at every joint displaced along
#     the normals; pores and skin cells live in the shader (normal-map scale)
#   - hard parts stay separate: eyes, teeth, claws, photophores
#  Built in a local "on a surface" frame (surface z = 0, facing -Y, back +Z)
#  and set on the ceiling by its root, so the pose stays readable.
#
#  Run:  blender -b --factory-startup --python td_creature_glim.py --
#            [--save PATH.blend] [--render PATH.png] [--samples N] [--res W]
#            [--shots hero,head] [--voxel 0.0025]
# ==========================================================================
import bpy, bmesh, math, os, sys, random, time, json
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise

T0 = time.time()
random.seed(11)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
R = math.radians


def parse():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"save": "", "render": "", "samples": "64", "res": "1280", "voxel": "0.0025", "shots": "hero", "pose": "floor"}
    for i in range(len(a) - 1):
        if a[i].startswith("--") and a[i][2:] in o:
            o[a[i][2:]] = a[i + 1]
    return o


# ------------------------------------------------------------------ anatomy (local frame, metres)
SPINE = [((0, 0.56, 0.190), 0.058), ((0, 0.43, 0.205), 0.086), ((0, 0.28, 0.215), 0.070),
         ((0, 0.12, 0.226), 0.090), ((0, -0.04, 0.236), 0.104), ((0, -0.17, 0.246), 0.100),
         ((0, -0.28, 0.256), 0.064)]
TORSO_ELL = (1.18, 0.72)                      # flat body that hugs the rock: lateral / vertical
NECK = [((0, -0.27, 0.256), 0.060), ((0.008, -0.35, 0.312), 0.045), ((0.024, -0.405, 0.385), 0.039),
        ((0.044, -0.432, 0.452), 0.040)]
TAIL = [((0, 0.55, 0.190), 0.054), ((0, 0.74, 0.152), 0.040), ((0.02, 0.92, 0.104), 0.028),
        ((0.06, 1.06, 0.062), 0.017), ((0.11, 1.16, 0.034), 0.007)]
HEAD_BASE = Vector((0.044, -0.432, 0.452))
EYE_R = 0.016
JAW_OPEN = 0.0                                # degrees; the jumpscare head opens it wide
GRID_BOUNDS = None                            # sculpt only this box (lo, hi) of the local frame, e.g. just the head
JAW_HINGE = Vector((0.0, 0.025, -0.040))      # in the head's own frame


def jaw(p):
    """A point of the lower jaw (head frame), swung open about the hinge."""
    p = Vector(p)
    return JAW_HINGE + Matrix.Rotation(-math.radians(JAW_OPEN), 3, 'X') @ (p - JAW_HINGE)


def jawdir(v):
    return Matrix.Rotation(-math.radians(JAW_OPEN), 3, 'X') @ Vector(v)
POSES = {   # head yaw / pitch / roll in its own frame, and where the root sits in the drift
    "floor": ((R(-30), R(10), R(14)), Matrix.Translation((0.12, 1.05, 0.0)) @ Matrix.Rotation(R(30), 4, 'Z')),
    "ceiling": ((R(-8), R(4), R(16)), Matrix.Translation((0.0, 1.62, 2.232)) @ Matrix.Rotation(math.pi, 4, 'Y')),
}
HEAD_YPR, ROOT_M = POSES["floor"]

# shoulder, elbow, wrist, knuckles / hip, knee, ankle, ball of the foot  (+X = its left)
ARMS = {1: (Vector((0.115, -0.19, 0.262)), Vector((0.40, -0.255, 0.36)), Vector((0.505, -0.555, 0.065)), Vector((0.525, -0.635, 0.022))),
        -1: (Vector((-0.115, -0.19, 0.262)), Vector((-0.395, -0.24, 0.355)), Vector((-0.49, -0.495, 0.065)), Vector((-0.51, -0.575, 0.022)))}
LEGS = {1: (Vector((0.095, 0.42, 0.205)), Vector((0.42, 0.335, 0.34)), Vector((0.52, 0.60, 0.075)), Vector((0.545, 0.68, 0.024))),
        -1: (Vector((-0.095, 0.42, 0.205)), Vector((-0.415, 0.37, 0.335)), Vector((-0.515, 0.64, 0.075)), Vector((-0.54, 0.72, 0.024)))}


def polyline_at(pts, t):
    """Point, radius and tangent at t (0..1 by segment count) along [(p, r), ...]."""
    n = len(pts) - 1
    i = min(int(t * n), n - 1)
    u = t * n - i
    (p0, r0), (p1, r1) = pts[i], pts[i + 1]
    p0, p1 = Vector(p0), Vector(p1)
    return p0.lerp(p1, u), r0 + (r1 - r0) * u, (p1 - p0).normalized()


def spine_y(yq):
    pts = [(Vector(p), r) for p, r in SPINE]
    if yq >= pts[0][0].y:
        return pts[0]
    for (p0, r0), (p1, r1) in zip(pts, pts[1:]):
        if p1.y <= yq <= p0.y:
            t = (p0.y - yq) / (p0.y - p1.y)
            return p0.lerp(p1, t), r0 + (r1 - r0) * t
    return pts[-1]


def perp_up(t):
    """The 'back' direction across a body part running along t."""
    v = Z - t * Z.dot(t)
    return v.normalized() if v.length > 1e-6 else Y.copy()


def spine_frame(yq):
    d = (spine_y(yq - 0.01)[0] - spine_y(yq + 0.01)[0]).normalized()
    return d, perp_up(d)


def head_matrix():
    B = Matrix(((-1, 0, 0), (0, -1, 0), (0, 0, 1)))
    yaw, pitch, roll = HEAD_YPR
    Rm = B @ Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y')
    M = Rm.to_4x4()
    M.translation = HEAD_BASE
    return M


# ------------------------------------------------------------------ mesh helpers
def basis(d):
    d = d.normalized()
    up = Z if abs(d.dot(Z)) < 0.95 else X
    x = d.cross(up).normalized()
    return x, d.cross(x).normalized(), d


def bridge(bm, rings, closed_loop=False):
    pairs = list(zip(rings, rings[1:]))
    if closed_loop:
        pairs.append((rings[-1], rings[0]))
    for A, B in pairs:
        if len(A) == 1 and len(B) == 1:
            continue
        if len(A) == 1:
            for k in range(len(B)):
                bm.faces.new((A[0], B[(k + 1) % len(B)], B[k]))
        elif len(B) == 1:
            for k in range(len(A)):
                bm.faces.new((A[k], A[(k + 1) % len(A)], B[0]))
        else:
            n = len(A)
            for k in range(n):
                bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))


def capsule(bm, p0, p1, r0, r1, segs=14, ell=(1.0, 1.0), cap=4):
    p0, p1 = Vector(p0), Vector(p1)
    x, y, d = basis(p1 - p0)
    L = (p1 - p0).length
    prof = [(r0 * math.sin(-math.pi / 2 + math.pi / 2 * i / cap), r0 * math.cos(-math.pi / 2 + math.pi / 2 * i / cap))
            for i in range(cap + 1)]
    mids = max(1, int(L / 0.02))
    prof += [(L * i / mids, r0 + (r1 - r0) * i / mids) for i in range(1, mids)]
    prof += [(L + r1 * math.sin(math.pi / 2 * i / cap), r1 * math.cos(math.pi / 2 * i / cap)) for i in range(cap + 1)]
    rings = []
    for s, r in prof:
        c = p0 + d * s
        if r < 1e-5:
            rings.append([bm.verts.new(c)])
        else:
            rings.append([bm.verts.new(c + x * (math.cos(2 * math.pi * k / segs) * r * ell[0])
                                       + y * (math.sin(2 * math.pi * k / segs) * r * ell[1])) for k in range(segs)])
    bridge(bm, rings)


def chain(bm, pts, radii, segs=14, ell=(1.0, 1.0)):
    for i in range(len(pts) - 1):
        capsule(bm, pts[i], pts[i + 1], radii[i], radii[i + 1], segs, ell)


def ellipsoid(bm, c, radii, rot=None, segs=16, rings=10):
    M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot is not None else Matrix()) \
        @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    return bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=M)["verts"]


def along(d):
    """Rotation whose local Y runs along d (for ellipsoids stretched along a limb)."""
    return d.normalized().to_track_quat('Y', 'Z').to_matrix()


def tube(bm, pts, radii, segs=8, closed=False, fixed_x=None):
    pts = [Vector(p) for p in pts]
    n, rings, px = len(pts), [], None
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[(i - 1) % n]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        t.normalize()
        if fixed_x is not None:
            x = (fixed_x - t * fixed_x.dot(t)).normalized()
        elif px is None:
            x = t.cross(Z if abs(t.dot(Z)) < 0.95 else X).normalized()
        else:
            x = (px - t * px.dot(t)).normalized()
        y = t.cross(x)
        px = x
        rings.append([bm.verts.new(pts[i] + (x * math.cos(2 * math.pi * k / segs) + y * math.sin(2 * math.pi * k / segs)) * radii[i])
                      for k in range(segs)])
    if not closed:
        rings = [[bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * radii[0] * 0.6)]] + rings + \
                [[bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 0.6)]]
    bridge(bm, rings, closed_loop=closed)


def profiled(bm, p0, p1, prof, segs=14):
    p0, p1 = Vector(p0), Vector(p1)
    tube(bm, [p0.lerp(p1, t) for t, r in prof], [r for t, r in prof], segs)


def hook(bm, base, d, bend, length, r, steps=8, segs=8):
    """Curved, tapering spike (claw or fang) that leaves along d and curls towards bend."""
    d, bend = Vector(d).normalized(), Vector(bend).normalized()
    pts = [Vector(base) + d * length * t + bend * length * 0.5 * t * t for t in [i / steps for i in range(steps + 1)]]
    tube(bm, pts, [r * (1 - t) ** 0.85 + 0.0002 for t in [i / steps for i in range(steps + 1)]], segs)


# ------------------------------------------------------------------ the creature
class Parts:
    def __init__(self):
        self.claws, self.teeth, self.photos, self.eyes, self.joints = [], [], [], [], []


def torso(bm, P):
    chain(bm, [p for p, r in SPINE], [r for p, r in SPINE], 22, TORSO_ELL)
    chain(bm, [p for p, r in NECK], [r for p, r in NECK], 16)
    chain(bm, [p for p, r in TAIL], [r for p, r in TAIL], 14, (1.12, 0.85))
    for i in range(10):                                            # ribs, sloping back towards the hips
        yq = 0.16 - i * 0.042
        c, Rr = spine_y(yq)
        d, up = spine_frame(yq)
        for s in (1, -1):
            pp, rr = [], []
            for k in range(11):
                a = 0.45 + (2.25 - 0.45) * k / 10
                pp.append(c + X * s * math.sin(a) * (Rr * TORSO_ELL[0] + 0.0015) + up * math.cos(a) * (Rr * TORSO_ELL[1] + 0.0015)
                          - d * (0.03 * k / 10))
                rr.append(0.0085 - 0.003 * k / 10)
            tube(bm, pp, rr, 8)
    for pts, n, sz in ((SPINE, 22, 1.0), (NECK, 6, 0.8), (TAIL, 14, 0.75)):   # vertebrae: back, neck, tail
        for k in range(n):
            c, r, t = polyline_at(pts, (k + 0.5) / n)
            ell = TORSO_ELL[1] if pts is SPINE else (0.85 if pts is TAIL else 1.0)
            up = perp_up(t)
            ellipsoid(bm, c + up * (r * ell - 0.002), (0.011 * sz, 0.013 * sz, 0.010 * sz), rot=along(t), segs=10, rings=6)
    for s in (1, -1):
        ellipsoid(bm, (0.07 * s, -0.16, 0.305), (0.042, 0.060, 0.020), segs=14, rings=8)      # shoulder blades
        ellipsoid(bm, (0.068 * s, 0.40, 0.255), (0.030, 0.045, 0.022), segs=12, rings=8)      # hip bones
        tube(bm, [HEAD_BASE + Vector((0.03 * s, 0.01, -0.03)), Vector((0.026 * s, -0.37, 0.30)),
                  Vector((0.038 * s, -0.285, 0.215))], [0.0075, 0.0085, 0.009], 8)            # neck tendons
    for i in range(230):                                           # dorsal tubercles
        r = random.uniform(0.0032, 0.0072)
        part = random.random()
        if part < 0.62:
            yq = random.uniform(-0.25, 0.53)
            c, Rr = spine_y(yq)
            d, up = spine_frame(yq)
            a = max(-1.25, min(1.25, random.gauss(0, 0.6)))
            n = (X * math.sin(a) / TORSO_ELL[0] + up * math.cos(a) / TORSO_ELL[1]).normalized()
            p = c + X * math.sin(a) * Rr * TORSO_ELL[0] + up * math.cos(a) * Rr * TORSO_ELL[1]
        else:
            pts = NECK if part < 0.75 else TAIL
            c, Rr, t = polyline_at(pts, random.uniform(0.05, 0.9))
            up = perp_up(t)
            side = t.cross(up)
            a = random.gauss(0, 0.7)
            n = (up * math.cos(a) + side * math.sin(a)).normalized()
            p = c + n * Rr * (0.85 if pts is TAIL else 1.0)
        ellipsoid(bm, p - n * r * 0.35, (r, r, r * 0.65), rot=n.to_track_quat('Z', 'Y').to_matrix(), segs=8, rings=5)


def limb_side(d, s):
    """Unit vectors around a limb: out (away from the body side), up (away from the surface)."""
    up = perp_up(d)
    out = d.cross(up) * (-s if d.y < 0 else s)
    if out.dot(X * s) < 0:
        out = -out
    return out.normalized(), up


def veins(bm, p0, p1, prof, count, s):
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    out, up = limb_side(d, s)
    for v in range(count):
        ang = random.uniform(-1.2, 1.2)
        pts, rad = [], []
        for k in range(14):
            t = 0.12 + 0.76 * k / 13
            ang += random.uniform(-0.18, 0.18)
            rr = np.interp(t, [a for a, b in prof], [b for a, b in prof])
            pts.append(p0.lerp(p1, t) + (up * math.cos(ang) + out * math.sin(ang)) * (rr + 0.0004))
            rad.append(0.0021 + 0.0006 * math.sin(k * 0.7 + v))
        tube(bm, pts, rad, 6)


def limbs(bm, P):
    for s in (1, -1):
        S, E, W, K = ARMS[s]
        UA = ((0, 0.040), (0.18, 0.045), (0.5, 0.037), (0.85, 0.029), (1.0, 0.028))
        FA = ((0, 0.030), (0.15, 0.036), (0.4, 0.031), (0.75, 0.020), (1.0, 0.018))
        profiled(bm, S, E, UA)
        profiled(bm, E, W, FA)
        du, df = (E - S).normalized(), (W - E).normalized()
        o1, u1 = limb_side(du, s)
        o2, u2 = limb_side(df, s)
        ellipsoid(bm, S + Vector((0.008 * s, 0, 0.012)), (0.047, 0.052, 0.042))                     # shoulder
        ellipsoid(bm, S.lerp(E, 0.45) - u1 * 0.012, (0.021, 0.070, 0.023), rot=along(du))         # biceps
        ellipsoid(bm, E.lerp(W, 0.25) - u2 * 0.010, (0.021, 0.055, 0.022), rot=along(df))         # forearm flexors
        ellipsoid(bm, E - df * 0.012 + u2 * 0.004, (0.031, 0.030, 0.031), segs=12, rings=8)       # elbow
        ellipsoid(bm, W, (0.022, 0.022, 0.021), segs=12, rings=8)                                  # wrist
        for k in (-1, 1):                                                                           # wrist tendons
            tube(bm, [E.lerp(W, 0.5) + u2 * 0.020 + o2 * 0.008 * k, W + u2 * 0.014 + o2 * 0.006 * k],
                 [0.0045, 0.0040], 8)
        veins(bm, E, W, FA, 2, s)
        veins(bm, S, E, UA, 1, s)
        P.joints += [(E, df, 0.035, 0.0011, 0.0085, 0.032, ((S - E).normalized() + df).normalized()),
                     (W, (K - W).normalized(), 0.024, 0.0007, 0.0055, 0.018, None)]
        hand(bm, P, W, K, s, 0.021, 0.024, (0.075, 0.060, 0.045), 3)
        for t in (0.2, 0.35, 0.5, 0.65, 0.8):
            rr = np.interp(t, [a for a, b in FA], [b for a, b in FA])
            P.photos.append((E.lerp(W, t) + (u2 * 0.55 + o2 * 0.83).normalized() * rr, (u2 * 0.55 + o2 * 0.83).normalized(), 0.0038))

        H, Kn, A, B = LEGS[s]
        TH = ((0, 0.055), (0.3, 0.058), (0.7, 0.044), (1.0, 0.034))
        SH = ((0, 0.034), (0.18, 0.038), (0.5, 0.029), (1.0, 0.019))
        profiled(bm, H, Kn, TH)
        profiled(bm, Kn, A, SH)
        dt, ds = (Kn - H).normalized(), (A - Kn).normalized()
        o3, u3 = limb_side(dt, s)
        o4, u4 = limb_side(ds, s)
        ellipsoid(bm, H, (0.066, 0.07, 0.062))                                                     # hip
        ellipsoid(bm, H.lerp(Kn, 0.45) + u3 * 0.014, (0.030, 0.10, 0.028), rot=along(dt))         # quadriceps
        ellipsoid(bm, Kn.lerp(A, 0.25) - u4 * 0.012, (0.024, 0.06, 0.025), rot=along(ds))         # calf
        ellipsoid(bm, Kn + u4 * 0.006, (0.037, 0.035, 0.037), segs=12, rings=8)                    # knee
        ellipsoid(bm, A, (0.025, 0.026, 0.024), segs=12, rings=8)                                  # ankle
        tube(bm, [Kn.lerp(A, 0.5) - u4 * 0.022, A - u4 * 0.012 + (B - A).normalized() * -0.006], [0.0062, 0.0055], 8)
        veins(bm, Kn, A, SH, 2, s)
        P.joints += [(Kn, ds, 0.040, 0.0012, 0.0090, 0.034, ((H - Kn).normalized() + ds).normalized()),
                     (A, (B - A).normalized(), 0.027, 0.0008, 0.0060, 0.020, None)]
        hand(bm, P, A, B, s, 0.023, 0.023, (0.060, 0.046, 0.034), 3)
        for t in (0.25, 0.45, 0.65, 0.85):
            rr = np.interp(t, [a for a, b in SH], [b for a, b in SH])
            P.photos.append((Kn.lerp(A, t) + (u4 * 0.5 + o4 * 0.87).normalized() * rr, (u4 * 0.5 + o4 * 0.87).normalized(), 0.0036))


def hand(bm, P, W, K, s, r0, r1, seg, n):
    """Hand or foot gripping the rock: flat palm, three long digits and a thumb, hooked claws."""
    capsule(bm, W, K, r0, r1, 12, ell=(1.45, 0.62))
    fwd = Vector((K.x - W.x, K.y - W.y, 0)).normalized()
    lat = Vector((-fwd.y, fwd.x, 0))
    for i, (ang, ln) in enumerate(((-0.40, 0.94), (0.0, 1.0), (0.40, 0.90))):
        dr = (fwd * math.cos(ang * s) + lat * math.sin(ang * s)).normalized()
        P0 = K + lat * (0.016 * (i - 1) * s)
        P1 = P0 + dr * seg[0] * ln + Z * 0.022
        P2 = P1 + dr * seg[1] * ln - Z * 0.004
        P3 = P2 + dr * seg[2] * ln
        P3.z = 0.012
        chain(bm, [P0, P1, P2, P3], [0.0105, 0.0088, 0.0072, 0.0055], 10)
        ellipsoid(bm, P1, (0.0112, 0.0112, 0.0118), segs=10, rings=6)
        ellipsoid(bm, P2, (0.0094, 0.0094, 0.0098), segs=10, rings=6)
        P.claws.append((P3, dr * 0.85 - Z * 0.5, -Z, 0.045 * ln, 0.0058))
        P.joints += [(P1, (P2 - P1).normalized(), 0.011, 0.0005, 0.0036, 0.008, -Z),
                     (P2, (P3 - P2).normalized(), 0.009, 0.0004, 0.0032, 0.007, -Z)]
    dt = (fwd * math.cos(-1.25 * s) + lat * math.sin(-1.25 * s)).normalized()
    T0_ = W + lat * (-0.02 * s) + fwd * 0.02
    T0_.z = 0.05
    T1 = T0_ + dt * 0.05
    T1.z = 0.03
    T2 = T1 + dt * 0.038
    T2.z = 0.011
    chain(bm, [T0_, T1, T2], [0.0098, 0.0080, 0.0056], 10)
    P.claws.append((T2, dt * 0.85 - Z * 0.5, -Z, 0.032, 0.0052))


def head(bm, P, H):
    R3 = H.to_3x3()
    Q = lambda x, y, z: H @ Vector((x, y, z))
    ellipsoid(bm, Q(0, 0.055, 0.004), (0.060, 0.078, 0.055), rot=R3, segs=22, rings=14)          # cranium
    ellipsoid(bm, Q(0, 0.0, -0.01), (0.045, 0.05, 0.045), rot=R3)                                  # back of the skull
    chain(bm, [Q(0, 0.07, -0.004), Q(0, 0.155, -0.012), Q(0, 0.245, -0.020)], [0.050, 0.034, 0.017], 20, (1.0, 0.74))
    for s in (1, -1):                                                                              # lower jaw, mouth ajar
        capsule(bm, Q(0.040 * s, 0.03, -0.040), Q(0.022 * s, 0.17, -0.066), 0.017, 0.012, 12)
    capsule(bm, Q(0.022, 0.17, -0.066), Q(-0.022, 0.17, -0.066), 0.012, 0.012, 10)
    capsule(bm, Q(0.0, 0.17, -0.066), Q(0.0, 0.228, -0.068), 0.013, 0.010, 10)
    ellipsoid(bm, Q(0, 0.10, -0.058), (0.030, 0.07, 0.012), rot=R3)                               # throat skin
    for s in (1, -1):
        c = Vector((0.043 * s, 0.092, 0.016))
        d = Vector((0.42 * s, 1.0, 0.18)).normalized()
        ellipsoid(bm, Q(*c), (0.016, 0.016, 0.016))                                               # socket fill
        side = d.cross(Z).normalized()
        up = side.cross(d).normalized()
        E3 = R3 @ Matrix((side, d, up)).transposed()
        ellipsoid(bm, Q(*(c + up * 0.0150 + d * 0.0040)), (0.0285, 0.0200, 0.0115), rot=E3, segs=18, rings=10)  # upper lid
        ellipsoid(bm, Q(*(c - up * 0.0175 + d * 0.0025)), (0.0255, 0.0180, 0.0100), rot=E3, segs=18, rings=10)  # lower lid
        ellipsoid(bm, Q(*(c + Vector((0.004 * s, -0.008, 0.026)))), (0.029, 0.034, 0.012), rot=R3)   # heavy brow
        ellipsoid(bm, Q(*(c + Vector((0.006 * s, 0.004, -0.025)))), (0.024, 0.030, 0.012), rot=R3)   # cheekbone
        P.eyes.append((Q(*c), (R3 @ d).normalized()))
        for k in range(5):                                                                         # photophores along the jaw
            y = 0.09 + 0.033 * k
            w = 0.050 + (0.034 - 0.050) * min(1, (y - 0.07) / 0.085) if y < 0.155 else 0.034 + (0.017 - 0.034) * (y - 0.155) / 0.09
            p = Vector((w * 0.98 * s, y, -0.010 - 0.012 * (y - 0.07) / 0.17))
            P.photos.append((Q(*p), (R3 @ Vector((s, 0.1, -0.1))).normalized(), 0.0034 - 0.0003 * k))
        for k in range(3):                                                                         # under the eye
            a = R(-35 + 35 * k)
            p = c + Vector((0.012 * s, 0.024 * math.sin(a), -0.036))
            P.photos.append((Q(*p), (R3 @ Vector((0.5 * s, 0.3, -1))).normalized(), 0.0028))
    if JAW_OPEN > 1.0:
        open_teeth(P, Q, R3)
        return
    # needle fangs: upper row hangs outside the lower jaw, lower row stands outside the snout
    UP_LEN = (0.011, 0.017, 0.010, 0.028, 0.013, 0.036)
    LO_LEN = (0.012, 0.020, 0.011, 0.031)
    for s in (1, -1):
        for k in range(6):
            y = 0.088 + 0.028 * k + random.uniform(-0.004, 0.004)
            w = (0.050 + (0.034 - 0.050) * min(1, (y - 0.07) / 0.085)) if y < 0.155 else 0.034 + (0.017 - 0.034) * (y - 0.155) / 0.09
            zc = -0.004 - 0.008 * min(1, (y - 0.07) / 0.085) if y < 0.155 else -0.012 - 0.008 * (y - 0.155) / 0.09
            hv = w * 0.74
            base = Q(w * 0.86 * s, y, zc - hv * 0.62)
            ln = UP_LEN[k] * random.uniform(0.85, 1.12)
            P.teeth.append((base, R3 @ Vector((0.18 * s + random.uniform(-0.12, 0.12), 0.25 + random.uniform(-0.15, 0.2), -1)),
                            R3 @ Vector((0, -1, 0)), ln, 0.0014 + 0.0011 * ln / 0.036))
        for k in range(4):
            y = 0.085 + 0.04 * k + random.uniform(-0.004, 0.004)
            t = min(1.0, (y - 0.03) / 0.14)
            px, pz = 0.040 + (0.022 - 0.040) * t, -0.040 + (-0.066 + 0.040) * t
            base = Q(*jaw((px * s * 1.02, y, pz + 0.012)))
            ln = LO_LEN[k] * random.uniform(0.85, 1.12)
            P.teeth.append((base, R3 @ jawdir((0.28 * s + random.uniform(-0.1, 0.1), 0.2, 1)), R3 @ jawdir((0, -1, 0)),
                            ln, 0.0014 + 0.0011 * ln / 0.036))


# Open mouth (jumpscare head). Gum margins as (y, half-width, z) back -> front, in the head's own
# frame; the lower one is given with the jaw shut and swung open by jaw().
UGUM = ((0.060, 0.0275, -0.0335), (0.236, 0.0130, -0.0305))
LGUM = ((0.050, 0.0310, -0.0405), (0.200, 0.0140, -0.0475))


def gum_at(G2, y):
    (y0, x0, z0), (y1, x1, z1) = G2
    t = np.clip((np.asarray(y, float) - y0) / (y1 - y0), 0.0, 1.0)
    return x0 + (x1 - x0) * t, z0 + (z1 - z0) * t


def open_teeth(P, Q, R3):
    """Teeth for the open mouth, rooted in the gum ridges the sculpt makes: uneven ranks of long
    needle fangs between short worn ones (deep-sea fish grow them that way), all raked back
    towards the throat so prey can only go one way."""
    up = (0.010, 0.023, 0.012, 0.034, 0.011, 0.018, 0.038, 0.015)          # back -> front
    lo = (0.011, 0.025, 0.012, 0.031, 0.014, 0.021)
    for s in (1, -1):
        for k, ln in enumerate(up):
            y = 0.074 + 0.0205 * k + random.uniform(-0.003, 0.003)
            x, z = gum_at(UGUM, y)
            ln *= random.uniform(0.85, 1.12)
            d = R3 @ Vector((0.20 * s + random.uniform(-0.10, 0.10), 0.16 + random.uniform(-0.12, 0.16), -1))
            P.teeth.append((Q(float(x) * s, y, float(z)), d, R3 @ Vector((0, -1, 0)), ln, 0.0016 + 0.0014 * ln / 0.036))
        for k, ln in enumerate(lo):
            y = 0.068 + 0.0255 * k + random.uniform(-0.003, 0.003)
            x, z = gum_at(LGUM, y)
            ln *= random.uniform(0.85, 1.12)
            d = R3 @ jawdir((0.24 * s + random.uniform(-0.08, 0.08), 0.20 + random.uniform(-0.10, 0.10), 1))
            P.teeth.append((Q(*jaw((float(x) * s, y, float(z)))), d, R3 @ jawdir((0, -1, 0)), ln,
                            0.0016 + 0.0014 * ln / 0.036))


def open_jaw(U, C, EH, RH, Rj):
    """Lower jaw swung wide for the strike: deep mandible blades (not rods), the angle of the jaw,
    swollen gum ridges, a chin, the sagging floor of the mouth with the tongue lying in it, and the
    skin web stretched across each corner of the gape."""
    for s in (1, -1):
        U(EH((0.043 * s, 0.045, -0.034), (0.017, 0.030, 0.022)), 0.012)                               # masseter
        U(RH((0.0275 * s, 0.060, -0.0335), (0.0130 * s, 0.236, -0.0305), 0.0050, 0.0036), 0.006)     # upper gum margin
        U(RH(jaw((0.038 * s, 0.030, -0.041)), jaw((0.0155 * s, 0.200, -0.0505)), 0.0068, 0.0048), 0.008)   # alveolar edge
        U(RH(jaw((0.041 * s, 0.018, -0.060)), jaw((0.0150 * s, 0.190, -0.0640)), 0.0082, 0.0058), 0.010)   # ventral border
        U(EH(jaw((0.044 * s, 0.012, -0.063)), (0.011, 0.018, 0.013), Rj), 0.010)                      # angle of the jaw
        U(RH(jaw((0.031 * s, 0.050, -0.0405)), jaw((0.0140 * s, 0.200, -0.0475)), 0.0050, 0.0036), 0.005)  # lower gum
        for i, yy in enumerate((0.024, 0.036, 0.048, 0.060)):                                       # web over the corner
            U(RH((0.031 * s, yy, -0.033), jaw((0.034 * s, yy + 0.006, -0.046)), 0.0056 - 0.0006 * i,
                 0.0050 - 0.0005 * i), 0.008)
    U(EH(jaw((0, 0.194, -0.058)), (0.0185, 0.021, 0.0120), Rj), 0.008)                                # chin
    U(EH(jaw((0, 0.110, -0.0645)), (0.029, 0.084, 0.0065), Rj), 0.010)                                # floor of the mouth
    U(EH(jaw((0, 0.116, -0.0535)), (0.0150, 0.064, 0.0085), Rj), 0.006)                               # tongue
    C(EH(jaw((0, 0.124, -0.0455)), (0.0022, 0.046, 0.0030), Rj), 0.0025)                              # its median groove


def open_palate(U, C, EH, RH, Rj):
    """Roof of the open mouth: a vaulted palate with transverse ridges, and the throat opening
    behind the tongue that the lamp can't reach."""
    C(EH((0, 0.150, -0.0365), (0.0195, 0.092, 0.0075)), 0.006)                                       # palate vault
    for k in range(7):                                                                              # palatal ridges
        yk = 0.084 + 0.021 * k
        t = (yk - 0.150) / 0.092
        f = math.sqrt(max(0.0, 1.0 - t * t))
        zc = -0.0365 + 0.0075 * f + 0.0003
        ze = -0.0365 + 0.0075 * f * math.sqrt(1.0 - 0.75 ** 2) + 0.0003
        for s in (1, -1):
            U(RH((0.0195 * f * 0.75 * s, yk, ze), (0, yk + 0.006, zc), 0.0019, 0.0016), 0.002)
    C(EH((0, 0.032, -0.053), (0.0125, 0.026, 0.0130), Matrix.Rotation(math.radians(35), 3, 'X')), 0.008)   # throat


def flank_photophores(P):
    for s in (1, -1):
        for k in range(13):
            yq = 0.48 - 0.72 * k / 12
            c, Rr = spine_y(yq)
            d, up = spine_frame(yq)
            a = 1.62 + 0.05 * math.sin(k * 1.7)
            n = (X * s * math.sin(a) / TORSO_ELL[0] + up * math.cos(a) / TORSO_ELL[1]).normalized()
            P.photos.append((c + X * s * math.sin(a) * Rr * TORSO_ELL[0] + up * math.cos(a) * Rr * TORSO_ELL[1], n, 0.0048))
        for k in range(7):
            yq = 0.30 - 0.45 * k / 6
            c, Rr = spine_y(yq)
            d, up = spine_frame(yq)
            a = 1.05
            n = (X * s * math.sin(a) / TORSO_ELL[0] + up * math.cos(a) / TORSO_ELL[1]).normalized()
            P.photos.append((c + X * s * math.sin(a) * Rr * TORSO_ELL[0] + up * math.cos(a) * Rr * TORSO_ELL[1], n, 0.0034))
        for k in range(7):
            c, r, t = polyline_at(TAIL, 0.08 + 0.8 * k / 6)
            up = perp_up(t)
            side = t.cross(up).normalized() * s
            n = (side * 0.9 + up * 0.3).normalized()
            P.photos.append((c + n * r * 0.95, n, 0.0036 - 0.0002 * k))



# ------------------------------------------------------------------ SDF sculpt (the hero body)
HS = 1.12                                   # head scale against the body


def eye_frame(s):
    c = Vector((0.043 * s, 0.092, 0.016))
    d = Vector((0.42 * s, 1.0, 0.18)).normalized()
    side = d.cross(Z).normalized()
    return c, d, side, side.cross(d).normalized()


def digit_points(W, K, s, seg):
    fwd = Vector((K.x - W.x, K.y - W.y, 0)).normalized()
    lat = Vector((-fwd.y, fwd.x, 0))
    out = []
    for i, (ang, ln) in enumerate(((-0.40, 0.94), (0.0, 1.0), (0.40, 0.90))):
        dr = (fwd * math.cos(ang * s) + lat * math.sin(ang * s)).normalized()
        P0 = K + lat * (0.016 * (i - 1) * s)
        P1 = P0 + dr * seg[0] * ln + Z * 0.022
        P2 = P1 + dr * seg[1] * ln - Z * 0.004
        P3 = P2 + dr * seg[2] * ln
        P3.z = 0.012
        out.append((P0, P1, P2, P3))
    dt = (fwd * math.cos(-1.25 * s) + lat * math.sin(-1.25 * s)).normalized()
    T0_ = W + lat * (-0.02 * s) + fwd * 0.02
    T0_.z = 0.05
    T1 = T0_ + dt * 0.05
    T1.z = 0.03
    T2 = T1 + dt * 0.038
    T2.z = 0.011
    return out, (T0_, T1, T2), fwd, lat


def sdf_body(H, Hr, voxel):
    import td_sdf as S
    lo, hi = GRID_BOUNDS if GRID_BOUNDS is not None else ((-0.66, -0.98, -0.03), (0.66, 1.25, 0.62))
    g = S.Grid(lo, hi, voxel)
    E, RC = S.Ellipsoid, S.RoundCone
    U = lambda prim, k: g.add(prim, k)
    C = lambda prim, k: g.add(prim, k, sub=True)
    v = lambda p: np.array(p, float)
    rot = lambda M: np.array(M)
    # torso: rib cage, shoulder girdle, a thin waist, pelvis, rump
    U(E((0, -0.07, 0.245), (0.115, 0.175, 0.074)), 0.035)
    U(E((0, -0.21, 0.250), (0.105, 0.090, 0.066)), 0.035)
    U(E((0, 0.19, 0.215), (0.070, 0.150, 0.046)), 0.035)
    U(E((0, 0.42, 0.212), (0.092, 0.100, 0.056)), 0.035)
    U(E((0, 0.53, 0.198), (0.058, 0.070, 0.046)), 0.03)
    for s in (1, -1):
        C(E((0.100 * s, 0.155, 0.205), (0.032, 0.080, 0.046)), 0.03)      # flanks sunk behind the ribs
    for i in range(8):                                                     # ribs under thin skin
        y = 0.07 - i * 0.04
        f = math.sqrt(max(0.0, 1 - ((y + 0.07) / 0.175) ** 2))
        ax, az = 0.115 * f, 0.074 * f
        for s in (1, -1):
            pts = [v((s * (ax + 0.0012) * math.sin(a), y - 0.024 * (a - 0.55) / 1.7, 0.245 + (az + 0.0012) * math.cos(a)))
                   for a in [0.55 + 1.70 * k / 8 for k in range(9)]]
            for k in range(8):
                U(RC(pts[k], pts[k + 1], 0.0068 - 0.0016 * k / 8, 0.0068 - 0.0016 * (k + 1) / 8), 0.007)
    for s in (1, -1):
        U(E((0.072 * s, -0.175, 0.300), (0.040, 0.058, 0.013), rot(Matrix.Rotation(0.25 * s, 3, 'Y'))), 0.012)   # scapulae
        U(RC((0.040 * s, -0.19, 0.311), (0.100 * s, -0.155, 0.296), 0.005, 0.0045), 0.006)                       # scapular spine
        U(E((0.068 * s, 0.385, 0.252), (0.028, 0.048, 0.016)), 0.012)                                            # hip crests
    # neck, throat, tendons; tail
    npts, nrad = [v(p) for p, r in NECK], [0.056, 0.043, 0.036, 0.038]
    for k in range(3):
        U(RC(npts[k], npts[k + 1], nrad[k], nrad[k + 1]), 0.025)
    nm, _, nt = polyline_at(NECK, 0.55)
    U(E(v(nm - perp_up(nt) * 0.022), (0.028, 0.050, 0.020), rot(along(nt))), 0.02)
    for s in (1, -1):
        a, b, c = H @ Vector((0.03 * s, 0.01, -0.03)), Vector((0.026 * s, -0.37, 0.30)), Vector((0.038 * s, -0.285, 0.215))
        U(RC(v(a), v(b), 0.0062, 0.0068), 0.01)
        U(RC(v(b), v(c), 0.0068, 0.0072), 0.01)
    tp, tr = [v(p) for p, r in TAIL], [r for p, r in TAIL]
    for k in range(4):
        U(RC(tp[k], tp[k + 1], tr[k] * 0.95, max(tr[k + 1] * 0.95, 0.005)), 0.02)
    # limbs
    for s in (1, -1):
        S_, E_, W, K = ARMS[s]
        du, df = (E_ - S_).normalized(), (W - E_).normalized()
        o1, u1 = limb_side(du, s)
        o2, u2 = limb_side(df, s)
        U(E(v(S_ + Vector((0.012 * s, 0.0, 0.012))), (0.044, 0.050, 0.038), rot(along(du))), 0.025)   # deltoid
        U(RC(v(S_), v(E_), 0.032, 0.024), 0.02)
        U(E(v(S_.lerp(E_, 0.45) - u1 * 0.010), (0.019, 0.062, 0.021), rot(along(du))), 0.015)          # biceps
        U(E(v(S_.lerp(E_, 0.42) + u1 * 0.012), (0.021, 0.070, 0.019), rot(along(du))), 0.015)          # triceps
        U(E(v(E_ + u2 * 0.006 - df * 0.010), (0.017, 0.020, 0.016), rot(along(df))), 0.008)            # olecranon
        for k in (1, -1):
            U(E(v(E_ + o2 * 0.016 * k), (0.009, 0.009, 0.009)), 0.006)                                  # epicondyles
        U(RC(v(E_), v(W), 0.025, 0.014), 0.015)
        U(E(v(E_.lerp(W, 0.24) - u2 * 0.011), (0.022, 0.060, 0.021), rot(along(df))), 0.014)          # flexors
        U(E(v(E_.lerp(W, 0.21) + u2 * 0.009 + o2 * 0.007), (0.019, 0.055, 0.018), rot(along(df))), 0.014)   # extensors
        U(E(v(E_.lerp(W, 0.30) + o2 * 0.014), (0.012, 0.050, 0.012), rot(along(df))), 0.010)           # brachioradialis edge
        raised_veins(g, E_, W, 0.022, s, RC, v)
        U(RC(v(E_ - df * 0.005 + o2 * 0.012), v(W + o2 * 0.008), 0.0055, 0.0045), 0.006)              # ulna
        for k in (-1, 0, 1):
            U(RC(v(E_.lerp(W, 0.55) + u2 * 0.014 + o2 * 0.006 * k), v(W + u2 * 0.011 + o2 * 0.005 * k), 0.0032, 0.003), 0.004)
        U(E(v(W), (0.019, 0.016, 0.014), rot(along(df))), 0.008)
        U(E(v(W + o2 * 0.013), (0.006, 0.006, 0.006)), 0.004)                                            # ulnar styloid
        digits(g, W, K, s, (0.075, 0.060, 0.045), (0.026, 0.050, 0.012), E, RC, v, rot)
        H_, Kn, A, B = LEGS[s]
        dt, ds = (Kn - H_).normalized(), (A - Kn).normalized()
        o3, u3 = limb_side(dt, s)
        o4, u4 = limb_side(ds, s)
        U(E(v(H_), (0.058, 0.065, 0.054)), 0.03)
        U(RC(v(H_), v(Kn), 0.045, 0.028), 0.02)
        U(E(v(H_.lerp(Kn, 0.45) + u3 * 0.014), (0.030, 0.095, 0.026), rot(along(dt))), 0.02)          # quadriceps
        U(E(v(H_.lerp(Kn, 0.40) - u3 * 0.012), (0.026, 0.090, 0.022), rot(along(dt))), 0.02)          # hamstrings
        U(E(v(Kn), (0.032, 0.026, 0.030), rot(along(ds))), 0.01)                                         # condyles
        U(E(v(Kn + u4 * 0.012 - ds * 0.004), (0.014, 0.016, 0.009), rot(along(ds))), 0.006)            # kneecap
        U(RC(v(Kn), v(A), 0.027, 0.015), 0.014)
        U(E(v(Kn.lerp(A, 0.25) - u4 * 0.013), (0.025, 0.062, 0.025), rot(along(ds))), 0.014)          # calf
        raised_veins(g, Kn, A, 0.024, s, RC, v)
        U(RC(v(Kn + u4 * 0.015), v(A + u4 * 0.008), 0.005, 0.004), 0.005)                               # shin crest
        U(RC(v(Kn.lerp(A, 0.5) - u4 * 0.019), v(A - u4 * 0.012), 0.0055, 0.0048), 0.005)              # Achilles
        U(E(v(A - (B - A).normalized() * 0.012 - u4 * 0.004), (0.016, 0.018, 0.015)), 0.008)          # heel
        U(E(v(A), (0.020, 0.018, 0.016), rot(along(ds))), 0.008)
        digits(g, A, B, s, (0.060, 0.046, 0.034), (0.026, 0.046, 0.012), E, RC, v, rot)
    # head: skull planes first, then hollows, then bone bars over the hollows
    Hr3 = np.array(Hr)
    EH = lambda c, r, Rl=None: E(v(H @ Vector(c)), np.array(r) * HS, Hr3 if Rl is None else Hr3 @ np.array(Rl))
    RH = lambda a, b, r1, r2: RC(v(H @ Vector(a)), v(H @ Vector(b)), r1 * HS, r2 * HS)
    U(EH((0, 0.045, 0.006), (0.055, 0.070, 0.050)), 0.02)                          # braincase
    U(EH((0, -0.005, -0.012), (0.043, 0.045, 0.040)), 0.02)                        # back of the skull
    U(EH((0, 0.120, -0.010), (0.034, 0.085, 0.027)), 0.018)                        # muzzle
    U(EH((0, 0.205, -0.017), (0.021, 0.060, 0.017)), 0.014)
    for s in (1, -1):
        C(EH((0.052 * s, 0.150, -0.006), (0.020, 0.110, 0.040)), 0.010)           # flat muzzle sides
        U(RH((0.026 * s, 0.07, -0.030), (0.012 * s, 0.235, -0.030), 0.0050, 0.0035), 0.006)   # upper gum line
    U(RH((0, 0.08, 0.016), (0, 0.245, -0.005), 0.0068, 0.0040), 0.007)             # nasal ridge
    Rj = Matrix.Rotation(-math.radians(JAW_OPEN), 3, 'X')
    if JAW_OPEN > 1.0:
        open_jaw(U, C, EH, RH, Rj)
    else:
        for s in (1, -1):
            U(EH((0.043 * s, 0.045, -0.032), (0.016, 0.028, 0.021)), 0.012)        # jaw muscle
            U(RH(jaw((0.040 * s, 0.022, -0.040)), jaw((0.017 * s, 0.168, -0.062)), 0.0095, 0.0068), 0.007)   # mandible
        U(RH(jaw((0.017, 0.168, -0.062)), jaw((-0.017, 0.168, -0.062)), 0.0068, 0.0068), 0.005)
        U(RH(jaw((0, 0.168, -0.062)), jaw((0, 0.226, -0.064)), 0.0068, 0.0058), 0.005)
        U(EH(jaw((0, 0.09, -0.060)), (0.026, 0.065, 0.009), Rj), 0.010)            # throat skin
    for s in (1, -1):
        C(EH((0.052 * s, 0.055, 0.010), (0.018, 0.034, 0.024)), 0.012)            # sunken temples
        U(RH((0.050 * s, 0.025, -0.014), (0.049 * s, 0.105, -0.012), 0.0085, 0.0105), 0.007)   # cheekbone arch
        C(EH((0.0085 * s, 0.243, -0.011), (0.0032, 0.0055, 0.0024)), 0.002)       # nostril
    if JAW_OPEN > 1.0:
        open_palate(U, C, EH, RH, Rj)
    else:
        C(EH((0, 0.155, -0.044), (0.030, 0.092, 0.0095)), 0.003)                   # mouth, lips drawn back
    for s in (1, -1):
        c, d, side, up = eye_frame(s)
        out = Vector((s, 0, 0))
        rc, rr = c - d * 0.006, EYE_R + 0.0060
        ring = [rc + (side * math.cos(t) + up * math.sin(t)) * rr for t in [2 * math.pi * k / 18 for k in range(19)]]
        for k in range(18):
            U(RH(ring[k], ring[k + 1], 0.0040, 0.0040), 0.008)                     # bony orbit rim
        U(RH(c + up * 0.020 + d * 0.004 - out * 0.016, c + up * 0.017 + d * 0.002 + out * 0.022, 0.0105, 0.0080), 0.009)   # heavy brow
        C(EH(c, (EYE_R + 0.0015,) * 3), 0.003)                                     # socket
        Rl = Matrix((side, d, up)).transposed()
        U(EH(c + up * 0.0105 + d * 0.0020, (0.021, 0.014, 0.0085), Rl), 0.0035)   # upper lid, half shut
        U(EH(c - up * 0.0120 + d * 0.0005, (0.016, 0.010, 0.0060), Rl), 0.0035)   # lower lid
        C(EH(c - up * 0.024 + d * 0.012 + Vector((0.004 * s, 0, 0)), (0.008, 0.020, 0.005), Rl), 0.006)   # groove under the eye
    # vertebrae and tubercles, placed on the surface the shapes above actually made
    yq = 0.52
    while yq > -0.27:
        c, Rr = spine_y(yq)
        hit = g.ray_surface(v((0, yq, c.z)), (0, 0, 1), 0.2)
        if hit is not None:
            U(E(hit - v((0, 0, 0.003)), (0.0085, 0.0115, 0.0095)), 0.005)
        yq -= 0.034
    for pts, n in ((NECK, 5), (TAIL, 12)):
        for k in range(n):
            c, r, t = polyline_at(pts, (k + 0.5) / n)
            hit = g.ray_surface(v(c), v(perp_up(t)), 0.15)
            if hit is not None:
                U(E(hit - v(perp_up(t)) * 0.003, (0.008, 0.010, 0.008), rot(along(t))), 0.005)
    for i in range(240):
        yq = random.uniform(-0.25, 0.53)
        c, Rr = spine_y(yq)
        a = max(-1.3, min(1.3, random.gauss(0, 0.65)))
        hit = g.ray_surface(v(c), (math.sin(a), 0, math.cos(a)), 0.2)
        if hit is not None:
            r = random.uniform(0.0030, 0.0068)
            n = g.normal_at(hit)
            U(E(hit - n * r * 0.4, (r, r, r * 0.6), rot(Vector(n).to_track_quat('Z', 'Y').to_matrix())), 0.003)
    return g


def raised_veins(g, p0, p1, r, s, RC, v):
    """Two wandering veins just under the skin of a limb segment."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    out, up = limb_side(d, s)
    for k in range(2):
        ang = random.uniform(-1.4, 1.4)
        pts = []
        for i in range(12):
            t = 0.15 + 0.7 * i / 11
            ang += random.uniform(-0.22, 0.22)
            rr = r * (1.0 - 0.35 * t)
            pts.append(p0.lerp(p1, t) + (up * math.cos(ang) + out * math.sin(ang)) * (rr + 0.0002))
        for i in range(11):
            g.add(RC(v(pts[i]), v(pts[i + 1]), 0.0021, 0.0021), 0.0018)


def digits(g, W, K, s, seg, palm, E, RC, v, rot):
    U = lambda prim, k: g.add(prim, k)
    dpts, (T0_, T1, T2), fwd, lat = digit_points(W, K, s, seg)
    U(E(v(W.lerp(K, 0.5)), palm, rot(along(K - W))), 0.012)                       # palm
    for i, (P0, P1, P2, P3) in enumerate(dpts):
        U(RC(v(W + lat * (0.006 * (i - 1) * s)), v(P0), 0.006, 0.0075), 0.006)     # metacarpal
        U(E(v(P0), (0.0105, 0.0105, 0.0105)), 0.004)                               # knuckle
        U(RC(v(P0), v(P1), 0.0092, 0.0082), 0.004)
        U(RC(v(P1), v(P2), 0.0078, 0.0068), 0.004)
        U(RC(v(P2), v(P3), 0.0064, 0.0048), 0.004)
        U(E(v(P1), (0.0095, 0.0095, 0.0098)), 0.003)
        U(E(v(P2), (0.0082, 0.0082, 0.0085)), 0.003)
    U(RC(v(T0_), v(T1), 0.0090, 0.0075), 0.006)
    U(RC(v(T1), v(T2), 0.0075, 0.0052), 0.004)
    U(E(v(T1), (0.0085, 0.0085, 0.0085)), 0.003)


def sdf_mesh(g, coll):
    verts, faces = g.mesh()
    me = bpy.data.meshes.new("SK_Glim_Hi")
    me.from_pydata(verts.tolist(), [], faces.tolist())
    ob = bpy.data.objects.new("SK_Glim_Hi", me)
    coll.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return ob


def reproject(g, P):
    """Snap the parts that sit on the skin (photophores, teeth) to the sculpted surface."""
    photos = []
    for p, n, r in P.photos:
        n = Vector(n).normalized()
        hit = g.ray_surface(np.array(Vector(p) - n * 0.04), np.array(n), 0.09)
        if hit is not None:
            nn = Vector(g.normal_at(hit))
            photos.append((Vector(hit), nn, r))
    P.photos = photos
    teeth = []
    for base, d, bend, ln, r in P.teeth:
        dd = Vector(d).normalized()
        hit = g.ray_surface(np.array(Vector(base) - dd * 0.015), np.array(dd), 0.04)
        if hit is None:                                     # root sits deeper than the first guess
            hit = g.ray_surface(np.array(Vector(base) - dd * 0.03), np.array(dd), 0.07)
        teeth.append((Vector(hit) - dd * 0.0025 if hit is not None else base, d, bend, ln, r))
    P.teeth = teeth


# ------------------------------------------------------------------ mesh ops
def obj(name, bm, coll, recalc=True):
    me = bpy.data.meshes.new(name)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def apply_mod(ob, kind, **kw):
    m = ob.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(m)
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    return len(me.polygons)


def mesh_arrays(me):
    n = len(me.vertices)
    co = np.empty(n * 3, np.float64)
    me.vertices.foreach_get("co", co)
    nrm = np.empty(n * 3, np.float64)
    me.vertex_normals.foreach_get("vector", nrm)
    return co.reshape(-1, 3), nrm.reshape(-1, 3)


def crease_fill(me, keep_sharp, iters=8, k=0.55):
    """Fill the hard seams a voxel union leaves where volumes meet, the way a sculptor blends
    a limb into a body: vertices only ever move outwards, and only where the surface is concave,
    so convex forms (bones, muscle bellies) keep their size. keep_sharp: (centre, radius) zones
    left alone (eye sockets, mouth)."""
    E = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", E)
    E = E.reshape(-1, 2)
    n = len(me.vertices)
    deg = np.bincount(E.ravel(), minlength=n).astype(np.float64)
    co, _ = mesh_arrays(me)
    w = np.ones(n)
    for c, r in keep_sharp:
        w *= np.clip(np.linalg.norm(co - np.array(c), axis=1) / r - 0.6, 0.0, 1.0)
    for _ in range(iters):
        co, nrm = mesh_arrays(me)
        avg = np.stack([np.bincount(E[:, 0], weights=co[E[:, 1], j], minlength=n)
                        + np.bincount(E[:, 1], weights=co[E[:, 0], j], minlength=n) for j in range(3)], 1) / deg[:, None]
        push = np.clip(np.einsum('ij,ij->i', avg - co, nrm), 0.0, None) * k * w
        co += nrm * push[:, None]
        me.vertices.foreach_set("co", co.ravel())
        me.update()


def skin_folds(me, joints, keep_sharp):
    """Skin folds on the inside of each bend, broken up by noise so no two are alike, plus
    sculpt-scale unevenness (muscle and fat lumps, fine ridged wrinkling) everywhere."""
    co, nrm = mesh_arrays(me)
    disp = np.zeros(len(co))
    for J, a, rlim, A, lam, w, inner in joints:
        a = np.array(a.normalized())
        d = co - np.array(J)
        da = d @ a
        perp = d - np.outer(da, a)
        dp = np.linalg.norm(perp, axis=1)
        idx = np.where((np.abs(da) < w * 2.3) & (dp < rlim * 1.9))[0]
        if len(idx) == 0:
            continue
        mask = np.exp(-(da[idx] / w) ** 2) * np.clip((rlim * 1.9 - dp[idx]) / (rlim * 0.6), 0.0, 1.0)
        if inner is not None:
            side = (perp[idx] / np.maximum(dp[idx], 1e-6)[:, None]) @ np.array(inner)
            mask *= np.clip(side * 1.4 + 0.45, 0.0, 1.0)
        n1 = np.array([mnoise.noise(Vector(p) * 55.0) for p in co[idx]])
        n2 = np.array([mnoise.noise(Vector(p) * 21.0 + Vector((5.2, 1.3, 7.7))) for p in co[idx]])
        disp[idx] += A * np.sin(2 * np.pi * da[idx] / lam + 2.8 * n1) * (0.5 + 0.5 * n2) * mask
    calm = np.ones(len(co))
    for c, r in keep_sharp:
        calm *= np.clip(np.linalg.norm(co - np.array(c), axis=1) / r - 0.5, 0.0, 1.0)
    lump = np.array([mnoise.noise(Vector(p) * 7.5) for p in co]) * 0.0016
    lump += np.array([mnoise.noise(Vector(p) * 26.0 + Vector((3.0, 9.0, 1.0))) for p in co]) * 0.0006
    ridges = (np.abs(np.array([mnoise.noise(Vector(p) * 48.0 + Vector((7.0, 2.0, 4.0))) for p in co])) - 0.25) * -0.0009
    ridges += (np.abs(np.array([mnoise.noise(Vector(p) * 110.0 + Vector((1.0, 6.0, 3.0))) for p in co])) - 0.25) * -0.00025
    co += nrm * (disp + (lump + ridges) * calm)[:, None]
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def open_mouth_masks(hl, hj, nl, nj):
    """Mouth and gum masks for the open mouth, from where each skin point sits and which way it
    faces: the roof faces down inside the upper gum line, the floor and tongue face up inside the
    lower one, the corner webs face inwards, plus the throat; gums are the two swollen ridges."""
    ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0.0, 1.0)
    ux, uz = gum_at(UGUM, hl[:, 1])
    lx, lz = gum_at(LGUM, hj[:, 1])
    ax, aj = np.abs(hl[:, 0]), np.abs(hj[:, 0])
    roof = (ramp(-nl[:, 2], 0.10, 0.50) * ramp(ux + 0.004 - ax, 0.0, 0.006) * ramp(-0.027 - hl[:, 2], 0.0, 0.004)
            * ramp(0.250 - hl[:, 1], 0.0, 0.010) * ramp(hl[:, 1], 0.0, 0.020) * ramp(hl[:, 2] + 0.050, 0.0, 0.004))
    floor = (ramp(nj[:, 2], 0.10, 0.50) * ramp(lx + 0.003 - aj, 0.0, 0.006) * ramp(hj[:, 2] + 0.070, 0.0, 0.004)
             * ramp(0.212 - hj[:, 1], 0.0, 0.010) * ramp(hj[:, 1], 0.0, 0.020) * ramp(-0.036 - hj[:, 2], 0.0, 0.004))
    inward = -np.sign(hl[:, 0]) * nl[:, 0]
    cheek = (ramp(inward, 0.15, 0.55) * ramp(0.075 - hl[:, 1], 0.0, 0.010) * ramp(hl[:, 1] - 0.010, 0.0, 0.010)
             * ramp(0.037 - ax, 0.0, 0.004) * ramp(-0.030 - hl[:, 2], 0.0, 0.004))
    throat = ramp(0.036 - np.linalg.norm(hl - np.array((0.0, 0.034, -0.054)), axis=1), 0.0, 0.012)
    mouth = np.clip(roof + floor + cheek + throat, 0.0, 1.0)
    du = np.hypot(ax - ux, hl[:, 2] - uz)
    dl = np.hypot(aj - lx, hj[:, 2] - lz)
    gum = np.maximum(np.exp(-(du / 0.0068) ** 2) * ramp(0.242 - hl[:, 1], 0.0, 0.006) * ramp(hl[:, 1] - 0.048, 0.0, 0.012),
                     np.exp(-(dl / 0.0062) ** 2) * ramp(0.206 - hj[:, 1], 0.0, 0.006) * ramp(hj[:, 1] - 0.040, 0.0, 0.012))
    return mouth, np.clip(gum, 0.0, 1.0)


def attributes(me, H):
    n = len(me.vertices)
    co = np.empty(n * 3, np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nrm = np.empty(n * 3, np.float64)
    me.vertex_normals.foreach_get("vector", nrm)
    nrm = nrm.reshape(-1, 3)
    me.attributes.new("Dorsal", 'FLOAT', 'POINT').data.foreach_set("value", (nrm[:, 2] * 0.5 + 0.5).tolist())
    Hi = np.array(H.inverted())
    hl = co @ Hi[:3, :3].T + Hi[:3, 3]
    Rb = np.array(Matrix.Rotation(math.radians(JAW_OPEN), 3, 'X'))              # undo the jaw swing
    hj = (hl - np.array(JAW_HINGE)) @ Rb.T + np.array(JAW_HINGE)
    if JAW_OPEN > 1.0:
        nl = nrm @ Hi[:3, :3].T
        nl /= np.maximum(np.linalg.norm(nl, axis=1), 1e-9)[:, None]
        mouth, gum = open_mouth_masks(hl, hj, nl, nl @ Rb.T)
        me.attributes.new("Mouth", 'FLOAT', 'POINT').data.foreach_set("value", mouth.tolist())
        me.attributes.new("Gum", 'FLOAT', 'POINT').data.foreach_set("value", gum.tolist())
        return
    mouth = (np.clip((0.234 - hl[:, 1]) / 0.01, 0, 1) * np.clip((hl[:, 1] - 0.05) / 0.02, 0, 1)
             * np.clip((-0.026 - hl[:, 2]) / 0.006, 0, 1) * np.clip((hj[:, 2] + 0.062) / 0.006, 0, 1)
             * np.clip((0.032 - np.abs(hl[:, 0])) / 0.008, 0, 1))
    me.attributes.new("Mouth", 'FLOAT', 'POINT').data.foreach_set("value", mouth.tolist())
    gum = (np.clip((0.232 - hl[:, 1]) / 0.012, 0, 1) * np.clip((hl[:, 1] - 0.06) / 0.02, 0, 1)
           * np.exp(-((hl[:, 2] + 0.037) / 0.0075) ** 2) * np.clip((0.036 - np.abs(hl[:, 0])) / 0.01, 0, 1))
    gum = np.maximum(gum, np.clip((0.226 - hj[:, 1]) / 0.012, 0, 1) * np.clip((hj[:, 1] - 0.06) / 0.02, 0, 1)
                     * np.exp(-((hj[:, 2] + 0.054) / 0.006) ** 2) * np.clip((0.030 - np.abs(hj[:, 0])) / 0.01, 0, 1))
    me.attributes.new("Gum", 'FLOAT', 'POINT').data.foreach_set("value", np.clip(gum - mouth, 0, 1).tolist())


def build(coll, voxel):
    Hr = head_matrix()
    H = Hr @ Matrix.Scale(HS, 4)
    P = Parts()
    bm = bmesh.new()
    torso(bm, P)
    limbs(bm, P)
    head(bm, P, H)
    flank_photophores(P)
    try:
        import skimage  # noqa: F401  (signed-distance sculpt needs marching cubes)
        use_sdf = True
    except ImportError:
        use_sdf = False
    if use_sdf:
        bm.free()
        t = time.time()
        g = sdf_body(H, Hr.to_3x3(), voxel)
        reproject(g, P)
        body = sdf_mesh(g, coll)
        st = {"sdf_ops": g.ops, "grid": list(g.shape), "sdf_s": round(time.time() - t, 1)}
        apply_mod(body, 'LAPLACIANSMOOTH', iterations=1, lambda_factor=0.25, lambda_border=0.0,
                  use_volume_preserve=True, use_normalized=True)
    else:
        body = obj("SK_Glim_Hi", bm, coll)
        st = {"parts_faces": len(body.data.polygons)}
        st["remesh"] = apply_mod(body, 'REMESH', mode='VOXEL', voxel_size=voxel, adaptivity=0.0, use_smooth_shade=True)
        apply_mod(body, 'LAPLACIANSMOOTH', iterations=2, lambda_factor=0.3, lambda_border=0.0,
                  use_volume_preserve=True, use_normalized=True)
    neck_mid, nr, nt = polyline_at(NECK, 0.55)
    throat = (-perp_up(nt)).normalized()
    P.joints += [(neck_mid, nt, 0.05, 0.0005, 0.012, 0.05, throat), (Vector(NECK[0][0]), nt, 0.062, 0.0004, 0.013, 0.03, throat)]
    mz = (H.to_3x3() @ Y).normalized()
    hup = (H.to_3x3() @ Z).normalized()
    P.joints += [(H @ Vector((0, 0.120, 0.012)), mz, 0.05, 0.0015, 0.0068, 0.045, hup)]          # snarl folds on the muzzle
    for c, d in P.eyes:
        P.joints += [(c + (H.to_3x3() @ Vector((0, -0.012, 0))), (H.to_3x3() @ X).normalized(), 0.03, 0.0005, 0.0040, 0.016, None)]
    keep = [(c, 0.034) for c, d in P.eyes] + [(H @ Vector((0, 0.15, -0.045)), 0.05)]
    if JAW_OPEN > 1.0:                      # gums stay put so the fangs stay rooted
        keep += [(H @ Vector((0, 0.15, -0.034)), 0.06), (H @ jaw((0, 0.13, -0.046)), 0.06)]
    if not use_sdf:
        crease_fill(body.data, keep)
    skin_folds(body.data, P.joints, keep)
    attributes(body.data, H)
    st["use_sdf"] = use_sdf
    body.data.materials.clear()
    for p in body.data.polygons:
        p.use_smooth = True
    parts = {}
    for name, items, fn in (("Claws", P.claws, lambda bm, it: hook(bm, it[0], it[1], it[2], it[3], it[4])),
                            ("Teeth", P.teeth, lambda bm, it: hook(bm, it[0], it[1], it[2], it[3], it[4], 7, 7))):
        bm = bmesh.new()
        for it in items:
            fn(bm, it)
        ob = obj("SK_Glim_" + name, bm, coll)
        for p in ob.data.polygons:
            p.use_smooth = True
        parts[name] = ob
    bm = bmesh.new()
    glow = []
    for p, nrm, r in P.photos:
        vs = ellipsoid(bm, Vector(p) - nrm * r * 0.3, (r, r, r * 0.8), rot=nrm.to_track_quat('Z', 'Y').to_matrix(), segs=10, rings=6)
        g = random.choice((1.0, 1.0, 0.85, 0.55, 0.3))
        glow += [g] * len(vs)
    ph = obj("SK_Glim_Photophores", bm, coll, recalc=False)
    ph.data.attributes.new("Glow", 'FLOAT', 'POINT').data.foreach_set("value", glow)
    for p in ph.data.polygons:
        p.use_smooth = True
    parts["Photophores"] = ph
    bm = bmesh.new()
    for c, d in P.eyes:
        ellipsoid(bm, c, (EYE_R * HS,) * 3, rot=d.to_track_quat('Z', 'Y').to_matrix(), segs=32, rings=16)
    ey = obj("SK_Glim_Eyes", bm, coll)
    for p in ey.data.polygons:
        p.use_smooth = True
    parts["Eyes"] = ey
    st.update(tris=sum(len(p.vertices) - 2 for p in body.data.polygons), dims=[round(v, 3) for v in body.dimensions],
              photophores=len(P.photos), teeth=len(P.teeth), claws=len(P.claws))
    return body, parts, H, P, st


# ------------------------------------------------------------------ materials
def sock(node, ident, idx, out=False):
    c = node.outputs if out else node.inputs
    return next((s for s in c if s.identifier == ident), c[idx])


def feed(nt, s, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, s)
    else:
        s.default_value = v


def mix(nt, a, b, fac, blend='MIX'):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type, m.blend_type = 'RGBA', blend
    feed(nt, sock(m, "Factor_Float", 0), fac)
    feed(nt, sock(m, "A_Color", 6), a)
    feed(nt, sock(m, "B_Color", 7), b)
    return sock(m, "Result_Color", 2, out=True)


def fmix(nt, a, b, fac):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = 'FLOAT'
    feed(nt, sock(m, "Factor_Float", 0), fac)
    feed(nt, sock(m, "A_Float", 2), a)
    feed(nt, sock(m, "B_Float", 3), b)
    return sock(m, "Result_Float", 0, out=True)


def math_(nt, op, a, b=None):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    feed(nt, m.inputs[0], a)
    if b is not None:
        feed(nt, m.inputs[1], b)
    return m.outputs[0]


def maprange(nt, v, a, b, c, d):
    m = nt.nodes.new("ShaderNodeMapRange")
    feed(nt, m.inputs["Value"], v)
    for k, val in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
        m.inputs[k].default_value = val
    return m.outputs["Result"]


def noise(nt, vec, scale, detail=4.0, rough=0.5):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def voronoi(nt, vec, scale, feature='F1', out="Distance"):
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.feature = feature
    v.inputs["Scale"].default_value = scale
    nt.links.new(vec, v.inputs["Vector"])
    return v.outputs[out]


def attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a.outputs["Fac"]


def bsdf_set(b, **kw):
    for k, v in kw.items():
        name = k.replace("_", " ")
        if name in b.inputs:
            feed(b.id_data, b.inputs[name], v)


def new_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b, nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]


def ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (pos, col) in zip(els, stops):
        e.position, e.color = pos, (*col, 1)
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


def mat_skin():
    """Matte, translucent cave skin (olm / naked mole-rat reference): pale pink-grey, grey-violet
    saddles on the back, veins and capillaries under the skin, grime in every crease, mine dirt
    on the underside. No clear coat and no wet gloss: rough skin, low specular."""
    m, nt, b, co = new_mat("M_Glim_Skin")
    mot = noise(nt, co, 6.0, 6.0, 0.55)
    col = ramp(nt, mot, ((0.30, (0.40, 0.305, 0.29)), (0.72, (0.54, 0.43, 0.405))))
    blotch = maprange(nt, noise(nt, co, 14.0, 4.0, 0.6), 0.55, 0.72, 0.0, 0.40)
    col = mix(nt, col, (0.50, 0.24, 0.21, 1), blotch)
    yel = maprange(nt, noise(nt, co, 4.5, 3.0, 0.5), 0.50, 0.66, 0.0, 0.30)
    col = mix(nt, col, (0.46, 0.40, 0.30, 1), yel)
    dors = maprange(nt, attr(nt, "Dorsal"), 0.55, 0.98, 0.0, 1.0)
    saddle = math_(nt, 'MULTIPLY', dors, maprange(nt, noise(nt, co, 3.2, 3.0), 0.42, 0.62, 0.2, 0.8))
    col = mix(nt, col, (0.19, 0.17, 0.18, 1), saddle)
    vmask = maprange(nt, noise(nt, co, 2.4, 2.0), 0.46, 0.60, 0.0, 1.0)
    vein = math_(nt, 'MULTIPLY', maprange(nt, voronoi(nt, co, 9.0, 'DISTANCE_TO_EDGE'), 0.0, 0.02, 1.0, 0.0), vmask)
    col = mix(nt, col, (0.10, 0.095, 0.17, 1), math_(nt, 'MULTIPLY', vein, 0.55))
    cap = maprange(nt, voronoi(nt, co, 38.0, 'DISTANCE_TO_EDGE'), 0.0, 0.03, 1.0, 0.0)
    col = mix(nt, col, (0.46, 0.15, 0.14, 1), math_(nt, 'MULTIPLY', cap, 0.16))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 16, True
    ao.inputs["Distance"].default_value = 0.02
    cav = maprange(nt, ao.outputs["AO"], 0.15, 0.85, 0.0, 1.0)
    col = mix(nt, (0.11, 0.045, 0.040, 1), col, cav)
    belly = maprange(nt, attr(nt, "Dorsal"), 0.05, 0.45, 1.0, 0.0)
    dirt = math_(nt, 'MULTIPLY', belly, maprange(nt, noise(nt, co, 9.0, 5.0, 0.6), 0.40, 0.62, 0.15, 0.85))
    col = mix(nt, col, (0.085, 0.072, 0.058, 1), dirt)
    col = mix(nt, col, (0.050, 0.012, 0.014, 1), attr(nt, "Mouth"))
    col = mix(nt, col, (0.30, 0.085, 0.080, 1), attr(nt, "Gum"))
    rough = fmix(nt, 0.64, 0.58, dors)
    rough = fmix(nt, 0.80, rough, cav)
    rough = fmix(nt, rough, 0.85, dirt)
    cells = voronoi(nt, co, 240.0, 'F1')
    h = math_(nt, 'ADD', math_(nt, 'MULTIPLY', cells, 0.3), math_(nt, 'MULTIPLY', noise(nt, co, 140.0, 6.0, 0.6), 0.5))
    h = math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', vein, 0.6))
    wr = math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', noise(nt, co, 55.0, 5.0, 0.55), 0.5))
    h = math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', wr, 1.6))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(h, bump.inputs["Height"])
    bsdf_set(b, Base_Color=col, Roughness=rough, Specular_IOR_Level=0.3, Subsurface_Weight=0.32,
             Subsurface_Radius=(1.0, 0.35, 0.25), Subsurface_Scale=0.012, Coat_Weight=0.0, Normal=bump.outputs["Normal"])
    return m


def mat_eye():
    """Matte black eye; the tapetum only shows as eyeshine when the eye faces the lamp."""
    m, nt, b, co = new_mat("M_Glim_Eye")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    face = math_(nt, 'POWER', math_(nt, 'SUBTRACT', 1.0, lw.outputs["Facing"]), 40.0)
    bsdf_set(b, Base_Color=(0.006, 0.006, 0.007, 1), Roughness=0.32, Specular_IOR_Level=0.3, Coat_Weight=0.0,
             Emission_Color=(0.50, 0.80, 0.24, 1), Emission_Strength=math_(nt, 'MULTIPLY', face, 3.4))
    return m


def mat_photo():
    m, nt, b, co = new_mat("M_Glim_Photophore")
    bsdf_set(b, Base_Color=(0.58, 0.66, 0.66, 1), Roughness=0.55, Specular_IOR_Level=0.3, Subsurface_Weight=0.4,
             Subsurface_Radius=(0.5, 0.9, 0.9), Subsurface_Scale=0.004,
             Emission_Color=(0.22, 0.92, 0.80, 1), Emission_Strength=math_(nt, 'MULTIPLY', attr(nt, "Glow"), 1.6))
    return m


def mat_simple(name, color, rough, sss=0.0, trans=0.0, spec=0.35):
    m, nt, b, co = new_mat(name)
    bsdf_set(b, Base_Color=(*color, 1), Roughness=rough, Specular_IOR_Level=spec, Coat_Weight=0.0, Subsurface_Weight=sss,
             Subsurface_Radius=(1.0, 0.6, 0.4), Subsurface_Scale=0.003, Transmission_Weight=trans)
    return m


def mat_rock():
    m, nt, b, co = new_mat("M_Concept_Rock")
    col = ramp(nt, noise(nt, co, 2.2, 8.0, 0.62), ((0.3, (0.018, 0.017, 0.016)), (0.75, (0.072, 0.064, 0.056))))
    wet = maprange(nt, noise(nt, co, 0.9, 3.0), 0.42, 0.55, 0.14, 0.80)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise(nt, co, 9.0, 10.0, 0.65), bump.inputs["Height"])
    bsdf_set(b, Base_Color=col, Roughness=wet, Normal=bump.outputs["Normal"])
    return m


def mat_wood(name="M_Concept_Timber", tint=1.0):
    m, nt, b, co = new_mat(name)
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = 'MULTIPLY'
    nt.links.new(co, sc.inputs[0])
    sc.inputs[1].default_value = (9.0, 0.5, 9.0) if name.endswith("Lagging") else (9.0, 9.0, 0.6)
    col = ramp(nt, noise(nt, sc.outputs["Vector"], 1.6, 8.0, 0.6),
               ((0.3, (0.030 * tint, 0.021 * tint, 0.014 * tint)), (0.7, (0.10 * tint, 0.072 * tint, 0.046 * tint))))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    nt.links.new(noise(nt, sc.outputs["Vector"], 6.0, 10.0, 0.7), bump.inputs["Height"])
    bsdf_set(b, Base_Color=col, Roughness=0.86, Normal=bump.outputs["Normal"])
    return m


def mat_rust():
    m, nt, b, co = new_mat("M_Concept_Rust")
    col = ramp(nt, noise(nt, co, 14.0, 6.0, 0.6), ((0.3, (0.035, 0.022, 0.016)), (0.72, (0.13, 0.055, 0.025))))
    bsdf_set(b, Base_Color=col, Roughness=0.78, Metallic=0.25)
    return m


def mat_fog(density):
    m = bpy.data.materials.new("M_Concept_Fog")
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type != 'OUTPUT_MATERIAL']:
        nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    return m


# ------------------------------------------------------------------ mine drift set
def box(bm, c, half, rot=None):
    M = Matrix.Translation(Vector(c)) @ (rot if rot is not None else Matrix()) @ Matrix.Diagonal((*half, 1))
    bmesh.ops.create_cube(bm, size=2.0, matrix=M)


def drift(coll):
    rock, wood, lag, rust = mat_rock(), mat_wood(), mat_wood("M_Concept_Lagging", 0.8), mat_rust()
    bm = bmesh.new()
    prof = [(-1.3, -0.05), (-1.3, 1.3)] + [(1.3 * math.cos(math.pi - math.pi * k / 28), 1.3 + 1.35 * math.sin(math.pi * k / 28))
                                          for k in range(1, 28)] + [(1.3, 1.3), (1.3, -0.05)]
    rows = [[bm.verts.new((x, -5.0 + 12.0 * j / 80, z)) for x, z in prof] for j in range(81)]
    for A, B in zip(rows, rows[1:]):
        for k in range(len(prof) - 1):
            bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    fl = bmesh.ops.create_grid(bm, x_segments=60, y_segments=140, size=1.0,
                               matrix=Matrix.Translation((0, 1.0, 0)) @ Matrix.Diagonal((1.35, 6.0, 1.0, 1.0)))
    for v in fl["verts"]:
        v.co.z += math.sin(v.co.x * 7.1 + v.co.y * 3.3) * 0.006 + math.sin(v.co.y * 11.7 - v.co.x * 5.1) * 0.004
    ob = obj("SET_Drift", bm, coll)
    ob.data.materials.append(rock)
    tex = bpy.data.textures.new("TX_DriftRock", 'CLOUDS')
    tex.noise_scale, tex.noise_depth = 0.35, 4
    ss = ob.modifiers.new("Sub", 'SUBSURF')
    ss.levels = ss.render_levels = 1
    d = ob.modifiers.new("Rock", 'DISPLACE')
    d.texture, d.strength, d.mid_level = tex, 0.22, 0.5
    for p in ob.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    for ys in (0.55, 2.95, 4.9):                                     # timber sets: posts and caps
        for s in (1, -1):
            box(bm, (1.12 * s, ys, 1.0), (0.10, 0.10, 1.04), Matrix.Rotation(R(-3 * s), 4, 'Y'))
        box(bm, (0, ys, 2.12), (1.35, 0.11, 0.11))
    tb = obj("SET_Timbers", bm, coll)
    tb.data.materials.append(wood)
    bv = tb.modifiers.new("Bevel", 'BEVEL')
    bv.width, bv.segments = 0.012, 2
    bm = bmesh.new()                                                 # lagging boards laid over the caps
    for i in range(9):
        x = -0.84 + i * 0.21
        for (y0, y1) in ((0.42, 3.08), (2.82, 5.03)):
            box(bm, (x + random.uniform(-0.01, 0.01), (y0 + y1) / 2, 2.257 + random.uniform(-0.006, 0.004)),
                (0.097, (y1 - y0) / 2, 0.025), Matrix.Rotation(random.uniform(-0.01, 0.01), 4, 'Y'))
    lg = obj("SET_Lagging", bm, coll)
    lg.data.materials.append(lag)
    bv = lg.modifiers.new("Bevel", 'BEVEL')
    bv.width, bv.segments = 0.006, 2
    bm = bmesh.new()                                                 # narrow-gauge track
    for s in (1, -1):
        box(bm, (0.30 * s, 1.0, 0.045), (0.018, 6.0, 0.032))
    for j in range(20):
        box(bm, (random.uniform(-0.02, 0.02), -4.6 + j * 0.62, 0.012), (0.48, 0.065, 0.04), Matrix.Rotation(random.uniform(-0.04, 0.04), 4, 'Z'))
    tr = obj("SET_Track", bm, coll)
    tr.data.materials.append(rust)
    tr.data.materials.append(wood)
    for p in tr.data.polygons:
        p.material_index = 0 if abs(p.center.z - 0.045) < 0.034 and abs(abs(p.center.x) - 0.30) < 0.03 else 1
    bm = bmesh.new()                                                 # loose rock
    for i in range(60):
        x, y = random.uniform(-1.15, 1.15), random.uniform(-3.0, 5.5)
        if abs(x) < 0.42 and -1.6 < y < 2.0:
            continue
        s = random.uniform(0.025, 0.11) * (1.6 if abs(x) > 0.9 else 1.0)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
                                         matrix=Matrix.Translation((x, y, s * 0.35)) @ Matrix.Rotation(random.uniform(0, 6.3), 4, 'Z')
                                         @ Matrix.Diagonal((s * random.uniform(0.8, 1.3), s, s * random.uniform(0.45, 0.7), 1)))
        for v in res["verts"]:
            v.co += Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * s * 0.12
    rk = obj("SET_Rubble", bm, coll)
    rk.data.materials.append(rock)
    fb = bmesh.new()
    bmesh.ops.create_cube(fb, size=2.0, matrix=Matrix.Translation((0, 1.0, 1.35)) @ Matrix.Diagonal((1.45, 6.2, 1.42, 1)))
    fo = obj("SET_Fog", fb, coll)
    fo.data.materials.append(mat_fog(0.016))


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def setup_shot(scene, coll, name, eyes_w, head_w, fwd_w, body_w):
    """Cameras are placed from where the creature is looking, so it always meets the lens."""
    f = Vector((fwd_w.x, fwd_w.y, 0)).normalized()
    side = Vector((-f.y, f.x, 0))
    if name == "hero":                         # crouched player, 1.8 m away, a little off-axis
        loc = head_w + f * 1.75 + side * 0.34
        loc.z = 0.98
        tgt, lens, fstop, power = head_w.lerp(body_w, 0.35), 30, 2.4, 55.0
    elif name == "head":                       # portrait for the design sheet
        loc = head_w + f * 0.50 + side * 0.36
        loc.z = head_w.z + 0.06
        tgt, lens, fstop, power = head_w, 55, 2.8, 10.0
    else:                                      # ceiling pose: looking up from a crouch
        loc, tgt, lens, fstop, power = Vector((0.32, -0.85, 1.12)), Vector((0.0, 1.25, 1.92)), 24, 2.8, 70.0
    cam = bpy.data.objects.get("CAM_" + name) or bpy.data.objects.new("CAM_" + name, bpy.data.cameras.new("CAM_" + name))
    if cam.name not in coll.objects:
        coll.objects.link(cam)
    cam.location = loc
    aim(cam, tgt)
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_distance = (eyes_w - loc).length
    scene.camera = cam
    sp = bpy.data.objects.get("LGT_HeadLamp_" + name)
    if sp is None:
        sp = bpy.data.objects.new("LGT_HeadLamp_" + name, bpy.data.lights.new("LGT_HeadLamp_" + name, 'SPOT'))
        coll.objects.link(sp)
    sp.location = loc + Vector((0.12, 0.0, 0.14))
    aim(sp, head_w)
    sp.data.energy, sp.data.color = power, (1.0, 0.965, 0.92)
    sp.data.spot_size, sp.data.spot_blend, sp.data.shadow_soft_size = R(50), 0.65, 0.02
    return cam


def activate(scene, name):
    """Shot = its camera plus its own head lamp (the others are switched off)."""
    scene.camera = bpy.data.objects["CAM_" + name]
    for ob in bpy.data.objects:
        if ob.name.startswith("LGT_HeadLamp_"):
            ob.hide_render = ob.name != "LGT_HeadLamp_" + name


def world_and_deep_light(scene, coll):
    rim = bpy.data.objects.new("LGT_Deep", bpy.data.lights.new("LGT_Deep", 'AREA'))
    coll.objects.link(rim)
    rim.location = (-0.5, 6.0, 1.9)
    aim(rim, (0, 2.0, 1.5))
    rim.data.energy, rim.data.size, rim.data.color = 45.0, 0.5, (0.5, 0.62, 1.0)
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) if w.node_tree else None
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0006, 0.0007, 0.0009, 1)


def compositor(scene):
    try:
        tree = bpy.data.node_groups.new("TD_Comp", "CompositorNodeTree")
        scene.compositing_node_group = tree
        rl = tree.nodes.new("CompositorNodeRLayers")
        gl = tree.nodes.new("CompositorNodeGlare")
        for k, v in (("glare_type", 'BLOOM'), ("threshold", 1.0), ("size", 7)):
            try:
                setattr(gl, k, v)
            except (AttributeError, TypeError):
                pass
        for name, v in (("Type", 'Bloom'), ("Threshold", 1.0), ("Strength", 0.6), ("Size", 0.55)):
            s = gl.inputs.get(name)
            if s is not None:
                try:
                    s.default_value = v
                except TypeError:
                    pass
        tree.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        out = tree.nodes.new("NodeGroupOutput")
        tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
        tree.links.new(gl.outputs["Image"], out.inputs[0])
        scene.render.use_compositing = True
        return "bloom"
    except Exception as e:
        print("[glim] compositor:", e)
        return "none"


def render_setup(scene, samples, res):
    scene.render.engine = 'CYCLES'
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = t
                break
            except TypeError:
                continue
        cp.get_devices()
        for d in cp.devices:
            d.use = d.type != 'CPU'
        scene.cycles.device = 'GPU' if any(d.type != 'CPU' for d in cp.devices) else 'CPU'
    except Exception as e:
        print("[glim] device setup:", e)
    scene.cycles.samples = samples
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res, int(res * 9 / 16)
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    scene.render.image_settings.file_format = 'PNG'




def main():
    global HEAD_YPR, ROOT_M
    o = parse()
    HEAD_YPR, ROOT_M = POSES[o["pose"]]
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    root = bpy.data.collections.new("TD_Glim")
    scene.collection.children.link(root)
    cre = bpy.data.collections.new("CR_Glim")
    root.children.link(cre)
    body, parts, H, P, st = build(cre, float(o["voxel"]))
    body.data.materials.append(mat_skin())
    parts["Eyes"].data.materials.append(mat_eye())
    parts["Photophores"].data.materials.append(mat_photo())
    parts["Teeth"].data.materials.append(mat_simple("M_Glim_Teeth", (0.66, 0.61, 0.49), 0.48, sss=0.3, trans=0.2))
    parts["Claws"].data.materials.append(mat_simple("M_Glim_Claw", (0.032, 0.027, 0.022), 0.58))
    rig = bpy.data.objects.new("GLIM_Root", None)
    cre.objects.link(rig)
    rig.matrix_world = ROOT_M
    for ob in [body] + list(parts.values()):
        ob.parent = rig
    st_set = bpy.data.collections.new("SET_Concept")
    root.children.link(st_set)
    drift(st_set)
    world_and_deep_light(scene, st_set)
    st["comp"] = compositor(scene)
    render_setup(scene, int(o["samples"]), int(o["res"]))
    bpy.context.view_layer.update()
    eyes_w = sum((ROOT_M @ c for c, d in P.eyes), Vector()) / len(P.eyes)
    head_w = ROOT_M @ (H @ Vector((0, 0.09, -0.02)))
    fwd_w = (ROOT_M.to_3x3() @ H.to_3x3() @ Y).normalized()
    body_w = ROOT_M @ Vector((0, 0.2, 0.2))
    st["eyes_world"] = [round(v, 3) for v in eyes_w]
    st["build_s"] = round(time.time() - T0, 1)
    shots = [s for s in o["shots"].split(",") if s in ("hero", "head", "ceiling")]
    for name in reversed(shots):
        setup_shot(scene, st_set, name, eyes_w, head_w, fwd_w, body_w)
    activate(scene, shots[0])
    if o["save"]:
        os.makedirs(os.path.dirname(o["save"]), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=o["save"])
    if o["render"]:
        os.makedirs(os.path.dirname(o["render"]), exist_ok=True)
        for name in shots:
            activate(scene, name)
            base, ext = os.path.splitext(o["render"])
            scene.render.filepath = o["render"] if name == shots[0] else "%s_%s%s" % (base, name.capitalize(), ext)
            t = time.time()
            bpy.ops.render.render(write_still=True)
            st["render_%s_s" % name] = round(time.time() - t, 1)
        st["device"] = scene.cycles.device
    print("@@JSON@@" + json.dumps(st))


if __name__ == "__main__":
    main()
