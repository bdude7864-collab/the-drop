# ==========================================================================
#  THE DROP  -  radio props (Blender 5.3)
#  The two ends of the radio (Radio/TDRadioStations), in place of the coloured shapes:
#    SM_TD_Radio_Relay  the relay Eli sets down (mission 1.5): an olive transit case, 30 x 20 x 25 cm,
#                       ribbed, latched, with a carry handle, a pilot lamp on its face and a 60 cm whip
#                       on a spring base. Origin at the middle of the case.
#    SM_TD_Radio_Base   the Rim Base's mast: 3 m of alloy tube on a tripod with a ground-plane aerial,
#                       coax down to a battery box and handset at its foot. Origin at the middle of
#                       the mast (1.5 m up), like the pole it replaces.
#  Built with td_camp_props.py's blocks, tubes and rings; flat, worn colours, no textures yet.
#
#      blender -b --factory-startup -P blender/td_radio_props.py -- [--preview review/td_radio_props.png] [--save]
#
#  Writes export/Radio/*.fbx (unreal/Python/td_ue_radio_props.py imports them) and prints @@JSON@@{...}.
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
OUT = os.path.join(BASE, "export", "Radio")

# name, colour, roughness, metallic
MATERIALS = [
    ("M_TD_Radio_Olive", (0.085, 0.090, 0.045), 0.60, 0.3),   # painted alloy case, chipped
    ("M_TD_Radio_Black", (0.014, 0.014, 0.016), 0.75, 0.0),   # rubber, the whip, cable
    ("M_TD_Radio_Steel", (0.300, 0.300, 0.310), 0.38, 1.0),   # latches, bolts
    ("M_TD_Radio_Alloy", (0.420, 0.430, 0.440), 0.45, 1.0),   # the mast
    ("M_TD_Radio_Lens", (0.550, 0.030, 0.020), 0.20, 0.0),    # the pilot lamp's lens
    ("M_TD_Radio_Panel", (0.035, 0.037, 0.035), 0.55, 0.2),   # the face plate
]
OLIVE, BLACK, STEEL, ALLOY, LENS, PANEL = range(len(MATERIALS))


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


def relay():
    bm = bmesh.new()
    box(bm, (-0.150, 0.150), (-0.100, 0.100), (-0.125, 0.125), OLIVE, bevel=0.012, segments=3)
    for z in (-0.085, 0.060):                                                    # stiffening ribs right round
        box(bm, (-0.154, 0.154), (-0.104, 0.104), (z - 0.009, z + 0.009), OLIVE, bevel=0.004)
    box(bm, (-0.153, 0.153), (-0.103, 0.103), (0.092, 0.097), BLACK, bevel=0.001, segments=1)   # the lid's seal
    for sx in (-0.085, 0.085):                                                   # latches on the long side Eli faces
        box(bm, (sx - 0.018, sx + 0.018), (-0.111, -0.103), (0.062, 0.112), STEEL, bevel=0.003, segments=1)
        box(bm, (sx - 0.018, sx + 0.018), (0.103, 0.111), (0.062, 0.112), STEEL, bevel=0.003, segments=1)
    for sx in (-0.125, 0.125):                                                   # rubber feet
        for sy in (-0.075, 0.075):
            tube(bm, (sx, sy, -0.137), (sx, sy, -0.125), 0.014, BLACK, segments=10)
    # the carry handle, folded up
    tube(bm, (-0.060, 0.0, 0.125), (-0.060, 0.0, 0.150), 0.006, STEEL, segments=8)
    tube(bm, (0.060, 0.0, 0.125), (0.060, 0.0, 0.150), 0.006, STEEL, segments=8)
    tube(bm, (-0.066, 0.0, 0.153), (0.066, 0.0, 0.153), 0.011, BLACK, segments=10)
    # the face plate (+X): pilot lamp, a speaker grille, two knobs
    box(bm, (0.150, 0.154), (-0.082, 0.082), (-0.060, 0.105), PANEL, bevel=0.002, segments=1)
    tube(bm, (0.153, 0.0, 0.075), (0.166, 0.0, 0.075), 0.012, STEEL, segments=14)             # the lamp's bezel
    ball(bm, (0.166, 0.0, 0.075), (0.007, 0.0095, 0.0095), LENS, segs=12, rings=6)
    for i in range(5):
        box(bm, (0.1535, 0.1555), (-0.066, -0.014), (-0.040 + i * 0.016, -0.033 + i * 0.016), BLACK, bevel=0.0)
    for sy in (0.030, 0.060):
        tube(bm, (0.153, sy, -0.010), (0.170, sy, -0.010), 0.011, BLACK, segments=12)
        box(bm, (0.170, 0.172), (sy - 0.0015, sy + 0.0015), (-0.010, 0.001), OLIVE, bevel=0.0)
    # the whip: a spring base on the back corner, 60 cm of whip, a ball on its tip
    tube(bm, (-0.115, 0.070, 0.125), (-0.115, 0.070, 0.150), 0.013, STEEL, segments=12)
    for i in range(5):
        ring(bm, (-0.115, 0.070, 0.154 + i * 0.008), (0, 0, 1), 0.0085, 0.0028, STEEL, segs=12, sides=5)
    tube(bm, (-0.115, 0.070, 0.190), (-0.119, 0.073, 0.790), 0.0028, BLACK, segments=6, radius2=0.0016)
    ball(bm, (-0.119, 0.073, 0.792), (0.005, 0.005, 0.005), BLACK, segs=8, rings=5)
    return finish("SM_TD_Radio_Relay", bm)


def base():
    """z = 0 is the middle of the mast: the ground is at -1.5."""
    bm = bmesh.new()
    g = -1.5
    tube(bm, (0, 0, g + 0.55), (0, 0, 1.50), 0.019, ALLOY, segments=12)                        # the mast
    tube(bm, (0, 0, g + 0.50), (0, 0, g + 0.62), 0.034, STEEL, segments=12)                    # the tripod's hub
    for i in range(3):                                                                         # legs, their braces, feet
        a = math.radians(90 + i * 120)
        foot = Vector((0.62 * math.cos(a), 0.62 * math.sin(a), g + 0.012))
        tube(bm, (0.030 * math.cos(a), 0.030 * math.sin(a), g + 0.56), foot, 0.014, ALLOY, segments=8)
        tube(bm, (0.30 * math.cos(a), 0.30 * math.sin(a), g + 0.30), (0, 0, g + 0.86), 0.007, STEEL, segments=6)
        tube(bm, foot - Vector((0, 0, 0.012)), foot + Vector((0, 0, 0.006)), 0.032, BLACK, segments=10)
    tube(bm, (0, 0, g + 0.84), (0, 0, g + 0.88), 0.027, STEEL, segments=12)                    # the brace collar
    for z in (-0.20, 0.55):                                                                    # where the sections join
        tube(bm, (0, 0, z - 0.03), (0, 0, z + 0.03), 0.023, STEEL, segments=12)
    # the aerial: a ground plane, four radials drooping, a whip on a loading coil
    tube(bm, (0, 0, 1.50), (0, 0, 1.56), 0.026, BLACK, segments=12)
    for i in range(4):
        a = math.radians(45 + i * 90)
        tube(bm, (0.02 * math.cos(a), 0.02 * math.sin(a), 1.51), (0.46 * math.cos(a), 0.46 * math.sin(a), 1.33), 0.004, ALLOY, segments=6)
    tube(bm, (0, 0, 1.56), (0, 0, 1.62), 0.014, ALLOY, segments=10)
    tube(bm, (0, 0, 1.62), (0, 0, 2.30), 0.0035, ALLOY, segments=6, radius2=0.002)
    # coax taped down the mast to the set at its foot
    tube(bm, (0.021, 0.006, 1.48), (0.021, 0.006, g + 0.64), 0.0045, BLACK, segments=6)
    tube(bm, (0.021, 0.006, g + 0.64), (0.300, -0.200, g + 0.19), 0.0045, BLACK, segments=6)
    for z in (1.20, 0.75, 0.30, -0.15, -0.60):
        tube(bm, (0, 0, z - 0.012), (0, 0, z + 0.012), 0.0235, BLACK, segments=10)             # tape
    # the set: a battery box with the handset laid on it
    box(bm, (0.170, 0.520), (-0.330, -0.080), (g, g + 0.200), OLIVE, bevel=0.010, segments=3)
    box(bm, (0.166, 0.524), (-0.334, -0.076), (g + 0.150, g + 0.162), OLIVE, bevel=0.003)
    box(bm, (0.190, 0.500), (-0.334, -0.330), (g + 0.040, g + 0.130), PANEL, bevel=0.002, segments=1)
    ball(bm, (0.230, -0.338, g + 0.105), (0.009, 0.006, 0.009), LENS, segs=10, rings=5)
    for sx in (0.300, 0.360, 0.420):
        tube(bm, (sx, -0.334, g + 0.085), (sx, -0.350, g + 0.085), 0.011, BLACK, segments=10)
    box(bm, (0.230, 0.420), (-0.250, -0.200), (g + 0.200, g + 0.228), BLACK, bevel=0.008, segments=2)   # the handset
    box(bm, (0.230, 0.275), (-0.258, -0.192), (g + 0.200, g + 0.240), BLACK, bevel=0.008, segments=2)
    box(bm, (0.375, 0.420), (-0.258, -0.192), (g + 0.200, g + 0.240), BLACK, bevel=0.008, segments=2)
    for i in range(6):                                                                         # its curly lead
        ring(bm, (0.450 + i * 0.010, -0.225, g + 0.214), (1, 0, 0.15), 0.011, 0.0025, BLACK, segs=10, sides=5)
    return finish("SM_TD_Radio_Base", bm)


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


def preview(path, obs):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    out = []
    for ob, tag, loc, target, lens, res in ((obs[0], "relay", Vector((0.95, -0.85, 0.75)), Vector((0.0, 0.0, 0.16)), 50, (760, 900)),
                                            (obs[1], "base", Vector((3.2, -3.6, 0.2)), Vector((0.1, -0.05, 0.25)), 40, (640, 900))):
        for o in obs:
            o.hide_render = o is not ob
        cam_data.lens = lens
        sc.render.resolution_x, sc.render.resolution_y = res
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.splitext(path)[0] + "_" + tag + ".png"
        bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    for o in obs:
        o.hide_render = False
    bpy.data.objects.remove(cam)
    return out


def main(argv):
    if bpy.app.background:                   # the start-up cube, lamp and camera: not ours, and in the way
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for spec in MATERIALS:
        kit.material(*spec)
    obs = [relay(), base()]
    out = {"props": {}}
    for ob in obs:
        me = ob.data
        out["props"][ob.name] = {"fbx": export(ob), "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                                 "size_cm": [round(v * 100, 1) for v in ob.dimensions],
                                 "materials": sorted({me.materials[p.material_index].name for p in me.polygons})}
    if "--preview" in argv:
        path = argv[argv.index("--preview") + 1]
        out["preview"] = preview(path if os.path.isabs(path) else os.path.join(BASE, path), obs)
    if "--save" in argv:
        obs[1].location = (1.6, 0.0, 1.5)
        obs[0].location = (0.0, 0.0, 0.137)
        blend = os.path.join(HERE, "TD_Props_Radio_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        out["blend"] = blend
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
