# THE DROP - render the shots saved in a creature/concept .blend on this machine's GPU.
#   blender -b FILE.blend --python td_render_shots.py -- --out DIR --prefix NAME --shots hero,head
#           [--samples 192] [--res 1920]
# A shot is a camera CAM_<shot> plus its own spot LGT_HeadLamp_<shot>; the others are switched off.
import bpy, sys, os, time, json

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
o = {"out": "", "prefix": "TD_Shot", "shots": "hero", "samples": "192", "res": "1920"}
for i in range(len(a) - 1):
    if a[i].startswith("--") and a[i][2:] in o:
        o[a[i][2:]] = a[i + 1]
scene = bpy.context.scene
cp = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        cp.compute_device_type = t
        break
    except TypeError:
        continue
cp.get_devices()
for d in cp.devices:
    d.use = d.type != 'CPU'
scene.cycles.device = 'GPU'
scene.cycles.samples = int(o["samples"])
scene.render.resolution_x = int(o["res"])
scene.render.resolution_y = int(int(o["res"]) * 9 / 16)
out = {}
os.makedirs(o["out"], exist_ok=True)
for shot in o["shots"].split(","):
    scene.camera = bpy.data.objects["CAM_" + shot]
    for ob in bpy.data.objects:
        if ob.name.startswith("LGT_HeadLamp_"):
            ob.hide_render = ob.name != "LGT_HeadLamp_" + shot
    scene.render.filepath = os.path.join(o["out"], "%s_%s.png" % (o["prefix"], shot.capitalize()))
    t = time.time()
    bpy.ops.render.render(write_still=True)
    out[shot] = round(time.time() - t, 1)
print("@@JSON@@" + json.dumps({"render_s": out, "device": scene.cycles.device}))
