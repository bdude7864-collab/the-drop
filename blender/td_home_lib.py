# THE DROP - modelling helpers for the homes kit (td_home_kit.py) and the flats' shells (td_home_rooms.py). Blender 5.3.
# Everything is in metres. A piece's origin is the middle of its back edge on the floor; its front faces -Y.
# Conventions the engine's materials rely on:
#   UV0           metres, wood grain and drops along V
#   colour "Col"  R how open the spot is to the air (1 open, 0 deep in a crease), G 1 on an edge that rubs, B a random
#                 number per part
import hashlib
import json
import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

TAU = 2.0 * math.pi


def rotx(d):
    return Matrix.Rotation(math.radians(d), 4, "X")


def roty(d):
    return Matrix.Rotation(math.radians(d), 4, "Y")


def rotz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def uniq(it):
    """Each thing once, in the order met: a set's order changes from run to run and with it the mesh."""
    return list(dict.fromkeys(it))


def faces_of(verts):
    return uniq(f for v in verts for f in v.link_faces)


class P:
    """A piece being built: parts go in with a material slot each; done() turns it into an object."""

    def __init__(self, name, seed=0, mass=10.0, friction=0.5):
        self.name, self.bm, self.slots, self.cols = name, bmesh.new(), [], []
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.col = self.bm.loops.layers.float_color.new("Col")
        self.rng = random.Random(sum(ord(c) * (i + 7) for i, c in enumerate(name)) + seed)
        self.mass, self.friction = mass, friction
        self.M = Matrix.Identity(4)          # set to place what follows

    # -------------------------------------------------------------- bookkeeping
    def slot(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def _finish(self, faces, m, grain=None, edge_faces=(), mat=None, uvs=True, smooth=True):
        """Material, UVs in metres and vertex colour for new faces; grain is the axis V runs along (0, 1, 2)."""
        faces = [f for f in faces if f.is_valid]
        si = self.slot(m)
        r = self.rng.random()
        off = (self.rng.random() * 3.0, self.rng.random() * 3.0)
        edge = set(edge_faces)
        for f in faces:
            f.material_index = si
            f.smooth = smooth
            n = f.normal if f.normal.length > 0 else Vector((0, 0, 1))
            ax = max(range(3), key=lambda k: abs(n[k]))
            rest = [k for k in range(3) if k != ax]
            v = grain if grain in rest else (2 if 2 in rest else rest[1])
            u = rest[0] if rest[1] == v else rest[1]
            sg = -1.0 if (ax == 1 and n.y > 0) or (ax == 0 and n.x < 0) else 1.0      # reads the right way round from outside
            for l in f.loops:
                if uvs:
                    c = l.vert.co
                    l[self.uv].uv = (sg * c[u] + off[0], c[v] + off[1])
                l[self.col] = (1.0, 1.0 if f in edge else 0.0, r, 1.0)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(self.bm, matrix=X, verts=uniq(v for f in faces for v in f.verts))
        return faces

    # -------------------------------------------------------------- hard parts
    def box(self, c, s, m, bev=0.004, seg=1, mat=None, grain=None, taper=1.0, edge=True):
        """A box with rounded edges. taper: the top's size against the bottom's."""
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r["verts"]
        for v in vs:
            k = taper if v.co.z > 0 else 1.0
            v.co = Vector((v.co.x * s[0] * k + c[0], v.co.y * s[1] * k + c[1], v.co.z * s[2] + c[2]))
        faces = faces_of(vs)
        bev = min(bev, 0.45 * min(s))
        ef = []
        if bev > 0.0004:
            es = uniq(e for v in vs for e in v.link_edges)
            b = bmesh.ops.bevel(self.bm, geom=es, offset=bev, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
            big = set(b["faces"])
            allf = uniq(faces_of(b["verts"]) + [f for f in faces if f.is_valid])
            ef = [f for f in allf if f in big]
            faces = allf
        for f in faces:
            f.normal_update()
        if grain is None:
            grain = max(range(3), key=lambda k: s[k])
        return self._finish(faces, m, grain, ef if edge else (), mat)

    def cyl(self, a, b, r, m, n=14, r2=None, caps=True, mat=None, rim=0.0):
        """A round bar from a to b; rim rounds its ends off."""
        a, b = Vector(a), Vector(b)
        d = b - a
        X = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        q = bmesh.ops.create_cone(self.bm, cap_ends=caps, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
        vs = q["verts"]
        faces = faces_of(vs)
        ef = []
        if rim > 0 and caps:
            es = [e for e in uniq(e for v in vs for e in v.link_edges) if len(e.link_faces) == 2 and any(len(f.verts) > 4 for f in e.link_faces)]
            bb = bmesh.ops.bevel(self.bm, geom=es, offset=rim, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
            faces = uniq(faces_of(bb["verts"]) + [f for f in faces if f.is_valid])
            ef = bb["faces"]
        for f in faces:
            f.normal_update()
        return self._finish(faces, m, 2, ef, X if mat is None else mat @ X)

    def tube(self, pts, r, m, n=8, closed=False, mat=None, taper=None, uvlen=True):
        """A round tube along a path (bent pipes, frames, cables)."""
        pts = [Vector(p) for p in pts]
        N = len(pts)
        rings, L = [], 0.0
        up = None
        for i, p in enumerate(pts):
            if closed:
                d = (pts[(i + 1) % N] - pts[i - 1]).normalized()
            else:
                d = (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized()
            if up is None:
                up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
            s = d.cross(up)
            s = s.normalized() if s.length > 1e-6 else Vector((1, 0, 0))
            up = s.cross(d).normalized()
            rr = r * (taper(i / max(1, N - 1)) if taper else 1.0)
            rings.append([self.bm.verts.new(p + (s * math.cos(TAU * k / n) + up * math.sin(TAU * k / n)) * rr) for k in range(n)])
        faces, seq = [], list(range(N if closed else N - 1))
        si, rv = self.slot(m), self.rng.random()
        for i in seq:
            j = (i + 1) % N
            l1 = L + (pts[j] - pts[i]).length
            for k in range(n):
                q = (k + 1) % n
                f = self.bm.faces.new((rings[i][k], rings[i][q], rings[j][q], rings[j][k]))
                f.normal_update()
                for lp, (u, v) in zip(f.loops, ((k, L), (k + 1, L), (k + 1, l1), (k, l1))):
                    lp[self.uv].uv = (u * TAU * r / n, v)
                    lp[self.col] = (1, 0, rv, 1)
                f.material_index, f.smooth = si, True
                faces.append(f)
            L = l1
        if not closed:
            for ring, flip in ((rings[0], True), (rings[-1], False)):
                f = self.bm.faces.new(ring[::-1] if flip else ring)
                f.normal_update()
                f.material_index, f.smooth = si, False
                for lp in f.loops:
                    lp[self.uv].uv = (lp.vert.co.x, lp.vert.co.y)
                    lp[self.col] = (1, 0, rv, 1)
                faces.append(f)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(self.bm, matrix=X, verts=[v for ring in rings for v in ring])
        # the winding depends on the frame: make sure it faces outwards
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def lathe(self, prof, m, n=24, mat=None, sweep=TAU, squash=(1.0, 1.0)):
        """A profile [(r, z), ...] turned about Z. Points with r = 0 close the ends."""
        full = abs(sweep - TAU) < 1e-6
        cols = n if full else n + 1
        rings = []
        for r, z in prof:
            if r < 1e-6:
                rings.append([self.bm.verts.new((0, 0, z))] * cols)
            else:
                rings.append([self.bm.verts.new((r * math.cos(sweep * k / n) * squash[0], r * math.sin(sweep * k / n) * squash[1], z)) for k in range(cols)])
        faces, L = [], 0.0
        si, rv = self.slot(m), self.rng.random()
        for i in range(len(prof) - 1):
            l1 = L + math.hypot(prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1])
            for k in range(n):
                q = (k + 1) % cols
                vs = [rings[i][k], rings[i][q], rings[i + 1][q], rings[i + 1][k]]
                uv = [(k, L), (k + 1, L), (k + 1, l1), (k, l1)]
                keep, seen = [], set()
                for v, t in zip(vs, uv):
                    if v not in seen:
                        seen.add(v)
                        keep.append((v, t))
                if len(keep) < 3:
                    continue
                f = self.bm.faces.new([v for v, _ in keep])
                f.material_index, f.smooth = si, True
                rr = max(prof[i][0], prof[i + 1][0], 0.02)
                for lp, (_, t) in zip(f.loops, keep):
                    lp[self.uv].uv = (t[0] * sweep * rr / n, t[1])
                    lp[self.col] = (1, 0, rv, 1)
                faces.append(f)
            L = l1
        vs = uniq(v for ring in rings for v in ring)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(self.bm, matrix=X, verts=list(vs))
        for f in faces:
            f.normal_update()
        return faces

    # -------------------------------------------------------------- soft parts
    def soft(self, c, s, m, r=0.05, n=None, puff=0.0, sag=0.0, wrinkle=0.004, mat=None, seed=None, grain=None):
        """An upholstered block: a finely divided box with rounded edges, its faces puffed out, a little uneven."""
        n = n or [max(4, min(26, int(round(v / 0.045)))) for v in s]
        seed = self.rng.random() * 50 if seed is None else seed
        r = min(r, 0.499 * min(s))
        bm, idx, faces = self.bm, {}, []
        hs = Vector(s) / 2
        core = Vector((hs.x - r, hs.y - r, hs.z - r))

        def vert(i, j, k):
            key = (i, j, k)
            if key in idx:
                return idx[key]
            u = Vector((2.0 * i / n[0] - 1, 2.0 * j / n[1] - 1, 2.0 * k / n[2] - 1))
            # keep a row close to each edge so the rounding gets its share of points
            p = Vector([math.copysign(abs(u[a]) ** 0.82, u[a]) * hs[a] for a in range(3)])
            q = Vector([max(-core[a], min(core[a], p[a])) for a in range(3)])
            d = p - q
            if d.length > 1e-9:
                p = q + d.normalized() * r
            e = Vector([1.0 - u[a] ** 2 for a in range(3)])
            for a in range(3):                                  # crown
                o = [b for b in range(3) if b != a]
                if abs(u[a]) > 0.999:
                    p[a] += math.copysign(puff * e[o[0]] ** 0.7 * e[o[1]] ** 0.7, u[a])
            p.z -= sag * e.x ** 0.8 * e.y ** 0.8 * (0.5 + 0.5 * u.z)
            w = noise.noise(p * 7.0 + Vector((seed, 0, 0))) + 0.5 * noise.noise(p * 19.0 + Vector((0, seed, 0)))
            dn = d.normalized() if d.length > 1e-9 else Vector((0, 0, 1))
            p += dn * w * wrinkle
            idx[key] = bm.verts.new(p + Vector(c))
            return idx[key]
        for a in range(3):
            o = [b for b in range(3) if b != a]
            for side in (0, n[a]):
                for i in range(n[o[0]]):
                    for j in range(n[o[1]]):
                        q = []
                        for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                            k = [0, 0, 0]
                            k[a], k[o[0]], k[o[1]] = side, i + di, j + dj
                            q.append(vert(*k))
                        flip = (side == 0) != (a == 1)
                        f = bm.faces.new(q[::-1] if flip else q)
                        f.normal_update()
                        faces.append(f)
        return self._finish(faces, m, grain, (), mat)

    def pillow(self, c, s, m, mat=None, wrinkle=0.012, dent=0.0, n=16):
        """A stuffed bag: thin at the seams, full in the middle."""
        bm, faces = self.bm, []
        sd = self.rng.random() * 90
        grid = {}
        for side in (1, -1):
            for i in range(n + 1):
                for j in range(n + 1):
                    u, v = 2.0 * i / n - 1, 2.0 * j / n - 1
                    rim = max(abs(u), abs(v)) > 0.999
                    if rim and side == -1:
                        grid[(side, i, j)] = grid[(1, i, j)]
                        continue
                    h = ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.42
                    x = u * s[0] / 2 * (1 - 0.07 * (1 - v * v))
                    y = v * s[1] / 2 * (1 - 0.07 * (1 - u * u))
                    w = noise.noise(Vector((x * 9 + sd, y * 9, side * 3.0))) * wrinkle * (0.4 + h)
                    z = side * h * s[2] / 2 + w - (dent * math.exp(-((u * 1.4) ** 2 + (v * 1.6) ** 2) * 1.6) if side > 0 else 0)
                    grid[(side, i, j)] = bm.verts.new((x + c[0], y + c[1], z + c[2]))
            for i in range(n):
                for j in range(n):
                    q = [grid[(side, i, j)], grid[(side, i + 1, j)], grid[(side, i + 1, j + 1)], grid[(side, i, j + 1)]]
                    f = bm.faces.new(q if side > 0 else q[::-1])
                    f.normal_update()
                    faces.append(f)
        return self._finish(faces, m, 1, (), mat)

    def sheet(self, fn, nu, nv, m, thick=0.003, su=1.0, sv=1.0, mat=None, back=None, both=True, uv0=(0.0, 0.0)):
        """Cloth or paper from a function (u, v) -> point, with a real thickness. su, sv: its size for the UVs."""
        bm = self.bm
        pts = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        nrm = [[None] * (nv + 1) for _ in range(nu + 1)]
        for i in range(nu + 1):
            for j in range(nv + 1):
                a = pts[min(i + 1, nu)][j] - pts[max(i - 1, 0)][j]
                b = pts[i][min(j + 1, nv)] - pts[i][max(j - 1, 0)]
                q = a.cross(b)
                nrm[i][j] = q.normalized() if q.length > 1e-12 else Vector((0, 0, 1))
        top = [[bm.verts.new(pts[i][j] + nrm[i][j] * thick * 0.5) for j in range(nv + 1)] for i in range(nu + 1)]
        bot = [[bm.verts.new(pts[i][j] - nrm[i][j] * thick * 0.5) for j in range(nv + 1)] for i in range(nu + 1)]
        faces, bf = [], []
        si, sb, rv = self.slot(m), self.slot(back or m), self.rng.random()

        def add(vs, uv, s, lst):
            f = bm.faces.new(vs)
            f.normal_update()
            f.material_index, f.smooth = s, True
            for lp, t in zip(f.loops, uv):
                lp[self.uv].uv = (t[0] * su + uv0[0], t[1] * sv + uv0[1])
                lp[self.col] = (1, 0, rv, 1)
            lst.append(f)
        for i in range(nu):
            for j in range(nv):
                uv = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                add([top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]], uv, si, faces)
                add([bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]], uv[::-1], sb, bf)
        for i in range(nu):
            for j, fl in ((0, False), (nv, True)):
                q = [top[i][j], bot[i][j], bot[i + 1][j], top[i + 1][j]]
                add(q[::-1] if fl else q, [(i / nu, j / nv)] * 4, si, faces)
        for j in range(nv):
            for i, fl in ((0, True), (nu, False)):
                q = [top[i][j], bot[i][j], bot[i][j + 1], top[i][j + 1]]
                add(q[::-1] if fl else q, [(i / nu, j / nv)] * 4, si, faces)
        X = self.M if mat is None else self.M @ mat
        if X != Matrix.Identity(4):
            bmesh.ops.transform(bm, matrix=X, verts=[v for r in top + bot for v in r])
        return faces

    def card(self, c, w, h, m, cell=None, mat=None, thick=0.002, n=1, curl=0.0):
        """A flat picture standing in the XZ plane, facing -Y; cell: which of the 4 x 4 pictures it shows."""
        def fn(u, v):
            y = -curl * (max(0.0, abs(u - 0.5) * 2 - 0.55) ** 2 + max(0.0, (1 - v) - 0.6) ** 2) * 3.0
            return ((u - 0.5) * w + c[0], y + c[1], (v - 0.5) * h + c[2])
        if cell is None:
            return self.sheet(fn, n, n, m, thick, w, h, mat)
        cu, cv = (cell % 4) / 4.0, 1.0 - (cell // 4 + 1) / 4.0
        k = 0.004
        return self.sheet(fn, n, n, m, thick, 0.25 - 2 * k, 0.25 - 2 * k, mat, uv0=(cu + k, cv + k))

    def cube_col(self, c, s):
        """A collision box, and what the physics uses."""
        self.cols.append((tuple(c), tuple(s)))

    # -------------------------------------------------------------- finishing
    def done(self, ao=20, ao_dist=0.35, ground=True):
        bm = self.bm
        for f in bm.faces:
            f.normal_update()
        bm.normal_update()
        self.shade(ao, ao_dist, ground)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.set_sharp_from_angle(angle=math.radians(50))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.modifiers.new("WN", 'WEIGHTED_NORMAL').keep_sharp = True
        if not self.cols:
            lo = Vector([min(v.co[a] for v in me.vertices) for a in range(3)])
            hi = Vector([max(v.co[a] for v in me.vertices) for a in range(3)])
            self.cols.append((tuple((lo + hi) / 2), tuple(hi - lo)))
        ob["cols"] = [v for c, s in self.cols for v in (*c, *s)]
        ob["mass"], ob["friction"] = self.mass, self.friction
        return ob

    def shade(self, rays, dist, ground):
        """How open each vertex is to the air around it: cosine-weighted rays against the piece itself and the floor."""
        if rays <= 0:
            return
        bm = self.bm
        tree = BVHTree.FromBMesh(bm)
        rng = random.Random(5)
        dirs = []
        for i in range(rays):
            u, a = (i + 0.5) / rays, i * 2.399963
            r = math.sqrt(u)
            dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u))))
        zmin = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            n = v.normal
            if n.length < 0.5:
                continue
            q = Vector((0, 0, 1)).rotation_difference(n)
            o = v.co + n * 0.0035
            s = 0.0
            for d in dirs:
                w = q @ d
                hit = tree.ray_cast(o, w, dist)[3]
                if ground and w.z < -1e-4:
                    g = (o.z - zmin) / -w.z
                    if g < dist and (hit is None or g < hit):
                        hit = g
                s += 1.0 if hit is None else (max(0.0, hit) / dist) ** 0.6 * 0.85
            a = s / rays
            for l in v.link_loops:
                c = l[self.col]
                l[self.col] = (a, c[1], c[2], 1.0)


# ------------------------------------------------------------------ export
def fingerprint(ob, flat):
    """What a mesh is made of, as one hash: an export that would come out the same is skipped, so its asset is too.
    Every face corner as a row of numbers, sorted, because Blender's bevel hands its faces back in any order."""
    me = ob.data
    n = len(me.loops)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    vi, tot, mi = np.zeros(n, np.int32), np.zeros(len(me.polygons), np.int32), np.zeros(len(me.polygons), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    me.polygons.foreach_get("loop_total", tot)
    me.polygons.foreach_get("material_index", mi)
    rows = [co.reshape(-1, 3)[vi] * 5000.0, np.repeat(np.stack([tot, mi], 1), tot, 0)]
    for u in me.uv_layers:
        a = np.zeros(n * 2, np.float32)
        u.uv.foreach_get("vector", a)
        rows.append(a.reshape(-1, 2) * 2000.0)
    for c in me.color_attributes:
        a = np.zeros(len(c.data) * 4, np.float32)
        c.data.foreach_get("color", a)
        if len(c.data) == n:
            rows.append(a.reshape(-1, 4) * 250.0)
    r = np.round(np.concatenate(rows, 1)).astype(np.int64)
    r = r[np.lexsort(r.T)]
    h = hashlib.sha1(("|".join(m.name for m in me.materials) + repr([round(v, 4) for v in flat])).encode())
    h.update(r.tobytes())
    return h.hexdigest()


def export(ob, path, cols=None):
    """One mesh and its collision boxes (UCX_) to FBX; returns False if the file already holds just that."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    book = os.path.join(os.path.dirname(path), "hashes.json")
    known = {}
    if os.path.exists(book):
        with open(book) as f:
            known = json.load(f)
    mark = fingerprint(ob, list(ob.get("cols", [])) if cols is None else cols)
    if known.get(ob.name) == mark and os.path.exists(path):
        return False
    made = []
    flat = list(ob.get("cols", [])) if cols is None else cols
    for i in range(0, len(flat), 6):
        x, y, z, sx, sy, sz = flat[i:i + 6]
        cb = bmesh.new()
        bmesh.ops.create_cube(cb, size=1.0)
        for v in cb.verts:
            v.co = Vector((v.co.x * max(sx, 0.01) + x, v.co.y * max(sy, 0.01) + y, v.co.z * max(sz, 0.01) + z))
        cm = bpy.data.meshes.new("UCX_%s_%02d" % (ob.name, i // 6))
        cb.to_mesh(cm)
        cb.free()
        co = bpy.data.objects.new(cm.name, cm)
        bpy.context.scene.collection.objects.link(co)
        made.append(co)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in [ob] + made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type='LINEAR')
    for o in made:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    known[ob.name] = mark
    with open(book, "w") as f:
        json.dump(known, f, indent=0, sort_keys=True)
    return True


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def cloth(me, colliders, frames, gravity, pin=None, stiff=8.0, bend=0.4, mass=0.25, self_col=False, quality=6, dist=0.006, pressure=0.0):
    """Runs a cloth simulation on mesh me against collider objects and returns the settled points (numpy, n x 3)."""
    sc = bpy.context.scene
    ob = bpy.data.objects.new("cloth", me)
    sc.collection.objects.link(ob)
    if pin is not None:
        g = ob.vertex_groups.new(name="pin")
        for i, w in pin.items():
            g.add([i], w, 'REPLACE')
    mod = ob.modifiers.new("Cloth", 'CLOTH')
    s = mod.settings
    s.quality = quality
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = s.shear_stiffness = stiff
    s.bending_stiffness = bend
    s.air_damping = 1.0
    if pin is not None:
        s.vertex_group_mass = "pin"
    mod.collision_settings.collision_quality = 3
    mod.collision_settings.distance_min = dist
    mod.collision_settings.use_self_collision = self_col
    mod.collision_settings.self_distance_min = dist
    for c in colliders:
        if not any(m.type == 'COLLISION' for m in c.modifiers):
            c.modifiers.new("Col", 'COLLISION')
        c.collision.thickness_outer = dist
        c.collision.cloth_friction = 12.0
    sc.gravity = gravity
    sc.frame_start, sc.frame_end = 1, frames
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg).to_mesh()
    co = np.empty(len(ev.vertices) * 3, np.float32)
    ev.vertices.foreach_get("co", co)
    bpy.data.objects.remove(ob)
    sc.gravity = (0, 0, -9.81)
    sc.frame_set(1)
    return co.reshape(-1, 3)
