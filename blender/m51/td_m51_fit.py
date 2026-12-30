"""THE DROP - somebody else's clothes on another MetaHuman (first used for Callum on the rope, mission 5.1).

The built bodies all have the same points in the same order, so for every point of the skin it is known where it lies on the other one. What is worn takes that way from the skin
under it: the bones' part of it wholly, the part that is girth only as far as wanted, or a wide suit would become a second skin. Steel does not bend: each piece of it is laid down
again as it is. Runs in Blender's Python with tools/pylib."""
import os
import sys

import bpy
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")
sys.path.insert(0, ROOT + "/tools/pylib")
from scipy.sparse import coo_matrix, diags  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ROOT + "/" + path, use_anim=False, automatic_bone_orientation=False, ignore_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X")
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def mesh_of(objects):
    return max((o for o in objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))


def rig_of(objects):
    return next((o for o in objects if o.type == "ARMATURE"), None)


def frame(o, co):
    """From the mesh's own numbers to metres, z up. The kits come back from their files lying on their backs beside their upright bones; the bodies do not."""
    M = np.array(o.matrix_world)
    rig = o.parent if o.parent is not None and o.parent.type == "ARMATURE" else None
    if rig is None:
        return M
    A = np.array(rig.matrix_world)
    best = None
    for m in (M, np.diag([0.01, 0.01, 0.01, 1.0])):
        far, n = 0.0, 0
        for b in ("hand_l", "hand_r", "foot_l", "foot_r", "spine_03", "spine_05"):
            g = o.vertex_groups.get(b)
            if g is None or b not in rig.data.bones:
                continue
            i = [v.index for v in o.data.vertices if any(x.group == g.index and x.weight > 0.7 for x in v.groups)][:400]
            if i:
                q = (co[i] @ m[:3, :3].T + m[:3, 3]).mean(0)
                far, n = far + np.linalg.norm(q - (A @ np.r_[np.array(rig.data.bones[b].head_local), 1.0])[:3]), n + 1
        if n and (best is None or far / n < best[0]):
            best = (far / n, m)
    return best[1] if best else M


class Worn:
    """A mesh as arrays: points in metres of the world, triangles with their pictures' corners and normals, slots, and up to eight bones a point."""

    def __init__(self, o=None):
        if o is None:
            return
        me = o.data
        me.calc_loop_triangles()
        n, m = len(me.vertices), len(me.loop_triangles)
        co = np.zeros(n * 3)
        me.vertices.foreach_get("co", co)
        M = frame(o, co.reshape(-1, 3))
        self.V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        t, l, s = np.zeros(m * 3, int), np.zeros(m * 3, int), np.zeros(m, int)
        me.loop_triangles.foreach_get("vertices", t)
        me.loop_triangles.foreach_get("loops", l)
        me.loop_triangles.foreach_get("material_index", s)
        self.T, self.S = t.reshape(-1, 3), s
        uv = np.zeros(len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        self.UV = uv.reshape(-1, 2)[l].reshape(-1, 3, 2)
        nn = np.zeros(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", nn)
        r = M[:3, :3] / np.linalg.norm(M[:3, 0])
        self.N = (nn.reshape(-1, 3) @ r.T)[l].reshape(-1, 3, 3)
        self.slots = [x.name.split(".")[0] if x else "none" for x in me.materials]
        self.names = [g.name for g in o.vertex_groups]
        self.B, self.W = np.zeros((n, 8), int), np.zeros((n, 8))
        for i, v in enumerate(me.vertices):
            g = sorted(((x.weight, x.group) for x in v.groups), reverse=True)[:8]
            for k, (w, b) in enumerate(g):
                self.B[i, k], self.W[i, k] = b, w
        self.W /= np.maximum(self.W.sum(1, keepdims=True), 1e-9)

    def only(self, slots):
        """What of it has one of these slots."""
        keep = np.isin(self.S, [self.slots.index(s) for s in slots])
        used = np.unique(self.T[keep])
        at = -np.ones(len(self.V), int)
        at[used] = np.arange(len(used))
        out = Worn()
        out.V, out.B, out.W = self.V[used].copy(), self.B[used].copy(), self.W[used].copy()
        out.T, out.UV, out.N = at[self.T[keep]], self.UV[keep].copy(), self.N[keep].copy()
        out.S, out.slots, out.names = self.S[keep].copy(), list(self.slots), list(self.names)
        return out

    def main(self):
        return np.array(self.names, dtype=object)[self.B[np.arange(len(self.V)), self.W.argmax(1)]] if len(self.V) else np.array([], dtype=object)


def region(bones):
    """0 trunk, 1 and 2 the arms, 3 and 4 the legs."""
    out = np.zeros(len(bones), int)
    for i, b in enumerate(bones):
        left = b.endswith("_l")
        if b.startswith(("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb", "wrist")) and not b.startswith("clav"):
            out[i] = 1 if left else 2
        elif b.startswith(("thigh", "calf", "foot", "ball", "ankle", "bigtoe", "littletoe", "ringtoe", "middletoe", "indextoe")):
            out[i] = 3 if left else 4
    return out


def rests(rig):
    M = np.array(rig.matrix_world)
    out = {}
    for b in rig.data.bones:
        m = M @ np.array(b.matrix_local)
        m[:3, :3] /= np.linalg.norm(m[:3, 0])
        out[b.name] = m
    return out


def soft(V, T, D, times=14):
    """The same way for points that lie on each other, and no jumps from one to the next."""
    key = np.unique(np.round(V * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    n = key.max() + 1
    c = np.bincount(key, minlength=n)
    q = np.stack([np.bincount(key, D[:, k], n) / c for k in range(3)], 1)
    e = np.vstack([key[T[:, [0, 1]]], key[T[:, [1, 2]]], key[T[:, [2, 0]]]])
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    A = diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1.0)) @ A
    for _ in range(times):
        q = 0.5 * q + 0.5 * (A @ q)
    return q[key]


def carry(worn, body_from, body_to, rest_from, rest_to, girth=1.0, near=28, loose=1.0):
    """Where every point of worn goes. body_from: a Worn of the skin it was made for, body_to: points of the other skin in the same order.
    loose: how much of its distance from the skin it keeps."""
    rb, rw = region(body_from.main()), region(worn.main())
    D = body_to - body_from.V
    way, off = np.zeros_like(worn.V), np.zeros_like(worn.V)
    for r in range(5):
        c = np.flatnonzero(rw == r)
        if not len(c):
            continue
        own = np.flatnonzero((rb == r) | ((rb == 0) if r else np.isin(rb, (1, 2, 3, 4)) & (body_from.V[:, 2] > 0.80) & (np.abs(body_from.V[:, 0]) < 0.24)))
        d, i = cKDTree(body_from.V[own]).query(worn.V[c], near)
        w = 1.0 / (d ** 2 + 0.006 ** 2)
        way[c] = (w[..., None] * D[own][i]).sum(1) / w.sum(1, keepdims=True)
        off[c] = worn.V[c] - (w[..., None] * body_from.V[own][i]).sum(1) / w.sum(1, keepdims=True)
    # the bones' part
    bones = np.zeros_like(worn.V)
    H = np.c_[worn.V, np.ones(len(worn.V))]
    for k in range(worn.B.shape[1]):
        for b in np.unique(worn.B[:, k]):
            f = np.flatnonzero((worn.B[:, k] == b) & (worn.W[:, k] > 0))
            if len(f):
                m = rest_to[worn.names[b]] @ np.linalg.inv(rest_from[worn.names[b]])
                bones[f] += worn.W[f, k, None] * (H[f] @ m.T)[:, :3]
    bones -= worn.V
    g = girth(worn.V, rw) if callable(girth) else np.full(len(worn.V), girth)
    k = loose(worn.V, rw) if callable(loose) else np.full(len(worn.V), loose)
    return soft(worn.V, worn.T, bones + g[:, None] * (way - bones) + (k - 1.0)[:, None] * off)


def pieces(worn, slot):
    """The points of each connected piece of a slot."""
    f = np.flatnonzero(worn.S == worn.slots.index(slot))
    used = np.unique(worn.T[f])
    at = -np.ones(len(worn.V), int)
    at[used] = np.arange(len(used))
    key = np.unique(np.round(worn.V[used] * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    e, n = key[at[worn.T[f]]], key.max() + 1
    k = connected_components(coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n, n)), directed=False)[1][key]
    return [used[k == j] for j in range(k.max() + 1)]


def without(worn, points):
    """All of it but the triangles on these points."""
    gone = np.zeros(len(worn.V), bool)
    gone[points] = True
    keep = ~gone[worn.T].any(1)
    worn.T, worn.UV, worn.N, worn.S = worn.T[keep], worn.UV[keep], worn.N[keep], worn.S[keep]
    return worn


def rigid(P, Q):
    a, b = P.mean(0), Q.mean(0)
    u, _, vt = np.linalg.svd((P - a).T @ (Q - b))
    d = np.sign(np.linalg.det(vt.T @ u.T))
    R = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    return R, b - R @ a


def stiff(worn, way, slots, whole=()):
    """Pieces of these slots keep their shape. whole: slots that are one thing, however many pieces it is made of."""
    T, V = worn.T, worn.V
    N2 = np.zeros((len(T), 3))
    for s in list(slots) + list(whole):
        if s not in worn.slots:
            continue
        f = np.flatnonzero(worn.S == worn.slots.index(s))
        used = np.unique(T[f])
        if s in whole:
            lab = np.zeros(len(used), int)
        else:
            at = -np.ones(len(V), int)
            at[used] = np.arange(len(used))
            key = np.unique(np.round(V[used] * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
            e = key[at[T[f]]]
            n = key.max() + 1
            k = connected_components(coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n, n)), directed=False)[1][key]
            # what lies in or on each other belongs together: a buckle and its bar, a karabiner and its sleeve
            c = [np.flatnonzero(k == j) for j in range(k.max() + 1)]
            tree = cKDTree(V[used])
            pairs = tree.query_pairs(0.0016, output_type="ndarray")
            join = coo_matrix((np.ones(len(pairs)), (k[pairs[:, 0]], k[pairs[:, 1]])), (len(c), len(c))) if len(pairs) else coo_matrix((len(c), len(c)))
            lab = connected_components(join, directed=False)[1][k]
        for j in range(lab.max() + 1):
            i = used[lab == j]
            if len(i) < 4:
                continue
            R, t = rigid(V[i], V[i] + way[i])
            way[i] = V[i] @ R.T + t - V[i]
            w = (worn.W[i][:, :, None] * (worn.B[i][:, :, None] == np.arange(len(worn.names))[None, None])).sum(1).mean(0) if len(i) < 60000 else None
            if w is not None:                                            # and it hangs on the same bones everywhere
                o = np.argsort(-w)[:worn.B.shape[1]]
                worn.B[i], worn.W[i] = o, w[o] / w[o].sum()
    return way


def turned(worn, V2):
    """The normals after a point has gone somewhere else: each corner's normal goes with its triangle."""
    def frames(P):
        a, b, c = (P[worn.T[:, k]] for k in range(3))
        x = b - a
        x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
        z = np.cross(x, c - a)
        z /= np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
        return np.stack([x, np.cross(z, x), z], 2)
    A, B = frames(worn.V), frames(V2)
    N = np.einsum("nij,nkj,npk->npi", B, A, worn.N)
    # the same for every corner that shared a normal before: the mean round each point, by what they had
    key = np.unique(np.c_[np.repeat(np.round(worn.V[worn.T] * 2e4).astype(np.int64), 1, 0).reshape(-1, 3), np.round(worn.N.reshape(-1, 3) * 60).astype(np.int64)], axis=0, return_inverse=True)[1].ravel()
    M = np.stack([np.bincount(key, N.reshape(-1, 3)[:, k]) for k in range(3)], 1)
    M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12)
    return M[key].reshape(-1, 3, 3)


def joined(parts):
    """Several Worn as one; the slots keep the order in which they come."""
    out = Worn()
    out.slots, out.names = [], []
    for p in parts:
        used = [p.slots[s] for s in np.unique(p.S)]
        out.slots += [s for s in used if s not in out.slots]
        out.names += [n for n in p.names if n not in out.names]
    n, V, T, UV, N, S, B, W = 0, [], [], [], [], [], [], []
    for p in parts:
        V.append(p.V), UV.append(p.UV), N.append(p.N), W.append(p.W)
        T.append(p.T + n)
        S.append(np.array([out.slots.index(s) if s in out.slots else 0 for s in p.slots])[p.S])
        B.append(np.array([out.names.index(x) for x in p.names])[p.B])
        n += len(p.V)
    out.V, out.T, out.UV, out.N, out.S, out.B, out.W = (np.concatenate(x) for x in (V, T, UV, N, S, B, W))
    return out


def built(worn, rig, like, name):
    """An object on the rig, in the frame that the mesh `like` has, as the other kits are."""
    inv = np.linalg.inv(np.array(like.matrix_world))                        # like: the body as it comes from its file, upright on its bones
    me = bpy.data.meshes.new(name)
    me.from_pydata((worn.V @ inv[:3, :3].T + inv[:3, 3]).tolist(), [], worn.T.tolist())
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", worn.UV.reshape(-1).astype(np.float32))
    me.polygons.foreach_set("material_index", worn.S.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(worn.T), bool))
    for s in worn.slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    r = inv[:3, :3] / np.linalg.norm(inv[:3, 0])
    me.normals_split_custom_set((worn.N.reshape(-1, 3) @ r.T).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.matrix_parent_inverse, ob.matrix_basis = like.parent, like.matrix_parent_inverse.copy(), like.matrix_basis.copy()
    bpy.context.view_layer.update()
    o = np.argsort(-worn.W, 1)[:, :4]
    B, W = np.take_along_axis(worn.B, o, 1), np.take_along_axis(worn.W, o, 1)
    W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    for i, n in enumerate(worn.names):
        at = (B == i) & (W > 1e-3)
        rows = np.flatnonzero(at.any(1))
        if len(rows):
            g = ob.vertex_groups.new(name=n)
            for v, w in zip(rows.tolist(), (W * at).sum(1)[rows].tolist()):
                g.add([v], w, "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = rig
    return ob


def fewer(rig, names):
    """Only these bones and what they hang on."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for b in eb:
        b.use_connect = False
    for b in list(eb):
        if b.name in names:
            p = b.parent
            while p is not None and p.name not in names:
                p = p.parent
            b.parent = p
    for n in [b.name for b in eb if b.name not in names]:
        eb.remove(eb[n])
    bpy.ops.object.mode_set(mode="OBJECT")


def write(ob, rig, path):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="LIMBNODE", bake_anim=False,
                             use_armature_deform_only=False, mesh_smooth_type="OFF", apply_unit_scale=True)