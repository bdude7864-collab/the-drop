# THE DROP - imports the baked kit texture sets and rebuilds the matching kit materials with them.
# Console:  py "C:/THE_DROP/unreal/Python/td_ue_textured_materials.py"
#
# Texture sets come from blender/td_bake_tiles.py: T_HC_<X>_BC (sRGB), _ORM (AO, roughness, metallic) and
# _N (DirectX green), each one tile of TILE_M metres. A material whose set is not baked yet keeps its
# blockout version (td_ue_blockout_materials.py). City weathering (dirt streaks down every wall, the dark splash-back
# band at the foot of street walls) is in DEPTH_WEAR_HLSL too, at any depth. Depth wear stays live in the material,
# from world Z: the same
# layers and numbers as blender/td_depth_wear.py (grime, wet seeps, biofilm, silt, mineral crust; see DEPTH_WEAR_HLSL),
# tuned in one place, MPC_TD_World. So does the dust that settles on every face that looks up (more of it deeper down,
# until the ground gets wet and silt takes over).
#
# UVs: the kit's UVs are in metres, and Unreal's FBX import flips V (V' = 1 - v). Sampling at
# V' * 1/tile + (1 - 1/tile) lands on exactly the texel Blender used, so the bond lines up with the
# openings the way it does in the Blender renders.
import os
import sys
import unreal

TAG = "[TD textured]"
TEX_SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "textures")
TEX_SCANS = os.path.join(os.path.dirname(TEX_SRC), "scans")     # tiles of photographed surfaces (td_scan_brick.py, td_scan_ground.py) go before the baked ones
TEX_DST = "/Game/TheDrop/Textures/HC"
MAT_DIR = "/Game/TheDrop/Materials/HC"
FLOOR_CM = 65000.0
# SurfaceZ (cm, the street), FullWearDepth (m, the sinkhole floor) and DepthPreview (m added everywhere, to look at a
# deeper layer's wear on these buildings: 0 in the game)
MPC_PATH = "/Game/TheDrop/Materials/MPC_TD_World"
MPC_PARAMS = (("SurfaceZ", 0.0), ("FullWearDepth", 650.0), ("DepthPreview", 0.0))
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"     # TD_Weather in the game sets it
WEATHER_PARAMS = (("Wetness", 0.0), ("Puddles", 0.0), ("Gloom", 0.0), ("Rain", 0.0), ("Night", 0.0),
                  ("Blackout", 0.0))
WEATHER_VECTORS = (("HoleCentre", (7930.0, -3126.0, 0.0, 0.0)),)     # cm: Blackout reaches out from here
# what the rain does to a material: (porosity, standing water, how much of the wetness it has where the rain does not reach).
# Rooms are made of the same concrete, plaster and paint as the outside: the rain map (td_ue_rain.py) keeps them dry
WET = {"M_REF_Asphalt": (0.85, True, 0.0), "M_HC_Brick": (0.7, False, 0.5), "M_HC_Concrete": (0.6, False, 0.0),
       "M_HC_BrokenCore": (0.7, False, 0.0), "M_HC_BrokenBrick": (0.7, False, 0.0), "M_HC_Plaster": (0.45, False, 0.0), "M_HC_FramePaint": (0.10, False, 0.0),
       "M_HC_SteelPaint": (0.12, False, 0.0), "M_HC_RebarTorn": (0.45, False, 0.0)}
WET_HLSL = r"""
// rain: porous stone darkens and loses its roughness; standing water collects in broad patches on flat ground,
// mirror-smooth and darker. It reaches the street, not 15 m down the hole.
float exposed = saturate(1.0 - (SZ - WZ) / 1500.0);
float up = saturate(Up);
float w = saturate(Wet) * lerp(0.4, 1.0, up) * exposed;
float p = saturate(Pud) * saturate((Pn - (1.0 - 0.5 * saturate(Pud))) * 8.0) * pow(up, 16.0) * exposed;
OutRough = lerp(lerp(Rough, 0.22, w * 0.85), 0.03, p);
Puddle = p;
return Base * lerp(1.0, 1.0 - 0.5 * Porosity, w) * lerp(1.0, 0.8, p);
"""
# blender/td_depth_wear.py, NG_TD_DepthWear, line for line: wear = sqrt(depth / full) + bias; masks are Blender
# Noise Textures in world metres (normalised fBm, lacunarity 2; at most 4 octaves here). Nothing is computed above
# ground: the branch skips it all at the street.
DEPTH_WEAR_HLSL = r"""
struct TDWear
{
    float3 Hash(float3 p)
    {
        p = frac(p * float3(0.1031, 0.1030, 0.0973));
        p += dot(p, p.yxz + 33.33);
        return frac((p.xxy + p.yxx) * p.zyx) * 2.0 - 1.0;
    }
    float Corner(float3 i, float3 f, float3 o)
    {
        float3 g = Hash(i + o);
        return dot(g * rsqrt(max(dot(g, g), 1e-6)), f - o);
    }
    float Perlin(float3 p)
    {
        float3 i = floor(p);
        float3 f = p - i;
        float3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        float a = lerp(Corner(i, f, float3(0, 0, 0)), Corner(i, f, float3(1, 0, 0)), u.x);
        float b = lerp(Corner(i, f, float3(0, 1, 0)), Corner(i, f, float3(1, 1, 0)), u.x);
        float c = lerp(Corner(i, f, float3(0, 0, 1)), Corner(i, f, float3(1, 0, 1)), u.x);
        float d = lerp(Corner(i, f, float3(0, 1, 1)), Corner(i, f, float3(1, 1, 1)), u.x);
        return 1.389 * lerp(lerp(a, b, u.y), lerp(c, d, u.y), u.z);
    }
    float Noise(float3 p, float detail, float roughness)
    {
        float freq = 1.0, amp = 1.0, total = 0.0, sum = 0.0;
        int octaves = (int)min(detail, 3.0);
        [loop] for (int k = 0; k <= octaves; k++)
        {
            sum += Perlin(p * freq) * amp;
            total += amp;
            amp *= roughness;
            freq *= 2.0;
        }
        return 0.5 * sum / total + 0.5;
    }
    float Range(float v, float a, float b) { return saturate((v - a) / (b - a)); }
};
TDWear W;
float3 Pm = P * 0.01;
float depthM = (SurfaceZ - P.z) * 0.01 + Preview;
float wear = saturate(sqrt(saturate(max(depthM, 0.0) / max(FullWear, 1.0))) + Bias);
Wear = wear;
Dry = 1.0 - W.Range(wear, 0.15, 0.6);
OutRough = Rough;
float3 alb = Albedo;
// City weathering, at any depth. Rain carries dirt down every wall in long faint streaks, patchy across a facade;
// at the foot of street walls a dark band of splash-back and rising damp, its top edge ragged, about 0.3-1 m up.
// (The hanging block, Bias > 0.05, no longer stands on its street, so it gets no band.)
float wallsW = W.Range(abs(N.z), 0.6, 0.25);
float streaks = W.Range(W.Noise(Pm * float3(2.5, 2.5, 0.18), 1.0, 0.5), 0.52, 0.72) * W.Range(W.Noise(Pm * 0.12, 1.0, 0.5), 0.40, 0.65);
float heightM = (P.z - SurfaceZ) * 0.01;
float bandTop = 0.3 + 0.7 * W.Noise(Pm * float3(1.6, 1.6, 0.0), 1.0, 0.5);
float splash = (Bias < 0.05 ? 1.0 : 0.0) * wallsW * W.Range(heightM, -0.3, -0.1) * (1.0 - W.Range(heightM, bandTop * 0.4, bandTop));
alb *= 1.0 - wallsW * streaks * 0.14;
alb = lerp(alb, alb * float3(0.60, 0.58, 0.53), splash * 0.7);
OutRough = lerp(OutRough, min(1.0, OutRough + 0.12), splash);
[branch] if (wear > 0.001)
{
    float blot = W.Range(W.Noise(Pm * 0.35, 4.0, 0.55), 0.38, 0.72);
    float seep = W.Range(W.Noise(Pm * float3(5.0, 5.0, 0.22), 3.0, 0.5), 0.47, 0.70);
    float seep2 = W.Range(W.Noise(Pm * float3(9.0, 9.0, 0.35), 4.0, 0.55), 0.52, 0.74);
    float patchy = W.Range(W.Noise(Pm * 1.3, 5.0, 0.6), 0.42, 0.66);
    float up = W.Range(N.z, 0.45, 0.9);
    float walls = W.Range(abs(N.z), 0.7, 0.35);
    float grime = W.Range(wear, 0.0, 0.7) * (blot * 0.75 + 0.25);
    float wet = saturate(W.Range(wear, 0.25, 0.8) * max(seep, blot * 0.6));
    float film = saturate(W.Range(wear, 0.35, 0.9) * max(seep, patchy * 0.5) * W.Range(W.Noise(Pm * 4.0, 6.0, 0.6), 0.35, 0.58));
    float crust = saturate(W.Range(wear, 0.55, 1.0) * seep2 * walls * W.Range(W.Noise(Pm * 0.9, 3.0, 0.55), 0.45, 0.7));
    float silt = saturate(W.Range(wear, 0.15, 0.75) * up * W.Range(W.Noise(Pm * 2.5, 5.0, 0.55), 0.30, 0.60));
    alb = lerp(alb, alb * float3(0.38, 0.35, 0.31), grime);
    alb = lerp(alb, alb * float3(0.45, 0.44, 0.42), wet * 0.85);
    alb = lerp(alb, float3(0.030, 0.040, 0.026), film * 0.92);
    alb = lerp(alb, float3(0.105, 0.085, 0.060), silt * 0.85);
    alb = lerp(alb, float3(0.47, 0.455, 0.41), crust * 0.9);
    float r = lerp(Rough, 0.16, max(wet, film) * 0.85);
    r = lerp(r, 0.92, silt);
    OutRough = lerp(r, 0.78, crust);
}
return alb;
"""
# what settles on faces that look up (sills, ledges, balcony tops, rubble): city grime at the street, rock dust and
# debris deeper down. Mid grey so it reads on pale stone and dark steel alike.
DUST = (0.26, 0.252, 0.24)
# less where traffic and rain keep it clean
DUST_SCALE = {"M_REF_Asphalt": 0.35}
# material: tile size in metres (must match TILES in td_bake_tiles.py)
TEXTURED = {"M_HC_Brick": 4.0, "M_HC_Concrete": 4.0, "M_HC_Plaster": 4.0, "M_HC_FramePaint": 2.0,
            "M_HC_SteelPaint": 4.0, "M_HC_BrokenCore": 2.0, "M_HC_BrokenBrick": 2.0, "M_HC_Rebar": 1.0, "M_HC_RebarTorn": 1.0, "M_HC_FoundationSoiled": 4.0,
            "M_REF_Asphalt": 4.0}
# materials whose texture set has another name: the street keeps the kit's material name (the street, the rim and
# the asphalt debris slabs use it) and gets the asphalt baked from blender/td_asphalt.py
TEX_BASE = {"M_REF_Asphalt": "T_HC_Asphalt", "M_HC_RebarTorn": "T_HC_Rebar"}
# materials whose colour is in the mesh's vertices; the texture, divided by its mean colour (linear), only gives it grain. M_HC_RebarTorn: the bars that
# stick out of the broken floors (blender/td_hc_rebar.py), with rust and mill scale in patches and cement paste near the slab
OWN_COLOUR = {"M_HC_RebarTorn": (0.1776, 0.0820, 0.0359)}
# materials that wear a photographed texture which is in the project already instead of a set of their own: its colour (the alpha says how dull),
# its normal map, the picture's width in metres, its mean brightness (linear) and a tint.
# To put M_HC_BrokenCore back as it was before 22 December 2026 (T_HC_BrokenCore_BC, _ORM and _N, one drawn tile of 2 m, blender/td_bake_tiles.py, which
# are still there), take its line out here and run the script with TD_TEXTURED_ONLY=M_HC_BrokenCore.
# M_HC_BrokenBrick (new that day) is the same surface in fired clay's colours, for the broken ends of the brick walls, which had worn M_HC_BrokenCore.
FRACTURE = ("/Game/TheDrop/Props/Home/Textures/T_Home_Ph_Fracture_BC", "/Game/TheDrop/Props/Home/Textures/T_Home_Ph_Fracture_N", 0.9, 0.224)
SHARED = {"M_HC_BrokenCore": FRACTURE + ((1.35, 1.28, 1.24),), "M_HC_BrokenBrick": FRACTURE + ((1.38, 0.70, 0.50),)}
SLOTS = {"/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Wall_Solid_Broken_" + k: ("M_HC_BrokenCore", "M_HC_BrokenBrick") for k in ("Hi", "Lo")}      # mesh: slot name, material
SHARED_HLSL = r"""
// a photographed surface at three sizes, each turned against the others: the picture itself, the same from some way off, and slow
// changes of tone, so that a whole cliff of it shows no repeat. UV: metres. Dist: cm
float2 a = UV / Size;
float2 b = float2(0.8 * UV.x + 0.6 * UV.y, 0.8 * UV.y - 0.6 * UV.x) / (Size * 4.3);
float2 c = float2(0.94 * UV.y - 0.34 * UV.x, 0.94 * UV.x + 0.34 * UV.y) / (Size * 17.0);
float4 t = Texture2DSample(Tex, TexSampler, a);
float3 t2 = Texture2DSample(Tex, TexSampler, b).rgb;
float3 k = float3(0.2126, 0.7152, 0.0722) / Mean;
float far = saturate((Dist - 700.0) / 2600.0);
float3 col = lerp(t.rgb, t2, 0.7 * far) * lerp(1.0, dot(t2, k), 0.45 * (1.0 - far)) * lerp(1.0, dot(Texture2DSample(Tex, TexSampler, c).rgb, k), 0.5);
OutRough = clamp(0.93 + (t.a - 0.5) * 0.16, 0.8, 1.0);
float3 n1 = UnpackNormalMap(Texture2DSample(NTex, NTexSampler, a)).xyz;
float3 n2 = UnpackNormalMap(Texture2DSample(NTex, NTexSampler, b)).xyz;
n2.xy = float2(0.8 * n2.x - 0.6 * n2.y, 0.6 * n2.x + 0.8 * n2.y);
OutN = normalize(float3(n1.xy * (1.0 - 0.6 * far) + n2.xy * 0.55, max(n1.z, 0.05)));
return col * Tint;
"""
# laid on the ground from above in world metres instead of the mesh UVs: the street is a scaled engine plane whose
# 0..1 UVs would stretch one 4 m tile over the whole street
WORLD_XY = {"M_REF_Asphalt"}

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()


def import_texture(src_path, name, kind):
    # Re-import only when the PNG changed (size and mtime stamp, like td_ue_import.py's settings stamp).
    st = os.stat(src_path)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = TEX_DST + "/" + name
    if eal.does_asset_exist(path):
        tex = eal.load_asset(path)
        if eal.get_metadata_tag(tex, "TD_SourceStamp") == stamp:
            return tex
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src_path)
    task.set_editor_property("destination_path", TEX_DST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(TEX_DST + "/" + name)
    if kind == "BC":
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    elif kind == "ORM":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    else:  # N, already DirectX green
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", False)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    eal.set_metadata_tag(tex, "TD_SourceStamp", stamp)
    eal.save_asset(TEX_DST + "/" + name)
    return tex


def expr(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def ensure_mpc(path=MPC_PATH, params=MPC_PARAMS, vectors=()):
    """MPC_TD_World: the depth-wear numbers every material reads; MPC_TD_Weather: the weather. Made once; values that are
    there are never overwritten, only parameters that are missing are added."""
    folder, name = path.rsplit("/", 1)
    if eal.does_asset_exist(path):
        mpc = eal.load_asset(path)
    else:
        mpc = tools.create_asset(name, folder, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    for prop, cls, new in (("scalar_parameters", unreal.CollectionScalarParameter, params),
                           ("vector_parameters", unreal.CollectionVectorParameter, [(n, unreal.LinearColor(*v)) for n, v in vectors])):
        have = list(mpc.get_editor_property(prop))
        names = {str(sp.get_editor_property("parameter_name")) for sp in have}
        missing = [(pname, value) for pname, value in new if pname not in names]
        if not missing:
            continue
        for pname, value in missing:
            sp = cls()
            sp.set_editor_property("parameter_name", pname)
            sp.set_editor_property("default_value", value)
            have.append(sp)
        mpc.set_editor_property(prop, have)
        eal.save_asset(path)
    return mpc


def depth_wear(mat, mpc, x, y):
    """The depth-wear node (DEPTH_WEAR_HLSL): albedo out, plus OutRough, Wear and Dry. Inputs Albedo and Rough are left
    for the caller; world position, normal, the MPC numbers and the per-object bias (Custom Primitive Data 0) are wired."""
    custom = expr(mat, unreal.MaterialExpressionCustom, x, y)
    custom.set_editor_property("code", DEPTH_WEAR_HLSL)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "TD depth wear")
    inputs = []
    for n in ("Albedo", "Rough", "P", "N", "SurfaceZ", "FullWear", "Preview", "Bias"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    custom.set_editor_property("inputs", inputs)
    outs = []
    for n in ("OutRough", "Wear", "Dry"):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        outs.append(co)
    custom.set_editor_property("additional_outputs", outs)
    ok = True
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, x - 400, y + 120)
    ok = mel.connect_material_expressions(wp, "", custom, "P") and ok
    nw = expr(mat, unreal.MaterialExpressionVertexNormalWS, x - 400, y + 200)
    ok = mel.connect_material_expressions(nw, "", custom, "N") and ok
    for i, (pname, pin) in enumerate((("SurfaceZ", "SurfaceZ"), ("FullWearDepth", "FullWear"), ("DepthPreview", "Preview"))):
        cp = expr(mat, unreal.MaterialExpressionCollectionParameter, x - 400, y + 280 + 80 * i)
        cp.set_editor_property("collection", mpc)
        cp.set_editor_property("parameter_name", pname)
        ok = mel.connect_material_expressions(cp, "", custom, pin) and ok
    if hasattr(unreal, "MaterialExpressionCustomPrimitiveData"):
        bias = expr(mat, unreal.MaterialExpressionCustomPrimitiveData, x - 400, y + 520)
        bias.set_editor_property("data_index", 0)
    else:
        bias = expr(mat, unreal.MaterialExpressionConstant, x - 400, y + 520)
    ok = mel.connect_material_expressions(bias, "", custom, "Bias") and ok
    return custom, ok


def shared_stage(mat, colour, normal, size, mean, tint, x, y):
    """SHARED_HLSL with its textures: the colour out, plus OutRough and OutN."""
    c = expr(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", SHARED_HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "TD photographed surface")
    ins = []
    for n in ("UV", "Tex", "NTex", "Size", "Mean", "Tint", "Dist"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, k in (("OutRough", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("OutN", unreal.CustomMaterialOutputType.CMOT_FLOAT3)):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", k)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    ok = mel.connect_material_expressions(expr(mat, unreal.MaterialExpressionTextureCoordinate, x - 400, y), "", c, "UV")
    for i, (pin, path, kind) in enumerate((("Tex", colour, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ("NTex", normal, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL))):
        t = expr(mat, unreal.MaterialExpressionTextureObject, x - 400, y + 120 + 160 * i)
        t.set_editor_property("texture", eal.load_asset(path))
        t.set_editor_property("sampler_type", kind)
        ok = mel.connect_material_expressions(t, "", c, pin) and ok
    for i, (pin, v) in enumerate((("Size", size), ("Mean", mean))):
        k = expr(mat, unreal.MaterialExpressionConstant, x - 400, y + 440 + 70 * i)
        k.set_editor_property("r", v)
        ok = mel.connect_material_expressions(k, "", c, pin) and ok
    k = expr(mat, unreal.MaterialExpressionConstant3Vector, x - 400, y + 580)
    k.set_editor_property("constant", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    ok = mel.connect_material_expressions(k, "", c, "Tint") and ok
    d = expr(mat, unreal.MaterialExpressionDistance, x - 400, y + 700)
    ok = mel.connect_material_expressions(expr(mat, unreal.MaterialExpressionCameraPositionWS, x - 650, y + 700), "", d, "A") and ok
    ok = mel.connect_material_expressions(expr(mat, unreal.MaterialExpressionWorldPosition, x - 650, y + 780), "", d, "B") and ok
    return c, mel.connect_material_expressions(d, "", c, "Dist") and ok


def mask(mat, src, x, y, ch):
    e = expr(mat, unreal.MaterialExpressionComponentMask, x, y)
    for k in "rgba":
        e.set_editor_property(k, k == ch)
    mel.connect_material_expressions(src, "", e, "")
    return e


def wet_stage(mat, mpc, wmpc, base, rough, t_n, porosity, puddles, least=0.0):
    """Rain over the finished surface (WET_HLSL): base colour, roughness and the normal map's bumps (drowned in puddles).
    The asphalt (puddles) gets td_ue_rain.py's ground instead: water that lies where the road is low, rings on it, and
    the kerb's channel running to the gullies."""
    os.environ["TD_RAIN_NO_RUN"] = "1"
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import td_ue_rain
    n_node, n_out = t_n if isinstance(t_n, tuple) else (t_n, "RGB")
    if puddles:
        sz = expr(mat, unreal.MaterialExpressionCollectionParameter, -150, 1730)
        sz.set_editor_property("collection", mpc)
        sz.set_editor_property("parameter_name", "SurfaceZ")
        upz = mask(mat, expr(mat, unreal.MaterialExpressionVertexNormalWS, -300, 1250), -150, 1250, "b")
        g = td_ue_rain.ground(mat, base, rough, (n_node, n_out), upz, porosity, sz, False, 400, -150)
        if g is not None:
            ok = mel.connect_material_property(g, "", MP.MP_BASE_COLOR)
            ok = mel.connect_material_property(g, "OutRough", MP.MP_ROUGHNESS) and ok
            return mel.connect_material_property(g, "OutN", MP.MP_NORMAL) and ok
    c = expr(mat, unreal.MaterialExpressionCustom, 150, -150)
    c.set_editor_property("code", WET_HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "TD wet")
    ins = []
    for n in ("Base", "Rough", "Up", "Pn", "Wet", "Pud", "Porosity", "WZ", "SZ"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n in ("OutRough", "Puddle"):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    ok = mel.connect_material_expressions(base, "", c, "Base")
    ok = mel.connect_material_expressions(rough, "", c, "Rough") and ok
    up = mask(mat, expr(mat, unreal.MaterialExpressionVertexNormalWS, -300, 1250), -150, 1250, "b")
    ok = mel.connect_material_expressions(up, "", c, "Up") and ok
    if puddles:            # only until the weather's textures are in the project
        noise = expr(mat, unreal.MaterialExpressionNoise, -150, 1350)
        for k, v in (("scale", 0.004), ("levels", 3), ("output_min", 0.0), ("output_max", 1.0)):
            noise.set_editor_property(k, v)
    else:
        noise = expr(mat, unreal.MaterialExpressionConstant, -150, 1350)
    ok = mel.connect_material_expressions(noise, "", c, "Pn") and ok
    for coll, pname, pin, y in ((wmpc, "Wetness", "Wet", 1450), (wmpc, "Puddles", "Pud", 1520), (mpc, "SurfaceZ", "SZ", 1730)):
        if pin == "Pud" and not puddles:
            ok = mel.connect_material_expressions(expr(mat, unreal.MaterialExpressionConstant, -150, y), "", c, pin) and ok
            continue
        if pin == "Wet":
            ok = mel.connect_material_expressions(td_ue_rain.reach(mat, least, -400, 2000), "", c, pin) and ok
            continue
        cp = expr(mat, unreal.MaterialExpressionCollectionParameter, -150, y)
        cp.set_editor_property("collection", coll)
        cp.set_editor_property("parameter_name", pname)
        ok = mel.connect_material_expressions(cp, "", c, pin) and ok
    por = expr(mat, unreal.MaterialExpressionConstant, -150, 1590)
    por.set_editor_property("r", porosity)
    ok = mel.connect_material_expressions(por, "", c, "Porosity") and ok
    wz = mask(mat, expr(mat, unreal.MaterialExpressionWorldPosition, -300, 1660), -150, 1660, "b")
    ok = mel.connect_material_expressions(wz, "", c, "WZ") and ok
    flat = expr(mat, unreal.MaterialExpressionConstant3Vector, 150, 400)
    flat.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
    nl = expr(mat, unreal.MaterialExpressionLinearInterpolate, 300, 380)
    ok = mel.connect_material_expressions(n_node, n_out, nl, "A") and ok
    ok = mel.connect_material_expressions(flat, "", nl, "B") and ok
    ok = mel.connect_material_expressions(c, "Puddle", nl, "Alpha") and ok
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(c, "OutRough", MP.MP_ROUGHNESS)
    mel.connect_material_property(nl, "", MP.MP_NORMAL)
    return ok


def build(mat, tile, bc, orm, nrm, world_xy=False, dust_scale=1.0, mpc=None, wet=None, shared=None, own=None):
    for _ in range(8):     # delete_all_material_expressions leaves some nodes (and their output links) behind
        left = list(mel.get_material_expressions(mat))
        if not left:
            break
        for e in left:
            mel.delete_material_expression(mat, e)
    ok = True
    if shared:
        core, wired = shared_stage(mat, *shared, -1000, -300)
        ok = wired and ok
        none = expr(mat, unreal.MaterialExpressionConstant, -1000, 500)          # neither metal nor occlusion in it
        t_bc = t_orm = t_n = None
        s_bc, s_rough, s_metal, s_ao, s_n = (core, ""), (core, "OutRough"), (none, ""), None, (core, "OutN")
    elif world_xy:
        # world X and Y in metres -> one tile, seen from above
        wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1700, 0)
        xy = expr(mat, unreal.MaterialExpressionComponentMask, -1500, 0)
        for ch, on in (("r", True), ("g", True), ("b", False), ("a", False)):
            xy.set_editor_property(ch, on)
        ok = mel.connect_material_expressions(wp, "", xy, "") and ok
        uv = expr(mat, unreal.MaterialExpressionMultiply, -1300, 40)
        uv.set_editor_property("const_b", 1.0 / (100.0 * tile))
        ok = mel.connect_material_expressions(xy, "", uv, "A") and ok
    else:
        # UV in metres -> one tile, matching Blender's texel (see header)
        tc = expr(mat, unreal.MaterialExpressionTextureCoordinate, -1500, 0)
        tc.set_editor_property("u_tiling", 1.0 / tile)
        tc.set_editor_property("v_tiling", 1.0 / tile)
        off = expr(mat, unreal.MaterialExpressionConstant2Vector, -1500, 120)
        off.set_editor_property("r", 0.0)
        off.set_editor_property("g", 1.0 - 1.0 / tile)
        uv = expr(mat, unreal.MaterialExpressionAdd, -1300, 40)
        ok = mel.connect_material_expressions(tc, "", uv, "A") and ok
        ok = mel.connect_material_expressions(off, "", uv, "B") and ok

    if not shared:
        t_bc = expr(mat, unreal.MaterialExpressionTextureSample, -1000, -300)
        t_bc.set_editor_property("texture", bc)
        t_bc.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        t_orm = expr(mat, unreal.MaterialExpressionTextureSample, -1000, 0)
        t_orm.set_editor_property("texture", orm)
        t_orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        t_n = expr(mat, unreal.MaterialExpressionTextureSample, -1000, 300)
        t_n.set_editor_property("texture", nrm)
        t_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        for t in (t_bc, t_orm, t_n):
            ok = mel.connect_material_expressions(uv, "", t, "UVs") and ok
        s_bc, s_rough, s_metal, s_ao, s_n = (t_bc, "RGB"), (t_orm, "G"), (t_orm, "B"), (t_orm, "R"), (t_n, "RGB")
        if own:
            even = expr(mat, unreal.MaterialExpressionConstant3Vector, -1000, -560)
            even.set_editor_property("constant", unreal.LinearColor(1.0 / own[0], 1.0 / own[1], 1.0 / own[2], 1.0))
            grain, painted = expr(mat, unreal.MaterialExpressionMultiply, -780, -420), expr(mat, unreal.MaterialExpressionMultiply, -640, -420)
            ok = mel.connect_material_expressions(t_bc, "RGB", grain, "A") and ok
            ok = mel.connect_material_expressions(even, "", grain, "B") and ok
            ok = mel.connect_material_expressions(grain, "", painted, "A") and ok
            ok = mel.connect_material_expressions(expr(mat, unreal.MaterialExpressionVertexColor, -900, -560), "", painted, "B") and ok
            s_bc = (painted, "")

    # depth 0..1 from world Z (0 at the street, 1 at the -650 m floor)
    wpos = expr(mat, unreal.MaterialExpressionWorldPosition, -1300, 600)
    mask = expr(mat, unreal.MaterialExpressionComponentMask, -1100, 600)
    for ch, on in (("r", False), ("g", False), ("b", True), ("a", False)):
        mask.set_editor_property(ch, on)
    scale = expr(mat, unreal.MaterialExpressionMultiply, -900, 600)
    scale.set_editor_property("const_b", -1.0 / FLOOR_CM)
    depth = expr(mat, unreal.MaterialExpressionSaturate, -700, 600)
    ok = mel.connect_material_expressions(wpos, "", mask, "") and ok
    ok = mel.connect_material_expressions(mask, "", scale, "A") and ok
    ok = mel.connect_material_expressions(scale, "", depth, "") and ok

    # depth wear: grime, wet seeps, biofilm, silt and mineral crust, deeper is worse (blender/td_depth_wear.py)
    col, wired = depth_wear(mat, mpc, -500, -700)
    ok = wired and ok
    if world_xy:       # the street: tracks, trenches, repairs, and tar that doesn't flash in low sun (td_road_surface.py, by the rim script)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from td_road_surface import road_stage
        road = road_stage(mat, t_bc, t_orm, -780, -1050, "RGB", "G")
        ok = mel.connect_material_expressions(road, "", col, "Albedo") and ok
        ok = mel.connect_material_expressions(road, "OutRough", col, "Rough") and ok
    else:
        ok = mel.connect_material_expressions(*s_bc, col, "Albedo") and ok
        ok = mel.connect_material_expressions(*s_rough, col, "Rough") and ok

    # dust on faces that look up: from about 55 degrees off vertical, patchy (world-space noise, about 1 m blotches),
    # 45 % cover at the street and up to 85 % at the bottom of the hole
    nrm = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1300, 900)
    nz = expr(mat, unreal.MaterialExpressionComponentMask, -1100, 900)
    for ch, on in (("r", False), ("g", False), ("b", True), ("a", False)):
        nz.set_editor_property(ch, on)
    ok = mel.connect_material_expressions(nrm, "", nz, "") and ok
    up_sub = expr(mat, unreal.MaterialExpressionSubtract, -900, 900)
    up_sub.set_editor_property("const_b", 0.55)
    ok = mel.connect_material_expressions(nz, "", up_sub, "A") and ok
    up_mul = expr(mat, unreal.MaterialExpressionMultiply, -700, 900)
    up_mul.set_editor_property("const_b", 1.0 / 0.35)
    ok = mel.connect_material_expressions(up_sub, "", up_mul, "A") and ok
    up = expr(mat, unreal.MaterialExpressionSaturate, -500, 900)
    ok = mel.connect_material_expressions(up_mul, "", up, "") and ok
    noise = expr(mat, unreal.MaterialExpressionNoise, -900, 1050)
    noise.set_editor_property("scale", 0.01)
    noise.set_editor_property("levels", 3)
    noise.set_editor_property("output_min", 0.35)
    noise.set_editor_property("output_max", 1.0)
    amount = expr(mat, unreal.MaterialExpressionLinearInterpolate, -700, 1050)
    amount.set_editor_property("const_a", 0.45 * dust_scale)
    amount.set_editor_property("const_b", 0.85 * dust_scale)
    ok = mel.connect_material_expressions(depth, "", amount, "Alpha") and ok
    patchy = expr(mat, unreal.MaterialExpressionMultiply, -500, 1050)
    ok = mel.connect_material_expressions(noise, "", patchy, "A") and ok
    ok = mel.connect_material_expressions(amount, "", patchy, "B") and ok
    cover_any = expr(mat, unreal.MaterialExpressionMultiply, -300, 950)
    ok = mel.connect_material_expressions(up, "", cover_any, "A") and ok
    ok = mel.connect_material_expressions(patchy, "", cover_any, "B") and ok
    # once the ground is wet (below about 45 m) silt takes over from dry dust
    cover = expr(mat, unreal.MaterialExpressionMultiply, -200, 1000)
    ok = mel.connect_material_expressions(cover_any, "", cover, "A") and ok
    ok = mel.connect_material_expressions(col, "Dry", cover, "B") and ok
    dust = expr(mat, unreal.MaterialExpressionConstant3Vector, -300, -450)
    dust.set_editor_property("constant", unreal.LinearColor(DUST[0], DUST[1], DUST[2], 1.0))
    dusty = expr(mat, unreal.MaterialExpressionLinearInterpolate, -100, -300)
    ok = mel.connect_material_expressions(col, "", dusty, "A") and ok
    ok = mel.connect_material_expressions(dust, "", dusty, "B") and ok
    ok = mel.connect_material_expressions(cover, "", dusty, "Alpha") and ok
    mel.connect_material_property(dusty, "", MP.MP_BASE_COLOR)

    # dust is matt and hides the metal under it
    rough_dust = expr(mat, unreal.MaterialExpressionLinearInterpolate, -100, 60)
    rough_dust.set_editor_property("const_b", 0.95)
    ok = mel.connect_material_expressions(col, "OutRough", rough_dust, "A") and ok
    ok = mel.connect_material_expressions(cover, "", rough_dust, "Alpha") and ok
    mel.connect_material_property(rough_dust, "", MP.MP_ROUGHNESS)
    metal = expr(mat, unreal.MaterialExpressionLinearInterpolate, -100, 200)
    metal.set_editor_property("const_b", 0.0)
    ok = mel.connect_material_expressions(*s_metal, metal, "A") and ok
    ok = mel.connect_material_expressions(cover, "", metal, "Alpha") and ok
    mel.connect_material_property(metal, "", MP.MP_METALLIC)
    if s_ao:
        mel.connect_material_property(*s_ao, MP.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(*s_n, MP.MP_NORMAL)
    if wet is not None:
        ok = wet_stage(mat, mpc, ensure_mpc(WEATHER_MPC, WEATHER_PARAMS, WEATHER_VECTORS), dusty, rough_dust, s_n, *wet) and ok
    mel.recompile_material(mat)
    return ok


done, skipped = [], []
mpc = ensure_mpc()
only = [n for n in os.environ.get("TD_TEXTURED_ONLY", "").split(",") if n]     # e.g. M_REF_Asphalt: just that one
only += ["M_HC_BrokenBrick"] if "M_HC_BrokenCore" in only else []               # one surface in two colours
for name, tile in sorted(TEXTURED.items()):
    if only and name not in only:
        continue
    if name in SHARED and all(eal.does_asset_exist(p) for p in SHARED[name][:2]):
        mat_path = MAT_DIR + "/" + name
        if eal.does_asset_exist(mat_path):
            mat = eal.load_asset(mat_path)
        else:
            mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
            for k in ("used_with_nanite", "used_with_instanced_static_meshes"):
                mat.set_editor_property(k, True)
        wired = build(mat, tile, None, None, None, dust_scale=DUST_SCALE.get(name, 1.0), mpc=mpc, wet=WET.get(name), shared=SHARED[name])
        eal.save_asset(MAT_DIR + "/" + name)
        done.append(name + " (photographed)" + ("" if wired else " (some nodes did not connect)"))
        continue
    base = TEX_BASE.get(name, "T_" + name[2:])
    paths = {k: next((p for p in (os.path.join(d, "%s_%s.png" % (base, k)) for d in (TEX_SCANS, TEX_SRC)) if os.path.exists(p)), "") for k in ("BC", "ORM", "N")}
    if not all(os.path.exists(p) for p in paths.values()):
        skipped.append(name)
        continue
    tex = {k: import_texture(p, "%s_%s" % (base, k), k) for k, p in paths.items()}
    mat_path = MAT_DIR + "/" + name
    mat = eal.load_asset(mat_path) if eal.does_asset_exist(mat_path) else tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if name in OWN_COLOUR:
        for k in ("used_with_nanite", "used_with_instanced_static_meshes"):
            mat.set_editor_property(k, True)
    wired = build(mat, tile, tex["BC"], tex["ORM"], tex["N"], world_xy=name in WORLD_XY, dust_scale=DUST_SCALE.get(name, 1.0), mpc=mpc, wet=WET.get(name),
                  own=OWN_COLOUR.get(name))
    eal.save_asset(mat_path)
    done.append(name + ("" if wired else " (some nodes did not connect)"))
for path, (slot, name) in SLOTS.items():
    if (not only or name in only) and eal.does_asset_exist(path):
        me, new = eal.load_asset(path), eal.load_asset(MAT_DIR + "/" + name)
        slots = list(me.get_editor_property("static_materials"))
        for s in slots:
            if str(s.get_editor_property("material_slot_name")).split(".")[0] == slot:
                s.set_editor_property("material_interface", new)
        me.set_editor_property("static_materials", slots)
        eal.save_loaded_asset(me, False)
        done.append("%s on %s" % (name, path.rsplit("/", 1)[-1]))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("%s textured: %s | not baked yet: %s" % (TAG, ", ".join(done) or "none", ", ".join(skipped) or "none"))
