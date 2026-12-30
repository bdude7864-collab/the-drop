"""THE DROP - Ana's clothes: patterns grown off her body in the rest pose, cut, and simulated into the pose.

A garment starts as her body pushed out by some ease, fused, smoothed like a stretched skin (so it bridges hollows as cloth does) and
cut along planes at neck, hem and cuffs, then netted with even quads. drape() then moves her into the pose with the garment on.
"""
import math

import os
import pickle
import sys
import time

import bpy  # before bmesh and mathutils when it runs as a module
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import td_ana_body as B


def mesh_object(name, V, F, col=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], [list(map(int, f)) for f in F])
    me.update()
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def arrays(me):
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    return V.reshape(-1, 3), [tuple(p.vertices) for p in me.polygons]


def applied(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    return me


def voxel_shell(V, F, size, name="shell"):
    """One closed skin around the mesh."""
    ob = mesh_object(name, V, F)
    m = ob.modifiers.new("R", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = size
    m.adaptivity = 0.0
    me = applied(ob)
    v, f = arrays(me)
    bpy.data.objects.remove(ob)
    return v, f


def neighbours(n, F):
    """The averaging of every vertex over its neighbours along the edges, as a function; and the edges."""
    E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])}))
    i, j = np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]])
    deg = np.maximum(np.bincount(i, minlength=n), 1)

    def average(v):
        return np.stack([np.bincount(i, v[j, k], n) / deg for k in range(v.shape[1])], 1)
    return average, E


def nearest(V, k=1):
    """A search tree over points: call the result with a point for [(place, number, distance), ...]."""
    kd = KDTree(len(V))
    for i, p in enumerate(V):
        kd.insert(p, i)
    kd.balance()
    return lambda p: kd.find_n(p, k)


def push_out(V, tree, ease):
    """Vertices nearer to the body than ease (or inside it) go out to ease."""
    out = V.copy()
    ease = np.broadcast_to(ease, (len(V),))
    for i, p in enumerate(V):
        loc, nor, _, d = tree.find_nearest(Vector(p))
        if loc is None:
            continue
        s = (Vector(p) - loc).dot(nor)
        sd = d if s >= 0 else -d
        if sd < ease[i]:
            out[i] = np.array(loc) + np.array(nor) * ease[i]
    return out


def grow(V, F, N, ease, size, rounds=24, lam=0.55, keep=None):
    """The body pushed out along its normals by ease (per vertex), fused, then smoothed while staying ease * 0.6 off the skin."""
    P = V + N * np.broadcast_to(ease, (len(V),))[:, None]
    v, f = voxel_shell(P, F, size)
    tree = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, t)) for t in F])
    A, _ = neighbours(len(v), f)
    near = nearest(V)
    e = np.broadcast_to(ease, (len(V),))[[near(p)[0][1] for p in v]]
    for r in range(rounds):
        v = v + lam * (A(v) - v)
        if r % 3 == 2 or r == rounds - 1:
            v = push_out(v, tree, e * 0.62)
    return v, f


def cut(v, f, planes):
    """Cut away what lies on the positive side of each plane (point, normal); planes may come with a test(points) saying where they act."""
    bm = bmesh.new()
    for p in v:
        bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    for q in f:
        bm.faces.new([bm.verts[i] for i in q])
    for pl in planes:
        co, no = pl[0], pl[1]
        act = pl[2] if len(pl) > 2 else None
        faces = [q for q in bm.faces if act is None or act(np.array(q.calc_center_median()))]
        geom = set(faces) | {e for q in faces for e in q.edges} | {x for q in faces for x in q.verts}
        r = bmesh.ops.bisect_plane(bm, geom=list(geom), dist=1e-6, plane_co=Vector(co), plane_no=Vector(no), clear_outer=False, clear_inner=False)
        dead = [q for q in bm.faces if (act is None or act(np.array(q.calc_center_median()))) and (Vector(q.calc_center_median()) - Vector(co)).dot(Vector(no)) > 1e-7]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
    # the biggest piece only
    seen, best = set(), []
    for q in bm.faces:
        if q in seen:
            continue
        st, isl = [q], []
        seen.add(q)
        while st:
            x = st.pop()
            isl.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y not in seen:
                        seen.add(y)
                        st.append(y)
        if len(isl) > len(best):
            best = isl
    keep = set(best)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if q not in keep], context="FACES")
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.verts.index_update()
    vv = np.array([x.co[:] for x in bm.verts])
    ff = [tuple(x.index for x in q.verts) for q in bm.faces]
    bm.free()
    return vv, ff


def quads(v, f, n, name="q"):
    """An even net of about n quads over the same surface (QuadriFlow), borders kept."""
    ob = mesh_object(name, v, f)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.delete(bm, geom=[q for e in bm.edges if len(e.link_faces) > 2 for q in e.link_faces[2:]], context="FACES")
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=True, preserve_attributes=False,
                                         smooth_normals=False, mode="FACES", target_faces=int(n), seed=1)
    vv, ff = arrays(ob.data)
    bpy.data.objects.remove(ob)
    return vv, ff, r


# ------------------------------------------------------------------ the clothes in the rest pose
def light(which="pinned"):
    """The light body (LOD1, 13,575 vertices) with the full one's features; it is what the cloth collides with."""
    d = B.load(B.DNA_DIR + "body_head_combined.dna")
    m = d["mesh"][1]
    V = B.z(m["P"].astype(float))
    Q, _ = B.quads(m)
    J, W = B.weights(m)
    full, _ = B.figure()
    R, _ = B.rest(which, 1.0)
    near = nearest(full["V"], 3)
    move = R - full["V"]
    for i, p in enumerate(V.copy()):
        hits = near(p)
        w = np.array([1 / (h[2] + 1e-5) for h in hits])
        V[i] += (w[:, None] * move[[h[1] for h in hits]]).sum(0) / w.sum()
    return dict(V=V, Q=Q, F=B.tri(Q), J=J, W=W)


def garments(which="pinned"):
    """T-shirt, pyjama trousers and cardigan round the standing body: {name: (vertices, faces)}."""
    L = light(which)
    pickle.dump(L, open(os.path.join(B.WORK, 'light.pkl'), 'wb'))
    t0 = time.time()
    rig = B.figure()[1]
    # the manikin: no head, closed at the neck
    bm = bmesh.new()
    for p in L['V']: bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    for q in L['Q']: bm.faces.new([bm.verts[i] for i in q])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1.475], context='VERTS')
    seen, best = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, isl = [v], []; seen.add(v)
        while st:
            x = st.pop(); isl.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o not in seen: seen.add(o); st.append(o)
        if len(isl) > len(best): best = isl
    keep = set(best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS')
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); bm.verts.index_update()
    MV = np.array([v.co[:] for v in bm.verts]); MF = [tuple(v.index for v in f.verts) for f in bm.faces]; MN = np.array([v.normal[:] for v in bm.verts]); bm.free()
    P = {n: rig.p(n) for n in rig.names}
    arm = {s: (P['upperarm_' + s], P['lowerarm_' + s], P['hand_' + s]) for s in 'lr'}
    def armness(V):
        """0 on the trunk, 1 out on the arm; and how far along (0 shoulder, 1 elbow, 2 wrist)."""
        out = np.zeros(len(V)); al = np.zeros(len(V))
        for s in 'lr':
            a, e, h = arm[s]; sg = 1 if s == 'l' else -1
            t1 = (V - a) @ B.unit(e - a) / np.linalg.norm(e - a); t2 = (V - e) @ B.unit(h - e) / np.linalg.norm(h - e)
            side = (V[:, 0] * sg > 0.13) & (V[:, 2] > 0.80) 
            k = np.where(t2 > 0, 1 + t2, np.clip(t1, -1, 1))
            d = np.linalg.norm(V - np.where((t2 > 0)[:, None], e + np.clip(t2, 0, 1.2)[:, None] * (h - e), a + np.clip(t1, 0, 1)[:, None] * (e - a)), axis=1)
            on = side & (d < 0.13) & (k > 0.05)
            al = np.where(on, k, al); out = np.where(on, np.clip(k / 0.3, 0, 1), out)
        return out, al
    def garment(name, ease, voxel, rounds, planes, n):
        t = time.time()
        v, f = grow(MV, MF, MN, ease, voxel, rounds)
        v, f = cut(v, f, planes)
        a = len(v)
        try:
            v, f, r = quads(v, f, n)
        except Exception as e:
            print('quadriflow', e); r = None
        print(name, a, '->', len(v), len(f), r, 'box', v.min(0).round(3), v.max(0).round(3), round(time.time() - t, 1), 's')
        return v, f
    ak, al = armness(MV); z = MV[:, 2]
    near = lambda s: (lambda c: c[0] * (1 if s == 'l' else -1) > 0.12)
    def on_arm(s):
        a, e, _ = arm[s]; x = B.unit(e - a); L_ = np.linalg.norm(e - a)
        return lambda c: np.dot(c - a, x) > 0.4 * L_ and np.linalg.norm((c - a) - x * np.dot(c - a, x)) < 0.105
    pl_arm = lambda s, t: (arm[s][0] + (arm[s][1] - arm[s][0]) * t, B.unit(arm[s][1] - arm[s][0]), on_arm(s))
    def pl_wrist(s, t):
        a, e, h = arm[s]
        return (e + (h - e) * t, B.unit(h - e), lambda c, e=e, h=h, sg=(1 if s == 'l' else -1): c[0] * sg > 0.2 and np.dot(c - e, h - e) > 0)
    out = {}
    # T-shirt
    e = 0.014 + 0.016 * np.clip((1.15 - z) / 0.25, 0, 1) + 0.014 * ak
    up = lambda x0: (lambda c: abs(c[0]) < x0 and c[2] > 1.25)
    nn = B.unit([0, -0.79, 1.0])
    out['shirt'] = garment('shirt', e, 0.008, 20, [((0, 0, 0.800), (0, 0, -1)), pl_arm('l', .62), pl_arm('r', .62), ((0, -0.06, 1.350), nn, up(0.105))], 5200)
    # pyjama trousers
    e = 0.012 + 0.022 * np.clip((0.95 - z) / 0.2, 0, 1)
    out['trousers'] = garment('trousers', e, 0.008, 14, [((0, 0, 0.985), (0, 0, 1)), ((0, 0, 0.075), (0, 0, -1)), ((0.30, 0, 0), (1, 0, 0)), ((-0.30, 0, 0), (-1, 0, 0))], 6400)
    # cardigan
    e = 0.026 + 0.012 * np.clip((1.2 - z) / 0.3, 0, 1) + 0.008 * ak - 0.012 * np.clip((al - 1.75) / 0.2, 0, 1)
    v, f = grow(MV, MF, MN, e, 0.009, 22)
    f0 = lambda c: c[1] < -0.02 and abs(c[0]) < 0.14
    planes = [((0, 0, 0.700), (0, 0, -1)), pl_wrist('l', .97), pl_wrist('r', .97), ((0, 0.075, 1.425), B.unit([0, -0.30, 1.0]), up(0.16))]
    v, f = cut(v, f, planes)
    # the open front: a wedge, narrow at the hem and wide at the neck
    def wedge(c): return c[1] < 0.0 and abs(c[0]) < 0.022 + max(0, (c[2] - 1.02)) * 0.17
    fk = [q for q in f if not wedge(np.mean([v[i] for i in q], 0))]
    used = sorted({i for q in fk for i in q}); mp = {a: b for b, a in enumerate(used)}
    v = v[used]; f = [tuple(mp[i] for i in q) for q in fk]
    # straighten the jagged edge of the wedge
    a = len(v)
    bm = bmesh.new()
    for p in v: bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    for q in f: bm.faces.new([bm.verts[i] for i in q])
    for _ in range(12):
        new = {}
        for x in bm.verts:
            bb = [ed.other_vert(x) for ed in x.link_edges if ed.is_boundary]
            if len(bb) == 2 and x.co.y < 0 and x.co.z > 0.705: new[x] = x.co * 0.4 + (bb[0].co + bb[1].co) * 0.3
        for x, c in new.items(): x.co = c
    bm.verts.index_update(); v = np.array([x.co[:] for x in bm.verts]); bm.free()
    v, f, r = quads(v, f, 7600)
    print('cardigan', a, '->', len(v), len(f), r, v.min(0).round(3), v.max(0).round(3))
    out['cardigan'] = (v, f)
    pickle.dump(out, open(os.path.join(B.WORK, 'garments.pkl'), 'wb'))
    return out


# ------------------------------------------------------------------ into the pose
def drape(which, piece, frames=90):
    """Moves the body from the rest pose, already lying, into the pose and lets one garment fall round it (Blender's cloth).
    The order is trousers, shirt, cardigan: each collides with the body and with what is under it."""
    L = pickle.load(open(os.path.join(B.WORK, 'light.pkl'), 'rb')); GM = pickle.load(open(os.path.join(B.WORK, 'garments.pkl'), 'rb'))
    rig = B.figure()[1]
    P = rig.P
    fin = B.posed(which)
    R1, Q1 = fin['R'], fin['Q']
    par = rig.parent; pv = rig.i['pelvis']
    loc = [np.eye(3) if par[k] < 0 or k == pv else R1[par[k]].T @ R1[k] for k in range(len(par))]
    MOVE, END = 44, frames
    def at(t, lift):
        n = len(par); R, Q = [None] * n, [None] * n
        e = B.smooth(t)
        for k in rig.order:
            p = par[k]
            if p < 0: R[k], Q[k] = np.eye(3), P[k].copy(); continue
            if k == pv: R[k], Q[k] = R1[pv], Q1[pv] + np.array([0, -0.02 * (1 - e), lift]); continue
            R[k] = R[p] @ B.part(loc[k], e); Q[k] = Q[p] + R[p] @ (P[k] - P[p])
        return np.array(R), np.array(Q)
    # keep the exact joint places at the end (the solver may stretch a little)
    KEYS = np.linspace(0, 1, 15)
    bodies = []
    for t in KEYS:
        R, Q = at(t, 0.075 * (1 - t))
        if t == 1: R, Q = R1, Q1
        v = B.skin(L['V'], L['J'], L['W'], R, Q, P)
        if t == 1: v = B.settle(v, room=which)
        bodies.append(v)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, END; sc.render.fps = 25
    sc.gravity = (9.81 * 0.1736, 0, -9.81 * 0.985)           # the flat leans ten degrees towards her feet
    def collider(name, frames, F, outer, fric):
        ob = mesh_object(name, frames[0], F)
        ob.shape_key_add(name='Basis')
        for i, v in enumerate(frames[1:], 1):
            kb = ob.shape_key_add(name='k%d' % i); kb.data.foreach_set('co', np.asarray(v, np.float32).ravel()); kb.slider_max = 1
            f = lambda j: 1 + MOVE * j / (len(frames) - 1)
            for j in (i - 1, i, i + 1):
                if j < len(frames):
                    kb.value = 1.0 if j == i else 0.0
                    kb.keyframe_insert('value', frame=f(j))
        act = ob.data.shape_keys.animation_data.action
        for fc in (act.layers[0].strips[0].channelbags[0].fcurves if hasattr(act, 'layers') and len(act.layers) else act.fcurves):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        m = ob.modifiers.new('Col', 'COLLISION')
        ob.collision.thickness_outer = outer; ob.collision.thickness_inner = 0.02; ob.collision.cloth_friction = fric; ob.collision.damping = 0.4
        return ob
    collider('body', bodies, [tuple(map(int, f)) for f in L['F']], 0.004, 12)
    fl = mesh_object('floor', [(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [(0, 1, 2, 3)])
    fl.modifiers.new('Col', 'COLLISION'); fl.collision.thickness_outer = 0.002; fl.collision.cloth_friction = 20
    layers = {'trousers': [], 'shirt': ['trousers'], 'cardigan': ['trousers', 'shirt']}[piece]
    for n in layers:
        d = pickle.load(open(os.path.join(B.WORK, 'drape_%s_%s.pkl' % (which, n)), 'rb'))
        collider(n, d['keys'], d['F'], 0.003, 8)
    R0, Q0 = at(0, 0.075)
    g = R1[pv]
    v0, f0 = GM[piece]
    v = (v0 - P[pv]) @ g.T + Q0[pv]
    ob = mesh_object(piece, v, f0)
    for p in ob.data.polygons: p.use_smooth = True
    cm = ob.modifiers.new('Cloth', 'CLOTH'); cs = cm.settings
    S = dict(shirt=(0.16, 12, 6, 0.15, 1.05), trousers=(0.20, 14, 8, 0.25, 1.04), cardigan=(0.42, 18, 9, 1.6, 1.03))[piece]
    area = sum(p.area for p in ob.data.polygons)
    cs.quality = 7; cs.mass = S[0] * area / len(v) * 60          # Blender's cloth likes heavier vertices than real ones
    cs.tension_stiffness = cs.compression_stiffness = S[1]; cs.shear_stiffness = S[2]; cs.bending_stiffness = S[3]
    cs.tension_damping = cs.compression_damping = 6; cs.shear_damping = 5; cs.bending_damping = 0.8; cs.air_damping = 1.2
    cs.shrink_min = 1 - S[4]
    cc = cm.collision_settings; cc.collision_quality = 3; cc.distance_min = 0.003; cc.use_self_collision = piece == 'cardigan'; cc.self_distance_min = 0.004; cc.impulse_clamp = 0
    if piece == 'trousers':        # the waistband stays where it is on her
        vg = ob.vertex_groups.new(name='pin'); w = np.clip((v0[:, 2] - 0.972) / 0.006, 0, 1)
        for i in np.nonzero(w)[0]: vg.add([int(i)], float(w[i]) * 0.6, 'REPLACE')
    cm.point_cache.frame_start, cm.point_cache.frame_end = 1, END
    t0 = time.time(); keep = {}
    kf = [1 + MOVE * j / (len(KEYS) - 1) for j in range(len(KEYS))]
    for fr in range(1, END + 1):
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).data
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); keep[fr] = a.reshape(-1, 3).copy()
        if fr % 20 == 0: print(piece, fr, round(time.time() - t0, 1), 's', keep[fr].min(0).round(3), keep[fr].max(0).round(3), flush=True)
    keys = [keep[max(1, min(END, int(round(k))))] for k in kf[:-1]] + [keep[END]]
    pickle.dump(dict(V=keep[END], F=[tuple(f) for f in f0], keys=keys, rest=v0, mid=keep[MOVE + 1]), open(os.path.join(B.WORK, 'drape_%s_%s.pkl' % (which, piece)), 'wb'))
    print('done', piece, round(time.time() - t0, 1))
