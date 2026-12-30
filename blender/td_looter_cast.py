# ==========================================================================
#  THE DROP  -  the looter's stand-in body (Blender 5.3)
#  One more member of the cast, built by td_cast.py's own rig and proxy code so
#  he shares its skeleton layout and td_anim.py's clips: a man in filthy work
#  clothes with a wool hat, a dust mask, a head torch on a strap and a rucksack.
#  No helmet and no harness: he isn't rope-trained, which is the point.
#
#      blender -b --factory-startup -P blender/td_looter_cast.py -- [--preview review/td_looter_model.png]
#
#  Writes export/Looter/SK_Looter.fbx and export/Looter/Anim/A_Looter_{Idle,Walk,Run}.fbx
#  (unreal/Python/td_ue_looter.py imports them) and prints @@JSON@@{...}.
#  The rest of the cast is not rebuilt or re-exported, and he is kept out of export/Cast, which
#  td_ue_import.py expects to hold only the named cast with all nine clips each.
# ==========================================================================
import importlib.util
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(BASE, "export", "Looter")

# name, height m, shoulder width x, hip width x, limb thickness x, top, pants, helmet
LOOTER = ("Looter", 1.76, 1.04, 1.02, 1.08, (0.085, 0.075, 0.055), (0.050, 0.052, 0.058), None)
CLIPS = ("Idle", "Walk", "Run")
PACK = (0.075, 0.085, 0.060)     # an old canvas rucksack
WOOL = (0.060, 0.045, 0.040)     # the hat
MASK = (0.300, 0.300, 0.280)     # a paper dust mask, grey with it
LAMP = (0.900, 0.860, 0.700)     # the head torch's lens


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def kit(cast, rig, proxy, k):
    """Hat, mask, head torch, strap and rucksack, each skinned to the one bone it rides on."""
    me = proxy.data
    first = len(me.materials)
    for name, col, rough in (("M_Cast_Looter_Pack", PACK, 0.85), ("M_Cast_Looter_Hat", WOOL, 0.95),
                             ("M_Cast_Looter_Mask", MASK, 0.7), ("M_Cast_Looter_Lamp", LAMP, 0.25)):
        me.materials.append(cast.material(name, col, rough))
    pack, hat, mask, lamp = first, first + 1, first + 2, first + 3
    bm = bmesh.new()
    bm.from_mesh(me)
    deform = bm.verts.layers.deform.verify()
    head = rig.data.bones["DEF-spine.006"]
    L, M, g = head.length, head.matrix_local, proxy.vertex_groups["DEF-spine.006"].index
    # along the head bone: y up the skull, z out through the face
    cast.ellipsoid(bm, g, deform, hat, Vector((0, 0.66 * L, -0.004 * k)), (0.083 * k, 0.074 * k, 0.100 * k), M, segs=16, rings=8)
    cast.ellipsoid(bm, g, deform, mask, Vector((0, 0.17 * L, 0.060 * k)), (0.054 * k, 0.046 * k, 0.050 * k), M, segs=12, rings=7)
    cast.ellipsoid(bm, g, deform, pack, Vector((0, 0.60 * L, 0.0)), (0.086 * k, 0.014 * k, 0.103 * k), M, segs=16, rings=4)
    cast.ellipsoid(bm, g, deform, lamp, Vector((0, 0.60 * L, 0.106 * k)), (0.032 * k, 0.026 * k, 0.022 * k), M, segs=10, rings=6)
    chest = rig.data.bones["DEF-spine.003"]
    cast.ellipsoid(bm, proxy.vertex_groups["DEF-spine.003"].index, deform, pack, Vector((0, 0.05 * chest.length, -0.200 * k)),
                   (0.135 * k, 0.200 * k, 0.105 * k), chest.matrix_local, segs=14, rings=9)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True


def preview(path, rig):
    """Two views side by side, Workbench, so the build can be looked at without opening Blender."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 620, 900
    sc.render.film_transparent = False
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 105
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((rig.location.x, rig.location.y, 0.92))
    out = []
    for tag, off in (("front", Vector((1.6, -4.6, 0.55))), ("back", Vector((-2.2, 4.3, 0.55)))):
        cam.location = target + off
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.splitext(path)[0] + "_" + tag + ".png"
        bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    bpy.data.objects.remove(cam)
    return out


def main(argv):
    if bpy.app.background:                   # the start-up cube, lamp and camera: not ours, and in the way
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    cast, anim = load("td_cast"), load("td_anim")
    cast.BASE_DIR = anim.BASE_DIR = BASE
    bpy.context.scene.render.fps = anim.FPS  # the clips are counted in frames at 30: a 24 fps scene plays them slow
    cast.EXPORT_DIR = OUT
    cast.EXPORT = False                      # exported below, once he has his kit on
    cast.CAST = [LOOTER]
    report = cast.main()[0]
    rig, proxy = bpy.data.objects["RIG_Looter"], bpy.data.objects["SK_Looter_Proxy"]
    kit(cast, rig, proxy, LOOTER[1] / 1.80)
    sk = cast.export_fbx(rig, proxy)
    anim.CLIPS = {c: anim.CLIPS[c] for c in CLIPS}
    library = anim.build_library(["RIG_Looter"])
    anim.export_clips(["RIG_Looter"], os.path.join(OUT, "Anim"))
    clips = {c: os.path.join(OUT, "Anim", "A_Looter_%s.fbx" % c) for c in CLIPS}
    k = LOOTER[1] / 1.80
    out = {"sk": sk, "sk_bytes": os.path.getsize(sk), "bones": report["bones"], "def": report["def"],
           "tris": sum(len(p.vertices) - 2 for p in proxy.data.polygons), "materials": [m.name for m in proxy.data.materials],
           "dimensions": [round(v, 3) for v in proxy.dimensions], "actions": library.get("RIG_Looter"),
           "clips": {c: os.path.getsize(p) if os.path.exists(p) else None for c, p in clips.items()},
           "frames": {c: anim.LOOP[c] for c in CLIPS}, "fps": bpy.context.scene.render.fps,
           # ground covered by one loop, m: the stride over the share of the loop a foot is down (td_anim.gait)
           "loop_metres": {"Walk": round(0.78 * k / 0.62, 3), "Run": round(1.35 * k / 0.40, 3)}}
    if "--preview" in argv:
        path = argv[argv.index("--preview") + 1]
        out["preview"] = preview(path if os.path.isabs(path) else os.path.join(BASE, path), rig)
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
