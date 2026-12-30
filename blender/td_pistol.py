# ==========================================================================
#  THE DROP  -  the pistol (Blender 5.3)
#  A plain full-size 9 mm service pistol, steel with wooden grip panels, carried
#  for years: no maker, no markings. Built from bevelled blocks so every edge
#  catches the light; the bevels take a paler "worn" steel, which is where a
#  holster and hands rub the finish off first.
#
#      blender -b --factory-startup -P blender/td_pistol.py -- [--preview review/td_pistol_model.png] [--save]
#
#  Writes export/Gear/SM_TD_Pistol.fbx (the frame and barrel), SM_TD_Pistol_Slide.fbx and
#  SM_TD_Pistol_Mag.fbx (unreal/Python/td_ue_pistol.py imports them) and prints @@JSON@@{...}.
#  The three share one origin, the middle of the grip where the hand closes, so the game lays them
#  over each other and moves the slide back along -X and the magazine down the grip's rake. The
#  barrel runs along +X, the sights are up +Z, and +Y is the side Eli sees (the left of the gun).
#  The preview shows it locked back with the magazine half out.
# ==========================================================================
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))
OUT_DIR = os.path.join(BASE, "export", "Gear")
NAME = "SM_TD_Pistol"

# name, colour, roughness, metallic
MATERIALS = [
    ("M_TD_Pistol_Steel", (0.130, 0.136, 0.150), 0.42, 1.0),   # blued steel gone dull (a metal: its colour is its reflectance, ~0.13)
    ("M_TD_Pistol_Worn", (0.300, 0.290, 0.270), 0.34, 1.0),    # bare metal on the edges
    ("M_TD_Pistol_Grip", (0.070, 0.038, 0.022), 0.62, 0.0),    # walnut, dark with oil and hands
    ("M_TD_Pistol_Dark", (0.006, 0.006, 0.007), 0.90, 0.0),    # the bore, the port
    ("M_TD_Pistol_Dot", (0.780, 0.820, 0.700), 0.40, 0.0),     # sight dots (lit by the workbench's glow sights)
]
STEEL, WORN, GRIP, DARK, DOT = range(5)
RAKE = math.tan(math.radians(14.0))   # the grip leans back 14 degrees
SLIDE_TRAVEL = 0.038                  # how far the slide comes back (m)
TOP = 0.043                           # the frame's top / the slide's underside, above the grip's middle (m)


def material(name, color, rough, metal):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)
    m.roughness = rough
    m.metallic = metal
    return m


def box(bm, x, y, z, mat, bevel=0.0008, edge=None, rake=False, segments=2):
    """A block from x[0]..x[1], y[0]..y[1], z[0]..z[1], its edges bevelled; edge = the bevel's material."""
    lo, hi = Vector((x[0], y[0], z[0])), Vector((x[1], y[1], z[1]))
    m = Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal((hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 1.0))
    verts = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]
    if rake:                                           # lower is further back
        for v in verts:
            v.co.x -= RAKE * (TOP - v.co.z)
    faces = {f for v in verts for f in v.link_faces}
    for f in faces:
        f.material_index = mat
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        new = bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type='OFFSET', segments=segments, profile=0.5,
                              affect='EDGES', clamp_overlap=True)
        for f in new["faces"]:
            if f not in faces:
                f.material_index = mat if edge is None else edge
                f.smooth = True
    return faces


def tube(bm, x0, x1, y, z, radius, mat, segments=20):
    m = Matrix.Translation(((x0 + x1) / 2, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=radius,
                                  depth=abs(x1 - x0), matrix=m)["verts"]
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat
        f.smooth = len(f.verts) == 4


def part(name, shape):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for mat, *_ in MATERIALS:
        me.materials.append(bpy.data.materials[mat])
    bm = bmesh.new()
    shape(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UVMap")
    return ob


def slide(bm):
    w = 0.0135                                              # the slide's half width
    # the slide, with its serrations, port and sights
    box(bm, (-0.025, 0.145), (-w, w), (TOP + 0.002, 0.077), STEEL, bevel=0.0016, edge=WORN)
    for i in range(7):
        for side in (-1, 1):
            y = (side * w, side * (w + 0.0007))
            box(bm, (-0.019 + i * 0.0042, -0.0168 + i * 0.0042), (min(y), max(y)), (0.049, 0.073), STEEL, bevel=0.0003, edge=WORN, segments=1)
    box(bm, (0.048, 0.086), (-w - 0.0002, -0.003), (0.0745, 0.0773), DARK, bevel=0.0)                    # ejection port, top right
    box(bm, (0.132, 0.140), (-0.0017, 0.0017), (0.0765, 0.0815), STEEL, bevel=0.0004, edge=WORN, segments=1)   # front sight
    box(bm, (-0.021, -0.011), (-0.0105, 0.0105), (0.0765, 0.0790), STEEL, bevel=0.0005, edge=WORN, segments=1)
    for side in (-1, 1):
        y = (side * 0.0030, side * 0.0105)
        box(bm, (-0.021, -0.012), (min(y), max(y)), (0.0785, 0.0825), STEEL, bevel=0.0004, edge=WORN, segments=1)
        box(bm, (-0.02125, -0.0209), (side * 0.0068 - 0.0011, side * 0.0068 + 0.0011), (0.0794, 0.0816), DOT, bevel=0.0)
    box(bm, (0.13175, 0.1321), (-0.0011, 0.0011), (0.0789, 0.0811), DOT, bevel=0.0)


def frame(bm):
    # barrel and bore: it runs back inside the slide, and shows when the slide is back
    tube(bm, 0.060, 0.1492, 0.0, 0.0615, 0.0074, WORN)
    tube(bm, 0.1489, 0.1495, 0.0, 0.0615, 0.0046, DARK, segments=14)
    # frame, dust cover, beavertail, controls on the side Eli sees
    box(bm, (-0.028, 0.120), (-0.0128, 0.0128), (0.029, TOP + 0.002), STEEL, bevel=0.0012, edge=WORN)
    box(bm, (-0.043, -0.026), (-0.0105, 0.0105), (0.035, TOP + 0.001), STEEL, bevel=0.0018, edge=WORN)
    box(bm, (0.022, 0.052), (0.0128, 0.0146), (0.0395, 0.0445), STEEL, bevel=0.0005, edge=WORN, segments=1)   # slide stop
    box(bm, (-0.021, -0.006), (0.0128, 0.0152), (0.0400, 0.0465), STEEL, bevel=0.0006, edge=WORN, segments=1) # safety
    # hammer
    box(bm, (-0.037, -0.027), (-0.0040, 0.0040), (0.048, 0.071), STEEL, bevel=0.0010, edge=WORN, rake=True)
    # grip: the frame's backbone and the walnut panels
    box(bm, (-0.028, 0.020), (-0.0125, 0.0125), (-0.065, TOP - 0.012), STEEL, bevel=0.0030, edge=WORN, rake=True, segments=3)
    for side in (-1, 1):
        y = (side * 0.0125, side * 0.0158)
        box(bm, (-0.0225, 0.0145), (min(y), max(y)), (-0.056, 0.024), GRIP, bevel=0.0016, rake=True)
    # trigger guard and trigger
    box(bm, (0.003, 0.064), (-0.0055, 0.0055), (-0.0125, -0.0075), STEEL, bevel=0.0014, edge=WORN)   # back into the grip
    box(bm, (0.058, 0.064), (-0.0055, 0.0055), (-0.0125, 0.0300), STEEL, bevel=0.0014, edge=WORN)
    box(bm, (0.0300, 0.0350), (-0.0038, 0.0038), (-0.0040, 0.0290), WORN, bevel=0.0012, rake=False)


def magazine(bm):
    # the magazine: its body up inside the grip (seen only when it's out) and its foot under it
    box(bm, (-0.022, 0.012), (-0.0085, 0.0085), (-0.066, 0.020), STEEL, bevel=0.0012, edge=WORN, rake=True)
    box(bm, (-0.018, 0.008), (-0.0060, 0.0060), (0.0195, 0.0212), DARK, bevel=0.0, rake=True)              # its open top
    box(bm, (-0.031, 0.023), (-0.0138, 0.0138), (-0.0715, -0.065), DARK, bevel=0.0012, edge=STEEL, rake=True)


def build():
    for spec in MATERIALS:
        material(*spec)
    return [part(NAME, frame), part(NAME + "_Slide", slide), part(NAME + "_Mag", magazine)]


def preview(path, obs):
    # locked back, the magazine half out down the grip's rake
    obs[1].location = (-SLIDE_TRAVEL, 0.0, 0.0)
    obs[2].location = (-RAKE * 0.06, 0.0, -0.06)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.display.shading.show_specular_highlight = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 640
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 85
    cam_data.clip_start = 0.01
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((0.05, 0.0, 0.015))
    out = []
    # the side Eli sees, and roughly how he holds it: from behind, above and to the left
    for tag, off in (("side", Vector((0.0, 0.62, 0.05))), ("held", Vector((-0.42, 0.20, 0.17)))):
        cam.location = target + off
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.splitext(path)[0] + "_" + tag + ".png"
        bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    bpy.data.objects.remove(cam)
    for ob in obs:
        ob.location = (0.0, 0.0, 0.0)
    return out


def export(ob):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, ob.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
                             apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=False,
                             bake_anim=False)
    return out


def main(argv):
    if bpy.app.background:                   # the start-up cube, lamp and camera: not ours, and in the way
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    obs = build()
    out = {"parts": {}, "slide_travel_mm": round(SLIDE_TRAVEL * 1000), "rake_degrees": 14}
    for ob in obs:
        me = ob.data
        fbx = export(ob)
        out["parts"][ob.name] = {"fbx": fbx, "bytes": os.path.getsize(fbx), "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                                 "size_mm": [round(v * 1000) for v in ob.dimensions],
                                 "materials": sorted({me.materials[p.material_index].name for p in me.polygons})}
    out["tris"] = sum(v["tris"] for v in out["parts"].values())
    if "--preview" in argv:
        path = argv[argv.index("--preview") + 1]
        out["preview"] = preview(path if os.path.isabs(path) else os.path.join(BASE, path), obs)
    if "--save" in argv:
        blend = os.path.join(HERE, "TD_Gear_Pistol_v001.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        out["blend"] = blend
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
