"""THE DROP - Low Bank's street trees (L_HalloranCourt): London planes along Halloran Road and the streets off it, bare in
late autumn, with the pits they stand in and the paving their roots have lifted.

Run first:  blender/td_plants_textures.py, blender/td_tree_planes.py -- export, blender/td_tree_pits.py  (into export/plants)
Then:       UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_trees.py -unattended

1. Textures  export/plants/textures/T_Plant_*.png -> /Game/TheDrop/Environment/Plants/Textures (re-imported when the PNG changed)
2. Materials /Game/TheDrop/Environment/Plants/Materials/M_Plant_*: bark (flaking plates on thick wood, smooth young bark on thin wood,
   furrowed at the foot, algae on the north side; vertex colour R, G, B, A say where, see td_tree_lib.py), fruit, dead leaves, soil,
   gravel, iron. All of them darken and shine under MPC_TD_Weather's Wetness.
3. Meshes    export/plants/SM_Plant_*.fbx -> /Game/TheDrop/Environment/Plants/Meshes, Nanite with its area kept (thin twigs do not
   vanish with distance), no distance field, a post-shaped collision round the bole.
4. The level: one TDInstancedSet, TD_Trees. A tree every 14 to 22 m on both sides, 0.6 to 0.7 m in from the kerb, with gaps; clear of
   lamps, bins, bollards, gullies, signals, bus stops, the zebra, house and shop doors, corner sight lines, Halloran Court's front and
   the hole. Re-running replaces everything.

TD_TREES_ONLY=import  textures, materials and the meshes whose FBX changed; no level is loaded, so it can run beside another job;
TD_TREES_ONLY=place   the placements only (short);  TD_TREES_ONLY=materials   textures and materials only.
TD_TREES_NO_RUN=1     import this file for its helpers (td_ue_plants.py does).
"""
import hashlib
import json
import math
import os
import random
import time

try:
    import unreal
except ImportError:                                          # the placement rules can be tested outside the editor
    unreal = None

TAG = "[TD trees]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.environ.get("TD_ROOT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "plants")
CITY = os.path.join(ROOT, "export", "city")
BASE = "/Game/TheDrop/Environment/Plants"
MESH_DIR, MAT_DIR, TEX_DIR = BASE + "/Meshes", BASE + "/Materials", BASE + "/Textures"
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
CVAR = "Interchange.FeatureFlags.Import.FBX"
MESHES = ("PlaneA", "PlaneB", "PlaneC", "PlaneD", "PlaneE", "PlaneAm", "PlaneBm", "PlaneCm", "PlaneDm", "PlaneEm", "PlanePollard", "PlaneYoung", "PlaneStump", "PitGrille", "PitGravel", "PitSoil", "LiftSlab",
          "PlaneEstateA", "PlaneEstateB", "PlaneLean", "Birch", "Cherry")
SEED = 4117
MATERIAL_CODE = (os.path.abspath(__file__), "textures and materials", "meshes")
IMPORT_VERSION = 1                                           # raise it when import_mesh's settings change
if unreal:
    eal, mel, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
    tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("%s %s" % (TAG, msg)) if unreal else print(TAG, msg)


def warn(msg):
    unreal.log_warning("%s %s" % (TAG, msg)) if unreal else print(TAG, "WARNING", msg)


# ------------------------------------------------------------------ textures and materials
def texture(name, kind=None):
    """export/plants/textures/<name>.png as an asset; kind BC, N (DirectX) or ORM from the name's end."""
    kind = kind or name.rsplit("_", 1)[1]
    src = os.path.join(SRC, "textures", name + ".png")
    path = TEX_DIR + "/" + name
    if not os.path.exists(src):
        if eal.does_asset_exist(path):
            return eal.load_asset(path)
        raise FileNotFoundError(src)
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    if eal.does_asset_exist(path):
        tex = eal.load_asset(path)
        if eal.get_metadata_tag(tex, "TD_SourceStamp") == stamp:
            return tex
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", TEX_DIR), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(path)
    C, G = unreal.TextureCompressionSettings, unreal.TextureGroup
    tex.set_editor_property("srgb", kind == "BC")
    tex.set_editor_property("compression_settings", {"BC": C.TC_DEFAULT, "N": C.TC_NORMALMAP}.get(kind, C.TC_MASKS))
    tex.set_editor_property("lod_group", G.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else G.TEXTUREGROUP_WORLD)
    if kind == "N":
        tex.set_editor_property("flip_green_channel", False)
    eal.set_metadata_tag(tex, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    return tex


class Mat:
    """A few short words for building a material graph."""

    def __init__(self, name, two_sided=False, folder=MAT_DIR):
        path = folder + "/" + name
        if eal.does_asset_exist(path):
            m = eal.load_asset(path)
            for _ in range(8):
                left = list(mel.get_material_expressions(m))
                if not left:
                    break
                for e in left:
                    mel.delete_material_expression(m, e)
        else:
            m = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        m.set_editor_property("two_sided", two_sided)
        self.m, self.y = m, 0

    def ex(self, cls, **props):
        self.y += 70
        e = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), -400 - (self.y // 1400) * 260, self.y % 1400)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(self, a, b, pin):
        a, out = a if isinstance(a, tuple) else (a, "")
        if not mel.connect_material_expressions(a, out, b, pin):
            warn("%s: could not link %s.%s -> %s.%s" % (self.m.get_name(), a.get_name(), out, b.get_name(), pin))

    def tex(self, t, uv=None):
        n = t.get_name()
        S = unreal.MaterialSamplerType
        e = self.ex("TextureSample", texture=t, sampler_type=S.SAMPLERTYPE_NORMAL if n.endswith("_N") else S.SAMPLERTYPE_COLOR if n.endswith("_BC") else S.SAMPLERTYPE_MASKS)
        if uv is not None:
            self.link(uv, e, "UVs")
        return e

    def mpc(self, name, default=0.0):
        """A weather number, or a constant while the collection does not have it."""
        c = eal.load_asset(WEATHER_MPC) if eal.does_asset_exist(WEATHER_MPC) else None
        names = [str(p.get_editor_property("parameter_name")) for p in c.get_editor_property("scalar_parameters")] if c else []
        if name in names:
            return self.ex("CollectionParameter", collection=c, parameter_name=name)
        return self.ex("Constant", r=default)

    def custom(self, code, inputs, outputs=(), out="float3", desc="TD plant"):
        T = unreal.CustomMaterialOutputType
        kinds = {"float": T.CMOT_FLOAT1, "float2": T.CMOT_FLOAT2, "float3": T.CMOT_FLOAT3}
        c = self.ex("Custom", code=code, output_type=kinds[out], description=desc)
        ins = []
        for n in inputs:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", n)
            ins.append(ci)
        c.set_editor_property("inputs", ins)
        outs = []
        for n, k in outputs:
            co = unreal.CustomOutput()
            co.set_editor_property("output_name", n)
            co.set_editor_property("output_type", kinds[k])
            outs.append(co)
        c.set_editor_property("additional_outputs", outs)
        for n, src in inputs.items():
            self.link(src, c, n)
        return c

    def out(self, **pins):
        P = {"base": MP.MP_BASE_COLOR, "rough": MP.MP_ROUGHNESS, "normal": MP.MP_NORMAL, "spec": MP.MP_SPECULAR, "metal": MP.MP_METALLIC, "ao": MP.MP_AMBIENT_OCCLUSION,
             "opacity": MP.MP_OPACITY, "mask": MP.MP_OPACITY_MASK, "wpo": MP.MP_WORLD_POSITION_OFFSET, "glow": MP.MP_EMISSIVE_COLOR}
        for k, src in pins.items():
            src, o = src if isinstance(src, tuple) else (src, "")
            if not mel.connect_material_property(src, o, P[k]):
                warn("%s: could not set %s" % (self.m.get_name(), k))

    def done(self, instanced=True):
        if instanced:
            for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
                try:
                    mel.set_material_usage(self.m, u)
                except Exception as e:  # noqa
                    warn("%s usage: %s" % (self.m.get_name(), e))
            self.m.set_editor_property("used_with_instanced_static_meshes", True)
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m)
        return self.m


BARK_HLSL = r"""
// Bark by the thickness of the wood. VC.r: 0 on the bole and the limbs (flaking plates), 1 on wood of a finger's breadth and less
// (smooth young bark); VC.g: the old furrowed foot, scars and knuckles; VC.b: a shade per branch; VC.a: how deep in the crown it sits.
struct TDBirch
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDBirch S;
float k = saturate(VC.g * 1.7 - 0.35 + (FootORM.b - 0.5) * 0.9);
float3 c = lerp(Bark, Foot, k);
float occ = lerp(ORM.r, FootORM.r, k);
float ro = lerp(ORM.g, FootORM.g, k);
float3 n = lerp(BarkN, FootN, k);
// each tree a little lighter or darker, warmer or greener
c *= lerp(0.84, 1.12, frac(Rnd * 7.13)) * lerp(float3(1.03, 1.0, 0.95), float3(0.96, 1.02, 0.97), frac(Rnd * 3.77));
// a silver birch is not white all over: grey clouds, dark bands of pores across the bole, and black fissures that open from the foot upwards
[branch] if (Silver > 0.5)
{
    float q = atan2(Nw.x, Nw.y) * 11.0 + Rnd * 97.0, foot = saturate(1.0 - P.z / 210.0);     // round the bole; the ground lies within a foot of zero everywhere
    float cloud = S.N(float2(q / 13.0, P.z / 29.0) + 5.0);
    float pores = saturate((S.N(float2(q / 6.5, P.z / 0.95)) - 0.66) * 8.0) * saturate(S.N(float2(q / 23.0, P.z / 13.0) + 9.0) * 2.4 - 0.55);
    float black = saturate((S.N(float2(q / 4.4 + S.N(P.zz / 9.0), P.z / 13.0)) * 0.68 + S.N(float2(q / 1.6, P.z / 3.7) + 3.0) * 0.32 - lerp(0.80, 0.40, foot * foot)) * 7.0);
    c *= lerp(0.50, 0.90, cloud);
    c = lerp(c, float3(0.090, 0.073, 0.060), pores * 0.72);
    c = lerp(c, float3(0.028, 0.024, 0.021), black * 0.92);
    ro = lerp(ro, 0.92, black);
}
float3 twig = lerp(TwigA, TwigB, VC.b);
float y = VC.r;
c = lerp(c, twig * lerp(0.85, 1.1, Bark.g * 3.0), y);
n = normalize(lerp(n, float3(0, 0, 1), y * 0.8));
ro = lerp(ro, 0.72, y);
occ = lerp(occ, 1.0, y);
// algae: a green film on the shaded north side and on the tops of the limbs, more of it low down and deep in the crown
float north = saturate(-Nw.y * 0.8 + 0.15) * lerp(1.0, 0.45, y);
float topside = saturate(Nw.z - 0.25) * (1.0 - y);
float film = saturate(north * 0.55 + topside * 0.5) * saturate(0.55 + VC.a * 0.6) * Algae;
c = lerp(c, float3(0.060, 0.078, 0.030) * lerp(0.7, 1.3, ORM.b), film * 0.62);
c *= lerp(1.0, 0.66, VC.a * VC.a);
// rain: bark drinks it and goes dark; thin wood is wet all round and hangs with drops, the bole runs in streaks on one side
float run = saturate(0.75 + 0.7 * sin(P.x * 0.11 + 2.0 * sin(P.y * 0.07)) + Nw.x * 0.5);
float w = saturate(Wet) * lerp(lerp(0.45, 1.0, run), 1.0, y);
c *= lerp(1.0, 0.46, w);
Rough = lerp(ro, lerp(0.42, 0.30, y), w * 0.85);
Normal = n;
Occ = occ;
return c;
"""


def bark(name, tex, twig_a, twig_b, algae=1.0):
    b = Mat(name)
    vc = b.ex("VertexColor")
    rgba = b.ex("AppendVector")
    b.link(vc, rgba, "A")
    b.link((vc, "A"), rgba, "B")
    nw = b.ex("VertexNormalWS")
    c = b.custom(BARK_HLSL, {"Bark": b.tex(texture(tex + "_BC")), "BarkN": b.tex(texture(tex + "_N")), "ORM": b.tex(texture(tex + "_ORM")),
                             "Foot": b.tex(texture("T_Plant_BarkFoot_BC")), "FootN": b.tex(texture("T_Plant_BarkFoot_N")), "FootORM": b.tex(texture("T_Plant_BarkFoot_ORM")),
                             "VC": rgba, "Rnd": b.ex("PerInstanceRandom"), "Nw": nw, "P": b.ex("WorldPosition"), "Wet": b.mpc("Wetness"),
                             "TwigA": b.ex("Constant3Vector", constant=unreal.LinearColor(*twig_a, 1)), "TwigB": b.ex("Constant3Vector", constant=unreal.LinearColor(*twig_b, 1)),
                             "Algae": b.ex("Constant", r=algae), "Silver": b.ex("Constant", r=1.0 if "Birch" in name else 0.0)},
                 (("Rough", "float"), ("Normal", "float3"), ("Occ", "float")), desc="TD bark")
    b.out(base=c, rough=(c, "Rough"), normal=(c, "Normal"), ao=(c, "Occ"), spec=b.ex("Constant", r=0.35))
    return b.done()


LEAF_HLSL = r"""
// a dead leaf: its own tint (vertex colour r how far gone, b how light), darker and glossy when wet
float3 c = Tex * lerp(0.50, 1.12, VC.b);
c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * float3(1.12, 0.95, 0.74), 0.15 + VC.r * 0.50);
c *= lerp(0.85, 1.10, frac(Rnd * 5.3));
float w = saturate(Wet) * WetShare;
c *= lerp(1.0, 0.42, w);
Rough = lerp(max(ORM.g, 0.66), 0.36, w);                    // dull: a lawn full of them flashed white in low sun
return c * lerp(0.7, 1.0, ORM.r);
"""


def leaf_material(name="M_Plant_Leaf", wet_share=1.0):
    b = Mat(name, two_sided=True)
    vc = b.ex("VertexColor")
    c = b.custom(LEAF_HLSL, {"Tex": b.tex(texture("T_Plant_PlaneLeaf_BC")), "ORM": b.tex(texture("T_Plant_PlaneLeaf_ORM")), "VC": vc, "Rnd": b.ex("PerInstanceRandom"),
                             "Wet": b.mpc("Wetness"), "WetShare": b.ex("Constant", r=wet_share)}, (("Rough", "float"),), desc="TD leaf")
    b.out(base=c, rough=(c, "Rough"), normal=b.tex(texture("T_Plant_PlaneLeaf_N")), spec=b.ex("Constant", r=0.22))
    return b.done()


WETTEX_HLSL = r"""
float3 c = Tex * Tint * lerp(0.75, 1.08, saturate(0.5 + 0.5 * sin(P.x * 0.013 + 3.0 * sin(P.y * 0.009))));
float w = saturate(Wet);
Rough = lerp(ORM.g, WetRough, w * 0.8);
return c * lerp(1.0, 1.0 - 0.55 * Porous, w);
"""


def textured(name, tex, tint=(1, 1, 1), tile=1.0, porous=0.9, wet_rough=0.4, spec=0.4, use_vc=False, two_sided=False):
    b = Mat(name, two_sided)
    uv = b.ex("TextureCoordinate", u_tiling=tile, v_tiling=tile)
    t3 = b.ex("Constant3Vector", constant=unreal.LinearColor(*tint, 1))
    if use_vc:
        k = b.ex("Multiply")
        b.link(t3, k, "A")
        b.link(b.ex("VertexColor"), k, "B")
        t3 = k
    c = b.custom(WETTEX_HLSL, {"Tex": b.tex(texture(tex + "_BC"), uv), "ORM": b.tex(texture(tex + "_ORM"), uv), "Tint": t3, "P": b.ex("WorldPosition"),
                               "Wet": b.mpc("Wetness"), "Porous": b.ex("Constant", r=porous), "WetRough": b.ex("Constant", r=wet_rough)}, (("Rough", "float"),))
    b.out(base=c, rough=(c, "Rough"), normal=b.tex(texture(tex + "_N"), uv), spec=b.ex("Constant", r=spec))
    return b.done()


FLAT_HLSL = r"""
float n = 0.5 + 0.5 * sin(P.x * 0.9 + 2.3 * sin(P.y * 0.7 + P.z * 0.5)) * sin(P.z * 0.8 + 1.7 * sin(P.x * 0.6));
float3 c = lerp(A, B, saturate(n * 0.75 + (frac(Rnd * 9.1) - 0.5) * 0.5));
if (UseVC > 0.5) c = VC * lerp(0.8, 1.1, n);
float w = saturate(Wet);
Rough = lerp(Dry, WetRough, w * 0.8);
return c * lerp(1.0, 1.0 - 0.5 * Porous, w);
"""


def plain(name, a, b2, rough, porous=0.7, metal=0.0, vc=False, wet_rough=0.35, spec=0.4, two_sided=False):
    b = Mat(name, two_sided)
    c = b.custom(FLAT_HLSL, {"A": b.ex("Constant3Vector", constant=unreal.LinearColor(*a, 1)), "B": b.ex("Constant3Vector", constant=unreal.LinearColor(*b2, 1)),
                             "VC": b.ex("VertexColor"), "UseVC": b.ex("Constant", r=1.0 if vc else 0.0), "P": b.ex("WorldPosition"), "Rnd": b.ex("PerInstanceRandom"),
                             "Wet": b.mpc("Wetness"), "Dry": b.ex("Constant", r=rough), "WetRough": b.ex("Constant", r=wet_rough), "Porous": b.ex("Constant", r=porous)},
                 (("Rough", "float"),))
    b.out(base=c, rough=(c, "Rough"), metal=b.ex("Constant", r=metal), spec=b.ex("Constant", r=spec))
    return b.done()


def stamped(names, stamp, folder=MAT_DIR):
    """The materials as they are, {name: asset}, if every one of them was built by this very code; None if any needs building."""
    out = {}
    for n in names:
        path = folder + "/" + n
        if not eal.does_asset_exist(path):
            return None
        out[n] = eal.load_asset(path)
        if eal.get_metadata_tag(out[n], "TD_SourceStamp") != stamp:
            return None
    return out


def stamp_of(*sections):
    """A fingerprint of the code that builds the materials: (file, a word of its first heading, a word of the next one)."""
    h = hashlib.md5()
    for path, first, after in sections:
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("\r", "")
        i = text.index("- " + first + "\n")
        h.update(text[i:text.index("- " + after + "\n", i)].encode("utf-8"))
    return h.hexdigest()


def put_stamp(made, stamp):
    for m in made.values():
        eal.set_metadata_tag(m, "TD_SourceStamp", stamp)
        eal.save_loaded_asset(m, False)


TREE_MATERIALS = ("M_Plant_PlaneBark", "M_Plant_BirchBark", "M_Plant_CherryBark", "M_Plant_Leaf", "M_Plant_CutWood", "M_Plant_Soil", "M_Plant_Gravel", "M_Plant_Fruit",
                  "M_Plant_Stake", "M_Plant_Iron", "M_Plant_Sett", "M_Plant_Bits")
TREE_TEXTURES = [t + k for t in ("T_Plant_PlaneBark", "T_Plant_BirchBark", "T_Plant_CherryBark", "T_Plant_BarkFoot", "T_Plant_PlaneLeaf", "T_Plant_CutWood", "T_Plant_Soil",
                                 "T_Plant_Gravel") for k in ("_BC", "_N", "_ORM")]


def tree_materials():
    for t in TREE_TEXTURES:                                  # new pictures come in whether or not the graphs change
        texture(t)
    stamp = stamp_of(MATERIAL_CODE)
    old = stamped(TREE_MATERIALS, stamp)
    if old:
        log("materials are up to date")
        return old
    made = {
        "M_Plant_PlaneBark": bark("M_Plant_PlaneBark", "T_Plant_PlaneBark", (0.050, 0.041, 0.028), (0.115, 0.094, 0.062)),
        "M_Plant_BirchBark": bark("M_Plant_BirchBark", "T_Plant_BirchBark", (0.030, 0.018, 0.015), (0.062, 0.036, 0.028), 0.45),
        "M_Plant_CherryBark": bark("M_Plant_CherryBark", "T_Plant_CherryBark", (0.034, 0.021, 0.018), (0.080, 0.050, 0.040), 0.8),
        "M_Plant_Leaf": leaf_material(),
        "M_Plant_CutWood": textured("M_Plant_CutWood", "T_Plant_CutWood"),
        "M_Plant_Soil": textured("M_Plant_Soil", "T_Plant_Soil", wet_rough=0.45),
        "M_Plant_Gravel": textured("M_Plant_Gravel", "T_Plant_Gravel", wet_rough=0.3, porous=0.6),
        "M_Plant_Fruit": plain("M_Plant_Fruit", (0.085, 0.055, 0.028), (0.19, 0.13, 0.072), 0.95),
        "M_Plant_Stake": plain("M_Plant_Stake", (0.15, 0.125, 0.09), (0.24, 0.215, 0.17), 0.88),
        "M_Plant_Iron": plain("M_Plant_Iron", (0.018, 0.017, 0.017), (0.070, 0.036, 0.020), 0.62, porous=0.4, metal=0.35, wet_rough=0.22),
        "M_Plant_Sett": plain("M_Plant_Sett", (0.115, 0.115, 0.118), (0.21, 0.205, 0.195), 0.8, porous=0.7),
        "M_Plant_Bits": plain("M_Plant_Bits", (0, 0, 0), (0, 0, 0), 0.8, vc=True),
    }
    put_stamp(made, stamp)
    log("materials: %s" % ", ".join(sorted(made)))
    return made


def find_material(slot, made):
    """A slot's material: one of ours, or one the city or the kit already has."""
    if slot in made:
        return made[slot]
    for folder in (MAT_DIR, "/Game/TheDrop/City/Materials", "/Game/TheDrop/Materials/HC", "/Game/TheDrop/Materials"):
        if eal.does_asset_exist(folder + "/" + slot):
            return eal.load_asset(folder + "/" + slot)
    return None


# ------------------------------------------------------------------ meshes
def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def import_mesh(name, made, nanite=True, keep_area=True):
    """export/plants/SM_Plant_<name>.fbx with its materials by slot name; None if the file is not there."""
    fbx = os.path.join(SRC, "SM_Plant_%s.fbx" % name)
    if not os.path.exists(fbx):
        warn("no " + fbx)
        return None
    st = os.stat(fbx)
    stamp = "%d:%d:v%d" % (st.st_size, int(st.st_mtime), IMPORT_VERSION)
    if eal.does_asset_exist(MESH_DIR + "/SM_Plant_" + name):
        old = eal.load_asset(MESH_DIR + "/SM_Plant_" + name)
        if eal.get_metadata_tag(old, "TD_SourceStamp") == stamp:
            return old
    prev = ""
    try:
        prev = str(unreal.SystemLibrary.get_console_variable_string_value(CVAR) or "")
    except Exception:  # noqa
        pass
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s 0" % CVAR)
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_materials", False), ("import_textures", False), ("import_mesh", True),
                 ("import_as_skeletal", False), ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True), ("generate_lightmap_u_vs", False),
                 ("auto_generate_collision", False), ("one_convex_hull_per_ucx", True), ("build_nanite", False),
                 ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("remove_degenerates", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            warn("import option %s: %s" % (k, e))
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = fbx, MESH_DIR, "SM_Plant_" + name
    task.automated, task.replace_existing, task.save, task.options = True, True, False, ui
    tools.import_asset_tasks([task])
    if prev:
        unreal.SystemLibrary.execute_console_command(world(), "%s %s" % (CVAR, prev))
    path = MESH_DIR + "/SM_Plant_" + name
    if not eal.does_asset_exist(path):
        warn("import failed: " + fbx)
        return None
    mesh = eal.load_asset(path)
    sms = list(mesh.get_editor_property("static_materials"))
    for sm in sms:
        slot = str(sm.get_editor_property("material_slot_name"))
        mat = find_material(slot, made)
        if mat is None:
            warn("%s: no material for slot %s" % (name, slot))
        else:
            sm.set_editor_property("material_interface", mat)
    mesh.set_editor_property("static_materials", sms)
    ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    try:                                                     # no distance field: a cloud of twigs makes a grey ghost in Lumen
        bs = ses.get_lod_build_settings(mesh, 0)
        bs.set_editor_property("distance_field_resolution_scale", 0.0)
        bs.set_editor_property("recompute_normals", False)
        bs.set_editor_property("recompute_tangents", True)
        bs.set_editor_property("remove_degenerates", False)
        ses.set_lod_build_settings(mesh, 0, bs)
    except Exception as e:  # noqa
        warn("%s build settings: %s" % (name, e))
    if nanite:
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        if keep_area:
            done = False
            for k, v in (("shape_preservation", getattr(getattr(unreal, "NaniteShapePreservation", None), "PRESERVE_AREA", None)), ("preserve_area", True)):
                if v is None or done:
                    continue
                try:
                    ns.set_editor_property(k, v)
                    done = True
                except Exception:  # noqa
                    pass
            if not done:
                warn("%s: this Nanite has no way to keep the area" % name)
        mesh.set_editor_property("nanite_settings", ns)
    eal.set_metadata_tag(mesh, "TD_SourceStamp", stamp)
    eal.save_loaded_asset(mesh, False)
    log("imported %s" % name)
    return mesh


# ------------------------------------------------------------------ where they stand (no editor needed below)
XS = sorted([-3000.0 - 10500.0 * k for k in range(7)] + [12500.0 + 11500.0 * k for k in range(6)])
YS = sorted([700.0 + 9500.0 * k for k in range(7)] + [-9500.0, -19000.0])
KERB, WALL = 400.0, 700.0
# mesh: (houses or shops, their width in cm, door centre from the unit's left edge for even and odd units), as td_city_lowbank.py builds them
DOORS = {"SM_City_Terrace4": (4, 500.0, 95.0, 405.0), "SM_City_Terrace5": (5, 500.0, 95.0, 405.0), "SM_City_Terrace6": (6, 500.0, 95.0, 405.0),
         "SM_City_Terrace3R": (3, 600.0, 95.0, 505.0), "SM_City_ShopRow4": (4, 600.0, 515.0, 515.0), "SM_City_ShopRow3": (3, 600.0, 515.0, 515.0),
         "SM_City_ShopCorner": (2, 600.0, 515.0, 515.0)}
BALCONIES = ("SM_City_Flats5", "SM_City_Flats6")
CLEAR = {"SM_City_Lamp": 480.0, "SM_City_Bin": 230.0, "SM_City_Bollard": 260.0, "SM_City_Gully": 150.0, "SM_City_Beacon": 650.0}
HOLE = (7930.0, -3126.0)
# the streets that get trees: (kind, centre, from, to, share of the slots that are planted)
STREETS = (("y", 700.0, -24000.0, 24000.0, 0.90), ("x", -3000.0, -9500.0, 10200.0, 0.86), ("x", 12500.0, -9500.0, 10200.0, 0.84),
           ("x", -13500.0, -9500.0, 10200.0, 0.62), ("y", -9500.0, -13500.0, 12500.0, 0.60), ("y", 10200.0, -13500.0, 12500.0, 0.45))
# keep out of these boxes (x0, x1, y0, y1): Halloran Court's front and the start, the hanging block and the cordon, the zebra and its approaches, the bus stops
NO_GO = ((-260.0, 2150.0, 0.0, 300.0), (5200.0, 9650.0, -9000.0, 300.0), (2150.0, 3650.0, 0.0, 300.0), (2050.0, 3550.0, 1100.0, 1400.0),
         (1000.0, 2100.0, 0.0, 300.0), (-1900.0, -500.0, 1100.0, 1400.0))


def rim_radius(th):
    return 2600.0 * (1.0 + 0.07 * math.sin(3 * th + 1.3) + 0.05 * math.sin(5 * th + 0.4) + 0.03 * math.sin(11 * th + 2.0))


def from_rim(x, y):
    """Distance outwards from the hole's edge (Unreal cm; negative inside)."""
    dx, dy = x - HOLE[0], -(y - HOLE[1])
    return math.hypot(dx, dy) - rim_radius(math.atan2(dy, dx))


def obstacles(layout, extra=()):
    """[(x, y, clearance)] of everything on the pavements a tree must keep off."""
    out = [(x, y, c) for x, y, c in extra]
    for b in layout["batches"].values():
        c = CLEAR.get(b["mesh"])
        if c:
            out += [(it[0], it[1], c) for it in b["items"]]
        d = DOORS.get(b["mesh"])
        if d:
            n, w, even, odd = d
            for (x, y, z, yaw, sz) in b["items"]:
                cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                for i in range(n):
                    ux = -n * w / 2 + i * w + (odd if i % 2 else even)
                    out.append((x + ux * cy - 230.0 * sy, y + ux * sy + 230.0 * cy, 125.0))
    return out


def street_furniture():
    """Signals, their cabinet, bus stops and street name plates, as placed by their own scripts."""
    return [(-3800, 245, 900), (-2200, 1155, 900), (-2545, -100, 900), (-3455, 1500, 900), (-2100, 30, 320), (1350, 30, 520), (1650, 270, 500), (-1000, 1370, 520),
            (-1300, 1130, 500)]


def fronts_with_balconies(layout):
    """Boxes of the flats' fronts, whose balconies leave no room for a crown over the pavement."""
    out = []
    for b in layout["batches"].values():
        if b["mesh"] in BALCONIES:
            half = 937.0 if b["mesh"].endswith("6") else 1530.0
            for (x, y, z, yaw, sz) in b["items"]:
                cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                p = [(x + u * cy - v * sy, y + u * sy + v * cy) for u, v in ((-half - 150, 0), (half + 150, 0), (half + 150, 320), (-half - 150, 320))]
                out.append((min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)))
    return out


def street_spots(layout, rng):
    """[(x, y, yaw, room)]: room "full", or "slim" where only a young tree fits."""
    obs = obstacles(layout, street_furniture())
    grid = {}
    for o in obs:
        grid.setdefault((int(o[0] // 2000), int(o[1] // 2000)), []).append(o)
    flats = fronts_with_balconies(layout)
    out = []
    for kind, c, lo, hi, share in STREETS:
        cross = XS if kind == "y" else YS
        for side in (-1, 1):
            s = lo + rng.uniform(1300.0, 2200.0)
            while s < hi - 1200.0:
                best = None
                for tr in range(17):                         # try along the kerb a little before giving the slot up
                    q = s + (1 if tr % 2 else -1) * ((tr + 1) // 2) * 65.0
                    if min(abs(q - k) for k in cross) < 1350.0:
                        continue
                    off = side * (KERB + 60.0)
                    x, y = (q, c + off) if kind == "y" else (c + off, q)
                    if from_rim(x, y) < 700.0 or any(a <= x <= b and d <= y <= e for a, b, d, e in NO_GO):
                        continue
                    gx, gy = int(x // 2000), int(y // 2000)
                    near = [o for i in (-1, 0, 1) for j in (-1, 0, 1) for o in grid.get((gx + i, gy + j), ())]
                    if any((x - o[0]) ** 2 + (y - o[1]) ** 2 < o[2] ** 2 for o in near):
                        continue
                    best = (x, y)
                    break
                if best and rng.random() < share:
                    x, y = best
                    yaw = {("y", -1): 0.0, ("y", 1): 180.0, ("x", -1): -90.0, ("x", 1): 90.0}[(kind, side)]
                    slim = any(a <= x <= b and d <= y <= e for a, b, d, e in flats)
                    out.append((x, y, yaw, "slim" if slim else "full"))
                s = (best[0] if kind == "y" else best[1]) if best else s
                s += rng.uniform(1400.0, 2000.0) if best else 700.0
    return out


def choose(spots, rng):
    """A mesh for each spot: no two alike side by side, the pollards together at the older end, the young ones where one is missing."""
    out, last = [], ""
    for (x, y, yaw, room) in spots:
        if room == "slim":
            name = "PlaneYoung"
        elif abs(x + 13500.0) < 800.0 and y > 1500.0:
            name = "PlanePollard"
        else:
            r = rng.random()
            if r < 0.055:
                name = "PlaneYoung"
            elif r < 0.09:
                name = "PlaneStump"
            elif r < 0.135:
                name = "PlanePollard"
            else:
                name = rng.choice([n for n in ("PlaneA", "PlaneB", "PlaneC", "PlaneD", "PlaneE") if n != last])
        last = name
        out.append((name, x, y, yaw))
    return out


# the ones people walk past first, picked by hand: (mesh, x, y, yaw, pit)
BY_HAND = [("PlaneC", 640.0, 1160.0, 180.0, "PitGravel"), ("PlaneYoung", -420.0, 240.0, 0.0, "PitSoil"), ("PlanePollard", -5250.0, 240.0, 0.0, "PitGravel"),
           ("PlaneA", 4560.0, 1160.0, 180.0, "PitGrille")]


def pits_and_slabs(trees, rng):
    """The pit under each tree, and paving slabs its roots have tipped up. Slabs lie on the paving's own 60 cm grid (world x, y)."""
    pits, slabs = [], []
    for (name, x, y, yaw, pit) in trees:
        if pit is None:
            pit = "PitSoil" if name in ("PlaneYoung", "PlaneStump", "PlaneC", "PlanePollard") and rng.random() < 0.7 else rng.choice(("PitGrille", "PitGravel", "PitGravel", "PitSoil"))
        if name in ("PlaneC", "PlanePollard") and pit == "PitGrille":
            pit = "PitGravel"
        pits.append((pit, x, y, yaw + rng.choice((0.0, 180.0))))
        if name in ("PlaneYoung", "PlaneStump") or rng.random() < 0.35:
            continue
        big = {"PlaneC": 1.0, "PlanePollard": 1.1}.get(name, 0.7)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        gx, gy = math.floor(x / 60.0), math.floor(y / 60.0)
        for i in range(-3, 4):
            for j in range(-3, 4):
                a0, a1, b0, b1 = (gx + i) * 60.0, (gx + i + 1) * 60.0, (gy + j) * 60.0, (gy + j + 1) * 60.0
                # clip the cell to the pavement strip and off the pit; keep whole or cut slabs, drop slivers
                lx0, lx1, ly0, ly1 = a0 - x, a1 - x, b0 - y, b1 - y
                along = (lx0, lx1) if abs(c) > 0.5 else (ly0, ly1)
                cross = (ly0, ly1) if abs(c) > 0.5 else (lx0, lx1)
                sg = 1.0 if (c if abs(c) > 0.5 else -s) > 0 else -1.0      # +: the road is towards + of the cross axis
                cr = (cross[0], cross[1]) if sg > 0 else (-cross[1], -cross[0])
                cr = (max(cr[0], -236.0), min(cr[1], 58.0))                 # from the wall's foot to the kerb's edge
                if cr[1] - cr[0] < 20.0:
                    continue
                if min(along[1], 60.5) - max(along[0], -60.5) > 0 and min(cr[1], 60.5) - max(cr[0], -60.5) > 0:
                    if cr[0] < -60.5 and cr[1] > -60.5 and -60.5 - cr[0] > 20.0:
                        cr = (cr[0], -60.5)
                    elif along[0] < -60.5 and -60.5 - along[0] > 20.0:
                        along = (along[0], -60.5)
                    elif along[1] > 60.5 and along[1] - 60.5 > 20.0:
                        along = (60.5, along[1])
                    else:
                        continue
                ma, mc = (along[0] + along[1]) / 2, (cr[0] + cr[1]) / 2
                d = math.hypot(ma, mc)
                lift = big * rng.uniform(0.3, 1.25) * 5.2 * math.exp(-((d - 75.0) / 38.0) ** 2)
                if lift < 1.3 or rng.random() < 0.22:
                    continue
                mc2 = mc * sg
                wx, wy = (x + ma, y + mc2) if abs(c) > 0.5 else (x + mc2, y + ma)
                sx, sy = (along[1] - along[0]) / 60.0, (cr[1] - cr[0]) / 60.0
                if abs(c) <= 0.5:
                    sx, sy = sy, sx
                dx, dy = (wx - x) / max(d, 1.0), (wy - y) / max(d, 1.0)     # down away from the bole
                deg = math.degrees(math.atan2(lift, 46.0)) * 0.8
                slabs.append((wx, wy, 15.0 + lift * 0.52 + 0.5, dx * deg, dy * deg, sx, sy))
    return pits, slabs


# the estate round the flats: bigger, freer trees on the grass (mesh, x, y); export/rim/TD_Rim_Layout.json's tree_spots replace them
ESTATE = [("PlaneEstateA", -330.0, -3050.0), ("PlaneEstateB", 4480.0, -2350.0), ("Birch", 2250.0, -5900.0), ("Birch", 2790.0, -6260.0), ("Birch", 2440.0, -5480.0),
          ("Cherry", 150.0, -5350.0), ("Cherry", -420.0, -6150.0), ("PlaneEstateB", 1500.0, -7020.0), ("PlaneEstateA", 5300.0, -6950.0), ("PlaneEstateB", 10700.0, -6250.0),
          ("Birch", 11500.0, -5300.0), ("Cherry", 11480.0, -1650.0), ("PlaneEstateA", 8300.0, -7250.0)]
LEAN = (9860.0, -820.0, 0.0, 24.0)                           # the tree at the hole's edge: x, y, z, degrees from upright, towards the hole


RIM_KINDS = ("Birch", "PlaneEstateB", "PlaneEstateA", "Birch", "PlaneEstateA", "Cherry", "PlaneEstateB", "PlaneEstateA", "Birch", "PlaneEstateB", "Birch", "PlaneEstateA",
             "Cherry", "PlaneEstateB")                       # what stands on td_rim_ground.py's tree spots, in its order


def rim_layout():
    p = os.path.join(ROOT, "export", "rim", "TD_Rim_Layout.json")
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        return json.load(f)


def estate():
    """[(mesh, x, y, z)] on the grass round the flats, and the leaning tree's (x, y, z)."""
    lean, spots = LEAN[:3], [q for q in rim_layout().get("tree_spots") or []]
    for q in list(spots):
        if math.hypot(q[0] - LEAN[0], q[1] - LEAN[1]) < 300.0:
            lean = (float(q[0]), float(q[1]), float(q[2]))
            spots.remove(q)
    if spots:
        return [(RIM_KINDS[i % len(RIM_KINDS)], float(q[0]), float(q[1]), float(q[2])) for i, q in enumerate(spots)], lean
    return [(n, x, y, 0.0) for n, x, y in ESTATE if from_rim(x, y) > 600.0], lean


def plan(layout):
    rng = random.Random(SEED)
    trees = [(n, x, y, yaw, p) for n, x, y, yaw, p in BY_HAND]
    for (name, x, y, yaw) in choose(street_spots(layout, rng), rng):
        if all(math.hypot(x - q[1], y - q[2]) > 1300.0 or abs(yaw - q[3]) > 100.0 for q in trees):       # the other side of the road may stand opposite
            trees.append((name, x, y, yaw, None))
    pits, slabs = pits_and_slabs(trees, rng)
    items = {}
    for (name, x, y, yaw, _) in trees:
        k = rng.uniform(0.94, 1.07)
        if len(name) == 6 and rng.random() < 0.5:            # one of the five: every other one is its mirror image
            name += "m"
        items.setdefault(name, []).append((x, y, 15.0, 0.0, 0.0, yaw + rng.uniform(-7.0, 7.0), k, k, k * rng.uniform(0.96, 1.05)))
    for (name, x, y, yaw) in pits:
        items.setdefault(name, []).append((x, y, 15.0, 0.0, 0.0, yaw, 1.0, 1.0, 1.0))
    green, (lx, ly, lz) = estate()
    for (name, x, y, z) in green:
        k = rng.uniform(0.93, 1.08)
        items.setdefault(name, []).append((x, y, z, rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), rng.uniform(0.0, 360.0), k, k, k))
    # leans about the axis across its way to the hole: with that way as its local +X, the pitch goes down
    items["PlaneLean"] = [(lx, ly, lz, -LEAN[3], 0.0, math.degrees(math.atan2(HOLE[1] - ly, HOLE[0] - lx)), 1.0, 1.0, 1.0)]
    for (x, y, z, rx, ry, sx, sy) in slabs:                  # pitch lowers +X, roll lowers +Y
        items.setdefault("LiftSlab", []).append((x, y, z, -rx, ry, 0.0, sx, sy, 1.0))
    return items


def transform(q):
    x, y, z, pitch, roll, yaw, sx, sy, sz = q
    return unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=unreal.Vector(sx, sy, sz))


def fill(eas, label, items, meshes, collide=(), cull=None, folder="Plants", shadow=None, lumen=False):
    """One TDInstancedSet, label, from {mesh name: [x, y, z, pitch, roll, yaw, sx, sy, sz]}; an old one goes first."""
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label(label)
    act.set_folder_path(folder)
    batches, n = [], 0
    for name in sorted(items):
        if meshes.get(name) is None or not items[name]:
            continue
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", meshes[name]), ("collision", name in collide), ("cull_distance", float((cull or {}).get(name, 0.0))),
                     ("cast_shadow", True if shadow is None else bool(shadow.get(name, True))), ("lumen_scene", bool(lumen))):
            tb.set_editor_property(k, v)
        tb.set_editor_property("transforms", [transform(q) for q in items[name]])
        batches.append(tb)
        n += len(items[name])
    act.set_editor_property("batches", batches)
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        for k, v in (("visible_in_ray_tracing", False),):    # twigs are in no reflection anybody would miss
            try:
                c.set_editor_property(k, v)
            except Exception as e:  # noqa
                warn("%s: %s" % (k, e))
    log("%s: %d instances in %d batches: %s" % (label, n, len(batches), ", ".join("%s %d" % (k, len(v)) for k, v in sorted(items.items()))))
    return act


def load_meshes(names, made=None):
    """{name: mesh}: imported where the FBX changed (with made, the materials), otherwise as they are in the project.
    TD_TREES_UNTIL=HH:MM:SS (the PC's clock) stops importing then and takes the rest as they are; a later run catches up."""
    out, until = {}, os.environ.get("TD_TREES_UNTIL", "")
    order = sorted(names, key=lambda n: (not n.endswith("m"), n != "PlaneYoung")) if until else names
    for name in order:
        path = MESH_DIR + "/SM_Plant_" + name
        if made is None or (until and name != "PlaneYoung" and time.strftime("%H:%M:%S") > until):
            out[name] = eal.load_asset(path) if eal.does_asset_exist(path) else None
        else:
            out[name] = import_mesh(name, made, nanite=name != "LiftSlab")
    for name in names:                                       # a mirror image that is not in yet: the tree itself will do
        if out.get(name) is None and name.endswith("m"):
            out[name] = out.get(name[:-1])
    return out


def main():
    only = os.environ.get("TD_TREES_ONLY", "").lower()
    made = None if only == "place" else tree_materials()
    if only == "materials":
        log("done (materials only)")
        return
    meshes = load_meshes(MESHES, made)
    if only == "import":
        log("done (%d meshes, no level)" % len([m for m in meshes.values() if m]))
        return
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    place(meshes)
    log("saved %s" % les.save_current_level())


def place(meshes):
    """TD_Trees in the level that is open."""
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    fill(unreal.get_editor_subsystem(unreal.EditorActorSubsystem), "TD_Trees", plan(layout), meshes,
         collide=[n for n in MESHES if n.startswith(("Plane", "Birch", "Cherry"))],
         cull={"PitGrille": 9000.0, "PitGravel": 9000.0, "PitSoil": 9000.0, "LiftSlab": 7000.0})


if unreal and not os.environ.get("TD_TREES_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
