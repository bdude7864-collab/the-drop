"""THE DROP - what decades of digging, driving and patching do to a road: one Custom node, shared by the street's
M_REF_Asphalt (td_ue_textured_materials.py) and the estate's M_Rim_Asphalt (td_ue_rim.py). Import it, don't run it.

road_stage(mat, base, rough, ...) takes the texture's colour and roughness and gives back a node: main output the colour,
OutRough the roughness, Seal 0..1 where bitumen lies on top (to flatten the normal map). In world cm:
 - cracks: hairlines, open ones and tar-sealed ones that never repeat (the baked tile's own are filled in: they showed every
   4 m), the tar dark and only a little shiny (the tile's roughness of 0.32 flashed white in low sun)
 - lighter and darker stretches at 2 to 20 m
 - on the streets (their centre lines are td_city_lowbank.py's XS and YS): two worn wheel tracks a lane, the oil line between
   them, silt in the channel by the kerb, trenches along and across dug by every utility, each with its own age and an
   overbanded edge, small square repairs, and iron covers in the lanes
 - on other ground (car park, estate roads) only the repairs, larger
Nothing of this on roofs: above z = 120 cm only the first two apply.
"""
import unreal

ROAD_HLSL = r"""
struct TDRoad
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    float2 H2(float2 p) { return float2(H(p), H(p + 57.31)); }
    // distance to the nearest edge of a net of cells one unit wide: cracks run along such edges and meet in threes
    float Net(float2 X)
    {
        float2 i = floor(X), f = X - i, mr = 0.0;
        float md = 8.0;
        int a, b;
        [loop] for (a = -1; a <= 1; a++) [loop] for (b = -1; b <= 1; b++)
        {
            float2 g = float2(a, b), r = g + 0.06 + 0.88 * H2(i + g) - f;
            float d = dot(r, r);
            if (d < md) { md = d; mr = r; }
        }
        md = 8.0;
        [loop] for (a = -1; a <= 1; a++) [loop] for (b = -1; b <= 1; b++)
        {
            float2 g = float2(a, b), r = g + 0.06 + 0.88 * H2(i + g) - f, q = r - mr;
            if (dot(q, q) > 1e-4) md = min(md, dot(0.5 * (mr + r), normalize(q)));
        }
        return md;
    }
    // one repair: sd < 0 inside. age 0 is new and black, 1 old and grey. band: an overbanded edge, a strip of bitumen 4 to 7 cm wide that has
    // worn through in places (worn 0..1 along it); without one the joint has opened. The filling has settled a little: silt along its edge
    void Patch(float sd, float age, float band, float grey, float worn, float Pix, inout float3 c, inout float r, inout float seal)
    {
        float in_ = saturate(0.5 - sd * 0.6);
        float lum = max(dot(c, float3(0.3333, 0.3333, 0.3333)), 1e-3);
        float3 grit = lerp(float3(1.0, 1.0, 1.0), c / lum, 0.6) * (0.75 + 0.25 * lum / 0.09);
        float3 fresh = lerp(float3(0.034, 0.034, 0.035), grey * float3(1.02, 1.0, 0.97), age) * grit * (1.0 - 0.16 * exp(sd / 9.0));
        c = lerp(c, fresh, in_ * 0.88);
        r = lerp(r, lerp(0.80, 0.90, age), in_);
        float on = step(0.35, band), hw = 1.9 + 1.9 * band;
        float strip = on * saturate((hw - abs(sd)) / (0.5 + Pix) + 0.3) * saturate((1.22 - 0.55 * band - worn) * 5.0);
        float gap = (1.0 - on) * saturate((0.35 + 0.5 * worn - abs(sd)) / (0.3 + Pix) + 0.2) * 0.75;
        c = lerp(c, float3(0.0185, 0.0185, 0.019), max(strip * 0.93, gap));
        r = lerp(r, 0.50, strip);
        seal = max(seal, strip);
    }
    // an iron cover in its frame, 67 cm square and split corner to corner, studded; p from its middle
    void Cover(float2 p, float flip, float3 grit, float Pix, inout float3 c, inout float r, inout float seal)
    {
        float2 a = abs(p);
        float e = max(a.x, a.y);
        float in_ = saturate((33.5 - e) / (0.3 + Pix) + 0.5);
        float slot = saturate((0.45 + 0.4 * Pix - min(abs(e - 29.0), abs(p.x * flip - p.y) * 0.7071)) / (0.25 + Pix)) * step(e, 33.5) * saturate(1.2 / (0.6 + Pix));
        float2 s = abs(frac(p / 4.2) - 0.5);
        float stud = saturate((0.27 - max(s.x, s.y)) * 9.0) * step(e, 28.0) * saturate(1.6 / (0.8 + Pix) - 0.4);
        float3 iron = float3(0.058, 0.050, 0.043) * grit * (1.0 + 0.75 * stud);
        c = lerp(c, lerp(iron, float3(0.014, 0.013, 0.012), slot), in_);
        r = lerp(r, lerp(0.62 - 0.20 * stud, 0.95, slot), in_);
        seal = max(seal, in_);
    }
};
TDRoad T;
float2 X = P.xy;
float Pix = max(length(P - Cam), 1.0) * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);      // cm to a pixel
// the tile is a photograph (asphalt_04): its grain stays, but its own light and dark patches go, or they would come back every 4 m
float lumL = dot(Low, float3(0.3333, 0.3333, 0.3333)), own = saturate((0.74 - Rough) / 0.10);           // own: tar in an older tile
float3 c = lerp(Base * lerp(1.0, 0.106 / max(lumL, 0.02), 0.94), float3(0.084, 0.082, 0.079) * (0.92 + 0.16 * T.N(X / 1.3)), own);
float r = lerp(Rough, 0.90, own);
Seal = own;
{
    float2 warp = float2(T.N(X / 210.0) + 0.45 * T.N(X / 62.0), T.N(X / 210.0 + 31.7) + 0.45 * T.N(X / 62.0 + 11.9)) - 0.72;
    float fray = (T.N(X / 7.0) - 0.5) * 1.5;
    float where = T.N(X / 1250.0 + 3.7);
    // hairlines and open cracks, then the ones somebody has sealed with a strip of tar: dark, a little shiny, never white
    float e1 = T.Net((X + warp * 70.0) / 245.0) * 245.0;
    float w1 = 0.55 * saturate((where - 0.40) * 4.0) * saturate((T.N(X / 330.0 + 8.1) - 0.35) * 3.0);
    float l1 = saturate((w1 + 0.35 * Pix - e1 - fray * 0.12) / (0.14 + Pix)) * saturate(1.4 * w1 / (w1 + 0.5 * Pix + 1e-3));
    float e2 = T.Net((X + warp * 190.0) / float2(890.0, 640.0) + 4.4) * 740.0;
    float w2 = (2.1 + fray) * saturate((T.N(X / 760.0 + 15.3) - 0.58) * 9.0);
    float l2 = saturate((w2 - e2) / (0.5 + Pix) + 0.4) * step(0.05, w2);
    c = lerp(c, float3(0.018, 0.018, 0.018), l1 * 0.85);
    r = lerp(r, 0.95, l1);
    c = lerp(c, float3(0.024, 0.023, 0.022), l2 * 0.90);
    r = lerp(r, 0.62, l2);
    Seal = max(Seal, l2);
}
float n1 = T.N(X / 2100.0), n2 = T.N(X / 640.0 + 7.3), n3 = T.N(X / 170.0 + 3.1);
c *= lerp(0.76, 1.20, n1 * 0.45 + n2 * 0.35 + n3 * 0.20);
r += (n2 - 0.5) * 0.06;
if (P.z < 120.0)
{
    float kx = X.x < 4750.0 ? -3000.0 - 10500.0 * clamp(round((-3000.0 - X.x) / 10500.0), 0.0, 6.0) : 12500.0 + 11500.0 * clamp(round((X.x - 12500.0) / 11500.0), 0.0, 5.0);
    float ky = X.y > -4400.0 ? 700.0 + 9500.0 * clamp(round((X.y - 700.0) / 9500.0), 0.0, 6.0) : (X.y > -14250.0 ? -9500.0 : -19000.0);
    float dx = X.x - kx, dy = X.y - ky;
    bool ew = abs(dy) < 402.0, ns = abs(dx) < 402.0;
    float wob = (T.N(X / 11.0) - 0.5) * 2.6 + (T.N(X / 45.0) - 0.5) * 3.0 + (T.N(X / 2.3) - 0.5) * 0.9;
    float grey = lerp(0.060, 0.098, T.N(X / 900.0)), worn = T.N(X / 26.0 + 41.0) * 0.7 + T.N(X / 5.0) * 0.3;
    if (ew || ns)
    {
        float a = ew ? X.x : X.y, d = ew ? dy : dx, id = floor((ew ? ky : kx + 50000.0) / 100.0);
        float lane = (ew && ns) ? 0.0 : 1.0;
        float off = abs(abs(d) - 200.0);
        float run = 0.55 + 0.9 * T.N(float2(a / 800.0, id));
        float track = exp(-pow((off - 76.0) / 24.0, 2.0)) * lane * run, oil = exp(-pow(off / 34.0, 2.0)) * lane * run;
        c *= 1.0 + 0.10 * track - 0.20 * oil;
        r -= 0.10 * track + 0.07 * oil;
        float silt = saturate((abs(d) - 325.0) / 70.0);
        silt *= silt * (0.45 + 0.9 * T.N(float2(a / 120.0, id + 3.0)));
        c = lerp(c, float3(0.074, 0.062, 0.047), saturate(silt) * 0.65);
        // a trench along the street: water, gas, cable, each dug by somebody else
        [loop] for (int k = 0; k < 2; k++)
        {
            float L = k == 0 ? 2900.0 : 1150.0;
            float cell = floor(a / L);
            float2 s = float2(cell + 17.0 * k, id + 31.0 * k);
            float h = T.H(s);
            if (h < (k == 0 ? 0.50 : 0.34))
            {
                float ca = (cell + 0.5 + (T.H(s + 1.7) - 0.5) * 0.3) * L;
                float2 half_ = k == 0 ? float2(lerp(300.0, 1050.0, T.H(s + 2.9)), lerp(22.0, 44.0, T.H(s + 3.3)))
                                      : float2(lerp(28.0, 70.0, T.H(s + 2.9)), T.H(s + 3.3) < 0.4 ? 400.0 : 205.0);
                float o = k == 0 ? lerp(-300.0, 300.0, T.H(s + 4.1)) : (half_.y > 300.0 ? 0.0 : (T.H(s + 4.1) < 0.5 ? -197.0 : 197.0));
                float2 q = abs(float2(a - ca, d - o)) - half_;
                T.Patch(max(q.x, q.y) + wob, T.H(s + 5.3), T.H(s + 6.7), grey, worn, Pix, c, r, Seal);
            }
        }
        // sewer and water: an iron cover every 40 m or so in one lane, set in a square of its own tarmac
        float mc = floor(a / 4100.0);
        float2 ms = float2(mc + 5.0, id + 7.0);
        float2 mp = float2(a - (mc + 0.25 + 0.5 * T.H(ms)) * 4100.0, d - (T.H(ms + 1.9) < 0.5 ? -1.0 : 1.0) * lerp(60.0, 150.0, T.H(ms + 2.7)));
        [branch] if (max(abs(mp.x), abs(mp.y)) < 80.0 && lane > 0.5)
        {
            T.Patch(max(abs(mp.x), abs(mp.y)) - 52.0 + wob, 0.25 + 0.6 * T.H(ms + 3.1), 0.45 + 0.5 * T.H(ms + 3.9), grey, worn, Pix, c, r, Seal);
            T.Cover(mp, T.H(ms + 4.3) < 0.5 ? -1.0 : 1.0, 0.7 + 0.6 * T.N(X / 1.1), Pix, c, r, Seal);
        }
        float2 g = float2(a / 520.0, (d + 400.0) / 267.0), gi = floor(g);
        float2 s2 = gi + float2(id, 91.0);
        if (T.H(s2) < 0.10)
        {
            float2 q = abs((g - gi - 0.5) * float2(520.0, 267.0) + (float2(T.H(s2 + 1.3), T.H(s2 + 2.1)) - 0.5) * float2(150.0, 60.0)) - lerp(26.0, 85.0, float2(T.H(s2 + 3.7), T.H(s2 + 4.9)));
            T.Patch(max(q.x, q.y) + wob, T.H(s2 + 5.9), T.H(s2 + 6.3), grey, worn, Pix, c, r, Seal);
        }
    }
    else
    {
        float2 gi = floor(X / 1050.0);
        if (T.H(gi + 5.5) < 0.30)
        {
            float2 q = abs(X - (gi + 0.5 + (float2(T.H(gi + 1.3), T.H(gi + 2.1)) - 0.5) * 0.35) * 1050.0) - lerp(35.0, 240.0, float2(T.H(gi + 3.7), T.H(gi + 4.9)));
            T.Patch(max(q.x, q.y) + wob, T.H(gi + 5.9), T.H(gi + 6.3), grey, worn, Pix, c, r, Seal);
        }
    }
}
OutRough = saturate(r);
return c * 0.88;                                                                             // in the sun it has to stay well below the paving
"""


def road_stage(mat, base, rough, x=-800, y=-900, base_out="", rough_out="", position=None, uv=None):
    """Adds the node to mat; base (a texture sample) and rough are expressions with the named outputs, uv is what base is sampled
    with. Returns the node."""
    mel = unreal.MaterialEditingLibrary
    c = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", ROAD_HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "TD road surface")
    ins = []
    for n in ("Base", "Rough", "P", "Cam", "Low"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n in ("OutRough", "Seal"):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    if position is None:
        position = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, x - 250, y + 160)
    ok = mel.connect_material_expressions(base, base_out, c, "Base")
    ok = mel.connect_material_expressions(rough, rough_out, c, "Rough") and ok
    ok = mel.connect_material_expressions(position, "", c, "P") and ok
    ok = mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionCameraPositionWS, x - 250, y + 240), "", c, "Cam") and ok
    # the same texture, blurred to 6 cm: dividing by it takes the tile's own light and dark patches out
    low = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x - 250, y + 340)
    low.set_editor_property("texture", base.get_editor_property("texture"))
    low.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    low.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL)
    low.set_editor_property("const_mip_value", 6)
    if uv is None:                                      # whatever feeds the texture sample's own coordinates
        uv = next((e for e in mel.get_inputs_for_material_expression(mat, base) if e is not None), None)
    if uv is not None:
        ok = mel.connect_material_expressions(uv, "", low, "UVs") and ok
    ok = mel.connect_material_expressions(low, "RGB", c, "Low") and ok
    if not ok:
        unreal.log_warning("[TD road] %s: the road surface node is not fully wired" % mat.get_name())
    dull(mat, x, y - 420)
    return c


def dull(mat, x, y, dry=0.27, wet=0.5):
    """The specular of a road: its grain shades itself, so dry it has half the sheen of a smooth thing (with all of it the car park went white
    in low sun); the film of rain brings it back."""
    mel = unreal.MaterialEditingLibrary
    mpc = "/Game/TheDrop/Materials/MPC_TD_Weather"
    c = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", "return lerp(%.3f, %.3f, saturate(Wet));" % (dry, wet))
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c.set_editor_property("description", "TD road sheen")
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", "Wet")
    c.set_editor_property("inputs", [ci])
    if unreal.EditorAssetLibrary.does_asset_exist(mpc):
        w = mel.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, x - 250, y)
        w.set_editor_property("collection", unreal.EditorAssetLibrary.load_asset(mpc))
        w.set_editor_property("parameter_name", "Wetness")
    else:
        w = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x - 250, y)
    mel.connect_material_expressions(w, "", c, "Wet")
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_SPECULAR)


PAVING_HLSL = r"""
struct TDPave
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
    // how far a slab has sunk, in cm: one in twenty, 4 to 9 mm. The number is the one td_ue_rain.py's puddles go by, so water stands there
    float Soft(float2 id) { return frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453); }
    float Sunk(float2 id) { float h = Soft(id); return h > 0.95 ? lerp(0.40, 0.90, (h - 0.95) * 20.0) : 0.0; }
};
TDPave T;
float3 D = P - Cam;
float dist = max(length(D), 1.0);
float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);              // cm to a pixel, across the view
float bias = exp2(View.MaterialTextureMipBias);
bool top = Up > 0.5;
float2 X = top ? P.xy : float2(P.x + P.y, P.z);
float2 al = normalize(D.xy + 0.001), pe = float2(-al.y, al.x);
float along = top ? pix / max(abs(D.z) / dist, 0.06) : pix;
float2 id = floor(X / 60.0), f = X - id * 60.0;
if (!top) { id = floor(X / 91.5); f = 30.0; }
float h1 = T.H(id), h2 = T.H(id + 11.3), h3 = T.H(id + 23.9), h4 = T.H(id + 37.1), h5 = T.H(id + 51.7);
// the ray goes on down to a sunken slab; where it leaves the slab first, it meets the side of the higher one behind it
float sunk = top ? T.Sunk(id) : 0.0;
f += D.xy / max(-D.z, 12.0) * sunk;
float lip = saturate(max(max(-f.x, f.x - 60.0), max(-f.y, f.y - 60.0)) / (0.05 + 0.25 * pix)) * step(0.01, sunk);
f = clamp(f, 0.0, 60.0);
// every slab is one of the 36 photographed ones of T_HC_Paving, turned round or mirrored; a kerb stone takes a strip of one
float2 cell = floor(float2(h1, h2) * 5.999), turn = float2(frac(h3 * 17.3) < 0.5 ? -1.0 : 1.0, frac(h4 * 13.7) < 0.5 ? -1.0 : 1.0);
float2 face = top ? f / 60.0 : float2(frac(X.x / 91.5), saturate(0.15 + 0.5 * h3 + X.y / 60.0));
float2 uv = (cell + 0.5 + (clamp(face, 0.004, 0.996) - 0.5) * turn) / 6.0;
float2 gx = pe * pix * bias / 360.0 * turn, gy = al * along * bias / 360.0 * turn;
float3 t = Texture2DSampleGrad(BC, BCSampler, uv, gx, gy).rgb;
float3 nt = Texture2DSampleGrad(NM, NMSampler, uv, gx, gy).rgb * 2.0 - 1.0;
nt.xy *= turn;
nt.z = sqrt(saturate(1.0 - dot(nt.xy, nt.xy)));
float3 c = t * 1.12 * lerp(0.93, 1.06, h5) * lerp(float3(1.02, 1.0, 0.97), float3(0.985, 1.0, 1.015), h4);
c *= h2 > 0.97 ? 0.86 : (h2 < 0.018 ? 1.10 : 1.0);                                           // a few stained, a few new; the photographs differ enough
float r = 0.87 + 0.35 * (0.22 - dot(t, 0.3333));                                             // the dark grain is open, the worn stones in it shine
float n1 = T.N(X / 270.0), n2 = T.N(X / 83.0 + 5.0), n3 = T.N(X / 21.0 + 9.0);
c *= lerp(0.72, 1.10, n1 * 0.5 + n2 * 0.32 + n3 * 0.18);
OutN = nt;
[branch] if (!top)
{
    c *= 0.82;
    OutRough = r;
    return c;
}
// where on the pavement: the wall's foot is damp and green, the kerb's edge worn, the middle trodden smooth
float kx = P.x < 4750.0 ? -3000.0 - 10500.0 * clamp(round((-3000.0 - P.x) / 10500.0), 0.0, 6.0) : 12500.0 + 11500.0 * clamp(round((P.x - 12500.0) / 11500.0), 0.0, 5.0);
float ky = P.y > -4400.0 ? 700.0 + 9500.0 * clamp(round((P.y - 700.0) / 9500.0), 0.0, 6.0) : (P.y > -14250.0 ? -9500.0 : -19000.0);
float d = min(abs(P.x - kx) < 395.0 ? 1e5 : abs(P.x - kx), abs(P.y - ky) < 395.0 ? 1e5 : abs(P.y - ky));
float wall = saturate((d - 640.0 - 30.0 * n2) / 55.0) * step(d, 720.0), kerb = saturate((435.0 - d) / 32.0), walk = exp(-pow((d - 545.0) / 60.0, 2.0));
c = lerp(c, c * float3(0.58, 0.63, 0.50), wall * (0.35 + 0.65 * n3));
c *= 1.0 - 0.16 * kerb + 0.05 * walk;
r -= 0.07 * walk;
float fine = saturate(1.6 - pix * 1.1);                                                      // small marks fade out before they flicker
// joints: open, sanded or packed with dirt and moss, their edges chipped
float2 e2 = min(f, 60.0 - f);
float e = min(e2.x, e2.y);
float w = 0.30 + 0.55 * h4 * n3 + 0.9 * saturate(T.N(X / 5.0 + h1 * 40.0) - 0.72);
float j = saturate((w + 0.5 * pix - e) / (0.22 + pix)) * saturate(2.4 * w / (w + pix));
float3 jc = lerp(float3(0.030, 0.027, 0.022), float3(0.092, 0.080, 0.062), step(0.62, h5) * 0.8);
jc = lerp(jc, float3(0.030, 0.040, 0.013), saturate(wall * 1.2 + saturate(n1 * 2.4 - 1.35)) * 0.85);
c *= 1.0 - 0.34 * exp(-e / (1.3 + 2.0 * n3)) * (0.5 + n2);
// one in twelve is cracked, half of those into three; one in twenty has lost a corner to a dab of tarmac, a very few are tarmac altogether
float2 p0 = 16.0 + 28.0 * float2(frac(h3 * 12.0), h4);
float ang = h5 * 6.2832;
float2 cn = float2(cos(ang), sin(ang)), cm = float2(-cn.y, cn.x);
float jag = (T.N(X / 6.5) - 0.5) * 5.5 + (T.N(X / 2.1) - 0.5) * 1.3;
float q = dot(f - p0, cn) + jag, q2 = dot(f - p0, cm * 0.90 + cn * 0.43) + jag * 0.8;
float isC = step(h3, 0.083), three = isC * step(h4, 0.5) * step(0.0, q);
float dq = min(abs(q), three > 0.5 ? abs(q2) : 99.0);
float gape = 0.10 + 0.16 * T.N(X / 4.0 + 3.0) + 0.30 * saturate(T.N(X / 1.7) - 0.70);             // it opens and closes, and has lost crumbs
float crack = isC * saturate((gape + 0.40 * pix - dq) / (0.10 + pix)) * saturate(0.9 / (0.45 + pix));
float piece = isC * (q > 0.0 ? (three > 0.5 && q2 > 0.0 ? 1.0 : 0.3) : -0.8);                     // no two pieces lie quite the same
c *= 1.0 + 0.045 * piece;
c *= 1.0 - 0.30 * isC * exp(-dq / 1.1) * fine;
float2 fc = float2(h1 > 0.5 ? 60.0 - f.x : f.x, h2 > 0.5 ? 60.0 - f.y : f.y);
float bit = step(frac(h3 * 7.7), 0.045) * saturate((lerp(11.0, 23.0, h4) + (n3 - 0.5) * 7.0 + (T.N(X / 3.0) - 0.5) * 2.5 - fc.x - fc.y * lerp(0.6, 1.5, h5)) * 0.8);
bit = max(bit, step(0.9955, frac(h3 * 13.1)));
c = lerp(c, float3(0.088, 0.086, 0.082) * (0.60 + 0.80 * T.N(X / 0.9)) * lerp(0.85, 1.25, h5), bit);       // old tarmac, trodden grey
r = lerp(r, 0.90, bit);
// a sunken slab: the higher edges round it shade it, and the dirt stays in it
c *= 1.0 - step(0.01, sunk) * (0.05 + 0.42 * exp(-e / (0.5 + 1.1 * sunk)));
c = lerp(c, float3(0.060, 0.054, 0.046), lip * 0.88);
// one in fifty is an inspection cover, a slab in a double steel frame; as many hold a stop tap's small iron lid
float cover = step(0.98, frac(h1 * 23.7)) * (1.0 - bit), tap = step(0.978, frac(h2 * 31.1)) * (1.0 - cover) * (1.0 - bit);
float ring = cover * saturate((0.34 + 0.4 * pix - abs(abs(e - 2.2) - 0.75)) / (0.15 + pix)) * saturate(1.0 / (0.5 + pix));
c = lerp(c, float3(0.17, 0.165, 0.155) * (0.6 + 0.8 * T.N(X / 2.0)), ring * 0.85);
c *= 1.0 - 0.45 * cover * saturate((0.40 + 0.4 * pix - abs(e - 2.2)) / (0.15 + pix));
float2 lp = abs(f - (18.0 + 24.0 * float2(h3, h5)));
float le = max(lp.x, lp.y), lid = tap * saturate((7.6 - le) / (0.2 + pix) + 0.5);
float2 st = abs(frac((f - 18.0) / 2.6) - 0.5);
c = lerp(c, float3(0.055, 0.047, 0.040) * (0.8 + 0.7 * saturate((0.30 - max(st.x, st.y)) * 8.0) * fine) * (abs(le - 6.3) < 0.35 + 0.3 * pix ? 0.35 : 1.0), lid);
c = lerp(c, float3(0.115, 0.112, 0.105), tap * saturate((11.0 + 2.0 * n3 - le) / (0.4 + pix)) * (1.0 - lid) * 0.8);          // bedded in mortar
r = lerp(r, 0.55, max(lid, ring));
// chewing gum: trodden flat, most of it long since black
float2 gi = floor(X / 15.0);
float gh = T.H(gi + 71.0);
float2 gc = (gi + 0.22 + 0.56 * float2(T.H(gi + 83.0), T.H(gi + 97.0))) * 15.0;
float gr = lerp(0.55, 1.35, T.H(gi + 101.0)) * (0.85 + 0.35 * T.N(X / 0.8));
float gum = step(gh, 0.055 + 0.16 * saturate(n1 * 1.8 - 0.75)) * saturate((gr + 0.4 * pix - length(X - gc)) / (0.14 + pix)) * saturate(1.3 / (0.6 + pix)) * step(e, 60.0);
c = lerp(c, lerp(float3(0.050, 0.049, 0.047), float3(0.26, 0.25, 0.235), step(0.86, frac(gh * 91.0))), gum * 0.8);
c = lerp(c, jc, j);
c = lerp(c, float3(0.024, 0.022, 0.019), crack * 0.92);
r = lerp(r, 0.95, max(j, crack));
OutRough = r;
float2 bevel = (e2.x < e2.y ? float2(f.x < 30.0 ? -1.0 : 1.0, 0.0) : float2(0.0, f.y < 30.0 ? -1.0 : 1.0)) * saturate(1.0 - e / 1.1) * 0.5 * fine;
float2 lean = (float2(h4, h5) - 0.5) * (h2 < 0.12 ? 0.085 : 0.028);                              // one in eight rocks when you step on it
OutN = normalize(float3(nt.xy * (1.0 - bit) + lean + cn * piece * 0.022 + bevel, nt.z));
return c;
"""


def paving_stage(m, x=-900, y=-300):
    """M_City_Paving's 600 mm slabs in world XY: a node with the colour, OutRough and OutN (tangent space, for upward faces).
    Their faces are photographs (T_HC_Paving, blender/td_scan_ground.py); joints, cracks, tarmac dabs, gum and dirt are drawn here."""
    mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", PAVING_HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "TD paving slabs")
    pins = []
    for n in ("P", "Cam", "Up", "BC", "NM"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        pins.append(ci)
    c.set_editor_property("inputs", pins)
    outs = []
    for n, t in (("OutRough", unreal.CustomMaterialOutputType.CMOT_FLOAT1), ("OutN", unreal.CustomMaterialOutputType.CMOT_FLOAT3)):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", t)
        outs.append(co)
    c.set_editor_property("additional_outputs", outs)
    ok = mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, x - 400, y), "", c, "P")
    ok = mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, x - 400, y + 100), "", c, "Cam") and ok
    up = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, x - 200, y + 200)
    for k in "rgba":
        up.set_editor_property(k, k == "b")
    mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionVertexNormalWS, x - 400, y + 200), "", up, "")
    ok = mel.connect_material_expressions(up, "", c, "Up") and ok
    src = "/Game/TheDrop/Textures/HC/T_HC_Paving"                      # 6 x 6 photographed slabs (td_ue_scans.py imports them)
    if not eal.does_asset_exist(src + "_BC"):
        unreal.log_warning("[TD road] %s: no %s yet (run td_ue_scans.py); the slabs will look wrong" % (m.get_name(), src))
        src = "/Game/TheDrop/Environment/Rim/Textures/T_Rim_Flag"
    for i, (pin, tex, sampler) in enumerate((("BC", src + "_BC", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ("NM", src + "_N", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL))):
        o = mel.create_material_expression(m, unreal.MaterialExpressionTextureObject, x - 400, y + 320 + 220 * i)
        o.set_editor_property("texture", eal.load_asset(tex))
        o.set_editor_property("sampler_type", sampler)
        ok = mel.connect_material_expressions(o, "", c, pin) and ok
    if not ok:
        unreal.log_warning("[TD road] %s: the paving node is not fully wired" % m.get_name())
    return c
