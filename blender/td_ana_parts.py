"""THE DROP - Ana's parts made ready for the game mesh.

parts(pose) takes the draped clothes and the light body and writes export/ana/work/parts_<pose>.pkl:
  the clothes smoothed, laid outside the skin and each other, pressed by floor, wall and wardrobe;
  flat pattern pieces for each garment in metres, grain upright (trousers: four legs' halves; shirt and cardigan: front, back, sleeves),
  so that knit and print can be laid on in millimetres;
  the way along the cloth from every point to the open edge (for ribs and hems);
  skin weights to a small skeleton (SMALL: 54 joints with Unreal's names) for skin and clothes.
"""
import os
import pickle

import bpy  # before mathutils when it runs as a module
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import td_ana_body as B
import td_ana_cloth as C
import td_ana_poses as poses


def parts(which="pinned"):
    rig = B.figure()[1]
    P = rig.P
    fin = B.posed(which); R1, Q1 = fin['R'], fin['Q']
    SMALL = ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head']
    for s in 'lr':
        SMALL += [x + '_' + s for x in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot')]
        SMALL += ['%s_0%d_%s' % (f, k, s) for f in B.FINGERS for k in (1, 2, 3)]
    sidx = {n: i for i, n in enumerate(SMALL)}
    to_small = np.zeros(len(rig.names), int)
    for k, n in enumerate(rig.names):
        j = k
        while rig.names[j] not in sidx: j = rig.parent[j]
        to_small[k] = sidx[rig.names[j]]
    def small_weights(J, W):
        out = np.zeros((len(J), len(SMALL)))
        for a in range(J.shape[1]): np.add.at(out, (np.arange(len(J)), to_small[J[:, a]]), W[:, a])
        return out
    # ------------------------------------------------ skin: the light mesh (LOD1), its head from the face rig's LOD2
    d = B.load(B.DNA_DIR + 'body_head_combined.dna'); m = d['mesh'][1]
    V = B.z(m['P'].astype(float)); Q, QT = B.quads(m); UV = m['uv'].astype(float); J, W = B.weights(m)
    f = B.face_rig(); hm = f.d['mesh'][f.d['meshes'].index('head_lod2_mesh')]
    nh = len(hm['P']); r0 = B.z(hm['P'].astype(float))
    M = f.world(f.deltas(**poses.EXPR[which])); r1 = B.z(f.move(hm, M))
    L = pickle.load(open(os.path.join(B.WORK, 'light.pkl'), 'rb'))
    VR = L['V'].copy()
    k = B.smooth((r0[:, 2] - 1.43) / 0.04)[:, None]
    VR[:nh] = B.features(V[:nh] * (1 - k) + r0 * k) + (r1 - r0)
    VP = B.settle(B.skin(VR, J, W, R1, Q1, P), room=which)
    sw = small_weights(J, W)
    # ------------------------------------------------ clothes
    D = {n: pickle.load(open(os.path.join(B.WORK, 'drape_%s_%s.pkl' % (which, n)), 'rb')) for n in ('trousers', 'shirt', 'cardigan')}
    def tidy(v, F, rounds, lam):
        A, _ = C.neighbours(len(v), F)
        for _ in range(rounds):
            v = v + lam * (A(v) - v)
            v = v - lam * 0.94 * (A(v) - v)
        return v
    def fan(F): return np.array([(q[0], q[i], q[i + 1]) for q in F for i in range(1, len(q) - 1)])
    def bvh(v, F): return BVHTree.FromPolygons([tuple(map(float, p)) for p in v], [tuple(map(int, q)) for q in F])
    def outside(v, tree, gap, reach=0.05):
        out = v.copy()
        for i, p in enumerate(v):
            loc, nor, _, dist = tree.find_nearest(Vector(p), reach)
            if loc is None: continue
            s = (Vector(p) - loc).dot(nor)
            if s < gap and (s >= 0 or dist < 0.035): out[i] = np.array(loc) + np.array(nor) * gap
        return out
    bodyT = bvh(VP, fan(Q))
    def press(v, lo=0.0015):
        v = v.copy(); v[:, 2] = np.maximum(v[:, 2], lo); v[:, 1] = np.minimum(v[:, 1], 0.3045)
        free = 0.006 + (1.58 + v[:, 1]) * 0.0752 - 0.003 + np.maximum(0, 0.215 - v[:, 0]) * 0.75 + np.maximum(0, 0.17 - v[:, 0]) ** 2 * 14
        on = (v[:, 0] > 0.02); v[:, 2] = np.where(on & (v[:, 2] > free), free, v[:, 2]); return v
    def nrm(v, F): return B.normals(v, fan(F))
    tr = outside(tidy(D['trousers']['V'], D['trousers']['F'], 5, .5), bodyT, 0.0035); tr = press(tidy(tr, D['trousers']['F'], 2, .4))
    sh = outside(tidy(D['shirt']['V'], D['shirt']['F'], 7, .5), bodyT, 0.0035)
    sh = outside(sh, bvh(tr, D['trousers']['F']), 0.003); sh = press(tidy(sh, D['shirt']['F'], 2, .4), 0.002)
    ca = tidy(D['cardigan']['V'], D['cardigan']['F'], 5, .5)
    ca = outside(ca, bodyT, 0.009); ca = outside(ca, bvh(sh, D['shirt']['F']), 0.007); ca = outside(ca, bvh(tr, D['trousers']['F']), 0.007); ca = press(tidy(ca, D['cardigan']['F'], 3, .4), 0.003)
    cl = dict(trousers=(tr, D['trousers']), shirt=(sh, D['shirt']), cardigan=(ca, D['cardigan']))
    THICK = dict(trousers=0.0012, shirt=0.0012, cardigan=0.0058); LIP = dict(trousers=0.02, shirt=0.02, cardigan=0.035)
    arm = {s: (P['upperarm_' + s] if False else rig.p('upperarm_' + s), rig.p('lowerarm_' + s), rig.p('hand_' + s)) for s in 'lr'}
    def panel(name, c):
        """Which pattern piece a face belongs to, from its middle in the rest pose."""
        side = 'l' if c[0] > 0 else 'r'; sg = 1 if c[0] > 0 else -1
        if name == 'trousers': return ('leg_' + side, 'f' if c[1] < 0.0 + 0.02 * (c[2] < 0.5) else 'b')
        a, e, h = arm[side]
        t = np.dot(c - a, B.unit(e - a))
        if t > (0.02 if name == 'shirt' else 0.035) and abs(c[0]) > 0.15: return ('sleeve_' + side, '')
        return ('body', 'f' if c[1] < 0.018 else 'b') if name == 'shirt' else (('body_' + side) if c[1] < 0.018 else 'body', 'f' if c[1] < 0.018 else 'b')
    def unwrap(name, rest, F):
        """Flat pieces in metres, grain upright. Returns per-corner UV (metres) and the island of every face."""
        pn = [panel(name, rest[list(q)].mean(0)) for q in F]
        # a face in a sea of another panel joins it
        adj = {}
        for i, q in enumerate(F):
            for a, b in zip(q, q[1:] + q[:1]): adj.setdefault((min(a, b), max(a, b)), []).append(i)
        nb = [[] for _ in F]
        for e, fs in adj.items():
            if len(fs) == 2: nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
        for _ in range(4):
            new = list(pn)
            for i in range(len(F)):
                c = {}
                for j in nb[i]: c[pn[j]] = c.get(pn[j], 0) + 1
                if c:
                    best = max(c, key=c.get)
                    if c[best] >= 3 or (c.get(pn[i], 0) <= 1 and c[best] >= 2): new[i] = best
            pn = new
        ob = C.mesh_object('u', rest, F); me = ob.data
        seam = set()
        for e, fs in adj.items():
            if len(fs) == 2 and pn[fs[0]] != pn[fs[1]]: seam.add(e)
            if len(fs) == 2 and pn[fs[0]][0].startswith('sleeve'):
                s = pn[fs[0]][0][-1]; a, el, h = arm[s]
                c0, c1 = (rest[list(F[x])].mean(0) for x in fs)
                def side_of(c):
                    t = np.dot(c - el, B.unit(h - el)); o, x = (el, B.unit(h - el)) if t > 0 else (a, B.unit(el - a))
                    r = c - o; r = r - x * np.dot(r, x); bk = np.cross(x, [0, 0, 1.0]); bk = B.unit(bk); up = np.cross(bk, x) * (1 if np.cross(bk, x)[2] > 0 else -1)
                    return np.dot(r, bk), np.dot(r, up)
                (b0, u0), (b1, u1) = side_of(c0), side_of(c1)
                if b0 * b1 <= 0 and u0 < 0 and u1 < 0: seam.add(e)
        for e in me.edges:
            e.use_seam = (min(e.vertices), max(e.vertices)) in seam
        me.uv_layers.new(name='UV')
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False, correct_aspect=False, margin=0.001)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        # islands: faces joined over edges that are no seam
        isl = [-1] * len(F); n = 0
        for i in range(len(F)):
            if isl[i] >= 0: continue
            st = [i]; isl[i] = n
            while st:
                x = st.pop(); q = F[x]
                for a, b in zip(q, q[1:] + q[:1]):
                    e = (min(a, b), max(a, b))
                    if e in seam: continue
                    for y in adj[e]:
                        if isl[y] < 0: isl[y] = n; st.append(y)
            n += 1
        isl = np.array(isl); start = np.cumsum([0] + [len(q) for q in F])
        for i in range(n):
            fs = np.nonzero(isl == i)[0]; li = np.concatenate([np.arange(start[x], start[x + 1]) for x in fs]); vi = np.concatenate([list(F[x]) for x in fs])
            T3 = np.concatenate([[(start[x], start[x] + k, start[x] + k + 1) for k in range(1, len(F[x]) - 1)] for x in fs]); Tv = np.concatenate([[(F[x][0], F[x][k], F[x][k + 1]) for k in range(1, len(F[x]) - 1)] for x in fs])
            a3 = np.linalg.norm(np.cross(rest[Tv[:, 1]] - rest[Tv[:, 0]], rest[Tv[:, 2]] - rest[Tv[:, 0]]), axis=1).sum()
            u = uv[T3]; e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
            x = uv[li] * np.sqrt(a3 / max(a2, 1e-12)); x = x - x.mean(0)
            p3 = rest[vi]; nm = pn[fs[0]][0]
            if nm.startswith('sleeve'):
                a, el, h = arm[nm[-1]]; h3 = -(p3 @ B.unit(h - a))
            else: h3 = p3[:, 2]
            g = np.linalg.lstsq(np.c_[x, np.ones(len(x))], h3, rcond=None)[0][:2]; ang = np.arctan2(g[0], g[1]); c, s = np.cos(ang), np.sin(ang)
            x = x @ np.array([[c, s], [-s, c]])
            uv[li] = x
        bpy.data.objects.remove(ob)
        return uv, isl, n, [pn[np.nonzero(isl == i)[0][0]] for i in range(n)]
    def edge_distance(rest, F):
        """Metres along the cloth from every vertex to the garment's open edge (Dijkstra over the net)."""
        import heapq
        cnt = {}; nb = {}
        for q in F:
            for a, b in zip(q, q[1:] + q[:1]):
                e = (min(a, b), max(a, b)); cnt[e] = cnt.get(e, 0) + 1
        for (a, b) in cnt: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
        bd = [e for e, c in cnt.items() if c == 1]; dist = np.full(len(rest), 9.0); h = []
        for e in bd:
            for a in e: dist[a] = 0; heapq.heappush(h, (0.0, a))
        while h:
            dd, a = heapq.heappop(h)
            if dd > dist[a]: continue
            for b in nb[a]:
                n = dd + np.linalg.norm(rest[a] - rest[b])
                if n < dist[b] and n < 0.12: dist[b] = n; heapq.heappush(h, (n, b))
        return dist, bd
    kd = KDTree(len(VP))
    for i, p in enumerate(VP): kd.insert(p, i)
    kd.balance()
    # weights of the cloth: from the skin's nearest points in the REST pose (the arm over the face must not catch the shirt)
    kr = KDTree(len(VR))
    for i, p in enumerate(VR): kr.insert(p, i)
    kr.balance()
    parts = {}
    for n, (v, dd) in cl.items():
        F = [tuple(map(int, q)) for q in dd['F']]; rest = dd['rest']
        uv, isl, ni, pn = unwrap(n, rest, F)
        ed, bd = edge_distance(rest, F)
        w = np.zeros((len(v), len(SMALL)))
        for i, p in enumerate(rest):
            for co, j, dist in kr.find_n(p, 4): w[i] += sw[j] / (dist + 0.004)
        A, _ = C.neighbours(len(v), F)
        for _ in range(6): w = 0.5 * w + 0.5 * A(w)
        w /= w.sum(1, keepdims=True)
        parts[n] = dict(V=v, F=F, UVm=uv, isl=isl, nisl=ni, pn=pn, rest=rest, edge=ed, bd=bd, W=w, N=nrm(v, F))
        print('[TD ana] parts:', n, len(v), 'points,', len(F), 'faces,', ni, 'pattern pieces', flush=True)
    parts['skin'] = dict(V=VP, F=Q, UV=UV, FT=QT, rest=VR, W=sw, N=B.normals(VP, fan(Q)), nh=nh)
    pickle.dump(dict(parts=parts, SMALL=SMALL, R=R1, Q=Q1, thick=THICK, lip=LIP), open(os.path.join(B.WORK, 'parts_%s.pkl' % which), 'wb'))
    return {n: (len(p['V']), sum(len(q) - 2 for q in p['F'])) for n, p in parts.items()}
