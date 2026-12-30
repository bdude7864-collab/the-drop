# ==========================================================================
#  THE DROP  -  fallen plane leaves (Blender 5.3)
#    blender -b --factory-startup -P blender/td_plants_leaves.py -- export     ->  export/plants/SM_Plant_Leaves*.fbx
#    blender -b --factory-startup -P blender/td_plants_leaves.py -- mush       ->  export/plants/textures/T_Plant_Mush_BC.png (with alpha)
#    blender -b --factory-startup -P blender/td_plants_leaves.py -- bed        ->  export/plants/textures/T_Plant_LeafBed_{BC,N,ORM}.png (1.2 m, tiling)
#  A week of rain has plastered them flat, washed them down the gutters and packed them against walls. Real leaf shapes, 22 to 50 triangles
#  each, lying on z = 0:
#    LeavesA, B, C   a loose patch 2.6 m along the pavement by 2.4 m across it, thick in the middle, nothing over its edge
#    LeavesFew       a dozen over the same patch, for the ground between the trees
#    LeavesGutterA, B  2.4 m of drift against a kerb (the kerb is the line y = 0, the road +Y in Unreal: -Y here), 5 cm deep, on a bed of mush
#    LeavesWallA, B  1.9 m against a wall (y = 0, the open side -Y), climbing it a little
#    LeavesPit       round a bole, inside a tree pit
#    LeavesOn<Car>   on the roof, bonnet, boot and in the wiper well of each of the city's cars, dropped onto the car's own mesh
#  Materials: M_Plant_Leaf (T_Plant_PlaneLeaf atlas; vertex colour R how rotten, B how light), M_Plant_Mush.
# ==========================================================================
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_tree_lib as t  # noqa: E402
import td_tree_planes as tp  # noqa: E402

CARS = ("CarCarter", "CarCompact", "CarHatch", "CarMilano", "CarMinivan", "CarSUV", "CarSedan", "CarWagon")
MATS = ["M_Plant_Leaf", "M_Plant_Mush"]


def leaf_size(rng):
    """Length in metres: most of them small, a few a hand wide, crumbs among them."""
    return rng.uniform(0.030, 0.055) if rng.random() < 0.16 else rng.triangular(0.055, 0.080, 0.145)


def put(M, rng, p, n, size=None, curl=None, lift=0.0015, rot=None, dark=0.0):
    """One leaf at p (metres) lying on a surface with normal n; either face up."""
    size = size or leaf_size(rng)
    curl = rng.choice((0.03, 0.10, 0.30, 0.65, 1.1), p=(0.36, 0.26, 0.19, 0.12, 0.07)) if curl is None else curl
    rot_away = rng.choice((0.0, 0.25, 0.6, 1.0), p=(0.42, 0.28, 0.20, 0.10))
    v, nn, uv, f = t.leaf(rng, size, curl=curl, fold=rng.uniform(-0.06, 0.16) * (1 + 3 * curl), inner=curl > 0.08, torn=rot_away)
    v = v - np.array((0, 0.45 * size, 0))
    n = t.unit(np.asarray(n, float))
    a = rng.uniform(0, 2 * math.pi) if rot is None else rot
    s = t.perp(n)
    x = s * math.cos(a) + np.cross(n, s) * math.sin(a)
    y = np.cross(n, x)
    B = np.stack([x, y, n])                                  # rows: the leaf's x, y, z in the world
    if rng.random() < 0.45:                                  # face down: its edges on the ground, the paler back up
        v, nn, f = v * np.array((1, 1, -1)), nn * np.array((1, 1, -1)), f[:, ::-1]
        pale = 0.08
    else:
        pale = 0.0
    v = v - np.array((0, 0, v[:, 2].min())) + np.array((0, 0, lift))
    k = int(rng.choice(4, p=(0.22, 0.45, 0.30, 0.03)))
    uv = uv * 0.5 + np.array(((k % 2) * 0.5, 0.5 - (k // 2) * 0.5))
    M.add(v @ B + np.asarray(p, float), nn @ B, uv, np.tile((rng.uniform(0, 1), 0, np.clip(rng.uniform(0.08, 0.72) - dark - 0.12 * rot_away + pale, 0, 1), 0), (len(v), 1)), f, 0)


def patch(seed, n, half=(1.3, 1.2), core=0.62):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    q = rng.normal(0, 1, (5, 2)) * np.array(half) * 0.45     # a few eddies where they have gathered
    k = 0
    while k < n:
        c = q[rng.integers(5)] if rng.random() < core else np.zeros(2)
        p = c + rng.normal(0, 1, 2) * np.array(half) * (0.24 if c.any() else 0.5)
        if abs(p[0]) > half[0] - 0.08 or abs(p[1]) > half[1] - 0.09:
            continue
        put(M, rng, (p[0], p[1], 0.0), rng.normal(0, 0.035, 3) + np.array((0, 0, 1)), lift=0.0015 + 0.003 * (k % 5) * rng.random())
        k += 1
    return M


def sheet(M, xs, ys, z, rng, slot=1):
    """The bed of mush under a drift: z(x, y) on a grid, dark, tucked into the ground at its rim."""
    X, Y = np.meshgrid(xs, ys)
    G = np.stack([X, Y, z(X, Y)], -1)
    n = t.unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    nx, ny = len(xs), len(ys)
    if n[..., 2].mean() < 0:
        n = -n
    f = []
    flip = (xs[1] - xs[0]) * (ys[1] - ys[0]) < 0
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            q = [(a, a + 1, a + nx + 1), (a, a + nx + 1, a + nx)]
            f += [(p[0], p[2], p[1]) for p in q] if flip else q
    M.add(G.reshape(-1, 3), n.reshape(-1, 3), G.reshape(-1, 3)[:, :2] / 1.2, np.tile((0.8, 0, 0.3, 0), (nx * ny, 1)), f, slot)


def drift(seed, length, width, high, n, wall=False):
    """Leaves banked against a vertical face at y = 0, the open side -Y."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    s1, s2 = rng.integers(1 << 30, size=2)

    def env(x):
        e = np.clip(1 - (np.abs(x) / (length / 2)) ** 3.0, 0, 1)
        return e * (0.72 + 0.40 * t.fbm3(np.stack([np.asarray(x), np.zeros_like(x), np.zeros_like(x)], -1), int(s1), 3, 2.0))

    def z(X, Y):
        w = width * np.clip(0.30 + 0.45 * env(X) + 0.22 * t.fbm3(np.stack([X, X * 0, X * 0], -1), int(s2) + 3, 3, 7.0), 0.05, 1.0)
        d = np.clip(1 - (-Y) / np.maximum(w, 0.05), -0.5, 1)
        h = high * env(X) * np.where(d > 0, d, 0) ** (1.25 if not wall else 1.7)
        return h + 0.007 * t.fbm3(np.stack([X, Y, np.zeros_like(X)], -1), int(s2), 3, 6.0) - np.where(d <= 0.03, 0.02, 0.0) - 0.010
    sheet(M, np.linspace(-length / 2, length / 2, 34), np.linspace(-width * 1.1, 0.0, 9), z, rng)
    k = 0
    while k < n:
        x = np.clip(rng.normal(0, 0.30), -0.5, 0.5) * length if rng.random() < 0.6 else rng.uniform(-0.49, 0.49) * length
        y = -abs(rng.normal(0, 0.42)) * width
        if y < -width * 1.25 or rng.random() > env(np.array([x]))[0] + 0.25:
            continue
        size = leaf_size(rng)
        y = min(y, -size * 0.32)
        e = 0.03
        h = float(z(np.array([x]), np.array([y]))[0])
        gx = float(z(np.array([x + e]), np.array([y]))[0] - z(np.array([x - e]), np.array([y]))[0]) / (2 * e)
        gy = float(z(np.array([x]), np.array([y + e]))[0] - z(np.array([x]), np.array([y - e]))[0]) / (2 * e)
        nn = np.array((-np.clip(gx, -1, 1), -np.clip(gy, -1.2, 1.2), 1.0)) + rng.normal(0, 0.10, 3)
        put(M, rng, (x, y, max(h, 0.0)), nn, size, lift=0.002 + 0.008 * rng.random(), dark=0.1 * rng.random())
        k += 1
    if wall:                                                 # a few stand on edge against it
        for _ in range(int(n * 0.10)):
            x = rng.uniform(-0.42, 0.42) * length
            put(M, rng, (x, -0.02 - 0.02 * rng.random(), high * 0.8 * float(env(np.array([x]))[0]) + 0.045), (rng.normal(0, 0.3), -1.0, rng.uniform(0.2, 0.9)),
                rng.uniform(0.06, 0.12), curl=0.3)
    return M


def pit(seed=9):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    k = 0
    while k < 88:
        p = rng.normal(0, 0.34, 2)
        r = math.hypot(*p)
        if max(abs(p[0]), abs(p[1])) > 0.56 or r < 0.25:
            continue
        put(M, rng, (p[0], p[1], 0.012 * rng.random()), rng.normal(0, 0.12, 3) + np.array((0, 0, 1)))
        k += 1
    return M


def on_car(name, seed):
    """Drops leaves on the car's own mesh and keeps those that would stay there."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "export", "city", "SM_City_%s.fbx" % name))
    obs = [o for o in bpy.data.objects if o not in before and o.type == "MESH" and not o.name.startswith(("UCX", "UBX"))]
    V, F = [], []
    for o in obs:
        k = len(V)
        V += [o.matrix_world @ v.co for v in o.data.vertices]
        F += [[k + i for i in p.vertices] for p in o.data.polygons]
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o)
    tree = BVHTree.FromPolygons(V, F)
    A = np.array(V)
    lo, hi = A.min(0), A.max(0)
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    glass = []                                               # the wells at the foot of the glass, where the wind cannot reach
    k, tries = 0, 0
    while k < 52 and tries < 5000:
        tries += 1
        x, y = rng.uniform(lo[0] + 0.12, hi[0] - 0.12), rng.uniform(lo[1] + 0.12, hi[1] - 0.12)
        h = tree.ray_cast(Vector((x, y, hi[2] + 1)), Vector((0, 0, -1)))
        if h[0] is None or h[0].z < lo[2] + 0.62:
            continue
        n = h[1] if h[1].z > 0 else -h[1]
        if n.z < 0.62:
            continue
        # a step up close by (glass above the bonnet or the boot) holds leaves; the flat of a roof only wet ones
        near = [tree.ray_cast(Vector((x + dx, y + dy, hi[2] + 1)), Vector((0, 0, -1)))[0] for dx, dy in ((0.16, 0), (-0.16, 0), (0, 0.16), (0, -0.16))]
        step = max([q.z - h[0].z for q in near if q is not None] + [0.0])
        flat = min([q.z - h[0].z for q in near if q is not None] + [0.0]) > -0.05 and len([q for q in near if q is not None]) == 4
        if not flat or rng.random() > (0.9 if step > 0.045 else 0.30):
            continue
        size = rng.uniform(0.045, 0.115)
        nn = np.array(n) + rng.normal(0, 0.05, 3)
        put(M, rng, np.array(h[0]) + np.array(n) * 0.004, nn, size, curl=rng.choice((0.02, 0.05)))
        k += 1
    return M


BUILD = {"LeavesA": lambda: patch(1, 190), "LeavesB": lambda: patch(2, 125), "LeavesC": lambda: patch(3, 74, core=0.45), "LeavesFew": lambda: patch(4, 17, core=0.0),
         "LeavesGutterA": lambda: drift(5, 2.4, 0.34, 0.060, 430), "LeavesGutterB": lambda: drift(6, 2.4, 0.24, 0.036, 260),
         "LeavesWallA": lambda: drift(7, 1.9, 0.36, 0.090, 300, True), "LeavesWallB": lambda: drift(8, 1.9, 0.24, 0.050, 165, True), "LeavesPit": pit}


def mush():
    """Rotted leaves pressed into the pavement, from above: colour with alpha, 2.4 m square."""
    sc = bpy.context.scene
    M = t.Mesh()
    rng = np.random.default_rng(77)
    k = 0
    while k < 330:
        p = rng.normal(0, 0.42, 2)
        if max(abs(p)) > 1.08:
            continue
        put(M, rng, (p[0], p[1], 0.0005 * k), (0, 0, 1), rng.uniform(0.09, 0.18), curl=0.02)
        k += 1
    ob = t.to_object(M, "Mush", ["Leaf"])
    m = ob.data.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    tx, uv, vc, mx = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix")
    tx.image = bpy.data.images.load(os.path.join(ROOT, "export", "plants", "textures", "T_Plant_PlaneLeaf_BC.png"))
    vc.layer_name = "Col"
    mx.data_type = "RGBA"
    mx.inputs[7].default_value = (0.022, 0.015, 0.010, 1)
    tr, ns, ad, ge = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMath")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 9.0, 6.0
    ge.operation, ge.inputs[1].default_value = "GREATER_THAN", 0.60
    nt.links.new(geo.outputs["Position"], ns.inputs["Vector"])
    nt.links.new(ns.outputs[0], ge.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vc.outputs[0], sep.inputs[0])
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs[3].default_value, mp.inputs[4].default_value = 0.45, 0.92
    nt.links.new(sep.outputs[0], mp.inputs[0])
    nt.links.new(mp.outputs[0], mx.inputs[0])
    nt.links.new(uv.outputs[0], tx.inputs[0])
    nt.links.new(tx.outputs[0], mx.inputs[6])
    nt.links.new(mx.outputs[2], em.inputs[0])
    nt.links.new(ge.outputs[0], ad.inputs[0])
    nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(tr.outputs[0], ad.inputs[2])
    nt.links.new(ad.outputs[0], out.inputs[0])
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2.4
    cam.location = (0, 0, 3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 32, False
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 1536
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.render.filepath = os.path.join(ROOT, "export", "plants", "textures", "T_Plant_Mush_BC.png")
    bpy.ops.render.render(write_still=True)


def bed(S=0.6):
    """What lies under a drift: leaves on leaves, 1.2 m square, tiling, lit by nothing but a white sky."""
    sc = bpy.context.scene
    rng = np.random.default_rng(88)
    M = t.Mesh()
    for k in range(1500):
        A = t.Mesh()
        put(A, rng, (0, 0, 0), rng.normal(0, 0.10, 3) + np.array((0, 0, 1)), lift=0.00004 * k, dark=0.1)
        V, N, UV, C, F, _ = A.arrays()
        x, y = rng.uniform(-S, S, 2)
        for ox in (-2 * S, 0, 2 * S):
            for oy in (-2 * S, 0, 2 * S):
                if abs(x + ox) < S + 0.15 and abs(y + oy) < S + 0.15:
                    M.add(V + np.array((x + ox, y + oy, 0)), N, UV, C, F, 0)
    ob = t.to_object(M, "Bed", ["Bed"])
    m = ob.data.materials[0]
    m.use_nodes = True
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2 * S
    cam.location = (0, 0, 3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 40, False
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    tex = os.path.join(ROOT, "export", "plants", "textures")
    for what in ("BC", "N"):
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        if what == "BC":
            tx, uv, vc, sep, k, df = [nt.nodes.new("ShaderNode" + q) for q in ("TexImage", "UVMap", "VertexColor", "SeparateColor", "VectorMath", "BsdfDiffuse")]
            tx.image = bpy.data.images.load(os.path.join(tex, "T_Plant_PlaneLeaf_BC.png"))
            vc.layer_name = "Col"
            ad = nt.nodes.new("ShaderNodeMath")
            ad.operation, ad.inputs[1].default_value = "ADD", 0.55
            k.operation = "SCALE"
            nt.links.new(uv.outputs[0], tx.inputs[0])
            nt.links.new(vc.outputs[0], sep.inputs[0])
            nt.links.new(sep.outputs[2], ad.inputs[0])
            nt.links.new(tx.outputs[0], k.inputs[0])
            nt.links.new(ad.outputs[0], k.inputs[3])
            nt.links.new(k.outputs[0], df.inputs[0])
            nt.links.new(df.outputs[0], out.inputs[0])
        else:
            geo, mp, em = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeEmission")
            mp.operation = "MULTIPLY_ADD"
            mp.inputs[1].default_value, mp.inputs[2].default_value = (0.5, -0.5, 0.5), (0.5, 0.5, 0.5)
            nt.links.new(geo.outputs["Normal"], mp.inputs[0])
            nt.links.new(mp.outputs[0], em.inputs[0])
            nt.links.new(em.outputs[0], out.inputs[0])
            sc.view_settings.view_transform = "Raw"
        sc.render.filepath = os.path.join(tex, "T_Plant_LeafBed_%s.png" % what)
        bpy.ops.render.render(write_still=True)
    im = bpy.data.images.new("T_Plant_LeafBed_ORM", 64, 64)   # one roughness will do for something always in shade
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.tile((1.0, 0.78, 0.5, 1.0), 64 * 64).astype(np.float32))
    im.filepath_raw, im.file_format = os.path.join(tex, "T_Plant_LeafBed_ORM.png"), "PNG"
    im.save()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["export"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if argv[0] == "bed":
        bed()
        print('@@JSON@@{"bed": 1}')
        return
    if argv[0] == "mush":
        mush()
        print('@@JSON@@{"mush": 1}')
        return
    out = {}
    jobs = dict(BUILD)
    for i, c in enumerate(CARS):
        jobs["LeavesOn" + c] = lambda c=c, i=i: on_car(c, 40 + i)
    for name in argv[1:] or list(jobs):
        M = jobs[name]()
        used = sorted({int(m) for a in M.m for m in np.unique(a)})
        ob = t.to_object(M, "SM_Plant_" + name, [MATS[u] for u in used])
        tp.export(ob)
        z = np.array([v.co for v in ob.data.vertices])
        out[name] = [len(ob.data.polygons), z.min(0).round(2).tolist(), z.max(0).round(2).tolist()]
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
