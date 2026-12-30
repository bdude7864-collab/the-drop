# ==========================================================================
#  THE DROP  -  Glim body: game asset export (Blender 5.3, background)
#
#  The whole animal for the game, from the hero sculpt (TD_Creature_Glim_v002.blend,
#  td_creature_glim.py): the skin cut down from 1.3 M triangles to a game budget,
#  the skin shader baked into vertex colour (as the jumpscare head is), eyes,
#  teeth, claws and photophores kept as they are, all in the animal's own frame
#  (on the floor, surface z = 0, facing -Y, back +Z) and exported as one FBX
#  with material slots named for the Unreal materials (M_TD_Glim_*). Static and
#  in its crawl pose for now; the rig and the crawl come next.
#
#  blender -b blender/TD_Creature_Glim_v002.blend -P blender/td_glim_body_export.py -- [--fbx PATH] [--tris 40000]
# ==========================================================================
import bpy, sys, os, json, time
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
o = {"fbx": os.path.join(HERE, "..", "export", "creature", "SM_TD_Glim_Body.fbx"), "tris": "40000"}
for i in range(len(a) - 1):
    if a[i].startswith("--") and a[i][2:] in o:
        o[a[i][2:]] = a[i + 1]
T0 = time.time()
scene = bpy.context.scene

# object: (exported name, Unreal material, flat colour for the slot)
KEEP = {"SK_Glim_Hi": ("SM_TD_Glim_Body_Skin", "M_TD_Glim_Skin", (0.45, 0.36, 0.34)),
        "SK_Glim_Eyes": ("SM_TD_Glim_Body_Eyes", "M_TD_Glim_Eye", (0.01, 0.01, 0.01)),
        "SK_Glim_Teeth": ("SM_TD_Glim_Body_Teeth", "M_TD_Glim_Teeth", (0.66, 0.61, 0.49)),
        "SK_Glim_Claws": ("SM_TD_Glim_Body_Claws", "M_TD_Glim_Teeth", (0.30, 0.27, 0.22)),   # keratin, like the teeth
        "SK_Glim_Photophores": ("SM_TD_Glim_Body_Photophores", "M_TD_Glim_Photophore", (0.3, 0.9, 0.8))}

root = bpy.data.objects["GLIM_Root"]
to_root = root.matrix_world.inverted()
for ob in list(bpy.data.objects):
    if ob.name not in KEEP:
        bpy.data.objects.remove(ob, do_unlink=True)
objs = []
for name in KEEP:
    ob = bpy.data.objects[name]
    ob.data.transform(to_root @ ob.matrix_world)       # into the animal's own frame
    ob.parent = None
    ob.matrix_world = Matrix()
    objs.append(ob)

body = bpy.data.objects["SK_Glim_Hi"]
st = {"hi_tris": sum(len(p.vertices) - 2 for p in body.data.polygons)}
mod = body.modifiers.new("Decimate", 'DECIMATE')
mod.decimate_type = 'COLLAPSE'
mod.ratio = min(1.0, float(o["tris"]) / max(1, st["hi_tris"]))
mod.use_collapse_triangulate = True
with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body], selected_editable_objects=[body]):
    bpy.ops.object.modifier_apply(modifier=mod.name)
for p in body.data.polygons:
    p.use_smooth = True

# the skin shader (colour, veins, cavities, mouth) baked into vertex colour, as the jumpscare head is
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
ca = body.data.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
body.data.color_attributes.active_color = ca
for ob in scene.objects:
    ob.select_set(ob is body)
bpy.context.view_layer.objects.active = body
scene.render.bake.target = 'VERTEX_COLORS'
t = time.time()
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS')
st["bake_s"] = round(time.time() - t, 1)

plain = {}
for ob in objs:
    new, mat, rgb = KEEP[ob.name]
    if mat not in plain:
        m = bpy.data.materials.new(mat)
        m.diffuse_color = (*rgb, 1)
        plain[mat] = m
    ob.data.materials.clear()
    ob.data.materials.append(plain[mat])
    ob.name = new
st.update(tris={ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in objs},
          dims=[round(v, 3) for v in body.dimensions],
          zmin=round(min((ob.matrix_world @ v.co).z for ob in objs for v in ob.data.vertices), 3),
          eyes_y=round(sum(v.co.y for v in bpy.data.objects["SM_TD_Glim_Body_Eyes"].data.vertices)
                       / max(1, len(bpy.data.objects["SM_TD_Glim_Body_Eyes"].data.vertices)), 3))

for ob in scene.objects:
    ob.select_set(ob in objs)
os.makedirs(os.path.dirname(os.path.abspath(o["fbx"])), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.abspath(o["fbx"]), use_selection=True, object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                         use_tspace=False, colors_type='SRGB', bake_anim=False)
st["total_s"] = round(time.time() - T0, 1)
st["fbx"] = os.path.abspath(o["fbx"])
print("@@JSON@@" + json.dumps(st))
