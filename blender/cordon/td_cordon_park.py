"""THE DROP - mission 1.8: the picture on Carrick Development's hoarding, rendered as an architect would: a park in the sun, round trees, small white people, a white pavilion.
Runs in the background Blender on the PC (graphics card): q.blender("blender/cordon/td_cordon_park.py", who="cordon", args=["export/cordon/park.png", "6784", "1920", "72"])."""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = a[0] if a else "park.png"
if not os.path.isabs(OUT):
    OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", OUT)
RX, RY, SPP = (int(x) for x in (a[1:4] if len(a) > 3 else (1696, 480, 24)))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def mat(name, col, rough=0.8, var=0.0, trans=0.0, col2=None):
    m = bpy.data.materials.new(name)
    n = m.node_tree
    b = n.nodes.get("Principled BSDF") or n.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    if trans:
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Subsurface Weight"].default_value = trans
        b.inputs["Subsurface Radius"].default_value = (0.05, 0.08, 0.02)
    if col2:
        i, r = n.nodes.new("ShaderNodeObjectInfo"), n.nodes.new("ShaderNodeMix")
        r.data_type = "RGBA"
        r.inputs[6].default_value, r.inputs[7].default_value = (*col, 1), (*col2, 1)
        n.links.new(i.outputs["Random"], r.inputs[0])
        n.links.new(r.outputs[2], b.inputs["Base Color"])
    return m


def mesh(name, V, Fc, m, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], Fc)
    me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def put(me, loc, rz=0.0, s=1.0):
    o = bpy.data.objects.new(me.name, me)
    o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s, s, s, 1))
    S.collection.objects.link(o)
    return o


def ground(x, y):
    return 1.5 * noise.noise(Vector((x * 0.022, y * 0.022, 3.0))) + 0.45 * noise.noise(Vector((x * 0.07, y * 0.07, 8.0))) + max(0.0, y - 42) * 0.035


def path_at(x):
    return [16.5 + 5.5 * math.sin(x * 0.055 + 0.4) + 0.035 * x, 33.0 - 6.0 * math.sin(x * 0.043 + 1.3) - 0.05 * x]


# the lawn, mown in stripes, and the pale paths through it
nx, ny = 900, 420
xs, ys = np.linspace(-72, 72, nx), np.linspace(1.0, 118, ny)
V, col = [], []
for y in ys:
    for x in xs:
        V.append((x, y, ground(x, y)))
Fc = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
g = mat("lawn", (0.10, 0.24, 0.035), 0.9)
me = mesh("lawn", V, Fc, g, True)
XY = np.array(V)[:, :2]
p1 = np.stack([16.5 + 5.5 * np.sin(XY[:, 0] * 0.055 + 0.4) + 0.035 * XY[:, 0], 33.0 - 6.0 * np.sin(XY[:, 0] * 0.043 + 1.3) - 0.05 * XY[:, 0]], 1)
d = np.minimum(np.abs(XY[:, 1] - p1[:, 0]) - 1.35, np.abs(XY[:, 1] - p1[:, 1]) - 1.1)
way = np.clip(0.5 - d / 0.16, 0, 1)
stripe = 0.5 + 0.5 * np.sign(np.sin((XY[:, 0] * 0.55 + XY[:, 1] * 0.83) * 1.25))
c = np.zeros((len(V), 4), np.float32)
c[:, 0], c[:, 1], c[:, 3] = way, stripe, 1
at = me.color_attributes.new("k", "FLOAT_COLOR", "POINT")
at.data.foreach_set("color", c.ravel())
n = g.node_tree
b = n.nodes["Principled BSDF"]
v, sp, m1, m2, nz = (n.nodes.new(t) for t in ("ShaderNodeVertexColor", "ShaderNodeSeparateColor", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeTexNoise"))
v.layer_name = "k"
for q in (m1, m2):
    q.data_type = "RGBA"
m1.inputs[6].default_value, m1.inputs[7].default_value = (0.085, 0.205, 0.028, 1), (0.135, 0.285, 0.045, 1)
m2.inputs[7].default_value = (0.70, 0.66, 0.57, 1)
nz.inputs["Scale"].default_value = 9.0
bu, tc = n.nodes.new("ShaderNodeBump"), n.nodes.new("ShaderNodeTexCoord")
n.links.new(tc.outputs["Object"], nz.inputs["Vector"])
n.links.new(nz.outputs[0], bu.inputs["Height"])
bu.inputs["Distance"].default_value = 0.10
n.links.new(bu.outputs[0], b.inputs["Normal"])
n.links.new(v.outputs[0], sp.inputs[0])
n.links.new(sp.outputs[1], m1.inputs[0])
n.links.new(m1.outputs[2], m2.inputs[6])
n.links.new(sp.outputs[0], m2.inputs[0])
n.links.new(m2.outputs[2], b.inputs["Base Color"])
put(me, (0, 0, 0))


# trees: a trunk with a few boughs, and thousands of leaves in round clumps
def tree(seed, h, r, leaf_mat, bark):
    g = random.Random(seed)
    V, Fc, mi = [], [], []

    def tube(p, q, a, b, k=7):
        d = (q - p).normalized()
        x = d.cross(Vector((0.3, 0.9, 0.1))).normalized()
        y = d.cross(x)
        i = len(V)
        for c, rr in ((p, a), (q, b)):
            for j in range(k):
                t = math.tau * j / k
                V.append(c + (x * math.cos(t) + y * math.sin(t)) * rr)
        for j in range(k):
            Fc.append((i + j, i + (j + 1) % k, i + k + (j + 1) % k, i + k + j))
            mi.append(1)
    top = Vector((g.uniform(-0.2, 0.2), g.uniform(-0.2, 0.2), h * 0.55))
    tube(Vector((0, 0, -0.3)), top, 0.17, 0.10)
    clumps = [(Vector((0, 0, h * 0.70)), r * 0.72)]
    for i in range(13):
        t, u = g.uniform(0, math.tau), g.uniform(-0.55, 0.95)
        c = Vector((math.cos(t) * r * 0.62 * math.sqrt(1 - u * u * 0.8), math.sin(t) * r * 0.62 * math.sqrt(1 - u * u * 0.8), h * 0.68 + u * r * 0.72))
        clumps.append((c, r * g.uniform(0.34, 0.50)))
        tube(top, c, 0.06, 0.02, 5)
    for c, cr in clumps:
        for _ in range(int(900 * (cr / 0.9) ** 2)):
            d = Vector((g.gauss(0, 1), g.gauss(0, 1), g.gauss(0, 1))).normalized()
            p = c + d * cr * (0.80 + 0.26 * g.random())
            s = g.uniform(0.055, 0.105)
            nn = (d + Vector((g.gauss(0, 0.6), g.gauss(0, 0.6), g.gauss(0, 0.6)))).normalized()
            x = nn.cross(Vector((g.random(), g.random(), 0.2))).normalized()
            y = nn.cross(x)
            i = len(V)
            V.extend((p - x * s, p + y * s * 0.62, p + x * s, p - y * s * 0.62))
            Fc.append((i, i + 1, i + 2, i + 3))
            mi.append(0)
    me = mesh("tree%d" % seed, V, Fc, leaf_mat)
    me.materials.append(bark)
    me.polygons.foreach_set("material_index", mi)
    return me


bark = mat("bark", (0.16, 0.115, 0.08), 0.9)
greens = [mat("leaf%d" % i, c, 0.55, col2=c2, trans=0.25) for i, (c, c2) in enumerate((((0.075, 0.20, 0.022), (0.13, 0.27, 0.035)), ((0.11, 0.24, 0.03), (0.18, 0.30, 0.04)), ((0.045, 0.15, 0.025), (0.08, 0.19, 0.03))))]
kinds = [tree(i, h, r, greens[i % 3], bark) for i, (h, r) in enumerate(((7.0, 2.4), (8.5, 2.7), (6.2, 2.2), (9.5, 3.1), (5.4, 1.8)))]
spots = []
for x, y, k, s in ((-50, 21, 3, 1.1), (-41, 27, 1, 1.0), (-28.5, 24, 0, 1.0), (-35, 43, 3, 1.1), (-19, 40, 1, 1.0), (-8, 27.5, 4, 1.0), (-3, 45, 0, 1.15), (12.5, 25.5, 2, 1.05), (21, 42, 3, 1.05), (31, 24, 1, 1.0), (40, 29, 0, 1.05), (49, 21, 3, 1.05), (57, 34, 1, 1.1), (-59, 38, 0, 1.2), (6, 58, 1, 1.1),
                   (-44, 11.5, 4, 0.95), (45, 12.0, 4, 0.9)):
    spots.append((x, y, k, s))
for i in range(120):
    x, y = random.uniform(-88, 88), random.uniform(60, 104)
    if abs(x - 24) < 17 and y < 88:
        continue
    spots.append((x, y, random.randrange(5), random.uniform(0.9, 1.35)))
for x, y, k, s in spots:
    put(kinds[k], (x, y, ground(x, y) - 0.05), random.uniform(0, 6.28), s)
# low hedges and beds of flowers beside the path
fl = [mat("fl%d" % i, c, 0.7) for i, c in enumerate(((0.75, 0.12, 0.10), (0.85, 0.62, 0.08), (0.80, 0.78, 0.74), (0.45, 0.16, 0.50)))]
for bx, w in ((-24, 9), (3, 8), (27, 10)):
    V, Fc, mi = [], [], []
    for _ in range(5200):
        x = bx + random.uniform(-w / 2, w / 2)
        y = path_at(x)[0] + 1.9 + random.uniform(0, 1.5)
        z = ground(x, y) + random.uniform(0.02, 0.42)
        s = random.uniform(0.03, 0.07)
        t = random.uniform(0, 6.28)
        i = len(V)
        d = Vector((math.cos(t), math.sin(t), random.uniform(-0.3, 0.8))) * s
        e = Vector((-math.sin(t), math.cos(t), random.uniform(-0.3, 0.8))) * s
        p = Vector((x, y, z))
        V.extend((p - d, p + e, p + d, p - e))
        Fc.append((i, i + 1, i + 2, i + 3))
        mi.append(random.choice((0, 0, 0, 1 + int((x - bx + w / 2) / w * 3.99) % 4)) if z - ground(x, y) > 0.26 else 0)
    me = mesh("bed", V, Fc, greens[2])
    for f in fl:
        me.materials.append(f)
    me.polygons.foreach_set("material_index", mi)
    put(me, (0, 0, 0))


# small white people
white = mat("white", (0.86, 0.86, 0.85), 0.75)


def person(name, limbs, child=1.0):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = 0.028
    mb.threshold = 0.35
    for p, q, r in limbs:
        p, q = Vector(p), Vector(q)
        k = max(2, int((q - p).length / (r * 0.55)))
        for i in range(k + 1):
            e = mb.elements.new()
            e.co = p.lerp(q, i / k)
            e.radius = r * 1.7
    o = bpy.data.objects.new(name, mb)
    S.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    me.materials.clear()
    me.materials.append(white)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def body(st=0.26, arm=0.22, lean=0.02, coat=False):
    h = 0.92
    L = [((0, 0.09, h), (st, 0.10, 0.46), 0.085), ((st, 0.10, 0.46), (st * 0.9, 0.10, 0.04), 0.062), ((0, -0.09, h), (-st, -0.10, 0.46), 0.085), ((-st, -0.10, 0.46), (-st * 1.35, -0.10, 0.06), 0.062),
         ((0, 0.05, h), (lean, 0.10, 1.38), 0.125), ((0, -0.05, h), (lean, -0.10, 1.38), 0.125), ((lean, 0.21, 1.40), (-arm, 0.27, 1.12), 0.052), ((-arm, 0.27, 1.12), (-arm + 0.12, 0.26, 0.90), 0.044),
         ((lean, -0.21, 1.40), (arm, -0.27, 1.12), 0.052), ((arm, -0.27, 1.12), (arm + 0.12, -0.26, 0.92), 0.044), ((lean, 0, 1.46), (lean + 0.02, 0, 1.66), 0.088), ((lean, 0, 1.40), (lean, 0, 1.52), 0.055)]
    if coat:
        L += [((0, 0, 0.95), (0, 0, 0.62), 0.17)]
    return L


men = [person("p0", body()), person("p1", body(0.10, 0.06)), person("p2", body(0.20, 0.16, coat=True)), person("p3", body(0.02, 0.03, 0.0))]
sit = person("sit", [((0, 0.09, 0.50), (0.42, 0.10, 0.50), 0.08), ((0.42, 0.10, 0.5), (0.45, 0.10, 0.06), 0.06), ((0, -0.09, 0.5), (0.42, -0.10, 0.5), 0.08), ((0.42, -0.1, 0.5), (0.48, -0.1, 0.06), 0.06), ((0, 0.05, 0.52), (-0.08, 0.09, 1.0), 0.125),
                     ((0, -0.05, 0.52), (-0.08, -0.09, 1.0), 0.125), ((-0.08, 0.2, 1.02), (0.12, 0.24, 0.76), 0.05), ((-0.08, -0.2, 1.02), (0.12, -0.24, 0.76), 0.05), ((-0.07, 0, 1.08), (-0.05, 0, 1.28), 0.088)])
for x, y, k, r, s in ((-33, None, 0, 0.1, 1.0), (-31.6, None, 2, 0.15, 0.95), (-14, None, 1, 3.3, 1.0), (-13.1, None, 1, 3.2, 0.62), (-3.5, 11.2, 3, 5.2, 1.0), (-2.4, 11.5, 3, 4.0, 0.93), (9, None, 0, 3.2, 1.0), (18.2, None, 2, 0.1, 1.0), (19.3, None, 0, 0.12, 0.6), (20.3, None, 1, 0.1, 1.03), (36, None, 0, 3.1, 1.0),
                      (41.5, 13.8, 3, 1.5, 1.0), (-47, 15, 2, 0.5, 1.0), (28, 31, 0, 0.6, 1.0), (-22, 34, 1, 2.6, 1.0), (-9, 36, 2, 0.4, 1.0), (4, 33.5, 0, 3.4, 1.0), (47, 26, 1, 0.8, 1.0), (-52, 28, 0, 0.2, 1.0), (15, 9.5, 1, 1.0, 0.6), (16.3, 10.1, 0, 3.9, 0.66), (26, 40, 3, 0, 1.0), (33, 37, 2, 2.0, 1.0)):
    y = path_at(x)[0] + random.uniform(-0.7, 0.7) if y is None else y
    put(men[k], (x, y, ground(x, y)), r, s)
# benches with somebody on them, a kite, the pavilion
for x in (-20.5, 6.0, 33.0):
    y = path_at(x)[0] + 1.55
    z = ground(x, y)
    for c, s in (((0, 0, 0.45), (1.9, 0.42, 0.06)), ((0, 0.24, 0.78), (1.9, 0.05, 0.34)), ((-0.75, 0, 0.21), (0.08, 0.40, 0.42)), ((0.75, 0, 0.21), (0.08, 0.40, 0.42))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + c[0], y + c[1], z + c[2]))
        o = bpy.context.object
        o.scale = s
        o.data.materials.append(white)
    if x != 6.0:
        put(sit, (x - 0.4, y - 0.02, z), -1.57, 1.0)
glass = mat("glass", (0.30, 0.42, 0.48), 0.08)
for c, s, m in (((24, 78, 3.6), (30, 9, 0.35), white), ((24, 78.6, 1.7), (27, 6.4, 3.4), glass), ((10.2, 74.2, 1.7), (0.3, 0.3, 3.8), white), ((17, 74.2, 1.7), (0.3, 0.3, 3.8), white), ((24, 74.2, 1.7), (0.3, 0.3, 3.8), white), ((31, 74.2, 1.7), (0.3, 0.3, 3.8), white), ((37.8, 74.2, 1.7), (0.3, 0.3, 3.8), white)):
    z0 = ground(24, 76)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c[0], c[1], c[2] + z0))
    o = bpy.context.object
    o.scale = s
    o.data.materials.append(m)
far = mat("far", (0.62, 0.66, 0.70), 0.9)
for i in range(26):
    x = -98 + i * 7.9 + random.uniform(-2, 2)
    h = random.uniform(9, 24)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 150 + random.uniform(-8, 14), h / 2))
    o = bpy.context.object
    o.scale = (random.uniform(6, 13), 9, h)
    o.data.materials.append(far)

# the sky, with small fair weather clouds, and the sun over the left shoulder
w = bpy.data.worlds.new("w")
S.world = w
n = w.node_tree
bg = n.nodes.get("Background") or n.nodes.new("ShaderNodeBackground")
tc, xyz, ra, nz, r2, mx, mp, lp, bg2, ms = (n.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeMix", "ShaderNodeMapping", "ShaderNodeLightPath", "ShaderNodeBackground", "ShaderNodeMixShader"))
n.links.new(tc.outputs["Generated"], xyz.inputs[0])
n.links.new(xyz.outputs[2], ra.inputs[0])
e = ra.color_ramp.elements
e[0].position, e[0].color = 0.0, (0.70, 0.86, 0.97, 1)
e[1].position, e[1].color = 0.42, (0.055, 0.25, 0.70, 1)
e.new(0.13).color = (0.27, 0.56, 0.90, 1)
mp.inputs["Scale"].default_value = (2.2, 2.2, 9.5)
n.links.new(tc.outputs["Generated"], mp.inputs[0])
n.links.new(mp.outputs[0], nz.inputs["Vector"])
nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.7, 9.0
n.links.new(nz.outputs[0], r2.inputs[0])
r2.color_ramp.elements[0].position, r2.color_ramp.elements[0].color = 0.52, (0, 0, 0, 1)
r2.color_ramp.elements[1].position, r2.color_ramp.elements[1].color = 0.70, (1, 1, 1, 1)
mx.data_type = "RGBA"
n.links.new(r2.outputs[0], mx.inputs[0])
n.links.new(ra.outputs[0], mx.inputs[6])
mx.inputs[7].default_value = (0.96, 0.97, 0.98, 1)
n.links.new(mx.outputs[2], bg.inputs[0])
bg.inputs[1].default_value = 1.0
s = bpy.data.lights.new("sun", "SUN")
s.energy, s.angle, s.color = 5.8, 0.012, (1.0, 0.90, 0.72)
o = bpy.data.objects.new("sun", s)
o.rotation_euler = Vector((-0.75, -0.42, 0.62)).to_track_quat("Z", "Y").to_euler()
S.collection.objects.link(o)
c = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", c)
S.collection.objects.link(co)
S.camera = co
c.type, c.lens, c.sensor_width, c.clip_end = "PERSP", 24.5, 36, 500
c.shift_y = 0.012
co.location = (0, -9.5, 4.6)
co.rotation_euler = (math.radians(90.0), 0, 0)
S.render.engine = "CYCLES"
P = bpy.context.preferences.addons["cycles"].preferences
dev = "CPU"
for t in ("OPTIX", "CUDA"):
    try:
        P.compute_device_type = t
        P.get_devices()
        if any(q.type == t for q in P.devices):
            for q in P.devices:
                q.use = q.type == t
            S.cycles.device, dev = "GPU", t
            break
    except Exception:  # noqa
        pass
S.cycles.samples, S.cycles.use_denoising = SPP, True
S.cycles.max_bounces = 5
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = 0.28
S.render.resolution_x, S.render.resolution_y = RX, RY
S.render.image_settings.file_format = "PNG"
S.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("@@JSON@@" + json.dumps({"device": dev, "out": OUT}))
