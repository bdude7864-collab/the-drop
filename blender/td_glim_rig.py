# ==========================================================================
#  THE DROP  -  Glim rig and crawl (Blender 5.3, background)
#
#  Rigs the game mesh made by td_glim_body_export.py (export/creature/SM_TD_Glim_Body.fbx) on the hero's own
#  anatomy (td_creature_glim.py: SPINE, NECK, TAIL, ARMS, LEGS, HEAD_BASE): root, three spine bones, neck, head,
#  four tail bones, and upper / lower / hand-or-foot on each limb. The skin is weighted by bone heat; the eyes and
#  teeth ride the head, the claws and photophores take the weights of the skin under them.
#
#  Crawl: an in-place loop of 0.5 s for about 1.4 m/s (the stalk), a lateral-sequence walk like a lizard's (left hind,
#  left fore, right hind, right fore), each foot on the rock for three quarters of the cycle and swung forward clear of
#  it for the rest, by IK; the spine and tail swing side to side in an S, the head held steady and turned to face the
#  way it goes. Baked to plain bone keys (no constraints) and exported as one skeletal FBX with the action
#  "Glim_Crawl"; Unreal plays it faster for the charge.
#
#  blender -b --factory-startup -P blender/td_glim_rig.py -- [--fbx-in PATH] [--fbx-out PATH] [--preview PNG]
# ==========================================================================
import bpy, sys, os, json, math, time
from mathutils import Vector, Matrix, kdtree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_creature_glim as G

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
o = {"fbx-in": os.path.join(HERE, "..", "export", "creature", "SM_TD_Glim_Body.fbx"),
     "fbx-out": "", "preview": "", "gait": "crawl"}
for i in range(len(a) - 1):
    if a[i].startswith("--") and a[i][2:] in o:
        o[a[i][2:]] = a[i + 1]
# the gaits, each its own FBX (the mesh goes out with the crawl; the others are bone keys only):
#   crawl   the stalk, 0.5 s a loop covering 0.67 m (1.33 m/s): a lateral-sequence walk
#   charge  the rush, 0.4 s a loop covering 1.78 m (4.4 m/s): diagonal pairs bounding, long low strides, head down
#   idle    standing, 2 s: feet planted, breathing, the head turning slowly, the tail tip twitching
GAITS = {"crawl": dict(cycle=15, stride=0.5, duty=0.75, lift=0.11, phase=(0.0, 0.25, 0.5, 0.75), sway=1.0, dip=0.012, head=0.0),
         "charge": dict(cycle=12, stride=0.8, duty=0.45, lift=0.16, phase=(0.0, 0.5, 0.5, 0.0), sway=1.6, dip=0.03, head=-10.0),
         "idle": dict(cycle=60, stride=0.0, duty=1.0, lift=0.0, phase=(0.0, 0.0, 0.0, 0.0), sway=0.35, dip=0.006, head=0.0)}
GAIT = GAITS[o["gait"]]
if not o["fbx-out"]:
    o["fbx-out"] = os.path.join(HERE, "..", "export", "creature", "SK_TD_Glim.fbx" if o["gait"] == "crawl"
                                else "A_TD_Glim_%s.fbx" % o["gait"].capitalize())
T0 = time.time()
st = {"gait": o["gait"]}
scene = bpy.context.scene
FPS, CYCLE = 30, GAIT["cycle"]

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=os.path.abspath(o["fbx-in"]))
parts = {ob.name: ob for ob in scene.objects if ob.type == 'MESH'}
for ob in parts.values():                                   # back into the animal's own frame, 1 unit = 1 m
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = Matrix()
scene.render.fps = FPS                                      # after the import, which brings the file's frame rate
scene.frame_start, scene.frame_end = 0, CYCLE
skin = next(ob for n, ob in parts.items() if n.endswith("_Skin"))
st["parts"] = sorted(parts)

V = lambda p: Vector(p)
SP = [V(p) for p, r in G.SPINE]           # hips (+Y) to chest (-Y)
NK = [V(p) for p, r in G.NECK]
TL = [V(p) for p, r in G.TAIL]
eyes = next(ob for n, ob in parts.items() if n.endswith("_Eyes"))
eye_mid = sum((v.co for v in eyes.data.vertices), Vector()) / len(eyes.data.vertices)

# --- the skeleton -------------------------------------------------------------------------------------------
arm_data = bpy.data.armatures.new("RIG_TD_Glim")
rig = bpy.data.objects.new("RIG_TD_Glim", arm_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[rig]):
    bpy.ops.object.mode_set(mode='EDIT')
eb = arm_data.edit_bones


def bone(name, head, tail, parent=None, connect=False, roll_up=Vector((0, 0, 1))):
    b = eb.new(name)
    b.head, b.tail = V(head), V(tail)
    b.align_roll(roll_up)
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    return b


bone("root", (0, 0, 0), (0, -0.25, 0))
bone("spine_01", SP[0], SP[2], "root")
bone("spine_02", SP[2], SP[4], "spine_01", True)
bone("spine_03", SP[4], SP[6], "spine_02", True)
bone("neck", NK[0], NK[2], "spine_03")
bone("head", NK[2], eye_mid + (eye_mid - NK[2]).normalized() * 0.06, "neck", True)
for i in range(4):
    bone("tail_%02d" % (i + 1), TL[i], TL[i + 1], "spine_01" if i == 0 else "tail_%02d" % i, i > 0)
for s, side in ((1, "l"), (-1, "r")):
    sh, el, wr, kn = G.ARMS[s]
    bone("upperarm_" + side, sh, el, "spine_03", roll_up=Vector((0, 0, 1)))
    bone("lowerarm_" + side, el, wr, "upperarm_" + side, True)
    bone("hand_" + side, wr, kn + (kn - wr).normalized() * 0.04, "lowerarm_" + side, True)
    hp, kne, an, ball = G.LEGS[s]
    bone("thigh_" + side, hp, kne, "spine_01")
    bone("calf_" + side, kne, an, "thigh_" + side, True)
    bone("foot_" + side, an, ball + (ball - an).normalized() * 0.04, "calf_" + side, True)
with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[rig]):
    bpy.ops.object.mode_set(mode='OBJECT')
st["bones"] = len(arm_data.bones)

# --- weights ------------------------------------------------------------------------------------------------
for ob in scene.objects:
    ob.select_set(ob in (skin, rig))
bpy.context.view_layer.objects.active = rig
with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[skin, rig], selected_editable_objects=[skin, rig]):
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
st["skin_groups"] = len(skin.vertex_groups)
kd = kdtree.KDTree(len(skin.data.vertices))
for v in skin.data.vertices:
    kd.insert(v.co, v.index)
kd.balance()
names = [g.name for g in skin.vertex_groups]
for n, ob in parts.items():
    if ob is skin:
        continue
    ob.vertex_groups.clear()
    groups = {}
    for v in ob.data.vertices:
        if n.endswith("_Eyes") or n.endswith("_Teeth"):
            w = {"head": 1.0}
        else:
            _, idx, _ = kd.find(v.co)
            w = {names[g.group]: g.weight for g in skin.data.vertices[idx].groups if g.weight > 0.01}
        for gname, weight in w.items():
            if gname not in groups:
                groups[gname] = ob.vertex_groups.new(name=gname)
            groups[gname].add([v.index], weight, 'REPLACE')
    ob.parent = rig
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig
st["unweighted_skin_verts"] = sum(1 for v in skin.data.vertices if not any(g.weight > 0.001 for g in v.groups))

# --- the crawl ----------------------------------------------------------------------------------------------
STRIDE = GAIT["stride"]   # m a foot travels back while it's on the rock; the body covers STRIDE / DUTY a cycle
DUTY = GAIT["duty"]
LIFT = GAIT["lift"]
PHASE = dict(zip(("thigh_l", "upperarm_l", "thigh_r", "upperarm_r"), GAIT["phase"]))
LIMB = {"upperarm_l": ("lowerarm_l", G.ARMS[1]), "upperarm_r": ("lowerarm_r", G.ARMS[-1]),
        "thigh_l": ("calf_l", G.LEGS[1]), "thigh_r": ("calf_r", G.LEGS[-1])}
targets = {}
for upper, (lower, pts) in LIMB.items():
    s = 1 if upper.endswith("_l") else -1
    tgt = bpy.data.objects.new("IK_" + lower, None)
    pole = bpy.data.objects.new("POLE_" + lower, None)
    scene.collection.objects.link(tgt)
    scene.collection.objects.link(pole)
    pole.location = V(pts[1]) + Vector((s * 0.35, 0, 0.25))
    c = rig.pose.bones[lower].constraints.new('IK')
    c.target, c.pole_target, c.chain_count = tgt, pole, 2
    c.pole_angle = math.radians(-90 if s > 0 else 90)     # mirrored chains: the right side's pole turns the other way
    targets[upper] = (tgt, V(pts[2]))
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions.new("Glim_Crawl")
for f in range(CYCLE + 1):
    t = f / CYCLE
    for upper, (tgt, rest) in targets.items():
        u = (t - PHASE[upper]) % 1.0
        if u < DUTY or STRIDE <= 0.0:                           # on the rock: slides back under the body
            y = rest.y - STRIDE / 2 + STRIDE * (u / DUTY)
            z = rest.z
        else:                                                   # swung forward, clear of the rock
            w = (u - DUTY) / (1 - DUTY)
            y = rest.y + STRIDE / 2 - STRIDE * w
            z = rest.z + LIFT * math.sin(math.pi * w)
        tgt.location = Vector((rest.x, y, z))
        tgt.keyframe_insert("location", frame=f)
    wave = math.sin(2 * math.pi * t)
    for i, (b, amp, lag) in enumerate((("spine_01", 5, 0.0), ("spine_02", -4, 0.0), ("spine_03", -3, 0.0),
                                       ("tail_01", 9, 0.12), ("tail_02", 8, 0.2), ("tail_03", 7, 0.28), ("tail_04", 6, 0.36))):
        pb = rig.pose.bones[b]
        pb.rotation_mode = 'XYZ'
        # side to side about the bone's own axis across the back
        breath = math.radians(1.5) * math.sin(2 * math.pi * t) if o["gait"] == "idle" and b.startswith("spine") else 0.0
        pb.rotation_euler = (breath, 0.0, math.radians(amp * GAIT["sway"]) * math.sin(2 * math.pi * (t - lag)))
        pb.keyframe_insert("rotation_euler", frame=f)
    for b in ("neck", "head"):                                  # head held steady, turned to face the way it goes
        pb = rig.pose.bones[b]
        pb.rotation_mode = 'XYZ'
        look = math.radians(10) * math.sin(2 * math.pi * t) if o["gait"] == "idle" else -math.radians(3) * wave
        pb.rotation_euler = (math.radians(GAIT["head"]) / 2, 0.0, math.radians(15) + look / 2)   # 30 deg in all: the sculpt looks aside
        pb.keyframe_insert("rotation_euler", frame=f)
    pr = rig.pose.bones["root"]
    pr.location = (0.0, 0.0, GAIT["dip"] * math.sin(4 * math.pi * t))   # a dip at each footfall
    pr.keyframe_insert("location", frame=f)

# bake the IK to plain bone keys and drop the helpers
for ob in scene.objects:
    ob.select_set(ob is rig)
bpy.context.view_layer.objects.active = rig
with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[rig]):
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=0, frame_end=CYCLE, only_selected=False, visual_keying=True, clear_constraints=True,
                     use_current_action=True, bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')
for ob in list(scene.objects):
    if ob.type == 'EMPTY':
        bpy.data.objects.remove(ob, do_unlink=True)
act = rig.animation_data.action
act.name = "Glim_" + o["gait"].capitalize()
act.use_cyclic = True
st["action"] = act.name

if o["preview"]:
    # four frames from behind and above, solid shading, for a look at the gait on both sides
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x, scene.render.resolution_y = 640, 360
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    scene.collection.objects.link(cam)
    cam.location = (0.9, 2.6, 2.2)
    cam.rotation_euler = (Vector((0, 0.1, 0.15)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 35
    scene.camera = cam
    base, ext = os.path.splitext(o["preview"])
    for k, f in enumerate((0, 4, 8, 11)):
        scene.frame_set(f)
        scene.render.filepath = "%s_%d%s" % (base, k, ext)
        bpy.ops.render.render(write_still=True)
    scene.frame_set(0)
    bpy.data.objects.remove(cam, do_unlink=True)

kinds = {'MESH', 'ARMATURE'} if o["gait"] == "crawl" else {'ARMATURE'}
for ob in scene.objects:
    ob.select_set(ob.type in kinds)
bpy.ops.export_scene.fbx(filepath=os.path.abspath(o["fbx-out"]), use_selection=True, object_types=kinds,
                         apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                         use_tspace=False, colors_type='SRGB', add_leaf_bones=False, primary_bone_axis='Y',
                         secondary_bone_axis='X', bake_anim=True, bake_anim_use_all_actions=False,
                         bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0, armature_nodetype='NULL')
st["total_s"] = round(time.time() - T0, 1)
st["fbx"] = os.path.abspath(o["fbx-out"])
print("@@JSON@@" + json.dumps(st))
