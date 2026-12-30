"""THE DROP - a British lawn in December: one Custom node for all the grass of the city.

lawn_stage(m, soil, x, y) puts it into a material and hands the node back: its return value is the colour, its other outputs are OutRough,
OutSpec and OutN (tangent space, for ground whose UVs or tangents run along the world's X). td_ue_plants.py builds M_City_Garden with it (back
gardens and the ground inside the blocks), td_ue_rim.py M_Rim_Grass (Halloran Court's lawns, where the vertex colour's red says how far the ground
is trodden bare). The pictures are T_HC_TurfA, T_HC_TurfB and T_HC_Mud, made by blender/td_scan_ground.py out of Poly Haven's scans (CC0) and
imported by td_ue_scans.py.

Everything goes by world position: the same turf twice, turned, so that no tile shows; patches of clover, moss and rotted leaves; yellow where
it is thin; mud with boot prints in a ragged strip along the pavement, on the short cut across the street corners, in bald places and
wherever the mesh says so. Footprints hold a little water even on a dry day, all of them when it rains.
"""
import hashlib

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
HC = "/Game/TheDrop/Textures/HC/"
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"

LAWN_HLSL = r"""
struct TDLawn
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float2 R(float2 p, float2 a) { return float2(p.x * a.x - p.y * a.y, p.x * a.y + p.y * a.x); }
};
TDLawn T;
const float3 W = float3(0.21, 0.72, 0.07);
float3 D = P - Cam;
float dist = max(length(D), 1.0);
float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x) * exp2(View.MaterialTextureMipBias);
float2 X = P.xy, al = normalize(D.xy + 0.001);
float2 gx = float2(-al.y, al.x) * pix, gy = al * pix / max(abs(D.z) / dist, 0.07);           // one pixel on the ground, across the view and along it, cm
float n1 = T.N(X / 1130.0), n2 = T.N(X / 310.0 + 5.0), n3 = T.N(X / 74.0 + 9.0), n4 = T.N(X / 19.0 + 3.0);

// how bare. The streets' centre lines are the city's own (td_city_lowbank.py: XS, YS); the pavement ends 7.2 m from them
float kx = P.x < 4750.0 ? -3000.0 - 10500.0 * clamp(round((-3000.0 - P.x) / 10500.0), 0.0, 6.0) : 12500.0 + 11500.0 * clamp(round((P.x - 12500.0) / 11500.0), 0.0, 5.0);
float ky = P.y > -4400.0 ? 700.0 + 9500.0 * clamp(round((P.y - 700.0) / 9500.0), 0.0, 6.0) : (P.y > -14250.0 ? -9500.0 : -19000.0);
float2 e = float2(abs(X.x - kx), abs(X.y - ky)) - 720.0;
float edge = min(e.x, e.y);
float turn = T.H(float2(kx, ky) * 0.013 + float2(X.x > kx ? 3.0 : 7.0, X.y > ky ? 1.0 : 5.0));
float cut = lerp(300.0, 560.0, frac(turn * 7.3));                                             // where the short cut leaves the pavement, from the corner
float dp = max(e.x, e.y) < 900.0 ? abs(e.x + e.y - cut + (n2 - 0.5) * 130.0 + (n3 - 0.5) * 36.0) * 0.7071 : 1.0e4;
float bare = max(saturate((25.0 + 24.0 * n3 - dp) / 32.0), saturate((-12.0 + 74.0 * n2 * n2 + 22.0 * n4 - edge) / 24.0));
bare = max(bare, saturate((n1 * 0.42 + n2 * 0.58 - 0.72) * 6.0) * 0.80);
bare = max(bare, saturate(K * 1.25 + (n4 - 0.5) * 0.35 * saturate(K * 6.0)));
float trod = max(saturate((120.0 + 50.0 * n2 - dp) / 95.0), max(saturate((70.0 + 90.0 * n2 - edge) / 90.0) * 0.7, saturate(K * 4.0)));     // thin and flattened beside it

// the turf: two turns of the long matted grass, and the lawn that is half clover and leaves
float2 a2 = float2(0.7986, 0.6018), a3 = float2(-0.4540, 0.8910);
float2 u1 = X / 200.0, u2 = T.R(X, a2) / 231.0 + 0.37, u3 = T.R(X, a3) / 214.0 + 0.71;
float3 c1 = Texture2DSampleGrad(TurfA, TurfASampler, u1, gx / 200.0, gy / 200.0).rgb;
float3 c2 = Texture2DSampleGrad(TurfA, TurfASampler, u2, T.R(gx, a2) / 231.0, T.R(gy, a2) / 231.0).rgb;
float3 c3 = Texture2DSampleGrad(TurfB, TurfBSampler, u3, T.R(gx, a3) / 214.0, T.R(gy, a3) / 214.0).rgb;
float2 m1 = Texture2DSampleGrad(TurfAN, TurfANSampler, u1, gx / 200.0, gy / 200.0).xy * 2.0 - 1.0;
float2 m2 = Texture2DSampleGrad(TurfAN, TurfANSampler, u2, T.R(gx, a2) / 231.0, T.R(gy, a2) / 231.0).xy * 2.0 - 1.0;
float2 m3 = Texture2DSampleGrad(TurfBN, TurfBNSampler, u3, T.R(gx, a3) / 214.0, T.R(gy, a3) / 214.0).xy * 2.0 - 1.0;
m2 = T.R(m2, float2(a2.x, -a2.y));
m3 = T.R(m3, float2(a3.x, -a3.y));
float l1 = dot(c1, W), l2 = dot(c2, W), l3 = dot(c3, W);
float k2 = saturate((n3 * 0.6 + T.N(X / 163.0 + 21.0) * 0.4 - 0.5) * 6.0 + 0.5 + (l2 - l1) * 7.0);
float3 g = lerp(c1, c2, k2);
float2 tn = lerp(m1, m2, k2);
float k3 = saturate((n2 * 0.55 + T.N(X / 520.0 + 41.0) * 0.45 - 0.50 + 0.10 * trod) * 5.0 + (l3 - lerp(l1, l2, k2)) * 6.0);
g = lerp(g, c3, k3);
tn = lerp(tn, m3, k3);
float lt = saturate(dot(g, W) * 7.5);                                                         // how far up a blade lies
g *= float3(0.58, 0.70, 0.74) * lerp(0.80, 1.16, n1) * lerp(0.90, 1.08, n3);
g = lerp(g * float3(0.93, 1.04, 0.96), dot(g, W) * float3(1.30, 1.01, 0.46), saturate(n2 * 0.34 + 0.42 * trod));         // yellow in places, and where it is walked on
float low = 1.0 - abs(D.z) / dist;
g *= lerp(1.0, 1.16, low * low * low);                                                        // from the side one sees the tips, not the gaps

// the mud: damp all winter, and two turns of its picture, or the same boot prints come back every 1.3 m
float mud = saturate((bare - 0.5) * 2.7 + 0.5 + (0.5 - lt) * 1.15), w = saturate(Wet), pool = 0.0;
float3 s = 0.0, so = float3(1.0, 0.9, 1.0);
float2 sn = 0.0;
[branch] if (mud > 0.0)
{
    float2 a4 = float2(0.3420, 0.9397), um = X / 130.0, uo = T.R(X, a4) / 173.0 + 0.23, hx = T.R(gx, a4) / 173.0, hy = T.R(gy, a4) / 173.0;
    float3 s1 = Texture2DSampleGrad(MudC, MudCSampler, um, gx / 130.0, gy / 130.0).rgb, s2 = Texture2DSampleGrad(MudC, MudCSampler, uo, hx, hy).rgb;
    float2 q1 = Texture2DSampleGrad(MudN, MudNSampler, um, gx / 130.0, gy / 130.0).xy * 2.0 - 1.0, q2 = Texture2DSampleGrad(MudN, MudNSampler, uo, hx, hy).xy * 2.0 - 1.0;
    float km = saturate((T.N(X / 58.0 + 33.0) - 0.5) * 5.0 + 0.5 + (dot(s2, W) - dot(s1, W)) * 5.0);
    s = lerp(lerp(s1, s2, km), Texture2DSampleGrad(MudC, MudCSampler, um, gx / 8.0, gy / 8.0).rgb, 0.45);       // softer than the picture: seen flat along the
    s *= lerp(0.42, 0.66, n2) * lerp(0.82, 1.12, n4);                                                          // ground its clods looked like cobbles
    sn = lerp(q1, T.R(q2, float2(a4.x, -a4.y)), km) * 0.62;
    so = lerp(Texture2DSampleGrad(MudR, MudRSampler, um, gx / 130.0, gy / 130.0).rgb, Texture2DSampleGrad(MudR, MudRSampler, uo, hx, hy).rgb, km);
    pool = mud * saturate((lerp(0.24, 0.40, w) - so.b) * 6.0) * lerp(0.30, 1.0, w);
}
s *= lerp(1.0, 0.62, pool);
OutRough = lerp(lerp(0.88, 0.76, w), lerp(so.g + 0.20, so.g * 0.85, w), mud);
OutRough = lerp(OutRough, 0.08, pool);
OutSpec = lerp(0.14, lerp(0.35, 0.45, w), mud);                                              // wet grass is dark; its drops do not make a mirror
float2 n = lerp(tn * 0.95, sn * (1.0 - 0.9 * pool), mud);
OutN = float3(n, sqrt(saturate(1.0 - dot(n, n))));
return lerp(g * lerp(1.0, 0.66, w), s * lerp(1.0, 0.52, w), mud);
"""
PINS = (("TurfA", "T_HC_TurfA_BC"), ("TurfAN", "T_HC_TurfA_N"), ("TurfB", "T_HC_TurfB_BC"), ("TurfBN", "T_HC_TurfB_N"), ("MudC", "T_HC_Mud_BC"), ("MudN", "T_HC_Mud_N"),
        ("MudR", "T_HC_Mud_ORM"))


def ready():
    return all(eal.does_asset_exist(HC + t) for _, t in PINS)


def stamp():
    """A fingerprint of the node, for scripts that build a material only when it changed."""
    return hashlib.md5((LAWN_HLSL + repr(PINS)).encode("utf-8")).hexdigest()[:12]


def lawn_stage(m, soil=None, x=-900, y=0):
    """The node. soil: an expression, or (expression, output), 0 for grass to 1 for bare earth; None: only what the world position says."""
    def ex(cls, dx, dy, **props):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x + dx, y + dy)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(a, b, pin):
        a, out = a if isinstance(a, tuple) else (a, "")
        if not mel.connect_material_expressions(a, out, b, pin):
            unreal.log_warning("[TD lawn] %s: could not link %s.%s to %s" % (m.get_name(), a.get_name(), out, pin))

    T, S = unreal.CustomMaterialOutputType, unreal.MaterialSamplerType
    c = ex("Custom", 0, 0, code=LAWN_HLSL, output_type=T.CMOT_FLOAT3, description="TD winter lawn")
    ins = []
    for n in ("P", "Cam", "K", "Wet") + tuple(p for p, _ in PINS):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, t in (("OutRough", T.CMOT_FLOAT1), ("OutSpec", T.CMOT_FLOAT1), ("OutN", T.CMOT_FLOAT3)):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", t)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    link(ex("WorldPosition", -500, 0), c, "P")
    link(ex("CameraPositionWS", -500, 90), c, "Cam")
    link(soil if soil is not None else ex("Constant", -500, 180, r=0.0), c, "K")
    names = []
    if eal.does_asset_exist(WEATHER_MPC):
        w = eal.load_asset(WEATHER_MPC)
        names = [str(p.get_editor_property("parameter_name")) for p in w.get_editor_property("scalar_parameters")]
    link(ex("CollectionParameter", -500, 270, collection=w, parameter_name="Wetness") if "Wetness" in names else ex("Constant", -500, 270, r=0.0), c, "Wet")
    for i, (pin, t) in enumerate(PINS):
        kind = S.SAMPLERTYPE_NORMAL if t.endswith("_N") else S.SAMPLERTYPE_MASKS if t.endswith("_ORM") else S.SAMPLERTYPE_COLOR
        link(ex("TextureObject", -500, 380 + 160 * i, texture=eal.load_asset(HC + t), sampler_type=kind), c, pin)
    return c
