# ==========================================================================
#  THE DROP  -  depth wear system (Blender 5.3)
#  Rule: the deeper something sits in the sinkhole, the more worn it is.
#
#  One shared node group (NG_TD_DepthWear) sits in front of every Principled
#  BSDF of the project materials. It reads depth from WORLD Z, so an asset is
#  weathered correctly just by being placed at its real depth - no per-asset
#  texture work, nothing to keep in sync. Tune it in one place (the two Value
#  nodes inside the group, or SURFACE_Z / FULL_WEAR_DEPTH below).
#
#  What depth does (in physical order of appearance):
#    0 m     city aging only (the base materials)
#    ~45 m   grime blotches, seep streaks, sediment on upward faces
#    ~110 m  surfaces wet from groundwater: darker, glossier streaks
#    ~150 m  black-green biofilm in seep lines
#    ~300 m+ mineral crust (calcite flowstone) running down walls
#  Per-object controls (custom properties on the object or its collection
#  instancer, read with an INSTANCER attribute):
#    td_depth_offset  metres added to the depth (look-dev sheets, rebased levels)
#    td_wear_bias     +/- wear for story reasons (e.g. a freshly collapsed block)
#  Unreal: MF_TD_DepthWear with AbsoluteWorldPosition.Z, SurfaceZ and
#  FullWearDepth in MPC_TD_World, bias via Custom Primitive Data [0].
#
#  Run order: td_kit_halloran_court.py -> td_hc_hanging.py ->
#             td_worn_materials.py -> td_depth_wear.py   (idempotent)
# ==========================================================================
import bpy, math, os

GROUP = "NG_TD_DepthWear"
SURFACE_Z = 0.0            # street level in Blender metres
FULL_WEAR_DEPTH = 650.0    # sinkhole floor: wear reaches 1.0 here
PREFIXES = ("M_HC_", "M_REF_")
EXCLUDE = {"M_REF_Scale"}  # human-scale reference dummy stays clean
BASE_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
CAL_ROOT = "LOOKDEV_TD_WearCalibration"
CAL_DEPTHS = ((0, "0 m  street"), (45, "-45 m  layer 1"), (150, "-150 m  layer 2"),
              (350, "-350 m  layer 4"), (650, "-650 m  floor"))


class T:
    """Minimal node builder for a node tree (sockets or plain values everywhere)."""

    def __init__(self, nt, x0=-1800, y0=600):
        self.nt, self.i, self.x0, self.y0 = nt, 0, x0, y0

    def node(self, t, **props):
        n = self.nt.nodes.new(t)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (self.x0 + (self.i // 12) * 200, self.y0 - (self.i % 12) * 160)
        self.i += 1
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, (int, float)):
            sock.default_value = v
        else:
            n = len(sock.default_value)
            sock.default_value = (tuple(v) + (1.0,) * n)[:n]

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def mr(self, v, a, b, c=0.0, d=1.0):
        n = self.node("ShaderNodeMapRange", data_type='FLOAT', clamp=True)
        for k, val in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.put(n.inputs[k], val)
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=3.0, rough=0.55, aniso=None):
        if aniso is not None:
            vm = self.node("ShaderNodeVectorMath", operation='MULTIPLY')
            self.put(vm.inputs[0], vec); self.put(vm.inputs[1], aniso)
            vec = vm.outputs["Vector"]
        n = self.node("ShaderNodeTexNoise", noise_dimensions='3D')
        for k, val in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            self.put(n.inputs[k], val)
        return n.outputs["Fac"]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.node("ShaderNodeMix", data_type='RGBA', blend_type=blend, clamp_factor=True)
        self.put(n.inputs[0], fac); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]

    def lerp(self, a, b, t):
        """a + (b - a) * t for floats (b may be a constant)."""
        return self.m('MULTIPLY_ADD', self.m('SUBTRACT', b, a), t, a)


# ------------------------------------------------------------------ the shared node group
def build_group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP, 'ShaderNodeTree')
    ng.nodes.clear()
    ng.interface.clear()
    for name, kind in (("Albedo", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Normal", "NodeSocketVector")):
        ng.interface.new_socket(name, in_out='INPUT', socket_type=kind)
    for name, kind in (("Albedo", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"),
                       ("Normal", "NodeSocketVector"), ("Wear", "NodeSocketFloat")):
        ng.interface.new_socket(name, in_out='OUTPUT', socket_type=kind)
    t = T(ng)
    gi = t.node("NodeGroupInput"); gi.location = (-2200, 0)
    go = t.node("NodeGroupOutput"); go.location = (1400, 0)
    geo = t.node("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    sep = t.node("ShaderNodeSeparateXYZ"); t.put(sep.inputs[0], P)
    nsep = t.node("ShaderNodeSeparateXYZ"); t.put(nsep.inputs[0], gi.outputs["Normal"])

    # --- wear from depth: sqrt curve so the change starts early and keeps building
    vs = t.node("ShaderNodeValue", label="SurfaceZ"); vs.outputs[0].default_value = SURFACE_Z
    vf = t.node("ShaderNodeValue", label="FullWearDepth"); vf.outputs[0].default_value = FULL_WEAR_DEPTH
    off = t.node("ShaderNodeAttribute", attribute_type='INSTANCER', attribute_name="td_depth_offset").outputs["Fac"]
    bias = t.node("ShaderNodeAttribute", attribute_type='INSTANCER', attribute_name="td_wear_bias").outputs["Fac"]
    depth = t.m('ADD', t.m('SUBTRACT', vs.outputs[0], sep.outputs["Z"]), off)
    w = t.m('DIVIDE', t.m('MAXIMUM', depth, 0.0), vf.outputs[0], clamp=True)
    wear = t.m('ADD', t.m('POWER', w, 0.5), bias, clamp=True)

    # --- masks, all in world space so modular pieces never repeat
    blot = t.mr(t.noise(P, 0.35, 4.0), 0.38, 0.72)
    seep = t.mr(t.noise(P, 1.0, 3.0, 0.5, aniso=(5.0, 5.0, 0.22)), 0.47, 0.70)      # vertical seep lines
    seep2 = t.mr(t.noise(P, 1.0, 4.0, 0.55, aniso=(9.0, 9.0, 0.35)), 0.52, 0.74)    # finer runs for crust
    patch = t.mr(t.noise(P, 1.3, 5.0, 0.6), 0.42, 0.66)
    up = t.mr(nsep.outputs["Z"], 0.45, 0.9)                                         # faces where sediment settles
    vert = t.mr(t.m('ABSOLUTE', nsep.outputs["Z"]), 0.7, 0.35)                     # walls

    def ramp_in(a, b):
        return t.mr(wear, a, b)

    grime = t.m('MULTIPLY', ramp_in(0.0, 0.7), t.m('MULTIPLY_ADD', blot, 0.75, 0.25))
    wet = t.m('MULTIPLY', ramp_in(0.25, 0.8), t.m('MAXIMUM', seep, t.m('MULTIPLY', blot, 0.6)), clamp=True)
    film = t.m('MULTIPLY', t.m('MULTIPLY', ramp_in(0.35, 0.9), t.m('MAXIMUM', seep, t.m('MULTIPLY', patch, 0.5))),
               t.mr(t.noise(P, 4.0, 6.0, 0.6), 0.35, 0.58), clamp=True)
    crust = t.m('MULTIPLY', t.m('MULTIPLY', ramp_in(0.55, 1.0), seep2), t.m('MULTIPLY', vert, t.mr(t.noise(P, 0.9, 3.0), 0.45, 0.7)), clamp=True)
    silt = t.m('MULTIPLY', t.m('MULTIPLY', ramp_in(0.15, 0.75), up), t.mr(t.noise(P, 2.5, 5.0), 0.30, 0.60), clamp=True)

    # --- albedo: grime -> wet darkening -> biofilm -> silt -> mineral crust
    alb = t.mix(grime, gi.outputs["Albedo"], (0.38, 0.35, 0.31), 'MULTIPLY')
    alb = t.mix(t.m('MULTIPLY', wet, 0.85), alb, (0.45, 0.44, 0.42), 'MULTIPLY')
    alb = t.mix(t.m('MULTIPLY', film, 0.92), alb, (0.030, 0.040, 0.026))
    alb = t.mix(t.m('MULTIPLY', silt, 0.85), alb, (0.105, 0.085, 0.060))
    alb = t.mix(t.m('MULTIPLY', crust, 0.9), alb, (0.47, 0.455, 0.41))

    # --- roughness: wet and slimy goes glossy, silt and crust go matte
    rough = t.lerp(gi.outputs["Roughness"], 0.16, t.m('MULTIPLY', t.m('MAXIMUM', wet, film), 0.85))
    rough = t.lerp(rough, 0.92, silt)
    rough = t.lerp(rough, 0.78, crust)

    bump = t.node("ShaderNodeBump")
    t.put(bump.inputs["Height"], t.m('ADD', t.m('MULTIPLY', crust, 1.0), t.m('MULTIPLY', silt, 0.5)))
    t.put(bump.inputs["Strength"], 0.7)
    t.put(bump.inputs["Distance"], 0.004)
    t.put(bump.inputs["Normal"], gi.outputs["Normal"])

    for name, sock in (("Albedo", alb), ("Roughness", rough), ("Normal", bump.outputs["Normal"]), ("Wear", wear)):
        ng.links.new(sock, go.inputs[name])
    return ng


# ------------------------------------------------------------------ injection into materials
def inject(mat, ng):
    """Route a material's Principled BSDF inputs through the depth-wear group.
    Idempotent; clear glass is skipped, its dirt film gets heavier with wear."""
    nt = mat.node_tree
    if nt is None or any(n.type == 'GROUP' and n.node_tree == ng for n in nt.nodes):
        return 0
    count, wear_out = 0, None
    for b in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        tw = b.inputs.get("Transmission Weight")
        if tw is not None and not tw.is_linked and tw.default_value > 0.5:
            continue
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree, g.label = ng, "DepthWear"
        g.location = (b.location.x - 260, b.location.y)
        for bs, gs in (("Base Color", "Albedo"), ("Roughness", "Roughness"), ("Normal", "Normal")):
            s = b.inputs[bs]
            if s.is_linked:
                nt.links.new(s.links[0].from_socket, g.inputs[gs])
            elif gs == "Normal":
                geo = nt.nodes.new("ShaderNodeNewGeometry")
                geo.location = (g.location.x - 220, g.location.y - 300)
                nt.links.new(geo.outputs["Normal"], g.inputs[gs])
            else:
                g.inputs[gs].default_value = s.default_value
            nt.links.new(g.outputs[gs], s)
        wear_out = g.outputs["Wear"]
        count += 1
    if wear_out is not None:                       # glass: dirt film thickens with depth
        for mx in [n for n in nt.nodes if n.type == 'MIX_SHADER' and n.inputs[0].is_linked]:
            src = mx.inputs[0].links[0].from_socket
            t = T(nt, mx.location.x - 600, mx.location.y - 300)
            fac = t.m('MINIMUM', t.m('MULTIPLY', src, t.m('MULTIPLY_ADD', wear_out, 1.6, 1.0)), 0.85)
            nt.links.new(fac, mx.inputs[0])
    return count


def apply(bias_hanging=0.1):
    ng = build_group()
    report = {}
    for mat in bpy.data.materials:
        if mat.name.startswith(PREFIXES) and mat.name not in EXCLUDE:
            report[mat.name] = inject(mat, ng)
    # the collapsed block is fresh damage: a touch more grime than its depth alone gives
    asm = bpy.data.collections.get("ASM_HC_Hanging")
    if asm is not None:
        for ob in asm.objects:
            ob["td_wear_bias"] = bias_hanging
    print("[td_depth_wear]", report)
    return report


# ------------------------------------------------------------------ look-dev: calibration sheet
def build_calibration(x0=-150.0):
    """The same wall section at five depths, side by side (td_depth_offset fakes the depth)."""
    old = bpy.data.collections.get(CAL_ROOT)
    if old is not None:
        for ob in list(old.all_objects):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            try:
                if data is not None and data.users == 0:
                    for pool in (bpy.data.curves, bpy.data.cameras):
                        if data.name in pool and pool[data.name] == data:
                            pool.remove(data)
            except ReferenceError:          # already freed together with its object
                pass
        bpy.data.collections.remove(old)
    root = bpy.data.collections.new(CAL_ROOT)
    bpy.context.scene.collection.children.link(root)
    lab = bpy.data.materials.get("M_LD_Label") or bpy.data.materials.new("M_LD_Label")
    lab.diffuse_color = (0.9, 0.9, 0.88, 1.0)
    bsdf = next(n for n in lab.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = (0.85, 0.85, 0.82, 1.0)

    def inst(piece, loc, rotz, off):
        e = bpy.data.objects.new("LD_%s_%d" % (piece[6:], off), None)
        e.instance_type = 'COLLECTION'
        e.instance_collection = bpy.data.collections["KIT_" + piece]
        e.location = loc
        e.rotation_euler = (0.0, 0.0, math.radians(rotz))
        e["td_depth_offset"] = float(off)
        root.objects.link(e)

    for c, (off, text) in enumerate(CAL_DEPTHS):
        x = x0 + c * 8.0
        inst("SM_HC_Wall_Window", (x, 0, 0), 0, off); inst("SM_HC_Window_DH", (x, 0, 0), 0, off)
        inst("SM_HC_Wall_Solid", (x + 3, 0, 0), 0, off)
        inst("SM_HC_Wall_BalconyDoor", (x, 0, 3), 0, off); inst("SM_HC_Door_Sliding", (x, 0, 3), 0, off)
        inst("SM_HC_Balcony", (x, 0, 3), 0, off)
        inst("SM_HC_Wall_Window", (x + 3, 0, 3), 0, off); inst("SM_HC_Window_DH", (x + 3, 0, 3), 0, off)
        inst("SM_HC_Floor", (x + 3, 0, -0.25), 180, off); inst("SM_HC_Floor", (x + 6, 0, -0.25), 180, off)
        cu = bpy.data.curves.new("LD_Label_%d" % off, 'FONT')
        cu.body, cu.size, cu.align_x = text, 0.75, 'CENTER'
        cu.materials.append(lab)
        tx = bpy.data.objects.new("LD_Label_%d" % off, cu)
        tx.location = (x + 3.0, -0.4, 6.35)
        tx.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        root.objects.link(tx)
    cd = bpy.data.cameras.new("CAM_LD_WearCalibration")
    cd.lens = 26.0
    cam = bpy.data.objects.new("CAM_LD_WearCalibration", cd)
    from mathutils import Vector
    cx = x0 + 19.0
    cam.location = (cx - 2.0, -30.0, 5.0)
    cam.rotation_euler = (Vector((cx, 0.0, 3.2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    root.objects.link(cam)
    return cam


def render_calibration(version="v001", samples=128):
    sc = bpy.context.scene
    hide = [n for n in ("ASM_HalloranCourt", "KIT_HC_Sheet", "REF_HC", "ASM_HC_Hanging", "REF_HC_Rim")
            if n in bpy.data.collections]
    suns = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    keep = (sc.camera, sc.cycles.samples, sc.render.filepath,
            {n: bpy.data.collections[n].hide_render for n in hide}, {o.name: o.hide_render for o in suns})
    try:
        for n in hide:
            bpy.data.collections[n].hide_render = True
        for o in suns:
            o.hide_render = (o.name != "LGT_Sun")
        sc.camera = bpy.data.objects["CAM_LD_WearCalibration"]
        sc.cycles.samples = samples
        sc.render.resolution_y = int(rx / 2.6)          # wide strip: five columns, little sky
        path = os.path.join(BASE_DIR, "renders", "TD_DepthWear_Calibration_%s.png" % version)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    finally:
        sc.camera, sc.cycles.samples, sc.render.filepath = keep[0], keep[1], keep[2]
        sc.render.resolution_y = ry
        for n, v in keep[3].items():
            bpy.data.collections[n].hide_render = v
        for o in suns:
            o.hide_render = keep[4][o.name]
    return path


if __name__ == "__main__":
    apply()
