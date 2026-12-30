"""THE DROP - the sinkhole's walls and floor as meshes: 4 depth bands x 8 sectors of wall, and the floor, about 2.5 million
triangles in all, for Nanite. The shape comes from blender/td_hole_shape.py (numpy); this file makes the triangles,
works out the normals over a whole band, cuts it into sectors that share their edge points exactly, and exports.

    blender -b --factory-startup -P blender/td_hole_walls.py -- export            all of it, to export/hole/SM_Hole_*.fbx
    blender -b --factory-startup -P blender/td_hole_walls.py -- export floor      the floor alone (or: walls, or bands: A, AB, ...)
    blender -b --factory-startup -P blender/td_hole_walls.py -- render <name>     review pictures, to review/q/<name>_*.png

The FBX files are about 200 MB together, so they are not in git: this script writes them again in about two minutes, and
the imported meshes in /Game/TheDrop/Environment/Hole are in git.

What the meshes carry for the material (unreal/Python/td_ue_hole.py): vertex colour = (hollows, water, iron, black
streaks); UV0 = metres along the wall and down it; UV1 = (kind of ground, a random number per bed and block); UV2 =
(flowstone, clay parting). Kinds of ground: 1 made ground, 2 clay, 3 gravel, 4 limestone; and where it lies mixed: 1 made ground, 0 gravel, -1 broken rock.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_hole_shape as S  # noqa: E402

BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "export", "hole")
SHARP = math.radians(44.0)
MAT = "M_Hole_Ground"
NEW = os.path.join(OUT, "_new%d" % os.getpid())


def log(*a):
    print("[hole]", *a, flush=True)


# ------------------------------------------------------------------ triangles
def grid_faces(P, nr, nc, closed):
    """Triangles of a grid of points (row by row), each quad cut along its shorter diagonal, facing the hole's middle.
    Returns the triangles and the column of the quad each came from."""
    r, c = np.meshgrid(np.arange(nr - 1), np.arange(nc if closed else nc - 1), indexing="ij")
    c1 = (c + 1) % nc
    a, b, d, e = r * nc + c, r * nc + c1, (r + 1) * nc + c1, (r + 1) * nc + c
    da = np.linalg.norm(P[a] - P[d], axis=-1)
    db = np.linalg.norm(P[b] - P[e], axis=-1)
    one = (da <= db)[..., None]
    t1 = np.where(one, np.stack([a, b, d], -1), np.stack([a, b, e], -1))
    t2 = np.where(one, np.stack([a, d, e], -1), np.stack([b, d, e], -1))
    tris = np.concatenate([t1.reshape(-1, 3), t2.reshape(-1, 3)])
    return tris, np.concatenate([c.ravel(), c.ravel()])


def zipper(n1, n2, off1, off2, sectors):
    """Triangles between a ring of n1 points and the ring of n2 below it (closed rings that line up at the sector ends)."""
    tris, cols = [], []
    s1, s2 = n1 // sectors, n2 // sectors
    for s in range(sectors):
        i, j = 0, 0
        while i < s1 or j < s2:
            a, b = off1 + (s * s1 + i) % n1, off2 + (s * s2 + j) % n2
            if j >= s2 or (i < s1 and (i + 0.5) / s1 <= (j + 0.5) / s2):
                tris.append((a, off1 + (s * s1 + i + 1) % n1, b))
                i += 1
            else:
                tris.append((a, off2 + (s * s2 + j + 1) % n2, b))
                j += 1
            cols.append(s)
    return np.array(tris), np.array(cols)


def new_mesh(name, P, tris):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(len(tris) * 3)
    me.loops.foreach_set("vertex_index", tris.astype(np.int32).ravel())
    me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(tris), dtype=bool))
    me.update(calc_edges=True)
    return me


def corner_normals(P, tris):
    """Smooth normals with hard edges where the faces turn more than SHARP."""
    me = new_mesh("TMP_normals", P, tris)
    me.set_sharp_from_angle(angle=SHARP)
    n = np.empty(len(me.loops) * 3, dtype=np.float32)
    me.corner_normals.foreach_get("vector", n)
    bpy.data.meshes.remove(me)
    return n.reshape(-1, 3, 3)


def tile(name, P, tris, normals, col, uvs, seam=None):
    """One object from some of a band's triangles. seam: triangles whose points in column 0 belong at the far end."""
    used, inv = np.unique(tris.ravel(), return_inverse=True)
    me = new_mesh(name, P[used], inv.reshape(-1, 3))
    loops = tris.ravel()
    for k, uv in enumerate(uvs):
        lay = me.uv_layers.new(name="UV%d" % k)
        v = uv[loops].astype(np.float32)
        if k == 0 and seam is not None:
            far = np.repeat(seam, 3) & (v[:, 0] < 0.25 * S.LA)
            v[far, 0] += S.LA
        lay.uv.foreach_set("vector", v.ravel())
    ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    ca.data.foreach_set("color", col[loops].astype(np.float32).ravel())
    me.normals_split_custom_set(normals.reshape(-1, 3))
    me.materials.append(bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hand_over():
    """Moves the finished files into export/hole at once, so that an import never meets half a set."""
    for fn in os.listdir(NEW) if os.path.isdir(NEW) else ():
        os.replace(os.path.join(NEW, fn), os.path.join(OUT, fn))


def export(ob):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(NEW, exist_ok=True)
    path = os.path.join(NEW, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="OFF", use_triangles=False, use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, colors_type="LINEAR", path_mode="AUTO")
    return os.path.getsize(path)


# ------------------------------------------------------------------ walls
# Nanite simplifies each tile by itself, its open edges too: from thirty metres away neighbours no longer met and the sky
# shone through the joints as white cracks up to 0.3 m wide. So each tile goes on behind its neighbours.
RINGS = (6, 4, 4, 4)           # by so many rows of triangles in the bands A to D: 0.5 to 0.7 m
BEHIND = 0.18                  # and lies this far (m) behind the neighbour's face at the last of them


def into_the_rock(P, tris):
    """For each point the way away from the hole: against the normal of the faces round it, weighted by their size."""
    f = np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])
    mid = P[tris[:, 0]]
    if (f[:, 0] * (S.HOLE_CX - mid[:, 0]) + f[:, 1] * (S.HOLE_CY - mid[:, 1])).sum() > 0.0:       # they face the middle
        f = -f
    n = np.stack([np.bincount(tris.ravel(), np.repeat(f[:, i], 3), len(P)) for i in range(3)], -1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def with_edges(near, mine, P, tris, into, rings):
    """A tile's own triangles and the first rows of its neighbours' (near: the triangles that come into question, mine:
    which of them are its own), and the points, those of the neighbours moved into the rock, the farther the deeper."""
    t = tris[near]
    ring = np.full(len(P), rings + 1, dtype=np.int16)
    ring[t[mine]] = 0
    have = mine.copy()
    for r in range(1, rings + 1):
        have |= (ring[t] < r).any(1)
        new = t[have].ravel()
        ring[new] = np.minimum(ring[new], r)
    far = np.where(ring > rings, 0, ring) / float(rings)
    return near[have], P + into * (BEHIND * far * far * (3.0 - 2.0 * far))[:, None]


def flat(b, key):
    return b[key].reshape(-1)


def band_arrays(b, rows=None):
    k = slice(None) if rows is None else rows
    g = {q: b[q][k].reshape(-1) for q in ("x", "y", "z", "a", "zn", "cav", "wet", "iron", "black", "flow", "L", "hash", "marl")}
    P = np.stack([g["x"], g["y"], g["z"]], -1)
    col = np.stack([g["cav"], g["wet"], g["iron"], g["black"]], -1)
    uvs = [np.stack([g["a"], g["zn"]], -1), np.stack([g["L"], g["hash"]], -1), np.stack([g["flow"], g["marl"]], -1)]
    return P, col, uvs


def walls(keep=False, only="ABCD"):
    """The wall tiles (only: of these bands); returns [(name, triangles, bytes)] after exporting, or the objects when keep is set."""
    bands = [S.wall_band(*b) for b in S.BANDS]
    log("bands", [b["x"].shape for b in bands])
    if not keep:
        S.write_probe_json(os.path.join(OUT, "TD_Hole_Probe.json"), bands)
    # the whole wall as one mesh first, so that the light runs on over the joints and a tile knows its neighbours
    offs = np.cumsum([0] + [b["x"].size for b in bands])
    parts = [band_arrays(b) for b in bands]
    P, col = np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])
    uvs = [np.concatenate([p[2][i] for p in parts]) for i in range(3)]
    tris, own, seam = [], [], []
    for k, b in enumerate(bands):
        nr, nc = b["x"].shape
        t, qc = grid_faces(P[offs[k]:offs[k + 1]], nr, nc, True)
        tris.append(t + offs[k])
        own.append(k * S.SECTORS + qc // (nc // S.SECTORS))
        seam.append(qc == nc - 1)
        if k + 1 < len(bands):                              # the last row joins the next band's first row
            zt, zs = zipper(nc, bands[k + 1]["x"].shape[1], offs[k] + (nr - 1) * nc, offs[k + 1], S.SECTORS)
            first = (zt == offs[k] + (nr - 1) * nc) | (zt == offs[k + 1])
            tris.append(zt)
            own.append(k * S.SECTORS + zs)
            seam.append((zs == S.SECTORS - 1) & first.any(1))
    tris, own, seam = np.concatenate(tris), np.concatenate(own), np.concatenate(seam)
    normals = corner_normals(P, tris)
    into = into_the_rock(P, tris)
    out, obs = [], []
    for k in range(len(bands)):
        if "ABCD"[k] not in only:
            continue
        near = np.flatnonzero(np.abs(own // S.SECTORS - k) <= 1)
        for s in range(S.SECTORS):
            m, Q = with_edges(near, own[near] == k * S.SECTORS + s, P, tris, into, RINGS[k])
            ob = tile("SM_Hole_Wall_%s%d" % ("ABCD"[k], s), Q, tris[m], normals[m], col, uvs, seam[m])
            if keep:
                obs.append(ob)
            else:
                out.append((ob.name, len(m), export(ob)))
                me = ob.data
                bpy.data.objects.remove(ob)
                bpy.data.meshes.remove(me)
        log("band", "ABCD"[k], sum(o[1] for o in out if o[0][-2] == "ABCD"[k]), "triangles")
    return obs if keep else out


# ------------------------------------------------------------------ floor
def floor_mesh(step=0.17):
    n = int(31.5 / step)
    ax = np.arange(-n, n + 1) * step
    X, Y = np.meshgrid(S.HOLE_CX + ax, S.HOLE_CY - ax)      # rows go south, so the triangles face up
    Z = S.floor_z(X, Y)
    th = np.arctan2(Y - S.HOLE_CY, X - S.HOLE_CX)
    r = np.hypot(X - S.HOLE_CX, Y - S.HOLE_CY)
    m = 2 * n + 1
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    tris, _ = grid_faces(P, m, m, False)
    keep = (r <= S.floor_radius(th) + 2.2).reshape(-1)
    tris = tris[keep[tris].all(1)][:, ::-1]
    nz = np.gradient(Z, step)
    k = max(1, int(0.5 / step))
    cav = np.clip(0.55 + 0.45 * (Z - S.blur_r(S.blur_a(Z.astype(np.float32), k), k)) / 0.09, 0, 1)
    low = S.smooth(1.2, 0.0, Z + S.DEPTH)
    wet = np.clip(0.35 + 0.45 * S.gnoise(X / 6.0, Y / 6.0, 801) + 0.8 * low, 0, 1)
    # what lies where: earth and brick from the made ground, river gravel and clay, and limestone rubble from the walls
    n1 = 0.6 * S.gnoise(X / 7.5, Y / 7.5, 803) + 0.4 * S.gnoise(X / 1.9, Y / 1.9, 804)
    wall = S.smooth(13.0, 25.0, r) + 0.35 * S.smooth(0.0, 24.0, Y - S.HOLE_CY + 6.0)
    L = 1.0 - S.smooth(0.33, 0.49, n1 + 0.75 * wall) - 0.55 * S.smooth(0.7, 1.2, n1 + 0.75 * wall)      # the cone is what came down from the top, the skirt is rock
    iron = 0.3 * S.smooth(0.2, 0.7, S.gnoise(X / 3.0, Y / 3.0, 805))
    zero = 0 * Z
    col = np.stack([cav, wet, iron, zero], -1).reshape(-1, 4)
    uvs = [np.stack([X, Y], -1).reshape(-1, 2), np.stack([L, 0.5 + zero], -1).reshape(-1, 2), np.stack([zero, zero], -1).reshape(-1, 2)]
    del nz
    return tile("SM_Hole_Floor", P, tris, corner_normals(P, tris), col, uvs)


def pool_mesh():
    """What stands in the low place in the north of the floor: a level sheet that shows only where the ground is lower."""
    n = 48
    a = np.arange(n) * S.TAU / n
    r = np.array([S.floor_radius(t) for t in a]) + 1.0
    P = np.concatenate([[[S.HOLE_CX, S.HOLE_CY, S.WATER_Z]], np.stack([S.HOLE_CX + r * np.cos(a), S.HOLE_CY + r * np.sin(a), np.full(n, S.WATER_Z)], -1)])
    me = new_mesh("SM_Hole_Pool", P, np.array([(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]))
    me.uv_layers.new(name="UV0")
    me.materials.append(bpy.data.materials.new("M_Hole_Pool"))
    ob = bpy.data.objects.new("SM_Hole_Pool", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ review pictures (Blender's own, quick)
def review_material():
    """The ground material in Blender's nodes, near enough to Unreal's to judge shape and scale: the four tiles laid from
    three sides by the kind of ground, each bed shifted by its number, hollows, water, iron and black streaks."""
    m = bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new

    def node(kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, a, b=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L(v, n.inputs[k])
        return n.outputs[0]

    def mix(kind, f, a, b):
        n = node("ShaderNodeMix", data_type="RGBA", blend_type=kind)
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float, tuple)):
                n.inputs[k].default_value = v
            else:
                L(v, n.inputs[k])
        return n.outputs[2]
    out, bsdf = node("ShaderNodeOutputMaterial"), node("ShaderNodeBsdfPrincipled")
    L(bsdf.outputs[0], out.inputs[0])
    uv = node("ShaderNodeUVMap", uv_map="UV1")
    sep = node("ShaderNodeSeparateXYZ")
    L(uv.outputs[0], sep.inputs[0])
    kind, hsh = sep.outputs[0], sep.outputs[1]
    vc = node("ShaderNodeVertexColor", layer_name="Col")
    sc = node("ShaderNodeSeparateColor")
    L(vc.outputs[0], sc.inputs[0])
    cav, wet, iron, black = sc.outputs[0], sc.outputs[1], sc.outputs[2], vc.outputs[1]
    co = node("ShaderNodeTexCoord")
    off = node("ShaderNodeCombineXYZ")
    for k, q in enumerate((7.31, 4.77, 5.13)):
        L(math_("MULTIPLY", hsh, q), off.inputs[k])
    mp = node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 0.25, 0.25)
    L(co.outputs["Object"], mp.inputs["Vector"])
    L(off.outputs[0], mp.inputs["Location"])
    w = {"Made": math_("SUBTRACT", 2.0, kind, True), "Limestone": math_("SUBTRACT", kind, 3.0, True)}
    for n, k in (("Clay", 2.0), ("Gravel", 3.0)):
        w[n] = math_("SUBTRACT", 1.0, math_("ABSOLUTE", math_("SUBTRACT", kind, k)), True)
    col, hgt = (0.0, 0.0, 0.0, 1.0), 0.0
    for n, f in w.items():
        path = os.path.join(OUT, "textures", "T_Hole_%s_BCH.png" % n)
        if not os.path.exists(path):
            continue
        im = bpy.data.images.load(path, check_existing=True)
        im.alpha_mode = "CHANNEL_PACKED"
        t = node("ShaderNodeTexImage", image=im, projection="BOX", projection_blend=0.2)
        L(mp.outputs[0], t.inputs[0])
        col = mix("MIX", f, col, t.outputs[0])
        hgt = math_("ADD", hgt, math_("MULTIPLY", f, t.outputs[1]))
    hol = math_("ADD", 0.42, math_("MULTIPLY", 0.75, cav))
    grey = node("ShaderNodeCombineColor")
    for k in range(3):
        L(hol, grey.inputs[k])
    col = mix("MULTIPLY", 1.0, col, grey.outputs[0])
    col = mix("MIX", math_("MULTIPLY", iron, 0.7), col, (0.17, 0.075, 0.02, 1))
    col = mix("MIX", math_("MULTIPLY", black, 0.75), col, (0.02, 0.02, 0.018, 1))
    col = mix("MULTIPLY", math_("MULTIPLY", wet, 0.9), col, (0.5, 0.5, 0.52, 1))
    L(col, bsdf.inputs["Base Color"])
    L(math_("SUBTRACT", 0.88, math_("MULTIPLY", wet, 0.6)), bsdf.inputs["Roughness"])
    bump = node("ShaderNodeBump")
    bump.inputs["Distance"].default_value, bump.inputs["Strength"].default_value = 0.06, 0.9
    L(hgt, bump.inputs["Height"])
    L(bump.outputs[0], bsdf.inputs["Normal"])


def camera_views():
    """name, eye, look at, exposure, lamp (W, 0 for none): from the rim, inside, close, the floor, and up."""
    from mathutils import Vector
    c = Vector((S.HOLE_CX, S.HOLE_CY, 0))

    def d(deg, r, z):
        t = math.radians(deg)
        return c + Vector((r * math.cos(t), r * math.sin(t), z))
    return ((d(-129, 27.5, 1.8), d(40, 24, -17), 0.0, 0), (d(150, 14, -10), d(168, 28, -11.5), 0.6, 0), (d(95, 12, -27), d(118, 28, -30), 1.0, 0),
            (d(150, 23.6, -19.5), d(154, 26.5, -19.6), 0.0, 45), (d(35, 14, -90), d(55, 29, -93), 2.0, 900), (d(60, 14, -140.5), d(-100, 14, -141), 3.0, 1500))


def render(name, which):
    from mathutils import Vector
    if which != "floor":
        walls(keep=True)
    floor_mesh()
    review_material()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "OPTIX"
        p.get_devices()
        for d in p.devices:
            d.use = d.type != "CPU"
        sc.cycles.device = "GPU"
    except Exception as ex:  # noqa
        log("cpu render:", ex)
    sc.cycles.samples, sc.cycles.use_denoising = 40, True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.6
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 5.0, 0.01
    sun.rotation_euler = Vector((0.75, 0.43, -0.85)).to_track_quat("-Z", "Y").to_euler()
    lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "SPOT"))
    lamp.data.spot_size, lamp.data.spot_blend, lamp.data.shadow_soft_size = math.radians(80), 0.7, 0.02
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    for o in (sun, lamp, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    cam.data.angle = math.radians(80)
    files = []
    for i, (eye, at, ev, watts) in enumerate(camera_views()):
        cam.location = eye
        cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
        lamp.location, lamp.rotation_euler, lamp.data.energy = eye + Vector((0, 0, 0.12)), cam.rotation_euler, watts
        sc.view_settings.exposure = ev
        sc.render.filepath = os.path.join(BASE, "review", "q", "%s_%d.png" % (name, i))
        bpy.ops.render.render(write_still=True)
        files.append(sc.render.filepath)
    return files


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    t = time.time()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    if args and args[0] == "export":
        what = args[1] if len(args) > 1 else "all"
        done = [] if what == "floor" else walls(only=what if set(what) <= set("ABCD") else "ABCD")
        if what in ("all", "floor"):
            ob = floor_mesh()
            done.append((ob.name, len(ob.data.polygons), export(ob)))
            ob = pool_mesh()
            done.append((ob.name, len(ob.data.polygons), export(ob)))
        hand_over()
        os.rmdir(NEW)
        if not os.path.exists(os.path.join(OUT, "TD_Hole_Floor.json")):      # others have built on it: written once
            S.write_floor_json(os.path.join(OUT, "TD_Hole_Floor.json"))
        r = {"triangles": sum(d[1] for d in done), "mb": round(sum(d[2] for d in done) / 1e6, 1), "meshes": len(done)}
    elif args and args[0] == "render":
        r = {"files": render(args[1] if len(args) > 1 else "hole_r", args[2] if len(args) > 2 else "all")}
    else:
        r = {"error": "say export or render"}
    r["seconds"] = round(time.time() - t, 1)
    print("@@JSON@@" + json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
