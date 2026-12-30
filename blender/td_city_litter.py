# THE DROP - Low Bank's litter (the street's realism pass): what collects in the gutters by the gullies and round the bins.
#   blender -b --factory-startup -P blender/td_city_litter.py   ->  export/city/SM_City_Litter*.fbx
# Four small pieces, each lying as it came to rest, origin under its middle on the ground:
#   SM_City_LitterCan     a drinks can trodden flat in the middle, 12 cm long, its neck, lid and foot bare metal (M_City_LitterCan)
#   SM_City_LitterCup     a paper coffee cup on its side, squashed, its plastic lid beside it (M_City_LitterCup)
#   SM_City_LitterPaper   a newspaper gone limp in the wet, one corner turned over, a loose page slid out of it (M_City_LitterPaper)
#   SM_City_LitterPacket  a crisp packet, torn open at one end, 13 x 17 cm (M_City_LitterFoil)
# Their print is drawn in the materials (unreal/Python/td_ue_city_litter.py) from UV0: what is not printed on the outside lies in other
# squares of it (u + 2: ends, inside or back; u + 4: the cup's lid). Vertex colour: red bare (metal, unprinted paper, the sealed ends of the
# packet), green worn along the creases, blue dark (the inside of the cup, the can's mouth).
# Seeded; prints @@JSON@@ with each piece's size and triangles. Until Dec 22 the can was a plain cylinder, and inside out.
import json
import math
import os
import random

import bpy
from mathutils import Matrix, Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city")
SEED = 2411


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.c = [], [], [], []

    def grid(self, rows, wrap=False):
        """rows of (point, (u, v), (r, g, b)); wrap: the rows are rings. Faces look to the left of a row, seen along the rows' order."""
        n = len(rows[0])
        base = len(self.v)
        for row in rows:
            for p, uv, c in row:
                self.v.append(Vector(p))
                self.uv.append(uv)
                self.c.append((c[0], c[1], c[2], 1.0))
        for i in range(len(rows) - 1):
            for j in range(n - 1):
                a, b = base + i * n + j, base + (i + 1) * n + j
                self.f.append((a, a + 1, b + 1, b))

    def map(self, fn, start=0):
        for i in range(start, len(self.v)):
            self.v[i] = Vector(fn(self.v[i]))

    def finish(self, name, material, angle):
        low = min(p.z for p in self.v)
        mx, my = (min(p.x for p in self.v) + max(p.x for p in self.v)) / 2, (min(p.y for p in self.v) + max(p.y for p in self.v)) / 2
        me = bpy.data.meshes.new(name)
        me.from_pydata([(p.x - mx, p.y - my, p.z - low) for p in self.v], [], self.f)
        me.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
        uv = me.uv_layers.new(name="UV0")
        col = me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER')
        for loop in me.loops:
            uv.data[loop.index].uv = self.uv[loop.vertex_index]
            col.data[loop.index].color_srgb = self.c[loop.vertex_index]
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        # rings close and squares of the print meet: one vertex there, its corners keep their own print
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=0.00002)
        bpy.ops.mesh.dissolve_degenerate(threshold=0.00001)
        bpy.ops.object.mode_set(mode='OBJECT')
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(angle))
        ob.select_set(False)
        return ob


def rings(prof, n, axis_uv):
    """A turned shape along +X: prof is [(x, radius, colour, uv square)]; axis_uv(x, a, r, square) gives the print."""
    rows = []
    for x, r, c, sq in prof:
        rows.append([((x, r * math.cos(a), r * math.sin(a)), axis_uv(x, a, r, sq), c) for a in (2 * math.pi * k / n for k in range(n + 1))])
    return rows


def bump(x, at, width):
    return math.exp(-((x - at) / width) ** 2)


def can(rng):
    M, bare, print_ = Mesh(), (1.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    foot = [(0.0100, 0.0), (0.0086, 0.010), (0.0042, 0.0182), (0.0006, 0.0225), (0.0, 0.0238), (0.0010, 0.0252), (0.0050, 0.0290), (0.0100, 0.0322), (0.0128, 0.0330)]
    body = [(0.0128 + 0.0872 * i / 17, 0.0330) for i in range(18)]
    neck = [(0.1000, 0.0330), (0.1050, 0.0302), (0.1090, 0.0276), (0.1122, 0.0268), (0.1140, 0.0274), (0.1152, 0.0268), (0.1147, 0.0258), (0.1118, 0.0252), (0.1118, 0.0)]

    def uv(x, a, r, sq):
        return (a / (2 * math.pi), (x - 0.0128) / 0.0872) if sq == 0 else (sq + 0.5 + r * math.cos(a) / 0.066, 0.5 + r * math.sin(a) / 0.066)
    for part, c, sq in ((foot, bare, 2), (body, print_, 0), (neck, bare, 3)):
        M.grid(rings([(x, r, c, sq) for x, r in part], 28, uv))

    def tread(p):
        x, y, z = p
        press = bump(x, 0.054 + 0.12 * y, 0.030)
        flat = 1.0 - 0.64 * press
        fold = bump(x, 0.047 + 0.35 * y, 0.0050) + 0.8 * bump(x, 0.069 - 0.28 * y, 0.0045)
        top = max(0.0, z / 0.033)
        n = noise.noise(Vector((x * 70.0, y * 70.0, z * 70.0)))
        nz = z * flat - 0.033 * (1.0 - flat) * 0.70 - 0.0052 * fold * top + 0.0016 * n * press
        ny = y * (1.0 + 0.42 * (1.0 - flat)) + 0.0020 * noise.noise(Vector((x * 55.0, 3.1, z * 40.0))) * press
        t = 0.10 * (x - 0.054) / 0.06                        # the ends tip up a little where the foot came down
        return x - 0.05 * nz * math.copysign(1.0, x - 0.054) * press, ny, nz + abs(t) * 0.022 * press
    for i, p in enumerate(M.v):
        x, y, z = p
        w = max(bump(x, 0.047 + 0.35 * y, 0.004), bump(x, 0.069 - 0.28 * y, 0.004)) * max(0.0, 0.3 + z / 0.04)
        M.c[i] = (M.c[i][0], min(1.0, w), 0.0, 1.0)
    M.map(tread)
    return M.finish("SM_City_LitterCan", "M_City_LitterCan", 42)


def cup(rng):
    M, H, P, bare = Mesh(), 0.092, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)
    R = lambda x: 0.0275 + (0.0400 - 0.0275) * x / H                  # noqa: E731
    dark = lambda x: (1.0, 0.0, max(0.0, 0.85 - x / H))               # noqa: E731
    outside = [(H * i / 11, R(H * i / 11)) for i in range(12)]
    roll = [(H, R(H)), (0.0926, 0.0409), (0.0940, 0.0414), (0.0951, 0.0408), (0.0951, 0.0399), (0.0941, 0.0394), (0.0925, 0.0393)]
    inside = [(0.0925, 0.0393)] + [(H * i / 8, R(H * i / 8) - 0.0007) for i in range(8, 0, -1)] + [(0.0062, R(0.0062) - 0.0007)]
    base = [(0.0050, 0.0), (0.0050, 0.0262), (0.0, 0.0262), (0.0, 0.0275)]

    def uv(x, a, r, sq):
        return (sq + a / (2 * math.pi), x / H) if sq != 3 else (3.5 + r * math.cos(a) / 0.08, 0.5 + r * math.sin(a) / 0.08)
    for part, c, sq in ((base, lambda x: bare, 3), (outside, lambda x: P, 0), (roll, lambda x: bare, 2), (inside, dark, 2)):
        M.grid(rings([(x, r, c(x), sq) for x, r in part], 28, uv))
    M.grid(rings([(0.0062, R(0.0062) - 0.0007, dark(0.0), 3), (0.0062, 0.0, dark(0.0), 3)], 28, uv))

    def squash(p):
        x, y, z = p
        k = 0.60 + 0.28 * bump(x, 0.0, 0.022)
        nz, ny = z * k, y * (1.0 + 0.45 * (1.0 - k))
        if z > 0:
            nz -= 0.013 * bump(x, 0.060, 0.016) * bump(y, 0.004, 0.017)
        nz += 0.0012 * noise.noise(Vector((x * 60.0, y * 60.0, z * 60.0)))
        return x, ny, nz
    M.map(squash)
    lean = math.atan2(0.0409 * 0.60 - 0.0275 * 0.88, H)
    T = Matrix.Rotation(-lean, 3, 'Y')
    M.map(lambda p: T @ p)
    low = min(p.z for p in M.v)
    M.map(lambda p: (p.x, p.y, p.z - low))
    # the lid, flat beside it
    n0 = len(M.v)
    lid = [(0.0, 0.0420), (0.0032, 0.0424), (0.0050, 0.0412), (0.0066, 0.0378), (0.0108, 0.0366), (0.0112, 0.0342), (0.0090, 0.0322), (0.0086, 0.0)]
    M.grid(rings([(x, r, (0.0, 0.0, 0.0), 4) for x, r in lid], 28, lambda x, a, r, sq: (4.5 + r * math.cos(a) / 0.09, 0.5 + r * math.sin(a) / 0.09)))
    L = Matrix.Translation((0.075, 0.093, 0.0)) @ Matrix.Rotation(math.radians(5.0), 4, 'X') @ Matrix.Rotation(math.radians(-90.0), 4, 'Y')
    M.map(lambda p: L @ p, n0)
    lo = min(p.z for p in M.v[n0:])
    M.map(lambda p: (p.x, p.y, p.z - lo), n0)
    return M.finish("SM_City_LitterCup", "M_City_LitterCup", 38)


def sheet(M, w, h, n, m, sq, z0, limp, dog=None, seed=0.0, turn=0.0, at=(0.0, 0.0)):
    """One sheet of paper: limp is how far it stands off the ground (m); dog: how much of its corner is turned over."""
    rows, c, s = [], math.cos(turn), math.sin(turn)
    for i in range(n + 1):
        row = []
        for j in range(m + 1):
            a, b = (i / n - 0.5) * w, (j / m - 0.5) * h
            q = Vector((a * 13.0 + seed, b * 13.0, seed * 1.7))
            ridge = 1.0 - abs(noise.noise(q)) * 2.0
            fine = noise.noise(q * 2.7)
            edge = max(abs(a) / (w / 2), abs(b) / (h / 2)) ** 6
            z = z0 + limp * (0.55 * max(0.0, ridge) ** 3 + 0.25 * max(0.0, fine) + 0.35 * edge * (0.5 + 0.5 * noise.noise(q * 0.8)))
            x, y = a, b
            if dog:
                d = (a + b) / math.sqrt(2.0) - ((w + h) / 2 / math.sqrt(2.0) - dog)
                if d > 0.0:
                    rho = 0.0045
                    th = min(d / rho, math.pi)
                    back = max(0.0, d - math.pi * rho)
                    move = rho * math.sin(th) - back - d
                    x, y = x + move / math.sqrt(2.0), y + move / math.sqrt(2.0)
                    z += rho * (1.0 - math.cos(th)) + 0.02 * back
            row.append(((at[0] + x * c - y * s, at[1] + x * s + y * c, z), (sq + i / n, j / m), (0.0, max(0.0, ridge) ** 4, 0.0)))
        rows.append(row)
    M.grid(rows[::-1])                                         # its first page up


def paper(rng):
    M = Mesh()
    sheet(M, 0.290, 0.370, 14, 18, 0, 0.0004, 0.006, seed=5.3, turn=0.42, at=(0.105, -0.075))
    sheet(M, 0.290, 0.370, 12, 16, 2, 0.0040, 0.003, seed=1.1, turn=0.03, at=(0.004, 0.003))
    sheet(M, 0.288, 0.368, 24, 30, 0, 0.0068, 0.015, dog=0.085, seed=9.2)
    return M.finish("SM_City_LitterPaper", "M_City_LitterPaper", 80)


def packet(rng):
    M, W, H, n, m = Mesh(), 0.130, 0.172, 20, 26
    for side in (1, -1):
        rows = []
        for i in range(n + 1):
            row = []
            for j in range(m + 1):
                u, v = i / n, j / m
                a, b = (u - 0.5) * W, (v - 0.5) * H
                across = 1.0 - (2 * u - 1) ** 2
                shut, mouth = min(1.0, v / 0.30), 0.55 + 0.45 * (1.0 - v)      # sealed at v = 0, torn open at v = 1
                puff = 0.017 * math.sqrt(max(0.0, across)) * math.sin(0.5 * math.pi * shut) ** 0.8 * mouth * (1.0 + 0.9 * noise.noise(Vector((a * 9.0, b * 9.0, 4.4))))
                q = Vector((a * 26.0, b * 26.0, side * 3.0))
                crease = (0.42 - abs(noise.noise(q)) ** 0.7) * 0.0135 * across * shut + noise.noise(q * 2.3) * 0.0032 * across * shut
                fan = 0.0016 * math.sin(u * 47.0 + 3.0 * noise.noise(Vector((u * 5.0, 1.7, side)))) * bump(v, 0.10, 0.09)
                z = side * puff * (1.0 if side > 0 else 0.55) + crease * (1.0 if side > 0 else 0.4) + fan
                if j == 0:
                    b -= 0.0014 * (i % 2)
                if j == m:
                    b -= 0.006 * (0.5 + 0.5 * noise.noise(Vector((u * 6.0, 9.0, side))))
                seal = 1.0 if v < 0.055 else 0.0
                bend = 0.012 * bump(b, 0.03, 0.05)
                row.append(((a * (1.0 - 0.10 * across * shut), b, z + bend), (u + (0 if side > 0 else 2), v), (seal, max(0.0, 0.5 - abs(noise.noise(q))) * 1.6, 0.0)))
            rows.append(row)
        M.grid(rows if side < 0 else rows[::-1])
    return M.finish("SM_City_LitterPacket", "M_City_LitterFoil", 50)


def volume(ob):
    """Of a closed piece, positive if its faces look outwards."""
    me = ob.data
    me.calc_loop_triangles()
    return sum((me.vertices[t.vertices[0]].co).dot(me.vertices[t.vertices[1]].co.cross(me.vertices[t.vertices[2]].co)) / 6.0 for t in me.loop_triangles)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    rng = random.Random(SEED)
    obs = [can(rng), cup(rng), paper(rng), packet(rng)]
    os.makedirs(OUT, exist_ok=True)
    info = {}
    for ob in obs:
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ob.name + ".fbx"), use_selection=True, object_types={'MESH'},
                                 apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                                 mesh_smooth_type='OFF', use_triangles=True, use_tspace=False, add_leaf_bones=False, colors_type='SRGB',
                                 bake_anim=False)
        info[ob.name] = {"dims": [round(d, 3) for d in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons), "cm3": round(volume(ob) * 1e6, 1)}
    print("@@JSON@@" + json.dumps(info))
    return obs


if __name__ == "__main__":
    main()
