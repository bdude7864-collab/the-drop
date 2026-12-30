"""THE DROP - what 4.3 "DW-3" is looked at through: the lights on the roof and in the water, the glass of the box, drops.

  q.ue("unreal/Python/td_ue_lake_look.py", tag="[TD lake look]", who="lead", level=False, timeout=600)

/Game/TheDrop/Props/Lake43: T_Lake43_Stars (export/lake43, tools/make_lake43_roof.py; R how bright, G when it dares again, B how green) and T_Lake43_White; M_Lake43_Water, still black water that mirrors
the lights as a map on a flat roof and takes six rings (Ring0 to Ring5: x, y in cm from the frame, the time, the size); M_Lake43_Lights, a roof that is nothing but them, until the real one is
there; M_Lake43_Glass, 128 by 80 dots of the texture Dots; M_Lake43_Drop. ATDMissionLake sets Lit, Frame, Dots, the rings, Back.
"""
import os
import traceback

import unreal

TAG = "[TD lake look]"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "export", "lake43"))
DIR = "/Game/TheDrop/Props/Lake43"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
X = unreal

LIGHTS = r"""
struct TDLake43
{
    // the lights at uv; A and B are the two sides of what one dot of the picture covers there
    float3 Of(Texture2D Stars, SamplerState SS, Texture2D Lit, SamplerState LS, float2 uv, float2 A, float2 B, float t)
    {
        if (any(uv < 0.0) || any(uv > 1.0)) { return 0.0; }
        float3 S = Stars.SampleGrad(SS, uv, A, B).rgb;
        float L = Lit.SampleLevel(LS, uv, 0.0).r;
        float On = smoothstep(0.78 * S.g, 0.78 * S.g + 0.2, L);
        return S.r * On * (0.9 + 0.1 * sin(0.5 * t + 41.0 * S.g)) * lerp(float3(0.085, 0.72, 0.70), float3(0.14, 0.85, 0.48), S.b);
    }
    float2 UV(float2 cm) { return (cm / 100.0 + float2(84.0, 37.0)) / float2(140.0, 70.0); }
};
TDLake43 W;
"""

WAVES = r"""
// how steep the water stands: x, y
float2 xy = P.xy - Frame.xy;
float2 q = xy * 0.011;
float2 S = 0.0013 * float2(sin(q.x * 2.1 + 0.9 * Time + 1.7 * sin(q.y * 1.3 + 0.31 * Time)), cos(q.y * 1.9 - 0.8 * Time + 1.9 * sin(q.x * 1.1 - 0.27 * Time)));
S += 0.0007 * float2(sin(q.y * 5.3 + 1.6 * Time + q.x * 3.1), cos(q.x * 4.7 - 1.4 * Time + q.y * 2.3));
// he bobs up and down in it
float2 Mine = P.xy - Cam.xy;
float R0 = length(Mine) + 0.01;
S += Mine / R0 * 0.030 * exp(-R0 / 150.0) * cos(6.2832 * (R0 / 31.0 - 0.9 * Time));
float4 K[6] = {Ring0, Ring1, Ring2, Ring3, Ring4, Ring5};
for (int i = 0; i < 6; i++)
{
    float Age = Time - K[i].z;
    if (K[i].w <= 0.0 || Age <= 0.0 || Age > 9.0) { continue; }
    float2 D = xy - K[i].xy;
    float R = length(D) + 0.01, Off = R - 85.0 * Age - 4.0, Wide = 20.0 + 26.0 * Age, Long = 13.0 + 42.0 * K[i].w;
    S += D / R * (0.06 + 0.55 * K[i].w) * exp(-Off * Off / (Wide * Wide)) * exp(-0.42 * Age) / (1.0 + 0.006 * R) * cos(6.2832 * Off / Long);
}
S /= 1.0 + length(P - Cam) / 5200.0;
return normalize(float3(-S, 1.0));
"""

MIRROR = LIGHTS + r"""
float3 V = P - Cam;
float Far = length(V);
V /= Far;
float3 R = reflect(V, normalize(N));
R.z = max(R.z, 0.012);
float High = 2150.0, Way = High / R.z;
float2 Hit = P.xy - Frame.xy + R.xy * Way;
// what one dot of the picture covers up there: across, and along the way it looks
float Dot = (Far + Way) * 0.00045;
float2 Along = normalize(R.xy + 1.0e-5), Aside = float2(-Along.y, Along.x);
float2 One = float2(1.0 / 14000.0, 1.0 / 7000.0);
// more than water gives back: eyes that have got used to the dark see it so
float F = pow(0.02 + 0.98 * pow(1.0 - saturate(dot(-V, normalize(N))), 5.0), 0.55);
return F * Glow * W.Of(Stars, StarsSampler, Lit, LitSampler, W.UV(Hit), Aside * Dot * One, Along * Dot / max(R.z, 0.06) * One, Time);
"""

ROOF = LIGHTS + r"""
float2 uv = W.UV(P.xy - Frame.xy);
return Glow * W.Of(Stars, StarsSampler, Lit, LitSampler, uv, 0.7 * ddx(uv), 0.7 * ddy(uv), Time);
"""

GLASS = r"""
float2 Size = float2(128.0, 80.0), G = UV * Size, C = floor(G), Fr = G - C;
float D = Dots.SampleLevel(DotsSampler, (C + 0.5) / Size, 0.0).r;
float Shade = Dots.SampleLevel(DotsSampler, (floor(G - float2(0.45, 0.6)) + 0.5) / Size, 0.0).r;
// the gaps between the dots, as long as one can see them
float2 Edge2 = smoothstep(0.0, 0.12, Fr) * smoothstep(0.0, 0.12, 1.0 - Fr);
float Fine = saturate(1.6 - 3.0 * max(fwidth(G.x), fwidth(G.y)));
float Edge = lerp(0.85, Edge2.x * Edge2.y, Fine);
float3 Grey = float3(0.40, 0.47, 0.33) * (1.0 - 0.10 * length(UV - 0.5));
float3 Out = Grey * (1.0 - 0.20 * Shade);
return lerp(Out, float3(0.040, 0.055, 0.045), D * Edge);
"""


def log(m):
    unreal.log("%s %s" % (TAG, m))


def picture(name, compression, address=True):
    path, src = DIR + "/" + name, os.path.join(SRC, name + ".png")
    stamp = str(int(os.path.getmtime(src)))
    if not eal.does_asset_exist(path) or eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") != stamp:
        t = X.AssetImportTask()
        for k, v in dict(filename=src, destination_path=DIR, destination_name=name, replace_existing=True, automated=True, save=False).items():
            t.set_editor_property(k, v)
        tools.import_asset_tasks([t])
    a = eal.load_asset(path)
    for k, v in dict(srgb=False, compression_settings=compression, never_stream=True, address_x=X.TextureAddress.TA_CLAMP, address_y=X.TextureAddress.TA_CLAMP, lod_group=X.TextureGroup.TEXTUREGROUP_PIXELS2D if False else X.TextureGroup.TEXTUREGROUP_WORLD).items():
        a.set_editor_property(k, v)
    eal.set_metadata_tag(a, "TD_SourceStamp", stamp)
    eal.save_loaded_asset(a, False)
    log("%s: %d x %d" % (name, a.blueprint_get_size_x(), a.blueprint_get_size_y()))
    return a


class Graph:
    def __init__(self, name):
        path = DIR + "/" + name
        if eal.does_asset_exist(path):
            self.m = eal.load_asset(path)
            mel.delete_all_material_expressions(self.m)
        else:
            self.m = tools.create_asset(name, DIR, X.Material, X.MaterialFactoryNew())

    def ex(self, cls, x, y, **props):
        n = mel.create_material_expression(self.m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def scalar(self, name, value, y):
        return self.ex(X.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=value)

    def vector(self, name, value, y, four=False):
        v = self.ex(X.MaterialExpressionVectorParameter, -900, y, parameter_name=name, default_value=X.LinearColor(*value))
        if four:
            rgba = self.ex(X.MaterialExpressionAppendVector, -600, y)
            self.wire(v, "", rgba, "A")
            self.wire(v, "A", rgba, "B")
            return rgba
        rgb = self.ex(X.MaterialExpressionComponentMask, -700, y, r=True, g=True, b=True, a=False)
        self.wire(v, "", rgb, "")
        return rgb

    def map(self, name, texture, kind, y):
        return self.ex(X.MaterialExpressionTextureObjectParameter, -900, y, parameter_name=name, texture=texture, sampler_type=kind)

    def wire(self, a, out, b, into):
        if not mel.connect_material_expressions(a, out, b, into):
            raise RuntimeError("%s: %s" % (self.m.get_name(), into))

    def custom(self, code, inputs, y=0, what="TD lake"):
        n = self.ex(X.MaterialExpressionCustom, -300, y, code=code, output_type=X.CustomMaterialOutputType.CMOT_FLOAT3, description=what)
        ways = []
        for k in inputs:
            i = X.CustomInput()
            i.set_editor_property("input_name", k)
            ways.append(i)
        n.set_editor_property("inputs", ways)
        for k, src in inputs.items():
            a, out = src if isinstance(src, tuple) else (src, "")
            self.wire(a, out, n, k)
        return n

    def out(self, node, what):
        mel.connect_material_property(node, "", getattr(X.MaterialProperty, "MP_" + what))

    def number(self, value, what, y):
        self.out(self.ex(X.MaterialExpressionConstant, -300, y, r=value), what)

    def colour(self, value, what, y):
        self.out(self.ex(X.MaterialExpressionConstant3Vector, -300, y, constant=X.LinearColor(value[0], value[1], value[2], 1.0)), what)

    def done(self):
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m, False)
        return self.m


COLOUR, GREY = X.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, X.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE


def main():
    try:
        stars = picture("T_Lake43_Stars", X.TextureCompressionSettings.TC_BC7)
        white = picture("T_Lake43_White", X.TextureCompressionSettings.TC_GRAYSCALE)
        only = os.environ.get("TD_ONLY", "water,lights,glass,drop").split(",")
        if "water" in only:
            g = Graph("M_Lake43_Water")
            place, cam, clock, frame = g.ex(X.MaterialExpressionWorldPosition, -900, -100), g.ex(X.MaterialExpressionCameraPositionWS, -900, 0), g.ex(X.MaterialExpressionTime, -900, 80), g.vector("Frame", (0.0, 0.0, -30100.0, 0.0), 160)
            rings = {"Ring%d" % i: g.vector("Ring%d" % i, (0.0, 0.0, -100.0, 0.0), 900 + 90 * i, True) for i in range(6)}
            n = g.custom(WAVES, dict({"P": place, "Cam": cam, "Time": clock, "Frame": frame}, **rings), 700, "TD lake waves")
            g.out(n, "NORMAL")
            e = g.custom(MIRROR, {"P": place, "Cam": cam, "Time": clock, "Frame": frame, "N": n, "Glow": g.scalar("Glow", 1.3, 240), "Stars": g.map("Stars", stars, COLOUR, 320), "Lit": g.map("Lit", white, GREY, 420)}, 200, "TD lake mirror")
            g.out(e, "EMISSIVE_COLOR")
            g.colour((0.0015, 0.0028, 0.0030), "BASE_COLOR", -200)
            g.number(0.05, "ROUGHNESS", -120)
            g.number(0.25, "SPECULAR", -60)
            g.done()
        if "lights" in only:
            g = Graph("M_Lake43_Lights")
            g.m.set_editor_property("two_sided", True)
            place, clock, frame = g.ex(X.MaterialExpressionWorldPosition, -900, -100), g.ex(X.MaterialExpressionTime, -900, 80), g.vector("Frame", (0.0, 0.0, -30100.0, 0.0), 160)
            e = g.custom(ROOF, {"P": place, "Time": clock, "Frame": frame, "Glow": g.scalar("Glow", 1.3, 240), "Stars": g.map("Stars", stars, COLOUR, 320), "Lit": g.map("Lit", white, GREY, 420)}, 200, "TD lake lights")
            g.out(e, "EMISSIVE_COLOR")
            g.colour((0.11, 0.10, 0.085), "BASE_COLOR", -200)
            g.number(0.9, "ROUGHNESS", -120)
            g.done()
        if "glass" in only:
            g = Graph("M_Lake43_Glass")
            c = g.custom(GLASS, {"UV": g.ex(X.MaterialExpressionTextureCoordinate, -900, 0), "Dots": g.map("Dots", white, GREY, 120)}, 0, "TD lake glass")
            g.out(c, "BASE_COLOR")
            m = g.ex(X.MaterialExpressionMultiply, -100, 200)
            g.wire(c, "", m, "A")
            g.wire(g.scalar("Back", 5.0, 240), "", m, "B")
            g.out(m, "EMISSIVE_COLOR")
            g.number(0.22, "ROUGHNESS", 320)
            g.done()
        if "drop" in only:
            g = Graph("M_Lake43_Drop")
            g.m.set_editor_property("used_with_instanced_static_meshes", True)
            g.colour((0.42, 0.45, 0.46), "BASE_COLOR", 0)
            g.number(0.08, "ROUGHNESS", 100)
            g.done()
        log("made: %s" % ", ".join(only))
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


main()
