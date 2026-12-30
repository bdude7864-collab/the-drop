"""THE DROP - what cloth lies on the rubble: a curtain, a bath towel and a sheet out of the lost flats, as they fell.

    tools\\td model blender/td_rim_rags.py              export/rim/SM_Rim_Floor_Rag_A, _B and _C, over the ones that td_rim_floor.py lays out
    tools\\td model blender/td_rim_rags.py render       a picture of the three, review/q/rags.png
    tools\\td model blender/td_rim_rags.py settle B     lets one of them fall again (five minutes; export/rim/cloth_B.npz keeps it)

Each is a real sheet with its real size, dropped in folds on a heap of stones by Blender's cloth and left to settle. UV0 is the sheet itself in metres, so that weave, stripes and hems run with the folds (M_Rim_Cloth_* in td_ue_rim.py).
To be run after td_rim_floor.py, which writes flat ones under the same names.
"""
import importlib.util
import math
import os
import random
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("td_rim_props", os.path.join(HERE, "td_rim_props.py"))
K = importlib.util.module_from_spec(_s)
_s.loader.exec_module(K)

#        size (m), grid (m), thickness, bending length (m: how far it stands out before it hangs), width of the heap, pleats, lean, seed
KINDS = {"A": dict(size=(1.05, 1.15), step=0.0165, thick=0.0014, limp=0.021, wide=0.70, pleat=0.17, lean=0.22, seed=11, torn=0.16),
         "B": dict(size=(1.22, 0.68), step=0.0150, thick=0.0042, limp=0.028, wide=0.74, pleat=0.27, lean=0.80, seed=5, torn=0.0),
         "C": dict(size=(1.40, 0.98), step=0.0180, thick=0.0011, limp=0.017, wide=0.72, pleat=0.21, lean=0.35, seed=23, torn=0.24)}


def ground(seed):
    """Stones and lumps that it lies on: 1.8 m square, up to 6 cm high."""
    rng, n, half = random.Random(seed), 72, 0.9
    lumps = [(rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), rng.uniform(0.05, 0.12), rng.uniform(0.012, 0.035)) for _ in range(15)]
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n * 2 - 1) * half, (j / n * 2 - 1) * half
            z = 0.012 * noise.noise((x * 5, y * 5, seed)) + max(0.0, max(h * (1 - ((x - a) ** 2 + (y - b) ** 2) / r ** 2) for a, b, r, h in lumps))
            v.append((x, y, z))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new("Ground")
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new("Ground", me)
    bpy.context.scene.collection.objects.link(ob)
    c = ob.modifiers.new("Collision", "COLLISION")
    ob.collision.thickness_outer, ob.collision.cloth_friction = 0.006, 40.0
    return ob, c


def ripped(p, y):
    """How much of the sheet's end is torn off at y: long bites with small teeth in them."""
    if not p["torn"]:
        return 0.0
    n = lambda f, s: noise.noise((y * f, p["seed"] * 1.7, s))
    return max(0.0, p["torn"] * (0.55 + 1.2 * n(2.7, 0.0) + 0.35 * n(9.0, 5.0)) + 0.012 * n(41.0, 2.0))


def settle(k):
    """Lets the sheet fall and keeps how it lies: its grid (nu, nv), the points, and where on the sheet they are."""
    p = KINDS[k]
    a, b = p["size"]
    nu, nv, rng = int(round(a / p["step"])), int(round(b / p["step"])), random.Random(p["seed"])
    turn = rng.uniform(0, 9)
    v, f, uv = [], [], []
    # It slides off something and falls on its lower edge: pushed together in pleats, leaning, and it goes down on itself.
    # Where a pleat lies along the sheet comes out of its length: a step along the sheet is a step along the pleat.
    sq = p["wide"] / a
    amp = 0.5 * math.sqrt(max(0.0, 1.0 / sq ** 2 - 1.0)) * p["pleat"] * sq * 0.62
    for j in range(nv + 1):
        w = j / nv * b
        end = a - ripped(p, w)
        for i in range(nu + 1):
            u = i / nu * end
            wave = 2 * math.pi * (u / p["pleat"] + 0.7 * noise.noise((w * 1.9, u * 0.9, turn)))
            x = (u - a / 2) * sq + 0.05 * noise.noise((w * 2.3, u * 1.1, turn + 2.0))
            y = amp * math.sin(wave) * (0.75 + 0.5 * noise.noise((u * 2.0, w * 1.6, turn + 4.0))) + 0.03 * noise.noise((u * 2.0, w * 3.0, turn + 6.0))
            z = 0.06 + w * math.cos(p["lean"])
            y += w * math.sin(p["lean"])
            v.append((x, y, z))
            uv.append((u, w))
    for j in range(nv):
        for i in range(nu):
            q = j * (nu + 1) + i
            f.append((q, q + 1, q + nu + 2, q + nu + 1))
    me = bpy.data.meshes.new("Sheet")
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new("Sheet", me)
    bpy.context.scene.collection.objects.link(ob)
    # the springs shall want the flat sheet, not the pleats it starts in
    ob.shape_key_add(name="Pleated")
    flat = ob.shape_key_add(name="Flat")
    flat.value = 0.0                                                                    # a new key comes with its full weight
    for i, (s, t) in enumerate(uv):
        flat.data[i].co = (s - a / 2, t - b / 2, 0.2)
    m = ob.modifiers.new("Cloth", "CLOTH")
    c, h = m.settings, m.collision_settings
    c.rest_shape_key = flat
    c.quality, c.time_scale = 8, 1.0
    # Blender reckons in frames, not seconds: a kilogram weighs 0.00981 there. The bending length says how stiff the cloth has to be against its weight;
    # with a real sheet's fraction of a gram at every point it would be a board that springs flat, so all have the preset's 0.3.
    c.mass = 0.3
    c.bending_stiffness = c.mass * 0.00981 * p["limp"] ** 3 / (0.05 * p["step"] ** 4)
    c.air_damping = 1.0
    c.tension_stiffness, c.compression_stiffness, c.shear_stiffness = 40.0, 30.0, 6.0
    c.tension_damping, c.compression_damping, c.shear_damping = 8.0, 8.0, 5.0
    c.bending_damping = 0.6
    h.use_collision, h.collision_quality, h.distance_min, h.friction = True, 4, 0.004, 40.0
    h.use_self_collision, h.self_distance_min, h.self_friction = True, max(0.0045, p["thick"] * 1.25), 25.0
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 110
    m.point_cache.frame_start, m.point_cache.frame_end = 1, 110
    for fr in range(1, 111):
        sc.frame_set(fr)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    P = np.empty(len(v) * 3, np.float32)
    e.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3).copy()
    bpy.data.objects.remove(ob, do_unlink=True)
    print("[rags] %s lies %.2f x %.2f m, %.2f high" % ((k,) + tuple(P.max(0) - P.min(0))), flush=True)
    np.savez(kept(k), size=(nu, nv), P=P, uv=np.array(uv, np.float32))


def kept(k):
    return os.path.join(os.path.dirname(HERE), "export", "rim", "cloth_%s.npz" % k)


def lies(k):
    """The settled sheet: from the file, or simulated if there is none yet (some minutes)."""
    if not os.path.exists(kept(k)):
        g, _ = ground(KINDS[k]["seed"])
        settle(k)
        bpy.data.objects.remove(g, do_unlink=True)
    d = np.load(kept(k))
    return int(d["size"][0]), int(d["size"][1]), d["P"].copy(), d["uv"].copy()


def rag(k):
    """The cloth on the ground at z = 0, its middle at the origin. One sheet and a material with two sides: with a second face a millimetre or four below the first
    one the two poked through each other in black patches as soon as the engine took a coarser mesh."""
    p = KINDS[k]
    nu, nv, P, uv = lies(k)
    lo, hi = P.min(0), P.max(0)
    P -= np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, np.percentile(P[:, 2], 6) - 0.002 - p["thick"]], np.float32)
    P = P.reshape(nv + 1, nu + 1, 3)
    Q = P.copy()                                                                        # one pass takes the jitter of the solver out of it
    Q[1:-1, 1:-1] = 0.5 * P[1:-1, 1:-1] + 0.125 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
    U, part = uv.reshape(nv + 1, nu + 1, 2), K.Part()
    for j in range(nv):
        for i in range(nu):
            c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            part.poly([Q[q] for q in c], "M_Rim_Cloth_" + k, [tuple(U[q]) for q in c], smooth=True)
    return part


def make():
    out = {}
    for k in KINDS:
        name = "SM_Rim_Floor_Rag_" + k
        out[name] = K.save(rag(k), name)
        print("[rags]", name, out[name], flush=True)
    return out


def render():
    sc = bpy.context.scene
    x = 0.0
    for k in [q for q in KINDS if q in sys.argv] or KINDS:
        ob = rag(k).object("Rag_" + k)
        ob.location.x = x
        x += 1.25
        m = bpy.data.materials.get("M_Rim_Cloth_" + k)
        m.use_nodes = True
        s = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        s.inputs["Base Color"].default_value = {"A": (0.13, 0.03, 0.03, 1), "B": (0.05, 0.08, 0.16, 1), "C": (0.32, 0.30, 0.25, 1)}[k]
        s.inputs["Roughness"].default_value = 0.95
    bpy.ops.mesh.primitive_plane_add(size=12, location=(1.2, 0, 0))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.location, cam.data.lens = (1.25, -2.6, 2.3), 38
    cam.rotation_euler = (Vector((1.25, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy, sun.rotation_euler = 3.0, (0.9, 0.5, 0.3)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1500, 700
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 32, False
    sc.render.filepath = os.path.join(os.path.dirname(HERE), "review", "q", "rags.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if "settle" in sys.argv:
        for q in [q for q in KINDS if q in sys.argv] or KINDS:
            if os.path.exists(kept(q)):
                os.remove(kept(q))
            lies(q)
    elif "render" in sys.argv:
        render()
    else:
        make()