# ==========================================================================
#  THE DROP  -  "Listener" creature, concept build (Blender 5.3, headless)
#
#  A blind cave predator that hunts by sound. It has no eyes: the face is a
#  ridged dish of skin (the way a barn owl's facial disc works) that funnels
#  sound to the ears, with a vertical mouth in the middle of it. Two skin-
#  covered bumps are all that is left of the eyes. Emaciated and long-limbed,
#  it moves low on all fours.
#
#  Built like a sculpt: a skeleton of capsules, ribs, vertebrae and shoulder
#  blades is unioned with a voxel remesh so the skin reads as stretched over
#  bone, then the dish and the mouth are cut with booleans and the result is
#  remeshed and relaxed. Claws and teeth stay separate, hard-edged objects.
#
#  The concept scene is a 1890s mine drift: timber sets, wet rock, a head
#  lamp from the player's crouched eye line and cold light from deeper in.
#
#  Run:  blender -b --factory-startup --python td_creature_listener.py --
#            [--save PATH.blend] [--render PATH.png] [--samples N] [--res W]
#  (also runs with the bpy module: python3 td_creature_listener.py -- ...)
# ==========================================================================
import bpy, bmesh, math, os, sys, random, time, json
from mathutils import Vector, Matrix

T0 = time.time()
random.seed(7)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def parse():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"save": "", "render": "", "samples": "64", "res": "1280", "scene": "1"}
    for i in range(len(a) - 1):
        if a[i].startswith("--") and a[i][2:] in o:
            o[a[i][2:]] = a[i + 1]
    return o["save"], o["render"], int(o["samples"]), int(o["res"]), o["scene"] == "1"


# ------------------------------------------------------------------ anatomy (metres, facing -Y)
# Spine centre line from the rump to the base of the skull, with its radius.
SPINE = [((0, 0.56, 0.64), 0.060), ((0, 0.44, 0.71), 0.095), ((0, 0.30, 0.76), 0.088),
         ((0, 0.16, 0.79), 0.078), ((0, 0.02, 0.83), 0.108), ((0, -0.14, 0.87), 0.130),
         ((0, -0.28, 0.885), 0.120), ((0, -0.41, 0.85), 0.074), ((0, -0.54, 0.74), 0.050),
         ((0, -0.65, 0.62), 0.050)]
TORSO_ELL = (0.86, 1.06)          # deep, narrow chest: lateral / vertical
FACE_O = Vector((0.02, -0.84, 0.565))   # centre of the dish's rim plane
FACE_F = Vector((0.42, -1, 0.10)).normalized()
HEAD_ROLL = math.radians(11)      # concept pose: head tilted, listening
DISH_RX, DISH_RZ, DISH_D = 0.128, 0.152, 0.072


def spine_y(yq):
    pts = [(Vector(p), r) for p, r in SPINE]
    if yq >= pts[0][0].y:
        return pts[0]
    for (p0, r0), (p1, r1) in zip(pts, pts[1:]):
        if p1.y <= yq <= p0.y:
            t = (p0.y - yq) / (p0.y - p1.y)
            return p0.lerp(p1, t), r0 + (r1 - r0) * t
    return pts[-1]


def spine_frame(yq):
    d = (spine_y(yq - 0.01)[0] - spine_y(yq + 0.01)[0]).normalized()   # towards the head
    up = (Z - d * Z.dot(d)).normalized()
    return d, up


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
            n = len(B)
            for k in range(n):
                bm.faces.new((A[0], B[(k + 1) % n], B[k]))
        elif len(B) == 1:
            n = len(A)
            for k in range(n):
                bm.faces.new((A[k], A[(k + 1) % n], B[0]))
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
    mids = max(1, int(L / 0.025))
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


def profiled(bm, p0, p1, prof, segs=12):
    """Limb segment with a muscle profile: (t along the bone, radius) pairs."""
    p0, p1 = Vector(p0), Vector(p1)
    tube(bm, [p0.lerp(p1, t) for t, r in prof], [r for t, r in prof], segs)


def chain(bm, pts, radii, segs=14, ell=(1.0, 1.0)):
    for i in range(len(pts) - 1):
        capsule(bm, pts[i], pts[i + 1], radii[i], radii[i + 1], segs, ell)


def ellipsoid(bm, c, radii, rot=None, segs=16, rings=10):
    M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot is not None else Matrix()) \
        @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=M)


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


def cone(bm, base, direction, length, r):
    d = Vector(direction).normalized()
    M = Matrix.Translation(Vector(base) + d * (length / 2)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r, radius2=r * 0.08,
                          depth=length, matrix=M)


def face_matrix():
    zf = FACE_F.cross(X).normalized()
    xf = FACE_F.cross(zf).normalized()
    R = Matrix.Rotation(HEAD_ROLL, 3, FACE_F)
    xf, zf = R @ xf, R @ zf
    M = Matrix((xf, FACE_F, zf)).transposed().to_4x4()
    M.translation = FACE_O
    return M


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def dish_radius(th):
    """Heart-shaped facial disc: ellipse with a notch at the top and a slight point at the chin."""
    re = 1.0 / math.sqrt((math.sin(th) / DISH_RX) ** 2 + (math.cos(th) / DISH_RZ) ** 2)
    lumps = 1 + 0.05 * math.sin(5 * th + 1.3) + 0.03 * math.sin(9 * th + 0.4) + 0.015 * math.sin(17 * th + 2.0)
    return re * lumps * (1 - 0.16 * math.exp(-(wrap(th) / 0.33) ** 2)) * (1 + 0.06 * math.exp(-(wrap(th - math.pi) / 0.4) ** 2))


def dish_depth(r, th):
    x = dish_radius(th) * r * math.sin(th)
    z = dish_radius(th) * r * math.cos(th)
    base = DISH_D * max(0.0, 1 - r * r) ** 0.9
    pleats = 0.0075 * math.sin(22 * th + 2.2 * math.sin(5 * th)) * smooth(0.2, 0.7, r) * (1 - smooth(0.9, 1.0, r)) \
        * (0.7 + 0.3 * math.sin(3 * th + 0.8))
    folds = 0.0035 * math.sin(r * 34) * smooth(0.55, 0.9, r) * (1 - smooth(0.94, 1.0, r))
    groove = 0.010 * math.exp(-(x / 0.010) ** 2) * smooth(0.0, 0.05, z) * (1 - smooth(0.85, 1.0, r))
    return base + pleats + folds + groove


# ------------------------------------------------------------------ the body
def limbs(bm):
    claws = []
    for side, reach, step in ((1, -0.04, 0.05), (-1, 0.10, -0.03)):    # (+X = its left)
        s = side
        S, E = Vector((0.165 * s, -0.31, 0.92)), Vector((0.30 * s, -0.36 - 0.4 * reach, 0.52))
        W, K = Vector((0.290 * s, -0.70 - reach, 0.11)), Vector((0.285 * s, -0.81 - reach, 0.036))
        profiled(bm, S, E, ((0, 0.041), (0.15, 0.047), (0.45, 0.041), (0.8, 0.032), (1.0, 0.030)))
        profiled(bm, E, W, ((0, 0.031), (0.18, 0.037), (0.45, 0.031), (0.8, 0.022), (1.0, 0.020)))
        ellipsoid(bm, S + Vector((0.006 * s, 0, 0.01)), (0.05, 0.055, 0.045))       # shoulder
        ellipsoid(bm, E, (0.036, 0.034, 0.036), segs=12, rings=8)                    # elbow knob
        ellipsoid(bm, W, (0.025, 0.024, 0.024), segs=12, rings=8)                    # wrist
        capsule(bm, W, K, 0.022, 0.025, 12, ell=(1.45, 0.62))                        # flat hand
        fwd = Vector((K.x - W.x, K.y - W.y, 0)).normalized()
        lat = Vector((-fwd.y, fwd.x, 0))
        for i, (ang, ln) in enumerate(((-0.42, 0.88), (-0.14, 1.0), (0.14, 0.98), (0.42, 0.84))):
            dr = (fwd * math.cos(ang * s) + lat * math.sin(ang * s)).normalized()
            P0 = K + lat * (0.014 * (i - 1.5) * s)
            P1 = P0 + dr * 0.070 * ln; P1.z = 0.050
            P2 = P1 + dr * 0.056 * ln; P2.z = 0.040
            P3 = P2 + dr * 0.044 * ln; P3.z = 0.011
            chain(bm, [P0, P1, P2, P3], [0.0105, 0.0090, 0.0075, 0.0055], 10)
            claws.append((P3, dr * 0.75 - Z * 0.66, 0.032, 0.0056))
        dt = (fwd * math.cos(-1.0 * s) + lat * math.sin(-1.0 * s)).normalized()      # thumb, inner side
        T0_ = W + lat * (-0.018 * s); T0_.z = 0.07
        T1 = T0_ + dt * 0.05; T1.z = 0.035
        T2 = T1 + dt * 0.036; T2.z = 0.010
        chain(bm, [T0_, T1, T2], [0.010, 0.008, 0.0055], 10)
        claws.append((T2, dt * 0.75 - Z * 0.66, 0.024, 0.0050))

        H = Vector((0.115 * s, 0.42, 0.70))
        Kn, A = Vector((0.30 * s, 0.22 - step, 0.42)), Vector((0.22 * s, 0.50 - step, 0.13))
        B = Vector((0.215 * s, 0.37 - step, 0.032))
        profiled(bm, H, Kn, ((0, 0.058), (0.25, 0.063), (0.6, 0.049), (1.0, 0.037)))
        profiled(bm, Kn, A, ((0, 0.037), (0.2, 0.041), (0.55, 0.031), (1.0, 0.021)))
        ellipsoid(bm, H, (0.07, 0.075, 0.07))                                        # hip
        ellipsoid(bm, Kn, (0.043, 0.04, 0.042), segs=12, rings=8)                     # knee knob
        ellipsoid(bm, A, (0.027, 0.03, 0.027), segs=12, rings=8)                      # ankle
        capsule(bm, A, B, 0.024, 0.024, 12, ell=(1.3, 0.7))
        ffw = Vector((B.x - A.x, B.y - A.y, 0)).normalized()
        flat = Vector((-ffw.y, ffw.x, 0))
        for i, ang in enumerate((-0.35, -0.12, 0.12, 0.35)):
            dr = (ffw * math.cos(ang * s) + flat * math.sin(ang * s)).normalized()
            P0 = B + flat * (0.012 * (i - 1.5) * s)
            P1 = P0 + dr * 0.048; P1.z = 0.034
            P2 = P1 + dr * 0.036; P2.z = 0.009
            chain(bm, [P0, P1, P2], [0.0095, 0.0075, 0.0050], 10)
            claws.append((P2, dr * 0.8 - Z * 0.6, 0.022, 0.0048))
    return claws


def torso(bm):
    pts = [Vector(p) for p, r in SPINE]
    chain(bm, pts, [r for p, r in SPINE], 18, TORSO_ELL)
    for i in range(9):                                                   # ribs, sloping back
        yq = 0.10 - i * 0.048
        c, R = spine_y(yq)
        d, up = spine_frame(yq)
        for side in (1, -1):
            pp, rr = [], []
            for k in range(10):
                a = 0.30 + (2.45 - 0.30) * k / 9
                pp.append(c + X * side * math.sin(a) * (R * TORSO_ELL[0] + 0.002)
                          + up * math.cos(a) * (R * TORSO_ELL[1] + 0.002) - d * (0.04 * k / 9))
                rr.append(0.0105 - 0.004 * k / 9)
            tube(bm, pp, rr, 8)
    yq = 0.54
    while yq > -0.60:                                                    # vertebrae along the back
        c, R = spine_y(yq)
        d, up = spine_frame(yq)
        ellipsoid(bm, c + up * (R * TORSO_ELL[1] - 0.003), (0.013, 0.016, 0.012), segs=10, rings=6)
        yq -= 0.04
    for s in (1, -1):
        ellipsoid(bm, (0.085 * s, -0.27, 0.985), (0.046, 0.072, 0.030))          # shoulder blades, hunched
        ellipsoid(bm, (0.08 * s, 0.36, 0.78), (0.030, 0.046, 0.028), segs=12, rings=8)   # hip crests


def head(bm, F):
    ellipsoid(bm, FACE_O + Vector((-0.01, 0.12, 0.03)), (0.072, 0.105, 0.078))      # skull
    R3 = F.to_3x3()
    ellipsoid(bm, F @ Vector((0, -0.035, -0.006)), (0.14, 0.08, 0.17), rot=R3, segs=24, rings=14)   # face plate
    ellipsoid(bm, F @ Vector((0, -0.09, -0.125)), (0.060, 0.060, 0.050), rot=R3)    # throat under the dish
    n = 96
    rim, rad = [], []
    for k in range(n):
        th = 2 * math.pi * k / n
        rb = dish_radius(th)
        rim.append(F @ Vector((rb * math.sin(th), 0.004, rb * math.cos(th))))
        rad.append((0.0165 - 0.004 * math.exp(-(wrap(th) / 0.4) ** 2)) * (1 + 0.22 * math.sin(7 * th + 0.5)))
    tube(bm, rim, rad, 10, closed=True, fixed_x=R3 @ Y)


def dish_cutter(F):
    bm = bmesh.new()
    NR, NT = 22, 96
    rings = [[bm.verts.new(F @ Vector((0, -dish_depth(0, 0), 0)))]]
    for i in range(1, NR + 1):
        r = i / NR
        rings.append([bm.verts.new(F @ Vector((dish_radius(t) * 0.98 * r * math.sin(t), -dish_depth(r, t),
                                               dish_radius(t) * 0.98 * r * math.cos(t))))
                      for t in [2 * math.pi * k / NT for k in range(NT)]])
    front = [bm.verts.new(F @ Vector((dish_radius(t) * 0.98 * math.sin(t), 0.07, dish_radius(t) * 0.98 * math.cos(t))))
             for t in [2 * math.pi * k / NT for k in range(NT)]]
    rings += [front, [bm.verts.new(F @ Vector((0, 0.07, 0)))]]
    bridge(bm, rings)
    return bm


def mouth_cutter(F):
    bm = bmesh.new()
    n, zc, hz, hw = 32, -0.048, 0.050, 0.013
    outline = [(hw * math.sin(2 * math.pi * k / n) * (1 - 0.15 * math.cos(2 * math.pi * k / n)),
                zc + hz * math.cos(2 * math.pi * k / n)) for k in range(n)]
    front = [bm.verts.new(F @ Vector((x, -0.02, z))) for x, z in outline]
    back = [bm.verts.new(F @ Vector((x * 0.6, -0.105, z * 0.85 + zc * 0.15))) for x, z in outline]
    bridge(bm, [[bm.verts.new(F @ Vector((0, -0.02, zc)))], front, back, [bm.verts.new(F @ Vector((0, -0.105, zc)))]])
    return bm


def teeth(F):
    bm = bmesh.new()
    zc, hz, hw = -0.048, 0.050, 0.013
    for row, (dy, inset) in enumerate(((-0.004, 1.06), (-0.018, 0.78))):
        for side in (1, -1):
            for k in range(12):
                zr = -0.88 + 1.76 * (k + (0.5 if side < 0 else 0.0)) / 12
                z = zc + hz * zr
                w = hw * math.sqrt(max(0.0, 1 - zr * zr))
                r = math.hypot(w, z) / dish_radius(math.pi)
                y = -dish_depth(min(r, 1.0), math.pi) + dy
                base = F @ Vector((side * (w * inset + 0.0006), y, z))
                d = F.to_3x3() @ Vector((-side, 0.25 + random.uniform(-0.1, 0.1), random.uniform(-0.15, 0.15)))
                cone(bm, base, d, random.uniform(0.013, 0.024) * (0.8 if row else 1.0), 0.0026)
    return bm


def eye_bumps(bm, F):
    for s in (1, -1):
        x, z = 0.05 * s, 0.05
        th = math.atan2(x, z)
        r = math.hypot(x, z) / dish_radius(th)
        ellipsoid(bm, F @ Vector((x, -dish_depth(r, th) + 0.001, z)), (0.021, 0.011, 0.015), rot=F.to_3x3(),
                  segs=14, rings=8)


# ------------------------------------------------------------------ mesh ops
def obj(name, bm, coll):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def apply_mod(ob, kind, **kw):
    m = ob.modifiers.new(kind, kind)
    for k, v in kw.items():
        if k == "solver":
            for s in v:
                try:
                    m.solver = s
                    break
                except TypeError:
                    continue
        else:
            setattr(m, k, v)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(m)
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    return len(me.polygons)


def build(coll):
    F = face_matrix()
    bm = bmesh.new()
    torso(bm)
    claws = limbs(bm)
    head(bm, F)
    body = obj("SK_Listener_Hi", bm, coll)
    stats = {"parts_faces": len(body.data.polygons)}
    stats["remesh1"] = apply_mod(body, 'REMESH', mode='VOXEL', voxel_size=0.004, adaptivity=0.0, use_smooth_shade=True)
    for name, make in (("CUT_Dish", dish_cutter), ("CUT_Mouth", mouth_cutter)):
        cut = obj(name, make(F), coll)
        cut.hide_render = True
        stats[name] = apply_mod(body, 'BOOLEAN', operation='DIFFERENCE', object=cut, solver=('MANIFOLD', 'EXACT'))
        bpy.data.objects.remove(cut, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    eye_bumps(bm, F)
    bm.to_mesh(body.data)
    bm.free()
    stats["remesh2"] = apply_mod(body, 'REMESH', mode='VOXEL', voxel_size=0.003, adaptivity=0.0, use_smooth_shade=True)
    stats["smooth"] = apply_mod(body, 'LAPLACIANSMOOTH', iterations=2, lambda_factor=0.35, lambda_border=0.0,
                                use_volume_preserve=True, use_normalized=True)
    for p in body.data.polygons:
        p.use_smooth = True
    Finv = F.inverted()                                    # 'Dish' = inside of the facial disc, for the shader
    vals = []
    for v in body.data.vertices:
        pl = Finv @ v.co
        th = math.atan2(pl.x, pl.z)
        r = math.hypot(pl.x, pl.z) / dish_radius(th)
        vals.append((1 - smooth(0.78, 1.0, r)) * (1 - smooth(-0.004, 0.012, pl.y)) * smooth(-0.17, -0.12, pl.y))
    body.data.attributes.new("Dish", 'FLOAT', 'POINT').data.foreach_set("value", vals)
    bmc = bmesh.new()
    for base, d, ln, r in claws:
        cone(bmc, base, d, ln, r)
    cl = obj("SK_Listener_Claws", bmc, coll)
    th = obj("SK_Listener_Teeth", teeth(F), coll)
    for o in (cl, th):
        for p in o.data.polygons:
            p.use_smooth = True
    body.data.materials.clear()                            # booleans add an empty slot per cutter
    body.data.polygons.foreach_set("material_index", [0] * len(body.data.polygons))
    stats["dims"] = [round(v, 3) for v in body.dimensions]
    return body, cl, th, stats


# ------------------------------------------------------------------ materials
def sock(node, ident, fallback_index, out=False):
    coll = node.outputs if out else node.inputs
    for s in coll:
        if s.identifier == ident:
            return s
    return coll[fallback_index]


def feed(nt, sock_, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock_)
    else:
        sock_.default_value = v


def mix(nt, a, b, fac, blend='MIX'):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type, m.blend_type = 'RGBA', blend
    feed(nt, sock(m, "Factor_Float", 0), fac)
    feed(nt, sock(m, "A_Color", 6), a)
    feed(nt, sock(m, "B_Color", 7), b)
    return sock(m, "Result_Color", 2, out=True)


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
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return m, nt, b, tc.outputs["Object"]


def mat_skin():
    m, nt, b, co = new_mat("M_Listener_Skin")
    mot = noise(nt, co, 7.0, 6.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e0, e1 = ramp.color_ramp.elements
    e0.position, e0.color = 0.38, (0.165, 0.152, 0.146, 1)
    e1.position, e1.color = 0.68, (0.30, 0.275, 0.262, 1)
    nt.links.new(mot, ramp.inputs["Fac"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 26.0
    nt.links.new(co, vor.inputs["Vector"])
    veins = maprange(nt, vor.outputs["Distance"], 0.0, 0.03, 1.0, 0.0)
    vmask = maprange(nt, noise(nt, co, 3.0, 2.0), 0.48, 0.62, 0.0, 1.0)
    vm = nt.nodes.new("ShaderNodeMath"); vm.operation = 'MULTIPLY'
    nt.links.new(veins, vm.inputs[0]); nt.links.new(vmask, vm.inputs[1])
    col = mix(nt, ramp.outputs["Color"], (0.10, 0.11, 0.15, 1), vm.outputs[0])
    vmix = nt.nodes.new("ShaderNodeMath"); vmix.operation = 'MULTIPLY'
    nt.links.new(vm.outputs[0], vmix.inputs[0]); vmix.inputs[1].default_value = 0.45
    col = mix(nt, ramp.outputs["Color"], col, vmix.outputs[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 16, True
    ao.inputs["Distance"].default_value = 0.035
    cav = maprange(nt, ao.outputs["AO"], 0.25, 0.95, 0.0, 1.0)
    col = mix(nt, (0.035, 0.028, 0.024, 1), col, cav)
    att = nt.nodes.new("ShaderNodeAttribute"); att.attribute_name = "Dish"
    inner = mix(nt, (0.30, 0.095, 0.085, 1), (0.16, 0.05, 0.05, 1), noise(nt, co, 40.0, 4.0))
    col = mix(nt, col, inner, att.outputs["Fac"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(co, sep.inputs[0])
    dust = maprange(nt, sep.outputs["Z"], 0.03, 0.20, 0.75, 0.0)          # mine dirt on hands and feet
    col = mix(nt, col, (0.05, 0.043, 0.037, 1), dust)
    rough0 = maprange(nt, noise(nt, co, 11.0, 3.0), 0.3, 0.7, 0.34, 0.55)
    rmix = nt.nodes.new("ShaderNodeMix"); rmix.data_type = 'FLOAT'
    nt.links.new(att.outputs["Fac"], sock(rmix, "Factor_Float", 0))
    nt.links.new(rough0, sock(rmix, "A_Float", 2)); sock(rmix, "B_Float", 3).default_value = 0.2
    rough = sock(rmix, "Result_Float", 0, out=True)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.0015
    hsum = nt.nodes.new("ShaderNodeMath"); hsum.operation = 'ADD'
    nt.links.new(noise(nt, co, 85.0, 8.0, 0.62), hsum.inputs[0])
    vw = nt.nodes.new("ShaderNodeMath"); vw.operation = 'MULTIPLY'
    nt.links.new(vm.outputs[0], vw.inputs[0]); vw.inputs[1].default_value = 0.6
    nt.links.new(vw.outputs[0], hsum.inputs[1])
    nt.links.new(hsum.outputs[0], bump.inputs["Height"])
    bsdf_set(b, Base_Color=col, Roughness=rough, Subsurface_Weight=0.3, Subsurface_Radius=(1.0, 0.42, 0.28),
             Subsurface_Scale=0.03, Coat_Weight=0.22, Coat_Roughness=0.24, Normal=bump.outputs["Normal"])
    return m


def mat_simple(name, color, rough, coat=0.0, sss=0.0):
    m, nt, b, co = new_mat(name)
    bsdf_set(b, Base_Color=(*color, 1), Roughness=rough, Coat_Weight=coat, Subsurface_Weight=sss,
             Subsurface_Radius=(1.0, 0.5, 0.3), Subsurface_Scale=0.004)
    return m


def mat_rock():
    m, nt, b, co = new_mat("M_Concept_Rock")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e0, e1 = ramp.color_ramp.elements
    e0.position, e0.color = 0.3, (0.018, 0.017, 0.016, 1)
    e1.position, e1.color = 0.75, (0.070, 0.062, 0.055, 1)
    nt.links.new(noise(nt, co, 2.2, 8.0, 0.62), ramp.inputs["Fac"])
    wet = maprange(nt, noise(nt, co, 0.9, 3.0), 0.42, 0.55, 0.12, 0.78)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise(nt, co, 9.0, 10.0, 0.65), bump.inputs["Height"])
    bsdf_set(b, Base_Color=ramp.outputs["Color"], Roughness=wet, Normal=bump.outputs["Normal"])
    return m


def mat_wood():
    m, nt, b, co = new_mat("M_Concept_Timber")
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = 'MULTIPLY'
    nt.links.new(co, sc.inputs[0]); sc.inputs[1].default_value = (9.0, 9.0, 0.6)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e0, e1 = ramp.color_ramp.elements
    e0.position, e0.color = 0.3, (0.035, 0.024, 0.016, 1)
    e1.position, e1.color = 0.7, (0.11, 0.078, 0.050, 1)
    nt.links.new(noise(nt, sc.outputs["Vector"], 1.6, 8.0, 0.6), ramp.inputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    nt.links.new(noise(nt, sc.outputs["Vector"], 6.0, 10.0, 0.7), bump.inputs["Height"])
    bsdf_set(b, Base_Color=ramp.outputs["Color"], Roughness=0.86, Normal=bump.outputs["Normal"])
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
    v.inputs["Anisotropy"].default_value = 0.3
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    return m


# ------------------------------------------------------------------ mine drift set
def drift(coll, rock, wood):
    bm = bmesh.new()
    prof = [(-1.3, -0.05), (-1.3, 1.3)] + [(1.3 * math.cos(math.pi - math.pi * k / 24), 1.3 + 1.05 * math.sin(math.pi * k / 24))
                                          for k in range(1, 24)] + [(1.3, 1.3), (1.3, -0.05)]
    rows = []
    for j in range(73):
        y = -5.0 + 12.0 * j / 72
        rows.append([bm.verts.new((x, y, z)) for x, z in prof])
    for A, B in zip(rows, rows[1:]):
        for k in range(len(prof) - 1):
            bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    floor = bmesh.ops.create_grid(bm, x_segments=60, y_segments=120, size=1.0,
                                  matrix=Matrix.Translation((0, 1.0, 0)) @ Matrix.Diagonal((1.35, 6.0, 1.0, 1.0)))
    for v in floor["verts"]:
        n = math.sin(v.co.x * 7.1 + v.co.y * 3.3) * 0.006 + math.sin(v.co.y * 11.7 - v.co.x * 5.1) * 0.004
        v.co.z += n - 0.006 * (abs(v.co.x) < 0.35)
    ob = obj("SET_Drift", bm, coll)
    ob.data.materials.append(rock)
    tex = bpy.data.textures.new("TX_DriftRock", 'CLOUDS')
    tex.noise_scale = 0.35
    tex.noise_depth = 4
    ss = ob.modifiers.new("Sub", 'SUBSURF'); ss.levels = ss.render_levels = 1
    d = ob.modifiers.new("Rock", 'DISPLACE'); d.texture = tex; d.strength = 0.22; d.mid_level = 0.5
    d.vertex_group = ""
    for p in ob.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    for ys in (0.95, 2.7, 4.5):                                          # timber sets: posts and cap
        for s in (1, -1):
            M = Matrix.Translation((1.12 * s, ys, 1.0)) @ Matrix.Rotation(math.radians(-3 * s), 4, 'Y') \
                @ Matrix.Diagonal((0.10, 0.10, 1.04, 1))
            bmesh.ops.create_cube(bm, size=2.0, matrix=M)
        bmesh.ops.create_cube(bm, size=2.0, matrix=Matrix.Translation((0, ys, 2.12)) @ Matrix.Diagonal((1.35, 0.11, 0.11, 1)))
    tb = obj("SET_Timbers", bm, coll)
    tb.data.materials.append(wood)
    bv = tb.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.012; bv.segments = 2
    bm = bmesh.new()                                                     # loose rock on the floor
    for i in range(46):
        x, y = random.uniform(-1.15, 1.15), random.uniform(-3.0, 5.5)
        if abs(x) < 0.55 and -1.1 < y < 0.8:
            continue
        s = random.uniform(0.025, 0.11) * (1.6 if abs(x) > 0.9 else 1.0)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
                                         matrix=Matrix.Translation((x, y, s * 0.35)) @ Matrix.Rotation(random.uniform(0, 6.3), 4, 'Z')
                                         @ Matrix.Diagonal((s * random.uniform(0.8, 1.3), s, s * random.uniform(0.45, 0.7), 1)))
        for v in res["verts"]:
            v.co += Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * s * 0.12
    rk = obj("SET_Rubble", bm, coll)
    rk.data.materials.append(rock)
    fog = bpy.data.meshes.new("SET_Fog")
    fb = bmesh.new()
    bmesh.ops.create_cube(fb, size=2.0, matrix=Matrix.Translation((0, 1.0, 1.3)) @ Matrix.Diagonal((1.45, 6.2, 1.42, 1)))
    fb.to_mesh(fog); fb.free()
    fo = bpy.data.objects.new("SET_Fog", fog)
    coll.objects.link(fo)
    fog.materials.append(mat_fog(0.020))


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def lighting_camera(scene, coll):
    tgt = Vector((0.05, -0.32, 0.60))
    cam = bpy.data.objects.new("CAM_Concept", bpy.data.cameras.new("CAM_Concept"))
    coll.objects.link(cam)
    cam.location = (1.02, -2.72, 0.80)
    aim(cam, tgt)
    cam.data.lens = 35
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 2.4
    cam.data.dof.focus_distance = (FACE_O - cam.location).length
    scene.camera = cam
    sp = bpy.data.objects.new("LGT_HeadLamp", bpy.data.lights.new("LGT_HeadLamp", 'SPOT'))
    coll.objects.link(sp)
    sp.location = (1.24, -2.62, 1.08)
    aim(sp, FACE_O + Vector((0, 0.15, 0.05)))
    sp.data.energy, sp.data.color = 85.0, (1.0, 0.93, 0.82)
    sp.data.spot_size, sp.data.spot_blend, sp.data.shadow_soft_size = math.radians(40), 0.55, 0.025
    rim = bpy.data.objects.new("LGT_Deep", bpy.data.lights.new("LGT_Deep", 'AREA'))
    coll.objects.link(rim)
    rim.location = (-0.9, 1.5, 1.95)
    aim(rim, (0.0, -0.3, 0.8))
    rim.data.energy, rim.data.size, rim.data.color = 45.0, 0.8, (0.55, 0.68, 1.0)
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) if w.node_tree else None
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0008, 0.0009, 0.0011, 1)
        bg.inputs["Strength"].default_value = 1.0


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
        gpus = [d for d in cp.devices if d.type != 'CPU']
        for d in cp.devices:
            d.use = d.type != 'CPU'
        scene.cycles.device = 'GPU' if gpus else 'CPU'
    except Exception as e:
        print("[listener] device setup:", e)
    scene.cycles.samples = samples
    scene.cycles.adaptive_threshold = 0.02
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
    save, render, samples, res, with_scene = parse()
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.collections.new("TD_Listener")
    scene.collection.children.link(root)
    cre = bpy.data.collections.new("CR_Listener")
    root.children.link(cre)
    body, claws, teeth_, stats = build(cre)
    body.data.materials.append(mat_skin())
    claws.data.materials.append(mat_simple("M_Listener_Claw", (0.045, 0.040, 0.036), 0.28, coat=0.5))
    teeth_.data.materials.append(mat_simple("M_Listener_Teeth", (0.55, 0.49, 0.36), 0.32, sss=0.15))
    if with_scene:
        st = bpy.data.collections.new("SET_Concept")
        root.children.link(st)
        drift(st, mat_rock(), mat_wood())
        lighting_camera(scene, st)
    render_setup(scene, samples, res)
    stats["tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
    stats["build_s"] = round(time.time() - T0, 1)
    if save:
        os.makedirs(os.path.dirname(save), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save)
    if render:
        os.makedirs(os.path.dirname(render), exist_ok=True)
        scene.render.filepath = render
        bpy.ops.render.render(write_still=True)
        stats["render_s"] = round(time.time() - T0 - stats["build_s"], 1)
        stats["device"] = scene.cycles.device
    print("@@JSON@@" + json.dumps(stats))


main()
