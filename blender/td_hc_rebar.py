# ==========================================================================
#  THE DROP  -  the bars that stick out of the building kit's broken floors (Blender 5.3)
#    SM_HC_Floor_Broken_A, _B, _C      the kit's own slabs, untouched; only their reinforcement is new: bars of 12 mm with ribs, bent in curves by the fall
#                                      instead of two straight sticks each, some short, some torn off in the break; rust and mill scale in patches, cement
#                                      paste and bits of concrete round their roots. Vertex colour: the bars' own colour (M_HC_RebarTorn multiplies by it)
#  Reads export/HalloranCourt/SM_HC_Floor_Broken_*.fbx, takes the old bars out (slot M_HC_Rebar) and writes the file again; running it twice gives the same.
#  unreal/Python/td_ue_hc_rubble.py brings them in (TD_RUBBLE=floors). UVs are metres.
#
#      blender -b --factory-startup -P blender/td_hc_rebar.py -- [--look <folder>]
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector
from mathutils import noise as mnoise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_court_pieces as P  # noqa: E402  (its small tools: build, tube, curve, export)
import td_home_data as D  # noqa: E402  (FLOOR_BREAK: how far each kind of floor reaches)

SRC = os.environ.get("TD_REBAR_SRC") or os.path.join(P.ROOT, "export", "HalloranCourt")
P.OUT = os.environ.get("TD_REBAR_OUT") or SRC


SCALE, RUST, FRESH, PASTE = Vector((0.050, 0.037, 0.030)), Vector((0.112, 0.050, 0.025)), Vector((0.215, 0.092, 0.034)), Vector((0.330, 0.305, 0.262))      # linear


def n1(p, f, o=0.0):
    return mnoise.noise(p * f + Vector((o, 1.7 * o, 0.3 * o)))


def colour(p, s, rnd):
    """Mill scale and old rust in patches, a little fresh rust where it bent, cement paste smeared along it near the slab. s: metres from the break."""
    a = max(0.0, min(1.0, 0.5 + 1.1 * n1(p, 9.0, rnd) + 0.5 * n1(p, 31.0, rnd + 3)))
    c = SCALE.lerp(RUST, a)
    f = max(0.0, min(1.0, 2.6 * (n1(p, 14.0, rnd + 7) - 0.22)))
    c = c.lerp(FRESH, 0.75 * f)
    g = max(0.0, min(1.0, 2.2 * (0.52 + 0.9 * n1(p, 24.0, rnd + 11) - s / 0.17)))
    return tuple(c.lerp(PASTE * (0.85 + 0.3 * n1(p, 60.0, rnd)), g))


def ribbed(way, r, V, F, U, C, M, slot, core, rg):
    """A bar along points in metres, with the slanting ribs a reinforcing bar has, and what is left of the concrete round its root."""
    n0, f0 = len(V), len(F)
    rnd = rg.uniform(0, 40)
    P.tube(way, r, (1.0, 0.0, 0.5), n=8, V=V, F=F, U=U, C=C)
    run = [0.0]
    for a, b in zip(way, way[1:]):
        run.append(run[-1] + (b - a).length)
    for k in range(0, len(V) - n0, 9):                                     # every second ring stands out, on two sides
        c = sum((V[n0 + k + i] for i in range(8)), Vector()) / 8
        for i in range(9):
            q = V[n0 + k + i] - c
            side = abs(math.cos(math.tau * i / 8))
            V[n0 + k + i] = c + q * ((1.13 if (k // 9) % 2 else 0.95) if side > 0.3 else 1.0)
            C[n0 + k + i] = colour(V[n0 + k + i] if i < 8 else V[n0 + k], max(0.0, run[k // 9] - 0.13), rnd)
    e = len(V) - 9                                                         # its torn end, the steel still bright brown
    c = sum((V[e + i] for i in range(8)), Vector()) / 8
    V.append(c)
    C.append(tuple(RUST))
    for i in range(8):
        F.append((e + i, e + i + 1, len(V) - 1))
        U.append([(0.0, 0.0), (0.01, 0.0), (0.005, 0.01)])
    M += [slot] * (len(F) - f0)
    if rg.random() < 0.62 and run[-1] > 0.20:                              # a sleeve of concrete that stayed on it
        l = rg.uniform(0.03, 0.13)
        part = [q for q, s in zip(way, run) if 0.10 <= s <= 0.13 + l]
        if len(part) > 3:
            n0, f0 = len(V), len(F)
            P.tube(part, r, (1.0, 0.0, 0.5), n=9, V=V, F=F, U=U, C=C)
            m = (len(V) - n0) // 10
            for k in range(m):
                c = sum((V[n0 + 10 * k + i] for i in range(9)), Vector()) / 9
                t = k / (m - 1)
                for i in range(10):
                    q = V[n0 + 10 * k + i % 9] if i < 9 else V[n0 + 10 * k]
                    d = (q - c).normalized() if i < 9 else None
                    if d is not None:
                        V[n0 + 10 * k + i] = c + d * (r * 0.9 + 0.0085 * (1 - t) ** 0.5 * max(0.0, 0.75 + 1.2 * n1(q, 34.0, rnd) + 0.6 * n1(q, 90.0, rnd)))
                    else:
                        V[n0 + 10 * k + 9] = V[n0 + 10 * k].copy()
            M += [core] * (len(F) - f0)


def edge(v, x):
    line = D.FLOOR_BREAK[v]
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        if x <= xb:
            return ya + (yb - ya) * max(0.0, min(1.0, (x - xa) / max(xb - xa, 1e-6)))
    return line[-1][1]


def floor(v):
    name = "SM_HC_Floor_Broken_" + v
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, name + ".fbx"))
    old = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
    me, mw = old.data, old.matrix_world
    names = [m.name.split(".")[0] for m in me.materials]
    bar = names.index("M_HC_Rebar")
    V, F, U, C, M = [mw @ q.co for q in me.vertices], [], [], [], []
    uv = me.uv_layers[0].data
    for f in me.polygons:
        if f.material_index != bar:
            F.append(tuple(f.vertices))
            U.append([tuple(uv[k].uv) for k in f.loop_indices])
            M.append(f.material_index)
    C = [(1.0, 1.0, 1.0)] * len(V)
    used = sorted({k for f in F for k in f})                               # the old bars' points go
    at = {k: i for i, k in enumerate(used)}
    V, C, F = [V[k] for k in used], [C[k] for k in used], [tuple(at[k] for k in f) for f in F]
    bpy.data.objects.remove(old)
    rg = random.Random(ord(v) * 7)
    for i in range(15):
        x = 0.1 + 0.2 * i
        for z in (0.05, 0.20):
            y = edge(v, x)
            kind = rg.random()
            l = rg.uniform(0.04, 0.13) if kind < 0.24 else rg.uniform(0.18, 0.62)
            bend = rg.uniform(-0.12, 0.25) if kind < 0.45 else rg.uniform(0.45, 1.75)      # the last of it points this far down (radians)
            side = rg.uniform(-0.45, 0.45)
            late = rg.uniform(1.0, 2.4)                                    # where it bends: soon or towards its end
            pts = [Vector((x, y - 0.15, z)), Vector((x, y - 0.02, z))]
            n = 7
            for k in range(1, n + 1):
                a = bend * (k / n) ** late
                b = side * (k / n) ** 1.6
                pts.append(pts[-1] + Vector((math.sin(b), math.cos(a) * math.cos(b), -math.sin(a))) * l / n)
            ribbed(P.curve(pts, 0.016), 0.0060, V, F, U, C, M, bar, names.index("M_HC_BrokenCore"), rg)
    ob = P.build(name, V, F, U, M, [P.mat(m) for m in names], C, 34.0)
    P.export([ob], name)
    ob.data.calc_loop_triangles()
    return ob, dict(tris=len(ob.data.loop_triangles), box=[[round(fn(q.co[a] for q in ob.data.vertices), 3) for a in range(3)] for fn in (min, max)], slots=names)


def main(argv):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    made = {}
    for v in "ABC":
        ob, made["SM_HC_Floor_Broken_" + v] = floor(v)
    print("@@JSON@@" + json.dumps(made))
    if "--look" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(argv[argv.index("--look") + 1], "hc_rebar.blend"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
