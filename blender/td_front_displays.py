"""THE DROP - what stands in Low Bank's shop windows: sixteen little displays, modelled from simple shapes and rendered in
Cycles with nothing behind them, for the shop glass (M_Front_Glass shows them 30 cm behind the pane, over a dark shop, and once more,
dim, as the shelves at its back).

    blender -b --factory-startup -P blender/td_front_displays.py

    ... -- news                                                     (that one only; the newsagent's is also saved large, as T_Front_DisplayNews.png)

Each display is 4 m wide and 2 m tall and becomes one 2048 x 1024 cell of export/fronts/T_Front_Displays.png (4 x 4 cells, 8192
x 4096, colour with alpha); the order is td_front_kit.DISPLAYS. Colours are the things' own, evenly lit, because the street's
own light falls on the glass in the game. What is printed on packs, tins, bottles and cards is export/fronts/T_Front_Goods.png
(td_front_goods.py); leather, cloth and planks are photographs out of source/polyhaven where they are there. TD_CELL=1024 draws small,
TD_SAMPLES=16 quickly.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_FRONTS_NO_RUN"] = "1"
import td_front_goods as goods  # noqa: E402
import td_front_kit as kit  # noqa: E402

OUT = kit.OUT
CELL = (int(os.environ.get("TD_CELL", "2048")), int(os.environ.get("TD_CELL", "2048")) // 2)
PHOTOS = os.environ.get("TD_PHOTOS", os.path.join(os.path.dirname(HERE), "source", "polyhaven"))


class Scene:
    def __init__(self, seed):
        self.R = random.Random(seed)
        self.mats = {}

    def mat(self, c, rough=0.5, metal=0.0):
        key = (tuple(round(q, 3) for q in c), rough, metal)
        if key not in self.mats:
            m = bpy.data.materials.new("d")
            m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF") or next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            b.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1.0)
            b.inputs["Roughness"].default_value = rough
            b.inputs["Metallic"].default_value = metal
            self.mats[key] = m
        return self.mats[key]

    def put(self, me, c, loc, rot=(0, 0, 0), rough=0.5, metal=0.0, smooth=True):
        me.materials.append(self.mat(c, rough, metal))
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new("d", me)
        ob.location, ob.rotation_euler = loc, rot
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def box(self, x, z, y, w, h, d, c, rough=0.5, rot=0.0, bevel=0.004, tilt=0.0, metal=0.0):
        me = bpy.data.meshes.new("d")
        X, Y, Z = w / 2, d / 2, h
        me.from_pydata([(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0), (-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z)], [],
                       [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        ob = self.put(me, c, (x, y, z), (tilt, 0, rot), rough, metal, False)
        if bevel:
            b = ob.modifiers.new("b", 'BEVEL')
            b.width, b.segments = bevel, 2
        return ob

    def lathe(self, x, z, y, prof, c, rough=0.4, n=20, rot=(0, 0, 0), metal=0.0, sx=1.0, sy=1.0):
        vs, fs = [], []
        for r, h in prof:
            for k in range(n):
                a = 2 * math.pi * k / n
                vs.append((r * math.cos(a) * sx, r * math.sin(a) * sy, h))
        for i in range(len(prof) - 1):
            for k in range(n):
                q = (k + 1) % n
                fs.append((i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k))
        fs.append(tuple(reversed(range(n))))
        fs.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], fs)
        return self.put(me, c, (x, y, z), rot, rough, metal)

    def ball(self, x, z, y, r, c, rough=0.5, s=(1, 1, 1), rot=(0, 0, 0)):
        n = 9
        return self.lathe(x, z, y, [(max(0.0005, r * math.sin(math.pi * k / n)), -r * math.cos(math.pi * k / n) * s[2]) for k in range(n + 1)], c, rough, 16, rot, 0.0, s[0], s[1])

    def bottle(self, x, z, y, h, r, c, cap=(0.4, 0.02, 0.02), label=None):
        self.lathe(x, z, y, [(r, 0), (r, h * 0.62), (r * 0.9, h * 0.68), (r * 0.36, h * 0.80), (r * 0.34, h * 0.93)], c, 0.12)
        self.lathe(x, z + h * 0.93, y, [(r * 0.40, 0), (r * 0.40, h * 0.07)], cap, 0.4)
        if label:
            self.lathe(x, z + h * 0.18, y, [(r * 1.02, 0), (r * 1.02, h * 0.30)], label, 0.7)

    def shelf(self, z, y=0.1, d=0.32, c=(0.30, 0.20, 0.12), x0=-1.95, x1=1.95, t=0.022):
        self.box((x0 + x1) / 2, z - t, y, x1 - x0, t, d, c, 0.6)

    def back(self, h, c, y=0.38):
        self.box(0, 0, y, 3.98, h, 0.03, c, 0.8, bevel=0)

    def floor(self, c=(0.32, 0.26, 0.19)):
        self.box(0, -0.03, 0.05, 3.98, 0.032, 0.72, c, 0.7, bevel=0)

    def text_card(self, x, z, y, w, h, c, lines=3, ink=(0.03, 0.03, 0.04)):
        self.box(x, z, y, w, h, 0.004, c, 0.8, bevel=0, tilt=-0.12)
        for i in range(lines):
            q = h * (0.80 - 0.55 * i / max(1, lines))
            self.box(x, z + q - h * 0.05, y - 0.007 + 0.12 * (q - h * 0.5) * 0, w * self.R.uniform(0.45, 0.8), h * 0.09, 0.002, ink, 0.8, bevel=0, tilt=-0.12)


    # ---- printed things (td_front_goods.py)
    def sheet(self, rough=0.35):
        key = ("sheet", rough)
        if key not in self.mats:
            m = bpy.data.materials.new("goods")
            m.use_nodes = True
            nt, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            t = nt.nodes.new("ShaderNodeTexImage")
            path = os.path.join(OUT, "T_Front_Goods.png")
            t.image = bpy.data.images.get("T_Front_Goods.png") or bpy.data.images.load(path)
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = rough
            self.mats[key] = m
        return self.mats[key]

    def raw(self, vs, fs, uvs, mats, slots=None, smooth=False):
        """A mesh from its corners; uvs: one list per face, None for faces without a picture."""
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], fs)
        for m in mats:
            me.materials.append(m)
        lay = me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            if slots:
                p.material_index = slots[p.index]
            p.use_smooth = smooth
            if uvs[p.index]:
                for li, t in zip(p.loop_indices, uvs[p.index]):
                    lay.uv[li].vector = t
        ob = bpy.data.objects.new("d", me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def printed(self, name, pts, rough=0.4):
        """A cell of the sheet on four corners, anticlockwise from the lower left as the street sees them."""
        u0, v0, u1, v1 = goods.uv(name)
        return self.raw(list(pts), [(0, 1, 2, 3)], [((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [self.sheet(rough)])

    def pack(self, name, x, z, y, d=0.045, turn=0.0, k=1.0):
        """A carton standing at (x, z), its printed face to the street."""
        w, h = (q * k for q in goods.size(name))
        c, q = math.cos(turn), math.sin(turn)
        X, Y = w / 2, d / 2
        vs = [(x + a * c - b * q, y + a * q + b * c, z + e) for a, b, e in ((-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0), (-X, -Y, h), (X, -Y, h), (X, Y, h), (-X, Y, h))]
        u0, v0, u1, v1 = goods.uv(name)
        side = self.mat(tuple(v * 0.92 for v in goods.colour(name)), 0.45)
        return self.raw(vs, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)], [((u0, v0), (u1, v0), (u1, v1), (u0, v1)), None, None, None, None], [self.sheet(), side], [0, 1, 1, 1, 1])

    def row(self, name, x, z, y, n, d=0.045, k=1.0, deep=1):
        """n of a kind side by side, the way a shelf is filled; returns where the next thing can stand."""
        w = goods.size(name)[0] * k
        for i in range(n):
            for q in range(deep):
                self.pack(name, x + w / 2, z, y + q * (d + 0.004) + self.R.uniform(-0.004, 0.004), d, self.R.uniform(-0.03, 0.03) if self.R.random() < 0.8 else self.R.uniform(-0.12, 0.12), k)
            x += w + self.R.uniform(0.001, 0.006)
        return x + self.R.uniform(0.004, 0.03)

    def wrapped(self, name, x, z, y, r, h, half=1.25, rough=0.4, n=14):
        """A label round the front of a bottle or a tin."""
        u0, v0, u1, v1 = goods.uv(name)
        vs, fs, uv = [], [], []
        for i in range(n + 1):
            a = -half + 2 * half * i / n
            vs += [(x + r * math.sin(a), y - r * math.cos(a), z), (x + r * math.sin(a), y - r * math.cos(a), z + h)]
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
            uv.append(((a, v0), (b, v0), (b, v1), (a, v1)))
        return self.raw(vs, fs, uv, [self.sheet(rough)], smooth=True)

    def tin(self, name, x, z, y, r=0.085, h=0.17):
        """A paint tin: bright rims, a paper label round it, a wire handle on the big ones."""
        self.lathe(x, z, y, [(r * 0.97, 0), (r * 1.015, 0.004), (r * 0.985, 0.010), (r * 0.985, h - 0.012), (r * 1.02, h - 0.006), (r * 1.0, h), (r * 0.88, h), (r * 0.86, h - 0.006), (r * 0.02, h - 0.006)], (0.62, 0.63, 0.64), 0.22, 40, metal=1.0)
        self.wrapped(name, x, z + 0.014, y, r * 0.992, h - 0.030, 1.35, 0.35)
        if r > 0.08:
            pts = [(x + r * 1.02 * math.cos(a), y - 0.012 - 0.05 * math.sin(a), z + h * 0.80 - r * 0.62 * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]]
            self.wire(pts, 0.0022, (0.6, 0.6, 0.62))

    def wire(self, pts, r, c, rough=0.3, metal=0.9):
        cu = bpy.data.curves.new("d", 'CURVE')
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', r, 3
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q[0], q[1], q[2], 1.0)
        cu.materials.append(self.mat(c, rough, metal))
        ob = bpy.data.objects.new("d", cu)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def flask(self, name, x, z, y, h, r, c, cap=(0.75, 0.75, 0.75), rough=0.15, sx=1.0, sy=1.0, neck=0.42):
        """A bottle of shampoo, bleach or pills with its label."""
        self.lathe(x, z, y, [(r * 0.92, 0), (r, h * 0.02), (r, h * 0.66), (r * 0.93, h * 0.72), (r * 0.70, h * 0.78), (r * neck, h * 0.82), (r * neck, h * 0.86)], c, rough, 28)
        self.lathe(x, z + h * 0.86, y, [(r * neck * 1.18, 0), (r * neck * 1.18, h * 0.13), (r * neck * 1.05, h * 0.14)], cap, 0.35, 24)
        self.wrapped(name, x, z + h * 0.10, y, r * 1.006, h * 0.50, 1.15, 0.4)

    def tub(self, name, x, z, y, h, r, c=(0.72, 0.72, 0.70), cap=(0.75, 0.75, 0.74)):
        self.lathe(x, z, y, [(r, 0), (r, h * 0.80), (r * 0.86, h * 0.84)], c, 0.3, 28)
        self.lathe(x, z + h * 0.84, y, [(r * 0.93, 0), (r * 0.93, h * 0.15), (r * 0.88, h * 0.16)], cap, 0.4, 28)
        self.wrapped(name, x, z + h * 0.08, y, r * 1.006, h * 0.66, 1.2, 0.4)

    def sack(self, name, x, z, y, w, h, d, turn=0.0, lean=0.0):
        """A full plastic sack: a cushion with a flat welded top, its print on the front."""
        n, m = 14, 18
        u0, v0, u1, v1 = goods.uv(name)
        vs, fs, uv = [], [], []
        R = self.R
        wob = [[R.uniform(-1, 1) for _ in range(5)] for _ in range(5)]

        def bump(a, b):
            i, j = min(3, int(a * 4)), min(3, int(b * 4))
            fa, fb = a * 4 - i, b * 4 - j
            fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
            return (wob[i][j] * (1 - fa) + wob[i + 1][j] * fa) * (1 - fb) + (wob[i][j + 1] * (1 - fa) + wob[i + 1][j + 1] * fa) * fb
        ct, st = math.cos(turn), math.sin(turn)
        for s_ in (-1, 1):
            for j in range(m + 1):
                for i in range(n + 1):
                    a, b = i / n, j / m
                    e = (1 - abs(2 * a - 1) ** 3.0) ** 0.5 * (1 - abs(2 * b - 1) ** 3.5) ** 0.45
                    wide = 1.0 - 0.10 * (1 - (1 - abs(2 * b - 1) ** 4))
                    px, py, pz = (a - 0.5) * w * wide, s_ * (d / 2) * e * (1 + 0.14 * bump(a, b)) + lean * b * h, b * h
                    vs.append((x + px * ct - py * st, y + px * st + py * ct, z + pz))
        k = (n + 1) * (m + 1)
        for s_ in (0, 1):
            for j in range(m):
                for i in range(n):
                    q = [s_ * k + j * (n + 1) + i, s_ * k + j * (n + 1) + i + 1, s_ * k + (j + 1) * (n + 1) + i + 1, s_ * k + (j + 1) * (n + 1) + i]
                    t = [(u0 + (u1 - u0) * a / n, v0 + (v1 - v0) * b / m) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                    fs.append(tuple(q if s_ == 0 else reversed(q)))
                    uv.append(t if s_ == 0 else list(reversed(t)))
        return self.raw(vs, fs, uv, [self.sheet(0.32)], smooth=True)

    def show(self, name, x, z, y, w, lean=0.16, turn=0.0):
        """A show card or poster on its strut."""
        h = w * 480 / 340
        c, q = math.cos(turn), math.sin(turn)
        X = w / 2
        f = lambda a, b, e: (x + a * c - b * q, y + a * q + b * c, z + e)                                       # noqa: E731
        self.box(x, z, y + 0.006 + lean * h * 0.5, w * 0.3, h * 0.6, 0.004, (0.5, 0.45, 0.36), 0.9, turn, 0)
        return self.printed(name, [f(-X, 0, 0), f(X, 0, 0), f(X, lean * h, h), f(-X, lean * h, h)], 0.45)

    def ticket(self, i, x, z, y, w=0.075, turn=0.0):
        h = w / 2
        t = self.R.uniform(-0.05, 0.05) + turn
        c, q = math.cos(t), math.sin(t)
        return self.printed("t%d" % (i % len(goods.TICKETS)), [(x + a * c, y + a * q + 0.3 * b, z + b) for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], 0.6)

    def plate(self, pts, th, c, rough=0.4, metal=0.0, bevel=0.0015, loc=(0, 0, 0), turn=0.0):
        """A flat outline (x, z) of some thickness, standing upright: blades, spanners, gingerbread."""
        n = len(pts)
        co, si = math.cos(turn), math.sin(turn)
        P = [(loc[0] + px * co - pz * si, loc[2] + px * si + pz * co) for px, pz in pts]
        vs = [(px, loc[1] - th / 2, pz) for px, pz in P] + [(px, loc[1] + th / 2, pz) for px, pz in P]
        fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], fs)
        me.validate()
        me.update()
        ob = self.put(me, c, (0, 0, 0), (0, 0, 0), rough, metal, False)
        if bevel:
            b = ob.modifiers.new("b", 'BEVEL')
            b.width, b.segments, b.limit_method = bevel, 2, 'ANGLE'
        return ob

    def photo(self, name, metres, tint=(1, 1, 1), rough=0.6, bump=0.0, res=("4k", "2k"), mono=0.0):
        """A photographed surface laid on from all sides; a plain colour if the picture is not there. mono: the picture's mean brightness, to
        take only its light and dark and give it the colour tint."""
        key = ("photo", name, metres, tint, rough)
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs["Roughness"].default_value = rough
        path = next((p for r in res for p in (os.path.join(PHOTOS, name, "%s_diff_%s.jpg" % (name, r)), os.path.join(PHOTOS, "%s_diff_%s.jpg" % (name, r))) if os.path.exists(p)), None)
        if path is None:
            b.inputs["Base Color"].default_value = tuple(0.35 * v for v in tint) + (1,)
        else:
            tc, mp, t, mx = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexImage", "MixRGB"))
            mp.inputs["Scale"].default_value = (1.0 / metres,) * 3
            t.image, t.projection, t.projection_blend = bpy.data.images.load(path, check_existing=True), 'BOX', 0.15
            mx.blend_type, mx.inputs[0].default_value, mx.inputs[2].default_value = 'MULTIPLY', 1.0, tuple(tint) + (1,)
            nt.links.new(tc.outputs["Object"], mp.inputs[0])
            nt.links.new(mp.outputs[0], t.inputs[0])
            if mono:
                bw, k = nt.nodes.new("ShaderNodeRGBToBW"), nt.nodes.new("ShaderNodeMath")
                k.operation, k.inputs[1].default_value = 'DIVIDE', mono
                nt.links.new(t.outputs[0], bw.inputs[0])
                nt.links.new(bw.outputs[0], k.inputs[0])
                nt.links.new(k.outputs[0], mx.inputs[1])
            else:
                nt.links.new(t.outputs[0], mx.inputs[1])
            nt.links.new(mx.outputs[0], b.inputs["Base Color"])
            if bump:
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.004
                nt.links.new(t.outputs[0], bp.inputs["Height"])
                nt.links.new(bp.outputs[0], b.inputs["Normal"])
        self.mats[key] = m
        return m

    def dress(self, ob, m):
        ob.data.materials.clear()
        ob.data.materials.append(m)
        return ob

    # ---- bread
    def crust(self, dark, light, pale=(0.62, 0.44, 0.24), flour=0.0, gloss=0.55):
        """Baked dough: brown where it stands up to the heat, paler down its sides, palest in its cuts (the vertices' 'pale'), flour on top."""
        key = ("crust", dark, light, flour, gloss)
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new("crust")
        m.use_nodes = True
        nt, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        N = lambda k: nt.nodes.new("ShaderNode" + k)                                                             # noqa: E731
        L = nt.links.new
        tc, big, small, geo, sep = N("TexCoord"), N("TexNoise"), N("TexNoise"), N("NewGeometry"), N("SeparateXYZ")
        big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 14.0, 4.0
        small.inputs["Scale"].default_value, small.inputs["Detail"].default_value = 95.0, 5.0
        L(tc.outputs["Object"], big.inputs["Vector"])
        L(tc.outputs["Object"], small.inputs["Vector"])
        L(geo.outputs["Normal"], sep.inputs[0])

        def op(kind, a, b_, clamp=True):
            q = N("Math")
            q.operation, q.use_clamp = kind, clamp
            for i, v in enumerate((a, b_)):
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    L(v, q.inputs[i])
            return q.outputs[0]

        def blend(f, a, b_):
            q = N("MixRGB")
            for i, v in enumerate((f, a, b_)):
                if isinstance(v, tuple):
                    q.inputs[i].default_value = v + (1,)
                else:
                    L(v, q.inputs[i])
            return q.outputs[0]
        bake = op('ADD', op('MULTIPLY', op('ADD', sep.outputs[2], 0.35), 0.75), op('MULTIPLY', op('SUBTRACT', big.outputs[0], 0.5, False), 1.1, False))
        c = blend(bake, light, dark)
        at = N("Attribute")
        at.attribute_name = "pale"
        c = blend(op('MULTIPLY', at.outputs["Fac"], 0.85), c, pale)
        if flour:
            f = op('MULTIPLY', op('SUBTRACT', op('ADD', op('MULTIPLY', small.outputs[0], 0.8), op('MULTIPLY', big.outputs[0], 0.7), False), 1.08 - flour, False), 5.0)
            c = blend(op('MULTIPLY', op('MULTIPLY', f, op('ADD', sep.outputs[2], 0.1)), 0.8), c, (0.78, 0.74, 0.66))
        L(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = gloss
        bp = N("Bump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.003
        L(small.outputs[0], bp.inputs["Height"])
        L(bp.outputs[0], b.inputs["Normal"])
        self.mats[key] = m
        return m

    def dough(self, f, m, nu=56, nv=26, loc=(0, 0, 0), rot=(0, 0, 0)):
        """A closed skin f(u, v) -> (x, y, z, how pale), u from end to end, v round it."""
        vs, pale, fs = [], [], []
        for i in range(nu + 1):
            for j in range(nv):
                x, y, z, p = f(i / nu, 2 * math.pi * j / nv)
                vs.append((x, y, z))
                pale.append(p)
        for i in range(nu):
            for j in range(nv):
                k = (j + 1) % nv
                fs.append((i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j))
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], fs)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        a = me.attributes.new("pale", 'FLOAT', 'POINT')
        a.data.foreach_set("value", pale)
        me.materials.append(m)
        ob = bpy.data.objects.new("d", me)
        ob.location, ob.rotation_euler = loc, rot
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def loaf(self, x, z, y, L, w, h, m, cuts=4, turn=0.0, slant=0.6, flat=0.30, tilt=0.0):
        """A bloomer, a baguette or a batch loaf: an egg-shaped section on a flat foot, slashed across the top."""
        ph = self.R.uniform(0, 1)
        amp = self.R.uniform(0.9, 1.1)

        def f(u, v):
            e = max(0.0, 1 - abs(2 * u - 1) ** 2.6) ** 0.5
            sy, sz = math.cos(v), math.sin(v)
            r = 1.0 + 0.03 * math.sin(7 * u + 3 * ph) * amp
            pz = sz * h * 0.62 * e * r if sz > 0 else sz * h * 0.38 * e
            pz = max(pz, -h * flat)
            p = 0.0
            if cuts and sz > 0.35:
                q = (u * cuts + slant * sy * 0.5 + ph * 0.0) % 1.0
                d = abs(q - 0.5)
                on = min(1.0, (sz - 0.35) * 4.0) * min(1.0, e * 1.6)
                g = math.exp(-(d / 0.13) ** 2)
                p = g * on
                pz += h * (0.075 * math.exp(-((d - 0.21) / 0.07) ** 2) - 0.055 * g) * on
            return (u - 0.5) * L, sy * w * 0.5 * e * r, pz + h * flat, p
        return self.dough(f, m, 96, 30, (x, y, z), (0, tilt, turn))

    def tinned(self, x, z, y, L, w, h, m, turn=0.0):
        """A loaf out of its tin: straight sides, a flat foot, and a top that has risen over the rim and split."""
        ph = self.R.uniform(-0.02, 0.02)

        def f(u, v):
            t = 1 - abs(2 * u - 1)
            e = min(1.0, t / 0.07) ** 0.5
            sy, sz = math.cos(v), math.sin(v)
            k = 0.42
            a, b = math.copysign(abs(sy) ** k, sy), math.copysign(abs(sz) ** k, sz)
            up = max(0.0, sz)
            px = a * w * 0.5 * (0.93 + 0.07 * (b + 1) / 2 + 0.10 * math.exp(-((sz - 0.62) / 0.22) ** 2)) * e
            pz = (b * 0.5 + 0.5) * h * (0.80 + 0.03 * math.sin(5 * u + ph * 90)) * e + (1 - e) * h * 0.36
            pz += h * 0.20 * up ** 1.5 * (1 - sy * sy) ** 0.5 * e
            d = abs(px + ph) / w
            p = math.exp(-(d / 0.055) ** 2) * (1.0 if sz > 0.75 else 0.0) * e
            return (u - 0.5) * L, px, pz - h * 0.05 * p, 0.9 * p
        return self.dough(f, m, 60, 48, (x, y, z), (0, 0, turn))

    def cob(self, x, z, y, r, h, m, cross=True, turn=0.0):
        """A round loaf or a roll, with a cross cut into it."""
        def f(u, v):
            a = math.pi * u
            rr, hh = math.sin(a) ** 0.8, -math.cos(a)
            px, py = r * rr * math.cos(v), r * rr * math.sin(v)
            pz = h * (0.62 * hh if hh > 0 else 0.38 * hh)
            pz = max(pz, -h * 0.30)
            p = 0.0
            if cross and hh > 0.2:
                d = min(abs(px * math.cos(turn) + py * math.sin(turn)), abs(-px * math.sin(turn) + py * math.cos(turn))) / r
                p = math.exp(-(d / 0.085) ** 2) * min(1.0, (hh - 0.2) * 3.0)
                pz -= h * 0.07 * p
            return px, py, pz + h * 0.30, p
        return self.dough(f, m, 40, 40, (x, y, z))

    def croissant(self, x, z, y, s, m, turn=0.0):
        """Rolled pastry bent into a horn: ridges where the layers end."""
        def f(u, v):
            t = 2 * u - 1
            a = t * 1.25
            r = 0.040 * s * max(0.0, 1 - abs(t) ** 2.2) ** 0.75
            q = (abs(t) * 4.2) % 1.0
            r *= 0.86 + 0.24 * q
            cx, cy = 0.085 * s * math.sin(a), -0.085 * s * math.cos(a) + 0.05 * s
            ox, oy = math.sin(a), -math.cos(a)
            return cx + ox * r * math.cos(v), cy + oy * r * math.cos(v), max(-0.55 * 0.040 * s, r * math.sin(v)) + 0.022 * s, 0.75 * (1 - q) ** 3
        return self.dough(f, m, 90, 20, (x, y, z), (0, 0, turn))

    def ring(self, x, z, y, R, r, m, rot=(0, 0, 0), top=None, n=32, k=14):
        """A doughnut or a roll of tape; top: a second material for its upper half (icing)."""
        def f(u, v):
            a = 2 * math.pi * u
            return (R + r * math.cos(v)) * math.cos(a), (R + r * math.cos(v)) * math.sin(a), r * math.sin(v), 0.8 if abs(math.sin(v)) < 0.25 else 0.0
        ob = self.dough(f, m, n, k, (x, y, z), rot)
        if top is not None:
            def g(u, v):
                a = 2 * math.pi * u
                e = 1.06 + 0.02 * math.sin(5 * a)
                q = max(-0.12 + 0.10 * math.sin(6 * a) * math.sin(2.3 * a), math.sin(v))
                return (R + r * e * math.cos(v)) * math.cos(a), (R + r * e * math.cos(v)) * math.sin(a), r * e * q, 0.0
            self.dough(g, top, n, k, (x, y, z), rot)
        return ob

    def wicker(self, x, z, y, r0, r1, h, c=(0.30, 0.17, 0.075), sx=1.0, sy=1.0, n=44):
        """A basket woven of willow: every second stake stands proud, the other way round in the next row."""
        rows = max(4, int(h / 0.011))
        vs, fs = [], []
        for j in range(rows + 1):
            t = j / rows
            for k in range(n):
                a = 2 * math.pi * k / n
                r = r0 + (r1 - r0) * t + (0.0045 if (k + j) % 2 else -0.0045)
                vs.append((r * math.cos(a) * sx, r * math.sin(a) * sy, h * t))
        for j in range(rows):
            for k in range(n):
                q = (k + 1) % n
                fs.append((j * n + k, j * n + q, (j + 1) * n + q, (j + 1) * n + k))
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], fs)
        self.put(me, c, (x, y, z), (0, 0, 0), 0.7)
        self.wire([(x + r1 * 1.02 * sx * math.cos(a), y + r1 * 1.02 * sy * math.sin(a), z + h) for a in [2 * math.pi * i / 32 for i in range(33)]], 0.0085, tuple(v * 0.8 for v in c), 0.7, 0.0)


def rc(R, a=0.03, b=0.6):
    import colorsys
    # printed card and cloth, not sweets: mostly muted, reds, creams and blues more often than violet and lime
    h = R.choice((0.0, 0.02, 0.05, 0.09, 0.12, 0.33, 0.42, 0.55, 0.58, 0.62, R.random()))
    return colorsys.hsv_to_rgb(h, R.uniform(0.1, 0.75), R.uniform(a * 0.8, b * 0.62))


def bakery(s):
    """Three boards of bread, buns and what one buys before Christmas."""
    R = s.R
    s.floor((0.42, 0.36, 0.28))
    white = s.crust((0.30, 0.125, 0.035), (0.56, 0.33, 0.135))
    brown = s.crust((0.15, 0.062, 0.022), (0.30, 0.155, 0.065), (0.40, 0.25, 0.13))
    farm = s.crust((0.24, 0.10, 0.032), (0.46, 0.27, 0.115), (0.60, 0.44, 0.25), flour=0.42, gloss=0.8)
    glaze = s.crust((0.34, 0.125, 0.022), (0.62, 0.34, 0.095), (0.70, 0.46, 0.18), gloss=0.28)
    short = s.crust((0.40, 0.235, 0.095), (0.62, 0.44, 0.235), (0.66, 0.50, 0.30), flour=0.30, gloss=0.75)
    ginger = s.mat((0.20, 0.080, 0.025), 0.75)
    sugar, pink, choc = s.mat((0.80, 0.77, 0.72), 0.22), s.mat((0.72, 0.36, 0.40), 0.22), s.mat((0.060, 0.022, 0.012), 0.2)
    board = s.photo("weathered_brown_planks", 1.4, (1.5, 1.35, 1.15), 0.7, 0.3)
    paper = s.mat((0.70, 0.67, 0.60), 0.9)

    def tray(x, z, y, w, d):
        s.box(x, z, y, w, 0.006, d, (0.55, 0.56, 0.57), 0.35, metal=0.9, bevel=0.002)
        s.dress(s.box(x, z + 0.006, y, w - 0.02, 0.002, d - 0.02, (1, 1, 1), 0.9, bevel=0), paper)
        return z + 0.008

    def star(x, z, y, r, m):
        vs = [(0, 0, 0.004)] + [((r if k % 2 == 0 else r * 0.45) * math.sin(k * math.pi / 5), (r if k % 2 == 0 else r * 0.45) * math.cos(k * math.pi / 5), 0.0) for k in range(10)]
        me = bpy.data.meshes.new("d")
        me.from_pydata(vs, [], [(0, 1 + (k + 1) % 10, 1 + k) for k in range(10)])
        me.materials.append(m)
        ob = bpy.data.objects.new("d", me)
        ob.location, ob.rotation_euler = (x, y, z), (0, 0, R.uniform(0, 6))
        bpy.context.scene.collection.objects.link(ob)
    tiers = ((0.0, -0.06, 0.40), (0.40, 0.16, 0.34), (0.80, 0.30, 0.26))
    for z, y, d in tiers[1:]:
        for q in range(2):
            s.dress(s.box(0, z - 0.030, y - d / 4 + q * d / 2, 3.9, 0.030, d / 2 - 0.004, (1, 1, 1), 0.6, bevel=0.004), board)
        for x in (-1.9, -0.63, 0.63, 1.9):
            s.box(x, 0.0 if z < 0.5 else 0.40, y + d * 0.35, 0.035, z - 0.03 - (0.0 if z < 0.5 else 0.40), 0.035, (0.16, 0.10, 0.06), 0.6)
    # the top board: big loaves, and baguettes standing in a basket at each end
    for x in (-1.72, 1.70):
        s.wicker(x, 0.80, 0.30, 0.12, 0.155, 0.26)
        for q in range(9):
            a = q * 2.4
            s.loaf(x + 0.09 * math.cos(a), 0.80 + 0.36, 0.30 + 0.06 * math.sin(a), R.uniform(0.52, 0.60), 0.062, 0.055, white, 6, 0.0, 0.8, 0.30, math.pi / 2 - R.uniform(-0.16, 0.16))
    x = -1.42
    while x < 1.32:
        k = R.random()
        if k < 0.34:
            L = R.uniform(0.30, 0.36)
            s.loaf(x + L / 2, 0.80, 0.30, L, 0.15, 0.125, R.choice((white, farm, brown)), 5, R.uniform(-0.12, 0.12))
            x += L + 0.03
        elif k < 0.72:
            r = R.uniform(0.10, 0.125)
            s.cob(x + r, 0.80, 0.30, r, 0.13, R.choice((farm, farm, brown, white)), True, R.uniform(0, 1.5))
            x += 2 * r + 0.03
        else:                                                       # tin loaves, side by side, their ends to the street
            m = R.choice((white, brown))
            for q in range(3):
                s.tinned(x + 0.055, 0.80, 0.30, 0.22, 0.104, 0.145, m, math.pi / 2 + R.uniform(-0.05, 0.05))
                x += 0.112
            x += 0.03
        if R.random() < 0.55:
            s.ticket(R.choice((0, 1, 2, 5, 8, 12, 14, 27)), x - 0.13, 0.80, 0.145, 0.085)
    # the middle: croissants, rolls, iced buns, doughnuts on trays and in baskets
    x = -1.90
    kinds = ["croissant", "rolls", "iced", "ring", "pies", "rolls", "croissant", "iced"]
    for kind in kinds:
        w = 0.455
        cx = x + w / 2
        z0 = tray(cx, 0.40, 0.14, w - 0.02, 0.29)
        if kind == "croissant":
            for q in range(9):
                s.croissant(cx + (q % 3 - 1) * 0.135 + R.uniform(-0.012, 0.012), z0 + (0.0 if q < 6 else 0.055), 0.03 + 0.10 * (q // 3 if q < 6 else 0.7), R.uniform(0.80, 0.92), glaze, R.uniform(-0.35, 0.35))
        elif kind == "rolls":
            m = R.choice((white, farm, brown))
            for q in range(17):
                r = R.uniform(0.038, 0.044)
                a, b = (q % 5 - 2) * 0.084 + (0.03 if (q // 5) % 2 else 0.0), q // 5
                s.cob(cx + a + R.uniform(-0.006, 0.006), z0 + (0.058 if b == 3 else 0.0), 0.04 + 0.085 * min(b, 1.2), r, 0.060, m, b == 3 or R.random() < 0.6, R.uniform(0, 1.5))
        elif kind == "iced":
            for q in range(5):
                bx = cx - 0.17 + q * 0.085
                s.loaf(bx, z0, 0.12, 0.19, 0.070, 0.058, white, 0, math.pi / 2, 0, 0.30)
                top = R.choice((sugar, sugar, pink))
                s.dress(s.lathe(bx, z0 + 0.036, 0.12, [(0.030, 0), (0.0305, 0.006), (0.024, 0.018), (0.002, 0.022)], (1, 1, 1), 0.3, 20, (0, 0, 0), 0.0, 0.96, 2.6), top)
                if R.random() < 0.7:
                    s.ball(bx, z0 + 0.062, 0.06, 0.009, (0.45, 0.02, 0.03), 0.25)
        elif kind == "ring":
            for q in range(8):
                s.ring(cx + (q % 4 - 1.5) * 0.105, z0 + 0.024, 0.05 + 0.115 * (q // 4), 0.031, 0.020, glaze, (0, 0, 0), R.choice((sugar, pink, choc)))
        else:
            for q in range(18):
                px, py = cx + (q % 6 - 2.5) * 0.068, 0.04 + 0.072 * (q // 6)
                s.lathe(px, z0, py, [(0.024, 0), (0.030, 0.014)], (0.60, 0.61, 0.62), 0.3, 22, metal=1.0)
                s.dress(s.lathe(px, z0 + 0.013, py, [(0.031, 0), (0.029, 0.004), (0.026, 0.0045), (0.024, 0.002), (0.001, 0.002)], (1, 1, 1), 0.8, 22), short)
                s.dress(s.lathe(px, z0 + 0.0145, py, [(0.0235, 0), (0.001, 0.0008)], (1, 1, 1), 0.3, 18), choc)
                star(px, z0 + 0.0165, py, 0.021, short)
        s.ticket(R.randrange(28), cx + R.uniform(-0.12, 0.12), 0.40, -0.028, 0.085)
        x += w + 0.032
    # the floor of the window: a cake or two on stands, gingerbread men, a card
    s.show("c_order", -1.50, 0.0, 0.02, 0.25, 0.14, 0.12)
    s.show("c_pies", 1.42, 0.0, 0.02, 0.23, 0.14, -0.14)
    for x, kind in ((-0.98, "christmas"), (-0.02, "sponge"), (0.92, "choc")):
        s.lathe(x, 0.0, -0.02, [(0.075, 0), (0.070, 0.006), (0.016, 0.016), (0.014, 0.085), (0.150, 0.098), (0.152, 0.104), (0.146, 0.106)], (0.74, 0.74, 0.72), 0.12, 48)
        z = 0.106
        if kind == "christmas":
            s.dress(s.lathe(x, z, -0.02, [(0.112, 0), (0.113, 0.070), (0.104, 0.080), (0.002, 0.083)], (1, 1, 1), 0.3, 48), sugar)
            s.lathe(x, z + 0.010, -0.02, [(0.1145, 0), (0.1145, 0.030)], (0.38, 0.02, 0.03), 0.5, 48)
            for q in range(3):                                      # holly
                a = 2.1 * q
                s.plate([(0.030 * math.cos(t) * (1 + 0.18 * math.cos(6 * t)), 0.012 * math.sin(t)) for t in [2 * math.pi * i / 24 for i in range(24)]], 0.002, (0.02, 0.10, 0.03), 0.3, 0.0, 0, (x + 0.026 * math.cos(a), -0.05, z + 0.094 + 0.006 * q), a * 0.4)
                s.ball(x + 0.012 * (q - 1), z + 0.088, -0.05, 0.006, (0.5, 0.01, 0.02), 0.2)
        elif kind == "sponge":
            s.dress(s.lathe(x, z, -0.02, [(0.108, 0), (0.112, 0.006), (0.112, 0.032), (0.106, 0.036)], (1, 1, 1), 0.8, 48), glaze)
            s.lathe(x, z + 0.034, -0.02, [(0.109, 0), (0.113, 0.005), (0.109, 0.011)], (0.78, 0.74, 0.66), 0.5, 48)
            s.lathe(x, z + 0.045, -0.02, [(0.107, 0), (0.109, 0.004)], (0.42, 0.03, 0.05), 0.3, 48)
            s.dress(s.lathe(x, z + 0.049, -0.02, [(0.110, 0), (0.112, 0.006), (0.110, 0.030), (0.098, 0.036), (0.002, 0.037)], (1, 1, 1), 0.8, 48), short)
        else:
            s.dress(s.lathe(x, z, -0.02, [(0.110, 0), (0.111, 0.085), (0.102, 0.094), (0.002, 0.096)], (1, 1, 1), 0.3, 48), choc)
            for q in range(10):
                a = q * math.pi / 5
                s.ball(x + 0.085 * math.cos(a), z + 0.105, -0.02 + 0.085 * math.sin(a), 0.012, (0.74, 0.70, 0.62) if q % 2 else (0.42, 0.02, 0.03), 0.35, (1, 1, 0.9))
        s.ticket(10 if kind == "christmas" else 11, x + 0.21, 0.0, -0.14, 0.085)
    man = []
    for (a, b) in ((0.0, 0.055), (0.010, 0.050), (0.013, 0.040), (0.009, 0.031), (0.024, 0.029), (0.034, 0.024), (0.033, 0.016), (0.014, 0.014), (0.013, 0.0), (0.024, -0.024), (0.018, -0.032), (0.010, -0.030), (0.0, -0.010)):
        man.append((a, b))
    man = man + [(-a, b) for a, b in reversed(man[1:-1])]
    for q in range(11):
        x = -0.72 + 0.048 * q if q < 6 else 0.26 + 0.075 * (q - 6)
        z = 0.052 * 1.5
        ob = s.plate([(-a * 1.5, b * 1.5) for a, b in man], 0.009, (1, 1, 1), 0.8, 0.0, 0.002, (x + (0.0 if q > 5 else 0.0), -0.10 + 0.012 * (q % 2), z), R.uniform(-0.05, 0.05))
        s.dress(ob, ginger)
        for b in (0.006, -0.002):
            s.ball(x, z + b * 1.5, -0.108 + 0.012 * (q % 2), 0.0035, (0.78, 0.76, 0.72), 0.4)
        for e in (-0.005, 0.005):
            s.ball(x + e, z + 0.067, -0.108 + 0.012 * (q % 2), 0.0028, (0.78, 0.76, 0.72), 0.4)
    s.wicker(1.02 + 0.10, 0.0, 0.10, 0.10, 0.13, 0.11)
    for q in range(12):
        a = q * 2.4
        s.cob(1.12 + 0.07 * math.cos(a) * (0.4 + 0.05 * q), 0.085 + 0.022 * (q % 3), 0.10 + 0.06 * math.sin(a), 0.042, 0.06, farm, True, a)


def hardware(s):
    """The ironmonger's: a pegboard of tools, tins, sacks of salt, heaters for a cold week."""
    R = s.R
    s.floor((0.24, 0.20, 0.15))
    s.back(1.96, (0.44, 0.37, 0.27))
    vs, fs = [], []                                                 # the pegboard's holes, 50 mm apart
    for ix in range(78):
        for iz in range(26):
            x, z, k = -1.925 + 0.05 * ix, 0.66 + 0.05 * iz, len(vs)
            vs += [(x + 0.0045 * math.cos(a), 0.3642, z + 0.0045 * math.sin(a)) for a in [math.pi / 3 * i for i in range(6)]]
            fs.append(tuple(range(k, k + 6)))
    me = bpy.data.meshes.new("d")
    me.from_pydata(vs, [], fs)
    s.put(me, (0.035, 0.028, 0.02), (0, 0, 0), (0, 0, 0), 0.9, 0.0, False)
    steel, wood = (0.56, 0.57, 0.58), (0.52, 0.33, 0.15)
    ash = s.mat((0.47, 0.31, 0.155), 0.5)
    Y = 0.335

    def handle(x, z0, z1, r0, r1, flat=0.7):
        """A turned handle, swelling towards the hand."""
        n = 8
        s.dress(s.lathe(x, z0, Y, [((r0 * (1 - i / n) + r1 * i / n) * (1.10 if 1 <= i <= 2 else 1.0), (z1 - z0) * i / n) for i in range(n + 1)], wood, 0.5, 18, sx=1.0, sy=flat), ash)

    def hammer(x, z, k=1.0):
        handle(x, z, z + 0.30 * k, 0.015 * k, 0.010 * k)
        s.lathe(x - 0.055 * k, z + 0.31 * k, Y, [(0.0135 * k, 0), (0.0135 * k, 0.018 * k), (0.010 * k, 0.024 * k), (0.010 * k, 0.06 * k)], (0.20, 0.205, 0.21), 0.3, 20, (0, math.pi / 2, 0), 0.9)
        s.plate([(0.004, 0.012), (0.018, 0.013), (0.040, 0.006), (0.060, -0.012), (0.066, -0.026), (0.052, -0.016), (0.034, -0.008), (0.004, -0.012)], 0.020 * k, (0.20, 0.205, 0.21), 0.3, 0.9, 0.002, (x, Y, z + 0.31 * k))

    def saw(x, z, L=0.52):
        t = [(-L * 0.5 + 0.02, 0.0)]
        n = int(L / 0.012)
        for i in range(n):
            a = -L * 0.5 + 0.02 + (L - 0.02) * i / n
            t += [(a, 0.0), (a + 0.006, -0.0055)]
        s.plate(t + [(L * 0.5, 0.0), (L * 0.5, 0.045), (-L * 0.5 + 0.02, 0.105)], 0.0018, (0.60, 0.61, 0.62), 0.24, 0.95, 0, (x, Y, z))
        s.dress(s.plate([(-0.135, -0.022), (-0.105, -0.030), (-0.085, -0.012), (-0.070, 0.004), (0.0, 0.0), (0.010, 0.050), (0.0, 0.110), (-0.050, 0.118), (-0.085, 0.112), (-0.125, 0.135), (-0.135, 0.120), (-0.118, 0.055)], 0.022, wood, 0.4, 0.0, 0.005, (x - L * 0.5 + 0.05, Y, z)), ash)
        s.box(x - L * 0.5 - 0.035, z + 0.020, Y - 0.012, 0.030, 0.062, 0.003, (0.05, 0.045, 0.04), 0.9, bevel=0.001)

    def spanner(x, z, L):
        r = L * 0.085
        s.box(x, z + r, Y, r * 0.85, L - 2 * r, 0.006, steel, 0.22, metal=1.0, bevel=0.002)
        s.ring(x, z + 0.2 * r, Y, r * 0.86, r * 0.32, s.mat(steel, 0.2, 1.0), (math.pi / 2, 0, 0), None, 24, 8)
        s.plate([(a * r, b * r) for a, b in ((-0.75, -0.5), (0.75, -0.5), (1.15, 0.3), (0.95, 1.25), (0.50, 1.35), (0.48, 0.30), (-0.48, 0.30), (-0.50, 1.35), (-0.95, 1.25), (-1.15, 0.3))], 0.007, steel, 0.22, 1.0, 0.0012, (x, Y, z + L - r * 0.6), 0.0)

    def driver(x, z, L, c):
        s.lathe(x, z, Y, [(0.004, 0), (0.012, 0.004), (0.0145, 0.03), (0.0125, 0.075), (0.0145, 0.095), (0.008, 0.108)], c, 0.25, 12)
        s.lathe(x, z + 0.105, Y, [(0.0035, 0), (0.0035, L), (0.0025, L + 0.004)], steel, 0.2, 12, metal=1.0)

    def brush(x, z, w):
        s.dress(s.plate([(-0.008, 0.0), (0.008, 0.0), (0.013, 0.05), (0.009, 0.10), (w * 0.5, 0.135), (w * 0.5, 0.150), (-w * 0.5, 0.150), (-w * 0.5, 0.135), (-0.009, 0.10), (-0.013, 0.05)], 0.014, wood, 0.35, 0.0, 0.004, (x, Y, z)), s.mat(R.choice(((0.36, 0.03, 0.02), (0.05, 0.12, 0.26), (0.48, 0.30, 0.12))), 0.25))
        s.box(x, z + 0.146, Y, w * 1.04, 0.030, 0.018, steel, 0.25, metal=1.0, bevel=0.002)
        s.box(x, z + 0.174, Y, w * 0.98, 0.055, 0.013, (0.40, 0.30, 0.17), 0.95, bevel=0.004)
    x = -1.80
    hammer(x, 1.42)
    hammer(x + 0.17, 1.44, 0.86)
    hammer(x + 0.33, 1.46, 0.72)
    saw(-1.12, 1.62)
    saw(-1.10, 1.44, 0.44)
    for q in range(8):
        driver(-0.70 + 0.045 * q, 1.52 - 0.004 * q, 0.16 - 0.012 * q, ((0.45, 0.03, 0.02), (0.60, 0.36, 0.03), (0.02, 0.02, 0.022))[q % 3])
    for q in range(6):
        brush(-0.24 + 0.095 * q, 1.50, 0.025 + 0.010 * q)
    for i, (rx, c) in enumerate(((0.52, (0.46, 0.38, 0.20)), (0.76, (0.40, 0.03, 0.02)), (1.00, (0.05, 0.16, 0.06)))):          # rope, flex and hose in coils
        for q in range(5):
            s.ring(rx, 1.60 + 0.004 * q, Y - 0.012 * (q % 2), 0.078 + 0.011 * q * 0.7, 0.0062, s.mat(c, 0.6), (math.pi / 2, 0, 0.0), None, 48, 8)
        s.box(rx, 1.555, Y - 0.020, 0.030, 0.105, 0.012, (0.62, 0.60, 0.55), 0.8, bevel=0.003)
    for q, n in enumerate(("lock", "torch", "tape", "battery", "fuse", "mouse")):                                                 # blister packs on hooks
        s.pack(n, -1.70 + 0.155 * q, 1.07 + 0.01 * (q % 2), Y - 0.01, 0.03)
    for q, n in enumerate(("glue", "bulb", "bulb", "alarm", "battery", "fuse", "tape", "rat")):
        s.pack(n, -0.62 + 0.15 * q, 1.08, Y - 0.01, 0.03)
    for q, c in enumerate(((0.02, 0.02, 0.02), (0.30, 0.19, 0.08), (0.62, 0.62, 0.60), (0.55, 0.40, 0.03))):                     # tapes on a rod
        s.ring(0.66 + 0.02 * q, 1.17, Y - 0.05 + 0.014 * q, 0.048, 0.011, s.mat(c, 0.35), (math.pi / 2, 0, 0), None, 32, 8)
    s.ring(0.95, 1.20, Y, 0.09, 0.012, s.mat((0.42, 0.43, 0.44), 0.35, 0.8), (math.pi / 2, 0, 0), None, 40, 8)
    for x, kind in ((1.30, "spade"), (1.50, "snow"), (1.72, "broom"), (1.88, "rake")):                                            # what stands in the corner
        handle(x, 0.34, 1.50, 0.017, 0.015, 1.0)
        if kind == "spade":
            s.plate([(-0.09, 0.0), (0.0, -0.035), (0.09, 0.0), (0.095, 0.27), (0.03, 0.29), (0.02, 0.36), (-0.02, 0.36), (-0.03, 0.29), (-0.095, 0.27)], 0.004, (0.10, 0.12, 0.11), 0.35, 0.7, 0.001, (x, Y - 0.01, 0.05))
        elif kind == "snow":
            s.plate([(-0.20, 0.0), (0.20, 0.0), (0.21, 0.30), (0.05, 0.36), (-0.05, 0.36), (-0.21, 0.30)], 0.012, (0.02, 0.10, 0.36), 0.35, 0.0, 0.005, (x, Y - 0.03, 0.03))
            for q in range(5):
                s.box(x - 0.14 + 0.07 * q, 0.05, Y - 0.040, 0.008, 0.26, 0.008, (0.02, 0.08, 0.30), 0.35, bevel=0.002)
        elif kind == "broom":
            s.box(x, 0.17, Y - 0.02, 0.26, 0.045, 0.06, (0.42, 0.26, 0.12), 0.5, bevel=0.008)
            s.box(x, 0.04, Y - 0.02, 0.25, 0.135, 0.05, (0.26, 0.10, 0.04), 0.95, bevel=0.012)
        else:
            s.box(x, 0.12, Y - 0.02, 0.22, 0.020, 0.012, (0.12, 0.16, 0.13), 0.4, metal=0.5)
            for q in range(9):
                s.box(x - 0.10 + 0.025 * q, 0.03, Y - 0.025, 0.006, 0.10, 0.006, (0.12, 0.16, 0.13), 0.4, metal=0.5, bevel=0.001)
    # the floor: tins in pyramids, sacks, boxes, a bucket
    small = ["navyt", "redt", "blackt", "oak", "undercoat", "sage", "varnish"]
    x = -1.80
    for col in range(5):
        n = small[col]
        for q in range(4 - (col % 2)):
            s.tin(n, x, 0.118 * q, -0.02 + R.uniform(-0.01, 0.01), 0.053, 0.117)
        x += 0.112
    for col, n in enumerate(("white", "magnolia", "white")):
        for q in range(2 + (col == 1)):
            s.tin(n, x + 0.05, 0.172 * q, 0.02, 0.085, 0.17)
        x += 0.176
    x += 0.10
    s.show("c_salt", x + 0.06, 0.0, -0.16, 0.22, 0.12)
    for q in range(3):
        s.sack("salt", x + 0.18, 0.16 * q, 0.08 + 0.01 * q, 0.42, 0.20, 0.24, R.uniform(-0.06, 0.06))
    x += 0.58
    s.lathe(x, 0.0, -0.02, [(0.105, 0), (0.108, 0.008), (0.142, 0.255), (0.150, 0.262), (0.147, 0.270), (0.140, 0.262), (0.104, 0.012), (0.002, 0.010)], (0.55, 0.57, 0.58), 0.33, 44, metal=0.9)
    s.wire([(x + 0.147 * math.cos(a), -0.02 - 0.03 * math.sin(a), 0.262 - 0.10 * math.sin(a)) for a in [math.pi * i / 16 for i in range(17)]], 0.004, (0.5, 0.52, 0.53))
    x += 0.20
    for q in range(2):
        s.pack("heater", x + 0.13, 0.32 * q, 0.06, 0.20, 0.05 * (q - 0.5))
    s.pack("kettle", x + 0.40, 0.0, 0.04, 0.22, -0.06)
    s.pack("filler", x + 0.36, 0.26, 0.04, 0.07, 0.1)
    s.pack("grout", x + 0.47, 0.26, 0.04, 0.07, -0.1)
    s.show("c_boiler", x + 0.70, 0.0, -0.10, 0.24, 0.13, -0.08)
    for q in range(5):
        s.ticket(R.randrange(28), -1.70 + 0.62 * q, 0.0, -0.20, 0.080)


def barber(s):
    """Two leather chairs before two mirrors, bottles on the shelf, the prices on a board, the pole."""
    R = s.R
    s.floor((0.16, 0.16, 0.17))
    hide = s.photo("fabric_leather_02", 0.7, (0.50, 0.060, 0.045), 0.68, 0.30)                     # leather that people sit on all day is dull
    chrome = (0.72, 0.73, 0.75)
    for x in (-0.95, 0.45):                                         # the mirrors: they give back the bright street
        s.box(x, 0.92, 0.395, 0.82, 0.98, 0.030, (0.055, 0.040, 0.030), 0.35, bevel=0.010)
        n = 90
        vs = [(x + (-0.37 if k % 2 == 0 else 0.37), 0.376, 0.96 + 0.90 * (k // 2) / n) for k in range(2 * n + 2)]
        for k in range(n):
            t = k / n
            g = 0.075 + 0.50 / (1.0 + math.exp((0.36 - t) * 26.0)) * (0.55 + 0.45 * t)                 # the pavement across the road, then the houses and the sky
            me = bpy.data.meshes.new("d")
            me.from_pydata([vs[2 * k], vs[2 * k + 1], vs[2 * k + 3], vs[2 * k + 2]], [], [(0, 1, 2, 3)])
            s.put(me, (g * 0.90, g * 0.97, g * 1.02), (0, 0, 0), (0, 0, 0), 0.08, 0.0, False)
        s.dress(s.box(x, 0.86, 0.30, 0.95, 0.030, 0.22, (1, 1, 1), 0.3, bevel=0.006), s.mat((0.66, 0.66, 0.64), 0.2))
        labels = ["shampoo", "condition", "talc", "handwash", "bodywash"]
        for q in range(6):
            s.flask(R.choice(labels), x - 0.38 + 0.075 * q, 0.89, 0.27 + R.uniform(-0.02, 0.05), R.uniform(0.15, 0.21), R.uniform(0.024, 0.031), R.choice(((0.70, 0.70, 0.66), (0.10, 0.045, 0.02), (0.03, 0.10, 0.08), (0.62, 0.60, 0.50))), (0.03, 0.03, 0.03) if q % 2 else (0.7, 0.7, 0.7))
        s.lathe(x + 0.20, 0.89, 0.27, [(0.040, 0), (0.042, 0.15)], (0.02, 0.18, 0.40), 0.06, 28)                                     # combs in their blue jar
        for q in range(4):
            s.box(x + 0.185 + 0.010 * q, 0.93, 0.265, 0.004, R.uniform(0.15, 0.19), 0.024, (0.02, 0.02, 0.02), 0.4, 0.3, 0.001, 0.05 * (q - 1.5))
        s.lathe(x + 0.32, 0.89, 0.25, [(0.030, 0), (0.030, 0.030), (0.020, 0.04), (0.017, 0.09), (0.026, 0.11), (0.030, 0.15)], (0.55, 0.42, 0.24), 0.8, 20)      # a shaving brush
    for x in (-0.95, 0.45):                                         # the chairs, their backs half turned to the street
        s.lathe(x, 0.0, 0.10, [(0.235, 0), (0.232, 0.018), (0.215, 0.030), (0.060, 0.042), (0.052, 0.060), (0.052, 0.34)], chrome, 0.12, 48, metal=1.0)
        s.dress(s.box(x, 0.37, 0.08, 0.54, 0.135, 0.50, (1, 1, 1), 0.3, bevel=0.045), hide)
        s.dress(s.box(x, 0.50, 0.29, 0.50, 0.60, 0.12, (1, 1, 1), 0.3, bevel=0.045, tilt=0.14), hide)
        for q in range(4):                                          # the seams of the back
            s.box(x - 0.15 + 0.10 * q, 0.55, 0.222 + 0.04, 0.007, 0.48, 0.006, (0.08, 0.008, 0.008), 0.5, bevel=0.002, tilt=0.14)
        s.dress(s.box(x, 1.13, 0.22, 0.27, 0.13, 0.085, (1, 1, 1), 0.3, bevel=0.030), hide)
        s.box(x, 1.05, 0.24, 0.030, 0.12, 0.015, chrome, 0.12, metal=1.0)
        for q in (-0.305, 0.305):
            s.box(x + q, 0.40, 0.10, 0.030, 0.20, 0.30, chrome, 0.12, metal=1.0, bevel=0.012)
            s.dress(s.box(x + q, 0.60, 0.08, 0.075, 0.050, 0.40, (1, 1, 1), 0.3, bevel=0.020), hide)
        s.box(x, 0.10, -0.20, 0.36, 0.022, 0.15, chrome, 0.15, metal=1.0, bevel=0.006)
        s.box(x, 0.12, -0.13, 0.045, 0.26, 0.030, chrome, 0.15, metal=1.0)
        s.dress(s.box(x + 0.12, 0.505, 0.02, 0.22, 0.012, 0.30, (1, 1, 1), 0.9, 0.05, 0.004), s.photo("jersey_melange", 0.5, (0.55, 0.55, 0.54), 0.95, mono=0.242))      # a towel over the seat
    s.show("c_barber", 1.36, 0.62, 0.12, 0.56, 0.05, -0.04)
    s.box(1.36, 0.0, 0.18, 0.035, 0.66, 0.035, (0.05, 0.035, 0.025), 0.4)
    s.box(1.36, 0.0, 0.16, 0.42, 0.030, 0.26, (0.05, 0.035, 0.025), 0.4, bevel=0.008)
    s.show("c_poster1", -1.72, 0.55, 0.34, 0.34, 0.02)
    n, m = 260, 48                                                  # the pole by the door: red, white and blue run up it
    vs = [(0.052 * math.cos(2 * math.pi * k / m), 0.052 * math.sin(2 * math.pi * k / m), 0.80 * i / n) for i in range(n + 1) for k in range(m)]
    fs = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(n) for k in range(m)]
    me = bpy.data.meshes.new("d")
    me.from_pydata(vs, [], fs)
    for c in ((0.70, 0.70, 0.68), (0.42, 0.015, 0.02), (0.02, 0.05, 0.24)):
        me.materials.append(s.mat(c, 0.12))
    for f in me.polygons:
        q = (f.index // m / 56.0 + (f.index % m) / m) % 1.0
        f.material_index = 1 if q < 0.22 else 2 if 0.50 <= q < 0.72 else 0
        f.use_smooth = True
    ob = bpy.data.objects.new("d", me)
    ob.location = (1.84, -0.02, 0.92)
    bpy.context.scene.collection.objects.link(ob)
    for z, up in ((0.92, -1), (1.72, 1)):
        s.lathe(1.84, z if up > 0 else z - 0.11, -0.02, [(0.030, 0), (0.060, 0.030), (0.064, 0.050), (0.060, 0.11)] if up < 0 else [(0.060, 0), (0.064, 0.055), (0.055, 0.085), (0.010, 0.125)], chrome, 0.1, 32, metal=1.0)


def keys(s):
    R = s.R
    s.floor((0.10, 0.10, 0.11))
    s.back(1.9, (0.12, 0.13, 0.14))
    for iy in range(5):                                             # boards of blanks
        for ix in range(38):
            x, z = -1.86 + ix * 0.1, 1.62 - iy * 0.19
            c = R.choice(((0.60, 0.45, 0.14), (0.58, 0.58, 0.56), (0.55, 0.40, 0.12), (0.4, 0.02, 0.02)))
            s.lathe(x, z, 0.355, [(0.019, 0), (0.019, 0.004)], c, 0.25, 12, (math.pi / 2, 0, 0), 0.8)
            s.box(x, z - 0.075, 0.35, 0.010, 0.06, 0.004, c, 0.25, bevel=0, metal=0.8)
    s.shelf(0.42, 0.1)
    for lv in (0.0, 0.42):
        x = -1.85
        while x < 1.8:                                              # mended shoes in pairs, polish, laces
            if R.random() < 0.65:
                c = R.choice(((0.015, 0.013, 0.012), (0.10, 0.04, 0.015), (0.22, 0.09, 0.03), (0.35, 0.02, 0.03)))
                for q in (0, 0.12):
                    s.ball(x + 0.06 + q, lv + 0.045, -0.02, 0.055, c, 0.25, (0.85, 2.4, 0.8))
                    s.box(x + 0.06 + q, lv, 0.09, 0.075, 0.11, 0.09, c, 0.3, bevel=0.02)
                x += 0.31
            else:
                for q in range(3):
                    s.lathe(x + 0.05, lv + q * 0.032, 0.0, [(0.042, 0), (0.042, 0.03)], R.choice(((0.02, 0.02, 0.02), (0.3, 0.05, 0.02), (0.55, 0.45, 0.1))), 0.3)
                x += 0.14


def pharmacy(s):
    """Three glass shelves of what people come in for, the gift boxes of the season on the floor, two cards."""
    R = s.R
    s.floor((0.60, 0.61, 0.60))
    shelves = ((0.50, 0.12), (0.88, 0.17), (1.24, 0.22))
    for z, y in shelves:
        s.box(0, z - 0.012, y, 3.9, 0.010, 0.24, (0.42, 0.52, 0.49), 0.06, bevel=0.002)
        s.box(0, z - 0.014, y - 0.121, 3.9, 0.014, 0.003, (0.62, 0.72, 0.68), 0.1, bevel=0)                                     # the green edge of the glass
        s.box(0, z - 0.040, y - 0.124, 3.9, 0.026, 0.002, (0.70, 0.70, 0.69), 0.4, bevel=0)                                     # the ticket strip
        for x in (-1.93, -0.65, 0.65, 1.93):
            s.box(x, 0.0, y + 0.10, 0.018, 1.62, 0.018, (0.62, 0.63, 0.64), 0.2, metal=1.0, bevel=0.003)
            s.box(x, z - 0.030, y + 0.02, 0.012, 0.018, 0.18, (0.62, 0.63, 0.64), 0.2, metal=1.0, bevel=0.002)
    plan = (
        (("shampoo", 5), ("condition", 4), ("paste", 2), ("paste2", 2), ("bodywash", 4), ("razor", 3), ("cream", 4), ("handwash", 4), ("soap", 3), ("talc", 4), ("mouthwash", 4), ("brush", 5), ("bath", 2), ("hair2", 2)),
        (("codliver", 4), ("vitamins", 5), ("vitc", 4), ("zinc", 4), ("iron", 3), ("para", 3), ("flu", 3), ("ibu", 3), ("chesty", 3), ("dry", 3), ("lozenge", 3), ("nasal", 4), ("hay", 2), ("eye", 3), ("antacid", 2), ("aspirin", 2)),
        (("hair1", 4), ("hair3", 3), ("hair2", 3), ("cotton", 2), ("tissues", 2), ("wipes", 2), ("nappies", 1), ("bandage", 3), ("plasters", 3), ("firstaid", 1), ("thermo", 4), ("sun", 4), ("cream", 2)),
    )
    body = {"shampoo": (0.10, 0.26, 0.10), "condition": (0.52, 0.34, 0.18), "bodywash": (0.05, 0.22, 0.36), "handwash": (0.56, 0.60, 0.52), "talc": (0.52, 0.42, 0.60), "mouthwash": (0.02, 0.32, 0.38), "sun": (0.70, 0.38, 0.04),
            "vitamins": (0.20, 0.075, 0.015), "zinc": (0.70, 0.71, 0.72), "iron": (0.22, 0.02, 0.03)}
    for (z, y), goods_ in zip(shelves, plan):
        x = -1.90
        for name, n in goods_:
            if x > 1.78:
                break
            x0 = x
            if name in goods.PACKS:
                w = goods.size(name)[0]
                n = min(n, int((1.90 - x) / w))
                if name in ("para", "ibu", "hay", "aspirin", "antacid", "flu", "lozenge", "travel"):                               # small cartons lie in piles
                    h = goods.size(name)[1]
                    for i in range(n):
                        for q in range(R.randint(2, 3)):
                            s.pack(name, x + w / 2 + R.uniform(-0.002, 0.002), z + h * q, y - 0.04, 0.08, R.uniform(-0.03, 0.03))
                        x += w + 0.004
                else:
                    x = s.row(name, x, z, y - 0.05, n, 0.06 if w > 0.1 else 0.045)
            else:
                pill = name in ("vitamins", "zinc", "iron")
                r, h = (0.030, 0.095) if pill else (0.030, 0.19) if name != "sun" else (0.034, 0.16)
                for i in range(n):
                    if x + 2 * r > 1.90:
                        break
                    if pill:
                        s.tub(name, x + r, z, y - 0.05, h, r, body[name])
                        s.tub(name, x + r, z, y + 0.03, h, r, body[name])
                    else:
                        s.flask(name, x + r, z, y - 0.05 + R.uniform(-0.004, 0.004), h, r, body[name], (0.74, 0.74, 0.73))
                    x += 2 * r + 0.007
            if x > x0:
                t = R.randrange(28)
                u0 = (x0 + x) / 2
                s.printed("t%d" % t, [(u0 - 0.022, y - 0.1262, z - 0.038), (u0 + 0.022, y - 0.1262, z - 0.038), (u0 + 0.022, y - 0.1262, z - 0.016), (u0 - 0.022, y - 0.1262, z - 0.016)], 0.5)
            x += R.uniform(0.02, 0.07)
    # the floor of the window: gift boxes in piles, two show cards, a strip of tinsel
    s.show("c_flu", -1.60, 0.0, -0.10, 0.29, 0.10, 0.10)
    s.show("c_gift", 0.20, 0.0, -0.12, 0.29, 0.10, 0.0)
    s.show("c_script", 1.66, 0.0, -0.10, 0.27, 0.10, -0.12)
    for x, pile in ((-1.17, ("gift_red", "gift_red")), (-0.86, ("gift_navy",)), (-0.56, ("gift_green", "gift_green")), (-0.26, ("gift_cream",)), (0.60, ("gift_lilac",)), (0.87, ("gift_pink", "gift_red")), (1.17, ("gift_green",)), (1.42, ("gift_navy",))):
        z = 0.0
        for q, n in enumerate(pile):
            s.pack(n, x + 0.01 * q, z, -0.02 + 0.02 * q, 0.10, R.uniform(-0.10, 0.10))
            z += goods.size(n)[1]
        if len(pile) == 1 and R.random() < 0.8:
            for q in (-0.055, 0.055):
                s.pack(R.choice(("gift_black", "gift_white")), x + q, z, -0.01, 0.05, R.uniform(-0.2, 0.2), 0.85)
    for i in range(420):                                            # tinsel along the front of the floor
        x = -1.92 + 3.84 * i / 420
        z = 0.016 + 0.006 * math.sin(x * 9)
        a = R.uniform(0, math.pi)
        s.box(x, z - 0.014, -0.245 + R.uniform(-0.012, 0.012), 0.0022, 0.030, 0.0006, R.choice(((0.55, 0.42, 0.10), (0.60, 0.48, 0.16), (0.40, 0.02, 0.03))), 0.2, a, 0, R.uniform(-1.2, 1.2), 0.9)


def laundry(s):
    R = s.R

    def porthole(x, z, y, r, full):
        """The door's glass, the dark drum behind it, somebody's washing lying in it."""
        s.lathe(x, z, y, [(r, 0), (r * 0.9, 0.010), (r * 0.6, 0.022), (r * 0.02, 0.028)], (0.020, 0.023, 0.028), 0.07, 40, (math.pi / 2, 0, 0))
        for q in range(9 if full else 0):
            a = R.uniform(-0.62, 0.62)
            c = rc(R, 0.06, 0.45)
            s.ball(x + r * a, z - r * R.uniform(0.28, 0.62) * (1 - 0.7 * abs(a)), y - 0.024 + 0.0008 * q, r * R.uniform(0.18, 0.30), c, 0.12, (1.3, 0.06, 0.7), (0, R.uniform(-0.6, 0.6), 0))
    s.floor((0.34, 0.36, 0.38))
    for i in range(6):                                              # a bank of front loaders
        x = -1.65 + i * 0.66
        s.box(x, 0.0, 0.3, 0.64, 0.98, 0.5, (0.66, 0.67, 0.67), 0.3, bevel=0.012)
        s.lathe(x, 0.48, 0.05, [(0.225, 0), (0.225, 0.03), (0.17, 0.045)], (0.62, 0.63, 0.65), 0.15, 32, (math.pi / 2, 0, 0), 1.0)
        porthole(x, 0.48, 0.004, 0.166, i in (1, 2, 4))
        s.box(x, 0.82, 0.045, 0.60, 0.12, 0.012, (0.05, 0.14, 0.32), 0.4)
        s.box(x + 0.18, 0.84, 0.036, 0.13, 0.07, 0.012, (0.5, 0.5, 0.5), 0.3, metal=0.8)
        s.box(x, 1.02, 0.34, 0.64, 0.62, 0.4, (0.60, 0.61, 0.60), 0.35, bevel=0.012)
        s.lathe(x, 1.34, 0.14, [(0.23, 0), (0.23, 0.02), (0.19, 0.03)], (0.55, 0.56, 0.58), 0.2, 32, (math.pi / 2, 0, 0), 1.0)
        porthole(x, 1.34, 0.108, 0.186, i in (0, 4))
        s.box(x + 0.21, 1.585, 0.135, 0.13, 0.045, 0.010, (0.03, 0.03, 0.035), 0.2)
        for q in range(3):
            s.lathe(x - 0.22 + 0.055 * q, 1.61, 0.135, [(0.012, 0), (0.010, 0.012)], (0.10, 0.10, 0.11), 0.3, 16, (math.pi / 2, 0, 0))
    s.box(0.1, 0.40, -0.18, 1.5, 0.05, 0.34, (0.45, 0.30, 0.16), 0.5)       # a bench, a basket left behind
    for x in (-0.55, 0.75):
        s.box(x, 0, -0.18, 0.05, 0.40, 0.3, (0.2, 0.2, 0.21), 0.4)
    s.lathe(0.45, 0.45, -0.18, [(0.17, 0), (0.22, 0.20)], (0.10, 0.28, 0.42), 0.6)
    for q in range(7):
        s.ball(0.45 + 0.05 * (q - 3), 0.66, -0.18 + 0.04 * (q % 3), 0.07, rc(s.R, 0.3, 0.7), 0.95, (1.2, 1, 0.7))


def butcher(s):
    R = s.R
    s.floor((0.66, 0.67, 0.66))
    s.box(0, 1.72, 0.25, 3.9, 0.03, 0.03, (0.6, 0.6, 0.62), 0.2, metal=1.0)
    for i in range(15):                                             # hams and strings of sausage on the rail
        x = -1.75 + i * 0.25 + R.uniform(-0.03, 0.03)
        if i % 3:
            s.ball(x, 1.42, 0.25, 0.10, R.choice(((0.34, 0.08, 0.05), (0.45, 0.20, 0.12), (0.28, 0.06, 0.04))), 0.45, (0.85, 0.8, 1.9))
            s.box(x, 1.60, 0.25, 0.006, 0.12, 0.006, (0.7, 0.65, 0.5), 0.9, bevel=0)
        else:
            for q in range(6):
                s.ball(x + 0.02 * math.sin(q), 1.62 - q * 0.115, 0.25, 0.03, (0.40, 0.10, 0.06), 0.4, (1, 1, 2.0))
    x = -1.85
    while x < 1.75:                                                 # steel trays on the slab, price tickets
        w = R.uniform(0.30, 0.46)
        s.box(x + w / 2, 0.0, 0.0, w, 0.03, 0.42, (0.62, 0.63, 0.64), 0.2, metal=1.0)
        c = R.choice(((0.42, 0.05, 0.05), (0.50, 0.14, 0.12), (0.55, 0.28, 0.24), (0.60, 0.48, 0.30), (0.30, 0.06, 0.05)))
        for q in range(12):
            s.ball(x + w * R.uniform(0.12, 0.88), 0.055 + 0.03 * R.random(), R.uniform(-0.16, 0.16), 0.05, c, 0.35, (1.3, 0.8, 0.5), (0, 0, R.uniform(0, 3)))
        for q in range(5):
            s.box(x + w * (0.1 + 0.2 * q), 0.03, -0.20, 0.035, 0.05, 0.02, (0.05, 0.22, 0.06), 0.8, R.uniform(-1, 1))
        s.text_card(x + w / 2, 0.08, -0.15, 0.10, 0.08, (0.82, 0.80, 0.70), 2, (0.4, 0.02, 0.02))
        x += w + 0.03


def florist(s):
    R = s.R
    s.floor((0.22, 0.24, 0.20))
    for lv, y in ((0.0, -0.05), (0.40, 0.25)):
        if lv:
            s.shelf(lv, 0.28, 0.3, (0.18, 0.13, 0.08))
        for i in range(11):
            x = -1.78 + i * 0.355 + R.uniform(-0.03, 0.03)
            h = R.uniform(0.18, 0.30)
            s.lathe(x, lv, y, [(0.075, 0), (0.10, h)], R.choice(((0.45, 0.46, 0.47), (0.03, 0.05, 0.04), (0.42, 0.18, 0.09), (0.55, 0.55, 0.5))), 0.4)
            c = R.choice(((0.60, 0.03, 0.05), (0.75, 0.55, 0.05), (0.70, 0.30, 0.40), (0.72, 0.70, 0.66), (0.30, 0.10, 0.45), (0.75, 0.28, 0.04)))
            for q in range(26):
                a, rr = R.uniform(0, 6.28), R.uniform(0, 0.17)
                zz = lv + h + R.uniform(0.16, 0.42)
                s.ball(x + rr * math.cos(a), zz, y + rr * 0.6 * math.sin(a), R.uniform(0.018, 0.036), (c[0] * R.uniform(0.7, 1.1), c[1] * R.uniform(0.7, 1.1), c[2]), 0.7, (1, 1, 0.8))
            for q in range(20):
                a, rr = R.uniform(0, 6.28), R.uniform(0.02, 0.16)
                s.box(x + rr * math.cos(a), lv + h - 0.02, y + rr * 0.6 * math.sin(a), R.uniform(0.012, 0.04), R.uniform(0.12, 0.34), 0.003, (0.05, R.uniform(0.12, 0.24), 0.03), 0.6, a, 0, R.uniform(-0.4, 0.4))


def books(s):
    """A bookshop's window: covers to the street on the floor and the first shelf, spines above."""
    R = s.R
    s.floor((0.20, 0.12, 0.07))
    board = s.photo("weathered_brown_planks", 1.1, (0.95, 0.70, 0.50), 0.5)
    pool = list(range(len(goods.BOOKS)))
    R.shuffle(pool)
    cloth = ((0.10, 0.016, 0.014), (0.016, 0.034, 0.070), (0.020, 0.050, 0.030), (0.11, 0.075, 0.030), (0.30, 0.25, 0.17), (0.42, 0.38, 0.30), (0.022, 0.022, 0.024), (0.16, 0.050, 0.018), (0.09, 0.10, 0.11), (0.22, 0.13, 0.06), (0.05, 0.075, 0.085))
    for i, z in enumerate((0.0, 0.40, 0.76, 1.12, 1.48)):
        if i:
            s.dress(s.box(0, z - 0.022, 0.24, 3.9, 0.022, 0.26, (1, 1, 1), 0.5), board)
        x = -1.92
        while x < 1.86:
            if i < 2:
                c = pool.pop(0)
                pool.append(c)
                w, h = R.uniform(0.135, 0.165), 0.0
                h = w * 1.5
                if x + w > 1.93:
                    break
                y, lean, th = (-0.04 + R.uniform(-0.08, 0.05), 0.30, 0.022) if i == 0 else (0.16, 0.16, 0.020)
                f = lambda a, b, e: (x + a, y + b + lean * e, z + e)                                  # noqa: E731
                u0, v0, u1, v1 = goods.uv("b%d" % c)
                leaf = s.mat((0.62, 0.57, 0.46), 0.9)
                n = R.choice((1, 1, 2, 3)) if i == 0 else 1
                for q in reversed(range(n)):                        # a pile of it behind, one a little higher than the next
                    d = q * (th + 0.004)
                    s.raw([f(0, d, 0), f(w, d, 0), f(w, d, h), f(0, d, h), f(0, d + th, 0), f(w, d + th, 0), f(w, d + th, h), f(0, d + th, h)], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)],
                          [((u0, v0), (u1, v0), (u1, v1), (u0, v1)), None, None, None], [s.sheet(0.4), leaf], [0, 1, 1, 1])
                if i == 0 and R.random() < 0.4:
                    s.ticket(R.randrange(28), x + w * 0.5, z, y - 0.05, 0.070)
                x += w + R.uniform(0.02, 0.07)
            else:
                w, h = R.uniform(0.018, 0.050), R.uniform(0.175, 0.28)
                if R.random() < 0.05:
                    x += R.uniform(0.03, 0.10)
                c = tuple(v * R.uniform(0.75, 1.3) for v in R.choice(cloth))
                lean = 0.0 if R.random() < 0.93 else R.uniform(-0.10, 0.10)
                ob = s.box(x + w / 2, z, 0.20 + R.uniform(-0.008, 0.008), w * 0.96, h, 0.16, c, 0.55, 0.0, 0.0025)
                ob.rotation_euler[1] = lean
                gold = R.random() < 0.6
                for q in ((0.80, 0.016), (0.62, 0.05), (0.12, 0.012)):
                    s.box(x + w / 2, z + h * q[0], 0.1165, w * 0.62, h * q[1], 0.0015, (0.55, 0.42, 0.16) if gold else (0.60, 0.58, 0.52), 0.4, bevel=0)
                x += w


def cafe(s):
    R = s.R
    s.floor((0.18, 0.11, 0.07))
    for x in (-1.25, 0.05, 1.3):                                    # tables with their chairs
        s.lathe(x, 0.0, 0.15, [(0.20, 0), (0.19, 0.02), (0.03, 0.04), (0.03, 0.66), (0.33, 0.68), (0.34, 0.70), (0.33, 0.715)], (0.45, 0.28, 0.14), 0.35, 28)
        s.lathe(x + 0.12, 0.715, 0.05, [(0.06, 0), (0.065, 0.006)], (0.75, 0.75, 0.72), 0.2)
        s.lathe(x + 0.12, 0.72, 0.05, [(0.022, 0), (0.038, 0.055)], (0.75, 0.75, 0.72), 0.2)
        s.lathe(x - 0.14, 0.715, 0.12, [(0.025, 0), (0.025, 0.12), (0.012, 0.14)], (0.45, 0.03, 0.02), 0.3)
        s.lathe(x - 0.08, 0.715, 0.16, [(0.02, 0), (0.02, 0.07)], (0.6, 0.6, 0.6), 0.3)
        for q in (-1, 1):
            cx = x + 0.47 * q
            for (lx, ly) in ((-0.17, -0.05), (0.17, -0.05), (-0.17, 0.30), (0.17, 0.30)):
                s.box(cx + lx, 0, ly, 0.03, 0.44, 0.03, (0.10, 0.06, 0.035), 0.4)
            s.box(cx, 0.43, 0.12, 0.40, 0.035, 0.40, (0.36, 0.04, 0.03), 0.5, bevel=0.01)
            for r in range(5):
                s.box(cx + 0.18 * q, 0.46, -0.04 + 0.085 * r, 0.025, 0.42, 0.02, (0.10, 0.06, 0.035), 0.4)
            s.box(cx + 0.18 * q, 0.86, 0.13, 0.035, 0.06, 0.40, (0.10, 0.06, 0.035), 0.4, bevel=0.01)
    s.box(0, 1.42, 0.30, 3.9, 0.012, 0.012, (0.35, 0.27, 0.12), 0.3, metal=0.9)      # half curtains on a brass rail
    for i in range(60):
        x = -1.93 + i * 0.0655
        s.lathe(x, 0.98, 0.30, [(0.034, 0), (0.030, 0.43)], (0.55, 0.50, 0.42) if (i // 3) % 2 else (0.42, 0.06, 0.05), 0.9, 8)


def clothes(s):
    R = s.R
    s.floor((0.36, 0.33, 0.30))
    for i, x in enumerate((-1.45, -0.5, 0.45, 1.4)):                # dressed forms
        c = R.choice(((0.04, 0.05, 0.09), (0.30, 0.05, 0.05), (0.28, 0.24, 0.17), (0.05, 0.10, 0.08), (0.20, 0.20, 0.21)))
        s.lathe(x, 0.0, 0.15, [(0.17, 0), (0.16, 0.02), (0.018, 0.03), (0.018, 0.75)], (0.25, 0.15, 0.08), 0.4)
        if i % 2:
            s.lathe(x, 0.45, 0.15, [(0.30, 0), (0.24, 0.30), (0.15, 0.55), (0.16, 0.62), (0.205, 0.85), (0.20, 0.98), (0.07, 1.05), (0.05, 1.10)], c, 0.85, 24, sy=0.7)
        else:
            s.lathe(x, 0.62, 0.15, [(0.20, 0), (0.185, 0.3), (0.215, 0.62), (0.205, 0.78), (0.07, 0.86), (0.05, 0.92)], c, 0.8, 24, sy=0.62)
            for q in (-1, 1):
                s.lathe(x + 0.225 * q, 0.72, 0.13, [(0.045, 0), (0.06, 0.3), (0.075, 0.62)], c, 0.8, 12, (0, -0.10 * q, 0))
            s.box(x, 0.85, 0.02, 0.10, 0.52, 0.02, (0.72, 0.71, 0.68), 0.8, bevel=0.004)
            s.box(x, 0.86, 0.008, 0.035, 0.44, 0.012, rc(R, 0.1, 0.5), 0.5, bevel=0.004)
            for q in range(3):
                s.ball(x + 0.07, 0.75 + q * 0.09, 0.015, 0.010, (0.02, 0.02, 0.02), 0.3)
        name, grey = ("jersey_melange", 0.242) if i % 2 else ("bi_stretch", 0.493)
        wool = s.photo(name, 0.35, tuple(c), 0.9, 0.2, mono=grey)
        for ob in list(bpy.data.objects):                             # what is that colour is that cloth
            if ob.type == 'MESH' and ob.data.materials and ob.data.materials[0] == s.mats.get((tuple(round(q, 3) for q in c), 0.85 if i % 2 else 0.8, 0.0)):
                s.dress(ob, wool)
        s.ball(x, 1.60 if i % 2 else 1.58, 0.15, 0.03, (0.30, 0.18, 0.09), 0.4)
        s.text_card(x + 0.26, 0.0, -0.12, 0.13, 0.09, (0.82, 0.80, 0.72), 3)
    for i in range(7):                                              # folded shirts and rolls of cloth on the floor
        x = -0.98 + i * 0.15 + (0.95 if i > 3 else 0)
        for q in range(R.randint(2, 5)):
            s.box(x, q * 0.035, -0.02, 0.22, 0.033, 0.28, rc(R, 0.15, 0.7), 0.9, R.uniform(-0.05, 0.05), 0.012)


def antiques(s):
    R = s.R
    s.floor((0.22, 0.10, 0.07))
    wood = ((0.13, 0.05, 0.02), (0.22, 0.10, 0.04), (0.08, 0.035, 0.018))
    s.box(-1.35, 0.0, 0.25, 0.95, 0.78, 0.42, wood[0], 0.3, bevel=0.01)            # a chest of drawers
    for q in range(3):
        s.box(-1.35, 0.05 + q * 0.24, 0.035, 0.87, 0.21, 0.02, wood[1], 0.3, bevel=0.006)
        for k in (-0.25, 0.25):
            s.ball(-1.35 + k, 0.155 + q * 0.24, 0.015, 0.018, (0.5, 0.36, 0.12), 0.25)
    s.box(-1.35, 0.80, 0.30, 0.34, 0.42, 0.18, wood[2], 0.3, bevel=0.02)           # a mantel clock
    s.lathe(-1.35, 1.03, 0.205, [(0.10, 0), (0.10, 0.012)], (0.8, 0.78, 0.68), 0.4, 28, (math.pi / 2, 0, 0))
    s.box(-1.35, 1.03, 0.188, 0.008, 0.07, 0.004, (0.02, 0.02, 0.02), 0.5, bevel=0)
    s.box(-1.33, 1.03, 0.188, 0.05, 0.008, 0.004, (0.02, 0.02, 0.02), 0.5, bevel=0)
    for (x, z) in ((-0.55, 0.0), (0.2, 0.0)):                       # chairs
        c = R.choice(wood)
        for (lx, ly) in ((-0.2, -0.1), (0.2, -0.1), (-0.2, 0.28), (0.2, 0.28)):
            s.lathe(x + lx, z, 0.1 + ly, [(0.016, 0), (0.024, 0.2), (0.016, 0.42)], c, 0.35, 10)
        s.box(x, z + 0.42, 0.2, 0.46, 0.05, 0.44, (0.30, 0.05, 0.07), 0.8, bevel=0.02)
        for q in range(5):
            s.box(x - 0.17 + q * 0.085, z + 0.46, 0.39, 0.018, 0.44, 0.018, c, 0.35)
        s.box(x, z + 0.88, 0.39, 0.46, 0.09, 0.03, c, 0.35, bevel=0.02)
    s.lathe(0.85, 0.0, 0.15, [(0.16, 0), (0.15, 0.02), (0.02, 0.05), (0.02, 1.25)], (0.45, 0.33, 0.12), 0.3, metal=0.7)
    s.lathe(0.85, 1.22, 0.15, [(0.24, 0), (0.12, 0.26)], (0.66, 0.55, 0.38), 0.9, 24)
    for i in range(16):                                             # china, brass, boxes
        x, z = 1.1 + R.uniform(0, 0.8), 0.0
        if i < 6:
            s.lathe(x, z, R.uniform(-0.15, 0.2), [(0.04, 0), (0.07, 0.08), (0.05, 0.17), (0.035, 0.2), (0.05, 0.24)], R.choice(((0.7, 0.7, 0.66), (0.05, 0.12, 0.35), (0.45, 0.30, 0.10), (0.3, 0.05, 0.05))), 0.2)
        else:
            s.box(x, z, R.uniform(-0.15, 0.2), R.uniform(0.08, 0.2), R.uniform(0.05, 0.14), 0.12, R.choice(wood), 0.4, R.uniform(-0.6, 0.6))
    for (x, z, w, h) in ((-0.2, 1.05, 0.62, 0.48), (0.62, 1.28, 0.36, 0.44), (1.45, 1.0, 0.7, 0.55)):       # frames
        s.box(x, z, 0.38, w, h, 0.03, (0.42, 0.29, 0.09), 0.35, bevel=0.012)
        s.box(x, z + 0.05, 0.362, w - 0.1, h - 0.1, 0.012, R.choice(((0.16, 0.20, 0.16), (0.24, 0.20, 0.13), (0.10, 0.14, 0.20))), 0.6, bevel=0)


def electrical(s):
    R = s.R
    s.floor((0.12, 0.12, 0.13))
    for i, z in enumerate((0.0, 0.62, 1.2)):
        if i:
            s.shelf(z, 0.22, 0.42, (0.10, 0.10, 0.11))
        x = -1.9
        while x < 1.7:
            k = R.random()
            if k < 0.45:                                            # old sets
                w, h = R.uniform(0.42, 0.58), R.uniform(0.34, 0.46)
                s.box(x + w / 2, z, 0.22, w, h, 0.34, R.choice(((0.15, 0.07, 0.03), (0.03, 0.03, 0.035), (0.35, 0.35, 0.36))), 0.4, bevel=0.015)
                s.box(x + w * 0.42, z + h * 0.12, 0.048, w * 0.70, h * 0.74, 0.02, (0.035, 0.045, 0.04), 0.08, bevel=0.03)
                for q in range(3):
                    s.lathe(x + w * 0.89, z + h * (0.75 - 0.2 * q), 0.05, [(0.022, 0), (0.018, 0.02)], (0.5, 0.5, 0.5), 0.3, 14, (math.pi / 2, 0, 0))
                x += w + 0.05
            elif k < 0.8:                                           # radios
                w, h = R.uniform(0.24, 0.40), R.uniform(0.16, 0.24)
                s.box(x + w / 2, z, 0.12, w, h, 0.12, R.choice(((0.28, 0.12, 0.05), (0.45, 0.40, 0.28), (0.04, 0.10, 0.09), (0.03, 0.03, 0.03))), 0.35, bevel=0.015)
                s.box(x + w * 0.35, z + h * 0.15, 0.056, w * 0.55, h * 0.68, 0.012, (0.10, 0.08, 0.05), 0.9, bevel=0.004)
                s.lathe(x + w * 0.82, z + h * 0.45, 0.055, [(0.035, 0), (0.03, 0.02)], (0.6, 0.55, 0.4), 0.3, 18, (math.pi / 2, 0, 0))
                x += w + 0.05
            else:
                for q in range(R.randint(2, 6)):
                    s.box(x + 0.09, z + q * 0.045, 0.1, 0.17, 0.043, 0.17, rc(R, 0.1, 0.5), 0.6, R.uniform(-0.1, 0.1))
                x += 0.24


def news(s):
    """The newsagent's window: four shelves of magazines (td_front_covers.py), two and three of a kind side by side, sweets and cards below."""
    R = s.R
    s.floor((0.4, 0.4, 0.38))
    m = bpy.data.materials.new("covers")
    m.use_nodes = True
    nt, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(OUT, "T_Front_Covers.png"))
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.38
    pool = list(range(kit.covers.MAGS))
    R.shuffle(pool)
    for i, z in enumerate((0.0, 0.30, 0.62, 0.94, 1.26, 1.56)):
        if i:
            s.shelf(z, 0.16 + 0.03 * i, 0.12, (0.55, 0.55, 0.54))
            s.box(0, z - 0.024, 0.16 + 0.03 * i - 0.064, 3.9, 0.045 if i > 1 else 0.026, 0.004, (0.42, 0.42, 0.41), 0.4, bevel=0)       # the lip that holds them
        x = -1.92
        while x < 1.8:
            if i > 1:
                c, w, h = pool.pop(0), 0.21, 0.28
                pool.append(c)
                if x + w > 1.95:
                    break
                u0, v0, u1, v1 = kit.covers.cover_uv(c)
                n = R.choice((1, 1, 2)) if x + w + 0.05 < 1.95 else 1
                for q in range(n):                                  # a second copy sticks out from behind the first
                    dx, y, lean, turn = 0.05 * q, 0.085 + 0.03 * i + 0.006 * q, 0.13, R.uniform(-0.012, 0.012)
                    me = bpy.data.meshes.new("d")
                    me.from_pydata([(x + dx, y, z + 0.002), (x + dx + w, y, z + 0.002), (x + dx + w + turn * h, y + lean * h, z + h), (x + dx + turn * h, y + lean * h, z + h)], [], [(0, 1, 2, 3)])
                    uv = me.uv_layers.new(name="UVMap")
                    for k, c2 in enumerate(((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                        uv.uv[k].vector = c2
                    me.materials.append(m)
                    bpy.context.scene.collection.objects.link(bpy.data.objects.new("d", me))
                x += w + 0.05 * (n - 1) + 0.008
            else:
                w, h = R.uniform(0.07, 0.12), R.uniform(0.09, 0.22)
                c = rc(R, 0.25, 0.8)
                y = 0.12 + 0.03 * i
                n = R.choice((1, 2, 2, 3))
                for q in range(n):                                  # packets and boxes, a few of each
                    if x > 1.82:
                        break
                    s.box(x + w / 2, z, y, w * 0.96, h, 0.07, c, 0.35)
                    s.box(x + w / 2, z + h * 0.52, y - 0.037, w * 0.8, h * 0.22, 0.004, (0.8, 0.8, 0.76), 0.5, bevel=0)
                    s.box(x + w / 2, z + h * 0.18, y - 0.037, w * 0.62, h * 0.20, 0.004, tuple(min(1.0, v * 1.7 + 0.08) for v in c), 0.5, bevel=0)
                    x += w + 0.004
                x += R.uniform(0.0, 0.02)


def greengrocer(s):
    R = s.R
    s.floor((0.25, 0.19, 0.12))
    fruit = (((0.45, 0.03, 0.02), 0.038), ((0.22, 0.38, 0.05), 0.038), ((0.72, 0.28, 0.02), 0.040), ((0.72, 0.58, 0.05), 0.036), ((0.30, 0.17, 0.08), 0.034), ((0.14, 0.02, 0.08), 0.026),
             ((0.55, 0.05, 0.03), 0.034), ((0.08, 0.20, 0.03), 0.07), ((0.68, 0.52, 0.25), 0.036))
    for lv, y, n in ((0.0, -0.18, 7), (0.26, 0.08, 7), (0.52, 0.32, 7)):
        for i in range(n):
            x = -1.68 + i * 0.56
            for q in (-1, 1):                                       # a slatted crate, tipped to the street
                s.box(x, lv + 0.06 * (q + 1), y - 0.13, 0.52, 0.05, 0.012, (0.48, 0.34, 0.18), 0.8)
            s.box(x, lv, y + 0.02, 0.52, 0.10, 0.26, (0.40, 0.28, 0.15), 0.8)
            c, r = fruit[(i * 2 + int(lv * 10)) % len(fruit)]
            for q in range(int(90 * (0.038 / r) ** 2)):
                s.ball(x + R.uniform(-0.22, 0.22), lv + 0.13 + R.uniform(0, 0.05), y + R.uniform(-0.10, 0.12), r * R.uniform(0.9, 1.1), tuple(v * R.uniform(0.75, 1.15) for v in c), 0.35)
            s.text_card(x + 0.1, lv + 0.17, y - 0.12, 0.13, 0.10, (0.85, 0.84, 0.78), 2, (0.02, 0.02, 0.03))
    for i in range(24):
        n = R.choice(("jam", "honey", "chutney"))
        s.tub(n, -1.85 + i * 0.16, 1.05, 0.34, R.uniform(0.12, 0.15), 0.040, {"jam": (0.10, 0.008, 0.02), "honey": (0.50, 0.22, 0.02), "chutney": (0.16, 0.05, 0.02)}[n], R.choice(((0.55, 0.42, 0.12), (0.45, 0.03, 0.03), (0.70, 0.70, 0.68))))
        s.tub(n, -1.77 + i * 0.16, 1.05, 0.38, R.uniform(0.12, 0.15), 0.040, {"jam": (0.10, 0.008, 0.02), "honey": (0.50, 0.22, 0.02), "chutney": (0.16, 0.05, 0.02)}[n], (0.55, 0.42, 0.12))
    s.shelf(1.05, 0.34, 0.2)


def empty(s):
    R = s.R
    s.floor((0.24, 0.22, 0.19))
    for (x, rot) in ((-0.9, 0.0), (-0.62, 0.0)):                    # a step ladder, a chair on its side, a bucket, letters on the floor
        s.box(x, 0.0, 0.2, 0.03, 1.45, 0.05, (0.42, 0.30, 0.16), 0.7, 0, 0.004, -0.12)
        s.box(x, 0.0, 0.42, 0.03, 1.40, 0.04, (0.42, 0.30, 0.16), 0.7, 0, 0.004, 0.10)
    for q in range(5):
        s.box(-0.76, 0.22 + q * 0.26, 0.19 - 0.030 * q * 0.9, 0.28, 0.022, 0.09, (0.42, 0.30, 0.16), 0.7)
    s.lathe(0.35, 0, 0.1, [(0.10, 0), (0.135, 0.24)], (0.45, 0.46, 0.47), 0.5)
    for q in range(14):
        s.box(R.uniform(0.6, 1.8), 0.002 + 0.002 * q, R.uniform(-0.25, 0.3), 0.21, 0.002, 0.11, R.choice(((0.75, 0.74, 0.70), (0.6, 0.45, 0.28))), 0.9, R.uniform(0, 3), 0)
    s.box(1.35, 0.0, 0.33, 0.5, 0.34, 0.3, (0.42, 0.30, 0.17), 0.9, 0.2)
    s.box(-1.6, 0.0, 0.34, 0.4, 0.5, 0.02, (0.6, 0.58, 0.52), 0.9, 0.1)


def main():
    build = dict(bakery=bakery, hardware=hardware, barber=barber, keys=keys, pharmacy=pharmacy, laundry=laundry, butcher=butcher, florist=florist, books=books, cafe=cafe,
                 clothes=clothes, antiques=antiques, electrical=electrical, news=news, greengrocer=greengrocer, empty=empty)
    import numpy as np
    sheet = np.zeros((4 * CELL[1], 4 * CELL[0], 4), np.float32)
    only = [a for a in sys.argv if a in build] or list(kit.DISPLAYS)
    tmp = os.path.join(kit.BASE, "review", "fronts_displays")
    os.makedirs(tmp, exist_ok=True)
    for i, name in enumerate(kit.DISPLAYS):
        path = os.path.join(tmp, name + ".png")
        if name in only:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sc = bpy.context.scene
            sc.render.engine = 'CYCLES'
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = 'OPTIX'
                prefs.get_devices()
                for dv in prefs.devices:
                    dv.use = dv.type == 'OPTIX'
                sc.cycles.device = 'GPU'
            except Exception as e:  # noqa
                print("[displays] on the CPU:", e)
            sc.cycles.samples = int(os.environ.get("TD_SAMPLES", "64"))
            sc.cycles.use_denoising = True
            sc.render.film_transparent = True
            sc.render.resolution_x, sc.render.resolution_y = CELL if name != "news" else (4096, 2048)       # its covers are read from the pavement
            sc.view_settings.view_transform = 'Standard'
            sc.render.image_settings.file_format = 'PNG'
            sc.render.image_settings.color_mode = 'RGBA'
            w = bpy.data.worlds.new("w")
            sc.world = w
            w.use_nodes = True
            w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.97, 1.0, 1)
            w.node_tree.nodes["Background"].inputs[1].default_value = 0.40
            la = bpy.data.lights.new("l", 'AREA')
            la.energy, la.shape, la.size, la.size_y = 62.0, 'RECTANGLE', 3.8, 0.7
            lo = bpy.data.objects.new("l", la)
            lo.location = (0.0, -1.0, 2.7)
            lo.rotation_euler = (math.radians(28), 0, 0)
            sc.collection.objects.link(lo)
            cd = bpy.data.cameras.new("c")
            cd.type, cd.ortho_scale = 'ORTHO', 4.0
            co = bpy.data.objects.new("c", cd)
            co.location, co.rotation_euler = (0.0, -6.0, 1.42), (math.radians(86.0), 0, 0)
            sc.collection.objects.link(co)
            sc.camera = co
            build[name](Scene(700 + i))
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print("[displays]", name, len(sc.objects), "objects")
            if name == "news":                                       # as large as it was rendered, for M_Front_Glass; a quarter of that for the sheet
                import shutil
                shutil.copyfile(path, os.path.join(OUT, "T_Front_DisplayNews.png"))
        if os.path.exists(path):
            im = bpy.data.images.load(path)
            if im.size[0] != CELL[0]:
                im.scale(*CELL)
            a = np.array(im.pixels[:], np.float32).reshape(CELL[1], CELL[0], 4)
            c, r = i % 4, i // 4
            y0 = (3 - r) * CELL[1]
            sheet[y0:y0 + CELL[1], c * CELL[0]:(c + 1) * CELL[0]] = a
            bpy.data.images.remove(im)
    im = bpy.data.images.new("sheet", 4 * CELL[0], 4 * CELL[1], alpha=True)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = os.path.join(OUT, "T_Front_Displays.png")
    im.file_format = 'PNG'
    if len(only) > 1 or "news" not in only:
        im.save()
    print("[displays] done")


main()
