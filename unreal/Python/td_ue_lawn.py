"""THE DROP - the lawns of Halloran Court, blade by blade where the player is, in the missions' own levels.

  q.ue("unreal/Python/td_ue_lawn.py", tag="[TD lawn]", who="garage", level=True, timeout=1800, env={"TD_LAWN": "L_M4_Daylight,L_M4_Rim"})

TD_LAWN, with commas: assets: the tufts of blender/lawn/td_lawn.py (SM_Lawn_A to _E, _Long_A, _Long_B, three models each) and the materials, into /Game/TheDrop/Environment/Lawn; a level's name: plants
there and saves that level; dev: does it in a copy of L_M4_Daylight, /Game/TheDrop/Dev/L_Dev_Garage_Lawn; off:<level>: takes it out again; bare:<level>: a copy without it, L_Dev_Garage_LawnOff, to measure
what the lawn costs. A level that is made anew out of another one needs its lawn again: it takes over the other one's, which does not know what stands there now.

One actor, "Lawn" (TDInstancedSet), and a few decals of trodden mud, all in the folder "Lawn"; a second run replaces them. L_HalloranCourt, whose ground they stand on, is only looked at and never saved.
Where grass may grow comes from export/lawn/TD_Lawn_Ground.json (blender/lawn/td_lawn_ground.py); whether it does is asked of the level itself: a ray from above has to meet the lawn's own faces first,
so nothing grows inside or under a thing, and for that while everything in the mission's level can be hit, even what the game lets one walk through. The level is loaded afresh before the lawn goes in.
"""
import base64
import json
import math
import os
import random
import re
import time
import traceback
import zlib

import unreal

TAG = "[TD lawn]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC, DEST = os.path.join(ROOT, "export", "lawn"), "/Game/TheDrop/Environment/Lawn"
MAPS, CITY = "/Game/TheDrop/Maps/", "L_HalloranCourt"
DEV, DEV_OF = "/Game/TheDrop/Dev/L_Dev_Garage_Lawn", "L_M4_Daylight"
FOLDER, LABEL = "Lawn", "Lawn"
TUFTS, LONG = ("A", "B", "C", "D", "E"), ("Long_A", "Long_B")
SECOND, THIRD, GONE, GONE_LONG = 420.0, 1050.0, 2600.0, 3000.0         # cm: from here on the second model, the third, nothing
STILL = 900.0                                                         # beyond this no wind
NEAR, FAR = 12.0, 26.0                                                # m from where the player goes: thick, thin, none
STEP_NEAR, STEP_FAR = 22.0, 40.0                                      # cm between two tufts

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
eas, les = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sme, tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem), unreal.AssetToolsHelpers.get_asset_tools()
V = unreal.Vector

# Where people have walked, metres in the frame of the mission (x out into the hole, y to the right along the edge): lines, half as wide as the third number, how much of the grass is gone.
# Persons and what stands about add their own. PLAYER: where he goes besides his start and the places of the mission.
WALKS = {
    "L_M4_Daylight": (((-8.5, -0.9), (-5.6, -0.6), (-3.4, -0.35), (-1.6, 0.05), (-0.7, 0.4)), 0.42, 0.88, ((-3.4, -0.35), (-2.0, -0.7), (-0.8, -1.0)), 0.30, 0.60, ((-5.6, -0.6), (-4.4, 1.6), (-3.2, 2.2)), 0.30, 0.50),
    "L_M4_Rim": (((-8.5, 0.0), (-5.0, 0.9), (-2.6, 1.2), (-0.8, 0.9)), 0.50, 0.90, ((-4.6, -1.3), (-2.0, -1.2), (-0.7, -0.4)), 0.45, 0.85, ((-2.6, 1.2), (-2.4, 2.6), (-4.9, 3.4)), 0.35, 0.60),
    "L_M1_Cordon": (((-9.0, 3.6), (-4.0, 4.4), (-1.9, 4.9)), 0.40, 0.75, ((-2.0, -8.6), (-1.8, -4.0), (-2.2, -2.2)), 0.35, 0.70, ((-9.2, -6.5), (-5.0, -4.8), (-2.1, -4.0)), 0.40, 0.65),
    "L_M1_TheEdge": (((-9.0, 3.6), (-4.0, 4.4), (-1.9, 4.9)), 0.35, 0.50, ((-9.2, -6.5), (-5.0, -4.8), (-2.1, -4.0)), 0.35, 0.45)}
LIP = ((6112.0, -873.0, -21.0), (6396.0, -763.0, -19.0))              # td_ue_edge.py: the first mission's lip; those of the fourth part have an actor that says where they are


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_error("%s %s" % (TAG, m))


def props(o, **kw):
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s.%s: %s" % (TAG, o.get_class().get_name() if hasattr(o, "get_class") else o, k, str(e)[:140]))


# ------------------------------------------------------------------ materials
NOISE = """struct TDTurf
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDTurf T;
"""
BLADE = NOISE + """const float3 W = float3(0.21, 0.72, 0.07);
float2 X = P.xy;
float n1 = T.N(X / 1130.0), n2 = T.N(X / 310.0 + 5.0), n3 = T.N(X / 74.0 + 9.0), k = saturate(K), w = saturate(Wet);
// what the ground shows here on average: the means of T_HC_TurfA and T_HC_TurfB, mixed, tinted and yellowed as LAWN_HLSL does it
float k3 = saturate((n2 * 0.55 + T.N(X / 520.0 + 41.0) * 0.45 - 0.50 + 0.10 * k) * 5.0 - 0.08);
float3 g = lerp(float3(0.0720, 0.0698, 0.0256), float3(0.0626, 0.0541, 0.0227), k3) * float3(0.58, 0.70, 0.74) * lerp(0.80, 1.16, n1) * lerp(0.90, 1.08, n3);
g = lerp(g * float3(0.93, 1.04, 0.96), dot(g, W) * float3(1.30, 1.01, 0.46), saturate(n2 * 0.34 + 0.42 * k)) * Tone;
// each tuft has a tone and a hue of its own, or the lawn is one cloth
float own = Rnd, h = frac(Rnd * 7.31), t = VC.r, r = VC.g;
g *= lerp(0.66, 1.38, own) * lerp(float3(0.88, 1.02, 1.05), float3(1.22, 1.03, 0.72), h);
float l = dot(g, W);
// one blade: dark where it comes out of the ground, light at its tip, many tips brown; dead straw between them; and thatch, short and dark, that lies on the soil
float3 live = g * float3(1.0, 1.06, 0.92) * lerp(0.20, 1.98, t) * lerp(0.66, 1.34, r);
live = lerp(live, l * float3(1.80, 1.34, 0.56) * lerp(0.70, 1.30, t), saturate((t - 0.60) / 0.30) * VA * 0.85);
float3 straw = l * float3(2.45, 1.98, 1.14) * lerp(0.34, 1.20, t) * lerp(0.60, 1.40, r), thatch = l * float3(0.62, 0.50, 0.30) * lerp(0.70, 1.30, r);
float3 c = lerp(lerp(live, straw, saturate(VC.b * 2.0 - 1.0)), thatch, saturate(1.0 - abs(VC.b - 0.5) * 4.0));
c = lerp(c, float3(0.0372, 0.0292, 0.0200) * lerp(0.60, 1.25, t) * lerp(0.7, 1.3, r), k * 0.60);          // mud has been trodden into it
c *= lerp(1.0, 0.66, w);
Under = c * lerp(float3(0.80, 0.95, 0.42), float3(0.42, 0.36, 0.22), saturate(VC.b));
OutAO = lerp(0.30, 1.0, saturate(t * 1.4));
OutRough = lerp(0.80, 0.58, w);
return c;"""
WIND = """// a breath that comes and goes, only near by; the storm of the first night is stronger
float f = (1.0 - smoothstep(450.0, 800.0, Dist)) * VC.r * VC.r;
float p = dot(P.xy, float2(0.0130, 0.0170)), gust = 0.35 + 0.65 * pow(0.5 + 0.5 * sin(Time * 0.41 + P.x * 0.0021 - P.y * 0.0013), 2.0);
float a = sin(Time * 1.9 + p) * 0.6 + sin(Time * 4.7 + p * 3.1 + VC.g * 6.28) * 0.4;
return float3(0.82, 0.57, -0.20 * abs(a)) * (a + 0.5) * gust * f * lerp(0.55, 1.6, saturate(Rain));"""
MUD = NOISE + """float2 c = (UV - 0.5) * 2.0, X = P.xy;
float a = T.N(X / 31.0 + 3.0), b = T.N(X / 9.0 + 7.0), d = T.N(X / 3.4 + 1.0), r = length(c);
float m = saturate((1.0 - r - 0.55 * (a - 0.35)) * 2.4) * saturate((0.50 * a + 0.32 * b + 0.18 * d - 0.33) * 7.5);
float w = saturate(Wet);
Rough = lerp(lerp(0.86, 0.60, b), lerp(0.52, 0.30, b), w);
Alpha = m * 0.90;
return Mud * float3(1.16, 1.0, 0.86) * lerp(0.62, 1.02, a) * lerp(1.0, 0.50, w);          // earth that dries is lighter than the grass, wet it is darker"""


class Mat:
    """A material made anew out of a few nodes of HLSL."""

    def __init__(self, name, **settings):
        path = DEST + "/" + name
        self.m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
        mel.delete_all_material_expressions(self.m)
        props(self.m, **settings)

    def ex(self, cls, y=0, x=-900, **kw):
        e = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e

    def weather(self, name, y):
        w = eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather")
        names = [str(p.get_editor_property("parameter_name")) for p in w.get_editor_property("scalar_parameters")] if w else []
        return (self.ex("CollectionParameter", y, collection=w, parameter_name=name), "") if name in names else (self.ex("Constant", y, r=0.0), "")

    def code(self, text, what, asks, outs=(), kind=3, y=0):
        ct = unreal.CustomMaterialOutputType
        c = self.ex("Custom", y, -300, code=text, description=what, output_type=getattr(ct, "CMOT_FLOAT%d" % kind))
        a, b = [], []
        for n in asks:
            i = unreal.CustomInput()
            i.set_editor_property("input_name", n)
            a.append(i)
        for n, w in outs:
            o = unreal.CustomOutput()
            props(o, output_name=n, output_type=getattr(ct, "CMOT_FLOAT%d" % w))
            b.append(o)
        props(c, inputs=a, additional_outputs=b)
        for n, (e, pin) in asks.items():
            if not mel.connect_material_expressions(e, pin, c, n):
                warn("%s: no link to %s" % (self.m.get_name(), n))
        return c

    def done(self, **pins):
        for k, (e, pin) in pins.items():
            if not mel.connect_material_property(e, pin, getattr(unreal.MaterialProperty, "MP_" + k)):
                warn("%s: cannot wire %s" % (self.m.get_name(), k))
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m, False)
        s = mel.get_statistics(self.m)
        log("%s: %d pixel and %d vertex instructions, %d samplers" % (self.m.get_name(), s.num_pixel_shader_instructions, s.num_vertex_shader_instructions, s.num_samplers))
        return self.m


def materials():
    b = Mat("M_Lawn", shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=True, used_with_instanced_static_meshes=True, dithered_lod_transition=True)
    vc, wp = b.ex("VertexColor", 0), b.ex("WorldPosition", 100)
    dist = b.ex("Distance", 200, -600)
    mel.connect_material_expressions(wp, "", dist, "A")
    mel.connect_material_expressions(b.ex("CameraPositionWS", 220), "", dist, "B")
    c = b.code(BLADE, "TD lawn: a blade in the ground's own colours",
               {"VC": (vc, ""), "VA": (vc, "A"), "P": (wp, ""), "Rnd": (b.ex("PerInstanceRandom", 300), ""), "K": (b.ex("PerInstanceCustomData", 380, const_default_value=0.0, data_index=0), ""), "Wet": b.weather("Wetness", 460),
                "Tone": (b.ex("ScalarParameter", 540, parameter_name="Tone", default_value=1.0), "")}, (("Under", 3), ("OutAO", 1), ("OutRough", 1)))
    wind = b.code(WIND, "TD lawn: wind", {"VC": (vc, ""), "P": (wp, ""), "Dist": (dist, ""), "Time": (b.ex("Time", 640), ""), "Rain": b.weather("Rain", 720)}, y=600)
    up = b.code("return float3(0.0, 0.0, S);", "both sides look the way the grass does", {"S": (b.ex("TwoSidedSign", 800), "")}, y=800)
    b.done(BASE_COLOR=(c, ""), SUBSURFACE_COLOR=(c, "Under"), AMBIENT_OCCLUSION=(c, "OutAO"), ROUGHNESS=(c, "OutRough"), SPECULAR=(b.ex("Constant", 900, r=0.22), ""), NORMAL=(up, ""), WORLD_POSITION_OFFSET=(wind, ""))
    # trodden mud, laid over the ground's picture where there is no soil in the mesh
    b = Mat("M_Lawn_Mud")
    b.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)          # before the domain (Substrate)
    b.m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    b.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    wp = b.ex("WorldPosition", 100)
    at = b.code("return P.xy / 130.0;", "over the world", {"P": (wp, "")}, kind=2, y=300)
    tex = b.ex("TextureSample", 300, -100, texture=eal.load_asset("/Game/TheDrop/Textures/HC/T_HC_Mud_BC"))
    mel.connect_material_expressions(at, "", tex, "UVs")
    c = b.code(MUD, "TD lawn: trodden mud", {"UV": (b.ex("TextureCoordinate", 0), ""), "P": (wp, ""), "Mud": (tex, "RGB"), "Wet": b.weather("Wetness", 460)}, (("Rough", 1), ("Alpha", 1)))
    b.done(BASE_COLOR=(c, ""), ROUGHNESS=(c, "Rough"), OPACITY=(c, "Alpha"))


# ------------------------------------------------------------------ meshes
def meshes():
    names = ["SM_Lawn_" + n for n in TUFTS + LONG]
    tmp, tasks = DEST + "/Tmp", []
    for n in names:
        for k in range(3):
            ui = unreal.FbxImportUI()
            props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=False, import_animations=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
            props(ui.get_editor_property("static_mesh_import_data"), combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False,
                  normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
            t = unreal.AssetImportTask()
            props(t, filename=os.path.join(SRC, "%s_LOD%d.fbx" % (n, k)), destination_path=DEST if k == 0 else tmp, destination_name=n if k == 0 else "%s_LOD%d" % (n, k), automated=True, replace_existing=True, save=False)
            t.set_editor_property("options", ui)
            tasks.append(t)
    w, cvar = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), "Interchange.FeatureFlags.Import.FBX"
    prev = str(unreal.SystemLibrary.get_console_variable_string_value(cvar) or "")
    unreal.SystemLibrary.execute_console_command(w, cvar + " 0")
    for n in names:                                                   # an old one keeps its further models otherwise
        if eal.does_asset_exist(DEST + "/" + n):
            sme.remove_lods(eal.load_asset(DEST + "/" + n))
    tools.import_asset_tasks(tasks)
    if prev:
        unreal.SystemLibrary.execute_console_command(w, "%s %s" % (cvar, prev))
    mat = eal.load_asset(DEST + "/M_Lawn")
    for n in names:
        s = eal.load_asset(DEST + "/" + n)
        if s is None:
            warn("FAILED: " + n)
            continue
        ns = s.get_editor_property("nanite_settings")
        props(ns, enabled=False)
        s.set_editor_property("nanite_settings", ns)
        slots = list(s.get_editor_property("static_materials"))[:1]
        slots[0].set_editor_property("material_interface", mat)
        s.set_editor_property("static_materials", slots)
        for k in (1, 2):
            far_one = eal.load_asset("%s/%s_LOD%d" % (tmp, n, k))
            far_one.set_material(0, mat)                               # it has to wear the same, or the engine gives it a slot of its own with the grey default in it: white blades from 4 m on
            if sme.set_lod_from_static_mesh(s, k, far_one, 0, True) != k:
                warn("%s: model %d did not go in" % (n, k))
            sme.set_lod_material_slot(s, 0, k, 0)
        if len(s.get_editor_property("static_materials")) != 1:
            warn("%s: more than one material slot" % n)
        r = s.get_bounds().sphere_radius
        far = 1.35 if "Long" in n else 1.0
        size = [1.0, 1.778 * r / (SECOND * far), 1.778 * r / (THIRD * far)]      # 1.778: how the engine measures it at 90 degrees and 16:9
        screen(s, size)
        for k in range(3):
            sme.enable_section_cast_shadow(s, k == 0, k, 0)              # only what is near throws a shadow
        props(s, generate_mesh_distance_field=False, support_ray_tracing=False)
        eal.save_loaded_asset(s, False)
        log("%s: %s triangles, %.0f cm in radius, changes at %s" % (n, [s.get_num_triangles(k) for k in range(s.get_num_lods())], r, [round(v, 4) for v in sme.get_lod_screen_sizes(s)]))
    eal.delete_directory(tmp)


def screen(s, size):
    if hasattr(sme, "set_lod_screen_sizes"):
        sme.set_lod_screen_sizes(s, size)
        return
    o = unreal.StaticMeshReductionOptions()                            # sets the sizes without reducing anything
    o.set_editor_property("auto_compute_lod_screen_size", False)
    q = []
    for v in size:
        r = unreal.StaticMeshReductionSettings()
        r.set_editor_property("percent_triangles", 1.0)
        r.set_editor_property("screen_size", v)
        q.append(r)
    o.set_editor_property("reduction_settings", q)
    sme.set_lods(s, o)


# ------------------------------------------------------------------ the ground
class Ground:
    def __init__(self):
        with open(os.path.join(SRC, "TD_Lawn_Ground.json")) as fh:
            self.d = d = json.load(fh)
        self.a = {k: zlib.decompress(base64.b64decode(d[k])) for k in ("grass", "mud", "trod")}

    def at(self, what, x, y):
        d = self.d
        i, j = int((x - d["x0"]) // d["step"]), int((y - d["y0"]) // d["step"])
        return self.a[what][j * d["nx"] + i] / 255.0 if 0 <= i < d["nx"] and 0 <= j < d["ny"] else 0.0

    def rim(self, x, y, r):
        """Is there something else than lawn within r?"""
        return any(self.at("grass", x + r * math.cos(a), y + r * math.sin(a)) < 0.5 for a in [k * math.pi / 4 for k in range(8)])


def value(x, y, cell, seed):
    """Smooth noise, 0 to 1."""
    x, y = x / cell, y / cell
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    h = lambda a, b: math.modf(abs(math.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0]      # noqa: E731
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ray(w, a, b):
    h = unreal.SystemLibrary.line_trace_single(w, V(*a), V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h is not None else None
    return t if t is not None and t[0] else None


def wears(t):
    r = t[10].get_material_from_collision_face_index(t[15]) if t[10] else None
    m = r[0] if isinstance(r, tuple) else r
    return m.get_name() if m else ""


def own(a, level):
    return a.get_outermost().get_name() == level


def seg(px, py, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    k = max(0.0, min(1.0, ((px - a[0]) * ux + (py - a[1]) * uy) / max(ux * ux + uy * uy, 1e-9)))
    return math.hypot(px - a[0] - k * ux, py - a[1] - k * uy)


class Place:
    """What the mission's level says about its ground: the frame, where people stand and have walked, where the player goes, what is painted there."""

    def __init__(self, level, like):
        self.level, self.like = level, like
        (ax, ay, az), (bx, by, bz) = LIP
        d = math.hypot(bx - ax, by - ay)
        self.o, yaw = (0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (az + bz)), math.atan2(-(bx - ax) / d, (by - ay) / d)
        actors = [a for a in eas.get_all_level_actors() if own(a, level)]
        for a in actors:
            if re.match(r"Mission_4\d$", a.get_actor_label()):
                p = a.get_actor_location()
                self.o, yaw = (p.x, p.y, p.z), math.radians(a.get_actor_rotation().yaw)
        self.out, self.side = (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))
        self.people, self.goes, self.marks = [], [], []
        lip = self.o[:2]
        starts = []
        for a in actors:
            p, k, n = a.get_actor_location(), a.get_class().get_name(), a.get_actor_label()
            if abs(p.z - self.o[2]) > 350.0:
                continue
            if isinstance(a, unreal.PlayerStart) and n != "PlayerStart_Street":
                starts.append((p.x, p.y))
            elif k == "TDPerson":
                self.people.append((p.x, p.y))
                self.goes.append((p.x, p.y))
            elif k == "TDMissionSpot":
                self.goes.append((p.x, p.y))
            elif isinstance(a, unreal.DecalActor):
                c = a.get_component_by_class(unreal.DecalComponent)
                m, s = c.get_editor_property("decal_material"), c.get_editor_property("decal_size")
                if m and re.search(r"(?i)spray|mark|paint|line|number|cross", m.get_name() + " " + n):
                    self.marks.append((a.get_actor_transform(), s))
        self.goes = [g for g in self.goes if math.hypot(g[0] - lip[0], g[1] - lip[1]) < 1800.0]
        self.path = [(s, lip) for s in starts] + [(lip, g) for g in self.goes] or [(lip, lip)]
        w = WALKS.get(like, ())
        self.walks = [([self.at(*q) for q in w[i]], 100.0 * w[i + 1], w[i + 2]) for i in range(0, len(w), 3)]
        self.bolt = self.at(-0.62, 0.35) if like == "L_M4_Daylight" else None

    def at(self, x, y):
        return self.o[0] + 100.0 * (x * self.out[0] + y * self.side[0]), self.o[1] + 100.0 * (x * self.out[1] + y * self.side[1])

    def way(self, x, y):
        """Metres from where the player goes."""
        return min(seg(x, y, a, b) for a, b in self.path) / 100.0

    def worn(self, x, y):
        """How much of the grass feet have taken, 0 to 1."""
        k = 0.0
        ragged = 0.62 + 0.76 * value(x, y, 46.0, 5)
        for line, half, much in self.walks:
            d = min(seg(x, y, a, b) for a, b in zip(line[:-1], line[1:]))
            k = max(k, much * max(0.0, min(1.0, 1.6 - d / (half * ragged))))
        for p in self.people:
            k = max(k, 0.70 * max(0.0, min(1.0, 1.5 - math.hypot(x - p[0], y - p[1]) / (48.0 * ragged))))
        return k

    def taken(self, x, y, z):
        """A boot, the bolt, something painted on the ground."""
        if any(math.hypot(x - p[0], y - p[1]) < 27.0 for p in self.people) or self.bolt and math.hypot(x - self.bolt[0], y - self.bolt[1]) < 34.0:
            return True
        for t, s in self.marks:
            q = unreal.MathLibrary.inverse_transform_location(t, V(x, y, z))
            if abs(q.x) < s.x + 10.0 and abs(q.y) < s.y and abs(q.z) < s.z:
                return True
        return False


def loaded(level, ground):
    """Loads it, and again until the ground of the streamed city can be hit: just after the editor has started it often cannot."""
    d = ground.d
    spots = [(d["x0"] + (i + 0.5) * d["step"], d["y0"] + (j + 0.5) * d["step"]) for j in range(5, d["ny"], 23) for i in range(5, d["nx"], 29)]
    spots = [s for s in spots if ground.at("grass", *s) > 0.5][:40]
    for n in range(5):
        if not les.load_level(level):
            raise RuntimeError("could not load " + level)
        hits = [ray(world(), (x, y, 300.0), (x, y, -200.0)) for x, y in spots]
        ok = sum(1 for t in hits if t and wears(t).startswith("M_Rim_Grass"))
        if ok > 0.5 * len(spots):
            return
        log("%s: only %d of %d places on the lawn can be hit, once more" % (level, ok, len(spots)))
        time.sleep(2.0)
    raise RuntimeError("the ground cannot be hit")


def solid(level):
    """For the rays: whatever stands or lies in the mission's level can be hit. The level is loaded again afterwards, so nothing of this is saved."""
    n = 0
    for a in eas.get_all_level_actors():
        if own(a, level) and str(a.get_folder_path()) != FOLDER:
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
                c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
                n += 1
    return n


def grow(level, like, ground):
    """Works out every tuft: {mesh: [(x, y, z, normal, yaw, wide, high, how muddy)]}, and where the mud goes."""
    g, p, w, d = random.Random(46), Place(level, like), world(), ground.d
    items, count = {}, {"asked": 0, "not lawn": 0, "feet": 0, "in the way": 0, "foot of something": 0}

    def put(name, x, y, z, n, wide, high, k):
        items.setdefault(name, []).append((x, y, z, n, g.uniform(0.0, 360.0), wide, high, k))

    def lawn(x, y, z0=260.0):
        t = ray(w, (x, y, z0), (x, y, -260.0))
        return t if t and wears(t).startswith("M_Rim_Grass") and t[7].z > 0.68 else None
    for step, lo, hi in ((STEP_NEAR, 0.0, NEAR), (STEP_FAR, NEAR, FAR)):
        for j in range(int((d["ny"] * d["step"]) / step)):
            for i in range(int((d["nx"] * d["step"]) / step)):
                x, y = d["x0"] + (i + 0.5 + g.uniform(-0.45, 0.45)) * step, d["y0"] + (j + 0.5 + g.uniform(-0.45, 0.45)) * step
                if ground.at("grass", x, y) < 0.5:
                    continue
                way = p.way(x, y)
                if not lo <= way < hi:
                    continue
                count["asked"] += 1
                mud, trod, worn = ground.at("mud", x, y), ground.at("trod", x, y), p.worn(x, y)
                patch, small = value(x, y, 230.0, 1), value(x, y, 58.0, 2)
                bare = max(mud ** 0.8, worn)
                if g.random() < bare * 0.94 or g.random() > 1.08 - 0.42 * trod - 0.30 * (patch < 0.28):
                    count["feet"] += 1
                    continue
                t = lawn(x, y)
                if t is None:
                    count["not lawn"] += 1
                    continue
                z = t[5].z
                if p.taken(x, y, z) or any(lawn(x + 11.0 * math.cos(a), y + 11.0 * math.sin(a), z + 45.0) is None for a in (0.4, 2.5, 4.6)):
                    count["in the way"] += 1
                    continue
                k = min(1.0, max(0.85 * worn, 0.8 * mud, 0.35 * trod))
                if k > 0.40:
                    put("D", x, y, z, t[7], g.uniform(0.70, 1.0), g.uniform(0.6, 0.95), k)
                    continue
                name = g.choices(TUFTS, (0.29, 0.24, 0.24, 0.07, 0.10 + 0.34 * (small > 0.62)))[0]
                wide = g.uniform(0.86, 1.16) * (1.45 if step == STEP_FAR else 1.0)
                put(name, x, y, z, t[7], wide, g.uniform(0.82, 1.16) * (0.80 + 0.42 * patch + 0.30 * max(0.0, small - 0.45)) * (1.15 if step == STEP_FAR else 1.0), k)
    # where no mower gets: at the foot of what stands in the city for good, and in the crack along paths and kerbs
    step = 15.0
    for j in range(int((d["ny"] * d["step"]) / step)):
        for i in range(int((d["nx"] * d["step"]) / step)):
            x, y = d["x0"] + (i + 0.5 + g.uniform(-0.45, 0.45)) * step, d["y0"] + (j + 0.5 + g.uniform(-0.45, 0.45)) * step
            if ground.at("grass", x, y) < 0.5 or not ground.rim(x, y, 30.0) or p.way(x, y) > FAR or ground.at("mud", x, y) > 0.45 or g.random() < 1.1 * p.worn(x, y):
                continue
            t = lawn(x, y)
            if t is None or p.taken(x, y, t[5].z):
                continue
            z, foot = t[5].z, False
            for a in [q * math.pi / 4 + 0.2 for q in range(8)]:
                h = ray(w, (x, y, z + 9.0), (x + 24.0 * math.cos(a), y + 24.0 * math.sin(a), z + 9.0))
                if h and abs(h[7].z) < 0.5 and h[9] and h[9].get_outermost().get_name().endswith(CITY):
                    foot = True
                    break
            if foot and g.random() < 0.72:
                count["foot of something"] += 1
                put(g.choice(LONG), x, y, z, V(0.0, 0.0, 1.0), g.uniform(0.75, 1.1), g.uniform(0.55, 1.05), 0.1)
            elif not foot and g.random() < 0.20:
                put("Long_B", x, y, z, t[7], g.uniform(0.6, 0.85), g.uniform(0.30, 0.55), 0.15)
    mud = []
    for line, half, much in p.walks:
        for a, b in zip(line[:-1], line[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 85.0))
            for q in range(n):
                s = (q + g.uniform(0.2, 0.8)) / n
                x, y = a[0] + (b[0] - a[0]) * s + g.gauss(0, 0.22 * half), a[1] + (b[1] - a[1]) * s + g.gauss(0, 0.22 * half)
                t = lawn(x, y)
                if t is not None and not p.taken(x, y, t[5].z):
                    mud.append((x, y, t[5].z, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + g.uniform(-25, 25), g.uniform(60, 95), half * g.uniform(0.9, 1.4), much))
    log("%s: %s; %s; %d patches of mud; %d people, %d painted marks" % (level, count, {k: len(v) for k, v in sorted(items.items())}, len(mud), len(p.people), len(p.marks)))
    return items, mud


def clear():
    n = 0
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER and not a.get_outermost().get_name().endswith(CITY):
            eas.destroy_actor(a)
            n += 1
    return n


def stand(level, items, mud):
    if not les.set_current_level_by_name(level.rsplit("/", 1)[-1]):
        log("could not make %s the current level by name" % level)
    clear()
    M = unreal.MathLibrary
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, V(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label(LABEL)
    act.set_folder_path(FOLDER)
    if not own(act, level):
        raise RuntimeError("the lawn went into " + act.get_outermost().get_name())
    batches, order = [], sorted(items)
    for name in order:
        b = unreal.TDInstanceBatch()
        ts = []
        for x, y, z, n, yaw, wide, high, _ in items[name]:
            r = M.make_rot_from_zx(n, V(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0))
            ts.append(unreal.Transform(location=V(x, y, z), rotation=r, scale=V(wide, wide, high)))
        props(b, mesh=eal.load_asset("%s/SM_Lawn_%s" % (DEST, name)), collision=False, cull_distance=GONE_LONG if name in LONG else GONE, cast_shadow=True, lumen_scene=False, transforms=ts)
        batches.append(b)
    act.set_editor_property("batches", batches)
    act.rebuild()
    comps = {c.get_editor_property("static_mesh").get_name()[len("SM_Lawn_"):]: c for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent)}
    for name in order:
        c = comps[name]
        props(c, world_position_offset_disable_distance=int(STILL), receives_decals=False, visible_in_ray_tracing=False)
        if hasattr(unreal, "ShadowCacheInvalidationBehavior"):
            props(c, shadow_cache_invalidation_behavior=unreal.ShadowCacheInvalidationBehavior.RIGID)
        if hasattr(c, "set_num_custom_data_floats"):
            c.set_num_custom_data_floats(1)
        else:
            props(c, num_custom_data_floats=1)
        for i, q in enumerate(items[name]):
            c.set_custom_data_value(i, 0, q[7], i == len(items[name]) - 1)
    m = eal.load_asset(DEST + "/M_Lawn_Mud")
    for i, (x, y, z, yaw, long, wide, _) in enumerate(mud):
        a = eas.spawn_actor_from_class(unreal.DecalActor, V(x, y, z), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=yaw))
        a.set_actor_label("Lawn_Mud_%02d" % i)
        a.set_folder_path(FOLDER)
        c = a.get_component_by_class(unreal.DecalComponent)
        props(c, decal_material=m, decal_size=V(14.0, wide, long), fade_screen_size=0.004, sort_order=-1)
    log("%s: %d tufts in one actor, %d decals; saved %s" % (level, act.num_instances(), len(mud), les.save_current_level()))


def plant(level, like):
    t0 = time.time()
    ground = Ground()
    loaded(level, ground)
    clear()                                                           # the old lawn's decals would count as marks
    n = solid(level)
    items, mud = grow(level, like, ground)
    loaded(level, ground)                                             # as it is on the disk: what solid() did is gone
    stand(level, items, mud)
    log("%s: done in %.0f s (%d parts could be hit)" % (level, time.time() - t0, n))


def main():
    for what in [s for s in os.environ.get("TD_LAWN", "").split(",") if s]:
        if what == "assets":
            materials()
            meshes()
        elif what == "dev":
            if not les.load_level(MAPS + DEV_OF) or not unreal.EditorLoadingAndSavingUtils.save_map(world(), DEV):
                raise RuntimeError("no copy of " + DEV_OF)
            plant(DEV, DEV_OF)
        elif what.startswith("bare:"):
            if not les.load_level(MAPS + what[5:]) or not unreal.EditorLoadingAndSavingUtils.save_map(world(), DEV + "Off") or not les.load_level(DEV + "Off"):
                raise RuntimeError("no copy of " + what[5:])
            log("%s: a copy without %d actors of the lawn; saved %s" % (what[5:], clear(), les.save_current_level()))
        elif what.startswith("off:"):
            if not les.load_level(MAPS + what[4:]):
                raise RuntimeError("could not load " + what[4:])
            log("%s: %d actors out; saved %s" % (what[4:], clear(), les.save_current_level()))
        else:
            plant(MAPS + what, what)


if __name__ == "__main__" and os.environ.get("TD_LAWN_NO_RUN") != "1":
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit
        warn("FAILED: %s\n%s" % (e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
