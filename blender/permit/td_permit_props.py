"""THE DROP - what stands in the Rim Base in mission 2.1: the map table, ropes in coils and on pegs, the weather mast, the string of bulbs, the prints on the wall.

    blender -b -P blender/permit/td_permit_props.py -- [table ropes mast bulbs proof]        (or python with the bpy module)

The table is the one of the plan's picture (td_plan_table.py), made of the same pieces at the same places, so what he sees when he bends over it is what stood there before.
Every piece gets its look from procedural materials that are baked here: export/permit/SM_Permit_*.fbx with T_Permit_*_BC, _N (DirectX) and _ORM.
Origin: on the floor, in the middle; the coils' and the prints' on the wall behind them; X to the front.
"""
import math
import os
import random
import sys

import bpy
import bmesh  # noqa: E402
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import td_plan_table as T  # noqa: E402

OUT = os.environ.get("TD_OUT", os.path.join(ROOT, "export", "permit"))
R = random.Random(212)
TOP = 0.76                      # m: the door's upper side


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = False
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
        except TypeError:
            continue
        for d in pr.devices:
            d.use = d.type == kind
        if any(d.use for d in pr.devices):
            sc.cycles.device = "GPU"
            break


def mesh_of(objs):
    """Curves and modifiers become plain meshes with their places in them."""
    bpy.context.view_layer.update()
    out = []
    deps = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.hide_render:
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        me.transform(o.matrix_world)
        n = bpy.data.objects.new(o.name + "_m", me)
        bpy.context.scene.collection.objects.link(n)
        out.append(n)
    for o in objs:
        bpy.data.objects.remove(o)
    return out


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def unwrap(o, margin=0.004, angle=66.0):
    while len(o.data.uv_layers) > 0 and "UVMap" not in o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])
    lay = o.data.uv_layers.get("Bake") or o.data.uv_layers.new(name="Bake")
    o.data.uv_layers.active = lay
    lay.active_render = False
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.4)
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(o, name, w, h, samples=12):
    """Colour, normal, and AO/roughness/metal in one, for everything o is made of, into its last UV map."""
    sc = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    got = {}
    for what, kind, data in (("BC", "DIFFUSE", False), ("ROUGH", "ROUGHNESS", True), ("N", "NORMAL", True), ("AO", "AO", True), ("METAL", "EMIT", True)):
        img = bpy.data.images.new("%s_%s" % (name, what), w, h, alpha=False, float_buffer=False, is_data=data)
        undo = []
        for m in {s.material for s in o.material_slots if s.material}:
            t = m.node_tree
            n = t.nodes.new("ShaderNodeTexImage")
            n.image = img
            for q in t.nodes:
                q.select = False
            n.select = True
            t.nodes.active = n
            undo.append((t, n, None, None))
            if what == "METAL":
                b = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED")
                e = t.nodes.new("ShaderNodeEmission")
                k = b.inputs["Metallic"]
                if k.is_linked:
                    t.links.new(k.links[0].from_socket, e.inputs[0])
                else:
                    e.inputs[0].default_value = (k.default_value,) * 3 + (1.0,)
                s = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL")
                t.links.new(e.outputs[0], s.inputs[0])
                undo.append((t, e, b, s))
            if what == "BC":                                   # metals have a colour too
                b = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED")
                keep = [(l.from_socket, l.to_socket) for l in t.links if l.to_socket == b.inputs["Metallic"]]
                was = b.inputs["Metallic"].default_value
                for l in [l for l in t.links if l.to_socket == b.inputs["Metallic"]]:
                    t.links.remove(l)
                b.inputs["Metallic"].default_value = 0.0
                undo.append((t, "metal", (b, was), keep))
        sc.cycles.samples = 48 if what == "AO" else samples
        sc.render.bake.margin = 8
        kw = dict(pass_filter={"COLOR"}) if kind == "DIFFUSE" else {}
        if kind == "NORMAL":
            kw = dict(normal_space="TANGENT", normal_g="NEG_Y")      # DirectX, as Unreal wants it
        bpy.ops.object.bake(type=kind, use_clear=True, **kw)
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        got[what] = px.reshape(h, w, 4)[::-1, :, :3].copy()
        for t, n, b, s in undo:
            if n == "metal":
                b[0].inputs["Metallic"].default_value = b[1]
                for f, to in s:
                    t.links.new(f, to)
                continue
            if b is not None:
                t.links.new(b.outputs[0], s.inputs[0])
            t.nodes.remove(n)
        bpy.data.images.remove(img)
    write(name + "_BC", got["BC"], True)
    write(name + "_N", got["N"], False)
    write(name + "_ORM", np.dstack([got["AO"][..., 0], got["ROUGH"][..., 0], got["METAL"][..., 0]]), False)


def write(name, a, srgb):
    """An 8-bit picture; colours are sRGB values already."""
    h, w = a.shape[:2]
    img = bpy.data.images.new("w_" + name, w, h, alpha=False, float_buffer=False, is_data=not srgb)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 1)[::-1]
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw, img.file_format = os.path.join(OUT, "T_Permit_%s.png" % name), "PNG"
    img.save()
    bpy.data.images.remove(img)


def one_material(o, name, uv="Bake"):
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    for p in o.data.polygons:
        p.material_index = 0
    for l in [l.name for l in o.data.uv_layers if l.name != uv]:
        o.data.uv_layers.remove(o.data.uv_layers[l])
    if o.data.uv_layers:
        o.data.uv_layers[0].name = "UVMap"


def export(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        t = o.modifiers.new("Tri", "TRIANGULATE")
        t.keep_custom_normals = True
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SM_Permit_%s.fbx" % name), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
                             axis_forward="-Y", axis_up="Z", global_scale=1.0, apply_unit_scale=True, bake_anim=False, add_leaf_bones=False)
    lo = [min(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)]
    hi = [max(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)]
    print("[TD permit] SM_Permit_%-10s %6d tris  %s" % (name, sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons), " x ".join("%.2f" % (b - a) for a, b in zip(lo, hi))), flush=True)


# ------------------------------------------------------------------ materials
def pine():
    m, b, new, link, ramp, mix, bump, coords = T.nodes("Pine")
    g = new("TexNoise", in_Scale=6.0, in_Detail=11.0, in_Roughness=0.62, in_Distortion=0.6)
    link(coords((9.0, 9.0, 1.1)), g.inputs[0])
    d = new("TexNoise", in_Scale=9.0, in_Detail=6.0)
    link(coords(1.0), d.inputs[0])
    col = ramp(g, [(0.28, (0.22, 0.125, 0.055)), (0.52, (0.42, 0.27, 0.135)), (0.75, (0.53, 0.37, 0.205))]).outputs[0]
    link(mix(0.75, col, ramp(d, [(0.33, 0.42), (0.62, 1.0)]).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.74
    link(bump(g.outputs[0], 0.3, 0.0008), b.inputs["Normal"])
    return m


def steel(name="Galv", colour=(0.42, 0.43, 0.44), rough=0.48, rust=0.0):
    m, b, new, link, ramp, mix, bump, coords = T.nodes(name)
    v = new("TexVoronoi", in_Scale=90.0)
    link(coords(1.0), v.inputs["Vector"])
    n = new("TexNoise", in_Scale=24.0, in_Detail=9.0, in_Roughness=0.7)
    link(coords(1.0), n.inputs[0])
    sp = mix(0.55, colour, ramp(v, [(0.15, 0.34), (0.85, 0.66)], 1).outputs[0], "OVERLAY")      # the zinc's flowers: light and dark, not coloured
    k = ramp(n, [(0.62 - 0.2 * rust, 0.0), (0.74 - 0.2 * rust, 1.0)]).outputs[0]
    link(mix(k, colour if rust else sp, (0.16, 0.070, 0.030) if rust else (0.26, 0.25, 0.24)), b.inputs["Base Color"])
    link(mix(k, (rough,) * 3, (0.86,) * 3), b.inputs["Roughness"])
    link(mix(k, (1.0, 1.0, 1.0), (0.1, 0.1, 0.1)), b.inputs["Metallic"])
    link(bump(n.outputs[0], 0.2, 0.0004), b.inputs["Normal"])
    return m


def plastic(name, colour, rough=0.42, dirt=0.6):
    m, b, new, link, ramp, mix, bump, coords = T.nodes(name)
    n = new("TexNoise", in_Scale=22.0, in_Detail=9.0, in_Roughness=0.68)
    link(coords(1.0), n.inputs[0])
    link(mix(dirt, colour, ramp(n, [(0.32, 0.40), (0.60, 1.0)]).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    link(ramp(n, [(0.30, min(1.0, rough + 0.35)), (0.65, rough)]).outputs[0], b.inputs["Roughness"])
    link(bump(n.outputs[0], 0.12, 0.0003), b.inputs["Normal"])
    return m


def cube(name, size, loc, mat, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = T.put(name, me, mat, loc, rot, smooth=False)
    if bevel:
        k = o.modifiers.new("Bevel", "BEVEL")
        k.width, k.segments = bevel, 2
    return o


def cyl(name, r, a, b, mat, steps=20, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=steps, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    return T.put(name, me, mat, (a + b) / 2, d.to_track_quat("Z", "Y").to_euler(), smooth=True)


# ------------------------------------------------------------------ the table
def table():
    fresh()
    # the door, with its material's own coordinates (the middle of its upper side is nought), thick, its edges worn
    T.door()
    flat = bpy.data.objects["Door"]
    paint = flat.data.materials[0]
    bpy.data.objects.remove(flat)
    top = cube("Top", (1.90, 0.76, 0.044), (0, 0, -0.022), paint, bevel=0.003)
    wood = pine()
    legs = []
    for sx in (-0.62, 0.62):
        x = sx
        legs.append(cube("Beam", (0.044, 0.70, 0.070), (x, 0, -0.044 - 0.035), wood, bevel=0.003))
        for sy in (-0.29, 0.29):
            for lean in (-1, 1):
                a, b_ = Vector((x + lean * 0.024, sy, -0.075)), Vector((x + lean * 0.185, sy * 1.10, -TOP + 0.012))
                d = b_ - a
                legs.append(cube("Leg", (0.036, 0.058, d.length), (a + b_) / 2, wood, d.to_track_quat("Z", "Y").to_euler(), bevel=0.003))
        for lean in (-1, 1):
            legs.append(cube("Rail", (0.020, 0.60, 0.050), (x + lean * 0.125, 0, -0.50), wood, (0, lean * -0.21, 0), bevel=0.002))
    lock = steel("LockPlate", (0.34, 0.25, 0.12), 0.42, 0.5)
    legs += [cube("Plate", (0.062, 0.016, 0.004), (0.90, 0.02, 0.0015), lock, bevel=0.0008)]
    big = join(mesh_of([top] + legs), "SM_Permit_Table")
    unwrap(big, 0.003)
    bake(big, "Table", 2048, 2048)
    one_material(big, "MI_Permit_Table")
    # the sheet: fewer points than for the picture, its own texture
    T.sheet(os.environ.get("TD_SHEET", os.path.join(ROOT, "export", "permit", "T_Plan_Sheet_BC.png")))
    s = bpy.data.objects["Sheet"]
    s.modifiers.clear()
    k = s.modifiers.new("Less", "DECIMATE")
    k.ratio = 0.045
    sheet = join(mesh_of([s]), "Sheet")
    one_material(sheet, "MI_Permit_Sheet", "UVMap")
    # and what lies on it
    T.tape(-T.SHEET[0] / 2 + 6, -T.SHEET[1] / 2 + 10, math.radians(-42))
    T.tape(T.SHEET[0] / 2 - 8, -T.SHEET[1] / 2 + 8, math.radians(44))
    T.tape(-T.SHEET[0] / 2 + 8, T.SHEET[1] / 2 - 12, math.radians(47))
    T.mug(-868, -330)
    T.biscuit(-836, -118)
    T.pencil(862, 214, math.radians(-17))
    T.karabiner(-850, 236, math.radians(24))
    T.knife(884, -262, math.radians(28))
    small = join(mesh_of([o for o in bpy.data.objects if o not in (big, sheet)]), "Small")
    unwrap(small, 0.004)
    bake(small, "Things", 1024, 1024)
    one_material(small, "MI_Permit_Things")
    whole = [big, sheet, small]
    for o in whole:
        o.data.transform(__import__("mathutils").Matrix.Translation((0, 0, TOP)))
    export(whole, "Table")


# ------------------------------------------------------------------ ropes
def braid():
    """A tile of kernmantle: once round and 60 mm along. White with flecks; the instances tint it."""
    w, h = 256, 512
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    k = 8                                                      # strands each way
    a, b = (u * k + v * k * 2) % 1.0, (u * k - v * k * 2) % 1.0
    ia, ib = np.floor(u * k + v * k * 2), np.floor(u * k - v * k * 2)
    over = ((ia + ib) % 2) == 0
    s = np.where(over, a, b)
    along = np.where(over, b, a)
    hgt = np.sqrt(np.clip(1.0 - (2 * s - 1) ** 2, 0, 1)) * (0.75 + 0.25 * np.sin(np.pi * along))
    fib = np.random.default_rng(5).normal(0, 1, (h, w)).astype(np.float32)
    fib = 0.31 * sum(np.roll(fib, k, (0, 1)) * g for k, g in (((0, 0), 0.30), ((1, 0), 0.15), ((-1, 0), 0.15), ((0, 1), 0.15), ((0, -1), 0.15), ((1, 1), 0.05), ((-1, -1), 0.05)))
    hgt = hgt + 0.10 * fib
    fleck = np.where(over, (ia % 8 == 3), (ib % 8 == 5))
    gy, gx = np.gradient(np.pad(hgt, 1, mode="wrap"))
    gy, gx = gy[1:-1, 1:-1], gx[1:-1, 1:-1]
    n = np.dstack([-gx * 3.2, gy * -3.2 * -1, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    n[..., 1] *= -1
    write("Rope_N", n * 0.5 + 0.5, False)
    shade = 0.42 + 0.58 * np.clip(hgt, 0, 1)
    write("Rope_ORM", np.dstack([shade, 0.86 + 0.10 * (1 - np.clip(hgt, 0, 1)), np.zeros_like(shade)]), False)
    for name, base, spot in (("White", (0.70, 0.68, 0.62), (0.16, 0.27, 0.46)), ("Red", (0.52, 0.10, 0.075), (0.78, 0.74, 0.64)), ("Green", (0.17, 0.33, 0.22), (0.84, 0.66, 0.16)),
                             ("Black", (0.115, 0.115, 0.12), (0.66, 0.62, 0.55)), ("Orange", (0.72, 0.30, 0.07), (0.12, 0.12, 0.13))):
        c = np.where(fleck[..., None], np.array(spot), np.array(base)) * (0.55 + 0.45 * shade[..., None]) * (1.0 + 0.10 * fib[..., None])
        c *= 1.0 - 0.22 * np.array([0.6, 0.8, 1.0]) * np.clip(0.5 - hgt[..., None], 0, 1)      # dirt sits between the strands
        write("Rope_%s_BC" % name, c, True)


def tube(name, pts, r, mat, sides=8):
    """A rope with its texture along it, in metres: once round is one tile, 60 mm along another."""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings, at, up = [], 0.0, Vector((0, 0, 1))
    ln = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = up - d * up.dot(d)
        side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized()
        up = side
        o = d.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * k / sides) + o * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
        at += (p - pts[i - 1]).length if i else 0.0
        ln.append(at)
    for i in range(len(rings) - 1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
            f.smooth = True
            for l, (uu, vv) in zip(f.loops, ((k / sides, ln[i]), ((k + 1) / sides, ln[i]), ((k + 1) / sides, ln[i + 1]), (k / sides, ln[i + 1]))):
                l[uv].uv = (uu, vv / 0.060)
    for e, rr in ((0, rings[0]), (1, rings[-1])):
        f = bm.faces.new(rr if e else rr[::-1])
        for l in f.loops:
            l[uv].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    return T.put(name, me, bpy.data.materials.get(mat) or bpy.data.materials.new(mat), smooth=False)


def pile(metres, r):
    """Stacked as it comes out of the hand: loops of one arm's length, none on top of the last."""
    pts, long_, z, a, n = [], 0.0, r, R.uniform(0, 6), 0
    rad0 = 0.145 + 0.0009 * metres
    cx = cy = 0.0
    last = None
    show = min(metres, 24.0 + 0.36 * metres)                   # what lies underneath nobody sees
    while long_ < show:
        k = long_ / show
        rad = rad0 * (1.0 + 0.24 * math.sin(a * 0.37 + n) * math.sin(a * 0.11)) * (1.0 - 0.10 * k)
        if last is None or a // (2 * math.pi) != last:
            last = a // (2 * math.pi)
            cx, cy = cx * 0.4 + R.gauss(0, 0.030), cy * 0.4 + R.gauss(0, 0.030)
            n += 1
        h = r + (2.0 * r * 0.86) * (long_ / show) * (show / (2 * math.pi * rad0)) / 5.2 + 0.004 * math.sin(a * 2.3)
        p = Vector((cx + rad * math.cos(a), cy + rad * 0.92 * math.sin(a), h))
        if pts:
            long_ += (p - pts[-1]).length
            z = z * 0.9 + h * 0.1
        pts.append(p)
        a += 0.235
    # the end, which has run away from the rest
    d = (pts[-1] - pts[-2]).normalized()
    p = pts[-1].copy()
    for i in range(22):
        d = (d + Vector((R.gauss(0, 0.10) + 0.035 * d.y, R.gauss(0, 0.10) - 0.03 * d.x, 0))).normalized()
        p = p + d * 0.035
        p.z = max(r, p.z - 0.010)
        pts.append(p.copy())
    return pts


def peg(metres, r):
    """Butterfly coils over a peg on the wall behind it (at the origin), tied off with their own end. X is into the room."""
    loops = int(max(7, min(38, metres / 2.6)))
    pts = []
    for i in range(loops):
        side = 1 if i % 2 else -1
        f = i / max(1, loops - 1)
        long_ = 0.62 + R.gauss(0, 0.030) + 0.04 * math.sin(i * 1.7)
        wide = 0.060 + 0.030 * f + abs(R.gauss(0, 0.012))
        depth = 0.030 + 0.090 * f + R.gauss(0, 0.006)
        for k in range(17):
            a = math.pi * k / 16.0
            y = side * (0.018 + wide * math.sin(a) + 0.045 * math.sin(a) ** 2)
            z = 0.020 + 0.012 * math.cos(2 * a) - long_ * (0.5 - 0.5 * math.cos(a)) if k <= 8 else 0.020 + 0.012 * math.cos(2 * a) - long_ * (0.5 - 0.5 * math.cos(a))
            # down on one side and up again nearer the wall's middle
            t = k / 16.0
            z = 0.018 - long_ * math.sin(math.pi * t) ** 0.72
            y = side * (0.012 + wide * math.sin(math.pi * t) + 0.050 * math.sin(2 * math.pi * t) * (0.5 - t) * 2)
            pts.append(Vector((depth + 0.012 * math.sin(2 * math.pi * t), y, z)))
    # three turns round the neck and the end through the top
    neck = -0.085
    for k in range(3 * 14):
        a = 2 * math.pi * k / 14.0
        pts.append(Vector((0.075 + 0.066 * math.cos(a), 0.040 * math.sin(a), neck - 0.0125 * k / 14.0)))
    pts += [Vector((0.14, 0.01, neck + 0.03)), Vector((0.13, 0.0, neck + 0.09)), Vector((0.155, 0.02, neck + 0.05)), Vector((0.165, 0.035, neck - 0.06)), Vector((0.158, 0.05, neck - 0.19)), Vector((0.160, 0.045, neck - 0.33))]
    # rounder
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1:i + 3]
        for t in (0.0, 0.5):
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [pts[-2], pts[-1]]


ROPES = (("20", 20, 0.0045, "White"), ("40", 40, 0.0052, "Red"), ("60", 60, 0.0052, "Green"), ("100", 100, 0.0055, "Black"), ("Own", 60, 0.0052, "Orange"))


def ropes():
    fresh()
    braid()
    for name, metres, r, colour in ROPES:
        for kind, of in (("Coil", pile), ("Peg", peg)):
            fresh()
            o = tube("Rope", of(metres, r), r, "MI_Permit_Rope_" + colour, 8)
            objs = [o]
            if kind == "Coil" and name == "60":
                pass
            export(objs, "%s_%s" % (kind, name))


# ------------------------------------------------------------------ the weather mast
def mast():
    fresh()
    galv, white, black, red = steel(), plastic("White", (0.72, 0.72, 0.69), 0.38), plastic("Black", (0.030, 0.031, 0.033), 0.5), plastic("Red", (0.46, 0.045, 0.030), 0.45)
    o = [cyl("Pole", 0.0190, (0, 0, -0.55), (0, 0, 1.30), galv, 24), cyl("Pole2", 0.0145, (0, 0, 1.28), (0, 0, 2.02), galv, 24), cyl("Sleeve", 0.024, (0, 0, 1.20), (0, 0, 1.34), black, 24),
         cyl("Wing", 0.0050, (0.024, 0, 1.27), (0.060, 0, 1.27), black, 10)]
    # the clamp on the parapet: a jaw, a screw, a T-bar
    o += [cube("Jaw", (0.10, 0.070, 0.012), (0.03, 0, 0.006), galv, bevel=0.002), cube("Back", (0.012, 0.070, 0.20), (-0.026, 0, -0.095), galv, bevel=0.002), cube("Front", (0.010, 0.060, 0.15), (0.185, 0, -0.075), galv, bevel=0.002),
          cube("Bar", (0.20, 0.022, 0.012), (0.085, 0, -0.006), galv, bevel=0.002), cyl("Screw", 0.0080, (0.13, 0, -0.10), (0.27, 0, -0.10), galv, 14), cyl("T", 0.0055, (0.265, -0.055, -0.10), (0.265, 0.055, -0.10), galv, 12)]
    # arm with the vane at one end and the cups at the other: X looks into the wind
    o += [cyl("Arm", 0.0095, (-0.36, 0, 1.97), (0.36, 0, 1.97), galv, 18), cyl("VaneAxis", 0.0065, (0.33, 0, 1.97), (0.33, 0, 2.10), black, 14), cyl("VaneRod", 0.0045, (0.20, 0, 2.105), (0.47, 0, 2.105), black, 12),
          cyl("Nose", 0.011, (0.455, 0, 2.105), (0.505, 0, 2.105), black, 14, 0.003), cyl("CupAxis", 0.0075, (-0.33, 0, 1.97), (-0.33, 0, 2.09), black, 14), cyl("CupHub", 0.016, (-0.33, 0, 2.085), (-0.33, 0, 2.115), black, 18)]
    fin = bmesh.new()
    vs = [fin.verts.new(v) for v in ((0.215, 0, 2.05), (0.115, 0, 2.035), (0.095, 0, 2.185), (0.215, 0, 2.160))]
    fin.faces.new(vs)
    me = bpy.data.meshes.new("Fin")
    fin.to_mesh(me)
    f = T.put("Fin", me, red, smooth=False)
    k = f.modifiers.new("Thick", "SOLIDIFY")
    k.thickness, k.offset = 0.003, 0
    o.append(f)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4
        c, d = Vector((-0.33, 0, 2.10)), Vector((math.cos(a), math.sin(a), 0))
        o.append(cyl("Spoke", 0.0028, c, c + d * 0.062, black, 8))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=0.026)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 1e-4], context="VERTS")
        me = bpy.data.meshes.new("Cup")
        bm.to_mesh(me)
        t = Vector((-math.sin(a), math.cos(a), 0))
        q = T.put("Cup", me, black, c + d * 0.082, t.to_track_quat("X", "Z").to_euler())
        k = q.modifiers.new("Thick", "SOLIDIFY")
        k.thickness, k.offset = 0.0016, 1
        o.append(q)
    # the box with its screen, the rain funnel, a cable tied to the pole
    o += [cube("Box", (0.085, 0.13, 0.17), (0.068, 0, 0.98), white, bevel=0.006), cube("Lid", (0.006, 0.112, 0.150), (0.113, 0, 0.98), white, bevel=0.003), cube("Glass", (0.003, 0.080, 0.042), (0.117, 0, 1.012), black, bevel=0.001),
          cube("Strap", (0.050, 0.050, 0.014), (0.012, 0, 1.03), galv, bevel=0.002), cube("Strap2", (0.050, 0.050, 0.014), (0.012, 0, 0.93), galv, bevel=0.002)]
    o.append(T.lathe("Funnel", [(0.0, 1.62), (0.014, 1.62), (0.016, 1.66), (0.050, 1.72), (0.052, 1.79), (0.0495, 1.79), (0.047, 1.722), (0.013, 1.668), (0.0, 1.667)], white, (-0.085, 0, 0), 32))
    o.append(cyl("FunnelArm", 0.0055, (0, 0, 1.70), (-0.040, 0, 1.70), galv, 10))
    wire = [Vector((-0.33, 0.004, 1.975)), Vector((-0.18, 0.006, 1.955)), Vector((-0.03, 0.022, 1.93)), Vector((0.010, 0.026, 1.70)), Vector((0.006, 0.026, 1.40)), Vector((0.012, 0.030, 1.12)), Vector((0.05, 0.03, 0.875)),
            Vector((0.03, 0.05, 0.70)), Vector((0.012, 0.024, 0.45)), Vector((0.0, 0.024, 0.15)), Vector((-0.045, 0.03, 0.02)), Vector((-0.05, 0.05, -0.25)), Vector((-0.05, 0.03, -0.60))]
    o.append(T.tube("Wire", wire, 0.0032, black, 3))
    for z in (1.86, 1.55, 1.30, 0.60, 0.30):
        o.append(cyl("Tie", 0.0205 if z < 1.3 else 0.017, (0, 0, z), (0, 0, z + 0.006), white, 16))
    whole = join(mesh_of(o), "SM_Permit_Mast")
    unwrap(whole, 0.004)
    bake(whole, "Mast", 1024, 1024)
    one_material(whole, "MI_Permit_Mast")
    export([whole], "Mast")


# ------------------------------------------------------------------ the string of bulbs
def bulbs(span=4.6, n=7, sag=0.34):
    fresh()
    black = plastic("Cable", (0.028, 0.028, 0.030), 0.55, 0.4)
    brass = steel("Brass", (0.52, 0.36, 0.14), 0.36)
    line = lambda y: -sag * (1.0 - (2.0 * y / span) ** 2)      # noqa: E731
    o = [T.tube("Line", [Vector((0.006 * math.sin(i * 1.3), -span / 2 + span * i / 40.0, line(-span / 2 + span * i / 40.0))) for i in range(41)], 0.0042, black, 3)]
    glass = []
    for i in range(n):
        y = -span / 2 + span * (i + 0.5) / n
        z = line(y)
        tilt = Euler((R.gauss(0, 0.05), R.gauss(0, 0.05), 0))
        parts = [T.lathe("Holder", [(0.0, 0.012), (0.010, 0.010), (0.013, 0.0), (0.0175, -0.010), (0.0185, -0.046), (0.0165, -0.048), (0.0, -0.047)], black, (0, y, z), 20),
                 T.lathe("Cap", [(0.0128, -0.046), (0.0132, -0.050), (0.0128, -0.058), (0.0, -0.058)], brass, (0, y, z), 18)]
        g = T.lathe("Bulb", [(0.0125, -0.056), (0.0135, -0.066), (0.0195, -0.082), (0.0272, -0.100), (0.0300, -0.118), (0.0285, -0.134), (0.0215, -0.148), (0.0110, -0.1555), (0.0, -0.1572)], black, (0, y, z), 28)
        for q in parts + [g]:
            q.rotation_euler = tilt
        o += parts
        glass.append(g)
    body = join(mesh_of(o), "SM_Permit_Bulbs")
    lit = join(mesh_of(glass), "Glass")
    unwrap(body, 0.004)
    bake(body, "Bulbs", 512, 512)
    one_material(body, "MI_Permit_Bulbs")
    unwrap(lit, 0.01)
    one_material(lit, "MI_Permit_BulbGlass")
    export([body, lit], "Bulbs")
    print("[TD permit] bulbs hang at y", [round(-span / 2 + span * (i + 0.5) / n, 3) for i in range(n)], "z", [round(line(-span / 2 + span * (i + 0.5) / n) - 0.115, 3) for i in range(n)], flush=True)


# ------------------------------------------------------------------ prints on the wall
def proof():
    """Three prints 10 x 15 with a pin through each, and the strip of paper under them; the tag hangs beside it on a nail (SM_Cordon_Bolt_Tag). Origin on the wall, X out of it."""
    fresh()
    pin = plastic("Pin", (0.55, 0.05, 0.035), 0.25, 0.2)
    objs = []
    for i, (y, z, turn) in enumerate(((-0.135, 0.02, 0.05), (0.010, -0.005, -0.03), (0.150, 0.015, 0.045))):
        w, h = 0.100, 0.150
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        n = 8
        g = [[bm.verts.new((0.0012 + 0.010 * max(0.0, (b / n - 0.55)) ** 2 * 6 + 0.0016 * math.sin(a / n * 3 + i), (a / n - 0.5) * w, (0.5 - b / n) * h)) for a in range(n + 1)] for b in range(n + 1)]
        for b in range(n):
            for a in range(n):
                f = bm.faces.new((g[b][a], g[b + 1][a], g[b + 1][a + 1], g[b][a + 1]))
                f.smooth = True
                for l, (p, q) in zip(f.loops, ((a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b))):
                    l[uv].uv = ((i + p / n) / 4.0, 1.0 - (q / n))
        me = bpy.data.meshes.new("Print")
        bm.to_mesh(me)
        o = T.put("Print", me, bpy.data.materials.get("MI_Permit_Proof") or bpy.data.materials.new("MI_Permit_Proof"), (0, y, z), (turn, 0, 0), smooth=False)
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0004
        objs.append(o)
    pins = [T.lathe("Pin", [(0.0, 0.013), (0.0045, 0.0125), (0.0050, 0.010), (0.0028, 0.0075), (0.0026, 0.003), (0.0042, 0.002), (0.0042, 0.0012), (0.0, 0.0012)], pin, (0.0015, y, z), 18) for y, z in ((-0.137, 0.088), (0.012, 0.063), (0.148, 0.083))]
    for p in pins:
        p.rotation_euler = (0, math.pi / 2, 0)
    sheet = join(mesh_of(objs), "SM_Permit_Proof")
    heads = join(mesh_of(pins), "Pins")
    unwrap(heads, 0.02)
    one_material(heads, "MI_Permit_Pin")
    export([sheet, heads], "Proof")


def main():
    args = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]) if not a.startswith("-")]
    os.makedirs(OUT, exist_ok=True)
    for name, do in (("table", table), ("ropes", ropes), ("mast", mast), ("bulbs", bulbs), ("proof", proof)):
        if not args or name in args:
            do()


main()
