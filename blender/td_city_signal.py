# THE DROP - Low Bank's traffic signals (the street's realism pass): British three-aspect signals and their junction
# furniture, for the signal-controlled crossroads where Halloran Road meets the street at x -30 m (td_city_lowbank).
#   blender -b --factory-startup -P blender/td_city_signal.py   ->  export/city/<mesh>.fbx
#  SM_City_TrafficSignal      a grey 114 mm pole, 3.3 m, one black head (three 300 mm lenses under deep hoods) on a
#                             black backing board with a white border, and a push-button box at hand height.
#  SM_City_TrafficSignalPair  the junction pole: two heads back to back, no push button. Each corner's pole carries the
#                             primary signal for traffic arriving there and the secondary for traffic from across the
#                             junction, so both heads on a pole serve the same road.
#  SM_City_StopLine           the white stop line across one approach lane: 200 mm by 3.4 m, laid 12 mm proud.
#  SM_City_SignalCabinet      the controller cabinet: a painted steel double-door box on a concrete plinth, bills and tags stuck to it
#                             (td_ue_street.py, step cabinet, gives it its materials).
#  ... -P blender/td_city_signal.py -- SM_City_SignalCabinet   makes only that one.
# Lenses face +X (both ways on the pair). Origins at the foot, on the pavement. Each lens has its own material
# (M_City_SignalLensRed, ...Amber, ...Green) so the game can light it; td_ue_city_signals.py runs the sequence.
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "city")
SIGNAL_SLOTS = ("M_City_SignalPole", "M_City_SignalBody", "M_City_SignalBorder", "M_City_SignalLensRed",
                "M_City_SignalLensAmber", "M_City_SignalLensGreen")
POLE_R, POLE_H = 0.057, 3.3     # 114 mm pole
HEAD_Z = 2.35                   # bottom of the head
ASPECT = 0.33                   # one aspect's height in the housing
LENS_R = 0.15


def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def tag(slots, verts, slot):
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = slots.index(slot)


def box(bm, slots, x0, x1, y0, y1, z0, z1, slot):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    tag(slots, r["verts"], slot)
    return r["verts"]


def cyl(bm, slots, r, depth, segs, slot, m):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth)
    bmesh.ops.transform(bm, verts=res["verts"], matrix=m)
    tag(slots, res["verts"], slot)
    return res["verts"]


def hood(bm, cz, x_face):
    """A hood over a lens: the top half of a tube, 22 cm deep, open below and in front."""
    segs = 10
    ring_in, ring_out = [], []
    for i in range(segs + 1):
        a = math.pi * i / segs
        y, z = math.cos(a), math.sin(a)
        for depth, ring in ((0.0, ring_in), (0.22, ring_out)):
            ring.append((bm.verts.new((x_face + depth, (LENS_R + 0.02) * y, cz + (LENS_R + 0.02) * z)),
                         bm.verts.new((x_face + depth, (LENS_R + 0.035) * y, cz + (LENS_R + 0.035) * z))))
    body = SIGNAL_SLOTS.index("M_City_SignalBody")
    for i in range(segs):
        for k in (0, 1):   # inner and outer skins
            a0, a1 = ring_in[i][k], ring_in[i + 1][k]
            b0, b1 = ring_out[i][k], ring_out[i + 1][k]
            bm.faces.new((a0, a1, b1, b0) if k else (a0, b0, b1, a1)).material_index = body
        bm.faces.new((ring_out[i][0], ring_out[i + 1][0], ring_out[i + 1][1], ring_out[i][1])).material_index = body


def head(bm, yaw):
    """One signal head with its brackets and backing board, built facing +X, then turned to face yaw."""
    before = set(bm.verts)
    s = SIGNAL_SLOTS
    hx = POLE_R + 0.03                       # the head's back, just clear of the pole
    hw, hd = 0.36, 0.22                      # housing width (Y) and depth (X)
    hz0, hz1 = HEAD_Z, HEAD_Z + 3 * ASPECT
    for z in (hz0 + 0.12, hz1 - 0.12):       # two brackets clamp the head to the pole
        box(bm, s, POLE_R - 0.005, hx + 0.02, -0.03, 0.03, z - 0.03, z + 0.03, "M_City_SignalPole")
    box(bm, s, hx, hx + hd, -hw / 2, hw / 2, hz0, hz1, "M_City_SignalBody")
    # the backing board: black, a white border round it, just behind the lens face
    bx = hx + 0.02
    bw, bz0, bz1 = 0.64, hz0 - 0.14, hz1 + 0.14
    box(bm, s, bx, bx + 0.012, -bw / 2, bw / 2, bz0, bz1, "M_City_SignalBody")
    for (y0, y1, z0, z1) in ((-bw / 2, bw / 2, bz0, bz0 + 0.05), (-bw / 2, bw / 2, bz1 - 0.05, bz1),
                             (-bw / 2, -bw / 2 + 0.05, bz0, bz1), (bw / 2 - 0.05, bw / 2, bz0, bz1)):
        box(bm, s, bx + 0.012, bx + 0.016, y0, y1, z0, z1, "M_City_SignalBorder")
    # the three lenses, red on top, each a domed disc set into the face under its hood
    face = hx + hd
    for k, slot in enumerate(("M_City_SignalLensGreen", "M_City_SignalLensAmber", "M_City_SignalLensRed")):
        cz = hz0 + ASPECT * (k + 0.5)
        m = Matrix.Translation((face + 0.006, 0.0, cz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
        cyl(bm, s, LENS_R, 0.012, 20, slot, m)
        hood(bm, cz, face)
    new = [v for v in bm.verts if v not in before]
    bmesh.ops.rotate(bm, verts=new, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.radians(yaw), 3, "Z"))


def ucx(name, idx, x0, x1, y0, y1, z0, z1):
    cb = bmesh.new()
    bmesh.ops.create_cube(cb, size=1.0)
    for v in cb.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    cm = bpy.data.meshes.new("UCX_%s_%02d" % (name, idx))
    cb.to_mesh(cm)
    cb.free()
    col = bpy.data.objects.new(cm.name, cm)
    bpy.context.scene.collection.objects.link(col)
    return col


def finish(bm, name, slots):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for sl in slots:
        me.materials.append(mat(sl))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UV0")
    for poly in me.polygons:   # box-style projection: these are painted solid colours with grime, not textures
        n = poly.normal
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if abs(n.x) > 0.6 else ((co.x, co.z) if abs(n.y) > 0.6 else (co.x, co.y))
    return ob


def signal(name, heads, button):
    bm = bmesh.new()
    s = SIGNAL_SLOTS
    cyl(bm, s, POLE_R, POLE_H, 16, "M_City_SignalPole", Matrix.Translation((0.0, 0.0, POLE_H / 2)))
    cyl(bm, s, POLE_R + 0.01, 0.04, 16, "M_City_SignalPole", Matrix.Translation((0.0, 0.0, POLE_H + 0.02)))
    cyl(bm, s, POLE_R + 0.025, 0.12, 16, "M_City_SignalPole", Matrix.Translation((0.0, 0.0, 0.06)))   # the root collar
    for yaw in heads:
        head(bm, yaw)
    if button:   # the push-button box for the crossing, on the pole at hand height, facing the pavement (-Y)
        box(bm, s, -0.09, 0.09, -POLE_R - 0.13, -POLE_R, 1.0, 1.32, "M_City_SignalBody")
        box(bm, s, -0.05, 0.05, -POLE_R - 0.135, -POLE_R - 0.13, 1.18, 1.26, "M_City_SignalBorder")
    ob = finish(bm, name, s)
    return ob, [ucx(name, 0, -POLE_R, POLE_R, -POLE_R, POLE_R, 0.0, POLE_H)]   # the heads are out of reach


def stop_line():
    s = ("M_City_LineWhite",)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0.012)) for (x, y) in ((-0.1, -1.7), (0.1, -1.7), (0.1, 1.7), (-0.1, 1.7))]
    bm.faces.new(vs)
    return finish(bm, "SM_City_StopLine", s), []


def cabinet():
    """The signal controller: 0.95 x 0.40 x 1.15 m of painted steel on a 12 cm concrete plinth. Double doors on -Y, the one panel of its back on +Y,
    a rain lid that falls to the back, louvres under it at the ends, hinges, a lock. Bills and tags on the side nobody looks after."""
    name = "SM_City_SignalCabinet"
    s = ("M_City_SignalCabinet", "M_City_SignalPlinth", "M_Front_Prints", "M_City_SignalBody")
    paint = "M_City_SignalCabinet"
    bm = bmesh.new()
    box(bm, s, -0.525, 0.525, -0.25, 0.25, 0.0, 0.12, "M_City_SignalPlinth")
    box(bm, s, -0.472, 0.472, -0.197, 0.197, 0.12, 0.155, "M_City_SignalBody")             # the dark gap over the plinth
    body = box(bm, s, -0.475, 0.475, -0.2, 0.2, 0.15, 1.265, paint)
    lid = box(bm, s, -0.50, 0.50, -0.235, 0.225, 1.262, 1.302, paint)
    for v in lid:                                                                          # it falls 25 mm to the back
        if v.co.z > 1.29 and v.co.y > 0:
            v.co.z -= 0.025
    for side in (-1, 1):
        for x0, x1 in ((-0.452, -0.004), (0.004, 0.452)) if side < 0 else ((-0.452, 0.452),):       # two doors, and one panel at the back
            d = box(bm, s, x0, x1, *sorted((side * 0.2, side * 0.212)), 0.175, 1.235, paint)
            e = {e for v in d for e in v.link_edges}
            bmesh.ops.bevel(bm, geom=list(e), offset=0.004, segments=2, affect='EDGES')
        for x in ((-0.462, 0.462) if side < 0 else (-0.462,)):                              # hinges
            for z in (0.32, 0.70, 1.08):
                box(bm, s, x - 0.011, x + 0.011, *sorted((side * 0.2, side * 0.222)), z - 0.035, z + 0.035, paint)
    box(bm, s, -0.052, -0.020, -0.228, -0.212, 0.66, 0.78, "M_City_SignalBody")            # the lock's recess and its flap
    box(bm, s, -0.048, -0.024, -0.234, -0.226, 0.70, 0.76, paint)
    box(bm, s, 0.34, 0.41, 0.212, 0.222, 0.68, 0.76, "M_City_SignalBody")
    for side in (-1, 1):                                                                   # louvres at both ends
        for k in range(6):
            z = 1.05 + 0.028 * k
            q = box(bm, s, *sorted((side * 0.475, side * 0.487)), -0.13, 0.13, z, z + 0.016, paint)
            for v in q:
                if v.co.z > z + 0.01:
                    v.co.x = side * 0.476
    e = {e for v in body for e in v.link_edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5}
    bmesh.ops.bevel(bm, geom=list(e), offset=0.012, segments=3, affect='EDGES')            # the rounded corners of pressed steel
    ob = finish(bm, name, s)
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import td_front_textures as tex
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.active
    at = s.index("M_Front_Prints")

    def stick(what, face, u, z, w, h, turn=0.0):
        """A print on one face: face is (origin, right, out)."""
        o, r, n = (Vector(q) for q in face)
        a = tex.print_uv(what)
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        vs = [bm.verts.new(o + r * (u + x * c - y * q) + Vector((0, 0, z + x * q + y * c)) + n) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        f = bm.faces.new(vs)
        f.material_index = at
        for lp, t in zip(f.loops, ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3]))):
            lp[uv].uv = t
    back = ((0.0, 0.2135, 0.0), (-1, 0, 0), (0, 0, 0))
    front = ((0.0, -0.2135, 0.0), (1, 0, 0), (0, 0, 0))
    end = ((0.4765, 0.0, 0.0), (0, 1, 0), (0, 0, 0))
    stick("poster12", back, -0.20, 0.83, 0.30, 0.45, 2.2)                                  # half over each other, as they come
    stick("poster9", back, 0.10, 0.76, 0.297, 0.42, -3.1)
    stick("tag6", back, 0.02, 0.42, 0.72, 0.36, 1.0)
    stick("card2", front, -0.25, 0.92, 0.10, 0.10, -4.0)
    stick("tag2", front, 0.20, 0.55, 0.50, 0.25, -3.0)
    stick("card5", end, 0.05, 0.86, 0.09, 0.09, 7.0)
    bm.to_mesh(ob.data)
    bm.free()
    return ob, [ucx(name, 0, -0.525, 0.525, -0.25, 0.25, 0.0, 1.30)]


def export(ob, cols):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob or o in cols)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    return {"dims": [round(d, 3) for d in ob.dimensions], "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
            "kb": round(os.path.getsize(path) / 1024.0, 1)}


def build_all():
    return {"SM_City_TrafficSignal": signal("SM_City_TrafficSignal", (0.0,), True),
            "SM_City_TrafficSignalPair": signal("SM_City_TrafficSignalPair", (0.0, 180.0), False),
            "SM_City_StopLine": stop_line(), "SM_City_SignalCabinet": cabinet()}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.makedirs(OUT, exist_ok=True)
    only = [a for a in sys.argv if a.startswith("SM_City_")]
    report = {name: export(ob, cols) for name, (ob, cols) in build_all().items() if not only or name in only}
    print("@@JSON@@" + json.dumps(report))


if __name__ == "__main__":
    main()
