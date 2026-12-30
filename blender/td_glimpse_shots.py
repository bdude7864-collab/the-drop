# ==========================================================================
#  THE DROP  -  creature glimpses for the loading screen (Blender 5.3, GPU)
#
#  Half-seen shots of a Glim, the way a player would catch one:
#   1 dark   - lamp off: eyes and light organs among the glow-worms, far down the drift
#   2 red    - red lamp: it crosses the drift a few metres away and doesn't see you
#   3 white  - white lamp swung up: it's on the ceiling, face turned down at you
#  Opens the concept scene, poses the creature per shot, renders on the GPU.
#   blender -b TD_Creature_Glim_v002.blend --python td_glimpse_shots.py -- --out DIR [--samples 160] [--res 1920]
# ==========================================================================
import bpy, bmesh, math, os, sys, random, time, json
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
o = {"out": "", "samples": "160", "res": "1920", "shots": "dark,red,white"}
for i in range(len(a) - 1):
    if a[i].startswith("--") and a[i][2:] in o:
        o[a[i][2:]] = a[i + 1]
R = math.radians
scene = bpy.context.scene
root = bpy.data.objects["GLIM_Root"]
coll = bpy.data.collections["SET_Concept"]
random.seed(4)


def emissive(name, color, strength):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def glow_worms():
    """Living light on the drift roof: hundreds of faint blue-green points (the Glims' prey)."""
    bm = bmesh.new()
    for i in range(420):
        y = random.uniform(0.5, 6.8)
        t = random.uniform(0.12, 0.88) * math.pi
        x, z = 1.22 * math.cos(t), 1.3 + 1.28 * math.sin(t)
        r = random.uniform(0.0025, 0.006)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation((x, y, z - 0.02)))
    me = bpy.data.meshes.new("SET_GlowWorms")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("SET_GlowWorms", me)
    coll.objects.link(ob)
    me.materials.append(emissive("M_GlowWorm", (0.30, 0.95, 0.85), 22.0))
    return ob


def camera(name, loc, target, lens, fstop, focus):
    cam = bpy.data.objects.new("CAM_G_" + name, bpy.data.cameras.new("CAM_G_" + name))
    coll.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    return cam


def lamp(name, loc, target, color, power, size=50):
    sp = bpy.data.objects.new("LGT_G_" + name, bpy.data.lights.new("LGT_G_" + name, 'SPOT'))
    coll.objects.link(sp)
    sp.location = loc
    sp.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sp.data.energy, sp.data.color = power, color
    sp.data.spot_size, sp.data.spot_blend, sp.data.shadow_soft_size = R(size), 0.6, 0.02
    return sp


def head_world():
    eyes = bpy.data.objects["SK_Glim_Eyes"]
    bpy.context.view_layer.update()
    return eyes.matrix_world @ (sum((v.co for v in eyes.data.vertices), Vector()) / len(eyes.data.vertices))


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

worms = glow_worms()
for ob in bpy.data.objects:
    if ob.name.startswith("LGT_HeadLamp_"):
        ob.hide_render = True
deep = bpy.data.objects.get("LGT_Deep")

SHOTS = {
    # creature root, camera, lens, f-stop, lamp (colour, power) or None, deep light on, exposure
    "dark": (Matrix.Translation((0.15, 3.0, 0.0)) @ Matrix.Rotation(R(30), 4, 'Z'),
             (0.05, -2.2, 0.62), 40, 2.0, None, False, 2.0),
    "red": (Matrix.Translation((0.0, 1.35, 0.0)) @ Matrix.Rotation(R(-90), 4, 'Z'),
            (-0.35, -1.35, 1.02), 30, 2.4, ((1.0, 0.035, 0.02), 26.0), False, 1.4),
    "white": (Matrix.Translation((0.0, 1.62, 2.232)) @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Rotation(R(30), 4, 'Z'),
              (-0.18, -0.55, 1.18), 26, 2.6, ((1.0, 0.965, 0.92), 60.0), False, 0.3),
}
out = {}
os.makedirs(o["out"], exist_ok=True)
for name in o["shots"].split(","):
    M, cam_loc, lens, fstop, lamp_def, deep_on, exposure = SHOTS[name]
    root.matrix_world = M
    hw = head_world()
    target = hw if name != "dark" else hw + Vector((0, 0, 0.55))
    cam = camera(name, cam_loc, target, lens, fstop, hw)
    for ob in bpy.data.objects:
        if ob.name.startswith("LGT_G_"):
            ob.hide_render = True
    if lamp_def is not None:
        lamp(name, Vector(cam_loc) + Vector((0.12, 0.0, 0.14)), hw, lamp_def[0], lamp_def[1]).hide_render = False
    if deep is not None:
        deep.hide_render = not deep_on
    worms.hide_render = name == "white"
    amb = bpy.data.objects.get("LGT_G_WormGlow")
    if amb is None:                                  # what the glow-worms light: just enough for an outline
        amb = bpy.data.objects.new("LGT_G_WormGlow", bpy.data.lights.new("LGT_G_WormGlow", 'AREA'))
        coll.objects.link(amb)
        amb.location = (0.0, 3.2, 2.45)
        amb.data.shape, amb.data.size, amb.data.size_y = 'RECTANGLE', 1.6, 5.0
        amb.data.color = (0.35, 0.9, 0.85)
    amb.data.energy = 9.0
    amb.hide_render = name != "dark"
    scene.camera = cam
    scene.view_settings.exposure = exposure
    scene.render.filepath = os.path.join(o["out"], "TD_Glimpse_%s.png" % name.capitalize())
    t = time.time()
    bpy.ops.render.render(write_still=True)
    out[name] = round(time.time() - t, 1)
print("@@JSON@@" + json.dumps({"render_s": out}))
