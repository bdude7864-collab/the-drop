# ==========================================================================
#  THE DROP  -  thrown lights (Blender 5.3)
#  The three things Eli throws (Inventory/TDThrownLight), in place of the plain tin:
#    SM_TD_Light_RedFlare     crafted from spirit, rag and parts: a food tin with a red lens wired
#                             into its mouth, vent holes punched under the rim, a wrap of cloth tape
#                             to hold it by. 4.5 cm across, 12 cm long.
#    SM_TD_Light_Lure         crafted from a lamp cell, tape and parts: the cell, a reflector cut
#                             from a tin with a bulb in it, a relay taped to its side and two wires.
#    SM_TD_Light_RescueFlare  found: a mine-rescue hand flare. A waxed red paper tube on a plain
#                             card handle, a black band, a steel cap with a pull ring. 19 cm long.
#                             No maker, no lettering.
#  Each lies along Z with its lit end up and its origin at its middle, like the tin it replaces.
#  The lit end has its own material (RedLens, Bulb, Flame) so the game can light it.
#  Built with td_camp_props.py's blocks, tubes and rings; flat, worn colours, no textures yet.
#
#      blender -b --factory-startup -P blender/td_light_props.py -- [--preview review/td_light_props.png] [--save]
#
#  Writes export/Lights/*.fbx (unreal/Python/td_ue_light_props.py imports them) and prints @@JSON@@{...}.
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
OUT = os.path.join(BASE, "export", "Lights")

# name, colour, roughness, metallic
MATERIALS = [
    ("M_TD_Light_Tin", (0.200, 0.190, 0.170), 0.50, 0.9),       # a food tin, label long gone
    ("M_TD_Light_Worn", (0.420, 0.400, 0.360), 0.40, 1.0),      # its rims, rubbed bright
    ("M_TD_Light_RedLens", (0.550, 0.020, 0.015), 0.15, 0.0),   # the red flare's lens (lit in the game)
    ("M_TD_Light_Tape", (0.160, 0.170, 0.130), 0.85, 0.0),      # cloth tape
    ("M_TD_Light_Dark", (0.010, 0.010, 0.011), 0.90, 0.0),      # holes, the relay, soot, the black band
    ("M_TD_Light_Wire", (0.330, 0.200, 0.100), 0.45, 1.0),      # copper wire
    ("M_TD_Light_Cell", (0.100, 0.140, 0.170), 0.55, 0.1),      # the lamp cell's jacket
    ("M_TD_Light_Steel", (0.330, 0.330, 0.340), 0.40, 1.0),     # cell ends, the reflector, the flare's cap
    ("M_TD_Light_Bulb", (0.900, 0.860, 0.740), 0.15, 0.0),      # the lure's bulb (lit in the game)
    ("M_TD_Light_Card", (0.360, 0.280, 0.180), 0.90, 0.0),      # plain card handle
    ("M_TD_Light_RedPaper", (0.330, 0.035, 0.025), 0.70, 0.0),  # waxed red paper, faded
    ("M_TD_Light_Flame", (1.000, 0.300, 0.200), 0.50, 0.0),     # the rescue flare's burning end (lit in the game)
]
TIN, WORN, REDLENS, TAPE, DARK, WIRE, CELL, STEEL, BULB, CARD, REDPAPER, FLAME = range(len(MATERIALS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kit = load("td_camp_props")
box, tube, ball, ring = kit.box, kit.tube, kit.ball, kit.ring


def finish(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mat_name, *_ in MATERIALS:
        me.materials.append(bpy.data.materials[mat_name])
    me.uv_layers.new(name="UVMap")
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def red_flare():
    bm = bmesh.new()
    r = 0.0225
    tube(bm, (0, 0, -0.058), (0, 0, 0.050), r, TIN, segments=20)
    ring(bm, (0, 0, -0.058), (0, 0, 1), r, 0.0016, WORN, segs=20, sides=6)
    ring(bm, (0, 0, 0.050), (0, 0, 1), r, 0.0018, WORN, segs=20, sides=6)
    # the lens in its mouth, held by a turn of wire
    tube(bm, (0, 0, 0.050), (0, 0, 0.0555), 0.0195, REDLENS, segments=20)
    ball(bm, (0, 0, 0.0550), (0.0190, 0.0190, 0.0050), REDLENS, segs=16, rings=6)
    ring(bm, (0, 0, 0.0440), (0, 0, 1), r + 0.0008, 0.0008, WIRE, segs=20, sides=5)
    # vent holes punched under the rim
    for i in range(6):
        a = math.radians(60 * i + 15)
        c = Vector((math.cos(a), math.sin(a), 0.0))
        tube(bm, c * (r - 0.001) + Vector((0, 0, 0.034)), c * (r + 0.0004) + Vector((0, 0, 0.034)), 0.0030, DARK, segments=8)
    # a wrap of tape to hold it by
    tube(bm, (0, 0, -0.026), (0, 0, -0.002), r + 0.0008, TAPE, segments=20)
    return finish("SM_TD_Light_RedFlare", bm)


def lure():
    bm = bmesh.new()
    r = 0.0170
    # the cell and its ends
    tube(bm, (0, 0, -0.056), (0, 0, 0.010), r, CELL, segments=18)
    tube(bm, (0, 0, -0.060), (0, 0, -0.056), r + 0.0003, STEEL, segments=18)
    tube(bm, (0, 0, 0.010), (0, 0, 0.014), r + 0.0003, STEEL, segments=18)
    # the reflector, cut from a tin, and the bulb in it
    tube(bm, (0, 0, 0.014), (0, 0, 0.046), 0.0110, STEEL, segments=18, radius2=0.0235)
    ring(bm, (0, 0, 0.046), (0, 0, 1), 0.0235, 0.0010, WORN, segs=18, sides=5)
    ball(bm, (0, 0, 0.0465), (0.0215, 0.0215, 0.0100), BULB, segs=16, rings=6)
    # tape: round the cell, and binding the reflector's neck to it
    tube(bm, (0, 0, -0.034), (0, 0, -0.018), r + 0.0009, TAPE, segments=18)
    tube(bm, (0, 0, 0.004), (0, 0, 0.020), r + 0.0012, TAPE, segments=18)
    # the relay that makes it flash, taped to the side, and its two wires
    box(bm, (0.0160, 0.0270), (-0.0075, 0.0075), (-0.046, -0.022), DARK, bevel=0.0012)
    tube(bm, (0.0215, 0.0040, -0.022), (0.0125, 0.0040, 0.0165), 0.0008, WIRE, segments=6)
    tube(bm, (0.0215, -0.0040, -0.022), (0.0125, -0.0040, 0.0165), 0.0008, DARK, segments=6)
    tube(bm, (0.0215, 0.0, -0.046), (0.0100, 0.0, -0.0600), 0.0008, WIRE, segments=6)
    return finish("SM_TD_Light_Lure", bm)


def rescue_flare():
    bm = bmesh.new()
    # the card handle, the red paper body, the black band
    tube(bm, (0, 0, -0.092), (0, 0, -0.025), 0.0150, CARD, segments=18)
    tube(bm, (0, 0, -0.025), (0, 0, 0.080), 0.0158, REDPAPER, segments=18)
    tube(bm, (0, 0, 0.020), (0, 0, 0.034), 0.0161, DARK, segments=18)
    # the burning end: a scorched nozzle and the flame's heart
    tube(bm, (0, 0, 0.080), (0, 0, 0.091), 0.0125, DARK, segments=16)
    ball(bm, (0, 0, 0.0915), (0.0105, 0.0105, 0.0055), FLAME, segs=14, rings=6)
    # the cap and its pull ring
    tube(bm, (0, 0, -0.097), (0, 0, -0.092), 0.0162, STEEL, segments=18)
    ring(bm, (0, 0, -0.1040), (1, 0, 0), 0.0075, 0.0010, STEEL, segs=16, sides=5)
    return finish("SM_TD_Light_RescueFlare", bm)


def export(ob):
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
                             apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=False,
                             bake_anim=False)
    return path


def lay_out(obs):
    for ob, x in zip(obs, (-0.085, 0.0, 0.085)):
        ob.location = (x, 0.0, 0.0)


def preview(path, obs):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.display.shading.show_specular_highlight = True
    sc.render.resolution_x, sc.render.resolution_y = 1000, 760
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 85
    cam_data.clip_start = 0.01
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    lay_out(obs)
    target = Vector((0.0, 0.0, 0.0))
    cam.location = Vector((0.16, -0.58, 0.22))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    for ob in obs:
        ob.location = (0.0, 0.0, 0.0)
    return path


def main(argv):
    if bpy.app.background:                   # the start-up cube, lamp and camera: not ours, and in the way
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for spec in MATERIALS:
        kit.material(*spec)
    obs = [red_flare(), lure(), rescue_flare()]
    out = {"props": {}}
    for ob in obs:
        me = ob.data
        out["props"][ob.name] = {"fbx": export(ob), "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                                 "size_cm": [round(v * 100, 1) for v in ob.dimensions],
                                 "z_cm": [round(min(v.co.z for v in me.vertices) * 100, 1), round(max(v.co.z for v in me.vertices) * 100, 1)],
                                 "materials": sorted({me.materials[p.material_index].name for p in me.polygons})}
    if "--preview" in argv:
        path = argv[argv.index("--preview") + 1]
        out["preview"] = preview(path if os.path.isabs(path) else os.path.join(BASE, path), obs)
    if "--save" in argv:
        lay_out(obs)
        blend = os.path.join(HERE, "TD_Props_Lights_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        out["blend"] = blend
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
