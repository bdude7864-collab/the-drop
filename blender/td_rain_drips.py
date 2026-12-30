"""THE DROP - where the rain drips: export/weather/SM_TD_RainDrips.fbx, one mesh in the street's own coordinates.

    q.blender("blender/td_rain_drips.py", who="rain")

Water leaves a building where an underside ends: the outer edges of balconies, the bus shelters' roofs, shop fascias, gutters,
and the torn floors of the hanging block. So the edges are found, not placed: every face that looks down in a building's mesh
gives up those of its sides that stand clear of the wall. Drips sit along them, bunched as they are in life (water collects at a
few low spots), more on a shelter's roof than on a gutter, which only leaks at its joints.

Each drip is two quads: the falling drop and its hit on the ground. Every corner lies at the drop's starting point; the
material (td_ue_rain.py) does the falling. UV0 the corner, UV1 (fall in cm / 4000, a random number), UV2 (0 drop, 1 hit; another).

Reads the placements from export/city/TD_City_Layout.json and review/level_probe.json (unreal/Python/td_ue_level_probe.py makes
it: run that again when Halloran Court changes) and the ground's height from the rain map.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.environ.get("TD_ROOT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.environ.get("TD_RAIN_OUT") or os.path.join(ROOT, "export", "weather")
AREA = (-5200.0, 14600.0, -6800.0, 3400.0)               # x and y, cm: what can be seen from the street on foot
HOLE = (7930.0, -3126.0, 3300.0)
# mesh: (folder, spacing in cm, how far out of the wall an underside must reach, kind)
SOURCES = {"SM_HC_Balcony": ("HalloranCourt", 17.0, 20.0, "slab"), "SM_HC_Floor_Broken_A": ("HalloranCourt", 42.0, 0.0, "torn"),
           "SM_HC_Floor_Broken_B": ("HalloranCourt", 42.0, 0.0, "torn"), "SM_HC_Floor_Broken_C": ("HalloranCourt", 42.0, 0.0, "torn"),
           "SM_City_BusShelter": ("city", 7.0, 0.0, "shelter"), "SM_City_Flats6": ("city", 26.0, 40.0, "slab"),
           "SM_City_ShopRow3": ("city", 34.0, 12.0, "slab"), "SM_City_ShopRow4": ("city", 34.0, 12.0, "slab"),
           "SM_City_ShopCorner": ("city", 34.0, 12.0, "slab"), "SM_City_Terrace3R": ("city", 95.0, 11.0, "slab"),
           "SM_City_Terrace4": ("city", 95.0, 11.0, "slab")}


def edges_of(name):
    """[(a, b)]: the drip edges of a mesh, in Unreal-local cm."""
    folder, _, reach, kind = SOURCES[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "export", folder, name + ".fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    out = []
    for ob in new:
        if ob.type != "MESH" or ob.name.startswith("UCX"):
            continue
        me, mw = ob.data, ob.matrix_world
        co = np.array([mw @ v.co for v in me.vertices]) * np.array([100.0, -100.0, 100.0])      # Unreal's way round
        nm = mw.to_3x3().normalized()
        lo, hi = co.min(axis=0), co.max(axis=0)
        key = {}                                       # edges by place: hard edges are split in these meshes
        for p in me.polygons:
            down = (nm @ p.normal).z < -0.80
            if down and kind == "slab" and p.area < 0.25:      # a slab, a fascia, a gutter; not a rail or a sill
                continue
            vs = list(p.vertices)
            for i, a in enumerate(vs):
                b = vs[(i + 1) % len(vs)]
                ka, kb = tuple(np.round(co[a], 0)), tuple(np.round(co[b], 0))
                key.setdefault((min(ka, kb), max(ka, kb)), []).append((down, a, b))
        for (ka, kb), uses in key.items():
            if all(u[0] for u in uses) or not any(u[0] for u in uses):     # inside an underside, or no underside at all
                continue
            _, a, b = next(u for u in uses if u[0])
            pa, pb = co[a], co[b]
            if abs(pa[2] - pb[2]) > 25.0 or np.linalg.norm(pa - pb) < 4.0:
                continue
            y = 0.5 * (pa[1] + pb[1])
            if kind == "torn":
                if y > -120.0:                         # the torn side only
                    continue
            elif kind == "shelter":
                if pa[2] < 200.0:                      # the roof, not the bench
                    continue
                m = 0.5 * (pa + pb)                    # and of the roof the rim
                if m[0] - lo[0] > 4.0 and hi[0] - m[0] > 4.0 and m[1] - lo[1] > 4.0 and hi[1] - m[1] > 4.0:
                    continue
            elif max(pa[1], pb[1]) < reach:
                back = np.array([v[1] for v in co]).min()
                if name.startswith("SM_City_Terrace") and max(pa[1], pb[1]) < back + 3.0:
                    pass                               # the back gutter
                else:
                    continue
            elif min(pa[1], pb[1]) < 4.0 and abs(pa[1] - pb[1]) < 4.0:
                continue                               # the side against the wall
            out.append((pa, pb))
    for ob in new:
        bpy.data.objects.remove(ob, do_unlink=True)
    return out


def axes(pitch, yaw, roll):
    sp, cp, sy, cy, sr, cr = (f(math.radians(v)) for v in (pitch, yaw, roll) for f in (math.sin, math.cos))
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp],
                     [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]])


def placements():
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as f:
        lay = json.load(f)
    with open(os.path.join(ROOT, "review", "level_probe.json")) as f:
        probe = json.load(f)
    for key, b in lay["batches"].items():
        if b["mesh"] in SOURCES and not key.endswith("|far"):
            for (x, y, z, yaw, _) in b["items"]:
                if AREA[0] < x < AREA[1] and AREA[2] < y < AREA[3]:
                    yield b["mesh"], np.array([x, y, z]), axes(0.0, yaw, 0.0)
    for a in probe["actors"]:
        if a.get("mesh") in SOURCES and a.get("class") == "StaticMeshActor":
            yield a["mesh"], np.array(a["loc"], dtype=float), axes(*(a.get("rot") or (0.0, 0.0, 0.0)))


class RainMap:
    def __init__(self):
        with open(os.path.join(OUT, "TD_RainMap.json")) as f:
            m = json.load(f)
        im = bpy.data.images.load(os.path.join(OUT, "T_TD_RainMap.png"))
        im.colorspace_settings.name = "Non-Color"
        n = im.size[0]
        px = np.empty(n * n * im.channels, dtype=np.float32)
        im.pixels.foreach_get(px)
        self.t = px.reshape(n, n, im.channels)[::-1, :, 0] * (m["depth_max"] - m["depth_min"]) + m["depth_min"]
        self.o, self.d, self.r, self.u = (np.array(m[k]) for k in ("origin", "dir", "right", "up"))
        self.n, self.w = n, m["width_cm"]

    def lies_at(self, p):
        """Is there a surface under the open sky at this point?"""
        rel = p - self.o
        i, j = int((0.5 + rel @ self.r / self.w) * self.n), int((0.5 - rel @ self.u / self.w) * self.n)
        return 0 <= i < self.n and 0 <= j < self.n and abs(self.t[j, i] - rel @ self.d) < 14.0


def ground(rm, p, out):
    """The height the drop lands at, or None over the hole."""
    if (p[0] - HOLE[0]) ** 2 + (p[1] - HOLE[1]) ** 2 < HOLE[2] ** 2:
        q = p + out * 30.0
        for z in (15.0, 0.0, -30.0):
            if rm.lies_at(np.array([q[0], q[1], z])) and p[1] > -150.0:
                return z
        return None
    for step in (0.0, 40.0, 90.0):
        q = p + out * step
        for z in (15.0, 0.0):
            if rm.lies_at(np.array([q[0], q[1], z])):
                return z
    return 15.0


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    local = {name: edges_of(name) for name in SOURCES}
    rm = RainMap()
    rng = np.random.default_rng(66)
    starts, falls, lands, counts = [], [], [], {}
    for name, loc, ax in placements():
        _, gap, _, kind = SOURCES[name]
        for a, b in local[name]:
            wa, wb = a @ ax + loc, b @ ax + loc
            ln = np.linalg.norm(wb - wa)
            n = ln / gap
            n = int(n) + (rng.random() < n - int(n))
            if n == 0:
                continue
            # bunched: half of them within a hand of a few low spots
            spots = rng.random(max(1, n // 5))
            s = np.where(rng.random(n) < 0.5, spots[rng.integers(0, spots.size, n)] + rng.normal(0.0, 7.0 / max(ln, 7.0), n), rng.random(n))
            out = np.cross(wb - wa, (0.0, 0.0, 1.0))
            out = out / (np.linalg.norm(out) + 1e-9)
            mid = 0.5 * (wa + wb)
            if (mid + out - loc) @ (mid - loc) < (mid - loc) @ (mid - loc):
                out = -out
            leaning = abs(ax[1][2]) > 0.05
            for k in np.clip(s, 0.0, 1.0):
                p = wa + (wb - wa) * k
                if leaning and kind == "slab" and loc[2] > 350.0:
                    g = p[2] - 285.0                   # the block leans back: this one drips on the balcony below
                elif leaning and kind == "slab" and p[1] > -80.0:
                    g = 15.0
                else:
                    g = ground(rm, p, out)
                starts.append(p + np.array([0.0, 0.0, -0.5]))
                falls.append(min(3600.0, p[2] - g) if g is not None else 3600.0)
                lands.append(g is not None)
                counts[name] = counts.get(name, 0) + 1
    p, h, land = np.array(starts), np.array(falls), np.array(lands)
    keep = h > 40.0
    p, h, land = p[keep], h[keep], land[keep]
    n = len(p)
    r = rng.random((n, 2))
    corner = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    verts, uv0, uv1, uv2 = [], [], [], []
    for kind in (0, 1):
        sel = np.ones(n, bool) if kind == 0 else land
        m = int(sel.sum())
        q = np.stack([p[sel, 0], -p[sel, 1], p[sel, 2]], 1) / 100.0            # Blender metres
        off = np.stack([(corner[:, 0] - 0.5) * 0.02, np.zeros(4), (corner[:, 1] - 0.5) * 0.02], 1)
        verts.append((q[:, None, :] + off[None]).reshape(-1, 3))
        uv0.append(np.tile(np.stack([corner[:, 0], 1.0 - corner[:, 1]], 1), (m, 1)))
        uv1.append(np.stack([h[sel] / 4000.0, 1.0 - r[sel, 0]], 1).repeat(4, axis=0))
        uv2.append(np.stack([np.full(m, float(kind)), 1.0 - r[sel, 1]], 1).repeat(4, axis=0))
    v = np.concatenate(verts)
    f = np.arange(len(v)).reshape(-1, 4)
    me = bpy.data.meshes.new("SM_TD_RainDrips")
    me.from_pydata(v.tolist(), [], f.tolist())
    for i, uv in enumerate((uv0, uv1, uv2)):
        me.uv_layers.new(name="UV%d" % i).data.foreach_set("uv", np.concatenate(uv).astype(np.float32).ravel())
    ob = bpy.data.objects.new("SM_TD_RainDrips", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.new("M_TD_RainDrips"))
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, "SM_TD_RainDrips.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False)
    print("@@JSON@@" + json.dumps({"drips": n, "landing": int(land.sum()), "by": counts, "edges": {k: len(e) for k, e in local.items()},
                                   "falls": [round(float(x)) for x in np.percentile(h, (0, 25, 50, 75, 100))]}))
    if os.environ.get("TD_RAIN_DUMP"):
        np.save(os.environ["TD_RAIN_DUMP"], np.concatenate([p, h[:, None], land[:, None]], 1))


if __name__ == "__main__":
    sys.exit(main())
