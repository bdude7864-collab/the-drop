"""THE DROP - a quick look at the car park's meshes before they go to the engine. python3 td_garage_view.py out.jpg "x,y,z,pitch,yaw,fov" [names]: engine axes, metres and degrees."""
import glob
import math
import os
import sys

import td_garage_lib as G

bpy = G.bpy_()
from mathutils import Matrix, Vector  # noqa: E402

COL = {"Broken": (0.30, 0.27, 0.23), "Bar": (0.16, 0.06, 0.03), "Floor": (0.13, 0.13, 0.13), "Floor2": (0.13, 0.13, 0.13), "Ceiling": (0.36, 0.35, 0.33), "Wall": (0.33, 0.32, 0.30), "Column": (0.40, 0.38, 0.33),
       "Ramp": (0.15, 0.15, 0.15), "Steel": (0.35, 0.36, 0.37), "Shutter": (0.10, 0.16, 0.13)}
PLACES = {}


def load(names=(), skip=()):
    G.stage(sky=1.0)
    for f in sorted(glob.glob(os.path.join(G.OUT, "SM_Garage_*.fbx"))):
        n = os.path.basename(f)[:-4]
        if (names and not any(w in n for w in names)) or n in skip:
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f)
        for o in set(bpy.data.objects) - before:
            for i, m in enumerate(o.data.materials):
                k = m.name.split(".")[0]
                o.data.materials[i] = bpy.data.materials.get("v_" + k) or G.flat("v_" + k, COL.get(k, (0.3, 0.3, 0.3)), 0.8)
            for at, yaw in PLACES.get(n, [((0, 0, 0), 0)]):
                q = o if (at, yaw) == ((0, 0, 0), 0) else o.copy()
                if q is not o:
                    bpy.context.scene.collection.objects.link(q)
                q.matrix_world = Matrix.Translation(Vector((at[0], -at[1], at[2]))) @ Matrix.Rotation(math.radians(-yaw), 4, "Z") @ o.matrix_world
            if n in PLACES:
                o.hide_render = True


def shot(path, view, res=(960, 540), samples=12, exposure=0.0, sky=1.0, lamp=0.0):
    x, y, z, pitch, yaw, fov = view
    c = bpy.context.scene
    c.render.engine = "CYCLES"
    c.cycles.samples, c.cycles.use_denoising, c.cycles.max_bounces = samples, True, 4
    c.render.resolution_x, c.render.resolution_y = res
    cam = bpy.data.cameras.new("c")
    ob = bpy.data.objects.new("c", cam)
    c.collection.objects.link(ob)
    cam.angle = math.radians(fov)
    cam.clip_start = 0.05
    p, w = math.radians(pitch), math.radians(yaw)
    d = Vector((math.cos(p) * math.cos(w), -math.cos(p) * math.sin(w), math.sin(p)))
    ob.location = (x, -y, z)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.camera = ob
    c.view_settings.exposure = exposure
    if lamp:
        li = bpy.data.lights.new("l", "SPOT")
        li.energy, li.spot_size, li.shadow_soft_size = lamp, math.radians(75), 0.02
        lo = bpy.data.objects.new("l", li)
        lo.location, lo.rotation_euler = ob.location + Vector((0, 0, 0.1)), ob.rotation_euler
        c.collection.objects.link(lo)
    c.render.filepath = path
    c.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    bpy.ops.render.render(write_still=True)
    if lamp:
        bpy.data.objects.remove(lo)


COLS = {7: (-6.0, 7.75), 8: (-6.0, -7.75), 9: (-13.5, 7.75), 10: (-13.5, -7.75), 11: (-21.0, 7.75), 12: (-21.0, -7.75), 13: (-28.5, 7.75), 14: (-28.5, -7.75)}
for _n, (_x, _y) in COLS.items():
    PLACES["SM_Garage_Column_%02d" % _n] = [((_x, _y, 0.0), 0)]
PLACES["SM_Garage_Column_06"] = [((1.62, -7.9, -0.35), 0)]
PLACES["SM_Garage_Deck_B"] = [((0, 0, -2.85), 0)]
PLACES["SM_Garage_Bars_B"] = [((0, 0, -2.85), 0)]
PLACES["SM_Garage_Deck_D"] = [((0, 0, 2.85), 0)]
PLACES["SM_Garage_Bars_D"] = [((0, 0, 2.85), 0)]

if __name__ == "__main__":
    out, views = sys.argv[1], [tuple(float(x) for x in v.split(",")) for v in sys.argv[2].split(";")]
    load(sys.argv[3:])
    for i, v in enumerate(views):
        shot(out if len(views) == 1 else out.replace(".", "_%d." % i), v)
