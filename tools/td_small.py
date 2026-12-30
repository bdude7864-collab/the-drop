"""THE DROP - pictures of a run made small, to look at many at once (run in Blender, headless):
    q.blender("tools/td_small.py", who="...", args=["<prefix>", "<since: seconds of the clock, or 0>", "960"])
Every Saved/Screenshots/WindowsEditor/TD_Shot*.png younger than that becomes review/q/sm/<prefix>_<nn>.jpg, and all of them go into review/q/sm/<prefix>.zip.
"""
import glob
import json
import os
import sys
import zipfile

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
out = os.path.join(ROOT, "review", "q", "sm")
os.makedirs(out, exist_ok=True)
for f in glob.glob(os.path.join(out, a[0] + "_*.jpg")):
    os.remove(f)
since, wide = float(a[1]), int(a[2]) if len(a) > 2 else 960
src = sorted((f for f in glob.glob(os.path.join(ROOT, "TheDrop", "Saved", "Screenshots", "WindowsEditor", "TD_Shot*.png")) if os.path.getmtime(f) >= since), key=os.path.getmtime)
s = bpy.context.scene
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 82
s.view_settings.view_transform = "Raw"
z = zipfile.ZipFile(os.path.join(out, a[0] + ".zip"), "w", zipfile.ZIP_STORED)
for i, f in enumerate(src):
    im = bpy.data.images.load(f)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    im.scale(wide, max(1, round(h * wide / w)))
    p = os.path.join(out, "%s_%02d.jpg" % (a[0], i + 1))
    im.save_render(p, scene=s)
    bpy.data.images.remove(im)
    z.write(p, os.path.basename(p))
z.close()
print("@@JSON@@" + json.dumps({"pictures": len(src), "mb": round(os.path.getsize(os.path.join(out, a[0] + ".zip")) / 1e6, 1)}))
