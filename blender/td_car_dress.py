"""THE DROP - what the bought-in parked cars lack for a British street (Blender 5.3, headless).

    blender -b --factory-startup -P blender/td_car_dress.py [-- only=SM_City_CarWagon out=<folder>]

Takes export/city/SM_City_Car*.fbx as blender/td_cars_sketchfab.py wrote them and writes them back with
  - a rubber seal round every pane (slot M_City_CarSeal): a 2 mm bead that lies half on the glass and half on the bodywork
  - number plates (slot M_City_CarPlate), 520 x 111 mm, bent a little with the bumper. Their UVs span one whole plate; the material
    picks one of the 18 registrations of T_City_CarPlates per parked car, white in front and yellow behind (td_ue_city.py)
  - without the American plates, the badges and the clear covers over the lamps (they were drawn as dark glass)
Seals and plates that are already there are taken off first, so it is safe to run again. The meshes keep their origin and size.
export/city/cars/cars.json gets, per car and in cm: "wheels" [front x, rear x, height of the centre, radius] for the road dirt and
the brake dust, and "cabin" (windscreen, rear window, sides, pillars) for the seats that the glass shows dimly.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.environ.get("TD_ROOT") or os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
CITY = os.path.join(ROOT, "export", "city")
SEAL, PLATE = "M_City_CarSeal", "M_City_CarPlate"
OFF = ("Numberplates", "Carbadges")                    # faces of these materials go
# where the plates sit: height of the middle, front and rear (m)
PLATES = {"SM_City_CarHatch": (0.50, 0.43), "SM_City_CarCompact": (0.37, 0.40), "SM_City_CarSedan": (0.49, 0.685),
          "SM_City_CarWagon": (0.49, 0.715), "SM_City_CarMinivan": (0.47, 0.635), "SM_City_CarSUV": (0.595, 0.88),
          "SM_City_CarMilano": (0.42, 0.765), "SM_City_CarCarter": (0.45, 0.765)}
W, H = 0.520, 0.111


def log(*a):
    print("[car dress]", *a)


def key(c):
    return (round(c.x * 4000), round(c.y * 4000), round(c.z * 4000))


class Mesh:
    """New faces with their own slot and UVs, added to the car at the end."""
    def __init__(self):
        self.v, self.f, self.slot, self.uv = [], [], [], []

    def quad(self, pts, slot, uvs=None):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.slot.append(slot)
        self.uv.append(uvs or [(0.5, 0.5)] * len(pts))


def names(ob):
    return [s.material.name.split(".")[0] if s.material else "" for s in ob.material_slots]


def strip(ob, slots):
    """Deletes the faces of these slots (and their loose vertices); the slots stay behind empty and go at the export."""
    me = ob.data
    bad = {p.index for p in me.polygons if p.material_index in slots}
    if not bad:
        return
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bad], context='FACES')
    bm.to_mesh(me)
    bm.free()


def drop_empty_slots(ob):
    me = ob.data
    used = sorted({p.material_index for p in me.polygons})
    mats = [ob.material_slots[i].material for i in used]
    at = {old: new for new, old in enumerate(used)}
    idx = [at[p.material_index] for p in me.polygons]
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)


def panes(me, glass):
    """Every pane as (faces, boundary loop): the loop is a closed list of (position, glass normal, body normal, out over the body)."""
    pos, faces_at = {}, {}
    for p in me.polygons:
        ks = [key(me.vertices[i].co) for i in p.vertices]
        for i, k in zip(p.vertices, ks):
            pos.setdefault(k, me.vertices[i].co.copy())
        for a, b in zip(ks, ks[1:] + ks[:1]):
            faces_at.setdefault((min(a, b), max(a, b)), []).append((p.index, a, b))
    root = {}

    def find(a):
        while root.setdefault(a, a) != a:
            a = root[a]
        return a
    for p in me.polygons:
        if p.material_index in glass:
            ks = [key(me.vertices[i].co) for i in p.vertices]
            for k in ks[1:]:
                root[find(k)] = find(ks[0])
    groups = {}
    for p in me.polygons:
        if p.material_index in glass:
            groups.setdefault(find(key(me.vertices[p.vertices[0]].co)), []).append(p.index)
    out = []
    for fs in groups.values():
        inside = set(fs)
        nxt = {}
        for e, users in faces_at.items():
            own = [u for u in users if u[0] in inside]
            if len(own) == 1:
                fi, a, b = own[0]
                other = next((me.polygons[u[0]] for u in users if u[0] not in inside and me.polygons[u[0]].normal.dot(me.polygons[fi].normal) > 0.2), None)
                nxt[a] = (b, me.polygons[fi].normal.copy(), other.normal.copy() if other else None)
        while nxt:
            start = next(iter(nxt))
            loop, k = [], start
            while k in nxt:
                b, ng, nb = nxt.pop(k)
                loop.append((pos[k], ng, nb))
                k = b
            out.append((fs, loop))
    return out


def bead(mesh, loop):
    """A closed rubber bead along a pane's edge. Faces run counter-clockwise, so the glass lies to the left of every edge."""
    n = len(loop)
    segs = []
    for i in range(n):
        p, ng, nb = loop[i]
        q = loop[(i + 1) % n][0]
        t = q - p
        if t.length < 1e-5:
            continue
        t.normalize()
        nb = nb or ng
        segs.append((p, t, ng, nb, ng.cross(t).normalized(), t.cross(nb).normalized()))        # into the glass, out over the body
    m = len(segs)
    if m < 3:
        return 0
    rings = []
    for i in range(m):
        a, b = segs[i - 1], segs[i]
        p = b[0]

        def mitre(u, v):
            w = u + v
            if w.length < 0.2:
                return v.copy()
            w.normalize()
            return w / max(w.dot(v), 0.55)
        inn, outw = mitre(a[4], b[4]), mitre(a[5], b[5])
        ng, nb = (a[2] + b[2]).normalized(), (a[3] + b[3]).normalized()
        up = (ng + nb).normalized()
        low = 0.5 * (abs(a[1].x) + abs(b[1].x)) > 0.8 and outw.z < -0.5                    # the wiper seal along the foot of a side window is wider
        wide = 0.0125 if low else 0.0085
        rings.append([p + inn * 0.0060 + ng * 0.0006, p + inn * 0.0045 + ng * 0.0017, p + up * 0.0021, p + outw * (wide - 0.002) + nb * 0.0019, p + outw * wide + nb * 0.0004])
    for i in range(m):
        r, s = rings[i], rings[(i + 1) % m]
        for j in range(4):
            mesh.quad([r[j], r[j + 1], s[j + 1], s[j]], SEAL)
    return m


def plate(mesh, bvh, sx, z):
    """One number plate against the front (sx 1) or the back (-1), leaning and bent as the bodywork behind it."""
    hits = []
    for i in range(-6, 7):
        for dz in (-0.05, -0.025, 0.0, 0.025, 0.05):
            h = bvh.ray_cast(Vector((sx * 4.0, i * W / 12.0, z + dz)), Vector((-sx, 0, 0)))
            if h[0] is not None:
                hits.append((i * W / 12.0, dz, h[0].x * sx))
    mid = [h for h in hits if abs(h[0]) < 0.12]
    x0 = max(h[2] for h in mid)
    good = [h for h in hits if h[2] > x0 - 0.07]
    # x = c + lean * dz - bend * y^2, no more bend than such a plate takes
    lean = sum((h[2] - x0) * h[1] for h in mid) / max(sum(h[1] ** 2 for h in mid), 1e-9)
    lean = max(-0.18, min(0.18, lean))
    ends = [h for h in good if abs(h[0]) > 0.2]
    bend = max(0.0, min(0.32, (x0 - (sum(h[2] for h in ends) / len(ends) if ends else x0)) / 0.053))
    c = max(h[2] - lean * h[1] + bend * h[0] ** 2 for h in good) + 0.0025
    cols = 10

    def at(u, v, out):
        y, dz = (u - 0.5) * W, (v - 0.5) * H
        n = Vector((1.0, 2.0 * bend * y, -lean)).normalized()
        p = Vector((c + lean * dz - bend * y * y, y, z + dz)) + n * out
        return Vector((p.x * sx, p.y * sx, p.z))                                    # the rear one is the front one turned round
    T = 0.0035
    for i in range(cols):
        u0, u1 = i / cols, (i + 1) / cols
        mesh.quad([at(u0, 0, T), at(u1, 0, T), at(u1, 1, T), at(u0, 1, T)], PLATE, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
        for v, w in ((0, -1), (1, 1)):                                                      # the acrylic's edge
            q = [at(u0, v, -0.002), at(u1, v, -0.002), at(u1, v, T), at(u0, v, T)]
            mesh.quad(q if w < 0 else q[::-1], PLATE, [(u0, v)] * 4)
    for u in (0, 1):
        q = [at(u, 0, -0.002), at(u, 0, T), at(u, 1, T), at(u, 1, -0.002)]
        mesh.quad(q if u == 0 else q[::-1], PLATE, [(u, 0.5)] * 4)
    return c, lean, bend


def wheel_params(me, slots):
    pts = [me.vertices[i].co for p in me.polygons if p.material_index in slots for i in p.vertices]
    out = []
    for s in (1, -1):
        q = [p for p in pts if p.x * s > 0 and p.y > 0]
        lo, hi = [min(p[k] for p in q) for k in range(3)], [max(p[k] for p in q) for k in range(3)]
        out.append(((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, (hi[2] - lo[2]) / 2))
    return [round(100 * v, 1) for v in (out[0][0], out[1][0], out[0][1], out[0][2])]


def cabin_params(found):
    """The windscreen's and the rear window's foot and head, the sides' half width at foot and head, and the pillars: cm."""
    box = []
    for fs, loop in found:
        ps = [p for p, _, _ in loop]
        box.append(([min(p[k] for p in ps) for k in range(3)], [max(p[k] for p in ps) for k in range(3)], ps))
    across = [b for b in box if b[1][1] - b[0][1] > 0.8]
    sides = sorted((b for b in box if b[1][1] - b[0][1] <= 0.8 and b[1][1] > 0), key=lambda b: -b[1][0])
    ws, rw = max(across, key=lambda b: b[1][0]), min(across, key=lambda b: b[0][0])

    def foot_head(b):
        lo, hi = b[0][2], b[1][2]
        near = [p for p in b[2] if abs(p.y) < 0.62 * max(abs(q.y) for q in b[2]) + 0.05] or b[2]
        f = min(near, key=lambda p: p.z)
        h = max(near, key=lambda p: p.z)
        return [f.x, lo, h.x, hi]
    zb, zt = min(b[0][2] for b in sides), max(b[1][2] for b in sides)
    yb, yt = max(b[1][1] for b in sides), min(b[0][1] for b in sides)
    gaps = [(a[0][0] + b[1][0]) / 2 for a, b in zip(sides, sides[1:]) if a[0][0] - b[1][0] > -0.35]
    gaps = (gaps + [-9.0, -9.0])[:2] if len(sides) > 1 else [-9.0, -9.0]
    f = [round(100 * v, 1) for v in foot_head(ws) + foot_head(rw) + [yb, zb, yt, zt] + gaps + [min(b[0][0] for b in sides), max(b[1][0] for b in sides)]]
    return f


def dress(name, src, dst, info):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src)
    ob = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    me = ob.data
    nm = names(ob)
    strip(ob, {i for i, n in enumerate(nm) if n in (SEAL, PLATE) or any(k in n for k in OFF)})
    kinds = info["materials"]
    glass = {i for i, n in enumerate(nm) if kinds.get(n, {}).get("kind") == "glass"}
    found = panes(me, glass)
    lamps = [f for f in found if max(p.z for p, _, _ in f[1]) < 0.95]                        # clear covers over the lamps
    found = [f for f in found if f not in lamps]
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    new = Mesh()
    beads = sum(bead(new, loop) for _, loop in found)
    zf, zr = PLATES[name]
    pf, pr = plate(new, bvh, 1, zf), plate(new, bvh, -1, zr)
    info["cars"][name]["wheels"] = wheel_params(me, {i for i, n in enumerate(nm) if "Whe" in n or "Tire" in n})
    info["cars"][name]["cabin"] = cabin_params(found)
    if lamps:
        gone = {i for fs, _ in lamps for i in fs}
        spare = len(ob.material_slots)
        me.materials.append(bpy.data.materials.new("spare"))
        for i in gone:
            me.polygons[i].material_index = spare
        strip(ob, {spare})
    # the new faces, as a second object joined on
    add = bpy.data.meshes.new("dress")
    add.from_pydata(new.v, [], new.f)
    for s in (SEAL, PLATE):
        add.materials.append(bpy.data.materials.new(s))
    add.polygons.foreach_set("material_index", [0 if s == SEAL else 1 for s in new.slot])
    uv = add.uv_layers.new(name=me.uv_layers[0].name if me.uv_layers else "UVMap")
    flat = [c for q in new.uv for u in q for c in u]
    uv.data.foreach_set("uv", flat)
    ob2 = bpy.data.objects.new("dress", add)
    bpy.context.scene.collection.objects.link(ob2)
    for p in add.polygons:
        p.use_smooth = p.material_index == 0
    for o in bpy.context.scene.objects:
        o.select_set(o in (ob, ob2))
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob, ob2], selected_editable_objects=[ob, ob2]):
        bpy.ops.object.join()
    drop_empty_slots(ob)
    for s in ob.material_slots:                                                                 # "MC_x.001" would be a new slot in the game
        n = s.material.name.split(".")[0]
        if s.material.name != n:
            old = bpy.data.materials.get(n)
            if old is not None and old is not s.material:
                old.name = n + "_old"
            s.material.name = n
    ob.name = me.name = name
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_triangles=True,
                             use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type='SRGB', path_mode='AUTO')
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    info["cars"][name]["tris"] = tris
    info["cars"][name]["materials"] = [s.material.name for s in ob.material_slots]
    log(name, "%d triangles, %d panes, %d seal pieces, %d lamp covers off" % (tris, len(found), beads, len(lamps)))
    log("   plates: front x %.3f lean %.2f bend %.2f, rear x %.3f lean %.2f bend %.2f" % (pf + pr))
    log("   wheels", info["cars"][name]["wheels"], "cabin", info["cars"][name]["cabin"])


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [a for a in sys.argv[1:] if "=" in a]
    opt = [a.split("=", 1) for a in argv if "=" in a]
    only = [v for k, v in opt if k == "only"]
    out = next((v for k, v in opt if k == "out"), CITY)
    path = os.path.join(CITY, "cars", "cars.json")
    with open(path) as fh:
        info = json.load(fh)
    for name in PLATES:
        if only and name not in only:
            continue
        dress(name, os.path.join(CITY, name + ".fbx"), os.path.join(out, name + ".fbx"), info)
    with open(os.path.join(out, "cars", "cars.json") if out != CITY else path, "w") as fh:
        json.dump(info, fh, indent=1)
    log("done")


main()
