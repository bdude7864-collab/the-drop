"""THE DROP - the map table of the Rim Base from straight above, as a photograph: the field plan taped to an old door, and what lies round it.

    blender -b -P blender/permit/td_plan_table.py -- [out.png] [--small]

UI/STDPlanTable puts it behind the whole screen and writes on it, so the camera has no perspective, the sheet lies exactly square, and one pixel of the screen (at 1080
lines) is PX metres. The picture is wider than a screen (2560 x 1080): narrow ones cut its sides off, never the sheet.
"""
import math
import os
import random
import sys

import bpy
import bmesh  # noqa: E402  (it is only there once bpy is)
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PX = 0.00042
WIDE, HIGH = 2560, 1080
SHEET = (1414, 1000)
R = random.Random(27)


def at(x, y, z=0.0):
    """From the screen's pixels, its middle being nought, to the table."""
    return Vector((x * PX, -y * PX, z))


def nodes(name):
    m = bpy.data.materials.new(name)
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    b = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(b.outputs[0], out.inputs[0])

    def new(kind, **kw):
        n = t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            if k.startswith("in_"):
                n.inputs[int(k[3:]) if k[3:].isdigit() else k[3:]].default_value = v
            else:
                setattr(n, k, v)
        return n

    def link(a, c, out_=0):
        t.links.new(a.outputs[out_] if hasattr(a, "outputs") else a, c)

    def ramp(src, stops, out_=0):
        r = new("ValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = stops[0][0], stops[-1][0]
        for i, (p, v) in enumerate(stops):
            e = r.color_ramp.elements[0] if i == 0 else r.color_ramp.elements[-1] if i == len(stops) - 1 else r.color_ramp.elements.new(p)
            e.color = tuple(v) + (1.0,) if isinstance(v, (tuple, list)) else (v, v, v, 1.0)
        link(src, r.inputs[0], out_)
        return r

    def mix(fac, a, c, kind="MIX"):
        n = new("Mix", data_type="RGBA", blend_type=kind)
        for v, i in ((fac, 0), (a, 6), (c, 7)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif isinstance(v, tuple):
                n.inputs[i].default_value = v + (1.0,)
            else:
                link(v, n.inputs[i])
        return n.outputs[2]

    def bump(height, strength, distance, normal=None):
        n = new("Bump", in_Strength=strength, in_Distance=distance)
        link(height, n.inputs["Height"])
        if normal is not None:
            link(normal, n.inputs["Normal"])
        return n

    def coords(scale, kind="Object"):
        c, mp = new("TexCoord"), new("Mapping")
        t.links.new(c.outputs[kind], mp.inputs[0])
        mp.inputs[3].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        return mp
    return m, b, new, link, ramp, mix, bump, coords


def put(name, mesh, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if mat is not None:
        mesh.materials.append(mat)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return o


def door():
    """An old council door laid on trestles: gloss paint, twice over, worn to the undercoat and to the wood where people lean."""
    m, b, new, link, ramp, mix, bump, coords = nodes("Door")
    co = coords(1.0)
    long_ = coords((5.0, 60.0, 5.0))
    grain = new("TexNoise", in_Scale=5.0, in_Detail=12.0, in_Roughness=0.62)
    link(long_, grain.inputs[0])
    wood = ramp(grain, [(0.30, (0.095, 0.064, 0.042)), (0.52, (0.200, 0.142, 0.094)), (0.72, (0.330, 0.250, 0.172))])
    blot = new("TexNoise", in_Scale=7.0, in_Detail=5.0, in_Roughness=0.6)
    link(co, blot.inputs[0])
    paint = mix(ramp(blot, [(0.35, 0.0), (0.7, 1.0)]).outputs[0], (0.070, 0.112, 0.098), (0.105, 0.150, 0.128))
    under = (0.36, 0.35, 0.31)
    # where the paint is off: patches with ragged edges, and long scratches
    wear = new("TexNoise", in_Scale=4.2, in_Detail=14.0, in_Roughness=0.72, in_Distortion=0.35)
    link(co, wear.inputs[0])
    off = ramp(wear, [(0.605, 0.0), (0.618, 1.0)])
    rim = ramp(wear, [(0.590, 0.0), (0.603, 1.0)])
    scr = None
    for i, (turn, scale, width) in enumerate(((0.12, 26.0, 0.0050), (-0.35, 19.0, 0.0042), (1.25, 22.0, 0.0046), (0.62, 33.0, 0.0036))):
        mp = coords((scale, scale * 0.10, 1.0))
        mp.inputs[2].default_value = (0.0, 0.0, turn)
        mp.inputs[1].default_value = (i * 3.1, i * 1.7, 0.0)
        v = new("TexVoronoi", feature="DISTANCE_TO_EDGE", in_Scale=1.0)
        link(mp, v.inputs["Vector"])
        line = ramp(v, [(0.0, 1.0), (width, 0.0)], 0)
        gate = new("TexNoise", in_Scale=6.0 + i, in_Detail=2.0)
        link(co, gate.inputs[0])
        line = mix(1.0, line.outputs[0], ramp(gate, [(0.58, 0.0), (0.66, 0.8)]).outputs[0], "MULTIPLY")
        scr = line if scr is None else mix(1.0, scr, line, "ADD")
    col = mix(rim.outputs[0], paint, under)
    col = mix(off.outputs[0], col, wood.outputs[0])
    col = mix(scr, col, (0.21, 0.23, 0.20))
    dirt = new("TexNoise", in_Scale=38.0, in_Detail=8.0, in_Roughness=0.7)
    link(co, dirt.inputs[0])
    col = mix(0.55, col, ramp(dirt, [(0.36, 0.52), (0.62, 1.0)]).outputs[0], "MULTIPLY")
    link(col, b.inputs["Base Color"])
    rough = mix(rim.outputs[0], ramp(dirt, [(0.3, 0.26), (0.7, 0.50)]).outputs[0], (0.72, 0.72, 0.72))
    link(rough, b.inputs["Roughness"])
    h = mix(rim.outputs[0], (1.0, 1.0, 1.0), (0.35, 0.35, 0.35))
    h = mix(off.outputs[0], h, (0.0, 0.0, 0.0))
    n1 = bump(h, 0.9, 0.00035)
    runs = new("TexNoise", in_Scale=90.0, in_Detail=2.0)      # the brush the paint was put on with
    link(coords((1.2, 14.0, 1.0)), runs.inputs[0])
    n2 = bump(runs.outputs[0], 0.22, 0.0006, n1.outputs[0])
    n3 = bump(scr, -0.5, 0.0002, n2.outputs[0])
    link(n3, b.inputs["Normal"])
    me = bpy.data.meshes.new("Door")
    me.from_pydata([(-0.95, -0.42, 0), (0.95, -0.42, 0), (0.95, 0.42, 0), (-0.95, 0.42, 0)], [], [(0, 1, 2, 3)])
    put("Door", me, m, (0, 0, 0), smooth=False)


def height(u, v):
    """The sheet was folded three times this way and once that way; one corner stands up."""
    z = 0.0
    for i, x in enumerate((0.25, 0.5, 0.75)):
        d = abs(u - x)
        s = 1.0 if i % 2 == 0 else -0.6
        z += s * 0.0017 * math.exp(-d / 0.022) + s * 0.0010 * math.exp(-(d / 0.09) ** 2)
    d = abs(v - 0.5)
    z += 0.0015 * math.exp(-d / 0.026) + 0.0010 * math.exp(-(d / 0.11) ** 2)
    z += 0.00045 * math.sin(u * 9.0 + v * 4.0) * math.sin(v * 7.0 - 1.0) + 0.00030 * math.sin(u * 23.0 - v * 11.0)
    c = max(0.0, 1.0 - math.hypot((1.0 - u) * 1.414, v) / 0.20)      # lower right
    z += 0.016 * c * c
    return max(z + 0.0022, 0.0004)


def sheet(picture):
    m, b, new, link, ramp, mix, bump, coords = nodes("Sheet")
    img = new("TexImage")
    img.image = bpy.data.images.load(picture)
    img.interpolation = "Cubic"
    fib = new("TexNoise", in_Scale=900.0, in_Detail=3.0)
    link(coords(1.0), fib.inputs[0])
    crumple = new("TexVoronoi", feature="F1", in_Scale=17.0)
    warp = new("TexNoise", in_Scale=9.0, in_Detail=4.0)
    link(coords(1.0), warp.inputs[0])
    link(mix(0.16, coords(1.0), warp.outputs[1]), crumple.inputs["Vector"])
    # the print has cracked and gone white along the folds
    uv = new("TexCoord")
    sep = new("SeparateXYZ")
    link(uv.outputs["UV"], sep.inputs[0])
    worn = None
    for axis, where in ((0, 0.25), (0, 0.5), (0, 0.75), (1, 0.5)):
        s = new("Math", operation="SUBTRACT", in_1=where)
        link(sep.outputs[axis], s.inputs[0])
        a = new("Math", operation="ABSOLUTE")
        link(s, a.inputs[0])
        k = ramp(a, [(0.0, 1.0), (0.0011 if axis == 0 else 0.0016, 0.0)])
        worn = k.outputs[0] if worn is None else mix(1.0, worn, k.outputs[0], "ADD")
    spots = new("TexNoise", in_Scale=260.0, in_Detail=4.0)
    link(coords(1.0), spots.inputs[0])
    worn = mix(1.0, worn, ramp(spots, [(0.42, 0.0), (0.60, 0.75)]).outputs[0], "MULTIPLY")
    link(mix(worn, img.outputs[0], (0.70, 0.67, 0.60)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.78
    b.inputs["Specular IOR Level"].default_value = 0.28
    n1 = bump(fib.outputs[0], 0.12, 0.0002)
    n2 = bump(crumple.outputs[0], 0.22, 0.0028, n1.outputs[0])
    link(n2, b.inputs["Normal"])
    nx, ny = 280, 198
    w, h = SHEET[0] * PX, SHEET[1] * PX
    vs = [((i / nx - 0.5) * w, (0.5 - j / ny) * h, height(i / nx, 1.0 - j / ny)) for j in range(ny + 1) for i in range(nx + 1)]
    fs = [(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new("Sheet")
    me.from_pydata(vs, [], fs)
    layer = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            layer.data[li].uv = (v.x / w + 0.5, v.y / h + 0.5)
    o = put("Sheet", me, m)
    o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.00012


def tape(x, y, turn, long_=150, wide=58):
    m = bpy.data.materials.get("Tape")
    if m is None:
        m, b, new, link, ramp, mix, bump, coords = nodes("Tape")
        crepe = new("TexNoise", in_Scale=60.0, in_Detail=5.0)
        link(coords((26.0, 2.0, 1.0)), crepe.inputs[0])
        link(ramp(crepe, [(0.3, (0.60, 0.49, 0.30)), (0.7, (0.78, 0.67, 0.45))]).outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.62
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Alpha"].default_value = 0.90
        link(bump(crepe.outputs[0], 0.5, 0.0007), b.inputs["Normal"])
    me = bpy.data.meshes.new("Tape")
    bm = bmesh.new()
    n, k = 40, 14
    grid = [[None] * (k + 1) for _ in range(n + 1)]
    ends = [[R.uniform(0.0, 7.0) for _ in range(k + 1)] for _ in range(2)]
    for i in range(n + 1):
        for j in range(k + 1):
            a = ends[0][j] + (long_ - ends[0][j] - ends[1][j]) * i / n - long_ / 2
            c = (j / k - 0.5) * wide
            ca, sa = math.cos(turn), math.sin(turn)
            px, py = x + a * ca - c * sa, y + a * sa + c * ca
            u, v = px / SHEET[0] + 0.5, 0.5 - py / SHEET[1]
            inside = min(u, 1 - u, v, 1 - v)
            on = max(0.0, min(1.0, (inside + 0.004) / 0.006))
            z = 0.00035 + on * (height(min(max(u, 0), 1), min(max(v, 0), 1)) + 0.00025)
            grid[i][j] = bm.verts.new(at(px, py, z + R.uniform(0, 0.00008)))
    for i in range(n):
        for j in range(k):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    put("Tape", me, m)


def lathe(name, profile, mat, loc, steps=96):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps), z)) for i in range(steps)] if r > 1e-6 else [bm.verts.new((0, 0, z))])
    for a, c in zip(rings, rings[1:]):
        for i in range(steps):
            k = (i + 1) % steps
            q = [a[i % len(a)], a[k % len(a)], c[k % len(c)], c[i % len(c)]]
            q = [v for n_, v in enumerate(q) if v not in q[:n_]]
            if len(q) > 2:
                bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    return put(name, me, mat, loc)


def tube(name, pts, radius, mat, res=8, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", radius, res, 10
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for p, v in zip(s.points, pts):
        p.co = (*v, 1.0)
    s.use_cyclic_u, s.use_endpoint_u, s.order_u = cyclic, not cyclic, 4
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    cu.use_fill_caps = True
    return o


def mug(x, y):
    m, b, new, link, ramp, mix, bump, coords = nodes("Enamel")
    chips = new("TexNoise", in_Scale=55.0, in_Detail=9.0, in_Roughness=0.7)
    link(coords(1.0), chips.inputs[0])
    k = ramp(chips, [(0.640, 0.0), (0.650, 1.0)]).outputs[0]
    geo = new("NewGeometry")
    z = new("SeparateXYZ")
    link(geo.outputs["Position"], z.inputs[0])
    brim = ramp(z.outputs[2], [(0.0795, 0.0), (0.0803, 1.0)]).outputs[0]
    stain = new("TexNoise", in_Scale=26.0, in_Detail=5.0)
    link(coords((1.0, 1.0, 0.25)), stain.inputs[0])
    white = mix(ramp(stain, [(0.4, 0.0), (0.75, 0.6)]).outputs[0], (0.66, 0.65, 0.60), (0.42, 0.33, 0.21))
    link(mix(k, mix(brim, white, (0.030, 0.045, 0.085)), (0.045, 0.034, 0.028)), b.inputs["Base Color"])
    link(mix(k, (0.17, 0.17, 0.17), (0.7, 0.7, 0.7)), b.inputs["Roughness"])
    r = 0.0435
    lathe("Mug", [(0.0, 0.002), (r - 0.004, 0.002), (r - 0.001, 0.006), (r, 0.012), (r, 0.079), (r + 0.0014, 0.0805), (r + 0.0008, 0.0818), (r - 0.0006, 0.0812), (r - 0.0014, 0.079),
                  (r - 0.0014, 0.012), (r - 0.005, 0.006), (0.0, 0.006)], m, at(x, y, 0.0))
    c = at(x, y)
    a = math.radians(205)
    d = Vector((math.cos(a), math.sin(a), 0))
    tube("MugEar", [c + d * (r - 0.001) + Vector((0, 0, 0.066)), c + d * (r + 0.016) + Vector((0, 0, 0.070)), c + d * (r + 0.031) + Vector((0, 0, 0.058)), c + d * (r + 0.030) + Vector((0, 0, 0.036)),
                    c + d * (r + 0.014) + Vector((0, 0, 0.022)), c + d * (r - 0.001) + Vector((0, 0, 0.024))], 0.0048, m)
    t, b, new, link, ramp, mix, bump, coords = nodes("Tea")
    film = new("TexNoise", in_Scale=34.0, in_Detail=2.0, in_Distortion=1.2)
    link(coords(1.0), film.inputs[0])
    link(ramp(film, [(0.35, (0.108, 0.058, 0.031)), (0.72, (0.128, 0.072, 0.040))]).outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.05
    lathe("Tea", [(0.0, 0.0), (r - 0.004, 0.0), (r - 0.0016, 0.0009)], t, at(x, y, 0.061))


def biscuit(x, y):
    m, b, new, link, ramp, mix, bump, coords = nodes("Biscuit")
    n = new("TexNoise", in_Scale=130.0, in_Detail=8.0, in_Roughness=0.66)
    link(coords(1.0), n.inputs[0])
    big = new("TexNoise", in_Scale=26.0, in_Detail=3.0)
    link(coords(1.0), big.inputs[0])
    col = mix(ramp(big, [(0.35, 0.0), (0.7, 1.0)]).outputs[0], (0.50, 0.285, 0.115), (0.62, 0.395, 0.185))
    link(mix(0.8, col, ramp(n, [(0.30, 0.50), (0.60, 1.0)]).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    link(bump(n.outputs[0], 0.8, 0.0011), b.inputs["Normal"])
    r = 0.0355
    o = lathe("Biscuit", [(0.0, 0.0), (r - 0.002, 0.0), (r, 0.0018), (r - 0.0004, 0.0052), (r - 0.0030, 0.0068), (r - 0.006, 0.0064), (0.0, 0.0066)], m, at(x, y, 0.0004), 120)
    cuts = []
    for i in range(3):                                         # a bite: three teeth's widths out of its edge
        a = math.radians(38 + 24 * i)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0105, depth=0.03, vertices=40, location=at(x, y) + Vector((math.cos(a), math.sin(a), 0)) * (r - 0.0005))
        cuts.append(bpy.context.object)
    for ring, count in ((0.0, 1), (0.0125, 6), (0.024, 11)):   # docker holes
        for i in range(count):
            a = 2 * math.pi * i / count + ring * 40
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0009, depth=0.006, vertices=10, location=at(x, y, 0.0072) + Vector((math.cos(a) * ring, math.sin(a) * ring, 0)))
            cuts.append(bpy.context.object)
    for c in cuts:
        c.data.materials.append(m)
        c.hide_render = True
        k = o.modifiers.new("Bite", "BOOLEAN")
        k.operation, k.object, k.solver = "DIFFERENCE", c, "EXACT"
    for i in range(46):
        a, d = R.uniform(-0.3, 1.9), r * R.uniform(0.75, 1.9)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=R.uniform(0.0003, 0.0014), location=at(x, y, 0.0005) + Vector((math.cos(a), math.sin(a), 0)) * d)
        q = bpy.context.object
        q.scale = (1.0, R.uniform(0.5, 1.0), 0.6)
        q.rotation_euler = (0, 0, R.uniform(0, 3))
        q.data.materials.append(m)


def pencil(x, y, turn):
    paint, b, new, link, ramp, mix, bump, coords = nodes("PencilPaint")
    chew = new("TexNoise", in_Scale=300.0, in_Detail=5.0)
    link(coords((1.0, 0.25, 1.0)), chew.inputs[0])
    link(mix(ramp(chew, [(0.655, 0.0), (0.68, 1.0)]).outputs[0], (0.020, 0.070, 0.045), (0.52, 0.35, 0.19)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.28
    wood, b, new, link, ramp, mix, bump, coords = nodes("PencilWood")
    g = new("TexNoise", in_Scale=600.0, in_Detail=4.0)
    link(coords((1.0, 0.1, 1.0)), g.inputs[0])
    link(ramp(g, [(0.3, (0.42, 0.25, 0.13)), (0.7, (0.60, 0.40, 0.23))]).outputs[0], b.inputs["Base Color"])
    lead, b, *_ = nodes("PencilLead")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (0.05, 0.05, 0.055, 1), 0.35, 0.6
    r, ln = 0.0037, 0.128
    bm = bmesh.new()
    ring = lambda y_, rad, k=6: [bm.verts.new((rad * math.cos(math.pi / 3 * i * 6 / k), y_, rad * math.sin(math.pi / 3 * i * 6 / k))) for i in range(k)]
    rs = [ring(-ln / 2, r), ring(ln / 2 - 0.021, r), ring(ln / 2 - 0.005, 0.00125), ring(ln / 2, 0.00025)]
    for n_, (a, c) in enumerate(zip(rs, rs[1:])):
        for i in range(6):
            f = bm.faces.new((a[i], a[(i + 1) % 6], c[(i + 1) % 6], c[i]))
            f.material_index = n_
    bm.faces.new(rs[0]).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Pencil")
    bm.to_mesh(me)
    for q in (paint, wood, lead):
        me.materials.append(q)
    o = put("Pencil", me, None, at(x, y, r * 0.87 + 0.0003), (0, 0, turn), smooth=False)
    k = o.modifiers.new("Round", "BEVEL")
    k.width, k.segments, k.limit_method = 0.0005, 2, "ANGLE"


def alloy(name, colour, rough):
    m, b, new, link, ramp, mix, bump, coords = nodes(name)
    s = new("TexNoise", in_Scale=70.0, in_Detail=9.0, in_Roughness=0.7)
    link(coords((1.0, 7.0, 1.0)), s.inputs[0])
    k = ramp(s, [(0.57, 0.0), (0.66, 0.8)]).outputs[0]
    link(mix(k, colour, (0.60, 0.60, 0.59)), b.inputs["Base Color"])
    link(mix(k, (rough,) * 3, (0.34, 0.34, 0.34)), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 1.0
    link(bump(s.outputs[0], 0.25, 0.0004), b.inputs["Normal"])
    return m


def karabiner(x, y, turn):
    body, gate = alloy("KaraBody", (0.16, 0.165, 0.17), 0.42), alloy("KaraGate", (0.62, 0.62, 0.60), 0.28)
    outline = [(-0.024, 0.040), (-0.0265, 0.020), (-0.0265, -0.020), (-0.024, -0.041), (-0.012, -0.054), (0.006, -0.054), (0.021, -0.043), (0.0265, -0.030)]
    top = [(0.0265, 0.026), (0.026, 0.040), (0.016, 0.054), (-0.004, 0.056), (-0.018, 0.050), (-0.024, 0.040)]
    ca, sa = math.cos(turn), math.sin(turn)
    o = at(x, y)
    w = lambda p, z=0.0062: Vector((o.x + p[0] * ca - p[1] * sa, o.y + p[0] * sa + p[1] * ca, z))
    tube("Kara", [w(p) for p in top[:-1] + outline], 0.0056, body, 10)
    tube("KaraGate", [w(p) for p in ((0.0265, -0.033), (0.0268, -0.012), (0.0268, 0.010), (0.0265, 0.029))], 0.0050, gate, 10)
    s = tube("KaraSleeve", [w(p) for p in ((0.0267, -0.013), (0.0268, 0.0), (0.0268, 0.013))], 0.0074, gate, 10)
    s.data.materials.clear()
    s.data.materials.append(alloy("KaraRing", (0.42, 0.070, 0.045), 0.38))


def rope(pts, name="Rope"):
    m, b, new, link, ramp, mix, bump, coords = nodes("Rope")
    uv = coords((1.0, 1.0, 1.0), "UV")
    mp = new("Mapping")
    link(uv, mp.inputs[0])
    mp.inputs[3].default_value = (330.0, 26.0, 1.0)
    w1 = new("TexWave", wave_type="BANDS", bands_direction="DIAGONAL", in_Scale=0.5, in_Distortion=0.0)
    link(mp, w1.inputs[0])
    mp2 = new("Mapping")
    link(uv, mp2.inputs[0])
    mp2.inputs[3].default_value = (330.0, -26.0, 1.0)
    w2 = new("TexWave", wave_type="BANDS", bands_direction="DIAGONAL", in_Scale=0.5)
    link(mp2, w2.inputs[0])
    weave = mix(1.0, w1.outputs[0], w2.outputs[0], "MULTIPLY")
    mp3 = new("Mapping")
    link(uv, mp3.inputs[0])
    mp3.inputs[3].default_value = (66.0, 4.0, 1.0)
    fleck = new("TexWave", wave_type="BANDS", bands_direction="DIAGONAL", in_Scale=0.5)
    link(mp3, fleck.inputs[0])
    dirt = new("TexNoise", in_Scale=30.0, in_Detail=6.0)
    link(coords(1.0), dirt.inputs[0])
    col = mix(ramp(fleck, [(0.86, 0.0), (0.93, 1.0)]).outputs[0], (0.52, 0.50, 0.44), (0.055, 0.115, 0.235))
    col = mix(0.85, col, ramp(dirt, [(0.30, 0.42), (0.68, 1.0)]).outputs[0], "MULTIPLY")
    col = mix(0.6, col, ramp(weave, [(0.0, 0.45), (0.6, 1.0)]).outputs[0], "MULTIPLY")
    link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    link(bump(weave, 0.7, 0.0011), b.inputs["Normal"])
    return tube(name, pts, 0.0053, m, 10)


def knife(x, y, turn):
    """Closed: brass ends, beech between them, the back of the blade in its slot."""
    wood, b, new, link, ramp, mix, bump, coords = nodes("Beech")
    g = new("TexNoise", in_Scale=60.0, in_Detail=9.0, in_Roughness=0.6)
    link(coords((9.0, 0.7, 1.0)), g.inputs[0])
    link(ramp(g, [(0.3, (0.17, 0.075, 0.030)), (0.7, (0.37, 0.19, 0.085))]).outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.40
    ring, steel = alloy("KnifeRing", (0.50, 0.50, 0.49), 0.3), alloy("KnifeSteel", (0.42, 0.42, 0.42), 0.32)
    prof = [(0.0, -0.052), (0.0085, -0.0515), (0.0112, -0.046), (0.0104, -0.020), (0.0090, 0.010), (0.0094, 0.036), (0.0098, 0.044), (0.0, 0.0441)]
    o = lathe("Knife", prof, wood, at(x, y, 0.0085))
    o.scale = (0.98, 0.76, 1.0)
    o.rotation_euler = (math.pi / 2, 0, turn)
    r = lathe("KnifeRing", [(0.0094, 0.0342), (0.0108, 0.0346), (0.0109, 0.0445), (0.0094, 0.0450)], ring, at(x, y, 0.0085))
    r.scale, r.rotation_euler = (0.98, 0.80, 1.0), (math.pi / 2, 0, turn)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("Blade")
    bm.to_mesh(me)
    k = put("Blade", me, steel, at(x, y, 0.0085 + 0.0068), (0, 0, turn), False)
    k.scale = (0.0016, 0.074, 0.0042)


def lights():
    w = bpy.data.worlds.new("Dusk")
    bpy.context.scene.world = w
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.30, 0.42, 0.58, 1), 0.16

    def lamp(name, loc, power, colour, size):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color, d.shape, d.size = power, colour, "DISK", size
        o = bpy.data.objects.new(name, d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(o)
    # three bulbs of the string over it, and what is left of the day from the torn side
    lamp("Bulb1", (-0.42, 0.50, 0.62), 11.5, (1.0, 0.70, 0.42), 0.055)
    lamp("Bulb2", (0.22, 0.66, 0.86), 7.5, (1.0, 0.71, 0.44), 0.055)
    lamp("Bulb3", (0.92, 0.56, 0.90), 5.0, (1.0, 0.70, 0.42), 0.055)
    lamp("Day", (1.5, -0.6, 0.8), 9.0, (0.52, 0.70, 1.0), 1.1)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = next((a for a in args if not a.startswith("--")), os.path.join(ROOT, "export", "permit", "T_Plan_Table.png"))
    small = "--small" in args
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    door()
    sheet(os.environ.get("TD_SHEET", os.path.join(ROOT, "export", "permit", "T_Plan_Sheet_BC.png")))
    tape(-SHEET[0] / 2 + 6, -SHEET[1] / 2 + 10, math.radians(-42))
    tape(SHEET[0] / 2 - 8, -SHEET[1] / 2 + 8, math.radians(44))
    tape(-SHEET[0] / 2 + 8, SHEET[1] / 2 - 12, math.radians(47))
    mug(-868, -330)
    biscuit(-836, -118)
    pencil(862, 214, math.radians(-17))
    karabiner(-850, 236, math.radians(24))
    knife(884, -262, math.radians(28))
    rope([at(*p) + Vector((0, 0, 0.0056)) for p in ((-1320, 420), (-1120, 330), (-1010, 150), (-1060, -60), (-1180, -240), (-1130, -470), (-960, -600))])
    rope([at(*p) + Vector((0, 0, 0.0056)) for p in ((1330, -330), (1150, -300), (1010, -120), (1030, 90), (1140, 260), (1090, 460), (900, 600))], "Rope2")
    lights()
    cam = bpy.data.cameras.new("Cam")
    cam.type, cam.ortho_scale = "ORTHO", WIDE * PX
    o = bpy.data.objects.new("Cam", cam)
    o.location = (0, 0, 1.6)
    sc.collection.objects.link(o)
    sc.camera = o
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = (1280, 540) if small else (3840, 1620)
    sc.cycles.samples = 40 if small else 320
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - High Contrast"
    sc.view_settings.exposure = float(os.environ.get("TD_EXPOSE", "0.12"))
    if not small:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = kind
                pr.get_devices()
                for d in pr.devices:
                    d.use = d.type == kind
                if any(d.use for d in pr.devices):
                    sc.cycles.device = "GPU"
                    break
            except TypeError:
                continue
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("[TD plan table]", out, sc.cycles.device)


if __name__ == "__main__":
    main()
