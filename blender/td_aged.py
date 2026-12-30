# ==========================================================================
#  THE DROP  -  physically based ageing for the props (Blender 5.3, Cycles)
#  The same ageing as the devlog 03 renders (promo/post_03), here as a library for baking into the game's
#  textures (blender/td_bake_props.py): grime and dust packed into creases (AO), paint and finish rubbed off
#  the edges that stick out (inside AO), dust on whatever faces up, a handled sheen that varies, and edges
#  rounded by a bevel normal. Works on a material made by the prop scripts (flat colour, roughness, metallic).
# ==========================================================================
import bpy


def principled(m):
    nt = m.node_tree
    return nt, next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')


class G:
    """Small node-graph helper: links when given a socket, sets the value otherwise."""
    def __init__(self, nt):
        self.nt = nt

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3:
                v = (*v, 1.0)
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=True):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def rng(self, v, a, b, c, d):
        n = self.node("ShaderNodeMapRange", clamp=True)
        self.put(n.inputs[0], v)
        n.inputs[1].default_value, n.inputs[2].default_value = a, b
        n.inputs[3].default_value, n.inputs[4].default_value = c, d
        return n.outputs[0]

    def mixc(self, f, a, b, blend='MIX'):
        n = self.node("ShaderNodeMix", data_type='RGBA', blend_type=blend)
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, f, a, b):
        n = self.node("ShaderNodeMix", data_type='FLOAT')
        self.put(n.inputs[0], f)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return n.outputs[0]

    def noise(self, vec, scale, detail=6.0, rough=0.55):
        n = self.node("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]

    def stretch(self, vec, sx, sy, sz):
        n = self.node("ShaderNodeMapping")
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = (sx, sy, sz)
        return n.outputs["Vector"]


PAINTED = {"M_TD_Camp_Paint", "M_TD_Camp_Gas", "M_TD_Radio_Olive"}      # paint over metal: bare metal shows where it's worn


def aged(m, emit=0.0, dust=0.3, edge=1.0, dust_col=(0.20, 0.18, 0.155)):
    """Physically based ageing of a prop's flat colour, measured off the mesh itself (Cycles): grime and dust
    packed into creases (AO), paint and finish rubbed off the edges that stick out (inside AO), dust settled on
    whatever faces up, a handled sheen that varies, and edges rounded by a bevel normal so they catch light."""
    nt, b = principled(m)
    for l in list(nt.links):
        if l.to_node == b:
            nt.links.remove(l)
    g = G(nt)
    col = tuple(m.diffuse_color[:3])
    painted = m.name in PAINTED
    metal = 0.0 if painted else m.metallic
    rough = m.roughness
    obj = g.node("ShaderNodeTexCoord").outputs["Object"]
    geo = g.node("ShaderNodeNewGeometry")
    ao = g.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.03
    ins = g.node("ShaderNodeAmbientOcclusion", samples=8, inside=True)
    ins.inputs["Distance"].default_value = 0.004
    big = g.noise(obj, 9.0, 6.0)
    mid = g.noise(obj, 45.0, 8.0)
    fine = g.noise(obj, 320.0, 3.0)
    cav = g.rng(ao.outputs["AO"], 0.35, 1.0, 1.0, 0.0)                       # 1 deep in a crease
    edgem = g.math('MULTIPLY', g.rng(ins.outputs["AO"], 0.55, 0.97, 1.0, 0.0), g.rng(mid, 0.36, 0.62, 0.0, 1.0))
    edgem = g.math('MULTIPLY', edgem, edge)
    upz = g.node("ShaderNodeSeparateXYZ")
    g.put(upz.inputs[0], geo.outputs["Normal"])
    dustm = g.math('MULTIPLY', g.rng(upz.outputs["Z"], 0.45, 0.95, 0.0, 1.0), g.rng(big, 0.3, 0.72, 0.25, 1.0))
    dustm = g.math('MAXIMUM', g.math('MULTIPLY', dustm, dust), g.math('MULTIPLY', cav, dust * 0.7))
    # colour: stains, grime in the creases, the worn edges, then the dust over it all
    c = g.mixc(1.0, col, g.math('MULTIPLY', g.rng(big, 0.3, 0.75, 0.70, 1.06), g.rng(cav, 0.0, 1.0, 1.0, 0.45)), 'MULTIPLY')
    bare = (0.50, 0.48, 0.45) if (painted or metal > 0.5) else tuple(min(1.0, v * 1.55 + 0.03) for v in col)
    c = g.mixc(edgem, c, bare)
    c = g.mixc(dustm, c, dust_col)            # rock dust deep down; Layer 2's is the collapse's pale limestone
    g.put(b.inputs["Base Color"], c)
    edge_metal = 1.0 if (painted or metal > 0.5) else 0.0
    g.put(b.inputs["Metallic"], g.mixf(dustm, g.mixf(edgem, metal, edge_metal), 0.0))
    r = g.rng(mid, 0.2, 0.8, max(0.04, rough - 0.14), min(1.0, rough + 0.14))
    r = g.math('ADD', r, g.math('MULTIPLY', cav, 0.15))
    r = g.mixf(edgem, r, 0.28 if edge_metal > 0.5 else min(1.0, rough + 0.1))
    r = g.mixf(dustm, r, 0.95)
    g.put(b.inputs["Roughness"], r)
    bev = g.node("ShaderNodeBevel", samples=6)
    bev.inputs["Radius"].default_value = 0.0012
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.0004
    g.put(bump.inputs["Height"], fine)
    g.put(bump.inputs["Normal"], bev.outputs["Normal"])
    g.put(b.inputs["Normal"], bump.outputs["Normal"])
    if emit > 0.0:
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = emit


