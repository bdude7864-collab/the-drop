# ==========================================================================
#  THE DROP  -  the fire department's surfaces, their wear, and the bake into game textures (Blender 5.3, Cycles)
#  Takes the Kits built by blender/td_fire_engine.py, td_fire_kit.py, td_fire_stretcher.py, td_fire_site.py, _bay, _gb or _looters, gives every surface its physically based
#  ageing (after blender/td_aged.py), unwraps each texture set and bakes it:
#    T_Fire_<set>_BC.png   base colour (sRGB)
#    T_Fire_<set>_ORM.png  R ambient occlusion, G roughness, B metallic (linear)
#    T_Fire_<set>_N.png    tangent-space normal, OpenGL (+Y)
#  The vehicle works for its living: road film on the sills, the wheels and the back, thrown up behind the tyres and running
#  down with the rain; grime in every crease; paint chipped off the edges and by stones round the nose; steps scuffed bright;
#  handles and rails polished by gloves; boot marks at the steps; and the collapse's pale limestone dust on whatever faces up.
#
#      blender -b --factory-startup -P blender/td_fire_bake.py -- engine|kit|hero|site|bay|gb|looters|dalton|court|scrap|bus41 [--sets Body,Metal,Gear,Wheel] [--size 4096]
#          [--look <prefix> --views f34,pump,...]   renders the unbaked look instead (review/fire/)
#          [--mesh]                                only unwraps and exports the meshes
#          [--check <prefix> --views ...]           renders the exported, baked result
#
#  Lens and glass slots (M_Fire_*) are left alone: the game's code finds the lenses by those names (ATDBlinker drives the
#  slot's Glow). Slots after the bake: M_Fire_<set>, and M_Fire_Tread for the diamond plate, which uses the Metal set's
#  textures with a tiling relief on the second UV channel. Writes export/fire/. Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
from td_fire_lib import Vector, bpy, np  # noqa: E402

OUT = os.environ.get("TD_FIRE_OUT") or os.path.join(L.ROOT, "export", "fire")      # another folder: while the game's import reads the first
FA, RA, WZ, BACK = 2.50, -3.10, 0.535, (-4.15, -4.42)          # the American engine's; another vehicle brings its own as PLACE

# surface: colour (linear), roughness, metallic, kind, then how much of each: film (road dirt), dust, edge (wear on edges)
S = {
    "PaintRed": ((0.36, 0.010, 0.009), 0.20, 0.0, "paint", 0.9, 0.45, 0.55),
    "PaintWhite": ((0.70, 0.69, 0.65), 0.20, 0.0, "paint", 0.8, 0.5, 0.5),
    "ReflWhite": ((0.72, 0.73, 0.72), 0.42, 0.0, "film", 0.9, 0.3, 0.5),
    "ReflRed": ((0.52, 0.016, 0.014), 0.42, 0.0, "film", 0.55, 0.2, 0.5),
    "ReflYellow": ((0.78, 0.56, 0.015), 0.42, 0.0, "film", 0.55, 0.2, 0.5),
    "GoldLeaf": ((0.76, 0.50, 0.17), 0.30, 0.75, "film", 0.6, 0.2, 0.6),
    "Shutter": ((0.60, 0.61, 0.62), 0.34, 1.0, "metal", 0.62, 0.3, 0.3),
    "Chrome": ((0.62, 0.63, 0.64), 0.055, 1.0, "metal", 0.17, 0.24, 0.0),
    "Stainless": ((0.56, 0.55, 0.53), 0.25, 1.0, "brushed", 0.42, 0.35, 0.0),
    "Rail": ((0.56, 0.56, 0.55), 0.30, 1.0, "handled", 0.35, 0.15, 0.4),
    "Alu": ((0.55, 0.56, 0.57), 0.40, 1.0, "metal", 0.62, 0.45, 0.4),
    "AluRed": ((0.40, 0.022, 0.018), 0.30, 0.55, "metal", 0.5, 0.3, 1.0),
    "Tread": ((0.56, 0.57, 0.58), 0.34, 1.0, "step", 0.9, 0.6, 0.4),
    "Steel": ((0.34, 0.33, 0.32), 0.38, 1.0, "metal", 0.8, 0.35, 0.5),
    "SteelWorn": ((0.040, 0.038, 0.036), 0.46, 0.0, "blackworn", 0.8, 0.3, 1.6),
    "SteelBright": ((0.52, 0.50, 0.48), 0.27, 1.0, "metal", 0.35, 0.1, 0.3),
    "HubSteel": ((0.36, 0.35, 0.34), 0.36, 1.0, "metal", 0.9, 0.2, 0.4),
    "RimAlu": ((0.60, 0.60, 0.60), 0.17, 1.0, "metal", 0.62, 0.2, 0.0),
    "LadderAlu": ((0.58, 0.58, 0.58), 0.42, 1.0, "metal", 0.35, 0.45, 0.5),
    "BlackSteel": ((0.022, 0.022, 0.024), 0.48, 0.0, "blackworn", 1.0, 0.4, 0.7),
    "Undercoat": ((0.016, 0.015, 0.014), 0.85, 0.0, "plastic", 1.0, 0.3, 0.2),
    "Exhaust": ((0.24, 0.17, 0.12), 0.62, 0.8, "metal", 0.9, 0.3, 0.3),
    "PanelBlack": ((0.020, 0.020, 0.022), 0.38, 0.0, "plastic", 0.35, 0.3, 0.6),
    "PlasticBlack": ((0.020, 0.020, 0.021), 0.48, 0.0, "plastic", 0.6, 0.4, 0.5),
    "Rubber": ((0.018, 0.018, 0.018), 0.66, 0.0, "rubber", 0.7, 0.4, 0.3),
    "Tyre": ((0.020, 0.019, 0.018), 0.80, 0.0, "tyre", 1.0, 0.4, 0.2),
    "Mesh": ((0.012, 0.012, 0.012), 0.70, 0.0, "plastic", 0.6, 0.2, 0.0),
    "MirrorGlass": ((0.70, 0.72, 0.73), 0.03, 1.0, "glass", 0.35, 0.1, 0.0),
    "Trim": ((0.055, 0.055, 0.060), 0.80, 0.0, "plastic", 0.0, 0.3, 0.3),
    "Vinyl": ((0.030, 0.030, 0.034), 0.50, 0.0, "plastic", 0.0, 0.25, 0.7),
    "Screen": ((0.008, 0.010, 0.013), 0.08, 0.0, "glass", 0.2, 0.2, 0.0),
    "DialWhite": ((0.76, 0.75, 0.70), 0.35, 0.0, "flat", 0.15, 0.1, 0.0),
    "DialBlack": ((0.018, 0.018, 0.018), 0.35, 0.0, "flat", 0.1, 0.1, 0.0),
    "Ink": ((0.012, 0.012, 0.012), 0.45, 0.0, "flat", 0.1, 0.0, 0.0),
    "InkWhite": ((0.74, 0.74, 0.72), 0.45, 0.0, "flat", 0.1, 0.0, 0.0),
    "NeedleRed": ((0.60, 0.04, 0.02), 0.45, 0.0, "flat", 0.1, 0.0, 0.0),
    "LblRed": ((0.48, 0.022, 0.018), 0.34, 0.0, "flat", 0.4, 0.2, 0.6),
    "LblBlue": ((0.022, 0.085, 0.36), 0.34, 0.0, "flat", 0.4, 0.2, 0.6),
    "LblYellow": ((0.72, 0.48, 0.02), 0.34, 0.0, "flat", 0.4, 0.2, 0.6),
    "LblGreen": ((0.020, 0.22, 0.065), 0.34, 0.0, "flat", 0.4, 0.2, 0.6),
    "LblOrange": ((0.68, 0.19, 0.015), 0.34, 0.0, "flat", 0.4, 0.2, 0.6),
    "LblWhite": ((0.70, 0.70, 0.67), 0.34, 0.0, "flat", 0.4, 0.2, 0.4),
    "Spatter": ((0.27, 0.27, 0.265), 0.55, 0.0, "spatter", 0.15, 0.35, 0.7),
    "HoseYellow": ((0.60, 0.38, 0.045), 0.85, 0.0, "cloth", 0.25, 0.35, 0.4),
    "HoseRed": ((0.34, 0.030, 0.022), 0.85, 0.0, "cloth", 0.25, 0.35, 0.4),
    "HoseBlue": ((0.045, 0.085, 0.26), 0.85, 0.0, "cloth", 0.25, 0.35, 0.4),
    "HoseWhite": ((0.58, 0.54, 0.45), 0.88, 0.0, "cloth", 0.30, 0.35, 0.3),
    "SuctionBlack": ((0.020, 0.020, 0.020), 0.58, 0.0, "rubber", 0.3, 0.55, 0.5),
    "Bottle": ((0.26, 0.24, 0.17), 0.42, 0.0, "plastic", 0.0, 0.2, 0.5),
    "WebBlack": ((0.020, 0.020, 0.021), 0.85, 0.0, "cloth", 0.2, 0.35, 0.4),
    "WebRed": ((0.42, 0.026, 0.020), 0.80, 0.0, "cloth", 0.2, 0.35, 0.4),
    "WebYellow": ((0.66, 0.44, 0.03), 0.80, 0.0, "cloth", 0.2, 0.35, 0.4),
    "RopeWhite": ((0.62, 0.60, 0.54), 0.85, 0.0, "rope", 0.2, 0.3, 0.2),
    "RopeBlue": ((0.05, 0.13, 0.42), 0.85, 0.0, "rope", 0.2, 0.3, 0.2),
    "RopeRed": ((0.45, 0.04, 0.03), 0.85, 0.0, "rope", 0.2, 0.3, 0.2),
    "BagRed": ((0.36, 0.022, 0.018), 0.72, 0.0, "cloth", 0.25, 0.45, 0.6),
    "BagBlue": ((0.028, 0.070, 0.24), 0.72, 0.0, "cloth", 0.25, 0.45, 0.6),
    "BagYellow": ((0.62, 0.42, 0.03), 0.72, 0.0, "cloth", 0.30, 0.45, 0.6),
    "BagBlack": ((0.022, 0.022, 0.023), 0.72, 0.0, "cloth", 0.25, 0.45, 0.6),
    "Crib": ((0.255, 0.170, 0.092), 0.86, 0.0, "wood", 0.8, 0.5, 0.6),
    "LitterOrange": ((0.66, 0.15, 0.015), 0.42, 0.0, "plastic", 0.35, 0.4, 0.7),
    "ToolRed": ((0.42, 0.022, 0.018), 0.36, 0.0, "blackworn", 0.35, 0.3, 1.0),
    "ChockYellow": ((0.60, 0.40, 0.020), 0.48, 0.0, "blackworn", 0.95, 0.4, 1.2),
    "ToolYellow": ((0.66, 0.44, 0.02), 0.42, 0.0, "plastic", 0.35, 0.3, 1.0),
    "HelmetRed": ((0.40, 0.020, 0.016), 0.34, 0.0, "plastic", 0.25, 0.4, 0.9),
    "HelmetWhite": ((0.66, 0.65, 0.62), 0.34, 0.0, "plastic", 0.25, 0.4, 0.9),
    "HelmetYellow": ((0.66, 0.44, 0.03), 0.34, 0.0, "plastic", 0.25, 0.4, 0.9),
    "Galv": ((0.44, 0.45, 0.46), 0.46, 1.0, "galv", 0.6, 0.35, 0.3),
    "CanopyYellow": ((0.62, 0.40, 0.022), 0.34, 0.0, "paint", 0.9, 0.5, 0.30),
    "ConeOrange": ((0.72, 0.13, 0.012), 0.52, 0.0, "plastic", 0.75, 0.3, 0.7),
    "ConeBase": ((0.024, 0.024, 0.025), 0.70, 0.0, "rubber", 0.9, 0.6, 0.5),
    "TableTop": ((0.52, 0.52, 0.49), 0.50, 0.0, "plastic", 0.25, 0.35, 0.4),
    "SteelGrey": ((0.13, 0.135, 0.14), 0.42, 0.0, "blackworn", 0.6, 0.3, 0.8),
    "Paper": ((0.66, 0.65, 0.60), 0.16, 0.0, "flat", 0.10, 0.12, 0.0),            # under its clear sheet
    "ClearTape": ((0.55, 0.52, 0.42), 0.22, 0.0, "flat", 0.3, 0.2, 0.0),
    "InkBlue": ((0.030, 0.085, 0.30), 0.18, 0.0, "flat", 0.05, 0.0, 0.0),
    "PencilRed": ((0.60, 0.022, 0.016), 0.45, 0.0, "flat", 0.05, 0.0, 0.0),
    "PencilBlack": ((0.016, 0.016, 0.018), 0.45, 0.0, "flat", 0.05, 0.0, 0.0),
    "Coffee": ((0.030, 0.014, 0.006), 0.06, 0.0, "flat", 0.0, 0.0, 0.0),
    "Board": ((0.17, 0.095, 0.050), 0.55, 0.0, "plastic", 0.3, 0.2, 0.6),
    "Card": ((0.30, 0.21, 0.13), 0.85, 0.0, "cloth", 0.4, 0.3, 0.4),
    "TapeSide": ((0.60, 0.42, 0.015), 0.42, 0.0, "plastic", 0.4, 0.2, 0.0),
    "CouplingAlu": ((0.50, 0.50, 0.51), 0.36, 1.0, "metal", 0.6, 0.3, 0.8),
    "PadBlue": ((0.040, 0.085, 0.20), 0.72, 0.0, "cloth", 0.3, 0.3, 0.4),
    "LitterShell": ((0.62, 0.150, 0.016), 0.44, 0.0, "scuffed", 0.35, 0.40, 0.8),
    "RailAlu": ((0.56, 0.56, 0.565), 0.34, 1.0, "metal", 0.30, 0.35, 0.3),
    "AluBlue": ((0.030, 0.080, 0.33), 0.28, 0.55, "metal", 0.25, 0.2, 1.3),
    "InkFaded": ((0.030, 0.028, 0.026), 0.55, 0.0, "flat", 0.3, 0.2, 0.0),
    "WebOrange": ((0.62, 0.155, 0.018), 0.80, 0.0, "cloth", 0.25, 0.3, 0.4),
    "Wool": ((0.165, 0.160, 0.158), 0.94, 0.0, "wool", 0.20, 0.35, 0.3),
    "Knit": ((0.400, 0.330, 0.228), 0.94, 0.0, "wool", 0.15, 0.30, 0.3),                   # the sleeve of Ana's cardigan
    "FoilSilver": ((0.72, 0.73, 0.75), 0.15, 1.0, "foil", 0.05, 0.16, 0.0),
    "FoilGold": ((0.78, 0.50, 0.17), 0.17, 1.0, "foil", 0.05, 0.12, 0.0),
    "Visor": ((0.020, 0.022, 0.024), 0.045, 0.0, "visor", 0.05, 0.08, 0.0),
    "Skin": ((0.50, 0.295, 0.215), 0.50, 0.0, "skin", 0.10, 0.10, 0.0),
    "SkinDark": ((0.10, 0.055, 0.040), 0.60, 0.0, "plastic", 0.0, 0.0, 0.0),
    "Nail": ((0.55, 0.335, 0.275), 0.30, 0.0, "skin", 0.10, 0.05, 0.0),
    "Hair": ((0.050, 0.022, 0.011), 0.42, 0.0, "hair", 0.05, 0.12, 0.0),
    "CollarFoam": ((0.52, 0.47, 0.38), 0.85, 0.0, "cloth", 0.15, 0.25, 0.3),
    "CollarShell": ((0.62, 0.62, 0.60), 0.40, 0.0, "plastic", 0.1, 0.2, 0.4),
    "BlockOrange": ((0.56, 0.135, 0.020), 0.62, 0.0, "plastic", 0.2, 0.3, 0.6),
    "BagOrange": ((0.58, 0.145, 0.016), 0.74, 0.0, "cloth", 0.35, 0.45, 0.6),
    "RopeYellow": ((0.62, 0.52, 0.060), 0.80, 0.0, "rope", 0.25, 0.3, 0.2),
    "CribWood": ((0.215, 0.135, 0.068), 0.86, 0.0, "wood", 0.9, 0.5, 1.0),
    "CribEnd": ((0.170, 0.112, 0.062), 0.92, 0.0, "endgrain", 0.7, 0.4, 0.6),
    "HelmetBlack": ((0.022, 0.022, 0.022), 0.45, 0.0, "plastic", 0.2, 0.3, 0.8),
}
# texture space by surface: big plain or half-hidden ones make do with less, so the rest gets more
SPACE = {"Undercoat": 0.10, "BlackSteel": 0.30, "Trim": 0.20, "Alu": 0.42, "Spatter": 0.55, "Tread": 0.65, "PaintWhite": 0.75, "Vinyl": 0.5, "LadderAlu": 0.7,
         "SuctionBlack": 0.6, "Mesh": 0.3, "PlasticBlack": 0.75}
LENS_COL = {"Red": (0.42, 0.012, 0.008), "Blue": (0.012, 0.05, 0.55), "White": (0.62, 0.63, 0.64), "Amber": (0.75, 0.24, 0.010), "Head": (0.62, 0.64, 0.66),
            "Tail": (0.42, 0.012, 0.008), "Work": (0.70, 0.68, 0.62), "Scene": (0.62, 0.64, 0.66), "Marker": (0.75, 0.24, 0.010), "Reverse": (0.62, 0.63, 0.64)}
FILM_COL = (0.115, 0.100, 0.082)            # what a wet road throws up
DUST_COL = (0.42, 0.400, 0.355)             # the collapse's limestone
GRIME = (0.030, 0.026, 0.021)
FOG = (0.755, 4.60, 0.327)                 # where breath fogs the visor (td_fire_stretcher.py's head, at its place in the bake, in the stretched space)


class G:
    """Small node-graph helper: links a socket, or sets the value."""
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
            sock.default_value = (*v, 1.0) if sock.type == 'RGBA' and len(v) == 3 else v

    def m(self, op, a, b=0.0, clamp=True):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def mul(self, *a):
        r = a[0]
        for b in a[1:]:
            r = self.m('MULTIPLY', r, b)
        return r

    def top(self, *a):
        r = a[0]
        for b in a[1:]:
            r = self.m('MAXIMUM', r, b)
        return r

    def rng(self, v, a, b, c=0.0, d=1.0, smooth=False):
        n = self.node("ShaderNodeMapRange", clamp=True, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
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

    def noise(self, vec, scale, detail=5.0, rough=0.55, dist=0.0):
        n = self.node("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]

    def stretch(self, vec, s, r=(0, 0, 0)):
        n = self.node("ShaderNodeMapping")
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = s
        n.inputs["Rotation"].default_value = r
        return n.outputs["Vector"]

    def spots(self, vec, scale, size, share):
        """Small irregular spots: a share of the cells of a Voronoi pattern, size of a cell across."""
        n = self.node("ShaderNodeTexVoronoi", feature='F1')
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        sep = self.node("ShaderNodeSeparateColor")
        self.put(sep.inputs[0], n.outputs["Color"])
        return self.mul(self.rng(n.outputs["Distance"], size, size * 0.75), self.m('LESS_THAN', sep.outputs[0], share))


def surface(name, vehicle=True):
    """The Blender material of one surface with all its wear; vehicle: road film by height and behind the wheels."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if name.startswith("M_Fire_"):
        if name.startswith("M_Fire_Tape"):
            t = nt.nodes.new("ShaderNodeTexImage")
            p = os.path.join(OUT, "T_Fire_Tape.png")
            if os.path.exists(p):
                t.image = bpy.data.images.load(p, check_existing=True)
                nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = 0.32
            return m
        if name == "M_Fire_Glass":
            b.inputs["Transmission Weight"].default_value = 1.0
            b.inputs["Roughness"].default_value = 0.0
            b.inputs["IOR"].default_value = 1.05
            b.inputs["Base Color"].default_value = (0.80, 0.85, 0.83, 1)
            b.inputs["Coat Weight"].default_value = 1.0
            return m
        c = LENS_COL[name[len("M_Fire_Lens"):]]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Roughness"].default_value = 0.12
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = float(os.environ.get("TD_FIRE_GLOW", "0.0"))
        return m
    col, rough, metal, kind, film, dust, edge = S[name]
    g = G(nt)
    P = g.node("ShaderNodeTexCoord").outputs["Object"]
    geo = g.node("ShaderNodeNewGeometry")
    sp, sn = g.node("ShaderNodeSeparateXYZ"), g.node("ShaderNodeSeparateXYZ")
    g.put(sp.inputs[0], P)
    g.put(sn.inputs[0], geo.outputs["Normal"])
    z, up = sp.outputs["Z"], sn.outputs["Z"]
    ao = g.node("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.045
    occ = ao.outputs["AO"]
    big, mid, fine = g.noise(P, 2.3, 6.0, 0.6), g.noise(P, 17.0, 8.0, 0.62), g.noise(P, 150.0, 4.0, 0.6)
    cav = g.mul(g.rng(occ, 0.30, 0.92, 1.0, 0.0), g.rng(mid, 0.28, 0.6, 0.45, 1.0))
    if edge > 0.0:
        ins = g.node("ShaderNodeAmbientOcclusion", samples=8, inside=True)
        ins.inputs["Distance"].default_value = 0.007
        ed = g.mul(g.rng(ins.outputs["AO"], 0.55, 0.96, 1.0, 0.0), g.rng(mid, 0.46, 0.64, 0.0, 1.0), min(1.0, edge))
        if edge > 1.0:
            ed = g.m('MULTIPLY', ed, edge)
    else:
        ed = 0.0
    runs = g.noise(g.stretch(P, (38.0, 38.0, 0.9)), 1.0, 4.0, 0.6)                    # what the rain draws down a side
    if vehicle:
        low = g.rng(z, 0.35, 1.55, 1.0, 0.0, True)
        low = g.m('POWER', low, 1.7)
        fans = []
        for xc in (FA - 0.62, RA - 0.62):                                           # thrown up behind the wheels
            d = g.node("ShaderNodeVectorMath", operation='DISTANCE')
            g.put(d.inputs[0], g.stretch(P, (0.62, 0.0, 1.0)))
            d.inputs[1].default_value = (xc * 0.62, 0.0, 0.55)
            fans.append(g.rng(d.outputs["Value"], 0.15, 0.85, 0.85, 0.0, True))
        back = g.mul(g.rng(sp.outputs["X"], BACK[0], BACK[1], 0.0, 0.36), g.rng(z, 0.6, 2.7, 1.0, 0.25))
        road = g.top(low, fans[0], fans[1], back, 0.10)
    else:
        road = g.rng(z, 0.0, 0.55, 0.75, 0.15, True)
    road = g.mul(road, g.rng(big, 0.30, 0.68, 0.45, 1.0), g.rng(runs, 0.30, 0.66, 0.35, 1.0), film)
    road = g.mul(road, 0.92)
    dst = g.mul(g.rng(up, 0.55, 0.95, 0.0, 1.0), g.rng(big, 0.35, 0.70, 0.15, 1.0), g.rng(mid, 0.25, 0.6, 0.5, 1.0), dust)
    dst = g.top(dst, g.mul(cav, dust, 0.35))

    if kind == "woodup":                                                            # the grain of an upright post
        P, kind = g.stretch(P, (1.0, 1.0, 1.0), (0.0, math.pi / 2, 0.0)), "wood"

    # the clean surface, broken up
    tint = g.rng(big, 0.3, 0.72, 0.88, 1.06)
    c = g.mixc(1.0, col, g.node("ShaderNodeCombineColor").outputs[0], 'MULTIPLY') if False else col
    v = g.node("ShaderNodeHueSaturation")
    g.put(v.inputs["Color"], c)
    g.put(v.inputs["Value"], tint)
    c = v.outputs["Color"]
    r = g.rng(mid, 0.25, 0.75, max(0.03, rough - 0.35 * rough), min(1.0, rough + 0.32 * rough))
    mt = metal
    h = 0.0                                                                          # relief for the normal, in millimetres
    if kind == "brushed":
        br = g.noise(g.stretch(P, (3.0, 3.0, 420.0)), 1.0, 3.0, 0.7)
        r = g.m('ADD', r, g.rng(br, 0.3, 0.7, -0.09, 0.09), clamp=False)
    if kind == "metal":                                                              # water spots and smears
        r = g.m('ADD', r, g.mul(g.rng(g.noise(P, 6.0, 7.0, 0.7), 0.45, 0.7), 0.16 if rough < 0.15 else 0.10))
    if kind == "handled":
        r = g.mixf(g.rng(mid, 0.35, 0.6), 0.14, 0.34)
        c = g.mixc(g.rng(g.noise(P, 60.0, 4.0), 0.5, 0.7, 0.0, 0.5), c, (0.32, 0.31, 0.30))
    if kind == "paint":
        # swirls and hairlines from the wash brush, dull patches; stone chips round the nose and along the sills
        hair = g.noise(g.stretch(P, (160.0, 160.0, 9.0), (0.5, 0.2, 0.0)), 1.0, 2.0, 0.5)
        r = g.m('ADD', r, g.mul(g.rng(hair, 0.60, 0.74), 0.16))
        nose = g.top(g.rng(sp.outputs["X"], 3.9, 4.2), g.rng(z, 1.05, 0.55), 0.12)
        wob = g.node("ShaderNodeVectorMath", operation='ADD')                       # no two chips alike: the pattern is pulled about
        g.put(wob.inputs[0], P)
        nv = g.node("ShaderNodeTexNoise")
        g.put(nv.inputs["Vector"], P)
        nv.inputs["Scale"].default_value = 70.0
        sc_ = g.node("ShaderNodeVectorMath", operation='SCALE')
        g.put(sc_.inputs[0], nv.outputs["Color"])
        sc_.inputs["Scale"].default_value = 0.022
        g.put(wob.inputs[1], sc_.outputs[0])
        W = wob.outputs[0]
        chip = g.mul(g.spots(W, 95.0, 0.30, 0.055), nose, g.rng(big, 0.42, 0.60))
        chip = g.top(chip, g.mul(g.spots(W, 210.0, 0.34, 0.06), nose, g.rng(mid, 0.45, 0.60)))
        chip2 = g.mul(g.spots(W, 31.0, 0.17, 0.035), g.rng(big, 0.5, 0.62), g.rng(z, 1.6, 0.8, 0.0, 1.0))
        bare = g.top(ed, chip, chip2)
        c = g.mixc(g.m('GREATER_THAN', bare, 0.22), c, (0.25, 0.235, 0.215))              # primer round the chip
        c = g.mixc(g.m('GREATER_THAN', bare, 0.50), c, (0.46, 0.46, 0.46))              # aluminium in its middle
        mt = g.m('GREATER_THAN', bare, 0.50)
        r = g.mixf(g.m('GREATER_THAN', bare, 0.22), r, 0.45)
        h = g.m('MULTIPLY', g.m('GREATER_THAN', bare, 0.22), -0.15, clamp=False)
    elif kind == "film":
        c = g.mixc(g.mul(ed, 0.7), c, (0.45, 0.42, 0.38))
        crz = g.node("ShaderNodeTexVoronoi", feature='DISTANCE_TO_EDGE')
        g.put(crz.inputs["Vector"], P)
        crz.inputs["Scale"].default_value = 70.0
        c = g.mixc(g.mul(g.rng(crz.outputs["Distance"], 0.03, 0.0), g.rng(big, 0.5, 0.65), 0.45), c, GRIME)
    elif kind == "blackworn":                                                        # paint over steel: rubbed through on the edges
        rust = g.mul(g.rng(g.noise(P, 26.0, 8.0, 0.7), 0.60, 0.70), 0.85)
        c = g.mixc(rust, c, (0.13, 0.050, 0.020))
        r = g.mixf(rust, r, 0.85)
        w = g.rng(ed, 0.25, 0.55)
        c = g.mixc(w, c, (0.42, 0.40, 0.38))
        mt = w
        r = g.mixf(w, r, 0.27)
    elif kind == "step":                                                             # soles: scuffed bright in the middle, dirt ground in
        a = g.noise(g.stretch(P, (9.0, 170.0, 60.0), (0, 0, 0.35)), 1.0, 2.0, 0.5)
        a2 = g.noise(g.stretch(P, (150.0, 10.0, 60.0), (0, 0, -0.25)), 1.0, 2.0, 0.5)
        sc = g.top(g.rng(a, 0.62, 0.72), g.rng(a2, 0.63, 0.73))
        r = g.mixf(g.mul(sc, 0.8), r, 0.20)
        boot = g.mul(g.rng(g.noise(P, 7.0, 6.0, 0.65), 0.46, 0.62), g.rng(up, 0.6, 0.9), 0.70)
        c = g.mixc(boot, c, (0.075, 0.066, 0.055))
        mt = g.mixf(boot, metal, 0.25)
        r = g.mixf(boot, r, 0.62)
    elif kind in ("cloth", "rope"):
        c = g.mixc(1.0, c, (0.86, 0.85, 0.84), 'MULTIPLY')
        wv = g.noise(P, 380.0 if kind == "cloth" else 260.0, 2.0)
        h = g.rng(wv, 0.3, 0.7, 0.0, 0.35)
        c = g.mixc(g.mul(g.rng(mid, 0.5, 0.72), 0.45), c, GRIME)
        c = g.mixc(g.mul(ed, 0.5), c, tuple(min(1.0, v_ * 1.5 + 0.05) for v_ in col))
    elif kind == "tarp":                                                            # coated cloth: the weave shows through, folds crack pale, water dries in rings
        wv = g.m('MULTIPLY', g.noise(g.stretch(P, (900.0, 60.0, 900.0)), 1.0, 1.0), g.noise(g.stretch(P, (60.0, 900.0, 900.0)), 1.0, 1.0))
        h = g.rng(wv, 0.12, 0.42, 0.0, 0.16)
        pt = geo.outputs["Pointiness"]
        fold = g.mul(g.top(g.rng(pt, 0.515, 0.560), g.mul(g.rng(pt, 0.485, 0.440), 0.6)), g.rng(mid, 0.30, 0.62, 0.35, 1.0))
        c = g.mixc(g.mul(fold, 0.55), c, tuple(min(1.0, v_ * 1.9 + 0.045) for v_ in col))
        ringy = g.noise(P, 5.0, 7.0, 0.62, 0.8)
        mark = g.mul(g.rng(ringy, 0.50, 0.53), g.rng(ringy, 0.565, 0.535))
        c = g.mixc(g.mul(mark, 0.45), c, tuple(v_ * 0.45 for v_ in col))
        c = g.mixc(g.mul(g.rng(g.noise(P, 9.0, 8.0, 0.68), 0.52, 0.70), 0.55), c, (0.070, 0.058, 0.044))
        sc_ = g.noise(g.stretch(P, (12.0, 190.0, 12.0), (0.0, 0.0, 0.6)), 1.0, 2.0, 0.5)
        c = g.mixc(g.mul(g.rng(sc_, 0.655, 0.72), 0.35), c, tuple(min(1.0, v_ * 2.2 + 0.05) for v_ in col))
        r = g.m('ADD', r, g.mul(fold, 0.18))
    elif kind == "wood":
        gr = g.noise(g.stretch(P, (26.0, 26.0, 26.0)), 1.0, 6.0, 0.7, 1.2)
        ring = g.noise(g.stretch(P, (7.0, 7.0, 95.0)), 1.0, 5.0, 0.6)
        c = g.mixc(g.rng(ring, 0.35, 0.65, 0.0, 0.75), c, (0.25, 0.155, 0.080))
        c = g.mixc(g.rng(gr, 0.55, 0.75, 0.0, 0.5), c, (0.10, 0.075, 0.052))
        h = g.rng(ring, 0.3, 0.7, 0.0, 0.5)
        stain = g.mul(g.rng(g.noise(P, 8.0, 7.0, 0.66, 0.6), 0.48, 0.66), 0.75)               # oil and wet, black rubber, bruises lighter than the skin
        c = g.mixc(stain, c, (0.055, 0.040, 0.028))
        rub = g.mul(g.rng(g.noise(g.stretch(P, (14.0, 60.0, 60.0), (0.3, 0.5, 0.2)), 1.0, 4.0, 0.6), 0.60, 0.70), 0.55)
        c = g.mixc(rub, c, (0.38, 0.27, 0.16))
        c = g.mixc(g.mul(ed, 0.75), c, (0.40, 0.29, 0.18))
        crack = g.noise(g.stretch(P, (2.2, 190.0, 190.0)), 1.0, 2.0, 0.4)
        crk = g.rng(crack, 0.685, 0.73)
        c = g.mixc(g.mul(crk, 0.8), c, (0.030, 0.021, 0.014))
        h = g.m('ADD', h, g.m('MULTIPLY', crk, -1.4, clamp=False), clamp=False)
        h = g.m('ADD', h, g.m('MULTIPLY', rub, -0.5, clamp=False), clamp=False)
    elif kind == "spatter":                                                         # two-tone spatter paint, as compartments are
        c = g.mixc(g.spots(P, 300.0, 0.42, 0.40), c, (0.11, 0.11, 0.11))
        c = g.mixc(g.spots(g.stretch(P, (1.0, 1.0, 1.0), (0.4, 0.2, 0.9)), 260.0, 0.40, 0.28), c, (0.52, 0.52, 0.50))
        w = g.rng(ed, 0.35, 0.6)
        c = g.mixc(w, c, (0.50, 0.50, 0.50))
        mt = w
        h = g.m('MULTIPLY', g.spots(P, 300.0, 0.42, 0.40), 0.20)
    elif kind == "galv":                                                            # hot-dip zinc: spangle, white bloom, a little rust where it is cut
        sp_ = g.node("ShaderNodeTexVoronoi", feature='F1')
        g.put(sp_.inputs["Vector"], P)
        sp_.inputs["Scale"].default_value = 95.0
        sc3 = g.node("ShaderNodeSeparateColor")
        g.put(sc3.inputs[0], sp_.outputs["Color"])
        c = g.mixc(g.rng(sc3.outputs[0], 0.0, 1.0, 0.0, 0.40), c, (0.30, 0.31, 0.33))
        r = g.m('ADD', r, g.rng(sc3.outputs[1], 0.0, 1.0, -0.08, 0.10), clamp=False)
        bloom = g.mul(g.rng(g.noise(P, 11.0, 7.0, 0.65), 0.54, 0.72), 0.7)
        c = g.mixc(bloom, c, (0.55, 0.56, 0.56))
        mt = g.mixf(bloom, metal, 0.35)
        r = g.mixf(bloom, r, 0.75)
        rust = g.mul(g.rng(g.noise(P, 33.0, 8.0, 0.7), 0.64, 0.72), g.rng(cav, 0.0, 0.5, 0.25, 1.0))
        c = g.mixc(rust, c, (0.17, 0.065, 0.025))
        mt = g.mixf(rust, mt, 0.0)
    elif kind == "rust":                                                             # cast iron and plate that never saw paint again: brown scale, orange where water stands, oil
        n1, n2, n3 = g.noise(P, 34.0, 9.0, 0.68), g.noise(P, 230.0, 6.0, 0.65), g.noise(P, 9.0, 6.0, 0.6)
        c = g.mixc(g.rng(n1, 0.36, 0.62), (0.027, 0.017, 0.013), c)
        c = g.mixc(g.mul(g.rng(n2, 0.50, 0.64), g.rng(n3, 0.40, 0.60), 0.85), c, (0.190, 0.074, 0.026))
        oil = g.mul(g.rng(n3, 0.47, 0.36), g.rng(n1, 0.35, 0.60, 0.35, 1.0))
        c = g.mixc(g.mul(oil, 0.8), c, (0.013, 0.011, 0.010))
        r = g.mixf(g.mul(oil, 0.8), g.rng(n2, 0.3, 0.7, rough - 0.06, 0.97), 0.55)
        w = g.mul(g.rng(ed, 0.45, 0.80), 0.7)                                        # where hands and hammers have been
        c = g.mixc(w, c, (0.200, 0.185, 0.170))
        mt = w
        r = g.mixf(w, r, 0.42)
        h = g.m('ADD', g.rng(n2, 0.30, 0.70, 0.0, 0.32), g.rng(n1, 0.30, 0.70, 0.0, 0.45), clamp=False)
    elif kind == "tyre":
        c = g.mixc(g.rng(mid, 0.4, 0.7, 0.0, 0.6), c, (0.050, 0.045, 0.040))
        h = g.rng(fine, 0.3, 0.7, 0.0, 0.30)
    elif kind == "scuffed":                                                         # moulded plastic dragged over rock and concrete for years
        ln = g.noise(g.stretch(P, (5.0, 95.0, 95.0), (0.10, 0.07, 0.06)), 1.0, 3.0, 0.6)
        l2 = g.noise(g.stretch(P, (11.0, 260.0, 260.0), (-0.12, 0.16, -0.10)), 1.0, 2.0, 0.5)
        l3 = g.noise(g.stretch(P, (170.0, 16.0, 16.0), (0.0, 0.3, 0.2)), 1.0, 2.0, 0.5)
        worn = g.rng(big, 0.36, 0.60, 0.25, 1.0)
        sc = g.mul(g.top(g.rng(ln, 0.60, 0.72), g.mul(g.rng(l2, 0.60, 0.70), 0.85), g.mul(g.rng(l3, 0.66, 0.76), 0.6)), worn)
        c = g.mixc(g.rng(big, 0.35, 0.7, 0.0, 0.30), c, (0.66, 0.235, 0.060))              # bleached by the sun in patches
        c = g.mixc(g.mul(sc, 0.62), c, (0.74, 0.44, 0.27))
        c = g.mixc(g.mul(ed, 0.8), c, (0.78, 0.50, 0.33))
        r = g.mixf(sc, r, 0.74)
        h = g.m('ADD', g.m('MULTIPLY', sc, -0.22, clamp=False), g.rng(fine, 0.3, 0.7, 0.0, 0.10), clamp=False)
    elif kind == "wool":                                                            # felted cloth: flecks, a coarse nap
        fl_ = g.noise(P, 520.0, 2.0)
        c = g.mixc(g.rng(fl_, 0.42, 0.66, 0.0, 0.40), c, tuple(min(1.0, v_ * 2.0 + 0.05) for v_ in col))
        c = g.mixc(g.mul(g.rng(mid, 0.5, 0.72), 0.40), c, GRIME)
        h = g.m('ADD', g.rng(g.noise(P, 330.0, 3.0), 0.3, 0.7, 0.0, 0.9), g.rng(g.noise(P, 90.0, 3.0), 0.3, 0.7, 0.0, 0.5), clamp=False)
    elif kind == "foil":                                                            # a metallised film: fine crushing between the big folds, scratches in the coating
        def facets(scale, seed):
            n_ = g.node("ShaderNodeTexVoronoi", feature='F1', distance='MANHATTAN')
            g.put(n_.inputs["Vector"], g.stretch(P, (1.0, 1.0, 1.0), (0.3 * seed, 0.2, 0.7 * seed)))
            n_.inputs["Scale"].default_value = scale
            return n_.outputs["Distance"]
        h = g.m('ADD', g.m('MULTIPLY', facets(34.0, 1.0), 3.4, clamp=False), g.m('MULTIPLY', facets(88.0, 2.0), 1.1, clamp=False), clamp=False)
        h = g.m('ADD', h, g.m('MULTIPLY', facets(210.0, 3.0), 0.35, clamp=False), clamp=False)
        r = g.m('ADD', g.rng(mid, 0.25, 0.75, rough * 0.65, rough * 1.5), g.mul(g.rng(g.noise(P, 40.0, 5.0), 0.55, 0.7), 0.16))
        c = g.mixc(g.rng(big, 0.35, 0.7, 0.0, 0.18), c, tuple(v_ * 0.72 for v_ in col))
    elif kind == "visor":                                                           # smoked polycarbonate, fogged inside where she breathes, scratched
        q_ = g.node("ShaderNodeVectorMath", operation='DISTANCE')
        g.put(q_.inputs[0], g.stretch(P, (1.0, 1.15, 0.6)))
        q_.inputs[1].default_value = FOG
        fog = g.mul(g.rng(g.m('ADD', q_.outputs["Value"], g.rng(mid, 0.3, 0.7, -0.012, 0.012), clamp=False), 0.066, 0.018), 0.85)
        c = g.mixc(fog, c, (0.23, 0.245, 0.255))
        r = g.mixf(fog, g.rng(g.noise(P, 30.0, 6.0), 0.4, 0.7, rough, 0.14), 0.42)
        hr = g.noise(g.stretch(P, (150.0, 12.0, 90.0), (0.2, 0.1, 0.4)), 1.0, 2.0, 0.5)
        r = g.m('ADD', r, g.mul(g.rng(hr, 0.64, 0.72), 0.25))
        h = g.rng(g.noise(P, 700.0, 1.0), 0.62, 0.68, 0.0, 0.10)
    elif kind == "skin":                                                            # cold hands: pale, red over the joints, blue where a vein runs; dust in the creases
        c = g.mixc(g.rng(g.noise(P, 55.0, 4.0), 0.42, 0.66, 0.0, 0.55), c, (0.52, 0.205, 0.155))
        c = g.mixc(g.rng(g.noise(g.stretch(P, (1.0, 1.0, 1.0), (0.2, 0.4, 0.1)), 95.0, 3.0, 0.5, 1.5), 0.56, 0.66, 0.0, 0.22), c, (0.30, 0.235, 0.235))
        c = g.mixc(g.mul(g.rng(cav, 0.15, 0.8), 0.55), c, (0.27, 0.105, 0.070))
        c = g.mixc(g.mul(g.rng(g.noise(P, 24.0, 6.0, 0.7), 0.52, 0.68), 0.42), c, (0.30, 0.265, 0.225))
        r = g.rng(mid, 0.3, 0.7, 0.40, 0.58)
        ln = g.node("ShaderNodeTexVoronoi", feature='DISTANCE_TO_EDGE')
        g.put(ln.inputs["Vector"], P)
        ln.inputs["Scale"].default_value = 620.0
        h = g.rng(ln.outputs["Distance"], 0.0, 0.12, 0.0, 0.10) if name == "Skin" else 0.0
    elif kind == "hair":
        st_ = g.noise(g.stretch(P, (24.0, 900.0, 500.0)), 1.0, 2.0)
        c = g.mixc(g.rng(st_, 0.35, 0.7, 0.0, 0.8), c, (0.115, 0.055, 0.026))
        h = g.rng(st_, 0.3, 0.7, 0.0, 0.8)
        r = g.rng(st_, 0.3, 0.7, 0.34, 0.55)
    elif kind == "endgrain":
        rg_ = g.node("ShaderNodeTexWave", wave_type='RINGS', rings_direction='X')
        g.put(rg_.inputs["Vector"], g.stretch(P, (1.0, 1.0, 1.0)))
        rg_.inputs["Scale"].default_value = 62.0
        rg_.inputs["Distortion"].default_value = 3.2
        rg_.inputs["Detail Scale"].default_value = 1.4
        c = g.mixc(g.rng(rg_.outputs["Fac"], 0.35, 0.75, 0.0, 0.65), c, (0.085, 0.052, 0.030))
        ray = g.noise(g.stretch(P, (40.0, 420.0, 60.0)), 1.0, 2.0)
        c = g.mixc(g.rng(ray, 0.62, 0.72, 0.0, 0.7), c, (0.028, 0.019, 0.013))
        h = g.m('MULTIPLY', g.rng(ray, 0.58, 0.72), -1.2, clamp=False)
    elif kind == "vinyl":                                                           # a bus floor: flecks in it, worn dull where everybody walks
        fl_ = g.noise(P, 240.0, 1.0)
        c = g.mixc(g.rng(fl_, 0.60, 0.66, 0.0, 0.8), c, (0.24, 0.25, 0.26))
        c = g.mixc(g.rng(g.noise(P, 205.0, 1.0), 0.62, 0.68, 0.0, 0.7), c, (0.20, 0.13, 0.05))
        walk = g.mul(g.rng(g.m('ABSOLUTE', sp.outputs["Y"], clamp=False), 0.16, 0.46, 1.0, 0.0, True), g.rng(big, 0.3, 0.7, 0.4, 1.0))
        c = g.mixc(g.mul(walk, 0.35), c, (0.115, 0.108, 0.098))
        r = g.mixf(g.mul(walk, 0.8), r, 0.66)
        h = g.rng(fine, 0.3, 0.7, 0.0, 0.22)
    elif kind == "moquette":                                                        # bus moquette: a cut pile with a woven pattern that hides everything
        q = g.node("ShaderNodeVectorMath", operation='ADD')
        g.put(q.inputs[0], P)
        q.inputs[1].default_value = (0.013, 0.007, 0.0)
        cc_ = c
        for (sx, sz, ox, oz), ink, lo, hi in (((9.0, 9.0, 0.0, 0.0), (0.010, 0.030, 0.090), 0.0, 0.42), ((18.0, 9.0, 0.25, 0.5), (0.42, 0.20, 0.030), 0.0, 0.10), ((18.0, 18.0, 0.5, 0.0), (0.36, 0.33, 0.25), 0.0, 0.06)):
            s2 = g.node("ShaderNodeSeparateXYZ")
            g.put(s2.inputs[0], q.outputs[0])
            u = g.m('ADD', s2.outputs["Y"], 0.0, clamp=False)
            v2 = g.m('ADD', s2.outputs["X"], s2.outputs["Z"], clamp=False)
            fu = g.m('FRACT', g.m('ADD', g.m('MULTIPLY', u, sx, clamp=False), ox, clamp=False), clamp=False)
            fv = g.m('FRACT', g.m('ADD', g.m('MULTIPLY', v2, sz, clamp=False), oz, clamp=False), clamp=False)
            bar = g.mul(g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', fu, 0.5, clamp=False), clamp=False), 0.30), g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', fv, 0.5, clamp=False), clamp=False), hi))
            cc_ = g.mixc(g.mul(bar, 0.92), cc_, ink)
        c = cc_
        pile = g.noise(P, 900.0, 2.0)
        c = g.mixc(g.rng(pile, 0.35, 0.65, 0.30, 0.0), c, (0.012, 0.010, 0.012))
        c = g.mixc(g.mul(g.rng(big, 0.48, 0.70), 0.42), c, (0.055, 0.045, 0.040))
        h = g.rng(pile, 0.3, 0.7, 0.0, 0.45)
    elif kind in ("plastic", "rubber", "flat"):
        c = g.mixc(g.mul(ed, 0.65), c, tuple(min(1.0, v_ * 1.7 + 0.035) for v_ in col))
        r = g.mixf(g.mul(ed, 0.6), r, max(0.25, rough - 0.12))
        h = g.rng(fine, 0.3, 0.7, 0.0, 0.10 if kind == "plastic" else 0.0)

    # over it all: grime in the creases, road film, limestone dust
    c = g.mixc(g.mul(cav, 0.80), c, GRIME)
    r = g.mixf(g.mul(cav, 0.80), r, 0.72)
    fl = g.rng(road, 0.05, 0.75, 0.0, 0.90)
    c = g.mixc(g.mul(fl, 0.80 if metal < 0.5 else 0.72), c, FILM_COL)
    r = g.mixf(g.mul(fl, 0.95), r, 0.66)
    mt = g.mixf(g.m('MAXIMUM', g.mul(fl, 0.85), g.mul(cav, 0.8)), mt, 0.0)
    if kind == "handled":
        dst = g.mul(dst, 0.4)
    c = g.mixc(g.mul(dst, 0.75), c, DUST_COL)
    r = g.mixf(g.mul(dst, 0.85), r, 0.88)
    mt = g.mixf(g.mul(dst, 0.80), mt, 0.0)
    g.put(b.inputs["Base Color"], c)
    g.put(b.inputs["Roughness"], r)
    g.put(b.inputs["Metallic"], mt)
    bev = g.node("ShaderNodeBevel", samples=6)
    bev.inputs["Radius"].default_value = 0.0022
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.001
    g.put(bump.inputs["Height"], h if not isinstance(h, float) else g.rng(fine, 0.3, 0.7, 0.0, 0.03))
    g.put(bump.inputs["Normal"], bev.outputs["Normal"])
    g.put(b.inputs["Normal"], bump.outputs["Normal"])
    # two emission shaders for the bakes: the colour, and occlusion + roughness + metallic together
    wide = g.node("ShaderNodeAmbientOcclusion", samples=12)
    wide.inputs["Distance"].default_value = 0.16
    e1, e2 = g.node("ShaderNodeEmission", name="BakeBC"), g.node("ShaderNodeEmission", name="BakeORM")
    g.put(e1.inputs["Color"], b.inputs["Base Color"].links[0].from_socket)
    cc = g.node("ShaderNodeCombineColor")
    g.put(cc.inputs[0], g.rng(wide.outputs["AO"], 0.0, 1.0, 0.35, 1.0))
    for i, s in ((1, "Roughness"), (2, "Metallic")):
        lk = b.inputs[s].links
        g.put(cc.inputs[i], lk[0].from_socket if lk else b.inputs[s].default_value)
    g.put(e2.inputs["Color"], cc.outputs[0])
    return m


def output(m, which):
    """What the material sends to its output: the finished shader, or one of the bakes."""
    nt = m.node_tree
    o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = nt.nodes.get(which) if which else next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if src is not None:
        nt.links.new(src.outputs[0], o.inputs["Surface"])


# ------------------------------------------------------------------ unwrapping
def sight(obs, drop=(), low=0.03):
    """Looks out from every face in some thirty directions: a face from which nothing further than 1.2 m can be seen is hidden
    (the insides of a hose load, the backs of panels). Its texel weight goes down to low, or, if its surface is in drop, the
    face is deleted. Eyes are never below knee height, so looking steeply down does not count. Returns what went."""
    from mathutils.bvhtree import BVHTree
    vs, fs, base = [], [], 0
    for o in obs:
        me = o.data
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        t = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", t)
        vs.append(co.reshape(-1, 3))
        fs.append(t.reshape(-1, 3) + base)
        base += len(me.vertices)
    tree = BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(fs).tolist(), all_triangles=True)
    dirs = []
    for i in range(44):                                              # an even spread of directions, without the steep downward ones
        z = 1 - (i + 0.5) / 22.0
        if z > -0.32:
            a = i * 2.39996
            q = math.sqrt(max(0.0, 1 - z * z))
            dirs.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    gone = {}
    for o in obs:
        me = o.data
        n = len(me.polygons)
        td = np.empty(n, dtype=np.float32)
        me.attributes["td"].data.foreach_get("value", td)
        dead = []
        names = [m.name for m in me.materials]
        vv = me.vertices
        for i, p in enumerate(me.polygons):
            nr = p.normal
            nm = names[p.material_index]
            c = p.center
            pts = [c]
            if p.area > 0.002:
                pts += [c.lerp(vv[k].co, 0.7) for k in p.vertices]
            seen = False
            for q in pts:
                s = q + nr * 0.0012
                for d in dirs:
                    if nr.dot(d) > 0.10 and tree.ray_cast(s, d, 1.2)[0] is None:
                        seen = True
                        break
                if seen:
                    break
            if not seen:
                td[i] *= low
                if nm.startswith(tuple(drop)) and drop:
                    dead.append(i)
        me.attributes["td"].data.foreach_set("value", td)
        if dead:
            bm = L.bmesh.new()
            bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            L.bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES')
            bm.to_mesh(me)
            bm.free()
        gone[o.name] = [int((td < 0.0301).sum()), len(dead)]
    return gone


def unwrap(ob, size, shape='CONCAVE'):
    """Smart projection, then the islands scaled by their texel weight and packed again."""
    me = ob.data
    L.select([ob])
    me.uv_layers.active = me.uv_layers["UVMap"]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.05, island_margin=0.0, area_weight=0.0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    n = len(me.loops)
    uv = np.empty(n * 2, dtype=np.float32)
    lay = me.uv_layers["UVMap"].data
    lay.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    td = np.empty(len(me.polygons), dtype=np.float32)
    me.attributes["td"].data.foreach_get("value", td)
    # islands: triangles that share an edge with the same UVs on both its ends
    vi = np.empty(n, dtype=np.int64)
    me.loops.foreach_get("vertex_index", vi)
    f = n // 3
    q = np.round(uv * 262144).astype(np.int64)
    key = (vi << 40) ^ (q[:, 0] << 20) ^ q[:, 1]
    _, cid = np.unique(key, return_inverse=True)
    cid = cid.reshape(f, 3)
    parent = np.arange(f)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    edges = {}
    for t in range(f):
        a, b, c = cid[t]
        for e in ((a, b), (b, c), (c, a)):
            k = (e[0], e[1]) if e[0] < e[1] else (e[1], e[0])
            o = edges.get(k)
            if o is None:
                edges[k] = t
            else:
                x, y = find(o), find(t)
                if x != y:
                    parent[x] = y
    root = np.array([find(t) for t in range(f)])
    _, isl = np.unique(root, return_inverse=True)
    k = isl.max() + 1
    lisl = isl.repeat(3)
    cnt = np.bincount(lisl, minlength=k)
    ctr = np.stack([np.bincount(lisl, uv[:, i], minlength=k) / cnt for i in (0, 1)], 1)
    w = np.sqrt(np.maximum(np.bincount(isl, td, minlength=k) / np.bincount(isl, minlength=k), 0.02))
    uv = ctr[lisl] + (uv - ctr[lisl]) * w[lisl][:, None]
    lay.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY' if shape == 'CONCAVE' else 'AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=2.5 / size, shape_method=shape)
    bpy.ops.object.mode_set(mode='OBJECT')
    lay = me.uv_layers["UVMap"].data
    uv = np.empty(n * 2, dtype=np.float32)
    lay.foreach_get("uv", uv)
    t = uv.reshape(f, 3, 2)
    a2 = np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])) / 2
    ar = np.empty(f, dtype=np.float32)
    me.polygons.foreach_get("area", ar)
    big = td >= 0.99
    return {"islands": int(k), "fill": round(float(a2.sum()), 3), "area_m2": round(float(ar.sum()), 1),
            "px_per_cm": round(float(np.sqrt(a2[big].sum() / max(ar[big].sum(), 1e-6)) * size / 100.0), 2)}


# ------------------------------------------------------------------ baking
def gpu():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                return kind
        except TypeError:
            continue
    return "CPU"


def pixels(img):
    a = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def save(path, data, srgb=False):
    h, w = data.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    img.filepath_raw = path
    img.file_format = 'PNG'
    d = np.clip(data, 0.0, 1.0)
    if srgb:
        d = np.where(d <= 0.0031308, d * 12.92, 1.055 * np.power(d, 1.0 / 2.4) - 0.055).astype(np.float32)
    d[..., 3] = 1.0
    img.pixels.foreach_set(d.ravel())
    img.save()
    bpy.data.images.remove(img)
    return float(d[..., :3].mean())


def bake_set(ob, name, size, samples):
    out = {}
    mats = [m for m in ob.data.materials if m]
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    L.select([ob])
    ob.data.uv_layers.active = ob.data.uv_layers["UVMap"]
    for tag, which, kind in (("BC", "BakeBC", 'EMIT'), ("ORM", "BakeORM", 'EMIT'), ("N", None, 'NORMAL')):
        t = time.time()
        img = bpy.data.images.new("bake", size, size, alpha=False, float_buffer=True)
        img.colorspace_settings.name = 'Non-Color'
        for m in mats:
            output(m, which)
            nt = m.node_tree
            n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
            n.name = "BakeTarget"
            n.image = img
            for x in nt.nodes:
                x.select = False
            n.select = True
            nt.nodes.active = n
        kw = {"normal_space": 'TANGENT'} if kind == 'NORMAL' else {}
        bpy.ops.object.bake(type=kind, margin=6, margin_type='EXTEND', use_clear=True, **kw)
        p = os.path.join(OUT, "T_Fire_%s_%s.png" % (name, tag))
        out[tag] = [round(save(p, pixels(img), srgb=tag == "BC"), 3), round(time.time() - t, 1)]
        for m in mats:
            m.node_tree.nodes["BakeTarget"].image = None
            output(m, None)
        bpy.data.images.remove(img)
    return out


# ------------------------------------------------------------------ looking at it
VIEWS = {"f34": ((10.2, 5.2, 2.2), (0.6, 0, 1.35), 40), "r34": ((-10.4, 5.0, 2.4), (-0.6, 0, 1.35), 40), "f34r": ((9.6, -6.2, 1.9), (0.6, 0, 1.35), 40),
         "left": ((0, 15.5, 1.7), (0, 0, 1.55), 0), "right": ((0, -15.5, 1.7), (0, 0, 1.55), 0),
         "pump": ((0.35, 3.0, 1.55), (0.34, 1.2, 1.42), 35), "pump2": ((0.75, 2.0, 1.75), (0.30, 1.2, 1.65), 35), "wheel": ((3.6, 3.2, 0.9), (2.5, 1.1, 0.55), 45),
         "rwheel": ((-2.2, 3.2, 0.9), (-3.1, 1.1, 0.55), 45), "tow": ((5.7, 1.1, 0.75), (4.85, 0.43, 0.43), 45), "rtow": ((-5.7, 1.2, 0.85), (-4.8, 0.45, 0.45), 40),
         "comp": ((-1.75, 3.0, 1.6), (-1.91, 1.2, 1.42), 32), "comp2": ((-0.7, -3.0, 1.4), (-0.84, -1.2, 1.18), 32), "cabf": ((7.0, 1.2, 1.9), (4.2, 0, 1.45), 38),
         "door": ((4.6, 3.6, 1.75), (3.2, 1.2, 1.45), 35), "top": ((3.5, 5.5, 6.0), (-1.0, 0, 2.3), 35), "rear2": ((-6.6, 1.4, 1.75), (-4.4, 0.35, 1.35), 32),
         "bump": ((6.0, 1.5, 1.55), (4.55, 0.2, 0.75), 35), "ptop": ((-2.6, 3.2, 3.6), (0.2, 0, 2.4), 35), "hose": ((-6.8, 0.6, 3.4), (-3.0, -0.1, 2.2), 35),
         "eye30": ((5.12, 0.62, 0.62), (4.87, 0.43, 0.43), 35), "panel30": ((0.62, 1.62, 1.72), (0.45, 1.23, 1.66), 30), "step30": ((3.9, 1.75, 0.85), (3.6, 1.2, 0.45), 32),
         "cab30": ((3.75, 1.9, 1.5), (3.35, 1.2, 1.3), 35), "roof": ((6.2, 2.6, 5.4), (3.0, 0, 2.7), 40), "chock": ((-1.6, 2.7, 0.8), (-3.05, 1.1, 0.25), 45),
         "seat": ((4.9, 1.7, 2.15), (2.6, 0.2, 1.75), 32), "rear30": ((-5.35, 1.15, 1.55), (-4.45, 0.92, 1.30), 35), "bar": ((5.2, 1.3, 3.25), (3.9, 0.45, 2.83), 42),
         "ladder": ((-1.4, -2.7, 2.15), (-2.3, -1.1, 2.0), 35), "compn": ((-1.88, 2.25, 1.62), (-1.91, 1.1, 1.42), 26), "comp2n": ((-0.80, -2.15, 1.35), (-0.84, -1.1, 1.15), 28),
         "nose30": ((5.35, 1.55, 1.35), (4.35, 0.85, 1.05), 35)}


def studio(res=(960, 540), samples=48):
    sc = bpy.context.scene
    dev = gpu()
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 6
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    sc.render.use_persistent_data = True
    me = bpy.data.meshes.new("Road")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    gr = bpy.data.objects.new("Road", me)
    sc.collection.objects.link(gr)
    gm = bpy.data.materials.new("Road")
    b = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.075, 0.075, 0.078, 1), 0.55
    me.materials.append(gm)
    wd = bpy.data.worlds.new("Sky")
    sc.world = wd
    nt = wd.node_tree
    g = G(nt)
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sp = g.node("ShaderNodeSeparateXYZ")
    g.put(sp.inputs[0], g.node("ShaderNodeTexCoord").outputs["Generated"])
    cr = g.node("ShaderNodeValToRGB")
    g.put(cr.inputs[0], sp.outputs[2])
    e = cr.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.05, 0.05, 0.05, 1)
    e[1].position, e[1].color = 1.0, (0.5, 0.62, 0.82, 1)
    for p, c in ((0.02, (0.10, 0.10, 0.10, 1)), (0.09, (0.72, 0.76, 0.80, 1))):
        q = e.new(p)
        q.color = c
    g.put(bg.inputs[0], cr.outputs[0])
    bg.inputs[1].default_value = 0.8
    sl = bpy.data.lights.new("Sun", 'SUN')
    sl.energy, sl.angle = 3.0, 0.03
    so = bpy.data.objects.new("Sun", sl)
    so.rotation_euler = (math.radians(48), 0, math.radians(145))
    sc.collection.objects.link(so)
    return dev


def shoot(prefix, views, table):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("Cam")
    cd.clip_start = 0.02
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(os.path.dirname(prefix), exist_ok=True)
    for v in views:
        loc, tgt, lens = table[v]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cd.type = 'PERSP' if lens else 'ORTHO'
        if lens:
            cd.lens = lens
        cd.ortho_scale = 10.6
        sc.render.filepath = "%s_%s.png" % (prefix, v)
        bpy.ops.render.render(write_still=True)


def baked_material(name, folder=OUT):
    """The game's material, near enough, for looking at the result in Blender."""
    m = bpy.data.materials.new(name)
    g = G(m.node_tree)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    base = "Metal" if name == "M_Fire_Tread" else name[len("M_Fire_"):]
    def tex(tag):
        n = g.node("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(folder, "T_Fire_%s_%s.png" % (base, tag)), check_existing=True)
        if tag != "BC":
            n.image.colorspace_settings.name = 'Non-Color'
        return n.outputs["Color"]
    g.put(b.inputs["Base Color"], tex("BC"))
    s = g.node("ShaderNodeSeparateColor")
    g.put(s.inputs[0], tex("ORM"))
    g.put(b.inputs["Roughness"], s.outputs[1])
    g.put(b.inputs["Metallic"], s.outputs[2])
    n = g.node("ShaderNodeNormalMap")
    n.uv_map = "UVMap"
    g.put(n.inputs["Color"], tex("N"))
    g.put(b.inputs["Normal"], n.outputs[0])
    return m


def arg(argv, k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


def main(argv):
    what = argv[0]
    t0 = time.time()
    rep = {"what": what}
    if what == "engine":
        import td_fire_engine as E
        table, vehicle = VIEWS, True
    else:
        if what == "hero":
            import td_fire_stretcher as E
        elif what in ("site", "bay", "gb", "looters", "dalton", "court", "scrap", "bus41", "haul"):
            E = __import__("td_fire_" + what)
            S.update(E.SURF)
            globals().update(getattr(E, "PLACE", {}))
        else:
            import td_fire_kit as E
        table, vehicle = E.VIEWS, getattr(E, "VEHICLE", False)
    L.clear()
    views = [v for v in arg(argv, "--views", "").split(",") if v]
    if "--check" in argv:                                          # the exported files, as the game gets them
        for f in E.FBX:
            bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, f + ".fbx"))
        for o in list(bpy.data.objects):
            if o.name.startswith("UCX_"):
                bpy.data.objects.remove(o)
        E.arrange(bpy.data.objects)
        for m in list(bpy.data.materials):
            nm = m.name.split(".")[0]
            if nm.startswith("M_Fire_"):
                m.name = "old_" + m.name
                m.user_remap(surface(nm) if nm.startswith(("M_Fire_Lens", "M_Fire_Glass", "M_Fire_Tape")) else baked_material(nm))
        rep["device"] = studio(samples=int(arg(argv, "--samples", "48")))
        shoot(os.path.join(L.ROOT, arg(argv, "--check")), views, table)
        print("@@JSON@@" + json.dumps(rep))
        return
    kits, rep["parts"] = E.kits()
    obs = {}
    for name, K in kits:
        split = lambda s, f: s if not f.startswith("M_Fire_") else "Lens"
        for key, ob in K.objects(name, lambda n: surface(n, vehicle), split).items():
            obs.setdefault(key, []).append((name, L.finish(ob)))
    for v in obs.values():
        for _, o in v:
            L.weighted(o)
    rep["tris"] = {"%s/%s" % (n, k): L.tris(o) for k, v in obs.items() for n, o in v}
    rep["build_s"] = round(time.time() - t0, 1)
    if "--look" in argv:
        E.arrange([o for v in obs.values() for _, o in v])
        for v in obs.values():                                     # as in the bake: moved in the mesh itself, so the wear is worked out where it stands
            for _, o in v:
                o.data.transform(o.matrix_basis.copy())
                o.matrix_basis = L.Matrix.Identity(4)
        rep["device"] = studio(samples=int(arg(argv, "--samples", "48")))
        shoot(os.path.join(L.ROOT, arg(argv, "--look")), views, table)
        rep["s"] = round(time.time() - t0, 1)
        print("@@JSON@@" + json.dumps(rep))
        return
    os.makedirs(OUT, exist_ok=True)
    only = arg(argv, "--sets")
    only = only.split(",") if only else None
    sizes = E.SIZES
    # one object per texture set while it unwraps and bakes, each mesh's faces marked so they part again afterwards; a mesh that lies
    # or leans in the level bakes that way (E.POSE), so that dust and dirt come where they should, and is turned back for the export
    joined, pose = {}, getattr(E, "POSE", {})
    for key, lst in obs.items():
        for n, o in lst:
            o.data.transform(L.Matrix.Translation(E.OFFSET.get(n, (0, 0, 0))) @ pose.get(n, L.Matrix.Identity(4)))
            a = o.data.attributes.new("part", 'INT', 'FACE')
            a.data.foreach_set("value", [E.MESHES.index(n)] * len(o.data.polygons))
        L.select([o for _, o in lst])
        if len(lst) > 1:
            bpy.ops.object.join()
        joined[key] = bpy.context.view_layer.objects.active
    for key, ob in joined.items():
        me = ob.data
        mul = np.array([SPACE.get(m.name, 1.0) for m in me.materials], dtype=np.float32)
        mi, td = np.empty(len(me.polygons), dtype=np.int32), np.empty(len(me.polygons), dtype=np.float32)
        me.polygons.foreach_get("material_index", mi)
        me.attributes["td"].data.foreach_get("value", td)
        me.attributes["td"].data.foreach_set("value", td * mul[mi])
    rep["hidden"] = sight([o for k, o in joined.items() if k != "Lens"], E.DROP)
    rep["sight_s"] = round(time.time() - t0, 1)
    rep["uv"] = {}
    for key, ob in joined.items():
        if key != "Lens":
            t1 = time.time()
            rep["uv"][key] = unwrap(ob, sizes[key])
            rep["uv"][key]["s"] = round(time.time() - t1, 1)
    rep["uv_s"] = round(time.time() - t0, 1)
    if "--mesh" not in argv:
        rep["device"] = gpu()
        rep["bake"] = {}
        bpy.context.scene.render.bake.use_selected_to_active = False
        for key, ob in joined.items():
            if key == "Lens" or (only and key not in only):
                continue
            hide = [o for o in joined.values() if o is not ob] if not E.TOGETHER else []
            for o in hide:
                o.hide_render = True
            rep["bake"][key] = bake_set(ob, key, sizes[key], int(arg(argv, "--samples", "20")))
            for o in hide:
                o.hide_render = False
    if only and "--mesh" not in argv:
        rep["s"] = round(time.time() - t0, 1)
        print("@@JSON@@" + json.dumps(rep))
        return
    # the game's slots: one baked material per set, the diamond plate its own
    game = {}
    def slot(nm, key):
        nm = nm if nm.startswith("M_Fire_") else ("M_Fire_Tread" if nm == "Tread" else "M_Fire_" + key)
        return game.setdefault(nm, bpy.data.materials.get(nm) or bpy.data.materials.new(nm))
    for key, ob in joined.items():
        me = ob.data
        new = [slot(m.name, key) for m in me.materials]
        names = []
        idx = []
        for m in new:
            if m.name not in names:
                names.append(m.name)
            idx.append(names.index(m.name))
        mi = np.empty(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("material_index", mi)
        mi = np.array(idx, dtype=np.int32)[mi]
        me.materials.clear()
        for nm in names:
            me.materials.append(game[nm])
        me.polygons.foreach_set("material_index", mi)
    L.select(list(joined.values()))
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.data.attributes.remove(whole.data.attributes["td"])
    parts = {}
    for i, name in enumerate(E.MESHES):
        me = whole.data.copy()
        bm = L.bmesh.new()
        bm.from_mesh(me)
        ly = bm.faces.layers.int["part"]
        dead = [f for f in bm.faces if f[ly] != i]
        L.bmesh.ops.delete(bm, geom=dead, context='FACES')
        bm.to_mesh(me)
        bm.free()
        me.attributes.remove(me.attributes["part"])
        me.transform(pose.get(name, L.Matrix.Identity(4)).inverted() @ L.Matrix.Translation(-Vector(E.OFFSET.get(name, (0, 0, 0)))))
        ob = bpy.data.objects.new(name, me)
        me.name = name
        bpy.context.scene.collection.objects.link(ob)
        L.select([ob])
        bpy.ops.object.material_slot_remove_unused()
        for old, new in getattr(E, "RENAME", {}).get(name, {}).items():
            for sl in ob.material_slots:
                if sl.material.name == "M_Fire_" + old:
                    sl.material = bpy.data.materials.get(new) or bpy.data.materials.new(new)
        parts[name] = ob
    done = [(n, [n]) for n in E.MESHES if not n.startswith("part_")] + list(getattr(E, "COMBINE", {}).items())
    for name, from_ in done:
        ob = parts[from_[0]]
        if len(from_) > 1:                                           # a mesh put together from parts that share their textures
            cp = []
            for n in from_:
                o = parts[n].copy()
                o.data = parts[n].data.copy()
                bpy.context.scene.collection.objects.link(o)
                cp.append(o)
            L.select(cp)
            bpy.ops.object.join()
            ob = bpy.context.view_layer.objects.active
            ob.name = ob.data.name = name
        hulls = L.ucx(name, E.hulls(name))
        L.export([ob] + hulls, os.path.join(OUT, name + ".fbx"))
        rep.setdefault("meshes", {})[name] = {"tris": L.tris(ob), "slots": [s.material.name for s in ob.material_slots], "hulls": len(hulls),
                                              "size": [round(v, 2) for v in ob.dimensions]}
        for h in hulls:
            bpy.data.objects.remove(h)
    man = {"what": what, "sets": sorted(k for k in joined if k != "Lens"), "meshes": rep["meshes"], "sockets": E.sockets()}
    if hasattr(E, "review"):
        man["review"] = E.review()
    with open(os.path.join(OUT, "TD_Fire_%s.json" % what), "w") as fh:
        json.dump(man, fh, indent=1)
    rep["s"] = round(time.time() - t0, 1)
    print("@@JSON@@" + json.dumps(rep))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
