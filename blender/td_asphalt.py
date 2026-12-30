# ==========================================================================
#  THE DROP  -  street asphalt for the bake (Blender 5.3)
#
#  The kit's street material (M_REF_Asphalt) is a flat reference colour. This builds M_HC_Asphalt, an old city
#  street surface, for td_bake_tiles.py to bake into T_HC_Asphalt_* (Unreal puts it on M_REF_Asphalt, so the street,
#  the rim and the asphalt debris slabs all get it):
#    - dense asphalt concrete: rounded ~1 cm stones of mixed greys set in black binder, slightly proud of it
#    - decades of traffic and sun: the binder greyed (albedo ~0.11 overall, like an old street), broad lighter
#      and darker patches, fine grit
#    - a network of thin cracks (only part of it open), some older cracks sealed with wide strips of glossy tar
#    - oil stains, darker and less rough
#  Works in the patch's own UVs (metres), so it bakes the same whichever way the patch faces. Nothing is assigned to
#  any object and the .blend is not saved: run make() before baking.
#
#  Run: exec(open(r"<THE_DROP>\blender\td_asphalt.py").read()); make()
#       exec(open(r"<THE_DROP>\blender\td_bake_tiles.py").read()); bake_material("M_HC_Asphalt")
# ==========================================================================
import bpy

NAME = "M_HC_Asphalt"


def make():
    mat = bpy.data.materials.get(NAME) or bpy.data.materials.new(NAME)
    mat.use_fake_user = False
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    def node(kind, x, y, **props):
        n = N.new(kind)
        n.location = (x, y)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def math(op, a, b, x, y, clamp=False):
        n = node("ShaderNodeMath", x, y, operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def smooth(v, lo, hi, x, y, out_lo=0.0, out_hi=1.0):
        n = node("ShaderNodeMapRange", x, y, interpolation_type="SMOOTHSTEP")
        L.new(v, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = out_lo, out_hi
        return n.outputs["Result"]

    def noise(vec, scale, detail, x, y, rough=0.55):
        n = node("ShaderNodeTexNoise", x, y)
        L.new(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n

    def voronoi(vec, scale, feature, x, y):
        n = node("ShaderNodeTexVoronoi", x, y, feature=feature)
        L.new(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        return n

    def ins(n, name, typ):
        # the Mix node keeps a socket per data type under the same name: pick by name and type
        return next(s for s in n.inputs if s.name == name and s.type == typ)

    def outs(n, typ):
        return next(s for s in n.outputs if s.name == "Result" and s.type == typ)

    def mix(a, b, fac, x, y, blend="MIX"):
        n = node("ShaderNodeMix", x, y, data_type="RGBA", blend_type=blend)
        if isinstance(fac, (int, float)):
            ins(n, "Factor", "VALUE").default_value = fac
        else:
            L.new(fac, ins(n, "Factor", "VALUE"))
        for name, v in (("A", a), ("B", b)):
            sock = ins(n, name, "RGBA")
            if isinstance(v, tuple):
                sock.default_value = (*v, 1.0)
            else:
                L.new(v, sock)
        return outs(n, "RGBA")

    def fmix(a, b, fac, x, y):
        n = node("ShaderNodeMix", x, y, data_type="FLOAT")
        L.new(fac, ins(n, "Factor", "VALUE"))
        for name, v in (("A", a), ("B", b)):
            sock = ins(n, name, "VALUE")
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return outs(n, "VALUE")

    uv = node("ShaderNodeTexCoord", -2200, 0).outputs["UV"]

    # stones and binder
    stones = voronoi(uv, 85.0, "F1", -1900, 400)
    tone = node("ShaderNodeRGBToBW", -1700, 400)
    L.new(stones.outputs["Color"], tone.inputs["Color"])
    ramp = node("ShaderNodeValToRGB", -1500, 400)
    L.new(tone.outputs["Val"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.07, 0.07, 0.067, 1)
    els[1].position, els[1].color = 1.0, (0.34, 0.335, 0.32, 1)
    for pos, v in ((0.6, 0.13), (0.86, 0.22)):
        e = els.new(pos)
        e.color = (v, v, v * 0.97, 1)
    # each cell holds one rounded stone of its own size; the black binder fills the rest (about 45 %)
    size = math("MULTIPLY", tone.outputs["Val"], 0.14, -1700, 150)
    radius = math("ADD", size, 0.24, -1550, 150)
    stone = math("LESS_THAN", stones.outputs["Distance"], radius, -1400, 150)
    soft = smooth(stones.outputs["Distance"], 0.2, 0.4, -1550, 0, 1.0, 0.0)
    stone_mask = math("MULTIPLY", stone, soft, -1250, 100)
    binder = math("SUBTRACT", 1.0, stone_mask, -1100, 100, clamp=True)   # 1 between the stones
    # decades of sun oxidise the binder from black to dark grey (albedo ~0.08); fresh tar stays black
    col = mix(ramp.outputs["Color"], (0.082, 0.08, 0.077), binder, -1300, 300)

    # traffic and sun: broad patches and fine grit
    broad = noise(uv, 0.35, 3.0, -1900, -100)
    broad_k = smooth(broad.outputs["Fac"], 0.3, 0.7, -1700, -100, 0.82, 1.18)
    grit = noise(uv, 350.0, 2.0, -1900, -300)
    grit_k = smooth(grit.outputs["Fac"], 0.2, 0.8, -1700, -300, 0.9, 1.1)
    k = math("MULTIPLY", broad_k, grit_k, -1500, -200)
    kc = node("ShaderNodeCombineColor", -1300, 0)
    for i in range(3):
        L.new(k, kc.inputs[i])
    col = mix(col, kc.outputs[0], 1.0, -1100, 200, blend="MULTIPLY")

    # cracks: a wavy cell network, only part of it open
    warp = noise(uv, 1.5, 4.0, -1900, -550)
    off = node("ShaderNodeVectorMath", -1700, -550, operation="SCALE")
    centred = node("ShaderNodeVectorMath", -1800, -650, operation="SUBTRACT")
    L.new(warp.outputs["Color"], centred.inputs[0])
    centred.inputs[1].default_value = (0.5, 0.5, 0.5)
    L.new(centred.outputs[0], off.inputs[0])
    off.inputs["Scale"].default_value = 0.18
    uvw = node("ShaderNodeVectorMath", -1550, -550, operation="ADD")
    L.new(uv, uvw.inputs[0])
    L.new(off.outputs[0], uvw.inputs[1])
    cells = voronoi(uvw.outputs[0], 0.55, "DISTANCE_TO_EDGE", -1350, -550)
    crack_line = smooth(cells.outputs["Distance"], 0.0, 0.0028, -1150, -550, 1.0, 0.0)
    open_ = noise(uv, 0.8, 2.0, -1350, -750)
    crack_on = smooth(open_.outputs["Fac"], 0.47, 0.53, -1150, -750)
    crack = math("MULTIPLY", crack_line, crack_on, -950, -600)

    # older cracks sealed with tar: wider glossy strips on a coarser network
    seal_cells = voronoi(uvw.outputs[0], 0.3, "DISTANCE_TO_EDGE", -1350, -950)
    seal_line = smooth(seal_cells.outputs["Distance"], 0.004, 0.0085, -1150, -950, 1.0, 0.0)
    seal_n = noise(uv, 0.5, 1.0, -1350, -1150)
    seal_on = smooth(seal_n.outputs["Fac"], 0.5, 0.56, -1150, -1150)
    tar = math("MULTIPLY", seal_line, seal_on, -950, -1000)

    # oil stains
    oil_n = noise(uv, 0.9, 2.0, -1350, -1350, rough=0.5)
    oil = smooth(oil_n.outputs["Fac"], 0.63, 0.7, -1150, -1350, 0.0, 0.6)

    col = mix(col, (0.018, 0.018, 0.018), crack, -800, 150)
    col = mix(col, (0.022, 0.021, 0.02), tar, -650, 150)
    col = mix(col, (0.45, 0.43, 0.42), oil, -500, 150, blend="MULTIPLY")

    rough = fmix(0.8, 0.93, binder, -800, -200)
    rough = fmix(rough, 0.97, crack, -650, -200)
    rough = fmix(rough, 0.32, tar, -500, -200)
    rough = fmix(rough, 0.45, oil, -350, -200)

    bsdf = node("ShaderNodeBsdfPrincipled", -100, 100)
    L.new(col, bsdf.inputs["Base Color"])
    L.new(rough, bsdf.inputs["Roughness"])

    # heights: stones stand 1.5 mm proud of the binder, open cracks go 4 mm down
    stone_h = math("SUBTRACT", 1.0, binder, -650, -450)
    bump_stones = node("ShaderNodeBump", -400, -450)
    L.new(stone_h, bump_stones.inputs["Height"])
    bump_stones.inputs["Strength"].default_value = 1.0
    bump_stones.inputs["Distance"].default_value = 0.0015
    crack_h = math("SUBTRACT", 1.0, crack, -650, -650)
    bump_cracks = node("ShaderNodeBump", -250, -650)
    L.new(crack_h, bump_cracks.inputs["Height"])
    bump_cracks.inputs["Strength"].default_value = 1.0
    bump_cracks.inputs["Distance"].default_value = 0.004
    L.new(bump_stones.outputs["Normal"], bump_cracks.inputs["Normal"])
    L.new(bump_cracks.outputs["Normal"], bsdf.inputs["Normal"])

    out = node("ShaderNodeOutputMaterial", 200, 100)
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
