# ==========================================================================
#  THE DROP  -  Glim jumpscare head: game asset export (Blender 5.3)
#
#  The face that fills the screen when a Glim catches you. Sculpted from the
#  same recipe as the hero (td_creature_glim.py) with the jaw swung open and
#  the head region at 1.5 mm, then cut to head and throat, put in the head's
#  own frame (faces -Y, eyes at the origin, so the game can rush it at the
#  lens), decimated to a game budget, the skin shader baked to vertex colour,
#  and exported as one FBX with four material slots.
#
#  python3 td_glim_scare_export.py -- [--fbx PATH] [--blend PATH] [--jaw 36] [--tris 70000]
# ==========================================================================
import bpy, bmesh, sys, os, math, json, time
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_creature_glim as G

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
o = {"fbx": os.path.join(HERE, "..", "export", "creature", "SM_TD_Glim_ScareHead.fbx"), "blend": "", "jaw": "36",
     "tris": "70000", "voxel": "0.0015", "preview": ""}
for i in range(len(a) - 1):
    if a[i].startswith("--") and a[i][2:] in o:
        o[a[i][2:]] = a[i + 1]
T0 = time.time()
G.JAW_OPEN = float(o["jaw"])
_, G.ROOT_M = G.POSES["floor"]
G.HEAD_YPR = (0.0, 0.0, 0.0)          # neutral head on the neck: the neck leaves straight back and down
hb = G.HEAD_BASE
G.GRID_BOUNDS = ((hb.x - 0.34, hb.y - 0.40, hb.z - 0.26), (hb.x + 0.34, hb.y + 0.30, hb.z + 0.20))

scene = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
coll = bpy.data.collections.new("SCARE")
scene.collection.children.link(coll)
body, parts, H, P, st = G.build(coll, float(o["voxel"]))
body.data.materials.append(G.mat_skin())

Hr = G.head_matrix()
Hi = Hr.inverted()
eye_mid = sum((Hi @ c for c, d in P.eyes), Vector()) / len(P.eyes)
M = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation(-eye_mid) @ Hi     # head frame, faces -Y, eyes at origin


def inside(v):
    h = Hi @ v
    return -0.05 < h.y < 0.33 and abs(h.x) < 0.10 and -0.26 < h.z < 0.11


def crop(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    mw = ob.matrix_world
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not inside(mw @ f.calc_center_median())], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.transform(M @ mw)
    ob.matrix_world = Matrix()


for ob in [body] + [parts[k] for k in ("Eyes", "Teeth", "Photophores")]:
    crop(ob)
bpy.data.objects.remove(parts["Claws"], do_unlink=True)
st["crop_tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
ratio = min(1.0, float(o["tris"]) / max(1, st["crop_tris"]))
G.apply_mod(body, 'DECIMATE', decimate_type='COLLAPSE', ratio=ratio, use_collapse_triangulate=True)
for p in body.data.polygons:
    p.use_smooth = True

# bake the skin shader (colour, veins, cavities, mouth, gums) into vertex colour
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
ca = body.data.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
body.data.color_attributes.active_color = ca
for ob in scene.objects:
    ob.select_set(False)
body.select_set(True)
bpy.context.view_layer.objects.active = body
scene.render.bake.target = 'VERTEX_COLORS'
t = time.time()
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS')
st["bake_s"] = round(time.time() - t, 1)


def plain(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m


body.data.materials.clear()
body.data.materials.append(plain("M_TD_Glim_Skin", (0.45, 0.36, 0.34)))
for key, name, rgb in (("Eyes", "M_TD_Glim_Eye", (0.01, 0.01, 0.01)), ("Teeth", "M_TD_Glim_Teeth", (0.66, 0.61, 0.49)),
                       ("Photophores", "M_TD_Glim_Photophore", (0.3, 0.9, 0.8))):
    parts[key].data.materials.clear()
    parts[key].data.materials.append(plain(name, rgb))
names = {"SK_Glim_Hi": "SM_TD_Glim_ScareHead_Skin", "SK_Glim_Eyes": "SM_TD_Glim_ScareHead_Eyes",
         "SK_Glim_Teeth": "SM_TD_Glim_ScareHead_Teeth", "SK_Glim_Photophores": "SM_TD_Glim_ScareHead_Photophores"}
objs = [body, parts["Eyes"], parts["Teeth"], parts["Photophores"]]
for ob in objs:
    ob.name = names.get(ob.name, ob.name)
st.update(tris=sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in objs),
          dims=[round(v, 3) for v in body.dimensions])

if o["preview"]:                                                   # quick look straight down the lunge
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    coll.objects.link(cam)
    cam.location = (0.04, -0.42, -0.20)
    cam.rotation_euler = (Vector((0, 0.06, -0.07)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 28
    scene.camera = cam
    lamp = bpy.data.objects.new("L", bpy.data.lights.new("L", 'SPOT'))
    coll.objects.link(lamp)
    lamp.location = (0.12, -0.5, -0.05)
    lamp.rotation_euler = (Vector((0, 0, 0)) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    lamp.data.energy = 6.0
    body.data.materials[0] = G.mat_skin()                          # render with the real shaders
    parts["Eyes"].data.materials[0] = G.mat_eye()
    parts["Teeth"].data.materials[0] = G.mat_simple("M_Glim_Teeth", (0.66, 0.61, 0.49), 0.48, sss=0.3, trans=0.2)
    parts["Photophores"].data.materials[0] = G.mat_photo()
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.cycles.samples = 24
    scene.view_settings.view_transform = 'AgX'
    scene.render.filepath = o["preview"]
    bpy.ops.render.render(write_still=True)
    body.data.materials[0] = bpy.data.materials["M_TD_Glim_Skin"]
    parts["Eyes"].data.materials[0] = bpy.data.materials["M_TD_Glim_Eye"]
    parts["Teeth"].data.materials[0] = bpy.data.materials["M_TD_Glim_Teeth"]
    parts["Photophores"].data.materials[0] = bpy.data.materials["M_TD_Glim_Photophore"]

for ob in scene.objects:
    ob.select_set(ob in objs)
os.makedirs(os.path.dirname(os.path.abspath(o["fbx"])), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.abspath(o["fbx"]), use_selection=True, object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                         use_tspace=False, colors_type='SRGB', bake_anim=False)
if o["blend"]:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o["blend"]))
st["total_s"] = round(time.time() - T0, 1)
st["fbx"] = os.path.abspath(o["fbx"])
print("@@JSON@@" + json.dumps(st))
