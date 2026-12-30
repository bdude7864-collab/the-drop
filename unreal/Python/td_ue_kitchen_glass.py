"""THE DROP - the glass of water on Ana's table (cutscene "Low Bank, 2:14 a.m."): its materials, for td_ue_kitchen_set.py.

M_Cut_Glass       a tumbler drawn by following every ray through glass, water and air; what a ray sees at its end comes from T_Cut_Around_HDR, a round
                  picture of the kitchen (cd/m2) taken from where the glass stands. Exact for the table and the walls, and there is no sorting and no noise.
M_Cut_GlassWater  the same with water in it (Fill 1): the hull that is drawn over the empty glass until it is spilt. Shake 0 to 1: rings on the water.
M_Cut_MugGlaze, M_Cut_Steel   what glaze and steel beside it mirror, looked up in the same picture.
M_Cut_Caustic     the lamp's light through glass and water on the table: T_Cut_Caustic_M, how much more or less light there is, calm and in two moments
                  of trembling, laid over the table by multiplying.
Glow 0 to 1 takes the lamp's light out of all three. The pictures belong to this kitchen: move the lamp, the table or the glass, and they have to be
made again (tools/kitchen_glass). The same shader text was tested as C++ against Cycles' own glass before it came here.
"""
import unreal

GLASS_HLSL = r"""
// THE DROP - a tumbler of water, worked out exactly instead of drawn: every ray is followed through glass, water and air, and what it sees at the end is
// looked up in a picture of the kitchen taken from where the glass stands. Local frame: metres, z up from the foot, y to the south as in Unreal.
// Fill 0 empty, 1 water in it. Shake 0 to 1: fine rings running in from the wall and out from the middle. The same text runs as C++ in the tests.
struct TumblerCode
{
	float3 Rings(float2 q, float R, float Shake, float Time)
	{
		// the slope of the water's surface at q
		float r = length(q);
		float2 dir = r > 0.0003 ? q / r : float2(1.0, 0.0);
		float k1 = 6.28318 / 0.0040, k2 = 6.28318 / 0.0067;
		float w1 = 6.28318 * 7.6, w2 = 6.28318 * 4.9;
		float beat = 0.74 + 0.26 * sin(Time * 2.9);
		float wall = exp((r - R) * 26.0);
		float a = 0.150 * wall * cos(k1 * r + w1 * Time) + 0.080 * cos(k1 * r - w1 * Time * 0.94 + 1.1) + 0.045 * cos(k2 * r + w2 * Time);
		float2 g = dir * (a * beat * Shake * 1.35);
		g = g + float2(sin(Time * 12.1), cos(Time * 10.3)) * (0.014 * Shake);
		float e = saturate((r - (R - 0.0030)) / 0.0030);
		g = g + dir * (1.35 * e * e);                              // it climbs the wall
		return normalize(float3(-g.x, -g.y, 1.0));
	}
	float Fresnel(float c, float eta)
	{
		// eta: from over to; 1 where nothing gets through
		float s2 = eta * eta * (1.0 - c * c);
		if (s2 >= 1.0) return 1.0;
		float ct = sqrt(1.0 - s2);
		float rs = (eta * c - ct) / (eta * c + ct);
		float rp = (c - eta * ct) / (c + eta * ct);
		return 0.5 * (rs * rs + rp * rp);
	}
	float Index(int m) { return m == 1 ? 1.52 : (m == 3 ? 1.333 : 1.0); }
	float3 Cavity(float2 e, float z, bool wall)
	{
		// the way into the cavity from its wall or its floor; the corner between them is round, as pressed glass has it
		float r = max(length(e), 1e-6);
		float t = wall ? 0.7854 * saturate((0.0175 - z) / 0.0080) : 1.5708 - 0.7854 * saturate((r - 0.0232) / 0.0090);
		return float3(-e.x / r * cos(t), -e.y / r * cos(t), sin(t));
	}
	float2 Look(float3 p, float3 d)
	{
		// where the ray from p along d ends, on the table or on the room's walls, as a place in the round picture
		float3 hit = p;
		bool table = false;
		if (d.z < -0.0005)
		{
			float t = -p.z / d.z;
			hit = p + d * t;
			table = abs(hit.x - 0.125) < 0.36 && abs(hit.y + 0.435) < 0.56;
		}
		if (!table)
		{
			float3 inv = float3(1.0 / (abs(d.x) < 1e-5 ? 1e-5 : d.x), 1.0 / (abs(d.y) < 1e-5 ? 1e-5 : d.y), 1.0 / (abs(d.z) < 1e-5 ? 1e-5 : d.z));
			float3 lo = (float3(-1.795, -2.135, -0.75) - p) * inv;
			float3 hi = (float3(1.645, 1.365, 2.0) - p) * inv;
			float3 far3 = max(lo, hi);
			hit = p + d * min(far3.x, min(far3.y, far3.z));
		}
		float3 e = normalize(hit - float3(0.0, 0.0, 0.060));
		return float2(0.5 + atan2(e.x, -e.y) / 6.2831853, 0.5 - asin(clamp(e.z, -1.0, 1.0)) / 3.14159265);
	}
};
TumblerCode Code;
float3 Sum = float3(0.0, 0.0, 0.0);
#define ENV(uv, lod) Around.SampleLevel(AroundSampler, uv, lod).rgb
float3 Px = ddx(Place), Py = ddy(Place);
for (int k = 0; k < 4; ++k)
{
	float3 P = Place + Px * ((k & 1) ? 0.25 : -0.25) + Py * ((k & 2) ? 0.25 : -0.25);
	{
		const float Ro = 0.0345, Ri = 0.0322, H = 0.108, B = 0.0095, W = 0.0735;
		float3 o = P;
		float3 d = normalize(P - Eye);
		float3 w = float3(1.0, 1.0, 1.0);
		float3 c = float3(0.0, 0.0, 0.0);
		int med = 1;
		bool out_ = false;
		if (P.z > H - 0.0010 && length(P.xy) < Ri) med = 2;               // through the mouth
		else
		{
			float cs = max(-dot(d, Nrm), 0.02);
			float F = Code.Fresnel(cs, 1.0 / 1.52);
			c = c + ENV(Code.Look(o, reflect(d, Nrm)), 0.6) * F;
			w = w * (1.0 - F);
			d = normalize(refract(d, Nrm, 1.0 / 1.52));
		}
		for (int i = 0; i < 10; ++i)
		{
			float a = max(dot(d.xy, d.xy), 1e-9), b = dot(o.xy, d.xy), rr = dot(o.xy, o.xy);
			float t = 1e6, s = 0.0, q = 0.0;
			float3 n = float3(0.0, 0.0, 1.0);
			int to = 0;
			if (med == 1)
			{
				q = b * b - a * (rr - Ro * Ro);
				s = (-b + sqrt(max(q, 0.0))) / a;
				t = max(s, 1e-6); to = 0; { float2 e = o.xy + d.xy * t; n = float3(-e.x, -e.y, 0.0) / Ro; }
				q = b * b - a * (rr - Ri * Ri);
				if (q > 0.0)
				{
					s = (-b - sqrt(q)) / a;
					float z = o.z + d.z * s;
					if (s > 2e-6 && s < t && z > B && z < H) { t = s; float2 e = o.xy + d.xy * s; n = -Code.Cavity(e, z, true); to = (Fill > 0.5 && z < W) ? 3 : 2; }
				}
				if (d.z > 0.0 && o.z < B - 1e-6)
				{
					s = (B - o.z) / d.z;
					float2 e = o.xy + d.xy * s;
					if (s < t && dot(e, e) < Ri * Ri) { t = s; n = -Code.Cavity(e, B, false); to = Fill > 0.5 ? 3 : 2; }
				}
				if (d.z > 0.0) { s = (H - o.z) / d.z; if (s < t) { t = max(s, 0.0); n = float3(0.0, 0.0, -1.0); to = 0; } }
				if (d.z < 0.0) { s = -o.z / d.z; if (s < t) { t = max(s, 0.0); n = float3(0.0, 0.0, 1.0); to = 0; } }
			}
			else
			{
				q = b * b - a * (rr - Ri * Ri);
				s = (-b + sqrt(max(q, 0.0))) / a;
				t = max(s, 1e-6); to = 1; n = Code.Cavity(o.xy + d.xy * t, o.z + d.z * t, true);
				if (d.z < 0.0) { s = (B - o.z) / d.z; if (s < t) { t = max(s, 0.0); n = Code.Cavity(o.xy + d.xy * t, B, false); to = 1; } }
				if (Fill > 0.5 && ((med == 2 && d.z < 0.0) || (med == 3 && d.z > 0.0)))
				{
					s = (W - o.z) / d.z;
					if (s > 1e-6 && s < t)
					{
						t = s;
						float2 e = o.xy + d.xy * s;
						n = Code.Rings(e, Ri, Shake, Time);
						if (med == 3) n = -n;
						to = med == 2 ? 3 : 2;
					}
				}
				if (med == 2 && d.z > 0.0) { s = (H - o.z) / d.z; if (s < t) { t = max(s, 0.0); to = 5; } }
			}
			o = o + d * t;
			if (med == 1) w = w * exp(float3(-5.5, -1.6, -3.0) * t);       // soda glass is faintly green
			if (to == 5) { c = c + w * ENV(Code.Look(o, d), 1.6); out_ = true; break; }
			float cs = max(-dot(d, n), 0.001);
			float eta = Code.Index(med) / Code.Index(to);
			float F = Code.Fresnel(cs, eta);
			float3 back = reflect(d, n);
			if (F >= 0.999) { d = normalize(back); o = o + n * 1e-6; continue; }
			bool top = (med == 2 && to == 3);
			c = c + w * ENV(Code.Look(o, back), top ? 0.0 : 2.5) * (top ? F : F * 0.75);
			w = w * (1.0 - F);
			d = normalize(refract(d, n, eta));
			o = o - n * 1e-6;
			med = to;
			if (to == 0) { c = c + w * ENV(Code.Look(o, d), 1.6); out_ = true; break; }
		}
		if (!out_) c = c + w * ENV(Code.Look(o, d), 3.0);
		Sum = Sum + c;
	}
}
#undef ENV
return Sum * 0.25 * Gain * Glow;
"""

CAUSTIC_HLSL = r"""
// red: calm; green and blue: two moments of the trembling. Stored as the root of a quarter of the light.
float2 q = UV;
float3 a = Map.SampleLevel(MapSampler, q, 0).rgb;
float s = 0.5 + 0.5 * sin(Time * 47.0);
float shaken = lerp(a.g * a.g, a.b * a.b, s);
float v = 4.0 * lerp(a.r * a.r, shaken, saturate(Shake * 1.2) * 0.85);
return lerp(1.0, v, saturate(Glow) * Share).xxx;
"""


GLAZE_HLSL = r"""
// What a glazed mug or a polished spoon on this table mirrors, from the same round picture: clean where the engine's own reflections are grain at
// this size. Rel: this place from the thing's own, cm; From: where that stands, from the glass's foot, metres. Lod: how dull. F0: 0.04 glaze, more for metal.
// THE DROP - a tumbler of water, worked out exactly instead of drawn: every ray is followed through glass, water and air, and what it sees at the end is
// looked up in a picture of the kitchen taken from where the glass stands. Local frame: metres, z up from the foot, y to the south as in Unreal.
// Fill 0 empty, 1 water in it. Shake 0 to 1: fine rings running in from the wall and out from the middle. The same text runs as C++ in the tests.
struct TumblerCode
{
	float3 Rings(float2 q, float R, float Shake, float Time)
	{
		// the slope of the water's surface at q
		float r = length(q);
		float2 dir = r > 0.0003 ? q / r : float2(1.0, 0.0);
		float k1 = 6.28318 / 0.0040, k2 = 6.28318 / 0.0067;
		float w1 = 6.28318 * 7.6, w2 = 6.28318 * 4.9;
		float beat = 0.74 + 0.26 * sin(Time * 2.9);
		float wall = exp((r - R) * 26.0);
		float a = 0.150 * wall * cos(k1 * r + w1 * Time) + 0.080 * cos(k1 * r - w1 * Time * 0.94 + 1.1) + 0.045 * cos(k2 * r + w2 * Time);
		float2 g = dir * (a * beat * Shake * 1.35);
		g = g + float2(sin(Time * 12.1), cos(Time * 10.3)) * (0.014 * Shake);
		float e = saturate((r - (R - 0.0030)) / 0.0030);
		g = g + dir * (1.35 * e * e);                              // it climbs the wall
		return normalize(float3(-g.x, -g.y, 1.0));
	}
	float Fresnel(float c, float eta)
	{
		// eta: from over to; 1 where nothing gets through
		float s2 = eta * eta * (1.0 - c * c);
		if (s2 >= 1.0) return 1.0;
		float ct = sqrt(1.0 - s2);
		float rs = (eta * c - ct) / (eta * c + ct);
		float rp = (c - eta * ct) / (c + eta * ct);
		return 0.5 * (rs * rs + rp * rp);
	}
	float Index(int m) { return m == 1 ? 1.52 : (m == 3 ? 1.333 : 1.0); }
	float3 Cavity(float2 e, float z, bool wall)
	{
		// the way into the cavity from its wall or its floor; the corner between them is round, as pressed glass has it
		float r = max(length(e), 1e-6);
		float t = wall ? 0.7854 * saturate((0.0175 - z) / 0.0080) : 1.5708 - 0.7854 * saturate((r - 0.0232) / 0.0090);
		return float3(-e.x / r * cos(t), -e.y / r * cos(t), sin(t));
	}
	float2 Look(float3 p, float3 d)
	{
		// where the ray from p along d ends, on the table or on the room's walls, as a place in the round picture
		float3 hit = p;
		bool table = false;
		if (d.z < -0.0005)
		{
			float t = -p.z / d.z;
			hit = p + d * t;
			table = abs(hit.x - 0.125) < 0.36 && abs(hit.y + 0.435) < 0.56;
		}
		if (!table)
		{
			float3 inv = float3(1.0 / (abs(d.x) < 1e-5 ? 1e-5 : d.x), 1.0 / (abs(d.y) < 1e-5 ? 1e-5 : d.y), 1.0 / (abs(d.z) < 1e-5 ? 1e-5 : d.z));
			float3 lo = (float3(-1.795, -2.135, -0.75) - p) * inv;
			float3 hi = (float3(1.645, 1.365, 2.0) - p) * inv;
			float3 far3 = max(lo, hi);
			hit = p + d * min(far3.x, min(far3.y, far3.z));
		}
		float3 e = normalize(hit - float3(0.0, 0.0, 0.060));
		return float2(0.5 + atan2(e.x, -e.y) / 6.2831853, 0.5 - asin(clamp(e.z, -1.0, 1.0)) / 3.14159265);
	}
};
TumblerCode Code;
float3 d = normalize(See);
float3 n = normalize(Nrm);
float c = saturate(-dot(d, n));
float2 uv = Code.Look(Rel * 0.01 + From.xyz, normalize(reflect(d, n)));
float3 e = Around.SampleLevel(AroundSampler, uv, Lod).rgb;
float f = F0 + (1.0 - F0) * pow(1.0 - c, 5.0);
f *= dot(n.xy, Rel.xy) < 0.0 ? Inside : 1.0;                         // in the mug its own walls are in the way,
f *= Inside < 0.99 ? smoothstep(0.1, 1.8, Rel.z) : 1.0;              // and under its foot the table's own shadow
return e * Tint.rgb * f * Gain * Glow;
"""
GAIN = 1.7          # the picture is Cycles' light; so much brighter is the same table in the engine


def glaze(K, name, base, tint, f0, lod, inside, stands):
    H, mel, MP = K.H, K.mel, K.MP
    m = K.fresh(name)
    c = K.custom(m, GLAZE_HLSL, ("Rel", "See", "Nrm", "Around", "From", "Lod", "F0", "Inside", "Tint", "Gain", "Glow"), (), name="TD glaze")
    here = H.ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    for other, pin, y in ((unreal.MaterialExpressionActorPositionWS, "Rel", 0), (unreal.MaterialExpressionCameraPositionWS, "See", 120)):
        k = H.ex(m, unreal.MaterialExpressionSubtract, -1200, y)
        H.link(here, k, "A")
        H.link(H.ex(m, other, -1500, y + 60), k, "B")
        H.link(k, c, pin)
    H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -1200, 260), c, "Nrm")
    H.link(K.tex_object(m, "T_Cut_Around_HDR", 360), c, "Around")
    H.link(K.colour(m, stands, 480), c, "From")
    for pin, v, y in (("Lod", lod, 560), ("F0", f0, 640), ("Inside", inside, 720)):
        H.link(K.number(m, v, y), c, pin)
    H.link(K.colour(m, tint, 800), c, "Tint")
    H.link(K.scalar(m, "Gain", GAIN, 880), c, "Gain")
    H.link(K.scalar(m, "Glow", 1.0, 960), c, "Glow")
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    mel.connect_material_property(K.colour(m, base, 1040), "", MP.MP_BASE_COLOR)
    mel.connect_material_property(K.number(m, 0.95, 1120), "", MP.MP_ROUGHNESS)
    mel.connect_material_property(K.number(m, 0.0, 1200), "", MP.MP_SPECULAR)
    K.ready(m)


def build(K):
    """K: the module td_ue_kitchen_set, whose helpers it uses."""
    H, mel, MP, eal = K.H, K.mel, K.MP, K.eal
    for name, fill in (("M_Cut_Glass", 0.0), ("M_Cut_GlassWater", 1.0)):
        m = K.fresh(name)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        c = K.custom(m, GLASS_HLSL, ("Place", "Eye", "Nrm", "Around", "Fill", "Shake", "Time", "Gain", "Glow"), (), name="TD tumbler")

        def metres(src, y):
            k = H.ex(m, unreal.MaterialExpressionMultiply, -800, y, const_b=0.01)
            H.link(src, k, "A")
            return k
        H.link(metres(K.local_position(m, 0), 0), c, "Place")
        eye = H.ex(m, unreal.MaterialExpressionTransformPosition, -950, 150, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        H.link(H.ex(m, unreal.MaterialExpressionCameraPositionWS, -1200, 150), eye, "")
        H.link(metres(eye, 150), c, "Eye")
        n = H.ex(m, unreal.MaterialExpressionTransform, -950, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        H.link(H.ex(m, unreal.MaterialExpressionVertexNormalWS, -1200, 300), n, "")
        nn = H.ex(m, unreal.MaterialExpressionNormalize, -800, 300)
        H.link(n, nn, "")
        H.link(nn, c, "Nrm")
        H.link(K.tex_object(m, "T_Cut_Around_HDR", 420), c, "Around")
        H.link(K.scalar(m, "Fill", fill, 560), c, "Fill")
        H.link(K.scalar(m, "Shake", 0.0, 640), c, "Shake")
        H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 720), c, "Time")
        H.link(K.scalar(m, "Gain", GAIN, 800), c, "Gain")
        H.link(K.scalar(m, "Glow", 1.0, 880), c, "Glow")
        mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
        K.ready(m)
    m = K.fresh("M_Cut_Caustic")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MODULATE)
    K.props(m, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    c = K.custom(m, CAUSTIC_HLSL, ("UV", "Map", "Time", "Shake", "Glow", "Share"), (), name="TD caustic")
    H.link(H.ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, 0), c, "UV")
    H.link(K.tex_object(m, "T_Cut_Caustic_M", 100), c, "Map")
    H.link(H.ex(m, unreal.MaterialExpressionTime, -1100, 250), c, "Time")
    H.link(K.scalar(m, "Shake", 0.0, 350), c, "Shake")
    H.link(K.scalar(m, "Glow", 1.0, 450), c, "Glow")
    H.link(K.scalar(m, "Share", 0.86, 550), c, "Share")               # the rest is light that comes from the walls
    mel.connect_material_property(c, "", MP.MP_EMISSIVE_COLOR)
    K.ready(m)
    mug = (0.140, -0.070, 0.0)                                             # from the glass's foot, y to the south
    glaze(K, "M_Cut_MugGlaze", (0.021, 0.090, 0.092), (1.0, 1.0, 1.0), 0.045, 1.2, 0.30, mug)
    glaze(K, "M_Cut_Steel", (0.150, 0.142, 0.130), (0.98, 0.95, 0.90), 0.66, 2.4, 1.0, mug)
    K.log("the glass, its water and its light, the mug's glaze and the spoon")
