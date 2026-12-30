"""THE DROP - the things of mission 3.4: Moss's drone with the light he has strapped on it, one of its rotors, and the mat that Lena left at the end of her map.

  python3 blender/cathedral34/td_cathedral34_things.py        writes export/cathedral34; unreal/Python/td_ue_cathedral34_things.py brings them into the engine

Metres, x forward, z up. The drone's origin is the middle of its body.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_CATHEDRAL34_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cathedral34")))

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

os.makedirs(OUT, exist_ok=True)


class Thing:
    def __init__(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name, self.parts = name, []

    def add(self, bm, mat, bevel=0.0, segments=2, at=None, smooth=True):
        me = bpy.data.meshes.new("p")
        if at is not None:
            bmesh.ops.transform(bm, matrix=at, verts=bm.verts)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("p", me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        for p in me.polygons:
            p.use_smooth = smooth
        if bevel:
            m = ob.modifiers.new("b", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, "ANGLE", math.radians(32)
        m = ob.modifiers.new("w", "WEIGHTED_NORMAL")
        m.keep_sharp = True
        self.parts.append(ob)
        return ob

    def box(self, size, at, mat, bevel=0.002, turn=None, taper=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if taper:
            for v in bm.verts:
                if v.co.z > 0:
                    v.co.x *= taper[0]
                    v.co.y *= taper[1]
        return self.add(bm, mat, bevel, at=Matrix.Translation(at) @ (turn or Matrix.Identity(4)))

    def rod(self, a, b, r, mat, r2=None, n=16, bevel=0.0):
        a, b = Vector(a), Vector(b)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length)
        return self.add(bm, mat, bevel, at=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())

    def write(self):
        dg = bpy.context.evaluated_depsgraph_get()
        out = bpy.data.objects
        done = []
        for ob in self.parts:
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            o = out.new("q", me)
            o.matrix_world = ob.matrix_world
            bpy.context.scene.collection.objects.link(o)
            done.append(o)
        for ob in self.parts:
            out.remove(ob)
        with bpy.context.temp_override(active_object=done[0], object=done[0], selected_objects=done, selected_editable_objects=done):
            bpy.ops.object.join()
        ob = done[0]
        ob.name = ob.data.name = self.name
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        own = len(bm.loops.layers.uv) > 0
        uv = bm.loops.layers.uv[0] if own else bm.loops.layers.uv.new("UVMap")
        for f in () if own else bm.faces:                                           # a box laid round it, a metre to the tile
            n = [abs(c) for c in f.normal]
            i, j = ((1, 2), (0, 2), (0, 1))[n.index(max(n))]
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co[i], loop.vert.co[j])
        bm.to_mesh(ob.data)
        bm.free()
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, self.name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
        V = np.array([v.co for v in ob.data.vertices])
        print("%s: %d triangles, %s, from %s to %s m" % (self.name, len(ob.data.polygons), [m.name for m in ob.data.materials], V.min(0).round(3), V.max(0).round(3)), flush=True)
        if os.environ.get("TD_CATHEDRAL34_KEEP"):
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ["TD_CATHEDRAL34_KEEP"], self.name + ".blend"))


MOTORS = [(sx * 0.098, sy * 0.112, 0.022) for sx in (1, -1) for sy in (1, -1)]


def drone():
    t = Thing("SM_Cathedral34_Drone")
    # the body: a lower and an upper shell with a seam between them, a battery in its back
    t.box((0.172, 0.080, 0.026), (0.0, 0.0, -0.010), "Shell", 0.007, taper=None)
    t.box((0.160, 0.074, 0.024), (-0.004, 0.0, 0.0145), "Shell", 0.008, taper=(0.86, 0.80))
    t.box((0.060, 0.052, 0.034), (-0.066, 0.0, 0.004), "Dark", 0.004)
    t.box((0.004, 0.030, 0.006), (-0.0975, 0.0, 0.006), "Light", 0.001)
    for i in range(5):                                               # vents
        t.box((0.0025, 0.030, 0.003), (0.010 + 0.008 * i, 0.0, 0.0265), "Dark", 0.0005)
    # the camera hangs in a yoke under its nose
    t.box((0.010, 0.034, 0.030), (0.079, 0.0, -0.028), "Dark", 0.002)
    t.box((0.026, 0.024, 0.022), (0.092, 0.0, -0.034), "Dark", 0.004)
    t.rod((0.104, 0.0, -0.034), (0.111, 0.0, -0.034), 0.0082, "Metal", bevel=0.0008, n=24)
    t.rod((0.1095, 0.0, -0.034), (0.1115, 0.0, -0.034), 0.0062, "Glass", n=24)
    for y in (-0.024, 0.024):                                        # its two eyes in front
        t.rod((0.083, y, -0.002), (0.0885, y, -0.002), 0.0052, "Glass", n=16)
    for x, y, z in MOTORS:                                           # arms, motors, feet
        s = 1 if y > 0 else -1
        t.box((0.022, 0.092, 0.011), (x * 0.82, s * 0.072, 0.006), "Shell", 0.003, turn=Matrix.Rotation(math.radians(-11.0 * s * (1 if x > 0 else -1)), 4, "Z"))
        t.rod((x, y, 0.000), (x, y, 0.014), 0.0135, "Shell", n=24, bevel=0.0015)
        t.rod((x, y, 0.014), (x, y, 0.026), 0.0125, "Metal", n=24, bevel=0.0012)
        t.rod((x, y, 0.026), (x, y, 0.031), 0.0030, "Metal", n=12)
        t.rod((x, y, -0.030 if x > 0 else -0.026), (x, y, 0.002), 0.0032, "Dark", r2=0.0055, n=12)
        t.rod((x, y, 0.0005), (x, y, 0.0035), 0.0142, "Light" if x < 0 else "Red", n=24)
    # and what Moss has put on: a bar of six lamps on its back, two bands of tape round everything, a lead, a tie with its end left long
    t.box((0.030, 0.108, 0.016), (0.026, 0.0, 0.038), "Metal", 0.0015)
    for i in range(9):
        t.box((0.030, 0.0016, 0.006), (0.026, -0.048 + 0.012 * i, 0.049), "Metal", 0.0003)
    for i in range(6):
        y = -0.045 + 0.018 * i
        t.rod((0.0405, y, 0.038), (0.0432, y, 0.038), 0.0072, "Metal", n=20)
        t.rod((0.0425, y, 0.038), (0.0438, y, 0.038), 0.0060, "Lamp", n=20)
    for y in (-0.022, 0.026):
        for size, at in (((0.017, 0.0165, 0.0008), (0.026, y, 0.0468)), ((0.0008, 0.0165, 0.070), (0.0415, y, 0.012)), ((0.0008, 0.0165, 0.070), (0.0105, y, 0.012)), ((0.031, 0.0165, 0.0008), (0.026, y, -0.0235))):
            t.box(size, at, "Tape", 0.0)
    t.box((0.034, 0.040, 0.017), (-0.022, 0.004, 0.036), "Dark", 0.003, turn=Matrix.Rotation(math.radians(7.0), 4, "Z"))      # a second battery, not quite straight
    t.box((0.0170, 0.0425, 0.0195), (-0.022, 0.004, 0.0362), "Tape", 0.001, turn=Matrix.Rotation(math.radians(7.0), 4, "Z"))
    last = None
    for i in range(12):                                              # the lead from it to the lamps
        u = i / 11
        p = (-0.006 + 0.020 * u, 0.018 + 0.016 * math.sin(math.pi * u), 0.038 + 0.014 * math.sin(math.pi * u))
        if last:
            t.rod(last, p, 0.0013, "Red", n=8)
        last = p
    t.rod((0.026, 0.0345, 0.047), (0.020, 0.052, 0.068), 0.0009, "Dark", n=6)
    t.write()


def rotor():
    t = Thing("SM_Cathedral34_Rotor")
    t.rod((0, 0, -0.002), (0, 0, 0.0035), 0.0060, "Dark", n=20, bevel=0.0008)
    for s in (1, -1):
        bm = bmesh.new()
        rows = []
        for i in range(11):
            u = i / 10
            r = 0.006 + 0.0585 * u
            w = 0.0062 * (0.55 + 1.15 * math.sin(math.pi * min(1.0, 0.16 + 0.80 * u)) ** 0.8) * (1 - 0.72 * max(0.0, (u - 0.86) / 0.14) ** 2)
            a = math.radians(24.0 - 15.0 * u)
            row = []
            for k in (-1.0, -0.35, 0.3, 1.0):
                x = k * w + 0.0016 * math.sin(math.pi * u)
                row.append(bm.verts.new((s * x * math.cos(a), s * r, 0.0012 + x * math.sin(a) + 0.0007 * (1 - k * k))))
            rows.append(row)
        for a, b in zip(rows[:-1], rows[1:]):
            for k in range(3):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        g = bmesh.ops.solidify(bm, geom=bm.faces, thickness=0.0009)
        del g
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        t.add(bm, "Dark")
    t.write()


def bed(xs, ys, place=(-3.9, -0.95), yaw=8.0):
    """How high the rock stands under the mat where td_ue_cathedral.py lays it (the window's passage as it was exported; the engine's y is Blender's -y). Foam lies on the high spots and bridges what is small."""
    from mathutils.bvhtree import BVHTree
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, "SM_Cathedral34_Window.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    V, T = [], []
    for o in new:
        k = len(V)
        V += [o.matrix_world @ v.co for v in o.data.vertices]
        T += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
    tree, c, s = BVHTree.FromPolygons(V, T), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    print("the passage: from %s to %s" % (tuple(round(min(v[i] for v in V), 2) for i in range(3)), tuple(round(max(v[i] for v in V), 2) for i in range(3))), flush=True)
    for o in new:
        bpy.data.objects.remove(o)
    z = np.full((len(xs), len(ys)), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            hit = tree.ray_cast(Vector((place[0] + c * x + s * y, -(place[1] + s * x - c * y), 1.0)), Vector((0, 0, -1)), 3.0)[0]
            z[i, j] = hit.z if hit else np.nan
    print("under the mat: %.3f to %.3f m, %d rays met nothing" % (np.nanmin(z), np.nanmax(z), np.isnan(z).sum()), flush=True)
    z = np.where(np.isnan(z), np.nanmedian(z), z)

    def window(a, r, how):
        p = np.pad(a, r, mode="edge")
        return how([p[r + di:r + di + a.shape[0], r + dj:r + dj + a.shape[1]] for di in range(-r, r + 1) for dj in range(-r, r + 1)], axis=0)
    over = window(z, 3, np.max)
    for _ in range(3):
        over = window(over, 3, np.mean)
    return np.maximum(over, z + 0.001)


def mat():
    """A camper's mat of closed foam, twenty years old: it never lay flat again after it had been rolled up. It lies on the rock that it lies on."""
    t = Thing("SM_Cathedral34_Mat")
    bm = bmesh.new()
    nx, ny, high = 90, 30, 0.015
    g = np.random.default_rng(7)
    ph = g.uniform(0, 6.28, 8)
    top, low = {}, {}
    rock = bed([(i / nx - 0.5) * 1.72 for i in range(nx + 1)], [(j / ny - 0.5) * 0.54 for j in range(ny + 1)])
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            x, y = (u - 0.5) * 1.72, (v - 0.5) * 0.54
            z = 0.004 + 0.003 * math.sin(5 * x + ph[0]) * math.sin(9 * y + ph[1]) + 0.0035 * max(0.0, math.sin(2 * math.pi * x / 0.21 + ph[2])) ** 2
            e = max(0.0, x - 0.60)
            z += 1.35 * e ** 1.9 * (1 + 0.5 * math.sin(4 * y + 1))   # the end that was the inside of the roll
            x -= 0.9 * e ** 2.2
            c = max(0.0, 0.10 - math.hypot(0.86 + x, 0.27 - y))
            z += 2.2 * c ** 1.6
            if x < -0.80 and -0.12 < y < -0.02:                      # a piece is missing, somebody needed it
                x += 0.055 * math.sin(math.pi * (y + 0.12) / 0.10)
            z += float(rock[i, j])
            n = 0.0009 * math.sin(61 * x + 3 * y) * math.sin(57 * y)
            soft = 0.0045 if i in (0, nx) or j in (0, ny) else 0.0   # foam gives way at a cut edge
            top[i, j], low[i, j] = bm.verts.new((x, y, z + high + n - soft)), bm.verts.new((x, y, z))
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
            bm.faces.new((low[i, j + 1], low[i + 1, j + 1], low[i + 1, j], low[i, j]))
    for i in range(nx):
        for j, s in ((0, 1), (ny, -1)):
            q = (low[i, j], low[i + 1, j], top[i + 1, j], top[i, j])
            bm.faces.new(q[::s])
    for j in range(ny):
        for i, s in ((0, -1), (nx, 1)):
            q = (low[i, j], low[i, j + 1], top[i, j + 1], top[i, j])
            bm.faces.new(q[::s])
    t.add(bm, "Foam")
    t.write()


if __name__ == "__main__":
    for job in (drone, rotor, mat):
        if len(sys.argv) < 2 or job.__name__ in sys.argv[1:]:
            job()
