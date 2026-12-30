# ==========================================================================
#  THE DROP - Halloran Court worn look-dev materials (Blender 5.3, bpy only)
#  apply() rebuilds the six M_HC_* materials in the open file as 50-year-old,
#  rain/pollution-weathered versions. Idempotent: node trees are cleared and
#  rebuilt, datablocks are reused by name, master-object properties are
#  overwritten. Everything is procedural (no images).
#  Cycles-only nodes used: Bevel (edge chips). In EEVEE the Bevel node returns
#  the plain normal, so every chip mask falls to 0 and the look stays clean.
# ==========================================================================
import bpy

STREAK_PROP = "td_sill_streaks"      # 1.0 on SM_HC_Wall_Window -> rain streaks under sills
NAMES = ("M_HC_Brick", "M_HC_Concrete", "M_HC_Plaster",
         "M_HC_FramePaint", "M_HC_SteelPaint", "M_HC_Glass")
RH, BW = 3.0 / 45.0, 0.2             # kit brick metrics: 45 courses / 3 m, 15 bricks / 3 m


class G:
    """Tiny node-graph builder: every helper accepts sockets or plain values."""

    def __init__(self, mat, viewport):
        mat.diffuse_color = (viewport[0], viewport[1], viewport[2], 1.0)
        nt = mat.node_tree
        if nt is None:                      # only for files from very old versions
            mat.use_nodes = True
            nt = mat.node_tree
        nt.nodes.clear()
        self.nt, self.N, self.L, self.i = nt, nt.nodes, nt.links, 0

    def node(self, t, **props):
        n = self.N.new(t)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (-3200 + (self.i // 16) * 230, 1400 - (self.i % 16) * 180)
        self.i += 1
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
            return
        dv = sock.default_value
        if isinstance(v, (int, float)):
            try:
                sock.default_value = v
            except (TypeError, ValueError):
                sock.default_value = [float(v)] * len(dv)
        else:
            v = tuple(v)
            n = len(dv)
            sock.default_value = (v + (1.0,) * n)[:n]

    # -- math helpers
    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        self.put(n.inputs[2], c)
        return n.outputs[0]

    def vm(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs["Vector"]

    def mr(self, v, a, b, c=0.0, d=1.0, smooth=False):
        n = self.node("ShaderNodeMapRange", data_type='FLOAT', clamp=True,
                      interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for k, val in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.put(n.inputs[k], val)
        return n.outputs["Result"]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.node("ShaderNodeMix", data_type='RGBA', blend_type=blend)
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def sep(self, v):
        n = self.node("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(self, x, y, z):
        n = self.node("ShaderNodeCombineXYZ")
        for i, val in enumerate((x, y, z)):
            self.put(n.inputs[i], val)
        return n.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.5, dims='3D', out="Fac"):
        n = self.node("ShaderNodeTexNoise", noise_dimensions=dims)
        self.put(n.inputs["Vector"], vec)
        for k, val in (("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            self.put(n.inputs[k], val)
        return n.outputs[out]

    def aniso_noise(self, P, s, detail=2.0, rough=0.5):
        return self.noise(self.vm('MULTIPLY', P, s), 1.0, detail, rough)

    def voronoi(self, vec, scale, feature='F1'):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.put(n.inputs["Vector"], vec)
        self.put(n.inputs["Scale"], scale)
        return n.outputs["Distance"]

    def ramp(self, fac, stops):
        n = self.node("ShaderNodeValToRGB")
        els = n.color_ramp.elements
        els[0].position, els[0].color = stops[0][0], tuple(stops[0][1]) + (1.0,)
        els[1].position, els[1].color = stops[-1][0], tuple(stops[-1][1]) + (1.0,)
        for p, c in stops[1:-1]:
            e = els.new(p)
            e.color = tuple(c) + (1.0,)
        self.put(n.inputs["Fac"], fac)
        return n.outputs["Color"]

    def bump(self, h, strength, dist, normal=None):
        n = self.node("ShaderNodeBump")
        for k, val in (("Height", h), ("Strength", strength), ("Distance", dist), ("Normal", normal)):
            self.put(n.inputs[k], val)
        return n.outputs["Normal"]

    def ao(self, dist, samples=6):
        n = self.node("ShaderNodeAmbientOcclusion", samples=samples, inside=False, only_local=False)
        self.put(n.inputs["Distance"], dist)
        return n.outputs["AO"]

    def edge(self, N, radius, lo=0.997, hi=0.93):
        """Edge mask from the Cycles Bevel node; 0 everywhere in EEVEE."""
        bv = self.node("ShaderNodeBevel", samples=6)
        self.put(bv.inputs["Radius"], radius)
        return self.mr(self.vm('DOT_PRODUCT', bv.outputs["Normal"], N), lo, hi)

    def basics(self):
        tc = self.node("ShaderNodeTexCoord")
        geo = self.node("ShaderNodeNewGeometry")
        return tc, geo.outputs["Position"], geo.outputs["Normal"]

    def finish(self, bsdf_socket):
        out = self.node("ShaderNodeOutputMaterial", target='ALL')
        out.location = (1200, 0)
        self.L.new(bsdf_socket, out.inputs["Surface"])

    def principled(self, col, rough, normal=None, spec=None, **extra):
        b = self.node("ShaderNodeBsdfPrincipled")
        b.location = (900, 0)
        self.put(b.inputs["Base Color"], col)
        self.put(b.inputs["Roughness"], rough)
        self.put(b.inputs["Normal"], normal)
        if spec is not None and "Specular IOR Level" in b.inputs:
            self.put(b.inputs["Specular IOR Level"], spec)
        for k, v in extra.items():
            k = k.replace("_", " ")
            if k in b.inputs:
                self.put(b.inputs[k], v)
        return b


# ------------------------------------------------------------------ brick
def build_brick(m):
    g = G(m, (0.22, 0.08, 0.05))
    tc, P, N = g.basics()
    u, v, _ = g.sep(tc.outputs["UV"])
    px, py, pz = g.sep(P)
    rnd = g.node("ShaderNodeObjectInfo").outputs["Random"]
    at = g.node("ShaderNodeAttribute", attribute_type='OBJECT', attribute_name=STREAK_PROP)
    on = at.outputs["Fac"]

    # bond + mortar, same metrics as the kit (seamless across modules and corners)
    br = g.node("ShaderNodeTexBrick", offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=2)
    g.put(br.inputs["Vector"], tc.outputs["UV"])
    for k, val in (("Color1", (0, 0, 0)), ("Color2", (1, 1, 1)), ("Mortar", (0, 0, 0)), ("Scale", 1.0),
                   ("Mortar Size", 0.011), ("Mortar Smooth", 0.3), ("Bias", 0.0),
                   ("Brick Width", BW), ("Row Height", RH)):
        g.put(br.inputs[k], val)
    mort = br.outputs["Fac"]

    # per-brick random from the brick's WORLD-space centre: never repeats per module and is
    # identical on both halves of a brick that straddles a module joint
    row = g.m('FLOOR', g.m('DIVIDE', v, RH))
    off = g.m('MULTIPLY_ADD', g.m('FLOORED_MODULO', row, 2.0), -0.5 * BW, 0.5 * BW)
    col = g.m('FLOOR', g.m('DIVIDE', g.m('ADD', u, off), BW))
    du = g.m('SUBTRACT', g.m('SUBTRACT', g.m('MULTIPLY', g.m('ADD', col, 0.5), BW), off), u)
    dv = g.m('SUBTRACT', g.m('MULTIPLY', g.m('ADD', row, 0.5), RH), v)
    tg = g.node("ShaderNodeTangent", direction_type='UV_MAP', uv_map="UVMap")
    pc = g.vm('ADD', g.vm('ADD', P, g.vm('SCALE', tg.outputs["Tangent"], scale=du)), g.comb(0.0, 0.0, dv))
    cx, cy, cz = g.sep(pc)
    idv = g.comb(g.m('ROUND', g.m('MULTIPLY', cx, 10.0)), g.m('ROUND', g.m('MULTIPLY', cy, 10.0)),
                 g.m('FLOOR', g.m('DIVIDE', cz, RH)))
    wn = g.node("ShaderNodeTexWhiteNoise", noise_dimensions='3D')
    g.put(wn.inputs["Vector"], idv)
    r1 = wn.outputs["Value"]
    r2, r3, _ = g.sep(wn.outputs["Color"])

    # brick palette: burnt clinkers (~5%), purple-browns, reds, orange, rare pale salmon
    bcol = g.ramp(r1, [(0.0, (0.045, 0.029, 0.023)), (0.022, (0.06, 0.034, 0.026)),
                       (0.05, (0.15, 0.058, 0.04)), (0.18, (0.20, 0.07, 0.045)),
                       (0.50, (0.245, 0.085, 0.051)), (0.80, (0.31, 0.112, 0.064)),
                       (0.93, (0.35, 0.14, 0.082)), (0.965, (0.39, 0.19, 0.125)),
                       (1.0, (0.43, 0.24, 0.165))])
    bcol = g.mix(1.0, bcol, g.mr(r2, 0.0, 1.0, 0.86, 1.1), 'MULTIPLY')
    bcol = g.mix(1.0, bcol, g.mr(g.noise(P, 26.0, 5.0, 0.6), 0.3, 0.7, 0.82, 1.1), 'MULTIPLY')
    mcol = g.mix(g.mr(g.noise(P, 9.0, 3.0), 0.3, 0.7), (0.20, 0.19, 0.17), (0.29, 0.275, 0.25))
    alb = g.mix(mort, bcol, mcol)
    alb = g.mix(1.0, alb, g.mr(g.noise(P, 0.25, 3.0), 0.3, 0.7, 0.86, 1.08), 'MULTIPLY')

    # soot / pollution: tall blotches + rain-washed vertical streaks, heavier under the coping
    soot_b = g.mr(g.aniso_noise(P, (0.45, 0.45, 0.09), 4.0, 0.55), 0.40, 0.70)
    soot_s = g.mr(g.aniso_noise(P, (5.0, 5.0, 0.22), 3.0, 0.5), 0.46, 0.68)
    top = g.mr(pz, 15.0, 18.9, smooth=True)
    soot = g.m('MULTIPLY_ADD', soot_b, 0.45, g.m('MULTIPLY', soot_s, g.m('MULTIPLY_ADD', top, 0.5, 0.25)))
    soot = g.m('MULTIPLY_ADD', top, 0.25, soot, clamp=True)
    soot = g.m('MULTIPLY', soot, g.m('MULTIPLY_ADD', mort, 0.45, 1.0), clamp=True)
    alb = g.mix(g.m('MULTIPLY', soot, 0.9), alb, (0.26, 0.245, 0.23), 'MULTIPLY')

    # rain streaks under window sills (window walls only, via the object property)
    in_u = g.m('MULTIPLY', g.mr(u, 0.80, 0.90), g.mr(u, 2.20, 2.10))
    below = g.mr(v, 1.095, 1.07)
    d = g.m('MAXIMUM', g.m('SUBTRACT', 1.09, v), 0.0)
    len_n = g.noise(g.comb(g.m('MULTIPLY', u, 7.0), g.m('MULTIPLY', rnd, 53.0), 0.0), 1.0, 2.0, 0.5, dims='2D')
    slen = g.m('MAXIMUM', g.m('MULTIPLY_ADD', len_n, 2.0, -0.2), 0.2)           # ~0.3..1.2 m
    fade = g.m('POWER', g.m('SUBTRACT', 1.0, g.m('DIVIDE', d, slen), clamp=True), 1.4)
    stripes = g.mr(g.noise(g.comb(g.m('MULTIPLY', u, 26.0), g.m('MULTIPLY_ADD', v, 0.5, g.m('MULTIPLY', rnd, 31.0)), 0.0),
                           1.0, 3.0, 0.55, dims='2D'), 0.34, 0.60)
    ends = g.m('ADD', g.mr(g.m('ABSOLUTE', g.m('SUBTRACT', u, 0.87)), 0.0, 0.09, 1.0, 0.0, smooth=True),
               g.mr(g.m('ABSOLUTE', g.m('SUBTRACT', u, 2.13)), 0.0, 0.09, 1.0, 0.0, smooth=True))
    fade_e = g.m('SUBTRACT', 1.0, g.m('DIVIDE', d, g.m('ADD', slen, 0.7)), clamp=True)
    s = g.m('MULTIPLY', g.m('MULTIPLY', in_u, g.m('MULTIPLY_ADD', stripes, 0.7, 0.3)), fade)
    s = g.m('MULTIPLY_ADD', ends, g.m('MULTIPLY', fade_e, 0.9), s)
    s = g.m('MULTIPLY_ADD', g.m('MULTIPLY', in_u, g.mr(d, 0.0, 0.22, 1.0, 0.0)), 0.45, s)
    streak = g.m('MULTIPLY', g.m('MULTIPLY', s, below), on, clamp=True)
    lime_sel = g.mr(rnd, 0.62, 0.70)          # ~1/3 of windows leach white lime instead of soot
    alb = g.mix(g.m('MULTIPLY', streak, g.m('MULTIPLY_ADD', lime_sel, -0.6, 0.95)), alb, (0.11, 0.105, 0.10), 'MULTIPLY')
    alb = g.mix(g.m('MULTIPLY', streak, g.m('MULTIPLY', lime_sel, 0.5)), alb, (0.50, 0.48, 0.43))

    # rising damp with an irregular tide line, mud splash, efflorescence salts
    damp_top = g.m('MULTIPLY_ADD', g.aniso_noise(P, (1.3, 1.3, 0.6), 3.0, 0.55), 0.7, 0.55)   # ~0.75-1.2 m
    damp = g.mr(pz, damp_top, g.m('SUBTRACT', damp_top, 0.5), smooth=True)
    alb = g.mix(g.m('MULTIPLY', damp, 0.85), alb, (0.50, 0.46, 0.43), 'MULTIPLY')
    splash = g.m('MULTIPLY', g.mr(pz, 0.75, 0.28), g.mr(g.noise(P, 6.0, 5.0, 0.6), 0.35, 0.65))
    alb = g.mix(g.m('MULTIPLY', splash, 0.55), alb, (0.17, 0.145, 0.11))
    tide = g.mr(g.m('ABSOLUTE', g.m('SUBTRACT', pz, g.m('ADD', damp_top, 0.05))), 0.04, 0.38, 1.0, 0.0, smooth=True)
    salt_n = g.mr(g.aniso_noise(P, (3.5, 3.5, 5.0), 6.0, 0.62), 0.47, 0.66)
    eff = g.m('MULTIPLY', g.m('MULTIPLY', tide, salt_n), g.m('MULTIPLY_ADD', r3, 0.45, 0.55))
    par = g.m('MULTIPLY', g.mr(pz, 18.25, 18.95), g.mr(g.noise(P, 2.2, 5.0, 0.6), 0.55, 0.7))
    eff = g.m('MULTIPLY_ADD', par, 0.6, eff, clamp=True)
    alb = g.mix(g.m('MULTIPLY', eff, 0.85), alb, (0.58, 0.565, 0.52))

    rough = g.m('MULTIPLY_ADD', mort, 0.08, g.m('MULTIPLY_ADD', r2, 0.06, 0.82))
    rough = g.m('MULTIPLY_ADD', damp, -0.22, rough)
    rough = g.m('MULTIPLY_ADD', eff, 0.12, rough, clamp=True)
    nrm = g.bump(g.m('SUBTRACT', 1.0, mort), 1.0, 0.006)
    nrm = g.bump(g.noise(P, 70.0, 6.0, 0.6), 0.25, 0.0015, nrm)
    g.finish(g.principled(alb, rough, nrm, spec=0.4).outputs[0])


# ------------------------------------------------------------------ concrete
def build_concrete(m):
    g = G(m, (0.30, 0.295, 0.28))
    tc, P, N = g.basics()
    px, py, pz = g.sep(P)
    nx, ny, nz = g.sep(N)
    vert = g.mr(g.m('ABSOLUTE', nz), 0.75, 0.45)
    top = g.mr(nz, 0.5, 0.9)
    under = g.mr(nz, -0.5, -0.9)

    alb = g.mix(g.mr(g.noise(P, 2.2, 6.0, 0.6), 0.3, 0.7), (0.25, 0.245, 0.232), (0.37, 0.36, 0.34))
    alb = g.mix(1.0, alb, g.mr(g.noise(P, 90.0, 3.0), 0.3, 0.7, 0.88, 1.08), 'MULTIPLY')
    alb = g.mix(g.m('MULTIPLY', g.mr(g.noise(P, 0.55, 4.0), 0.5, 0.72), 0.9), alb, (0.62, 0.58, 0.52), 'MULTIPLY')
    rust_st = g.mr(g.noise(g.vm('ADD', P, (13.7, 5.1, 2.3)), 1.4, 3.0), 0.70, 0.80)
    alb = g.mix(g.m('MULTIPLY', rust_st, 0.6), alb, (0.75, 0.52, 0.36), 'MULTIPLY')
    drips = g.m('MULTIPLY', g.mr(g.aniso_noise(P, (16.0, 16.0, 0.7), 2.0, 0.5), 0.46, 0.66), vert)
    alb = g.mix(g.m('MULTIPLY', drips, 0.85), alb, (0.40, 0.38, 0.36), 'MULTIPLY')
    tdirt = g.m('MULTIPLY', top, g.mr(g.noise(P, 3.5, 4.0), 0.35, 0.7))
    alb = g.mix(g.m('MULTIPLY', tdirt, 0.7), alb, (0.55, 0.53, 0.46), 'MULTIPLY')
    alb = g.mix(g.m('MULTIPLY', under, 0.35), alb, (0.6, 0.58, 0.55), 'MULTIPLY')
    damp = g.m('MULTIPLY', g.mr(pz, 0.7, 0.1, smooth=True), vert)
    alb = g.mix(g.m('MULTIPLY', damp, 0.8), alb, (0.62, 0.58, 0.54), 'MULTIPLY')

    # hairline cracks: distorted Voronoi cell edges, only in some areas
    dn = g.vm('SCALE', g.vm('SUBTRACT', g.noise(P, 1.5, 3.0, out="Color"), (0.5, 0.5, 0.5)), scale=0.35)
    pv = g.vm('ADD', g.vm('SCALE', P, scale=1.7), dn)
    crack = g.m('MULTIPLY', g.mr(g.voronoi(pv, 1.0, 'DISTANCE_TO_EDGE'), 0.006, 0.0),
                g.mr(g.noise(P, 0.9, 2.0), 0.48, 0.62))
    crack2 = g.m('MULTIPLY', g.mr(g.voronoi(pv, 3.1, 'DISTANCE_TO_EDGE'), 0.009, 0.0),
                 g.mr(g.noise(P, 1.3, 2.0), 0.55, 0.66))
    crack = g.m('MULTIPLY_ADD', crack2, 0.7, crack, clamp=True)
    alb = g.mix(g.m('MULTIPLY', crack, 0.85), alb, (0.07, 0.068, 0.063))
    # bug holes (air voids in cast concrete)
    pits = g.m('MULTIPLY', g.mr(g.voronoi(P, 22.0), 0.12, 0.05), g.mr(g.noise(P, 3.0), 0.45, 0.6))
    alb = g.mix(g.m('MULTIPLY', pits, 0.7), alb, (0.08, 0.078, 0.072))

    # chipped / worn convex edges (Cycles Bevel node; concave corners rejected with AO)
    convex = g.mr(g.ao(0.1, 4), 0.6, 0.9)
    edge = g.m('MULTIPLY', g.edge(N, 0.02), convex)
    chips = g.m('MULTIPLY', edge, g.mr(g.noise(P, 16.0, 6.0, 0.65), 0.46, 0.58))
    alb = g.mix(g.m('MULTIPLY', edge, 0.3), alb, (0.36, 0.35, 0.33))
    alb = g.mix(chips, alb, (0.42, 0.41, 0.38))

    rough = g.m('MULTIPLY_ADD', drips, -0.06, 0.9)
    rough = g.m('MULTIPLY_ADD', chips, 0.06, rough, clamp=True)
    nrm = g.bump(g.noise(P, 60.0, 6.0, 0.6), 0.15, 0.002)
    nrm = g.bump(g.m('SUBTRACT', 1.0, crack), 0.5, 0.002, nrm)
    nrm = g.bump(g.m('SUBTRACT', 1.0, chips), 0.8, 0.005, nrm)
    nrm = g.bump(g.m('SUBTRACT', 1.0, pits), 0.6, 0.002, nrm)
    g.finish(g.principled(alb, rough, nrm, spec=0.4).outputs[0])


# ------------------------------------------------------------------ plaster (ceilings, inner faces)
def build_plaster(m):
    g = G(m, (0.52, 0.49, 0.43))
    tc, P, N = g.basics()
    alb = g.mix(g.mr(g.noise(P, 1.5, 4.0), 0.3, 0.7), (0.48, 0.455, 0.40), (0.58, 0.55, 0.49))
    sn = g.noise(P, 0.7, 3.0, 0.5)
    alb = g.mix(g.m('MULTIPLY', g.mr(sn, 0.60, 0.66), 0.7), alb, (0.80, 0.70, 0.54), 'MULTIPLY')
    ring = g.mr(g.m('ABSOLUTE', g.m('SUBTRACT', sn, 0.605)), 0.0, 0.012, 1.0, 0.0)
    alb = g.mix(g.m('MULTIPLY', ring, 0.55), alb, (0.36, 0.28, 0.19))
    mold = g.m('MULTIPLY', g.mr(g.noise(P, 9.0, 6.0, 0.6), 0.68, 0.78), g.mr(g.noise(P, 1.2, 2.0), 0.5, 0.6))
    alb = g.mix(g.m('MULTIPLY', mold, 0.8), alb, (0.10, 0.11, 0.085))
    alb = g.mix(g.m('MULTIPLY', g.mr(g.noise(P, 4.0, 4.0), 0.4, 0.7), 0.4), alb, (0.75, 0.72, 0.66), 'MULTIPLY')
    nrm = g.bump(g.noise(P, 40.0, 6.0, 0.6), 0.12, 0.002)
    g.finish(g.principled(alb, 0.93, nrm, spec=0.3).outputs[0])


# ------------------------------------------------------------------ frame paint
def build_frame(m):
    g = G(m, (0.62, 0.58, 0.45))
    tc, P, N = g.basics()
    nx, ny, nz = g.sep(N)
    top = g.mr(nz, 0.4, 0.8)
    alb = g.mix(g.mr(g.noise(P, 3.0, 3.0), 0.3, 0.7), (0.58, 0.53, 0.40), (0.68, 0.64, 0.51))
    film = g.mr(g.aniso_noise(P, (18.0, 18.0, 1.0), 2.0, 0.5), 0.5, 0.75)
    alb = g.mix(g.m('MULTIPLY', film, 0.6), alb, (0.72, 0.68, 0.60), 'MULTIPLY')
    alb = g.mix(g.m('MULTIPLY', top, 0.6), alb, (0.55, 0.50, 0.42), 'MULTIPLY')
    dirt = g.m('MULTIPLY', g.mr(g.ao(0.05, 6), 0.9, 0.35),
               g.mr(g.noise(P, 25.0, 4.0), 0.3, 0.7, 0.6, 1.0))
    alb = g.mix(g.m('MULTIPLY', dirt, 0.9), alb, (0.13, 0.115, 0.09))
    craq = g.m('MULTIPLY', g.mr(g.voronoi(P, 38.0, 'DISTANCE_TO_EDGE'), 0.03, 0.0),
               g.mr(g.noise(P, 2.5, 2.0), 0.5, 0.62))
    alb = g.mix(g.m('MULTIPLY', craq, 0.5), alb, (0.20, 0.18, 0.15))
    chips = g.m('MULTIPLY', g.edge(N, 0.006, 0.997, 0.9), g.mr(g.noise(P, 45.0, 5.0, 0.65), 0.5, 0.6))
    alb = g.mix(chips, alb, (0.30, 0.30, 0.29))
    rough = g.m('MULTIPLY_ADD', dirt, 0.3, 0.5)
    rough = g.m('MULTIPLY_ADD', chips, 0.15, rough, clamp=True)
    nrm = g.bump(g.m('SUBTRACT', 1.0, craq), 0.3, 0.0005)
    nrm = g.bump(g.m('SUBTRACT', 1.0, chips), 0.6, 0.001, nrm)
    g.finish(g.principled(alb, rough, nrm).outputs[0])


# ------------------------------------------------------------------ steel paint
def build_steel(m):
    g = G(m, (0.035, 0.04, 0.037))
    tc, P, N = g.basics()
    nx, ny, nz = g.sep(N)
    lx, ly, lz = g.sep(tc.outputs["Object"])
    alb = g.mix(g.mr(g.noise(P, 4.0, 3.0), 0.3, 0.7), (0.020, 0.027, 0.024), (0.036, 0.044, 0.040))
    chalk = g.m('MULTIPLY', g.mr(nz, 0.2, 0.8), g.mr(g.noise(P, 7.0, 3.0), 0.4, 0.7))
    alb = g.mix(g.m('MULTIPLY', chalk, 0.6), alb, (0.075, 0.08, 0.075))
    bottom = g.mr(lz, 0.62, 0.2, smooth=True)                 # foot of railings / door frame
    joint = g.mr(g.ao(0.04, 6), 0.85, 0.45)                   # crevices where parts meet
    rn = g.mr(g.noise(P, 11.0, 8.0, 0.6), 0.4, 0.62)
    spots = g.mr(g.noise(P, 28.0, 4.0), 0.66, 0.74)
    rust = g.m('MULTIPLY', g.m('MULTIPLY_ADD', bottom, 0.95, g.m('MULTIPLY', joint, 0.85)), rn)
    rust = g.m('MULTIPLY_ADD', spots, 0.7, rust, clamp=True)
    bleed = g.m('MULTIPLY', g.mr(g.aniso_noise(P, (40.0, 40.0, 2.2), 2.0, 0.5), 0.55, 0.72),
                g.m('MULTIPLY_ADD', bottom, 0.8, g.m('MULTIPLY', joint, 0.6)), clamp=True)
    rcol = g.ramp(g.noise(P, 70.0, 4.0), [(0.3, (0.05, 0.022, 0.012)), (0.55, (0.16, 0.055, 0.02)),
                                          (0.75, (0.26, 0.095, 0.03))])
    alb = g.mix(g.m('MULTIPLY', bleed, 0.55), alb, (0.12, 0.045, 0.018))
    alb = g.mix(rust, alb, rcol)
    rough = g.m('MULTIPLY_ADD', rust, 0.33, g.m('MULTIPLY_ADD', chalk, 0.15, 0.5), clamp=True)
    nrm = g.bump(g.m('MULTIPLY', rust, g.noise(P, 90.0, 4.0)), 0.5, 0.0015)
    g.finish(g.principled(alb, rough, nrm).outputs[0])


# ------------------------------------------------------------------ glass
def build_glass(m):
    g = G(m, (0.50, 0.58, 0.60))
    tc, P, N = g.basics()
    edge_d = g.mr(g.ao(0.10, 4), 0.92, 0.45)
    dust = g.mr(g.noise(P, 3.0, 5.0, 0.6), 0.42, 0.72)
    spots = g.m('MULTIPLY', g.mr(g.voronoi(P, 55.0), 0.25, 0.1), g.mr(g.noise(P, 1.5, 2.0), 0.45, 0.6))
    dirt = g.m('MULTIPLY_ADD', edge_d, 0.55, g.m('MULTIPLY_ADD', dust, 0.35, g.m('MULTIPLY', spots, 0.3)), clamp=True)
    rough = g.m('MULTIPLY_ADD', dust, 0.12, g.m('MULTIPLY_ADD', spots, 0.1, 0.03))
    glass = g.principled((0.82, 0.86, 0.85), rough, IOR=1.52, Transmission_Weight=1.0)
    film = g.principled((0.30, 0.28, 0.24), 0.9)
    film.location = (900, -700)
    mx = g.node("ShaderNodeMixShader")
    g.put(mx.inputs[0], g.m('MULTIPLY', dirt, 0.38))       # max 38 % film: always see-through
    g.L.new(glass.outputs[0], mx.inputs[1])
    g.L.new(film.outputs[0], mx.inputs[2])
    g.finish(mx.outputs[0])
    for attr, val in (("use_raytrace_refraction", True), ("use_screen_refraction", True), ("thickness_mode", 'SLAB')):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except Exception:
                pass


BUILDERS = {"M_HC_Brick": build_brick, "M_HC_Concrete": build_concrete, "M_HC_Plaster": build_plaster,
            "M_HC_FramePaint": build_frame, "M_HC_SteelPaint": build_steel, "M_HC_Glass": build_glass}


def set_object_props():
    """Custom properties read by the materials (Attribute node, type Object)."""
    n = 0
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_HC_Wall_"):
            ob[STREAK_PROP] = 1.0 if ob.name == "SM_HC_Wall_Window" else 0.0
            n += 1
    return n


def apply():
    done = []
    for name in NAMES:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        BUILDERS[name](m)
        done.append((name, len(m.node_tree.nodes)))
    props = set_object_props()
    print("[td_worn] rebuilt", done, "| wall masters tagged:", props)
    return done


if __name__ == "__main__":
    apply()
