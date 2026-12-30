"""THE DROP - the tools behind td_below22_props.py: shapes, dirt and the way into a file. Import it, don't run it. The workbench is blender/garage/td_garage_lib.py."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "below22")))
PREFIX = os.environ.get("TD_KIT_PREFIX", "Below22")                    # blender/under23 borrows these tools under its own name
os.makedirs(OUT, exist_ok=True)
os.environ["TD_GARAGE_OUT"] = OUT
sys.path.insert(0, os.path.join(HERE, "..", "garage"))

import numpy as np  # noqa: E402

import td_garage_lib as G  # noqa: E402

F, fbm, sm, rot, unit, spline = np.float32, G.fbm, G.sm, G.rot, G.unit, G.spline
FIRA = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-%s.ttf"
HAND = "/root/.fonts/ReenieBeanie.ttf"
DUST = np.array([0.40, 0.375, 0.33], F)                              # limestone: pale, a little warm
TILES = {}                                                           # part -> (material slot, size of its tile in millimetres): laid on by place, not out of the group's sheet
SLOTS = {"lensg": "Lens", "deep": "Deep"}                                            # part -> material slot, where it is not the group's own


def V3(*a):
    return np.array(a, float)


def tint(*c):
    return np.asarray(G.srgb(*c), F).reshape(3)


def bx(m, o, part, lo, hi, r=2.0, M=None, at=None, **k):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = (lo + hi) / 2
    if M is None:
        m.box(part, c, hi - lo, r, obj=o, **k)
    else:
        m.box(part, (0, 0, 0), hi - lo, r, M, at=M @ c + np.asarray(at if at is not None else 0, float), obj=o, **k)


def strap(m, o, part, path, side, w, t=2.2, dens=1.0):
    """A flat band along a path. side: the direction of its width, one vector or one a point. Its own coordinates: along it, across it, which of its four faces."""
    P = np.asarray(path, float)
    T = unit(np.gradient(P, axis=0))
    S = np.broadcast_to(np.asarray(side, float), P.shape).copy()
    S = unit(S - T * np.einsum("ij,ij->i", S, T)[:, None])
    N = np.cross(T, S)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a, b = np.broadcast_to(np.asarray(w, float) / 2, s.shape)[:, None], t / 2
    ring = [(-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1)]
    for i in range(4):
        (u0, v0), (u1, v1) = ring[i], ring[i + 1]
        k = 5 if u0 != u1 else 2
        q = np.linspace(0, 1, k)
        u, v = (u0 + (u1 - u0) * q)[None] * a, np.broadcast_to((v0 + (v1 - v0) * q)[None] * b, (len(s), k))
        X = P[:, None] + S[:, None] * u[..., None] + N[:, None] * v[..., None]
        d = np.hypot(u - u[:, :1], v - v[:, :1])
        m.grid(part, X, np.stack([np.repeat(s[:, None], k, 1), d], -1), np.stack([np.repeat(s[:, None], k, 1), u, np.full((len(s), k), float(i))], -1), obj=o, dens=dens * (1.0 if u0 != u1 else 0.7))


def sheet(m, o, P, t, parts, rest=None, dens=1.0, rim="rim"):
    """A cloth of t millimetres: P (nu, nv, 3), outside where du x dv looks. parts: names of its outside and its inside. Its own coordinates: the flat place."""
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(du, dv))
    if rest is None:
        a = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]).mean(1)
        b = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1).mean(0)
        rest = np.stack(np.meshgrid(a, b, indexing="ij"), -1)
    L = np.concatenate([rest, 0 * rest[..., :1]], -1)
    A, B = P + N * t / 2, P - N * t / 2
    m.grid(parts[0], A, rest, L, obj=o, dens=dens)
    m.grid(parts[1], B, rest * [-1, 1], L, flip=True, obj=o, dens=dens)
    if t < 0.3:
        return N
    for a, b, l, fl in ((A[0], B[0], L[0], False), (A[-1], B[-1], L[-1], True), (A[:, 0], B[:, 0], L[:, 0], True), (A[:, -1], B[:, -1], L[:, -1], False)):
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
        m.grid(rim, np.stack([a, b], 1), np.stack([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + t], 1)], 1), np.stack([l, l], 1), flip=not fl, obj=o, dens=dens * 0.6)
    return N


def look_up(im, x, y):
    x, y = np.clip(x, 0, im.shape[1] - 1.001), np.clip(y, 0, im.shape[0] - 1.001)
    i, j = y.astype(int), x.astype(int)
    a, b = (y - i)[:, None], (x - j)[:, None]
    c = (im[i, j] * (1 - b) + im[i, j + 1] * b) * (1 - a) + (im[i + 1, j] * (1 - b) + im[i + 1, j + 1] * b) * a
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(F)


def noises(A, big=120.0):
    p = A.p
    return fbm(p, big, 1, 4), fbm(p, big * 0.16, 2, 5), fbm(p, big * 0.025, 3, 4)


def coat(A, m, col, r, metal=0.0, vary=0.18, fine=0.12, n=None):
    n1, n2, n3 = n
    A.lay(m * 1.0, np.clip(np.asarray(col, F) * (1 + vary * n1 + fine * n3)[:, None], 0, 1), r + 0.08 * n2, metal)


def dirt(A, n, low=200.0, corners=0.8, up=0.5, but=None, thick=0.85):
    """The dark of hands and years in the corners, then the street's dust: thick near the ground and on whatever faces up."""
    n1, n2, n3 = n
    b = np.ones(A.k, bool) if but is None else ~but
    A.lay(b * sm(0.70, 0.25, A.ao + 0.18 * n2) * corners, (0.035, 0.031, 0.026), 0.92, 0.0)
    z = A.p[:, 2]
    A.lay(b * sm(low, low * 0.05, z + low * 0.45 * n1 + low * 0.22 * n2) * np.clip(0.72 + 0.30 * n2 + 0.45 * n3, 0, 1) * thick, DUST * (1 + 0.22 * n3)[:, None], 0.96, 0.0)
    A.lay(b * sm(0.35, 0.95, A.n[:, 2]) * np.clip(0.62 + 0.28 * n2 + 0.45 * n3 + 0.3 * n1, 0, 1) * up, DUST * (0.95 + 0.2 * n3)[:, None], 0.96, 0.0)


def save(A, group, alpha=False):
    A.save(group, alpha=alpha)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Garage_%s_%s.png" % (group, k)), os.path.join(OUT, "T_%s_%s_%s.png" % (PREFIX, group, k)))


def export(A, obj, group):
    """Like the workbench's fbx(), with more than one material where a part asks for it."""
    bpy = G.bpy_()
    ob = A.object(obj, obj, bpy.data.materials.get(group) or bpy.data.materials.new(group), 0.001)
    other = {p: s for p, s in {**SLOTS, **{k: v[0] for k, v in TILES.items()}}.items() if p in A.parts}
    if other:
        q = np.isin(A.isl, [k for k, i in enumerate(A.m.isl) if i["obj"] == obj])
        _, v = np.unique(A.vid[q].ravel(), return_inverse=True)      # the triangles that object() kept, in its order
        T = v.reshape(-1, 3)
        keep = np.zeros(len(T), bool)
        keep[np.unique(np.sort(T, 1), axis=0, return_index=True)[1]] = True
        keep &= (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        name = np.array([A.m.isl[i]["part"] for i in A.isl[q]], object)[keep]
        idx = np.zeros(len(name), np.int32)
        for s in dict.fromkeys(other.values()):
            f = np.isin(name, [p for p, x in other.items() if x == s])
            if f.any():
                ob.data.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
                idx[f] = len(ob.data.materials) - 1
        ob.data.polygons.foreach_set("material_index", idx)
        uv = ob.data.uv_layers[0].data
        for p, (_, size) in TILES.items():
            for i in np.where(name == p)[0]:
                f_ = ob.data.polygons[int(i)]
                a = int(np.argmax(np.abs(f_.normal)))
                for j in f_.loop_indices:
                    c = ob.data.vertices[ob.data.loops[j].vertex_index].co * (1000 / size)
                    uv[j].uv = ((c.y if a == 0 else c.x), (c.y if a == 2 else c.z))
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    v = np.array([x.co for x in ob.data.vertices]) * 1000
    print("%s: %d triangles, %s, from %s to %s mm" % (obj, len(ob.data.polygons), [x.name for x in ob.data.materials], v.min(0).round(0), v.max(0).round(0)), flush=True)
    bpy.data.objects.remove(ob)


def view(path, things, eye, at, lens=40, res=(700, 700), samples=10, lamp=3.0, sky=0.06):
    """A quick picture by a head lamp. things: (object, group, at, yaw)."""
    bpy = G.bpy_()
    from mathutils import Matrix, Vector
    G.stage(sky=sky, floor=True)
    for n, g, a, yaw in things:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, n + ".fbx"))
        for o in set(bpy.data.objects) - before:
            for i, mt in enumerate(o.data.materials):
                k = mt.name.split(".")[0]
                o.data.materials[i] = bpy.data.materials.get("v_" + k) or (shown(k) if os.path.exists(os.path.join(OUT, "T_%s_%s_ORM.png" % (PREFIX, k))) else G.flat("v_" + k, (0.5, 0.52, 0.52), 0.05))
            o.matrix_world = Matrix.Translation(Vector(a) * 0.001) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ o.matrix_world
    G.shoot(path, eye, at, lens=lens, res=res, samples=samples, lamp=lamp)


def shown(k):
    """A material out of the group's three pictures."""
    bpy = G.bpy_()
    m = bpy.data.materials.new("v_" + k)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    im = {}
    for x, data in (("BC", 0), ("ORM", 1), ("N", 1)):
        im[x] = nt.nodes.new("ShaderNodeTexImage")
        im[x].image = bpy.data.images.load(os.path.join(OUT, "T_%s_%s_%s.png" % (PREFIX, k, x)), check_existing=False)
        im[x].image.colorspace_settings.name = "Non-Color" if data else "sRGB"
    s, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(im["BC"].outputs[0], b.inputs["Base Color"])
    nt.links.new(im["ORM"].outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs["Roughness"])
    nt.links.new(s.outputs[2], b.inputs["Metallic"])
    nt.links.new(im["N"].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m
