# ==========================================================================
#  THE DROP  -  cast stand-ins with Rigify rigs (Blender 5.3)
#  Stand-in ("proxy") bodies at real proportions so animation can start before
#  the final character models exist. The proxy is generated FROM the rig's
#  deform bones (one segment per DEF bone, 100% weighted), so it always fits
#  the skeleton; final meshes later skin to the same DEF bones and every
#  animation carries over unchanged.
#
#  Per character: META_<Name> (Rigify human metarig, face removed - faces come
#  with the final heads), RIG_<Name> (generated Rigify control rig),
#  SK_<Name>_Proxy (skinned stand-in), clothing colours to tell them apart,
#  helmets on the people who go down on rope.
#  Export: FBX per character, deform bones only (Unreal skeletal settings).
# ==========================================================================
import bpy, bmesh, math, os, addon_utils
from mathutils import Vector, Matrix

ROOT = "TD_Cast"
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
EXPORT_DIR = os.path.join(BASE_DIR, "export", "Cast")
EXPORT = True

# name, height m, shoulder width x, hip width x, limb thickness x, top, pants, helmet (None = no helmet)
CAST = [
    ("Eli",     1.80, 1.04, 0.98, 1.00, (0.07, 0.08, 0.09), (0.10, 0.11, 0.14), (0.85, 0.30, 0.04)),  # 24, rope-access tech
    ("Theo",    1.76, 1.06, 1.04, 1.12, (0.22, 0.24, 0.15), (0.22, 0.24, 0.15), (0.70, 0.07, 0.05)),  # older caver, his mentor
    ("Moss",    1.72, 1.00, 1.00, 1.00, (0.26, 0.06, 0.08), (0.10, 0.14, 0.24), None),                # radio, stays topside
    ("Priya",   1.63, 0.92, 1.04, 0.90, (0.04, 0.24, 0.27), (0.33, 0.29, 0.21), (0.85, 0.85, 0.82)),  # Dr. Shah, hydrogeologist
    ("Lena",    1.68, 0.93, 1.04, 0.92, (0.09, 0.17, 0.11), (0.09, 0.17, 0.11), (0.85, 0.62, 0.05)),  # Dr. Ward, went down first
    ("Carrick", 1.86, 1.06, 1.06, 1.15, (0.09, 0.09, 0.11), (0.09, 0.09, 0.11), None),                # Carrick Development
    ("Ruiz",    1.78, 1.05, 1.00, 1.05, (0.05, 0.07, 0.15), (0.05, 0.07, 0.15), None),                # suspended for helping
]
SKULL_CENTER, SKULL_RY = 0.45, 0.112   # skull centre along the head bone, skull half-height (m at 1.80 m)
SKIN = (0.42, 0.40, 0.37)          # neutral mannequin grey: final skin comes with the final models
BOOTS = (0.035, 0.03, 0.028)

# radius at bone head / tail for a 1.80 m body, by DEF-bone name prefix (first match wins)
RADII = [
    ("DEF-spine.006", None), ("DEF-spine.005", (0.050, 0.048)), ("DEF-spine.004", (0.056, 0.052)),
    ("DEF-spine.003", (0.150, 0.130)), ("DEF-spine.002", (0.140, 0.150)), ("DEF-spine.001", (0.135, 0.140)),
    ("DEF-spine", (0.150, 0.138)), ("DEF-pelvis", (0.070, 0.050)), ("DEF-shoulder", (0.050, 0.055)),
    ("DEF-upper_arm.L.001", (0.048, 0.042)), ("DEF-upper_arm.R.001", (0.048, 0.042)),
    ("DEF-upper_arm", (0.054, 0.048)), ("DEF-forearm.L.001", (0.037, 0.030)), ("DEF-forearm.R.001", (0.037, 0.030)),
    ("DEF-forearm", (0.043, 0.037)), ("DEF-hand", (0.030, 0.034)), ("DEF-palm", (0.012, 0.012)),
    ("DEF-thumb", (0.012, 0.010)), ("DEF-f_", (0.010, 0.008)),
    ("DEF-thigh.L.001", (0.072, 0.058)), ("DEF-thigh.R.001", (0.072, 0.058)), ("DEF-thigh", (0.088, 0.072)),
    ("DEF-shin.L.001", (0.050, 0.042)), ("DEF-shin.R.001", (0.050, 0.042)), ("DEF-shin", (0.060, 0.050)),
    ("DEF-foot", (0.045, 0.040)), ("DEF-toe", (0.040, 0.030)),
]
REGION = {"skin": ("DEF-spine.004", "DEF-spine.005", "DEF-spine.006", "DEF-hand", "DEF-palm", "DEF-thumb", "DEF-f_"),
          "boots": ("DEF-foot", "DEF-toe", "DEF-shin.L.001", "DEF-shin.R.001"),
          "pants": ("DEF-spine", "DEF-pelvis", "DEF-thigh", "DEF-shin")}


def log(*a):
    print("[td_cast]", *a)


def radius_for(name):
    for pre, r in RADII:                      # list is ordered most-specific first
        if name.startswith(pre):
            return pre, r
    return None, None


def region_for(name):
    if name.startswith(("DEF-spine.004", "DEF-spine.005", "DEF-spine.006", "DEF-hand", "DEF-palm", "DEF-thumb", "DEF-f_")):
        return "skin"
    if name.startswith(("DEF-foot", "DEF-toe")) or (name.startswith("DEF-shin") and name.endswith(".001")):
        return "boots"
    if name.startswith(("DEF-spine.002", "DEF-spine.003", "DEF-shoulder", "DEF-upper_arm", "DEF-forearm")):
        return "top"
    return "pants"


def material(name, color, rough=0.75):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is not None:
        b.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        b.inputs["Roughness"].default_value = rough
    return m


# ------------------------------------------------------------------ rig
def ensure_rigify():
    if not addon_utils.check("rigify")[1]:
        addon_utils.enable("rigify", default_set=True)


def descendants(eb):
    out = []
    for c in eb.children:
        out.append(c)
        out.extend(descendants(c))
    return out


def build_rig(name, height, sw, hw, coll):
    vl = bpy.context.view_layer
    before = set(bpy.data.objects)
    cur = bpy.context.scene.cursor                # metarigs are added at the 3D cursor: pin it to the origin
    keep_cursor = (cur.location.copy(), cur.rotation_euler.copy())
    cur.location, cur.rotation_euler = (0, 0, 0), (0, 0, 0)
    bpy.ops.object.armature_human_metarig_add()
    cur.location, cur.rotation_euler = keep_cursor
    meta = next(o for o in bpy.data.objects if o not in before)
    meta.name = meta.data.name = "META_" + name
    for c in list(meta.users_collection):
        c.objects.unlink(meta)
    coll.objects.link(meta)
    vl.objects.active = meta
    meta.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = meta.data.edit_bones
    face = eb.get("face")
    if face is not None:                      # final heads bring their own face rig
        for b in [face] + descendants(face):
            eb.remove(b)
    for b in [b for b in eb if b.name.startswith("breast")]:
        eb.remove(b)
    # Snapshot first: connected bones share a joint, so scaling in place would scale a joint twice
    # whenever a child is visited before its parent.
    snap = {b.name: (b.head.copy(), b.tail.copy()) for b in eb}
    h0, t0 = snap["spine.006"]                # scale so the top of the proxy skull lands at `height`
    s = (height - SKULL_RY * height / 1.80) / (h0.z + SKULL_CENTER * (t0 - h0).length)
    arm_pre = ("shoulder", "upper_arm", "forearm", "hand", "palm", "f_", "thumb")
    leg_pre = ("pelvis", "thigh", "shin", "foot", "toe", "heel")
    for b in eb:
        fx = sw if b.name.startswith(arm_pre) else (hw if b.name.startswith(leg_pre) else 1.0)
        h, t = snap[b.name]
        b.head = Vector((h.x * s * fx, h.y * s, h.z * s))
        b.tail = Vector((t.x * s * fx, t.y * s, t.z * s))
    bpy.ops.object.mode_set(mode='OBJECT')
    before = set(bpy.data.objects)
    try:
        meta.data.rigify_rig_basename = "RIG_" + name
    except AttributeError:
        pass
    bpy.ops.pose.rigify_generate()
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.type == 'ARMATURE')
    rig.name = "RIG_" + name
    for c in list(rig.users_collection):
        c.objects.unlink(rig)
    coll.objects.link(rig)
    meta.hide_set(True)
    meta.hide_render = True
    return meta, rig


# ------------------------------------------------------------------ proxy body
def segment(bm, groups, deform, mat_index, head, tail, r0, r1, mat_local, ell=(1.0, 1.0), segs=10):
    """Chamfered tapered cylinder along a bone (built in bone space, then moved to armature space)."""
    L = (tail - head).length
    rings = [(-0.05 * L, r0 * 0.55), (0.06 * L, r0), (0.94 * L, r1), (1.05 * L, r1 * 0.55)]
    vs = []
    for y, r in rings:
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            p = mat_local @ Vector((math.cos(a) * r * ell[0], y, math.sin(a) * r * ell[1]))
            v = bm.verts.new(p)
            v[deform][groups] = 1.0
            ring.append(v)
        vs.append(ring)
    for i in range(len(vs) - 1):
        for k in range(segs):
            f = bm.faces.new((vs[i][k], vs[i][(k + 1) % segs], vs[i + 1][(k + 1) % segs], vs[i + 1][k]))
            f.material_index = mat_index
    for ring, rev in ((vs[0], True), (vs[-1], False)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring)
        f.material_index = mat_index


def ellipsoid(bm, groups, deform, mat_index, center_local, radii, mat_local, segs=14, rings=9):
    m = mat_local @ Matrix.Translation(center_local) @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)
    for v in res["verts"]:
        v[deform][groups] = 1.0
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat_index


def build_proxy(name, rig, height, thick, mats, helmet, coll):
    k = height / 1.80
    me = bpy.data.meshes.new("SK_%s_Proxy" % name)
    ob = bpy.data.objects.new("SK_%s_Proxy" % name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    idx = {"skin": 0, "top": 1, "pants": 2, "boots": 3, "helmet": 4}
    bm = bmesh.new()
    deform = bm.verts.layers.deform.verify()
    for bone in rig.data.bones:
        n = bone.name
        if not n.startswith("DEF-") or not bone.use_deform:
            continue
        pre, r = radius_for(n)
        if pre is None:
            continue
        gi = ob.vertex_groups.new(name=n).index
        mat = bone.matrix_local
        if n == "DEF-spine.006":                       # head: skull + jaw + nose, helmet on top
            L = bone.length
            ellipsoid(bm, gi, deform, idx["skin"], Vector((0, SKULL_CENTER * L, 0.004 * k)),
                      (0.077 * k, SKULL_RY * k, 0.094 * k), mat)
            ellipsoid(bm, gi, deform, idx["skin"], Vector((0, 0.12 * L, 0.035 * k)),
                      (0.052 * k, 0.05 * k, 0.06 * k), mat, segs=10, rings=6)
            ellipsoid(bm, gi, deform, idx["skin"], Vector((0, 0.42 * L, 0.094 * k)),
                      (0.014 * k, 0.026 * k, 0.018 * k), mat, segs=8, rings=5)
            if helmet is not None:
                ellipsoid(bm, gi, deform, idx["helmet"], Vector((0, 0.60 * L, -0.004 * k)),
                          (0.092 * k, 0.090 * k, 0.106 * k), mat, segs=16, rings=8)
            continue
        rr = (r[0] * k * thick, r[1] * k * thick)
        ell = (1.0, 1.0)
        if n.startswith("DEF-spine"):
            ell = (1.22, 0.82)                        # torso is wider than deep
        elif n.startswith(("DEF-foot", "DEF-toe")):
            ell = (1.0, 0.62)
        elif n.startswith("DEF-hand"):
            ell = (1.35, 0.55)
        segment(bm, gi, deform, idx[region_for(n)], bone.head_local, bone.tail_local, rr[0], rr[1], mat, ell)
    for v in bm.verts:                                 # flat soles standing on the ground, not sunk into it
        if v.co.z < 0.0:
            v.co.z = 0.0
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob.parent = rig
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig
    return ob


def rig_defaults(rig):
    """Rigify's own defaults for hand posing (arms FK, legs IK). Every clip in td_anim.py keys
    its own IK/FK switches, so these only matter for posing by hand."""
    pb = rig.pose.bones
    for side in ("L", "R"):
        for bn, val in (("upper_arm_parent." + side, 1.0), ("thigh_parent." + side, 0.0)):
            if bn in pb and "IK_FK" in pb[bn].keys():
                pb[bn]["IK_FK"] = val


def wipe():
    """Remove a previous build completely: objects, their armature/mesh data, and each rig's
    Rigify widget collection, so re-runs never leave clutter or orphan data behind."""
    root = bpy.data.collections.get(ROOT)
    if root is None:
        return
    datas, widget_colls = [], []
    for c in [root] + list(root.children_recursive):
        for ob in list(c.objects):
            if ob.type == 'ARMATURE':
                widget_colls.append("WGTS_" + ob.name)
            datas.append(ob.data)
            bpy.data.objects.remove(ob, do_unlink=True)
    for name in widget_colls:
        wc = bpy.data.collections.get(name)
        if wc is not None:
            for ob in list(wc.objects):
                datas.append(ob.data)
                bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.collections.remove(wc)
    for c in reversed([root] + list(root.children_recursive)):
        bpy.data.collections.remove(c)
    mine = tuple(p % n for n, *_ in CAST for p in ("META_%s", "RIG_%s"))
    for arm in [a for a in bpy.data.armatures if a.name.startswith(mine) and a.users == 0]:
        bpy.data.armatures.remove(arm)            # Rigify leaves the metarig data behind
    for t in [t for t in bpy.data.texts if t.name.startswith(tuple("RIG_%s_ui.py" % n for n, *_ in CAST))]:
        bpy.data.texts.remove(t)                  # and one rig-UI script per generation
    for d in datas:
        try:
            if d is not None and d.users == 0:
                pool = bpy.data.armatures if isinstance(d, bpy.types.Armature) else bpy.data.meshes
                if d.name in pool and pool[d.name] == d:
                    pool.remove(d)
        except ReferenceError:
            pass


def export_fbx(rig, proxy):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for o in bpy.context.scene.objects:
        try:
            o.select_set(False)
        except RuntimeError:                  # objects in excluded collections can't be (de)selected
            pass
    rig.select_set(True); proxy.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = os.path.join(EXPORT_DIR, "SK_%s.fbx" % rig.name[4:])
    keep = (rig.location.copy(), rig.rotation_euler.copy(), rig.data.pose_position)
    rig.location, rig.rotation_euler = (0, 0, 0), (0, 0, 0)   # skeletal meshes leave at the origin
    rig.data.pose_position = 'REST'                            # and in the rest pose, whatever is playing
    bpy.context.view_layer.update()
    try:
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'},
                                 use_armature_deform_only=True, add_leaf_bones=False, primary_bone_axis='Y',
                                 secondary_bone_axis='X', axis_forward='-Z', axis_up='Y', bake_anim=False,
                                 apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='FACE', use_tspace=False)
    finally:
        rig.location, rig.rotation_euler, rig.data.pose_position = keep
    return path


def main(spacing=1.6, origin=(0.0, 0.0, 0.0)):
    ensure_rigify()
    if bpy.context.object is not None and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    wipe()
    root = bpy.data.collections.new(ROOT)
    bpy.context.scene.collection.children.link(root)
    skin, boots = material("M_Cast_Skin", SKIN, 0.6), material("M_Cast_Boots", BOOTS, 0.55)
    report = []
    for i, (name, h, sw, hw, thick, top, pants, helmet) in enumerate(CAST):
        coll = bpy.data.collections.new("CH_" + name)
        root.children.link(coll)
        meta, rig = build_rig(name, h, sw, hw, coll)
        rig_defaults(rig)
        mats = [skin, material("M_Cast_%s_Top" % name, top), material("M_Cast_%s_Pants" % name, pants), boots,
                material("M_Cast_%s_Helmet" % name, helmet or (0.5, 0.5, 0.5), 0.35)]
        proxy = build_proxy(name, rig, h, thick, mats, helmet, coll)
        rig.location = meta.location = (origin[0] + (i - (len(CAST) - 1) / 2) * spacing, origin[1], origin[2])
        files = export_fbx(rig, proxy) if EXPORT else None
        report.append({"name": name, "height": h, "bones": len(rig.data.bones),
                       "def": sum(1 for b in rig.data.bones if b.use_deform),
                       "tris": sum(len(p.vertices) - 2 for p in proxy.data.polygons), "fbx": files})
    log(report)
    return report


if __name__ == "__main__":
    main()
