# THE DROP - Low Bank's wheelie bins (the street's realism pass): the 240-litre two-wheeled bin that stands on the pavement
# outside every terraced house that has no front garden.
#   blender -b --factory-startup -P blender/td_city_wheeliebin.py   ->  export/city/SM_City_WheelieBin.fbx, SM_City_WheelieBin_Full.fbx
# 0.59 m wide, 0.80 m deep over its handle, 1.07 m tall: a moulded tub with rounded corners that widens upwards, steps out over its
# wheels and ends in the collar by which the lorry lifts it, a domed lid that overhangs the front, the handle bar the lid hangs on,
# and two wheels on an axle. _Full has more in it than goes in: its lid rides on two black sacks. The front is -Y, the origin the middle
# of the footprint on the ground. One material, M_City_WheelieBin (td_ue_city_wheeliebins.py makes it and picks the council's
# colours per bin), and one UCX box. What the material reads:
#   UV0      metres along the surface, for dirt and scratches; V is the height
#   UV1      0..1 on the panels that carry the house's number (front and back), 2..3 on the one with the council's stamp
#   colour   red: 0 tub, 0.33 lid, 0.66 rubber and steel, 1 sack; green: how much dirt lies there; blue: how worn an edge it is
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city")
SLOT = "M_City_WheelieBin"
TUB, LID, BLACK, SACK = 0.0, 0.33, 0.66, 1.0
SLOPE = 0.035                                                    # the collar and the lid fall towards the front
BAR = (0.392, 0.988)                                             # y and z of the handle bar, on which the lid turns
CORNER = 4


def ring(w, y0, y1, r, z):
    """A rounded rectangle at height z: half as wide as w, from y0 to y1, its corners round by r. Anticlockwise from above."""
    out = []
    for cx, cy, a0 in ((w - r, y1 - r, 0), (r - w, y1 - r, 90), (r - w, y0 + r, 180), (w - r, y0 + r, 270)):
        for i in range(CORNER + 1):
            a = math.radians(a0 + 90.0 * i / CORNER)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            out.append((x, y, z + (SLOPE * y if z > 0.85 else 0.0)))
    return out


class Bin:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv, self.uv1, self.col = self.bm.loops.layers.uv.new("UV0"), self.bm.loops.layers.uv.new("UV1"), self.bm.loops.layers.float_color.new("Col")
        self.turn = None

    def face(self, pts, part, dirt=0.3, wear=0.0, smooth=True):
        """One face, corners anticlockwise seen from outside. dirt and wear: one number, or one for each corner."""
        if self.turn is not None:
            pts = [self.turn @ Vector(p) for p in pts]
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.smooth = smooth
        f.normal_update()
        n = f.normal
        side = abs(n.x) > abs(n.y)
        for i, l in enumerate(f.loops):
            c = l.vert.co
            if abs(n.z) > 0.8:
                l[self.uv].uv = (c.x, c.y + 0.37)
            else:
                l[self.uv].uv = (c.y + 0.31 if side else c.x, c.z)
            l[self.uv1].uv = (-1.0, -1.0)
            l[self.col] = (part, dirt[i] if isinstance(dirt, tuple) else dirt, wear[i] if isinstance(wear, tuple) else wear, 1.0)
        return f

    def loft(self, a, b, part, da=0.3, db=0.3, wa=0.0, wb=0.0):
        n = len(a)
        return [self.face((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]), part, (da, da, db, db), (wa, wa, wb, wb)) for i in range(n)]

    def cap(self, a, part, up=True, dirt=0.3):
        c = tuple(sum(p[k] for p in a) / len(a) for k in range(3))
        n = len(a)
        for i in range(n):
            p, q = a[i], a[(i + 1) % n]
            self.face((p, q, c) if up else (q, p, c), part, dirt)

    def box(self, c, s, part, dirt=0.3, wear=0.3):
        x0, x1, y0, y1, z0, z1 = c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2
        for q in (((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
                  ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))):
            self.face(q, part, dirt, wear, smooth=False)

    def lathe(self, cx, cy, cz, prof, part, seg=20, dirt=0.4):
        """A body of revolution about an axle along x: prof = (x, radius) outwards from the hub, seen with +x as its outside."""
        def at(k, x, r):
            a = 2 * math.pi * k / seg
            return (cx + x, cy + r * math.cos(a), cz + r * math.sin(a))
        for (x0, r0), (x1, r1) in zip(prof, prof[1:]):
            for k in range(seg):
                if r0 < 1e-5:
                    self.face((at(k, x1, r1), at(k + 1, x1, r1), (cx + x0, cy, cz)), part, dirt)
                elif r1 < 1e-5:
                    self.face((at(k, x0, r0), (cx + x1, cy, cz), at(k + 1, x0, r0)), part, dirt)
                else:
                    self.face((at(k, x0, r0), at(k, x1, r1), at(k + 1, x1, r1), at(k + 1, x0, r0)), part, dirt)

    def panel(self, faces, sign, cx, z0, w, h, shift=0.0):
        """Write UV1 on the flat faces that look along y * sign: 0..1 over a field w wide and h high whose lower edge is at z0."""
        for f in faces:
            f.normal_update()
            if f.normal.y * sign > 0.93:
                for l in f.loops:
                    c = l.vert.co
                    l[self.uv1].uv = (0.5 - sign * (c.x - cx) / w + shift, (c.z - z0) / h)


def lid(b):
    e = [ring(0.291, -0.392, 0.352, 0.060, 0.952), ring(0.297, -0.398, 0.356, 0.062, 0.956), ring(0.298, -0.399, 0.357, 0.062, 0.982), ring(0.292, -0.392, 0.352, 0.060, 0.989),
         ring(0.268, -0.366, 0.330, 0.050, 0.992), ring(0.262, -0.360, 0.325, 0.048, 0.987), ring(0.250, -0.348, 0.314, 0.046, 0.987), ring(0.242, -0.340, 0.306, 0.044, 1.000),
         ring(0.175, -0.255, 0.225, 0.040, 1.016), ring(0.090, -0.130, 0.110, 0.030, 1.022)]
    dirt = (0.4, 0.4, 0.3, 0.25, 0.35, 0.9, 0.9, 0.35, 0.30, 0.30)
    wear = (0.6, 0.9, 0.5, 0.8, 0.2, 0.0, 0.0, 0.5, 0.1, 0.0)
    for i in range(len(e) - 1):
        b.loft(e[i], e[i + 1], LID, dirt[i], dirt[i + 1], wear[i], wear[i + 1])
    b.cap(e[-1], LID, dirt=0.30)
    inner = [ring(0.291, -0.392, 0.352, 0.060, 0.952), ring(0.280, -0.380, 0.342, 0.055, 0.952), ring(0.276, -0.376, 0.338, 0.050, 0.975)]      # its underside
    b.loft(inner[1], inner[0], LID, 0.6, 0.6)
    b.loft(inner[2], inner[1], LID, 0.7, 0.7)
    b.cap(inner[2], LID, up=False, dirt=0.7)
    for x in (-0.105, 0.105):                                    # the two straps that hold it to the bar
        b.box((x, 0.368, 1.000), (0.050, 0.070, 0.012), LID)
        b.box((x, BAR[0] + 0.012, 0.990), (0.050, 0.020, 0.036), LID)


def tub(b, full):
    k = 0.018
    out = [(0.028, 0.205, -0.255, 0.140, 0.045), (0.045, 0.219, -0.269, 0.150, 0.050), (0.235, 0.230, -0.288, 0.157, 0.052), (0.305, 0.234, -0.295, 0.285, 0.052), (0.545, 0.247, -0.316, 0.300, 0.055),
           (0.800, 0.260, -0.336, 0.315, 0.058), (0.806, 0.268, -0.344, 0.323, 0.058), (0.880, 0.270, -0.348, 0.326, 0.058)]
    rings = [ring(w, y0, y1, r, z) for z, w, y0, y1, r in out]
    dirt, wear = (1.0, 0.95, 0.62, 0.42, 0.24, 0.40, 0.75, 0.55), (0.9, 0.7, 0.1, 0.5, 0.0, 0.1, 0.7, 0.2)
    b.cap(rings[0], TUB, up=False, dirt=1.0)
    for i in range(len(rings) - 1):
        faces = b.loft(rings[i], rings[i + 1], TUB, dirt[i], dirt[i + 1], wear[i], wear[i + 1])
        if i == 4:
            b.panel(faces, 1, 0.0, 0.565, 0.23, 0.23)            # the number on the back, between the handle and the wheels, where one sees it
            b.panel(faces, -1, 0.0, 0.435, 0.34, 0.34, shift=2.0)      # the stamp fills the upper half of its field
        if i == 3:
            b.panel(faces, -1, 0.03, 0.330, 0.20, 0.20)
    rim = [ring(0.270, -0.348, 0.326, 0.058, 0.905), ring(0.288, -0.368, 0.342, 0.062, 0.908), ring(0.290, -0.371, 0.344, 0.062, 0.955), ring(0.262, -0.341, 0.316, 0.050, 0.955)]
    b.loft(rings[-1], rim[0], TUB, 0.6, 0.8)
    b.loft(rim[0], rim[1], TUB, 0.8, 0.6, 0.0, 0.7)
    b.loft(rim[1], rim[2], TUB, 0.4, 0.3, 0.8, 0.7)
    b.loft(rim[2], rim[3], TUB, 0.3, 0.5, 0.7, 0.3)
    low = ring(0.250, -0.322, 0.302, 0.048, 0.70)
    b.loft(rim[3], low, TUB, 0.7, 1.0)
    b.cap(low, SACK if full else TUB, dirt=0.9)
    for i in range(11):                                          # the comb that the lorry's lift takes hold of
        b.box((-0.22 + 0.044 * i, -0.357, 0.876), (0.006, 0.022, 0.062), TUB, 0.55, 0.3)
    for s in (-1, 1):
        for i in range(5):
            b.box((s * 0.279, -0.24 + 0.11 * i, 0.878), (0.020, 0.006, 0.058), TUB, 0.55, 0.3)
        b.box((s * 0.19, 0.345, 0.965), (0.036, 0.075, 0.050), TUB, 0.5, 0.6)       # the arms of the handle
        b.box((s * 0.14, 0.235, 0.185), (0.016, 0.110, 0.190), TUB, 0.9, 0.2)       # the brackets of the axle
        o = 0.256 if s > 0 else -0.206                                             # a wheel: tyre, rim, sunk hub, seen from both sides
        prof = [(0.0, 0.0), (0.0, 0.028), (-0.012, 0.034), (-0.012, 0.066), (0.0, 0.072), (0.0, 0.088), (-0.008, 0.100), (-0.042, 0.100), (-0.050, 0.088), (-0.050, 0.072), (-0.038, 0.066), (-0.038, 0.034),
                (-0.050, 0.028), (-0.050, 0.0)]
        b.lathe(o, 0.262, 0.100, prof, BLACK, dirt=0.8)
    b.lathe(0.21, 0.262, 0.100, [(0.0, 0.010), (-0.42, 0.010)], BLACK, 8, 0.8)
    b.lathe(0.215, BAR[0], BAR[1], [(0.0, 0.0), (0.0, 0.012), (-0.004, 0.0165), (-0.426, 0.0165), (-0.430, 0.012), (-0.430, 0.0)], TUB, 10, 0.25)


def sack(b, c, size, seed):
    """A tied black sack: thin plastic, so its folds are ridges with flat cheeks between them."""
    s = bmesh.new()
    bmesh.ops.create_icosphere(s, subdivisions=4, radius=1.0)
    for v in s.verts:
        p = v.co.copy()
        o = Vector((seed, seed * 0.7, 0.0))
        fold = noise.noise(p * 1.7 + o) * 0.20 + (0.16 - abs(noise.noise(p * 2.6 + o)) * 0.55) * 0.42 + (0.12 - abs(noise.noise(p * 6.3 + o)) * 0.5) * 0.16
        v.co = Vector((c[0] + p.x * size[0] * (1 + fold), c[1] + p.y * size[1] * (1 + fold), c[2] + p.z * size[2] * (1 + fold * 0.7)))
    for f in s.faces:
        b.face([v.co for v in f.verts], SACK, 0.2, 0.0)
    s.free()


def build(name, full):
    b = Bin()
    tub(b, full)
    if full:
        sack(b, (-0.11, -0.13, 0.965), (0.17, 0.20, 0.125), 3.0)
        sack(b, (0.12, -0.02, 0.945), (0.16, 0.22, 0.120), 8.0)
        b.turn = Matrix.Translation((0, BAR[0], BAR[1])) @ Matrix.Rotation(math.radians(-17.0), 4, "X") @ Matrix.Translation((0, -BAR[0], -BAR[1]))
    lid(b)
    bm = b.bm
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0004)
    for e in bm.edges:
        soft = 80.0 if e.link_faces and e.link_loops[0][b.col][0] > 0.9 else 38.0
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3.0) < math.radians(soft)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.get(SLOT) or bpy.data.materials.new(SLOT))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    for v in cb.verts:
        v.co = Vector((v.co.x * 0.60, v.co.y * 0.80 + 0.005, 0.53 + v.co.z * 1.06))
    cm = bpy.data.meshes.new("UCX_%s_00" % name)
    cb.to_mesh(cm)
    cb.free()
    col = bpy.data.objects.new(cm.name, cm)
    bpy.context.scene.collection.objects.link(col)
    return ob, col


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.makedirs(OUT, exist_ok=True)
    told = {}
    for name, full in (("SM_City_WheelieBin", False), ("SM_City_WheelieBin_Full", True)):
        obs = build(name, full)
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z',
                                 axis_up='Y', mesh_smooth_type='FACE', use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type='LINEAR')
        told[name] = {"dims": [round(d, 3) for d in obs[0].dimensions], "tris": sum(len(p.vertices) - 2 for p in obs[0].data.polygons)}
        for o in obs:
            o.name = "done"
    print("@@JSON@@" + json.dumps(told))


if __name__ == "__main__":
    main()
