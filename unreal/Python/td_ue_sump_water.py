"""THE DROP - what is between his eyes and the world while he is under water in 4.2, and the small stuff that floats in it.

  q.ue("unreal/Python/td_ue_sump_water.py", tag="[TD sump water]", who="lead", level=False, timeout=600)

/Game/TheDrop/Props/Sump42/Materials: M_Sump42_Water, a post process (the light of the lamp on his helmet, there and back through water that takes the red out of it, or through mud that throws all
of it back at him; the small lamp at the edge of his mask; the mask's black rim); M_Sump42_Motes for SM_Sump42_Motes (export/sump42/SM_Sump42_Motes.fbx, tools/make_sump42_motes.py), which go
along with his eyes; M_Sump42_String and its two instances. ATDMissionSump sets the numbers.
"""
import os
import traceback

import unreal

TAG = "[TD sump water]"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "export", "sump42", "SM_Sump42_Motes.fbx"))
DIR, MATS = "/Game/TheDrop/Props/Sump42", "/Game/TheDrop/Props/Sump42/Materials"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
X = unreal

LOOK = r"""
struct TDSump42
{
    float H(float3 p) { p = frac(p * 0.1031); p += dot(p, p.yzx + 33.33); return frac((p.x + p.y) * p.z); }
    float N(float3 p)
    {
        float3 i = floor(p), f = p - i;
        f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        float a = lerp(H(i), H(i + float3(1, 0, 0)), f.x), b = lerp(H(i + float3(0, 1, 0)), H(i + float3(1, 1, 0)), f.x);
        float c = lerp(H(i + float3(0, 0, 1)), H(i + float3(1, 0, 1)), f.x), d = lerp(H(i + float3(0, 1, 1)), H(i + float3(1, 1, 1)), f.x);
        return lerp(lerp(a, b, f.y), lerp(c, d, f.y), f.z);
    }
    float3 Turn(float3 p) { return float3(0.36 * p.x + 0.48 * p.y - 0.80 * p.z, -0.80 * p.x + 0.60 * p.y, 0.48 * p.x + 0.64 * p.y + 0.60 * p.z); }
    // clouds that have been pulled out of shape by the water: the place is pushed about before it is looked up
    float F(float3 p)
    {
        p = Turn(p);
        float3 w = float3(N(p * 0.8 + 3.1), N(p * 0.8 + 17.3), N(p * 0.8 + 31.9)) - 0.5;
        p += 1.7 * w;
        float s = 0.42 * N(p); p = Turn(p) * 2.03 + 7.7;
        s += 0.27 * N(p); p = Turn(p) * 2.11 + 3.1;
        s += 0.19 * N(p); p = Turn(p) * 2.17 + 5.9;
        return s + 0.12 * N(p);
    }
};
TDSump42 W;
// cm. Color: what he would see in air. The lamp sits on his helmet, a hand above his eyes and a little before them
float3 Fwd = ResolvedView.ViewForward, Up = ResolvedView.ViewUp, Rt = ResolvedView.ViewRight;
float D = min(Depth, 3000.0);
float3 V = normalize(P - Cam);
float Long = D / max(dot(V, Fwd), 0.2);                       // along the ray
float Thick = 2.3 / max(Sight, 1.0);
float3 Takes = lerp(float3(0.0026, 0.00046, 0.00066), float3(0.004, 0.010, 0.024), Mud);
float3 Dirt = lerp(float3(0.17, 0.30, 0.265), float3(0.62, 0.37, 0.165), Mud);
float3 LampAt = Fwd * 6.0 + Up * 9.5, SmallAt = Fwd * 6.0 - Rt * 9.0 - Up * 7.0;
float T = 1.0, At = 0.0, Next = lerp(7.0, 2.8, Mud), Longer = lerp(1.85, 1.52, Mud), Calm = lerp(0.76, 0.34, Mud);
// every pixel and every picture looks at another place in the step: what remembers the last pictures makes a smooth cloud of it
float J = frac(52.9829189 * frac(dot(UV * View.ViewSizeAndInvSize.xy, float2(0.06711056, 0.00583715))) + 0.61803 * View.StateFrameIndexMod8);
float3 Sum = 0.0;
for (int i = 0; i < 9; i++)
{
    float To = min(Next, Long);
    float Step = To - At;
    if (Step <= 0.0 || T < 0.004) { break; }
    float3 Q = V * (At + (0.5 + Calm * (J - 0.5)) * Step);
    float3 Where = (Cam + Q - Drift * Time) * 0.062;
    float Lumps = Mud > 0.02 ? lerp(1.0, 0.52 + 3.2 * pow(W.F(Where + float3(0.0, 0.0, 0.03 * Time)), 2.3), Mud) : 0.7 + 0.6 * W.N(Where * 0.6);
    float A = 1.0 - exp(-Thick * Lumps * Step);
    float3 ToLamp = Q - LampAt;
    float R2 = dot(ToLamp, ToLamp);
    float Cone = smoothstep(0.36, 0.90, dot(ToLamp / sqrt(R2 + 1.0), Fwd));
    float3 Light = Lamp * Glow * Cone / (R2 + 60.0) * exp(-Takes * (At + sqrt(R2)) * 1.0 - Thick * 0.55 * sqrt(R2));
    float3 ToSmall = Q - SmallAt;
    float S2 = dot(ToSmall, ToSmall);
    Light += Small * SmallGlow / (S2 + 12.0) * exp(-Thick * 0.6 * sqrt(S2));
    Sum += T * A * Dirt * Light;
    T *= 1.0 - A;
    At = To;
    Next *= Longer;
}
// what the light has lost on its way there and back
float3 Out = Color * exp(-Takes * 1.7 * Long - Thick * 0.9 * Long) + Sum;
// the rim of the mask, a finger before his eyes: out of focus, black
float2 M = (UV - float2(0.5, 0.47)) * float2(2.0, 2.0);
float Rim = pow(abs(M.x) / 1.05, 5.0) + pow(abs(M.y) / 1.12, 4.0) + 0.55 * exp(-pow(M.x / 0.20, 2.0)) * smoothstep(0.62, 1.30, M.y);
Out *= 1.0 - 0.985 * smoothstep(0.62, 1.02, Rim);
// the small lamp itself, in the corner
float2 L = (M - float2(-0.80, 0.70)) * float2(1.0, 0.5625);
Out += Small * SmallGlow * (0.030 * exp(-dot(L, L) / 0.0005) + 0.0035 * exp(-dot(L, L) / 0.010)) * lerp(1.0, 14.0, Lamp);
return Out;
"""

FLOATS = r"""
// Seed 0 to 1 in all three ways; Corner of the little square; the box goes along with his eyes, what is in it stays where it is
float3 Box = float3(280.0, 280.0, 200.0);
float3 S = float3(SeedA.x, SeedA.y, SeedB.x);
float3 Goes = Drift * Time + 2.2 * sin(Time * (0.16 + 0.22 * S.yzx) + S * 41.0);
float3 Q = (frac(S + (Goes - Cam) / Box) - 0.5) * Box;
float Size = lerp(0.06, 0.24, pow(SeedB.y, 3.5));
float3 To = Cam + Q + (ResolvedView.ViewRight * (Corner.x - 0.5) + ResolvedView.ViewUp * (Corner.y - 0.5)) * 2.0 * Size;
return To - P;
"""

SHINES = r"""
float3 Fwd = ResolvedView.ViewForward, Up = ResolvedView.ViewUp;
float3 Q = P - Cam;
float Far = length(Q);
float3 ToLamp = Q - (Fwd * 6.0 + Up * 9.5);
float R2 = dot(ToLamp, ToLamp);
float Cone = smoothstep(0.40, 0.92, dot(ToLamp / sqrt(R2 + 1.0), Fwd));
float2 C = Corner * 2.0 - 1.0;
float Disc = saturate(1.0 - dot(C, C));
float Near = smoothstep(9.0, 26.0, Far) * smoothstep(145.0, 95.0, Far);
float3 Paint = lerp(float3(0.62, 0.80, 0.74), float3(0.80, 0.55, 0.30), Mud);
float Lasts = exp(-Far * lerp(0.0030, 0.030, Mud));
return Paint * (Disc * Disc * Near * Cone * Lamp * Bright * Lasts / (R2 + 400.0));
"""


def log(m):
    unreal.log("%s %s" % (TAG, m))


class Graph:
    def __init__(self, name):
        path = MATS + "/" + name
        if eal.does_asset_exist(path):
            self.m = eal.load_asset(path)
            mel.delete_all_material_expressions(self.m)
        else:
            self.m = tools.create_asset(name, MATS, X.Material, X.MaterialFactoryNew())

    def ex(self, cls, x, y, **props):
        n = mel.create_material_expression(self.m, cls, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def scalar(self, name, value, y):
        return self.ex(X.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=value)

    def vector(self, name, value, y):
        v = self.ex(X.MaterialExpressionVectorParameter, -900, y, parameter_name=name, default_value=X.LinearColor(*value))
        rgb = self.ex(X.MaterialExpressionComponentMask, -700, y, r=True, g=True, b=True, a=False)
        self.wire(v, "", rgb, "")
        return rgb

    def wire(self, a, out, b, into):
        if not mel.connect_material_expressions(a, out, b, into):
            raise RuntimeError("%s: %s" % (self.m.get_name(), into))

    def custom(self, code, inputs, y=0, what="TD sump"):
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

    def done(self):
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m, False)
        return self.m


def look():
    g = Graph("M_Sump42_Water")
    g.m.set_editor_property("material_domain", X.MaterialDomain.MD_POST_PROCESS)
    where = [v for v in dir(X.BlendableLocation) if v.startswith("BL_")]
    want = [v for v in where if "BEFORE_DOF" in v or "BEFORE_TONEMAPPING" in v]
    if want:
        g.m.set_editor_property("blendable_location", getattr(X.BlendableLocation, sorted(want, key=lambda v: "DOF" not in v)[0]))
    log("blendable at %s of %s" % (g.m.get_editor_property("blendable_location"), where))
    scene = g.ex(X.MaterialExpressionSceneTexture, -900, -420, scene_texture_id=X.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    rgb = g.ex(X.MaterialExpressionComponentMask, -700, -420, r=True, g=True, b=True, a=False)
    g.wire(scene, "Color", rgb, "")
    depth = g.ex(X.MaterialExpressionSceneTexture, -900, -260, scene_texture_id=X.SceneTextureId.PPI_SCENE_DEPTH)
    deep = g.ex(X.MaterialExpressionComponentMask, -700, -260, r=True, g=False, b=False, a=False)
    g.wire(depth, "Color", deep, "")
    screen = g.ex(X.MaterialExpressionScreenPosition, -900, -560)
    put = mel.connect_material_expressions
    n = g.custom(LOOK, {"Color": rgb, "Depth": deep, "UV": (screen, "ViewportUV"), "P": g.ex(X.MaterialExpressionWorldPosition, -900, -100), "Cam": g.ex(X.MaterialExpressionCameraPositionWS, -900, 0),
                        "Time": g.ex(X.MaterialExpressionTime, -900, 80), "Sight": g.scalar("Sight", 900.0, 160), "Mud": g.scalar("Mud", 0.0, 240), "Lamp": g.scalar("Lamp", 1.0, 320),
                        "Glow": g.scalar("Glow", 15000.0, 480), "SmallGlow": g.scalar("SmallGlow", 7.0, 560), "Small": g.vector("Small", (0.10, 1.0, 0.30, 0.0), 640), "Drift": g.vector("Drift", (0.0, 0.0, 0.0, 0.0), 760)})
    del put
    mel.connect_material_property(n, "", X.MaterialProperty.MP_EMISSIVE_COLOR)
    g.done()


def motes():
    mesh = DIR + "/SM_Sump42_Motes"
    if os.path.exists(SRC):
        stamp = str(int(os.path.getmtime(SRC)))
        if not eal.does_asset_exist(mesh) or eal.get_metadata_tag(eal.load_asset(mesh), "TD_SourceStamp") != stamp:
            o = X.FbxImportUI()
            for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, automated_import_should_detect_type=False, mesh_type_to_import=X.FBXImportType.FBXIT_STATIC_MESH).items():
                o.set_editor_property(k, v)
            d = o.static_mesh_import_data
            for k, v in dict(combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, remove_degenerates=False).items():
                d.set_editor_property(k, v)
            t = X.AssetImportTask()
            for k, v in dict(filename=SRC, destination_path=DIR, destination_name="SM_Sump42_Motes", replace_existing=True, automated=True, save=False, options=o).items():
                t.set_editor_property(k, v)
            tools.import_asset_tasks([t])
            eal.set_metadata_tag(eal.load_asset(mesh), "TD_SourceStamp", stamp)
    g = Graph("M_Sump42_Motes")
    g.m.set_editor_property("blend_mode", X.BlendMode.BLEND_ADDITIVE)
    g.m.set_editor_property("enable_responsive_aa", True)            # they leave no trails
    g.m.set_editor_property("shading_model", X.MaterialShadingModel.MSM_UNLIT)
    g.m.set_editor_property("two_sided", True)
    corner = g.ex(X.MaterialExpressionTextureCoordinate, -900, -400, coordinate_index=0)
    seed_a = g.ex(X.MaterialExpressionTextureCoordinate, -900, -320, coordinate_index=1)
    seed_b = g.ex(X.MaterialExpressionTextureCoordinate, -900, -240, coordinate_index=2)
    cam = g.ex(X.MaterialExpressionCameraPositionWS, -900, 0)
    still = g.ex(X.MaterialExpressionWorldPosition, -900, -160, world_position_shader_offset=X.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    now = g.ex(X.MaterialExpressionWorldPosition, -900, -80)
    clock = g.ex(X.MaterialExpressionTime, -900, 80)
    w = g.custom(FLOATS, {"P": still, "Cam": cam, "Time": clock, "Corner": corner, "SeedA": seed_a, "SeedB": seed_b, "Drift": g.vector("Drift", (0.0, 0.0, 0.0, 0.0), 500)}, 400, "TD motes")
    mel.connect_material_property(w, "", X.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    e = g.custom(SHINES, {"P": now, "Cam": cam, "Corner": corner, "Lamp": g.scalar("Lamp", 1.0, 160), "Mud": g.scalar("Mud", 0.0, 240), "Bright": g.scalar("Bright", 42000.0, 320)}, 0, "TD motes shine")
    mel.connect_material_property(e, "", X.MaterialProperty.MP_EMISSIVE_COLOR)
    m = g.done()
    if eal.does_asset_exist(mesh):
        s = eal.load_asset(mesh)
        s.set_material(0, m)
        s.set_editor_property("positive_bounds_extension", X.Vector(200.0, 200.0, 200.0))
        s.set_editor_property("negative_bounds_extension", X.Vector(200.0, 200.0, 200.0))
        eal.save_loaded_asset(s, False)
        log("motes: %d triangles, %d sets of UVs" % (s.get_num_triangles(0), s.get_num_tex_coords(0) if hasattr(s, "get_num_tex_coords") else -1))


def string():
    g = Graph("M_Sump42_String")
    g.m.set_editor_property("used_with_instanced_static_meshes", True)
    paint = g.ex(X.MaterialExpressionVectorParameter, -900, 0, parameter_name="Paint", default_value=X.LinearColor(0.46, 0.43, 0.36, 1.0))
    mel.connect_material_property(paint, "", X.MaterialProperty.MP_BASE_COLOR)
    rough = g.ex(X.MaterialExpressionConstant, -900, 200, r=0.86)
    mel.connect_material_property(rough, "", X.MaterialProperty.MP_ROUGHNESS)
    g.done()
    for name, colour in (("Old", (0.24, 0.205, 0.145)), ("New", (0.60, 0.17, 0.028))):
        path = MATS + "/MI_Sump42_String_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Sump42_String_" + name, MATS, X.MaterialInstanceConstant, X.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, g.m)
        mel.set_material_instance_vector_parameter_value(i, "Paint", X.LinearColor(colour[0], colour[1], colour[2], 1.0))
        eal.save_loaded_asset(i, False)


def main():
    try:
        only = os.environ.get("TD_ONLY", "look,motes,string").split(",")
        for name, make in (("look", look), ("motes", motes), ("string", string)):
            if name in only:
                make()
        log("made: %s" % ", ".join(only))
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


main()
