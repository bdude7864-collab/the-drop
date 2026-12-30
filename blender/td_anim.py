# ==========================================================================
#  THE DROP  -  animation library for the Rigify cast (Blender 5.3)
#  Clips are procedural and keyed on the Rigify CONTROLS, scaled to each
#  character's own measurements (leg length, shoulder and hip position), so
#  every clip works on every body and on the final models later.
#  Core:  Idle, Walk, Run, Crouch, Climb (ladder)
#  Rope:  ClipIn, Rappel, Swing, Ascend
#  Loops are in place (root motion stays at 0) and loop seamlessly; actions are
#  named <Character>_<Clip> and kept with a fake user.
#  Also: environment motion for the hanging Halloran Court (creak + settle,
#  falling debris) and a short cutscene with the cast at the rim.
# ==========================================================================
import bpy, math, os, random
from mathutils import Vector, Matrix, Euler

FPS = 30
TAU = 2.0 * math.pi
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
KEYED = ("root", "torso", "chest", "hips", "head", "hand_ik.L", "hand_ik.R", "foot_ik.L", "foot_ik.R")
LOOP = {"Idle": 90, "Walk": 32, "Run": 20, "Crouch": 60, "Climb": 40, "Rappel": 36, "Swing": 60, "Ascend": 40}
ONESHOT = {"ClipIn": 60}
VOID_FLOOR = -44.8          # top of REF_HC_VoidFloor (-45 m) + a chunk's half height


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Rig:
    """Keys Rigify controls with armature-space values (converted to each bone's local frame)."""

    def __init__(self, ob):
        self.ob, self.pb, self.b = ob, ob.pose.bones, ob.data.bones
        b = self.b
        self.hip = b["DEF-thigh.L"].head_local.copy()
        self.ankle = b["foot_ik.L"].head_local.copy()
        self.leg = (self.hip - self.ankle).length
        self.k = self.leg / 0.86                       # 1.0 for a 1.80 m adult
        self.sh = {s: b["DEF-upper_arm." + s].head_local.copy() for s in "LR"}
        self.hand0 = {s: b["hand_ik." + s].head_local.copy() for s in "LR"}
        self.foot0 = {s: b["foot_ik." + s].head_local.copy() for s in "LR"}
        # hands hang clear of the thighs: thigh radius + hand thickness + a little air
        self.hand_x = {s: (abs(self.hip.x) + 0.15 * self.k) * (1 if s == "L" else -1) for s in "LR"}
        for n in KEYED:
            self.pb[n].rotation_mode = 'QUATERNION'   # only the controls we key; Rigify's own Euler
                                                      # orders stay on everything else

    def M(self, n):
        return self.b[n].matrix_local.to_3x3()

    def loc(self, n, f, delta):
        """Armature-space offset from rest -> the location channel. Rigify IK controls keep their
        location in the PARENT's frame (use_local_location off), others in their own frame."""
        bone, p = self.b[n], self.pb[n]
        if bone.use_local_location:
            M = bone.matrix_local.to_3x3()
        elif bone.parent is not None:
            M = bone.parent.matrix_local.to_3x3()
        else:
            M = Matrix.Identity(3)
        p.location = M.inverted() @ Vector(delta)
        p.keyframe_insert("location", frame=f)

    def rot(self, n, f, deg=(0, 0, 0), R=None):
        M = self.M(n)
        R = R if R is not None else Euler([math.radians(a) for a in deg], 'XYZ').to_matrix()
        p = self.pb[n]
        p.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
        p.keyframe_insert("rotation_quaternion", frame=f)

    def hand(self, s, f, pos, point=(0, 0, -1)):
        """Wrist at an armature-space position, hand pointing along `point`."""
        self.loc("hand_ik." + s, f, Vector(pos) - self.hand0[s])
        hb = self.b["DEF-hand." + s]
        d0 = (hb.tail_local - hb.head_local).normalized()
        self.rot("hand_ik." + s, f, R=d0.rotation_difference(Vector(point).normalized()).to_matrix())

    def foot(self, s, f, delta=(0, 0, 0), pitch=0.0, yaw=0.0):
        self.loc("foot_ik." + s, f, delta)
        self.rot("foot_ik." + s, f, (pitch, 0, yaw))

    def body(self, f, torso=(0, 0, 0), torso_rot=(0, 0, 0), chest=(0, 0, 0), hips=(0, 0, 0), head=(0, 0, 0)):
        self.loc("torso", f, torso)
        self.rot("torso", f, torso_rot)
        self.rot("chest", f, chest)
        self.rot("hips", f, hips)
        self.rot("head", f, head)

    def side_x(self, s, amount):
        return amount if s == "L" else -amount


def new_action(r, clip):
    name = "%s_%s" % (r.ob.name[4:], clip)
    old = bpy.data.actions.get(name)
    if old is not None:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    r.ob.animation_data_create()
    r.ob.animation_data.action = act
    for p in r.pb:                                         # start every clip from the rest pose
        p.location = (0, 0, 0)
        p.rotation_quaternion = (1, 0, 0, 0)
        p.rotation_euler = (0, 0, 0)
    for s in "LR":                                         # the clip carries its own IK/FK state
        for bn in ("upper_arm_parent." + s, "thigh_parent." + s):
            r.pb[bn]["IK_FK"], r.pb[bn]["IK_Stretch"] = 0.0, 0.0
            r.pb[bn].keyframe_insert('["IK_FK"]', frame=1)
            r.pb[bn].keyframe_insert('["IK_Stretch"]', frame=1)
    return act


def fcurves(act):
    try:
        return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out


def finish(act, n, loop):
    act.frame_range = (1, n + 1) if loop else (1, n)
    act.use_frame_range = True
    act.use_cyclic = loop
    if loop:
        for fc in fcurves(act):
            fc.modifiers.new('CYCLES')
    return act


def sample(n, step=2):
    return [1 + i for i in range(0, n + 1, step)]


# ------------------------------------------------------------------ core clips
def clip_idle(r):
    n, k = LOOP["Idle"], r.k
    act = new_action(r, "Idle")
    for f in sample(n, 5):
        t = (f - 1) / n
        br = math.sin(TAU * t)
        r.body(f, torso=(0.012 * k * math.sin(TAU * t), 0, -0.012 * k + 0.003 * k * br),
               torso_rot=(0, 0, 1.0 * math.sin(TAU * t)), chest=(-1.2 * br, 0, -0.8 * math.sin(TAU * t)),
               head=(1.5 * math.sin(TAU * t + 1.0), 0, 2.0 * math.sin(TAU * t + 0.5)))
        for s in "LR":
            x = r.hand_x[s]
            r.hand(s, f, (x, r.sh[s].y + 0.03 * k, r.hip.z - 0.06 * k + 0.004 * k * br), (r.side_x(s, 0.12), -0.15, -1))
            r.foot(s, f, (r.side_x(s, 0.02 * k), 0, 0), yaw=r.side_x(s, 6))
    return finish(act, n, True)


def gait(r, clip, n, stride, stance, lift, bob, lean, arm_swing, hand_z, elbow_y):
    k = r.k
    act = new_action(r, clip)
    for f in sample(n, 1 if n <= 24 else 2):
        t = (f - 1) / n
        for s, ph in (("L", 0.0), ("R", 0.5)):
            p = (t + ph) % 1.0
            if p < stance:                                          # foot on the ground, sliding back
                q = p / stance
                y = -stride / 2 + stride * q
                z = 0.0
                pitch = -14 * (1 - smooth(q / 0.18)) + 18 * smooth((q - 0.7) / 0.3)
            else:                                                   # swing through
                q = (p - stance) / (1 - stance)
                y = stride / 2 - stride * smooth(q)
                z = lift * math.sin(math.pi * q)
                pitch = 25 * (1 - smooth(q / 0.6)) - 14 * smooth((q - 0.6) / 0.4)
            r.foot(s, f, (0, y, z), pitch=pitch)
            sw = math.cos(TAU * t) * (1 if s == "L" else -1)       # arm opposite to its leg
            r.hand(s, f, (r.hand_x[s], r.sh[s].y + elbow_y * k + arm_swing * sw,
                          hand_z + 0.03 * k * abs(sw)), (r.side_x(s, 0.08), -0.35 - 0.3 * sw, -1))
        r.body(f, torso=(0.022 * k * math.sin(TAU * t), 0, -0.03 * k - bob * math.cos(2 * TAU * t)),
               torso_rot=(lean, 0, 0), hips=(0, 0, 5 * math.sin(TAU * t)), chest=(lean * 0.6, 0, -5 * math.sin(TAU * t)),
               head=(-lean * 0.8, 0, 2 * math.sin(TAU * t)))
    return finish(act, n, True)


def clip_walk(r):
    k = r.k
    return gait(r, "Walk", LOOP["Walk"], 0.78 * k, 0.62, 0.11 * k, 0.022 * k, 3.0, 0.20 * k, r.hip.z - 0.05 * k, 0.02)


def clip_run(r):
    k = r.k
    return gait(r, "Run", LOOP["Run"], 1.35 * k, 0.40, 0.30 * k, 0.045 * k, 10.0, 0.26 * k,
                r.sh["L"].z - 0.33 * k, -0.06)


def clip_crouch(r):
    n, k = LOOP["Crouch"], r.k
    act = new_action(r, "Crouch")
    for f in sample(n, 5):
        t = (f - 1) / n
        br = math.sin(TAU * t)
        r.body(f, torso=(0.008 * k * br, 0.04 * k, -0.34 * k + 0.004 * k * br), torso_rot=(14, 0, 0),
               chest=(12 - 1.5 * br, 0, 0), head=(-18, 0, 4 * math.sin(TAU * t)))
        for s in "LR":
            r.foot(s, f, (r.side_x(s, 0.07 * k), 0.02 * k if s == "L" else -0.12 * k, 0), yaw=r.side_x(s, 10))
            r.hand(s, f, (r.side_x(s, 0.16 * k), -0.30 * k, r.hip.z - 0.30 * k), (r.side_x(s, 0.2), -1, -0.3))
    return finish(act, n, True)


def clip_climb(r):
    """Ladder in front of the body (rungs every 30 cm); contralateral hand/foot, in place."""
    n, k = LOOP["Climb"], r.k
    act = new_action(r, "Climb")
    rise = 0.60 * k
    for f in sample(n, 2):
        t = (f - 1) / n
        for s, ph in (("L", 0.0), ("R", 0.5)):
            for limb in ("hand", "foot"):
                p = (t + ph + (0.5 if limb == "foot" else 0.0)) % 1.0
                if p < 0.6:
                    q = p / 0.6
                    dz = rise * (0.5 - q)                    # gripping: slides down as the body climbs
                    out = 0.0
                else:
                    q = (p - 0.6) / 0.4
                    dz = -rise * 0.5 + rise * smooth(q)
                    out = 0.06 * k * math.sin(math.pi * q)     # clear the rung
                if limb == "hand":
                    r.hand(s, f, (r.side_x(s, 0.20 * k), -0.36 * k + out, r.sh[s].z + 0.10 * k + dz), (0, -0.4, 1))
                else:
                    r.foot(s, f, (r.side_x(s, 0.05 * k), -0.20 * k + out, 0.35 * k + dz), pitch=-8)
        r.body(f, torso=(0.015 * k * math.sin(TAU * t), -0.06 * k, 0.012 * k * math.sin(2 * TAU * t)),
               torso_rot=(4, 0, 0), chest=(4, 0, 4 * math.sin(TAU * t)), head=(-8, 0, 0))
    return finish(act, n, True)


# ------------------------------------------------------------------ rope clips
def clip_clipin(r):
    n, k = ONESHOT["ClipIn"], r.k
    act = new_action(r, "ClipIn")
    side = (r.hand_x["L"], r.hip.z - 0.06 * k)
    harness = r.hip.z + 0.02 * k
    keys = {  # frame: (L hand, R hand, torso z, head pitch)
        1:  ((side[0], 0.03 * k, side[1]), (r.hand_x["R"], 0.03 * k, side[1]), -0.012 * k, 0),
        14: ((side[0], 0.03 * k, side[1]), (r.hand_x["R"], 0.03 * k, side[1]), -0.012 * k, 22),
        24: ((0.07 * k, -0.21 * k, harness), (-0.07 * k, -0.21 * k, harness), -0.04 * k, 30),
        34: ((0.07 * k, -0.21 * k, harness), (-0.02 * k, -0.38 * k, r.sh["R"].z - 0.10 * k), -0.04 * k, 10),
        44: ((0.04 * k, -0.21 * k, harness), (-0.02 * k, -0.20 * k, harness + 0.03 * k), -0.05 * k, 28),
        50: ((0.04 * k, -0.21 * k, harness), (-0.02 * k, -0.20 * k, harness - 0.04 * k), -0.06 * k, 24),
        60: ((side[0], 0.03 * k, side[1]), (-0.02 * k, -0.22 * k, r.sh["R"].z + 0.12 * k), -0.012 * k, -12),
    }
    for f, (hl, hr, tz, hp) in keys.items():
        r.hand("L", f, hl, (0.1, -0.6, -1)); r.hand("R", f, hr, (0, -0.6, -0.6))
        r.body(f, torso=(0, 0, tz), torso_rot=(4 if tz < -0.02 * k else 0, 0, 0), chest=(6 if tz < -0.02 * k else 0, 0, 0),
               head=(hp, 0, 0))
        for s in "LR":
            r.foot(s, f, (r.side_x(s, 0.02 * k), 0, 0), yaw=r.side_x(s, 6))
    return finish(act, n, False)


def clip_rappel(r):
    """Sitting in the harness, legs out to a wall in front (-Y), walking down it. In place."""
    n, k = LOOP["Rappel"], r.k
    act = new_action(r, "Rappel")
    wall = -0.92 * r.leg
    for f in sample(n, 2):
        t = (f - 1) / n
        for s, ph in (("L", 0.0), ("R", 0.5)):
            p = (t + ph) % 1.0
            if p < 0.65:
                dz = -0.14 * k + 0.28 * k * (p / 0.65)          # planted: slides up the wall as we descend
                dy = 0.0
            else:
                q = (p - 0.65) / 0.35
                dz = 0.14 * k - 0.28 * k * smooth(q)
                dy = 0.07 * k * math.sin(math.pi * q)          # foot comes off the wall
            r.foot(s, f, (r.side_x(s, 0.09 * k), wall + dy, r.hip.z - 0.06 * k + dz), pitch=-70)
        feed = 0.03 * k * math.sin(TAU * t)
        r.hand("R", f, (-0.20 * k, 0.12 * k, r.hip.z - 0.06 * k + feed), (0, 0.4, -1))       # brake hand
        r.hand("L", f, (0.04 * k, -0.20 * k, r.sh["L"].z + 0.16 * k - feed), (0, -0.2, 1))   # guide hand
        r.body(f, torso=(0.01 * k * math.sin(TAU * t), 0.05 * k, -0.02 * k * math.cos(2 * TAU * t)),
               torso_rot=(-14, 0, 0), chest=(4, 0, 3 * math.sin(TAU * t)), head=(18, 0, 0))
    return finish(act, n, True)


def clip_swing(r, rope=3.0, amp=24.0):
    """Hanging on a rope from an anchor above, pendulum swing (root rotates about the anchor)."""
    n, k = LOOP["Swing"], r.k
    act = new_action(r, "Swing")
    hz = r.hip.z
    R = rope + hz
    for f in sample(n, 2):
        t = (f - 1) / n
        th = math.radians(amp) * math.sin(TAU * t)
        r.loc("root", f, (0, R * math.sin(th), R * (1 - math.cos(th))))
        r.rot("root", f, (math.degrees(th), 0, 0))
        lag = math.sin(TAU * t - 0.6)
        for s in "LR":
            r.hand(s, f, (r.side_x(s, 0.03 * k), -0.02 * k, r.sh[s].z + 0.38 * k), (0, 0, 1))
            r.foot(s, f, (r.side_x(s, 0.03 * k), -0.22 * k + 0.06 * k * lag, 0.30 * k + 0.04 * k * lag), pitch=20)
        r.body(f, torso=(0, 0, 0.02 * k), torso_rot=(-6 * lag, 0, 0), chest=(-8, 0, 0), head=(-14 - 4 * lag, 0, 0))
    return finish(act, n, True)


def clip_ascend(r):
    """Rope walking up with ascenders: sit (knees up, slide the upper ascender) - stand. In place."""
    n, k = LOOP["Ascend"], r.k
    act = new_action(r, "Ascend")
    for f in sample(n, 2):
        t = (f - 1) / n
        st = 0.5 - 0.5 * math.cos(TAU * t)                     # 0 = sitting, 1 = standing
        r.body(f, torso=(0, 0.03 * k, -0.26 * k * (1 - st)), torso_rot=(6 * (1 - st), 0, 0), chest=(4, 0, 0),
               head=(-22 + 8 * st, 0, 0))
        for s in "LR":
            r.foot(s, f, (r.side_x(s, 0.05 * k), -0.10 * k, 0.32 * k * (1 - st)), pitch=-10)
        r.hand("R", f, (-0.03 * k, -0.14 * k, r.sh["R"].z + 0.12 * k + 0.30 * k * (1 - st)), (0, -0.2, 1))
        r.hand("L", f, (0.03 * k, -0.15 * k, r.sh["L"].z - 0.18 * k + 0.05 * k * st), (0, -0.3, 1))
    return finish(act, n, True)


CLIPS = {"Idle": clip_idle, "Walk": clip_walk, "Run": clip_run, "Crouch": clip_crouch, "Climb": clip_climb,
         "ClipIn": clip_clipin, "Rappel": clip_rappel, "Swing": clip_swing, "Ascend": clip_ascend}


def build_library(rig_names=None):
    """Every clip for every RIG_* armature. Returns {rig: [action names]}."""
    out = {}
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith("RIG_")
            and (rig_names is None or o.name in rig_names)]
    for ob in rigs:
        r = Rig(ob)
        out[ob.name] = [fn(r).name for fn in CLIPS.values()]
        ob.animation_data.action = None
        for p in ob.pose.bones:
            p.location = (0, 0, 0)
            p.rotation_quaternion = (1, 0, 0, 0)
    return out


def play(rig, clip):
    act = bpy.data.actions["%s_%s" % (rig.name[4:], clip)]
    rig.animation_data_create()
    rig.animation_data.action = act
    return act


# ------------------------------------------------------------------ props for the rope clips
def rope(name, a, b, coll, radius=0.0055, mat=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    m = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=d.length, matrix=m)
    bm.to_mesh(me); bm.free()
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ environment: Halloran Court
def animate_environment(start=1, end=300, settle_at=130, seed=5):
    """The hanging block creaks and settles once; chunks break off the torn edge and fall into the void."""
    piv = bpy.data.objects.get("PIV_HC_Hinge")
    if piv is None:
        return None
    piv.animation_data_clear()
    if "td_rest_tilt_x" not in piv:               # remember the rest tilt once, so re-runs never drift
        piv["td_rest_tilt_x"] = piv.rotation_euler.x
    base = piv["td_rest_tilt_x"]
    for f in range(start, end + 1, 3):
        creak = math.radians(0.12) * math.sin(TAU * f / 75.0) + math.radians(0.05) * math.sin(TAU * f / 23.0)
        drop = 0.0
        if f >= settle_at:                                      # one sudden settle with a damped wobble
            dt = (f - settle_at) / FPS
            drop = -math.radians(0.7) * (1 - math.exp(-dt * 9) * math.cos(dt * 22))
        piv.rotation_euler.x = base + creak + drop
        piv.keyframe_insert("rotation_euler", index=0, frame=f)
    # debris from the broken north edge, staggered around the settle
    rng = random.Random(seed)
    coll = bpy.data.collections.get("FX_HC_Debris") or bpy.data.collections.new("FX_HC_Debris")
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    masters = [c for c in bpy.data.collections if c.name.startswith("KIT_SM_HC_Rubble")]
    edge = (piv.matrix_world @ Vector((0, 1.9, 0))).y       # just past the hinge, over the void
    for i in range(14):
        e = bpy.data.objects.new("FX_Debris_%02d" % i, None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = rng.choice(masters)
        coll.objects.link(e)
        x0 = piv.location.x + (rng.uniform(-0.4, 2.0) if i % 2 else rng.uniform(16.6, 19.0))   # torn side walls
        z0 = rng.uniform(1.0, 16.0)
        y0 = edge + rng.uniform(-0.3, 0.6) + z0 * 0.42         # on the torn edge, which leans with the block
        t0 = settle_at + rng.uniform(-6, 40) if i > 3 else rng.uniform(20, 110)
        vy, vz = rng.uniform(0.3, 1.4), rng.uniform(-0.2, 1.0)
        spin = Vector((rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(-3, 3)))
        s = rng.uniform(0.35, 0.9)
        e.scale = (s, s, s)
        f0 = max(start, int(t0))
        for f, hidden in ((start, True), (f0, False)):        # a chunk exists only once it breaks off
            if f == start and f0 == start:
                continue
            e.hide_render = e.hide_viewport = hidden
            e.keyframe_insert("hide_render", frame=f)
            e.keyframe_insert("hide_viewport", frame=f)
        for f in range(f0, end + 1, 2):
            tt = (f - t0) / FPS if f > t0 else 0.0
            z = z0 + vz * tt - 4.905 * tt * tt
            e.location = (x0, y0 + vy * tt, max(VOID_FLOOR, z))
            e.rotation_euler = (spin.x * tt, spin.y * tt, spin.z * tt)
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
            if z < VOID_FLOOR:                                   # landed on the void floor
                break
    return coll


def clear_nla(rig):
    ad = rig.animation_data_create()
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    return ad


def sequence(rig, shots, end, blend=10):
    """Clips one after another on NLA tracks; each later clip sits on its own track above and
    cross-fades over `blend` frames from the held end pose of the one below (no pops, no freeze)."""
    ad = clear_nla(rig)
    ad.action = None
    name = rig.name[4:]
    for i, (clip, start) in enumerate(shots):
        act = bpy.data.actions["%s_%s" % (name, clip)]
        tr = ad.nla_tracks.new()
        tr.name = "%02d_%s" % (i, clip)
        st = tr.strips.new(clip, int(start), act)
        length = act.frame_range[1] - act.frame_range[0]
        stop = shots[i + 1][1] + blend if i + 1 < len(shots) else end
        if act.use_cyclic:
            st.repeat = max(1.0, (stop - start) / length)
        st.extrapolation = 'HOLD_FORWARD' if i + 1 < len(shots) else 'HOLD'
        st.blend_in = blend if i > 0 else 0
    return ad


def cutscene(end=300):
    """Cast on the street in front of the leaning block. Eli clips in, the others hold; the block
    settles at frame 130 and debris falls. Camera: slow push in from behind the group."""
    sc = bpy.context.scene
    ox = 70.0
    spots = {"Eli": ((ox + 8.0, -11.0), "ClipIn"), "Priya": ((ox + 10.2, -12.2), "Idle"),
             "Moss": ((ox + 5.6, -13.6), "Idle"), "Ruiz": ((ox + 12.4, -13.2), "Idle"),
             "Theo": ((ox + 3.8, -12.4), "Crouch")}
    for name, ((x, y), clip) in spots.items():
        rig = bpy.data.objects.get("RIG_" + name)
        if rig is None:
            continue
        rig.location = (x, y, -0.15)
        rig.rotation_euler = (0, 0, math.pi)                     # face the building (+Y)
        if clip == "ClipIn":
            sequence(rig, [("ClipIn", 1), ("Idle", 58)], end, blend=20)   # clip in, then settle into idle
        else:
            clear_nla(rig)
            play(rig, clip)
            rig.animation_data.action_extrapolation = 'HOLD'
    for name in ("Lena", "Carrick"):                              # not in this shot; out of frame at the lineup
        px = bpy.data.objects.get("SK_%s_Proxy" % name)
        if px is not None:
            px.hide_render = False
            px.hide_set(False)
    cam_d = bpy.data.cameras.get("CAM_Cut_RimPush") or bpy.data.cameras.new("CAM_Cut_RimPush")
    cam_d.lens = 22.0
    cam = bpy.data.objects.get("CAM_Cut_RimPush") or bpy.data.objects.new("CAM_Cut_RimPush", cam_d)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.animation_data_clear()
    for f, loc, tgt in ((1, (ox + 2.0, -25.0, 1.6), (ox + 9.0, 0.0, 5.0)),
                        (end, (ox + 4.5, -21.5, 1.7), (ox + 9.5, 0.0, 5.8))):
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    sc.camera = cam
    sc.frame_start, sc.frame_end = 1, end
    sc.render.fps = FPS
    return cam


def playblast(path, start, end, res=(960, 540), camera=None, step=1):
    """Fast Workbench preview to MP4 (solid colours, shadows, cavity)."""
    sc = bpy.context.scene
    keep = (sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
            sc.frame_start, sc.frame_end, sc.frame_step, sc.render.filepath, sc.camera)
    sh = sc.display.shading
    keep_sh = (sh.light, sh.color_type, sh.show_shadows, sh.show_cavity, sc.display.shadow_focus)
    keep_im = (sc.render.image_settings.media_type, sc.render.image_settings.file_format)
    try:
        sc.render.engine = 'BLENDER_WORKBENCH'
        sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
        sh.show_shadows, sh.show_cavity = True, True
        sc.display.shadow_focus = 0.2
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
        sc.frame_start, sc.frame_end, sc.frame_step = start, end, step
        if camera is not None:
            sc.camera = camera
        im = sc.render.image_settings
        im.media_type = 'VIDEO'
        im.file_format = 'FFMPEG'
        ff = sc.render.ffmpeg
        ff.format, ff.codec, ff.constant_rate_factor, ff.ffmpeg_preset = 'MPEG4', 'H264', 'MEDIUM', 'GOOD'
        ff.audio_codec = 'NONE'
        sc.render.filepath = path
        bpy.ops.render.render(animation=True)
    finally:
        (sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
         sc.frame_start, sc.frame_end, sc.frame_step, sc.render.filepath, sc.camera) = keep
        sh.light, sh.color_type, sh.show_shadows, sh.show_cavity, sc.display.shadow_focus = keep_sh
        sc.render.image_settings.media_type = keep_im[0]
        sc.render.image_settings.file_format = keep_im[1]
    return path


# ------------------------------------------------------------------ export for Unreal
def export_clips(rig_names=None, out_dir=None):
    """Bake every clip from the Rigify controls onto the deform skeleton: A_<Char>_<Clip>.fbx
    (armature only, deform bones, no leaf bones; import onto the SK_<Char> skeleton in Unreal)."""
    sc = bpy.context.scene
    out_dir = out_dir or os.path.join(BASE_DIR, "export", "Cast", "Anim")
    os.makedirs(out_dir, exist_ok=True)
    keep = (sc.frame_start, sc.frame_end, sc.frame_current)
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith("RIG_")
            and (rig_names is None or o.name in rig_names)]
    done = []
    for o in sc.objects:
        try:
            o.select_set(False)
        except RuntimeError:
            pass
    for rig in rigs:
        name = rig.name[4:]
        ad = rig.animation_data
        prev = (ad.action if ad else None, rig.location.copy(), rig.rotation_euler.copy())
        rig.location, rig.rotation_euler = (0, 0, 0), (0, 0, 0)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        nla_mute = [(t, t.mute) for t in rig.animation_data.nla_tracks]
        for t, _ in nla_mute:                                     # export the clip alone, not the cutscene NLA
            t.mute = True
        for clip in CLIPS:
            act = bpy.data.actions.get("%s_%s" % (name, clip))
            if act is None:
                continue
            play(rig, clip)
            sc.frame_start, sc.frame_end = int(act.frame_range[0]), int(act.frame_range[1])
            path = os.path.join(out_dir, "A_%s_%s.fbx" % (name, clip))
            bpy.ops.export_scene.fbx(
                filepath=path, use_selection=True, object_types={'ARMATURE'}, use_armature_deform_only=True,
                add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', axis_forward='-Z',
                axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_anim=True,
                bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_use_all_bones=True,
                bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
            done.append(path)
        rig.select_set(False)
        for t, m in nla_mute:
            t.mute = m
        rig.animation_data.action, rig.location, rig.rotation_euler = prev
    sc.frame_start, sc.frame_end = keep[0], keep[1]
    sc.frame_set(keep[2])
    return done
