# ==========================================================================
#  THE DROP  -  the dust of the cutscene "Low Bank, 2:14 a.m.", and the blocks that sink (Blender 5.3)
#  blender -b --factory-startup -P blender/td_collapse_dust.py [-- --out <folder>] [--only SK_C_Far]
#
#  Clouds are soft squares that look at the shot's camera, a bone each: they start small, rise, slow down in the air, turn
#  and spread. Their picture is made in the material (td_ue_collapse.py); it tells a cloud's age from its size, for which the
#  vertex colour's blue holds the size at which it has thinned out (divided by 10 m, or by 100 m for the far ones).
#    SK_C_Dust.fbx   shot 3: spurts out of the cracks, the cloud out of the pit, and the front that rolls to the camera
#    SK_C_Far.fbx    shot 5, from high up: the wall of dust out of the hole, and what rolls over the first roofs
#  World space, metres, x east, y north; Unreal is 100 x, -100 y. Clips of 8 s at 30 frames a second.
# ==========================================================================
import importlib.util
import json
import math
import os
import random

import bpy  # noqa: F401 (mathutils comes with it)
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("td_collapse_road", os.path.join(HERE, "td_collapse_road.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
FPS, N = R.FPS, int(R.SECONDS * R.FPS) + 1
CAM3, CAM5 = Vector((62.6, 2.8, 2.9)), Vector((218.0, -25.0, 52.0))


class Clouds:
    def __init__(self, cam, unit, seed):
        self.cam, self.unit, self.rng = cam, unit, random.Random(seed)
        self.M, self.bones, self.ways, self.n = R.Mesh(), [("Root", Vector((0, 0, 0)))], {"Root": [Matrix.Identity(4)] * N}, 0

    def add(self, at, t0, v, size, full, thin, drag=0.9, rise=0.3, spin=0.3, grow=0.55, wind=(0.0, 0.0), dense=1.0, floor=None):
        """at, v: where it starts and how fast; size, full: its first and last size (m); thin: the size at which it is gone."""
        rng, self.n = self.rng, self.n + 1
        name = "Cloud_%03d" % self.n
        look = (self.cam - at)
        z = look.normalized()
        x = Vector((0, 0, 1)).cross(z).normalized()
        y = z.cross(x)
        F = Matrix((x, y, z)).transposed()
        self.bones.append((name, at.copy()))
        q = [at + F @ Vector(k) for k in ((-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0))]
        self.M.add(q, [(0, 1, 2), (0, 2, 3)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)], [z] * 4, name, (rng.random(), min(dense, 1.0), min(thin / self.unit, 1.0)))
        a0, w = rng.uniform(0, 6.28), rng.gauss(0, spin)
        p, u, out = at.copy(), Vector(v), []
        for f in range(N):
            t = f / FPS - t0
            if t <= 0:
                s = 0.01
                out.append(Matrix.Translation(at) @ Matrix.Diagonal((s, s, s, 1.0)) @ Matrix.Translation(-at))
                continue
            for _ in range(4):
                dt = 1.0 / (FPS * 4)
                u += (Vector((wind[0], wind[1], rise)) - u) * drag * dt
                p += u * dt
            if floor is not None:
                p.z = max(p.z, floor)
            s = size + (full - size) * (1 - math.exp(-grow * t)) + 0.02 * full * t
            turn = (F @ Matrix.Rotation(a0 + w * t, 3, 'Z') @ F.transposed()).to_4x4()
            out.append(Matrix.Translation(p) @ turn @ Matrix.Diagonal((s, s, s, 1.0)) @ Matrix.Translation(-at))
        self.ways[name] = out


def near():
    C = Clouds(CAM3, 10.0, 31)
    rng = C.rng
    # spurts out of the opening joints, at each lurch
    for t0, n in ((1.22, 4), (1.56, 5), (2.02, 8), (2.62, 3)):
        for _ in range(n):
            a, r = rng.uniform(0, 6.28), 2.6 * math.sqrt(rng.random())
            C.add(Vector((R.MID[0] + r * math.cos(a), R.MID[1] + r * math.sin(a), 0.02)), t0 + rng.uniform(0, 0.12), (rng.gauss(0, 0.2), rng.gauss(-0.1, 0.2), rng.uniform(0.7, 1.5)), 0.12, rng.uniform(0.8, 1.5), 1.5,
                  drag=1.6, rise=0.12, grow=1.3, dense=rng.uniform(0.25, 0.5))
    # the air that the falling ground pushes out
    for i in range(38):
        k = (i + rng.random()) / 38
        t0 = 2.90 + 3.1 * k ** 1.15
        a, r = rng.uniform(0, 6.28), min(0.5 + 2.0 * (t0 - 2.85), 5.6) * math.sqrt(rng.random())
        at = Vector((R.MID[0] + r * math.cos(a), R.MID[1] + r * math.sin(a) * 1.1, rng.uniform(-1.6, -0.7)))
        out = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.2, 1.0)
        C.add(at, t0, out + Vector((0, -rng.uniform(0.2, 1.1), rng.uniform(2.2, 4.4))), 0.7, rng.uniform(3.6, 6.2), 7.5, drag=0.85, rise=rng.uniform(0.15, 0.5), wind=(0.15, -0.55), dense=rng.uniform(0.55, 1.0))
    # and the front that comes along the road
    for i in range(16):
        t0 = 3.9 + 2.6 * (i + rng.random()) / 16
        at = Vector((rng.uniform(57.5, 65.2), rng.uniform(8.8, 10.4), rng.uniform(0.0, 0.5)))
        C.add(at, t0, (rng.gauss(0.2, 0.35), -rng.uniform(1.8, 3.0), rng.uniform(0.2, 0.7)), 0.9, rng.uniform(3.0, 4.4), 6.5, drag=0.35, rise=0.35, spin=0.5, wind=(0.1, -1.0), dense=rng.uniform(0.5, 0.9), floor=0.35)
    return C


def far():
    """Seen from high up: the wall of dust that comes out of the hole once the first of the ground has reached its bottom, and the skirts that
    roll over the first roofs. The clouds are drawn in the order they are made in, so the farthest from the camera come first."""
    C = Clouds(CAM5, 100.0, 32)
    rng = C.rng
    mid, todo = Vector((79.0, 30.0, 0.0)), []
    for i in range(84):                                          # the air that the falling ground pushes out, straight up
        k = (i + rng.random()) / 84
        t0 = 2.05 + 3.9 * k
        a, r = rng.uniform(0, 6.28), min(7.0 + 20.0 * (t0 - 2.0), 25.0) * math.sqrt(rng.random())
        d = Vector((math.cos(a), math.sin(a), 0.0))
        todo.append((mid + d * r + Vector((0, 0, rng.uniform(-9.0, -3.0))), t0, d * rng.uniform(1.0, 5.0) + Vector((0.8, 0.0, rng.uniform(10.0, 17.0))), 6.0, rng.uniform(17.0, 32.0), 60.0,
                     dict(drag=0.33, rise=rng.uniform(1.0, 2.6), spin=0.12, grow=0.55, wind=(-1.0, 0.8), dense=rng.uniform(0.8, 1.0))))
    for i in range(64):                                          # and what rolls out over the edge and the first roofs
        t0 = 3.0 + 3.4 * (i + rng.random()) / 64
        a = rng.uniform(0, 6.28)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        todo.append((mid + d * rng.uniform(22.0, 27.0) + Vector((0, 0, rng.uniform(1.0, 5.0))), t0, d * rng.uniform(8.0, 13.0) + Vector((0, 0, rng.uniform(1.5, 5.0))), 5.0, rng.uniform(15.0, 24.0), 46.0,
                     dict(drag=0.26, rise=0.9, spin=0.16, grow=0.60, wind=(-1.0, 0.6), dense=rng.uniform(0.7, 1.0), floor=4.0)))
    todo.sort(key=lambda c: -(c[0] + c[2] * 1.6 - CAM5).length)      # where it is two seconds later
    for at, t0, v, size, full, thin, more in todo:
        C.add(at, t0, v, size, full, thin, **more)
    return C


def main():
    os.makedirs(R.OUT, exist_ok=True)
    info = {}
    for make, name, clip, mat in ((near, "SK_C_Dust", "AS_C_Dust", "M_C_Dust"), (far, "SK_C_Far", "AS_C_Far", "M_C_DustFar")):
        if "--only" in R.ARGS and R.ARGS[R.ARGS.index("--only") + 1] != name:
            continue
        C = make()
        ob, rig = R.to_blender(C.M, C.bones, C.ways, N, name, clip, [mat], True)
        info[name] = [len(C.bones), R.export(ob, rig, os.path.join(R.OUT, name + ".fbx"))]
    print("@@JSON@@" + json.dumps(info))


if __name__ == "__main__":
    main()
