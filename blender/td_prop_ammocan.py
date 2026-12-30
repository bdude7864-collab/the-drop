# THE DROP - the ammunition tin that caches are kept in (ATDLootContainer): the 200-round tin of pressed steel, 30.5 x 15.5 x 19 cm.
#   blender -b --factory-startup -P blender/td_prop_ammocan.py   ->  export/props/SM_TD_AmmoCan.fbx
# A body with rounded corners, a lid with a rolled edge that overlaps it, a wire handle folded flat between its two brackets, a spring latch on
# the +X end that hooks over the lid, a hinge tube on the other. Ribs, dents, chips and letters are in the textures (td_prop_ammocan_textures.py,
# whose uv() lays the faces on the sheet). Origin: the middle of the foot. One material slot, M_TD_AmmoCan; one UCX box. It replaces the plain tin of
# td_paper_props.py; td_ue_ammocan.py imports it over the same asset, so every cache in the game wears it.
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from td_prop_ammocan_textures import uv  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "export", "props")
L, W, H = 0.297, 0.150, 0.163                                    # the body
LL, LW, Z0, Z1 = 0.308, 0.158, 0.158, 0.188                      # the lid


def ring(hx, hy, r, z, n=5):
    out = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (r - hx, hy - r, 90), (r - hx, r - hy, 180), (hx - r, r - hy, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            out.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    return out


class Tin:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UV0")

    def face(self, pts, place, smooth=True):
        """place(p, n) gives (island, from the left 0..1, from below 0..1)."""
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.smooth = smooth
        f.normal_update()
        for l in f.loops:
            l[self.uv].uv = uv(*place(l.vert.co, f.normal))
        return f

    def loft(self, a, b, place):
        n = len(a)
        for i in range(n):
            self.face((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]), place)

    def cap(self, a, place, up=True):
        c = sum(a, Vector()) / len(a)
        for i in range(len(a)):
            p, q = a[i], a[(i + 1) % len(a)]
            self.face((p, q, c) if up else (q, p, c), place)

    def tube(self, pts, r, place, n=8, close=False):
        pts = [Vector(p) for p in pts]
        rings, ref = [], None
        for i, p in enumerate(pts):
            d = (pts[(i + 1) % len(pts) if close else min(i + 1, len(pts) - 1)] - pts[i - 1 if close or i else 0]).normalized()
            if ref is None:
                ref = d.orthogonal().normalized()
            ref = (ref - d * ref.dot(d)).normalized()
            b = d.cross(ref)
            rings.append([p + (ref * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)])
        for a, b in zip(rings, rings[1:] + (rings[:1] if close else [])):
            self.loft(a, b, place)
        if not close:
            self.cap(rings[0], place, up=False)
            self.cap(rings[-1], place)

    def strap(self, path, y0, y1, t, place):
        """A bent strip: path = (x, z) along it, from y0 to y1, t thick to the left of the path."""
        pts = [Vector((x, 0.0, z)) for x, z in path]
        nor = []
        for i in range(len(pts)):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            nor.append(Vector((-d.z, 0.0, d.x)))
        o = [p + n * t for p, n in zip(pts, nor)]
        Y = lambda p, y: Vector((p.x, y, p.z))                       # noqa: E731
        ym = 0.5 * (y0 + y1)

        def out(q, m):                                               # its corners in the order that looks away from the middle of the strip
            n = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0]))
            c = sum((Vector(p) for p in q), Vector()) / len(q)
            self.face(q if n.dot(c - m) > 0 else q[::-1], place, smooth=False)
        for i in range(len(pts) - 1):
            m = Y((pts[i] + pts[i + 1] + o[i] + o[i + 1]) / 4, ym)
            for q in ((Y(pts[i], y1), Y(pts[i], y0), Y(pts[i + 1], y0), Y(pts[i + 1], y1)), (Y(o[i], y0), Y(o[i], y1), Y(o[i + 1], y1), Y(o[i + 1], y0)),
                      (Y(pts[i], y0), Y(o[i], y0), Y(o[i + 1], y0), Y(pts[i + 1], y0)), (Y(o[i], y1), Y(pts[i], y1), Y(pts[i + 1], y1), Y(o[i + 1], y1))):
                out(q, m)
        for i, j in ((0, 1), (-1, -2)):
            out((Y(pts[i], y0), Y(pts[i], y1), Y(o[i], y1), Y(o[i], y0)), Y((pts[i] + pts[j] + o[i] + o[j]) / 4, ym))


def sides(lid):
    """Which island a point of the body's or the lid's upright faces lies on, by where its face looks."""
    hx, hy, z0, z1 = (LL / 2, LW / 2, Z0, Z1) if lid else (L / 2, W / 2, 0.0, H)
    names = ("lidA", "lidB", "lidLatch", "lidHinge") if lid else ("A", "B", "latch", "hinge")

    def place(p, n):
        h = (p.z - z0) / (z1 - z0)
        if abs(n.y) >= abs(n.x):
            return (names[0], p.x / (2 * hx) + 0.5, h) if n.y < 0 else (names[1], 0.5 - p.x / (2 * hx), h)
        return (names[2], p.y / (2 * hy) + 0.5, h) if n.x > 0 else (names[3], 0.5 - p.y / (2 * hy), h)
    return place


def small(name, s=0.12):
    return lambda p, n: (name, 0.5 + (p.x if abs(n.x) < 0.7 else p.y) / s * 0.8, 0.5 + (p.z - 0.15 if abs(n.z) < 0.7 else p.y) / 0.06 * 0.5)


def build():
    t = Tin()
    top = lambda p, n: ("top", p.x / LL + 0.5, p.y / LW + 0.5)         # noqa: E731
    under = lambda p, n: ("bottom", p.x / L + 0.5, 0.5 - p.y / W)       # noqa: E731
    b = [ring(L / 2 - 0.006, W / 2 - 0.006, 0.010, 0.0), ring(L / 2 - 0.0015, W / 2 - 0.0015, 0.013, 0.0022), ring(L / 2, W / 2, 0.014, 0.0065), ring(L / 2, W / 2, 0.014, H)]
    t.cap(b[0], under, up=False)
    for p, q in zip(b, b[1:]):
        t.loft(p, q, sides(False))
    e = [ring(LL / 2 - 0.004, LW / 2 - 0.004, 0.013, Z0 + 0.001), ring(LL / 2 + 0.0008, LW / 2 + 0.0008, 0.016, Z0), ring(LL / 2 + 0.0022, LW / 2 + 0.0022, 0.0165, Z0 + 0.0025), ring(LL / 2 + 0.0008, LW / 2 + 0.0008, 0.016, Z0 + 0.0052),
         ring(LL / 2, LW / 2, 0.015, Z0 + 0.007), ring(LL / 2, LW / 2, 0.015, Z1 - 0.005), ring(LL / 2 - 0.0015, LW / 2 - 0.0015, 0.0145, Z1 - 0.0014), ring(LL / 2 - 0.005, LW / 2 - 0.005, 0.013, Z1)]
    for p, q in zip(e, e[1:]):
        t.loft(p, q, sides(True))
    t.cap(e[-1], top)
    # handle: a wire bow in two brackets, folded over to one side
    z = Z1 + 0.0040
    bow = [(-0.052, 0.004), (-0.052, 0.034)] + [(-0.052 + 0.010 * (1 - math.cos(a)), 0.034 + 0.010 * math.sin(a)) for a in (0.4, 0.8, 1.2, 1.5708)]
    bow += [(-x, y) for x, y in reversed(bow)]
    t.tube([(x, y, z + (0.0022 if y > 0.02 else 0.0)) for x, y in bow], 0.0030, small("steel"))
    for s in (-1, 1):
        t.strap([(s * 0.052 - 0.011, Z1 + 0.0002), (s * 0.052 - 0.0052, Z1 + 0.0002), (s * 0.052 - 0.0040, z + 0.0032), (s * 0.052 + 0.0040, z + 0.0032), (s * 0.052 + 0.0052, Z1 + 0.0002), (s * 0.052 + 0.011, Z1 + 0.0002)],
                -0.004, 0.010, 0.0012, small("paint"))
    # the latch: a sprung lever that hooks over the lid's edge
    x = L / 2
    t.strap([(x + 0.0004, 0.150), (x + 0.0004, 0.080)], -0.030, 0.030, 0.0016, small("paint"))
    t.strap([(x + 0.0070, 0.1935), (x + 0.0112, 0.1900), (x + 0.0125, 0.1740), (x + 0.0118, 0.1500), (x + 0.0096, 0.1300), (x + 0.0076, 0.1100), (x + 0.0104, 0.0930), (x + 0.0170, 0.0860)][::1], -0.022, 0.022, 0.0016, small("steel"))
    t.tube([(x + 0.0052, -0.027, 0.120), (x + 0.0052, 0.027, 0.120)], 0.0028, small("steel"))
    t.tube([(-LL / 2 - 0.0042, -0.046, Z0 + 0.004), (-LL / 2 - 0.0042, 0.046, Z0 + 0.004)], 0.0044, small("steel"), n=10)
    bm = t.bm
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00005)
    for g in bm.edges:
        g.smooth = len(g.link_faces) == 2 and g.calc_face_angle(3.0) < math.radians(42)
    me = bpy.data.meshes.new("SM_TD_AmmoCan")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.get("M_TD_AmmoCan") or bpy.data.materials.new("M_TD_AmmoCan"))
    ob = bpy.data.objects.new("SM_TD_AmmoCan", me)
    bpy.context.scene.collection.objects.link(ob)
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    for v in cb.verts:
        v.co = Vector((v.co.x * 0.320 + 0.004, v.co.y * 0.160, 0.095 + v.co.z * 0.190))
    cm = bpy.data.meshes.new("UCX_SM_TD_AmmoCan_00")
    cb.to_mesh(cm)
    cb.free()
    col = bpy.data.objects.new(cm.name, cm)
    bpy.context.scene.collection.objects.link(col)
    return ob, col


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    obs = build()
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SM_TD_AmmoCan.fbx"), use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    print("@@JSON@@" + json.dumps({"dims": [round(d, 4) for d in obs[0].dimensions], "tris": sum(len(p.vertices) - 2 for p in obs[0].data.polygons)}))


if __name__ == "__main__":
    main()
