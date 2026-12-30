"""THE DROP - Ana's kitchen at 2:13 that night, whole: the set for the cutscene "Low Bank, 2:14 a.m.".

  /Game/TheDrop/Maps/L_C_Kitchen            the room, upright round its own origin (cm, X east, +Y south, floor at 0). The cutscene streams it in.
  /Game/TheDrop/Environment/Cut/...         what the home kit did not have: meshes, materials, textures

blender/td_kitchen_set.py builds the pieces and says what stands where (export/cut/TD_Cut_Kitchen.json, SM_Cut_*.fbx, tex/T_Cut_*);
blender/td_kitchen_prints.py paints the pictures. The home kit's own meshes and finishes are used as they are, except that every finish is a
copy without the plaster dust that lies on everything after the fall.

Actor tags, read by Scene/TDCutRoom.cpp:
  Cut_Root     one, the axis of the tilt (along X, at the wide camera). Turned by +15 degrees about X the window end (-Y) sinks.
  Cut_Room     screwed down, attached to the root                Cut_Loose   gets physics; its second tag is what it is made of
  Cut_Door     cupboard doors, the pivot in the hinge            Cut_Lamp    the lamp over the table, the pivot in its hook
  Cut_Water    water and tea: scalar Shake 0 to 1                Cut_Glow    scalar Glow 0 to 1: bulb, hood, clock, and the pictures in the glass
  Cut_Light    the lights that go out with the power             Cut_Street  the glow from the street, which stays; Cut_Window: scalar Glow
  Cut_Shard    pieces of a broken plate, hidden under the floor  Cut_Clock213, Cut_Clock214 (hidden)   the clock's digits
  Cut_CamClose, Cut_CamWide   two cameras for the two shots

Steps, by the environment variable TD_KITCHEN (default "assets,level"):
  assets   textures, materials, meshes (TD_KITCHEN_ONLY=SM_Cut_Mug,... for some of the meshes and nothing else)
  materials   textures and materials
  tidy     deletes meshes and materials in Environment/Cut that this room no longer uses
  level    builds L_C_Kitchen anew and saves it
  lab      builds Maps/Lab/L_C_Kitchen_Lab: the same room with a cutscene of its two shots, to look at and to test the physics in; not for the game
           (TD_KITCHEN_LAB=still: the things get physics at once, and nothing tilts)

  q.ue("unreal/Python/td_ue_kitchen_set.py", tag="[TD kitchen]", who="below", env={"TD_KITCHEN": "assets,level"}, level=False)
"""
import json
import math
import os
import sys
import types

import unreal

os.environ["TD_ROOMS_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_rooms as H  # noqa: E402  (its helpers for materials and imports)

TAG = "[TD kitchen]"
ROOT = H.ROOT
SRC = os.path.join(ROOT, "export", "cut")
DEST = "/Game/TheDrop/Environment/Cut"
TEX, MATS, MESH = DEST + "/Textures", DEST + "/Materials", DEST + "/Meshes"
LEVEL, LAB = "/Game/TheDrop/Maps/L_C_Kitchen", "/Game/TheDrop/Maps/Lab/L_C_Kitchen_Lab"
KIT = "/Game/TheDrop/Props/Home/Meshes/SM_Home_"
eal, mel, MP, tools = H.eal, H.mel, H.MP, H.tools
STEPS = [s for s in os.environ.get("TD_KITCHEN", "assets,level").split(",") if s]
ONLY = [s for s in os.environ.get("TD_KITCHEN_ONLY", "").split(",") if s]
LABKIND = os.environ.get("TD_KITCHEN_LAB", "")
KELVIN = {"lamp": (255, 190, 128), "hood": (255, 220, 180), "hall": (255, 190, 130), "street": (255, 142, 58)}


def log(s):
    unreal.log("%s %s" % (TAG, s))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s.%s: %s" % (TAG, o.get_name(), k, str(e).splitlines()[0][:160]))


# ------------------------------------------------------------------ textures
def textures():
    src = os.path.join(SRC, "tex")
    todo = []
    for fn in sorted(os.listdir(src)):
        name, end = os.path.splitext(fn)
        if end not in (".png", ".exr", ".hdr"):
            continue
        t = unreal.AssetImportTask()
        for k, v in (("filename", os.path.join(src, fn)), ("destination_path", TEX), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
            t.set_editor_property(k, v)
        todo.append(t)
    tools.import_asset_tasks(todo)
    CS = unreal.TextureCompressionSettings
    for t in todo:
        name = str(t.destination_name)
        tx = eal.load_asset(TEX + "/" + name)
        if tx is None:
            unreal.log_error("%s FAILED: texture %s" % (TAG, name))
            continue
        if name.endswith("_M"):
            props(tx, srgb=False, compression_settings=CS.TC_MASKS)
        elif name.endswith("_HDR"):
            props(tx, srgb=False, compression_settings=CS.TC_HDR_COMPRESSED, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, address_x=unreal.TextureAddress.TA_WRAP, address_y=unreal.TextureAddress.TA_CLAMP,
                  lod_group=unreal.TextureGroup.TEXTUREGROUP_CINEMATIC)
        else:
            props(tx, lod_group=unreal.TextureGroup.TEXTUREGROUP_CINEMATIC)
        eal.save_loaded_asset(tx, False)
    log("%d textures" % len(todo))


# ------------------------------------------------------------------ materials
def fresh(name):
    """An empty material of this name. None of them is loaded by the game's code at its start, so they can be emptied."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return tools.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())


def scalar(m, name, v, y):
    return H.ex(m, unreal.MaterialExpressionScalarParameter, -1100, y, parameter_name=name, default_value=v)


def ready(m, nanite=True):
    """Compiles and saves. Without the flag a Nanite mesh is drawn as its coarse stand-in, with corners."""
    if nanite:
        m.set_editor_property("used_with_nanite", True)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def glow(name, colour, strength, base=0.0):
    """A lamp's face: colour x strength x Glow."""
    m = fresh(name)
    c = H.ex(m, unreal.MaterialExpressionConstant3Vector, -800, 0, constant=unreal.LinearColor(*[(v / 255.0) ** 2.2 * strength for v in colour] + [1.0]))
    k = H.ex(m, unreal.MaterialExpressionMultiply, -300, 0)
    H.link(c, k, "A")
    H.link(scalar(m, "Glow", 1.0, 200), k, "B")
    mel.connect_material_property(k, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant3Vector, -800, 300, constant=unreal.LinearColor(base, base, base, 1.0)), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(H.ex(m, unreal.MaterialExpressionConstant, -800, 420, r=0.45), "", MP.MP_ROUGHNESS)
    return ready(m)


SHADE_HLSL = r"""
// the lamp's white inside: brightest by the bulb, darker towards the rim. P: from the hook, cm
float r = length(P.xy) / 18.0;
return float3(1.0, 0.56, 0.255) * (0.55 + 1.7 * exp(-r * r * 7.0)) * Strength * Glow;
"""

WINDOW_HLSL = r"""
// THE DROP - the kitchen's window at night from inside: the street behind it, out of focus, and the rain on the pane.
// The street is a picture on a wall 5 m off, found along the line of sight, so it moves behind the frame as one moves, and stays level when the
// room turns: as the window sinks, one looks down on the wet road. It is 7 m wide, repeats, and is 4.8 m high, its top 2.9 m over the kitchen's
// floor (small and near for a street, but soft, and that way it lasts for 20 degrees). Drops are little lenses that show it upside down.
// UV: metres on the pane (V runs down after the import). Rel: this place from the room's origin, cm. See: the line of sight. Both along the world's axes.
// Rain: red and green the water's slope, blue where there is water. A second, slower sheet of it runs down.
float2 M = float2(UV.x, 1.0 - UV.y);
float2 a = M / 0.62;
float3 r0 = Rain.SampleLevel(RainSampler, float2(a.x, 1.0 - a.y), 0).rgb;
float2 b = M / 0.47 + float2(0.37, 0.0);
float col = floor(b.x * 9.0);
float run = frac(sin(col * 12.9898) * 43758.5453);
b.y += Time * (0.020 + 0.055 * run * run);
float3 r1 = Rain.SampleLevel(RainSampler, float2(b.x, 1.0 - b.y), 0).rgb;
float2 s = (r0.rg - 0.5) * 3.33 * saturate(r0.b * 3.0) + (r1.rg - 0.5) * 3.33 * saturate(r1.b * 3.0) * 0.8;
float wet = saturate(max(r0.b, r1.b * 0.8));
float3 d = normalize(See);
float3 hit = (Rel + d * (500.0 / max(-d.y, 0.08))) * 0.01;
float2 uv = float2(hit.x / 7.0 + 0.41, (2.9 - hit.z) / 4.8);
float2 q = uv - s * float2(0.060, 0.075) * (0.35 + wet);
float3 c = Street.SampleLevel(StreetSampler, float2(q.x, clamp(q.y, 0.002, 0.998)), wet > 0.02 ? 1.0 : 2.0).rgb;
c *= 1.0 - 0.45 * saturate(dot(s, s) * 0.55) * wet;                 // a drop is dark at its rim
c *= 1.0 + 16.0 * pow(saturate(max(c.r, c.g)), 5.0);                 // the lamps themselves are far brighter than a picture can say
Slope = float3(-s.x * 0.22, -s.y * 0.22, 1.0);
return c * Strength * Glow;
"""

TEA_HLSL = r"""
// THE DROP - the tea in the mug: its slope from the trembling. P: from its middle, metres.
float r = length(P.xy);
float2 dir = r > 0.0005 ? P.xy / r : float2(1, 0);
float2 g = 0;
float k1 = 6.28318 / 0.0043, k2 = 6.28318 / 0.0061, w1 = 6.28318 * 7.3, w2 = 6.28318 * 5.1;
float edge = saturate((0.0375 - r) / 0.0375);
float beat = 0.72 + 0.28 * sin(Time * 3.1);
g += dir * Shake * beat * (0.165 * exp(-edge * 0.9) * cos(k1 * r + w1 * Time) + 0.095 * cos(k1 * r - w1 * Time * 0.93 + 1.7));
float2 off = P.xy - float2(0.011, -0.006);                          // a second system from where the spoon stands in it
float ro = length(off) + 1e-5;
g += off / ro * Shake * 0.085 * cos(k2 * ro - w2 * Time) * exp(-ro * 22.0);
g += Shake * 0.012 * float2(sin(Time * 13.0), cos(Time * 11.0));
g += dir * 0.9 * saturate((r - 0.0345) / 0.0030) * saturate((r - 0.0345) / 0.0030);     // it climbs the wall a little
Normal = normalize(float3(-g, 1.0));
return 0;
"""


STEAM_HLSL = r"""
// what rises from hot tea, hardly there: soft veils that climb, lean and thin out. UV: metres on the card (V runs down after the import), 0.085 x 0.15.
float2 q = float2(UV.x / 0.085, 1.0 - UV.y);
q.y = q.y / 0.15;
float t = Time * 0.13;
float3 slow = Wisps.SampleLevel(WispsSampler, float2(q.x * 0.30 + 0.1, 1.0 - (q.y * 0.40 - t * 0.55)), 2).rgb;
float lean = (slow.g - 0.5) * (0.25 + 0.9 * q.y);
float2 a = float2(q.x * 0.34 + lean * 0.8, 1.0 - (q.y * 0.36 - t));
float2 b = float2(q.x * 0.22 - lean * 0.6 + 0.4, 1.0 - (q.y * 0.26 - t * 0.7));
float body = smoothstep(0.38, 0.72, Wisps.SampleLevel(WispsSampler, b, 3).g);
float v = body * (0.55 + 0.75 * Wisps.SampleLevel(WispsSampler, a, 3).r);
float w = 0.20 + 0.18 * q.y;                                         // it spreads as it climbs
float side = exp(-pow(abs(q.x - 0.5 - lean * 0.35) / w, 2.0) * 1.5);
float up = smoothstep(0.02, 0.24, q.y) * pow(saturate(1.0 - q.y), 1.3);
float edge = smoothstep(0.0, 0.10, q.x) * smoothstep(0.0, 0.10, 1.0 - q.x);
Cover = v * side * up * edge * Share;
return float3(1.0, 0.70, 0.46) * 78.0 * Glow;                        // the lamp stands behind it and shines through: it is lighter than the table
"""


def custom(m, code, inputs, outs, kind=None, x=-400, name="TD kitchen"):
    """outs: (name, how many numbers)."""
    T = unreal.CustomMaterialOutputType
    F = {1: T.CMOT_FLOAT1, 2: T.CMOT_FLOAT2, 3: T.CMOT_FLOAT3, 4: T.CMOT_FLOAT4}
    c = H.ex(m, unreal.MaterialExpressionCustom, x, 0, code=code, output_type=F[kind or 3], description=name)
    ins = []
    for n in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    ao = []
    for n, k in outs:
        o = unreal.CustomOutput()
        o.set_editor_property("output_name", n)
        o.set_editor_property("output_type", F[k])
        ao.append(o)
    c.set_editor_property("additional_outputs", ao)
    return c


def local_position(m, y):
    return H.ex(m, unreal.MaterialExpressionLocalPosition, -1100, y)


def tex_object(m, name, y):
    return H.ex(m, unreal.MaterialExpressionTextureObject, -1100, y, texture=eal.load_asset(TEX + "/" + name))


def number(m, v, y):
    return H.ex(m, unreal.MaterialExpressionConstant, -800, y, r=v)


def colour(m, v, y):
    return H.ex(m, unreal.MaterialExpressionConstant3Vector, -800, y, constant=unreal.LinearColor(*v, 1.0))


def own_materials():
    # cd/m2: with the eye at EV 5.2 a white paper in the lamp's light has about 40
    glow("M_Cut_Bulb", (255, 190, 120), 3600.0)
    glow("M_Cut_GlowHood", (255, 222, 180), 620.0)
    glow("M_Cut_Digits", (255, 34, 18), 46.0)
    # the lamp's inside
    m = fresh("M_Cut_ShadeIn")
    c = custom(m, SHADE_HLSL, ("P", "Strength", "Glow"), ())
    H.link(local_position(m, 0), c, "P")
    H.link(scalar(m, "Strength", 120.0, 150), c, "Strength")
    H.link(scalar(m, "Glow", 1.0, 250), c, "Glow")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(colour(m, (0.70, 0.67, 0.60), 300), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(number(m, 0.62, 420), "", MP.MP_ROUGHNESS)
    ready(m)
    # the window
    m = fresh("M_Cut_Window")
    c = custom(m, WINDOW_HLSL, ("UV", "Street", "Rain", "Time", "Strength", "Glow", "Rel", "See"), (("Slope", 3),))
    k = H.ex(m, unreal.MaterialExpressionSubtract, -1250, 1000)
    H.link(H.ex(m, unreal.MaterialExpressionWorldPosition, -1500, 1000), k, "A")
    H.link(H.ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, 1100), k, "B")
    H.link(k, c, "See")
    # from the pane's own origin, along the world's axes ("Actor Position" would give the actor that the pane hangs on)
    k = H.ex(m, unreal.MaterialExpressionTransform, -1250, 1200, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    H.link(H.ex(m, unreal.MaterialExpressionLocalPosition, -1500, 1200), k, "")
    H.link(k, c, "Rel")
    H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, 0), c, "UV")
    H.link(tex_object(m, "T_Cut_Outside_BC", 100), c, "Street")
    H.link(tex_object(m, "T_Cut_Rain_M", 300), c, "Rain")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 500), c, "Time")
    H.link(scalar(m, "Strength", 40.0, 600), c, "Strength")
    H.link(scalar(m, "Glow", 1.0, 700), c, "Glow")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(c, "Slope", MP.MP_NORMAL)
    mel.connect_material_property(colour(m, (0.004, 0.004, 0.005), 800), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(number(m, 0.06, 900), "", MP.MP_ROUGHNESS)
    ready(m)
    # the tea
    m = fresh("M_Cut_Tea")
    m.set_editor_property("tangent_space_normal", False)                   # the shader gives it as the mug stands
    c = custom(m, TEA_HLSL, ("P", "Time", "Shake"), (("Normal", 3),))
    k = H.ex(m, unreal.MaterialExpressionMultiply, -900, 0, const_b=0.01)
    H.link(local_position(m, 0), k, "A")
    H.link(k, c, "P")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 200), c, "Time")
    H.link(scalar(m, "Shake", 0.0, 300), c, "Shake")
    mel.connect_material_property(c, "Normal", MP.MP_NORMAL)
    mel.connect_material_property(colour(m, (0.064, 0.026, 0.0100), 800), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(number(m, 0.05, 900), "", MP.MP_ROUGHNESS)
    mel.connect_material_property(number(m, 0.30, 960), "", MP.MP_SPECULAR)
    ready(m)
    # the marks on the table
    m = fresh("M_Cut_Marks")
    props(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_MODULATE, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    t = H.ex(m, unreal.MaterialExpressionTextureSample, -700, 0, texture=eal.load_asset(TEX + "/T_Cut_Marks_M"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_property(t, "RGB", MP.MP_EMISSIVE_COLOR)
    ready(m)
    # steam
    m = fresh("M_Cut_Steam")
    props(m, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    c = custom(m, STEAM_HLSL, ("UV", "Wisps", "Time", "Share", "Glow"), (("Cover", 1),))
    H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, 0), c, "UV")
    H.link(tex_object(m, "T_Cut_Steam_M", 100), c, "Wisps")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 250), c, "Time")
    H.link(scalar(m, "Share", 0.22, 350), c, "Share")
    H.link(scalar(m, "Glow", 1.0, 450), c, "Glow")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(c, "Cover", MP.MP_OPACITY)
    ready(m)
    try:
        import td_ue_kitchen_glass as G
    except ImportError:
        for n in ("M_Cut_Glass", "M_Cut_GlassWater", "M_Cut_Caustic"):
            glow(n, (120, 120, 120), 0.0, 0.05)
        return
    G.build(types.SimpleNamespace(**globals()))                             # the editor does not list a running script among the modules


def clean(name):
    """One of the kit's finishes as it was before the fall: no plaster dust, half the grime. Returns the path."""
    D = H.D
    if name in D.LININGS:
        return H.MATS + "/" + name                                         # its dust is in the mesh, and these meshes have none
    if name not in D.MATERIALS:
        return MATS + "/" + name if eal.does_asset_exist(MATS + "/" + name) else None
    path = MATS + "/Clean/" + name + "_C"
    if not eal.does_asset_exist(path):
        mi = tools.create_asset(name + "_C", MATS + "/Clean", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, eal.load_asset(H.MATS + "/M_Home_Surface"))
        surface(mi, D.MATERIALS[name])
    return path


def surface(mi, d, tex=None):
    s = d.get("s", 0.53)
    su, sv = (s if isinstance(s, tuple) else (s, s)) if s else (1.0, 1.0)

    def vec(n, v):
        mel.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(*v))
    vec("Tile", (1.0 / su, 1.0 / sv, 0.0, 0.0))
    for n, key, end in (("BC", "t", "BC"), ("N", "n", "N")):
        if d.get(key):
            t = eal.load_asset("%s/%s" % (TEX, tex)) if tex and key == "t" else eal.load_asset("%s/T_Home_%s_%s" % (H.TEX, d[key], end))
            if t is None:
                unreal.log_warning("%s no texture %s for %s" % (TAG, d[key], mi.get_name()))
            else:
                mel.set_material_instance_texture_parameter_value(mi, n, t)
    vec("Tint", (*H.lin(d.get("c", "#ffffff")), 1.0))
    vec("Tint2", (*H.lin(d.get("c2", d.get("c", "#ffffff"))), 1.0))
    e, amt = d.get("e", ("#808080", 0.0))
    vec("Edge", (*H.lin(e), 1.0))
    vec("P1", (d.get("k", 1.0), d["r"], d.get("m", 0.0), amt * 0.35))
    vec("P2", (d.get("d", 0.7) * 0.42, 0.0015, 1.0 if "n" in d else 0.0, 0.0))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)


OWN = {     # what only this room has, in the terms of blender/td_home_data.py
    "M_Cut_Crumb": dict(t="Ph_Plaster", s=(0.05, 0.05), c="#b98a4c", k=0.9, r=0.95), "M_Cut_Crust": dict(t="Ph_Plaster", s=(0.06, 0.06), c="#7d4a20", k=0.95, r=0.9),
    "M_Cut_Card": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#c9c3b2", k=0.4, r=0.92), "M_Cut_News": dict(t="x", s=0, c="#ffffff", r=0.95, d=0.2), "M_Cut_NewsBack": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#c4bfb0", k=0.4, r=0.95, d=0.3),
    "M_Cut_Print": dict(t="x", s=0, c="#ffffff", r=0.55, d=0.2), "M_Cut_Apple": dict(t="Ph_Smudge", s=(0.10, 0.10), c="#84190f", c2="#9a3a14", k=0.75, r=0.42, d=0.3),
    "M_Cut_AppleB": dict(t="Ph_Smudge", s=(0.10, 0.10), c="#7c8a26", c2="#93902e", k=0.7, r=0.42, d=0.3), "M_Cut_Orange": dict(t="Ph_Plaster", s=(0.05, 0.05), c="#d2660c", k=0.3, r=0.52, d=0.3),
    "M_Cut_Knit": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.16, 0.16), c="#56667c", c2="#4f5e74", k=0.8, r=0.96, d=0.3), "M_Cut_Towel": dict(t="Ph_Linen", n="Ph_Linen", s=(0.25, 0.25), c="#c9c2b0", c2="#b9b6a4", k=0.8, r=0.96, d=0.3),
    "M_Cut_Tablet": dict(t="Ph_Smudge", s=(0.05, 0.05), c="#e9e7e0", k=0.15, r=0.55, d=0.2), "M_Cut_Blister": dict(t="Ph_Smudge", s=(0.05, 0.05), c="#b9bcbc", k=0.3, r=0.24, d=0.2),
    "M_Cut_Soap": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#1f6b3f", k=0.3, r=0.30, d=0.3), "M_Cut_ShardEdge": dict(t="Ph_Plaster", s=(0.1, 0.1), c="#ddd6c6", k=0.4, r=0.9, d=0.2)}


def materials():
    own_materials()
    for name, d in OWN.items():
        path = MATS + "/" + name
        mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, eal.load_asset(H.MATS + "/M_Home_Surface"))
        surface(mi, d, {"M_Cut_News": "T_Cut_News_BC", "M_Cut_Print": "T_Cut_Print_BC"}.get(name))
    log("%d materials of its own" % len(OWN))


def rub(mu):
    """How slippery a thing is. The lower of two that touch counts, so the things decide and not the floor."""
    name = "PM_Cut_%02d" % round(mu * 100)
    path = MATS + "/" + name
    pm = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
    low = unreal.FrictionCombineMode.MIN
    props(pm, friction=mu, static_friction=mu * 1.08, restitution=0.08 if mu < 0.4 else 0.05, override_friction_combine_mode=True, friction_combine_mode=low, override_restitution_combine_mode=True, restitution_combine_mode=low)
    eal.save_loaded_asset(pm, False)
    return pm


# ------------------------------------------------------------------ meshes
# the flat cards and the glass cannot be Nanite; what the close-up shows from 40 cm must not be simplified by it, nor for the ray-traced shadow
NOT_NANITE = ("SM_Cut_Mug", "SM_Cut_Strip", "SM_Cut_Tablet", "SM_Cut_Medicine", "SM_Cut_Clock", "SM_Cut_PlateCrumbs", "SM_Cut_Bowl", "SM_Cut_Glass", "SM_Cut_GlassWater", "SM_Cut_Tea", "SM_Cut_Pane", "SM_Cut_Caustic", "SM_Cut_Steam", "SM_Cut_Marks", "SM_Cut_Clock213", "SM_Cut_Clock214")


def meshes(lay):
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(H.CVAR) or "")
    if prev:
        unreal.SystemLibrary.execute_console_command(H.world(), "%s 0" % H.CVAR)
    names = sorted(n for n in lay["meshes"] if not ONLY or n in ONLY)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in names:                                                        # an import over the old asset keeps its order of materials and adds its hulls to the old ones
        if eal.does_asset_exist(MESH + "/" + n):
            eal.delete_asset(MESH + "/" + n)
    todo = []
    for n in names:
        t = H.fbx_task(n)
        t.set_editor_property("filename", os.path.join(SRC, n + ".fbx"))
        t.set_editor_property("destination_path", MESH)
        t.get_editor_property("options").get_editor_property("static_mesh_import_data").set_editor_property("build_nanite", n not in NOT_NANITE)
        todo.append(t)
    tools.import_asset_tasks(todo)
    if prev:
        unreal.SystemLibrary.execute_console_command(H.world(), "%s %s" % (H.CVAR, prev))
    lost = set()
    for n in names:
        m = eal.load_asset(MESH + "/" + n)
        if m is None:
            unreal.log_error("%s FAILED: mesh %s" % (TAG, n))
            continue
        want = lay["meshes"][n][1]
        got = sme.get_convex_collision_count(m) + sme.get_simple_collision_count(m)
        if got != want:
            unreal.log_warning("%s %s has %d hulls instead of %d" % (TAG, n, got, want))
        sms = list(m.get_editor_property("static_materials"))
        for sm in sms:
            slot = str(sm.get_editor_property("material_slot_name")).split(".")[0]
            path = clean(slot)
            if path:
                sm.set_editor_property("material_interface", eal.load_asset(path))
            else:
                lost.add(slot)
        m.set_editor_property("static_materials", sms)
        ns = m.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", n not in NOT_NANITE)
        m.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(m, False)
    log("%d meshes; no material for %s" % (len(names), sorted(lost)))


def tidy(lay):
    """Takes away what an earlier run made and this room no longer has."""
    slots = {q for v in lay["meshes"].values() for q in v[2]}
    keep = {MESH + "/" + n for n in lay["meshes"]} | {MATS + "/" + q for q in slots}
    for folder, start in ((MESH, "SM_"), (MATS, "M_")):
        for p in eal.list_assets(folder, False, False):
            p = str(p).split(".")[0]
            if p.split("/")[-1].startswith(start) and p not in keep:
                log("away: %s %s" % (p, eal.delete_asset(p)))


def dressed(name):
    """A mesh of the home kit, and its finishes without the dust: (mesh, [materials])."""
    m = eal.load_asset(KIT + name)
    if m is None:
        unreal.log_error("%s FAILED: no kit mesh %s" % (TAG, name))
        return None, []
    out = []
    for sm in m.get_editor_property("static_materials"):
        mi = sm.get_editor_property("material_interface")
        p = clean(mi.get_name()) if mi else None
        out.append(eal.load_asset(p) if p else mi)
    return m, out


# ------------------------------------------------------------------ the level
def at(p):
    return unreal.Vector(100.0 * p[0], -100.0 * p[1], 100.0 * p[2])


MADE_OF = (("China", ("Mug", "Plate", "Cup_", "Bowl")), ("Glass", ("Glass",)), ("Metal", ("Kettle", "Pan", "Can", "Bin", "Toaster", "Cooker", "Microwave")), ("Wood", ("Table", "Chair", "Clock")))


def made_of(label):
    return next((k for k, v in MADE_OF if any(label.startswith(q) for q in v)), "Soft")


def settled(lay):
    """Where the loose things came to rest when physics had them for some seconds (measured in the lab level): label -> x, y, z, pitch, yaw, roll.
    A thing that stands somewhere else in the layout than it did then is left out."""
    f = os.path.join(SRC, "TD_Cut_Settled.json")
    if not os.path.exists(f) or os.environ.get("TD_KITCHEN_UNSETTLED"):
        return {}
    with open(f, encoding="utf-8") as fh:
        was = json.load(fh)
    now = {o["label"]: [round(q, 4) for q in o["p"]] + [o["yaw"]] for o in lay["loose"]}
    return {k: v["rest"] for k, v in was.items() if now.get(k) == v["from"]}


def level(lay, path, lab=False):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if eal.does_asset_exist(path):
        les.load_level(path)
        for a in eas.get_all_level_actors():
            eas.destroy_actor(a)
    else:
        les.new_level(path)
    MOV = unreal.ComponentMobility.MOVABLE
    KEEP = unreal.AttachmentRule.KEEP_WORLD
    made = {}

    def put(cls, label, p, yaw=0.0, tags=(), folder="Kitchen"):
        a = eas.spawn_actor_from_class(cls, at(p), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-yaw))
        a.set_actor_label("Kitchen_" + label)
        a.set_folder_path(folder)
        a.tags = list(tags)
        made[label] = a
        return a

    def thing(o, folder):
        a = put(unreal.StaticMeshActor, o["label"], o["p"], o["yaw"], o["tags"], folder)
        c = a.static_mesh_component
        c.set_mobility(MOV)
        if o["mesh"].startswith("Cut_"):
            c.set_static_mesh(eal.load_asset(MESH + "/SM_" + o["mesh"]))
        else:
            m, mats = dressed(o["mesh"])
            c.set_static_mesh(m)
            for i, x in enumerate(mats):
                c.set_material(i, x)
        c.set_collision_profile_name("BlockAllDynamic")
        return a, c

    root = put(unreal.TargetPoint, "Root", lay["root"], 0.0, ["Cut_Root"])
    root.root_component.set_mobility(MOV)
    made["root"] = root
    hard = rub(0.50)
    n = {"room": 0, "loose": 0}
    for o in lay["room"]:
        a, c = thing(o, "Kitchen/Room")
        c.set_phys_material_override(hard)
        a.attach_to_actor(root, "", KEEP, KEEP, KEEP, False)
        n["room"] += 1
    rest = settled(lay)
    for o in lay["loose"]:
        a, c = thing(o, "Kitchen/Loose")
        if o["label"] in rest:
            x, y, z, pitch, yaw, roll = rest[o["label"]]
            a.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), False, True)
        a.tags = [o["tags"][0], made_of(o["label"])] + o["tags"][1:]
        c.set_collision_profile_name("PhysicsActor")
        c.set_phys_material_override(rub(o["mu"]))
        c.set_mass_override_in_kg("None", float(o["kg"]), True)
        c.set_use_ccd(o["kg"] < 2.5)
        c.set_simulate_physics(lab and LABKIND == "still")
        c.set_editor_property("cast_shadow", o["label"] != "Glass")
        n["loose"] += 1
    for o in lay["other"]:
        a, c = thing(o, "Kitchen/Parts")
        if o.get("on") in rest:                                            # it goes where the thing went that it belongs to
            was = next(q for q in lay["loose"] if q["label"] == o["on"])
            old = unreal.Transform(location=at(was["p"]), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=-was["yaw"]))
            t = unreal.MathLibrary.compose_transforms(unreal.MathLibrary.make_relative_transform(a.get_actor_transform(), old), made[o["on"]].get_actor_transform())
            a.set_actor_transform(t, False, True)
        c.set_phys_material_override(hard)
        if "Cut_Door" not in o["tags"]:
            c.set_collision_profile_name("NoCollision")
        if "Cut_Shard" in o["tags"]:
            c.set_phys_material_override(rub(o["mu"]))
            c.set_mass_override_in_kg("None", float(o["kg"]), True)
            c.set_use_ccd(True)
        if {"Cut_Water", "Cut_Glow", "Cut_Marks"} & set(o["tags"]) and o["label"] != "Lamp":
            c.set_editor_property("cast_shadow", False)
        if o.get("hidden"):
            a.set_actor_hidden_in_game(True)
        if o.get("on"):
            a.attach_to_actor(made[o["on"]], "", KEEP, KEEP, KEEP, False)
    for lb in ("Pane", "HoodLens"):
        made[lb].static_mesh_component.set_editor_property("cast_shadow", False)
    # ---- light
    U = unreal.LightUnits
    DOWN = unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0)
    TRACED = unreal.CastRayTracedShadow.ENABLED
    lamps = {   # class, which way it shines, its colour, and the rest; only the lamp's soft shadows are ray-traced, the two weak fills have none
        "Lamp_Light": (unreal.SpotLight, DOWN, "lamp", dict(intensity=205.0, outer_cone_angle=71.0, inner_cone_angle=44.0, source_radius=2.2, attenuation_radius=700.0, indirect_lighting_intensity=1.5, cast_raytraced_shadow=TRACED)),
        "Lamp_Spill": (unreal.PointLight, DOWN, "lamp", dict(intensity=7.0, source_radius=5.0, attenuation_radius=600.0, cast_shadows=False)),
        "Hood_Light": (unreal.SpotLight, DOWN, "hood", dict(intensity=42.0, outer_cone_angle=74.0, inner_cone_angle=30.0, source_radius=2.0, source_length=12.0, attenuation_radius=400.0)),
        "Hall_Light": (unreal.RectLight, unreal.Rotator(roll=0.0, pitch=-38.0, yaw=38.0), "hall", dict(intensity=95.0, source_width=50.0, source_height=60.0, attenuation_radius=900.0)),
        "Window_Glow": (unreal.RectLight, unreal.Rotator(roll=0.0, pitch=-12.0, yaw=90.0), "street", dict(intensity=5.0, source_width=120.0, source_height=70.0, attenuation_radius=700.0, cast_shadows=False))}
    for l in lay["lights"]:
        cls, turn, tint, more = lamps[l["label"]]
        a = put(cls, l["label"], l["p"], 0.0, l["tags"], "Kitchen/Light")
        a.set_actor_rotation(turn, False)
        k = a.light_component
        k.set_mobility(MOV)
        props(k, intensity_units=U.CANDELAS, light_color=unreal.Color(r=KELVIN[tint][0], g=KELVIN[tint][1], b=KELVIN[tint][2], a=255), use_temperature=False, volumetric_scattering_intensity=0.0, **more)
        a.attach_to_actor(made[l["on"]], "", KEEP, KEEP, KEEP, False)
    # ---- the eye: one brightness for the whole room, a warm evening's
    pp = put(unreal.PostProcessVolume, "Eye", (-0.85, 0.0, 1.4))
    pp.set_actor_scale3d(unreal.Vector(2.75, 1.95, 1.6))
    props(pp, unbound=False, priority=20.0, blend_radius=0.0)
    st = pp.get_editor_property("settings")
    ev = float(lay.get("ev", 5.2))
    for k, v in (("auto_exposure_min_brightness", ev), ("auto_exposure_max_brightness", ev), ("auto_exposure_bias", 0.0), ("bloom_intensity", 0.55), ("vignette_intensity", 0.42), ("film_grain_intensity", 0.18),
                 ("white_temp", 5700.0), ("lumen_final_gather_quality", 1.0), ("lumen_scene_lighting_quality", 1.0), ("lumen_reflection_quality", 1.0), ("motion_blur_amount", 0.4)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)
    # ---- the two cameras
    for nm, c in lay["cams"].items():
        a = put(unreal.CineCameraActor, "Cam_" + nm, c["p"], 0.0, [c["tag"]])
        a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(at(c["p"]), at(c["at"])), False)
        k = a.get_cine_camera_component()
        fb = k.get_editor_property("filmback")
        fb.set_editor_property("sensor_width", 36.0)
        fb.set_editor_property("sensor_height", 20.25)
        k.set_editor_property("filmback", fb)
        k.set_editor_property("current_focal_length", 18.0 / math.tan(math.radians(c["fov"] / 2)))
        k.set_editor_property("current_aperture", 4.0)
        fs = k.get_editor_property("focus_settings")
        fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
        fs.set_editor_property("manual_focus_distance", 100.0 * c["focus"])
        k.set_editor_property("focus_settings", fs)
    if lab:
        laboratory(lay, put)
    if lab:
        log("names %s" % json.dumps({a.get_name(): l for l, a in made.items() if isinstance(a, unreal.StaticMeshActor)}))
    ok = les.save_current_level()
    log("%s: %d fixed, %d loose, %d other parts, %d lights; saved %s" % (path.split("/")[-1], n["room"], n["loose"], len(lay["other"]), len(lay["lights"]), ok))


def laboratory(lay, put):
    """The room by itself with the cutscene's own actors: shot close (7 s, it trembles), shot wide (8 s, it drops three times, to 18 degrees)."""
    put(unreal.PlayerStart, "Start", (-3.0, 0.9, 1.0))
    if not hasattr(unreal, "TDCutscene"):
        log("no cutscene in this build")
        return
    put(unreal.TDCutRoom, "CutRoom", (0.0, 0.0, 0.0))
    cut = put(unreal.TDCutscene, "Cutscene", (0.0, 0.0, 0.0))
    shots, cues = [], []
    for nm, sec, share, fst in (("close", 7.0, 0.0, 5.0), ("wide", 8.0, 0.62, 5.6)):
        c, s, k = lay["cams"][nm], unreal.TDCutShot(), unreal.TDCutKey()
        for q, v in (("time", 0.0), ("at", at(c["p"])), ("look_at", at(c["at"])), ("fov", c["fov"])):
            k.set_editor_property(q, v)
        for q, v in (("name", nm), ("seconds", sec), ("hand", 0.15), ("aperture", fst), ("focus", 100.0 * c["focus"]), ("room_share", share), ("keys", [k])):
            s.set_editor_property(q, v)
        shots.append(s)
    C = unreal.TDCut
    for shot, t, do, amount, sec, where in (("close", 1.4, "ROOM_SHAKE", 0.10, 1.2, 0), ("close", 2.9, "ROOM_SHAKE", 0.45, 2.3, 0), ("close", 5.2, "ROOM_SHAKE", 0.9, 0.9, 0), ("wide", 0.02, "ROOM_LOOSE", 1.0, 0.0, 0),
                                            ("wide", 0.45, "ROOM_TILT", 6.5, 0.34, 1), ("wide", 1.45, "ROOM_TILT", 12.5, 0.75, 1), ("wide", 2.75, "ROOM_TILT", 18.0, 0.95, 1), ("wide", 4.7, "ROOM_DARK", 0.0, 2.0, 0)):
        if LABKIND == "still":
            continue
        q = unreal.TDCutCue()
        for a, v in (("shot", shot), ("time", t), ("do", getattr(C, do)), ("amount", amount), ("seconds", sec), ("where", unreal.Vector(where, 0, 0))):
            q.set_editor_property(a, v)
        cues.append(q)
    props(cut, shots=shots, cues=cues, play_at_start=False)


def main():
    with open(os.path.join(SRC, "TD_Cut_Kitchen.json"), encoding="utf-8") as f:
        lay = json.load(f)
    if "assets" in STEPS or "materials" in STEPS:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Engine/Maps/Entry")      # nothing holds on to the old meshes
    if "materials" in STEPS or ("assets" in STEPS and not ONLY):
        textures()
        materials()
    if "assets" in STEPS:
        meshes(lay)
    if "tidy" in STEPS:
        tidy(lay)
    if "level" in STEPS:
        level(lay, LEVEL)
    if "lab" in STEPS:
        level(lay, LAB, True)


if not os.environ.get("TD_KITCHEN_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
