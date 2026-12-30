"""THE DROP - rain: everything that reads the weather collection's Rain (0..1), set up in the editor.

    q.ue("unreal/Python/td_ue_rain.py", tag="[TD rain]", who="rain", env={"TD_RAIN_STEPS": "param"})

TD_RAIN_STEPS picks the steps (comma separated); without it every step runs:
  param   adds the scalars Rain, Night and Blackout (default 0) and Cloud (default 0.5) to MPC_TD_Weather and keeps the collection's
          other parameters. TD_Weather sets Rain; only a mission sets Night (it plays at night) and Blackout (the power is out
          in the blocks round the hole; the city's window material reads it). Cloud is how much fair-weather cloud the clear sky carries,
          0 none, 1 overcast (td_ue_sky_overcast.py); nothing sets it yet. A new parameter changes the collection's layout, so
          every material that reads it compiles again: the step waits for all of them, or the next game would draw them grey
          Also the vector HoleCentre (7930, -3126, 0, 0): where the hole's centre lies in the world and, fourth, how many
          degrees the city is turned. Blackout is measured from it, and the rain, its map and the puddles follow it. A
          mission that streams the city in moved or turned sets it
  sounds  export/audio/S_TD_Rain_Open.wav and _Under.wav (tools/synth/td_rain_sounds.py) -> /Game/TheDrop/Audio/Weather,
          looping; TD_Weather plays them
  textures  the rain map (unreal/Python/td_ue_height_bake.py, then blender/td_rain_map.py), the ripples and the running water
          (blender/td_rain_textures.py), all from export/weather
  ground  what the rain wets: ground() below puddles on the asphalt (M_REF_Asphalt, td_ue_textured_materials.py), the paving
          slabs and the road paint (M_City_Paving, M_City_Line*, td_ue_city.py); reach() wets the kit's brick, concrete, plaster and paint where the rain gets to
  rain    the falling rain: meshes (blender/td_rain_meshes.py) and materials
  sky     the overcast dome's texture and material, which have their own script (td_ue_sky_overcast.py)
  splash  the picture of the drops' hits and its two strengths alone
  drips   drops off balconies, shelters, fascias, gutters and torn floors (blender/td_rain_drips.py finds the edges)
  own     the map of one mission's level, with TD_RAIN_NAME=<name> only (td_ue_height_bake.py says how it is made)
  place   the actors Rain_* and Sky_Overcast in L_HalloranCourt, folder Weather. The only step that opens the level: run the
          others with q.ue(..., level=False), beside other people's jobs

How the rain falls. Each mesh is a few thousand loose quads and one draw call. The material moves every quad each frame: it
wraps a box of them round the camera, lets them fall along the wind's slant and hides those that are under something. For that
it reads the rain map, a depth picture taken along the rain: a drop whose depth is more than the map's has already hit a roof, a
balcony or the street. Nothing is drawn while Rain is 0. All of it is lit by the translucency volume and gives off no light
of its own, so a lamp picks it out at night and an unlit night hides it.
  Rain_Near, Rain_Mid   single drops within 4.5 m and 13 m, drawn out by a 1/60 s exposure, never thinner than a pixel (what is
                        too thin gets fainter instead)
  Rain_Sheets           four faint curtains 9.5 to 52 m out, for the drops too small to see one by one
  Rain_SplashNear, _Mid the hits: small crowns on whatever faces up under the open sky
Safe to run again: each step replaces its own work and nothing else. The helpers at the top are shared with
td_ue_sky_overcast.py and td_ue_height_bake.py, which import this file with TD_RAIN_NO_RUN set.
"""
import json
import os
import unreal

TAG = "[TD rain]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "weather")
DST = "/Game/TheDrop/Weather"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
FOLDER = "Weather"
WEATHER_MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
NEW_PARAMS = {"Rain": 0.0, "Night": 0.0, "Blackout": 0.0, "Cloud": 0.5}
NEW_VECTORS = (("HoleCentre", (7930.0, -3126.0, 0.0, 0.0)),)       # cm; a mission that streams the city in turned or moved sets it
AUDIO = "/Game/TheDrop/Audio/Weather"
CENTRE = (4400.0, -2200.0, 0.0)          # where the rain's actors stand; their bounds reach a kilometre from there

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()
F1, F2, F3, F4 = (unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT2,
                  unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


# ------------------------------------------------------------------ helpers
def import_texture(name, compression, sampler=None, srgb=False, mips=True, clamp=False):
    """export/weather/<name>.png -> /Game/TheDrop/Weather/<name>; imported again only when the file changed."""
    src = os.path.join(SRC, name + ".png")
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = DST + "/" + name
    tex = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if tex is None or eal.get_metadata_tag(tex, "TD_SourceStamp") != stamp:
        task = unreal.AssetImportTask()
        for k, v in (("filename", src), ("destination_path", DST), ("destination_name", name), ("replace_existing", True),
                     ("automated", True), ("save", False)):
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])
        tex = eal.load_asset(path)
        eal.set_metadata_tag(tex, "TD_SourceStamp", stamp)
    wrap = unreal.TextureAddress.TA_CLAMP if clamp else unreal.TextureAddress.TA_WRAP
    for k, v in (("srgb", srgb), ("compression_settings", compression), ("address_x", wrap), ("address_y", wrap),
                 ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP if mips else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)):
        tex.set_editor_property(k, v)
    eal.save_loaded_asset(tex, False)
    return tex


def new_material(name, folder=DST, **props):
    """An empty material (an existing one is emptied and keeps its references)."""
    path = folder + "/" + name
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        for _ in range(8):       # delete_all_material_expressions leaves some nodes behind
            left = list(mel.get_material_expressions(m))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(m, e)
    else:
        m = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    for k, v in props.items():
        m.set_editor_property(k, v)
    return m


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, pin="", out=""):
    if not mel.connect_material_expressions(a, out, b, pin):
        unreal.log_warning("%s could not link %s.%s -> %s.%s" % (TAG, a.get_name(), out, b.get_name(), pin))


def custom(m, code, desc, inputs, x, y, out=None, outputs=()):
    """A Custom node. inputs: {pin: node or (node, output name)}; outputs: extra (name, type)."""
    c = ex(m, "Custom", x, y, code=code, description=desc, output_type=out or F3)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", n)
        co.set_editor_property("output_type", t)
        outs.append(co)
    if outs:
        c.set_editor_property("additional_outputs", outs)
    for n, src in inputs.items():
        node, pin = src if isinstance(src, tuple) else (src, "")
        link(node, c, n, pin)
    return c


def weather(m, name, x, y):
    return ex(m, "CollectionParameter", x, y, collection=eal.load_asset(WEATHER_MPC), parameter_name=name)


def tex_object(m, tex, x, y, sampler=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR):
    return ex(m, "TextureObject", x, y, texture=tex, sampler_type=sampler)


def map_object(m, tex, x, y, name=""):
    """The rain map. With a name it is a parameter: ATDNightLevel gives the falling rain another map in a level that has roofs of its own."""
    if name:
        return ex(m, "TextureObjectParameter", x, y, texture=tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE, parameter_name=name)
    return tex_object(m, tex, x, y, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)


def output(m, node, prop, out=""):
    if not mel.connect_material_property(node, out, prop):
        unreal.log_warning("%s could not wire %s to %s" % (TAG, node.get_name(), prop))


def compile_now(m):
    """Waits until every shader of the material is compiled (get_statistics does), so that the next game run finds them ready.
    Until they are, the game draws the default material, and a sky dome without its shader is a black sky."""
    s = mel.get_statistics(m)
    return "%d vertex and %d pixel instructions" % (s.get_editor_property("num_vertex_shader_instructions"),
                                                    s.get_editor_property("num_pixel_shader_instructions"))


def finish(m):
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    log("%s: %s" % (m.get_name(), compile_now(m)))
    return m


def quiet_component(c, sort=0):
    """A weather mesh: no collision, no shadow, not in Lumen's scene or the ray tracing scene, no decals."""
    c.set_collision_profile_name("NoCollision")       # and no longer the mesh asset's own collision, which the level would load again
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for k, v in (("cast_shadow", False), ("affect_dynamic_indirect_lighting", False), ("affect_distance_field_lighting", False),
                 ("visible_in_ray_tracing", False), ("receives_decals", False), ("can_ever_affect_navigation", False),
                 ("translucency_sort_priority", sort), ("generate_overlap_events", False)):
        try:
            c.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s component %s: %s" % (TAG, k, e))


def open_level():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    return les, unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def place_mesh(eas, label, mesh, mat, loc=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), sort=0):
    """One static mesh actor of ours by label: an old one with that label goes first."""
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(*loc), unreal.Rotator(0.0, 0.0, 0.0))
    a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    a.set_actor_scale3d(unreal.Vector(*scale))
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.STATIC)
    c.set_material(0, mat)
    quiet_component(c, sort)
    return a


# ------------------------------------------------------------------ steps
def params(mpc):
    out = {str(p.get_editor_property("parameter_name")): round(p.get_editor_property("default_value"), 4)
           for p in mpc.get_editor_property("scalar_parameters")}
    for p in mpc.get_editor_property("vector_parameters"):
        v = p.get_editor_property("default_value")
        out[str(p.get_editor_property("parameter_name"))] = (round(v.r, 2), round(v.g, 2), round(v.b, 2), round(v.a, 2))
    return out


def step_param():
    """Rain, Night, Blackout, Cloud and HoleCentre on MPC_TD_Weather. A collection that has them already is left alone."""
    mpc = eal.load_asset(WEATHER_MPC)
    if mpc is None:
        raise RuntimeError("no %s: run td_ue_textured_materials.py first" % WEATHER_MPC)
    before = params(mpc)
    for prop, cls, new in (("scalar_parameters", unreal.CollectionScalarParameter, list(NEW_PARAMS.items())),
                           ("vector_parameters", unreal.CollectionVectorParameter, [(n, unreal.LinearColor(*v)) for n, v in NEW_VECTORS])):
        missing = [(n, v) for n, v in new if n not in before]
        if not missing:
            continue
        have = list(mpc.get_editor_property(prop))
        for n, v in missing:
            sp = cls()
            sp.set_editor_property("parameter_name", n)
            sp.set_editor_property("default_value", v)
            have.append(sp)
        mpc.set_editor_property(prop, have)
        eal.save_loaded_asset(mpc, False)
    log("MPC_TD_Weather: %s -> %s" % (before, params(mpc)))
    if params(mpc) != before:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True, include_searchable_names=False,
                                                    include_soft_management_references=False, include_hard_management_references=False)
        done = 0
        for pack in reg.get_referencers(WEATHER_MPC, opt) or []:
            m = eal.load_asset(str(pack))
            if isinstance(m, unreal.Material):
                mel.recompile_material(m)
                compile_now(m)
                done += 1
        log("%d materials that read the collection are compiled again" % done)


def step_sounds():
    """The two loops TD_Weather plays (td_ue_ambience.py's way)."""
    for name in ("S_TD_Rain_Open", "S_TD_Rain_Under"):
        src = os.path.join(ROOT, "export", "audio", name + ".wav")
        path = AUDIO + "/" + name
        st = os.stat(src)
        stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
        if not (eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp):
            task = unreal.AssetImportTask()
            for k, v in (("filename", src), ("destination_path", AUDIO), ("destination_name", name), ("replace_existing", True),
                         ("automated", True), ("save", False)):
                task.set_editor_property(k, v)
            tools.import_asset_tasks([task])
            w = eal.load_asset(path)
            w.set_editor_property("looping", True)
            eal.set_metadata_tag(w, "TD_SourceStamp", stamp)
            eal.save_asset(path)
        w = eal.load_asset(path)
        log("%s: %.2f s, %d channels, looping %s" % (name, w.get_editor_property("duration"), w.get_editor_property("num_channels"),
                                                     w.get_editor_property("looping")))


# ------------------------------------------------------------------ the ground in the rain
RIPPLE, FLOW, RAINMAP = DST + "/T_TD_RainRipple", DST + "/T_TD_RainFlow", DST + "/T_TD_RainMap"
GROUND_TOP = r"""
// Wet ground. Nearly all of it is one dark film with a stretched sheen. Puddles are not painted on: the ground has a height (how
// it has settled, where wheels have worn it, how it falls to the kerb) and Puddles, with a little help from Rain, is the
// water's level over it; over 20 to 40 cm the film turns to a sheen and the sheen to a mirror.
P = TD_IN(P);
Cam = TD_IN(Cam);
float exposed = saturate(1.0 - (SZ - P.z) / 1500.0);      // the street, not 15 m down the hole
float up = saturate(Up);
float w = saturate(Wet) * lerp(0.4, 1.0, up) * exposed;
OutRough = Rough;
OutN = Nt;
[branch] if (w < 0.003)
    return Base;
float rain = saturate(Rain);
float dist = max(length(P - Cam), 1.0);
#define TD_F(u, m) Texture2DSampleLevel(Flow, FlowSampler, u, m)
// under a balcony, a shelter, a car or a roof the ground stays nearly dry. Drops come down at all slants and splash, so the border is a step
// wide and nowhere sharp: eight readings of the rain map on two rings, moved about by slow noise only (fine noise tore it into islands)
float open = 1.0;
{
    float3 rel = P - MO;
    float2 m = TD_UV(rel) + (TD_F(P.xy / 390.0, max(3.0, log2(dist * 0.005))).ba - 0.5) * 70.0 / MW;
    if (all(abs(m - 0.5) < 0.497))
    {
        float t = dot(rel, MD) - 32.0, r1 = 14.0 / MW, r2 = 36.0 / MW;
        float4 d4 = float4(TD_DEPTH(m + float2(0.91, 0.41) * r1), TD_DEPTH(m + float2(-0.41, 0.91) * r1),
                           TD_DEPTH(m + float2(-0.91, -0.41) * r1), TD_DEPTH(m + float2(0.41, -0.91) * r1));
        float4 e4 = float4(TD_DEPTH(m + float2(0.35, 0.94) * r2), TD_DEPTH(m + float2(-0.94, 0.35) * r2),
                           TD_DEPTH(m + float2(-0.35, -0.94) * r2), TD_DEPTH(m + float2(0.94, -0.35) * r2));
        open = dot(step(t, d4), 0.13) + dot(step(t, e4), 0.12);
    }
}
float level = saturate(Pud) + 0.20 * rain;
float edge = TD_F(P.xy / 310.0, max(0.0, log2(dist * 0.0036))).a - 0.5;
float grain = TD_F(P.xy / 43.0, max(0.0, log2(dist * 0.026))).a - 0.5;
float q, run = 0.0;
float2 runN = 0.0;
"""
GROUND_ROAD = r"""
struct TDTrench
{
    float H(float2 p) { float3 v = frac(float3(p.xyx) * 0.1031); v += dot(v, v.yzx + 33.33); return frac((v.x + v.y) * v.z); }
};
TDTrench K;
float2 filmR = float2(0.115, 0.105);                      // the film's roughness: at least, and what the stone's grain adds
// the streets' frame: centre lines every 95 m (105 m, 115 m the other way), kerbs 4 m either side, a gully every 24 m
#define TD_OFF(v, o, s) ((frac(((v) - (o)) / (s) + 0.5) - 0.5) * (s))
float sy = P.y > -4400.0 ? TD_OFF(P.y, 700.0, 9500.0) : TD_OFF(P.y, 0.0, 9500.0);
float sx = P.x < 4750.0 ? TD_OFF(P.x, -3000.0, 10500.0) : TD_OFF(P.x, 12500.0, 11500.0);
bool ew = abs(sy) < 401.0 && abs(sx) > 430.0, ns = abs(sx) < 401.0 && abs(sy) > 430.0;
if ((ew || ns) && P.z < 60.0 && P.z > -60.0)
{
    float a = ew ? P.x : P.y, c = ew ? P.y : P.x, sd = ew ? sy : sx, d = abs(sd);
    float rel = frac((a - (ew ? 500.0 : 800.0)) / 2400.0 + 0.5) - 0.5;      // 0 at a gully, half way between two at +-0.5
    float travel = 1.0 - 2.0 * abs(rel);
    float settle = TD_F(float2(a / 4700.0 + 0.21, c / 2300.0 + 0.4), 0.0).b;                     // hollows a few metres long
    float deep = TD_F(float2(a / 3300.0 + 0.6, (sd > 0.0 ? 0.37 : 0.0) + d * 0.0002), 0.0).b;     // how worn the tracks are here
    float r1 = (d - 126.0) / 44.0, r2 = (d - 272.0) / 54.0;
    float rut = max(0.78 * exp(-r1 * r1), exp(-r2 * r2));                                         // the two wheel tracks of a lane
    float wide = 30.0 + 60.0 * travel * (0.5 + deep);
    float chan = saturate((d - (400.0 - wide)) / wide);                                           // the channel along the kerb
    // the trenches dug across the road (the same ones as in td_road_surface.py): some have sunk
    float2 s = float2(floor(a / 1150.0) + 17.0, floor((ew ? P.y - sy : P.x - sx + 50000.0) / 100.0 + 0.01) + 31.0);
    float sunk = 0.0;
    if (K.H(s) < 0.34 && K.H(s + 8.7) < 0.45)
    {
        float ca = (s.x - 17.0 + 0.5 + (K.H(s + 1.7) - 0.5) * 0.3) * 1150.0;
        float2 h2 = float2(lerp(28.0, 70.0, K.H(s + 2.9)), K.H(s + 3.3) < 0.4 ? 400.0 : 205.0);
        float o = h2.y > 300.0 ? 0.0 : (K.H(s + 4.1) < 0.5 ? -197.0 : 197.0);
        float2 g = abs(float2(a - ca, sd - o)) - h2;
        float wob = (TD_F(float2(a / 1000.0 + 0.3, c / 900.0 + 0.1), 0.0).b - 0.5) * 90.0;
        sunk = (1.0 - smoothstep(-45.0, 45.0, max(g.x, g.y) + wob)) * (0.4 + 0.6 * smoothstep(60.0, 330.0, d));
    }
    q = 0.60 * settle + 0.36 * rut * (0.10 + 1.15 * deep) + 0.40 * chan * (0.35 + 0.65 * travel) + 0.30 * sunk
      - 0.36 * (1.0 - smoothstep(20.0, 150.0, d)) + 0.09 * edge - (0.99 - 0.30 * level);
    // water running down the channel to the gully, wider the further it has come
    float strip = (6.0 + 17.0 * travel) * (0.75 + 0.5 * settle + 0.5 * edge) * saturate(rain * 1.7);
    run = saturate((d - (400.0 - strip)) / 8.0) * step(0.02, rain);
    if (P.x > 6500.0 && P.x < 9500.0 && P.y < 420.0 && P.y > -6500.0)
        run = 0.0;                                            // no kerb left at the hole
    [branch] if (run > 0.01)
    {
        float way = rel > 0.0 ? -1.0 : 1.0;
        float lod = max(0.0, log2(dist * 0.012));
        float2 f1 = TD_F(float2((a - way * 46.0 * T) / 95.0, c / 47.0), lod).rg - 0.5;
        float2 f2 = TD_F(float2((a - way * 74.0 * T) / 63.0, c / 39.0 + 0.37), lod).rg - 0.5;
        runN = f1 + f2;
        if (ns) runN = runN.yx;
    }
}
else
{
    // junctions, yards and flat roofs: a few broad hollows
    float s1 = TD_F(P.xy / float2(5200.0, 4700.0) + float2(0.21, 0.40), 0.0).b;
    float s2 = TD_F(P.xy / float2(1900.0, 2100.0) + float2(0.70, 0.10), 0.0).b;
    q = 0.72 * s1 + 0.24 * s2 + 0.08 * edge - (1.06 - 0.30 * level);
}
"""
GROUND_SLABS = r"""
float2 filmR = float2(0.19, 0.12);
// 600 mm slabs: a few have sunk or tipped where the bed has gone soft, and hold water in their low corner
float2 id = floor(P.xy / 60.0), f = frac(P.xy / 60.0) - 0.5;
float h1 = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
float h2 = frac(h1 * 57.31), h3 = frac(h1 * 911.7);
float soft = TD_F(P.xy / float2(2300.0, 1700.0) + float2(0.13, 0.50), 0.0).b;
float2 tip = float2(cos(h2 * 6.2832), sin(h2 * 6.2832)) * (0.10 + 0.22 * h3);
q = 0.46 * h1 * h1 + 0.60 * soft + dot(tip, f) + 0.05 * edge - (1.16 - 0.30 * level);
"""
GROUND_END = r"""
float lies = pow(up, 16.0) * exposed * open;
float p = smoothstep(-0.05, 0.20, q) * lies;                       // water that stands
float sheen = smoothstep(-0.34, 0.02, q) * pow(up, 8.0) * exposed * open;     // the film thickens towards it
run *= lies;
p = max(p, run * 0.92);
w *= lerp(0.40, 1.0, open);                                         // splashed and soaked from beside even there

// the rings: T_TD_RainRipple holds one disc a drop (height, the way out, when it lands); three layers, each at its own pace
float2 rings = 0.0, film = 0.0;
[branch] if (rain > 0.004 && dist < 2400.0 && open > 0.0)
{
    float close = saturate((2400.0 - dist) / 1500.0);
#define TD_RING(tile, off, rate, into) { \
    float4 r = Texture2DSampleLevel(Rip, RipSampler, P.xy / (tile) + (off), max(0.0, log2(dist * 1.13 / (tile)))); \
    float life = frac(r.a + T * (rate)); \
    float on = step(frac(r.a * 7.31), rain * 0.9 + 0.1); \
    into += (r.gb * 2.0 - 1.0) * (on * r.r * saturate(1.12 - life) * sin(clamp((life - 1.0 + r.r) * 9.0, 0.0, 3.0) * 3.14159)); }
    TD_RING(150.0, float2(0.00, 0.00), 1.9, rings)
    TD_RING(117.0, float2(0.37, 0.71), 2.3, rings)
    TD_RING(183.0, float2(0.74, 0.29), 1.6, rings)
    TD_RING(41.0, float2(0.15, 0.55), 2.9, film)           // on the wet film between: a fine broken sparkle
    rings *= close * open;
    film *= close * open * saturate((1100.0 - dist) / 700.0);
}
// the film is smooth where it covers the grain and broken where the stone stands out of it: lamps and windows smear down it
float coat = filmR.x + filmR.y * saturate((Rough - 0.5) / 0.45 + 0.7 * grain);
coat = lerp(coat, 0.075, sheen);
float still = lerp(0.02, 0.05 + 0.07 * saturate(dist / 3500.0), rain);        // far off, the rings only blur the reflection
OutRough = lerp(lerp(Rough, coat, saturate(w * 1.15)), still, p);
float3 wetN = normalize(float3(Nt.xy * (1.0 - 0.45 * w - 0.4 * sheen * w) + film * 0.28 * w, Nt.z));
float3 pool = normalize(float3(lerp(rings * 0.42, runN * 0.75 + rings * 0.2, run), 1.0));
OutN = normalize(lerp(wetN, pool, p));
return Base * lerp(1.0, 1.0 - 0.62 * Porosity, w) * lerp(1.0, 0.85, sheen * w) * lerp(1.0, 0.85, p);
"""


REACH_HLSL = r"""
// How wet this spot is: Wetness where the rain gets to, `Least` of it where it does not (0 for materials that rooms use too).
// The rain map is asked a hand's width off the surface, so a wall does not shade itself and a room's walls stay dry.
[branch] if (Wet < 0.003)
    return 0.0;
float3 rel = TD_IN(P + N * 25.0) - MO;
float2 m = TD_UV(rel);
if (any(abs(m - 0.5) > 0.497))
    return Wet * lerp(Least, 1.0, step(0.5, N.z));
float t = dot(rel, MD) - 8.0;
float4 d4 = float4(TD_DEPTH(m + float2(1.1, 0.6) / 2048.0), TD_DEPTH(m + float2(-0.6, 1.1) / 2048.0),
                   TD_DEPTH(m + float2(-1.1, -0.6) / 2048.0), TD_DEPTH(m + float2(0.6, -1.1) / 2048.0));
return Wet * lerp(Least, 1.0, dot(step(t, d4), 0.25));
"""


def reach(m, least, x, y):
    """Wetness where the rain reaches, for the materials that do not puddle; the plain collection value until the rain map is
    in the project."""
    wet = weather(m, "Wetness", x - 300, y)
    if not eal.does_asset_exist(RAINMAP) or not os.path.exists(os.path.join(SRC, "TD_RainMap.json")):
        return wet
    return custom(m, map_hlsl() + REACH_HLSL, "TD rain reaches", {
        "Wet": wet, "Least": ex(m, "Constant", x - 300, y + 80, r=least), "P": ex(m, "WorldPosition", x - 300, y + 160),
        "N": ex(m, "VertexNormalWS", x - 300, y + 240), "HC": weather(m, "HoleCentre", x - 500, y + 240), "Map": map_object(m, eal.load_asset(RAINMAP), x - 300, y + 320)}, x, y, F1)


def ground(m, base, rough, normal, up, porosity, surface_z, slabs, x, y):
    """Ground that puddles, for td_ue_textured_materials.py (the asphalt) and td_ue_city.py (the paving slabs). base, rough and
    normal are (node, output name); normal None means flat. Returns the node: its main output is the base colour, then OutRough
    and OutN (tangent space). None when the weather's textures are not in the project yet."""
    if not all(eal.does_asset_exist(p) for p in (RIPPLE, FLOW, RAINMAP)) or not os.path.exists(os.path.join(SRC, "TD_RainMap.json")):
        unreal.log_warning("%s %s: no rain textures yet (td_ue_rain.py), so no puddles" % (TAG, m.get_name()))
        return None
    if normal is None:
        normal = (ex(m, "Constant3Vector", x - 500, y + 60, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0)), "")
    pins = {"Base": base, "Rough": rough, "Nt": normal, "Up": up, "Porosity": ex(m, "Constant", x - 500, y + 130, r=porosity), "SZ": surface_z,
            "P": ex(m, "WorldPosition", x - 500, y + 200), "Cam": ex(m, "CameraPositionWS", x - 500, y + 280), "T": ex(m, "Time", x - 500, y + 360),
            "Wet": weather(m, "Wetness", x - 500, y + 420), "Pud": weather(m, "Puddles", x - 500, y + 490), "Rain": weather(m, "Rain", x - 500, y + 560),
            "HC": weather(m, "HoleCentre", x - 750, y + 560),
            "Rip": tex_object(m, eal.load_asset(RIPPLE), x - 500, y + 630), "Flow": tex_object(m, eal.load_asset(FLOW), x - 750, y + 630),
            "Map": map_object(m, eal.load_asset(RAINMAP), x - 1000, y + 630)}
    return custom(m, map_hlsl() + GROUND_TOP + (GROUND_SLABS if slabs else GROUND_ROAD) + GROUND_END, "TD wet ground", pins, x, y, F3,
                  (("OutRough", F1), ("OutN", F3)))


# ------------------------------------------------------------------ the falling rain
def frame_hlsl():
    """A mission may stream the city in moved and turned. HoleCentre (the collection's vector) says where the hole's centre lies
    in this world and, in its fourth number, how many degrees the city is turned. TD_IN takes a place in the world into the
    city's own frame, where the rain map and the streets are known; TD_OUT brings it back."""
    return """
float cyaw = HC.w * 0.01745329, cc = cos(cyaw), cs = sin(cyaw);
#define TD_IN(v) float3(dot((v).xy - HC.xy, float2(cc, cs)) + 7930.0, dot((v).xy - HC.xy, float2(-cs, cc)) - 3126.0, (v).z - HC.z)
#define TD_OUT(v) float3(HC.x + ((v).x - 7930.0) * cc - ((v).y + 3126.0) * cs, HC.y + ((v).x - 7930.0) * cs + ((v).y + 3126.0) * cc, (v).z + HC.z)
"""


def map_hlsl():
    """The rain map's frame as HLSL constants: TD_DEPTH(uv) is how far along the rain the first hit lies."""
    with open(os.path.join(SRC, "TD_RainMap.json")) as f:
        m = json.load(f)
    v = lambda a: "float3(%.6f, %.6f, %.6f)" % tuple(a)  # noqa: E731
    return frame_hlsl() + """
const float3 MO = %s, MD = %s, MR = %s, MU = %s;
const float MW = %.1f;
#define TD_UV(rel) float2(0.5 + dot(rel, MR) / MW, 0.5 - dot(rel, MU) / MW)
#define TD_DEPTH(uv) (Texture2DSampleLevel(Map, MapSampler, uv, 0.0).r * %.1f + %.1f)
#define TD_Z(uv, t) (MO.z + ((uv).x - 0.5) * MW * MR.z + (0.5 - (uv).y) * MW * MU.z + (t) * MD.z)
const float2 SL = float2(%.4f, %.4f);
""" % (v(m["origin"]), v(m["dir"]), v(m["right"]), v(m["up"]), m["width_cm"], m["depth_max"] - m["depth_min"], m["depth_min"],
       m["slant"][0], m["slant"][1])


STREAK_VS = r"""
// one drop: C its corner, A and B four random numbers. It falls at its own speed through a box that goes with the camera
float amt = saturate(Rain);
float r1 = A.x, r2 = A.y, r3 = B.x, r4 = B.y;
float r5 = frac(r4 * 61.73 + r1 * 17.31), r6 = frac(r3 * 43.17 + r2 * 29.71);
float3 cam = TD_IN(Cam);
float3 none = Cam - WP;                               // all four corners in one point: nothing to draw
Alpha = 0.0;
[branch] if (amt < 0.004 || r5 > lerp(0.05, 1.0, amt))
    return none;
float v = lerp(640.0, 980.0, r4);                     // cm/s: drops of 2 to 4 mm
float lo = -0.45 * Box.z;
float zz = r3 * Box.z - v * T - cam.z - lo;
float k = floor(zz / Box.z);
float z = cam.z + lo + (zz - k * Box.z);
float2 h = frac(sin(float2(k * 12.9898 + r1 * 78.233, k * 39.3468 + r2 * 11.135)) * 43758.5453);   // a new place every fall
float2 q = (float2(r1, r2) + h) * Box.xy - SL * z;
float3 P = float3(cam.xy + (frac((q - cam.xy) / Box.xy) - 0.5) * Box.xy, z);
// under a roof?
float3 rel = P - MO;
float2 uv = TD_UV(rel);
[branch] if (all(abs(uv - 0.5) < 0.499) && dot(rel, MD) > TD_DEPTH(uv) + 2.0)
    return none;
float3 toC = cam - P;
float dist = max(length(toC), 1.0);
toC /= dist;
// rain is seen in depth, not as a wall: with the distance fewer of them show, and those thinner. Most are faint, one in sixteen catches the light
float away = saturate((dist - 300.0) / 600.0), r7 = frac(r5 * 91.73 + r1 * 7.31), r8 = frac(r6 * 57.19 + r2 * 13.77);
[branch] if (r7 < 0.42 * away)
    return none;
float glint = lerp(0.20, 0.85, r8 * r8) + 1.1 * step(0.94, r8);
float len = v * 0.0167 * lerp(0.8, 1.7, r6) * lerp(0.65, 1.0, amt);
float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float w = lerp(0.085, 0.20, r5 * r6 + 0.3 * r6) * lerp(0.75, 1.0, amt);     // half its width
float ww = max(w, lerp(0.60, 0.45, away) * pix);
float hd = length(P.xy - cam.xy);
// a drop nearer than an arm's length would be a thick white bar across the picture: those are left out
float fade = saturate((dist - 80.0) / 110.0) * saturate((0.5 * Box.x - hd) / (0.16 * Box.x))
           * saturate((z - cam.z - lo) / 100.0) * saturate((cam.z + lo + Box.z - z) / 150.0);
Alpha = pow(saturate(w / ww), 0.9) * fade * glint * Strength;
[branch] if (Alpha < 0.0015)
    return none;
float3 side = cross(MD, toC);
side /= max(length(side), 0.05);
float3 W = P + side * ((C.x - 0.5) * 3.4 * ww) - MD * (C.y * len);
return TD_OUT(W) - WP;
"""
STREAK_PS = r"""
float x = (C.x - 0.5) * 3.4;
return saturate(A * exp(-1.5 * x * x) * saturate(C.y * 4.0) * saturate((1.0 - C.y) * 1.8));
"""

SHEET_VS = r"""
// four open cylinders round the camera, sheared along the rain
float amt = saturate(Rain);
float3 cam = TD_IN(Cam);
[branch] if (amt < 0.02)
    return Cam - WP;
float ring = floor(K.x * 4.0);
float R = ring < 0.5 ? 950.0 : ring < 1.5 ? 1700.0 : ring < 2.5 ? 3000.0 : 5200.0;
float a = C.x * 6.2831853;
float h = (C.y * 2.0 - 1.0) * R * 1.7;
float3 W = cam + float3(cos(a) * R, sin(a) * R, 0.0) + float3(-SL * h, h);
return TD_OUT(W) - WP;
"""
SHEET_PS = r"""
WP = TD_IN(WP);
float amt = saturate(Rain);
float ring = floor(K.x * 4.0);
float R = ring < 0.5 ? 950.0 : ring < 1.5 ? 1700.0 : ring < 2.5 ? 3000.0 : 5200.0;
float n = ring < 0.5 ? 12.0 : ring < 1.5 ? 15.0 : ring < 2.5 ? 19.0 : 24.0;
float tall = 2.0 * 6.2831853 * R / n;                 // the picture is twice as high as it is wide
float2 uv = float2(C.x * n + ring * 0.37, (-WP.z - 820.0 * T) / tall + ring * 0.61);
float s1 = Texture2DSample(Streaks, StreaksSampler, uv).g;
float s2 = Texture2DSample(Streaks, StreaksSampler, float2(uv.x * 0.61 + 0.3, uv.y * 0.61 * 0.93)).r;
float gust = Texture2DSample(Streaks, StreaksSampler, float2(C.x * 3.0 + T * 0.017 + ring * 0.21, -WP.z / (tall * 3.0) - T * 0.31)).b;
// the fainter half of the picture's streaks is left out, more of it the farther the curtain, and what stays is thinner and uneven
float cut = 0.34 + 0.045 * ring;
s1 = saturate((s1 - cut) / (1.0 - cut));
s2 = saturate((s2 - cut) / (1.0 - cut));
float a = (s1 * 1.15 + s2 * 0.95) * lerp(0.15, 1.45, gust * gust) + 0.15 * gust;
float ends = saturate((1.0 - abs(C.y * 2.0 - 1.0)) * 2.2);
float soft = saturate((Behind - Here) / (R * 0.10));
float3 rel = WP - MO;
float2 muv = TD_UV(rel);
float open = 1.0;
if (all(abs(muv - 0.5) < 0.499))
    open = saturate((TD_DEPTH(muv) + 20.0 - dot(rel, MD)) / 25.0);
float s = ring < 0.5 ? 0.10 : ring < 1.5 ? 0.13 : ring < 2.5 ? 0.16 : 0.20;
return saturate(a * ends * soft * open * s * amt * amt * Strength);
"""

SPLASH_VS = r"""
// one hit: it lives a fifth of a second, then comes up somewhere else. It stands where the rain through that spot lands
float amt = saturate(Rain);
float r1 = A.x, r2 = A.y, r3 = B.x, r4 = B.y;
float r5 = frac(r4 * 61.73 + r1 * 17.31), r6 = frac(r3 * 43.17 + r2 * 29.71);
float3 cam = TD_IN(Cam);
float3 none = Cam - WP;
Data = 0.0;
[branch] if (amt < 0.01 || r5 > amt * 0.97 + 0.03)
    return none;
float life = lerp(0.18, 0.32, r4);
float ph = T / life + r3 * 7.0;
float k = floor(ph), f = ph - k;
float2 h = frac(sin(float2(k * 12.9898 + r1 * 78.233, k * 39.3468 + r2 * 11.135)) * 43758.5453);
float2 q = (float2(r1, r2) + h) * Box.xy;
float3 P0 = float3(cam.xy + (frac((q - cam.xy) / Box.xy) - 0.5) * Box.xy, 0.0);
float3 rel = P0 - MO;
float2 uv = TD_UV(rel);
float3 H = P0;
[branch] if (all(abs(uv - 0.5) < 0.498))
{
    float t = TD_DEPTH(uv);
    H = P0 + MD * (t - dot(rel, MD));
    float2 e = float2(1.4 / 2048.0, 0.0);
    float zx = TD_Z(uv + e.xy, TD_DEPTH(uv + e.xy)), zy = TD_Z(uv + e.yx, TD_DEPTH(uv + e.yx));
    if (abs(zx - H.z) + abs(zy - H.z) > 20.0)         // an edge or a wall: nothing splashes up there
        return none;
}
if (H.z > cam.z + 400.0 || H.z < cam.z - 2600.0)
    return none;
float3 toC = cam - H;
float dist = max(length(toC), 1.0);
toC /= dist;
float S = lerp(2.6, 6.4, r6 * r6) * lerp(0.7, 1.0, amt);
float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float S2 = max(S, 3.4 * pix);
float hd = length(H.xy - cam.xy);
float a = pow(S / S2, 1.4) * saturate((0.5 * Box.x - hd) / (0.2 * Box.x)) * saturate((dist - 25.0) / 40.0) * lerp(0.5, 1.0, r5) * Strength;
if (a < 0.004)
    return none;
Data = float3(a, floor(f * 8.0), floor(frac(r5 * 7.31 + h.x) * 4.0));
float3 up = float3(0.0, 0.0, 1.0);
float3 vu = normalize(up - toC * toC.z + float3(1e-4, 0.0, 0.0));
float3 U = normalize(lerp(up, vu, 0.65));
float3 side = normalize(cross(U, toC) + float3(1e-5, 0.0, 0.0));
float3 W = H + side * ((C.x - 0.5) * S2) + U * ((C.y - 0.12) * S2);
return TD_OUT(W) - WP;
"""
SPLASH_PS = r"""
float2 uv = float2((saturate(C.x) + floor(D.y + 0.5)) / 8.0, (1.0 - saturate(C.y) + floor(D.z + 0.5)) / 4.0);
return saturate(D.x * Texture2DSample(Splash, SplashSampler, uv).r);
"""


DRIP_VS = r"""
// one place that drips. All four corners lie at its start: A.x the fall (/ 4000 cm), A.y and B.y random, B.x 0 the drop, 1 its hit
float3 cam = Cam;
float3 none = cam - WP;
Data = 0.0;
float drive = max(saturate(Rain), 0.22 * saturate(Wet));          // a wet day still drips a little
float r1 = A.y, r2 = B.y;
float3 S = WP - float3((C.x - 0.5) * 2.0 * cc, (C.x - 0.5) * 2.0 * cs, (C.y - 0.5) * 2.0);
float dist = max(length(cam - S), 1.0);
[branch] if (drive < 0.02 || dist > 4500.0)
    return none;
float h = A.x * 4000.0;
float tf = sqrt(2.0 * h / 980.0);
float period = lerp(0.55, 3.6, r2 * r2) + tf * 0.35;
float ph = T / period + r1 * 13.7;
float k = floor(ph);
float t = (ph - k) * period;
float on = frac(sin(k * 12.9898 + r1 * 78.233) * 43758.5453);
[branch] if (on > drive * 0.85 + 0.05)
    return none;
float3 toC = normalize(cam - S);
float pix = dist * 2.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);
float fade = saturate((4500.0 - dist) / 1500.0) * Strength;
[branch] if (B.x < 0.5)
{
    if (t > tf)
        return none;
    float v = 980.0 * t;
    float len = max(0.8, v * 0.0167);
    float3 P = S - float3(0.0, 0.0, 490.0 * t * t);
    float nd = max(length(cam - P), 1.0);                         // its place may be high overhead while the drop itself passes the eye
    toC = (cam - P) / nd;
    pix *= nd / dist;
    float w = 0.17, ww = max(w, 0.7 * pix);
    // water is clear: a drop near enough to show its width is a faint glint, and one at arm's length is left out
    fade *= saturate((nd - 45.0) / 90.0) * lerp(0.30, 1.0, saturate(0.8 * pix / w));
    float3 side = normalize(cross(float3(0.0, 0.0, 1.0), toC) + float3(1e-5, 0.0, 0.0));
    Data = float3(pow(w / ww, 0.75) * fade * lerp(0.7, 1.0, on), -1.0, 0.0);
    return P + side * ((C.x - 0.5) * 3.4 * ww) + float3(0.0, 0.0, C.y * len) - WP;
}
float f = (t - tf) / 0.26;
[branch] if (f < 0.0 || f > 1.0)
    return none;
float3 H = S - float3(0.0, 0.0, h);
float Sz = lerp(5.0, 9.5, frac(r1 * 7.7)), S2 = max(Sz, 3.4 * pix);
toC = normalize(cam - H);
float3 vu = normalize(float3(0.0, 0.0, 1.0) - toC * toC.z + float3(1e-4, 0.0, 0.0));
float3 U = normalize(lerp(float3(0.0, 0.0, 1.0), vu, 0.65));
float3 sd = normalize(cross(U, toC) + float3(1e-5, 0.0, 0.0));
Data = float3(pow(Sz / S2, 1.4) * fade * 1.2, floor(f * 8.0), floor(on * 97.0 % 4.0));
return H + sd * ((C.x - 0.5) * S2) + U * ((C.y - 0.12) * S2) - WP;
"""
DRIP_PS = r"""
float x = (C.x - 0.5) * 3.4;
float drop = exp(-1.6 * x * x) * saturate(C.y * 5.0) * saturate((1.0 - C.y) * 1.6);
float2 uv = float2((saturate(C.x) + floor(max(D.y, 0.0) + 0.5)) / 8.0, (1.0 - saturate(C.y) + floor(D.z + 0.5)) / 4.0);
float hit = Texture2DSample(Splash, SplashSampler, uv).r;
return saturate(D.x * (D.y < -0.5 ? drop : 2.0 * hit));
"""


def no_collision(mesh):
    """Nobody can touch, stand on or trace the weather: no shapes, and exact traces ask the (missing) shapes instead of the quads."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    shapes = sms.get_simple_collision_count(mesh) + sms.get_convex_collision_count(mesh)
    if shapes:
        sms.remove_collisions(mesh)
    body = mesh.get_editor_property("body_setup")
    was = str(body.get_editor_property("collision_trace_flag"))
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    eal.save_loaded_asset(mesh, False)
    log("%s: %d collision shapes, traces were %s" % (mesh.get_name(), shapes, was))


def import_rain_mesh(name, far=True):
    """export/weather/<name>.fbx as it is: exact UVs, no welding, no Nanite, and (far) bounds that never leave the view."""
    task = unreal.AssetImportTask()
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("convert_scene_unit", True), ("auto_generate_collision", False),
                 ("generate_lightmap_u_vs", False), ("remove_degenerates", False), ("build_nanite", False),
                 ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        try:
            d.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s option %s: %s" % (TAG, k, e))
    for k, v in (("filename", os.path.join(SRC, name + ".fbx")), ("destination_path", DST), ("destination_name", name),
                 ("replace_existing", True), ("automated", True), ("save", False), ("options", ui)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    mesh = eal.load_asset(DST + "/" + name)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    bs = sms.get_lod_build_settings(mesh, 0)
    for k, v in (("remove_degenerates", False), ("use_full_precision_u_vs", True), ("recompute_normals", False),
                 ("recompute_tangents", False), ("generate_lightmap_u_vs", False), ("distance_field_resolution_scale", 0.0)):
        bs.set_editor_property(k, v)
    sms.set_lod_build_settings(mesh, 0, bs)
    more = unreal.Vector(100000.0, 100000.0, 40000.0) if far else unreal.Vector(100.0, 100.0, 4000.0)
    mesh.set_editor_property("positive_bounds_extension", more)
    mesh.set_editor_property("negative_bounds_extension", more)
    eal.save_loaded_asset(mesh, False)
    return mesh, sms.get_number_verts(mesh, 0), sms.get_num_uv_channels(mesh, 0)


def rain_material(name, colour):
    """A lit see-through material: its light comes from the translucency volume, one reading a corner."""
    m = new_material(name, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT,
                     two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_PER_VERTEX_NON_DIRECTIONAL)
    for k, v in (("enable_responsive_aa", True), ("cast_dynamic_shadow_as_masked", False)):
        try:
            m.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s %s: %s" % (TAG, name, k, e))
    output(m, ex(m, "Constant3Vector", -200, -300, constant=unreal.LinearColor(colour[0], colour[1], colour[2], 1.0)), MP.MP_BASE_COLOR)
    output(m, ex(m, "Constant", -200, -200, r=0.0), MP.MP_SPECULAR)
    output(m, ex(m, "Constant", -200, -130, r=1.0), MP.MP_ROUGHNESS)
    return m


def world_pos(m, x, y):
    return ex(m, "WorldPosition", x, y, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)


def uv(m, i, x, y):
    return ex(m, "TextureCoordinate", x, y, coordinate_index=i)


def quad_pins(m, tex_map, box, strength):
    """What every quad material's vertex code reads."""
    return {"WP": world_pos(m, -1300, 0), "Cam": ex(m, "CameraPositionWS", -1300, 80), "T": ex(m, "Time", -1300, 160),
            "C": uv(m, 0, -1300, 220), "A": uv(m, 1, -1300, 290), "B": uv(m, 2, -1300, 360), "Rain": weather(m, "Rain", -1300, 430),
            "HC": weather(m, "HoleCentre", -1500, 430), "Map": map_object(m, tex_map, -1300, 500, "RainMap"),
            "Box": ex(m, "VectorParameter", -1300, 700, parameter_name="Box", default_value=unreal.LinearColor(box[0], box[1], box[2], 0.0)),
            "Strength": ex(m, "ScalarParameter", -1300, 860, parameter_name="Strength", default_value=strength)}


def to_pixel(m, node, out, x, y):
    """A value worked out per corner, handed to the pixels."""
    v = ex(m, "VertexInterpolator", x, y)
    link(node, v, "", out)
    return v


def mat_streaks(tex_map):
    m = rain_material("M_TD_RainStreaks", (0.80, 0.86, 0.92))
    c = custom(m, map_hlsl() + STREAK_VS, "TD rain drop", quad_pins(m, tex_map, (900.0, 900.0, 900.0), 0.55), -800, 200, F3, (("Alpha", F1),))
    output(m, c, MP.MP_WORLD_POSITION_OFFSET)
    o = custom(m, STREAK_PS, "TD rain streak", {"C": uv(m, 0, -800, 0), "A": to_pixel(m, c, "Alpha", -500, 300)}, -250, 60, F1)
    output(m, o, MP.MP_OPACITY)
    return finish(m)


def mat_splash(tex_map, tex):
    m = rain_material("M_TD_RainSplash", (0.82, 0.87, 0.92))
    c = custom(m, map_hlsl() + SPLASH_VS, "TD rain hit", quad_pins(m, tex_map, (700.0, 700.0, 0.0), 0.6), -800, 200, F3, (("Data", F3),))
    output(m, c, MP.MP_WORLD_POSITION_OFFSET)
    o = custom(m, SPLASH_PS, "TD splash", {"C": uv(m, 0, -800, 0), "D": to_pixel(m, c, "Data", -500, 300),
                                          "Splash": tex_object(m, tex, -800, -200)}, -250, 60, F1)
    output(m, o, MP.MP_OPACITY)
    return finish(m)


def mat_drips(tex):
    m = rain_material("M_TD_RainDrips", (0.84, 0.89, 0.94))
    pins = {"WP": world_pos(m, -1300, 0), "Cam": ex(m, "CameraPositionWS", -1300, 80), "T": ex(m, "Time", -1300, 160),
            "C": uv(m, 0, -1300, 220), "A": uv(m, 1, -1300, 290), "B": uv(m, 2, -1300, 360), "Rain": weather(m, "Rain", -1300, 430),
            "Wet": weather(m, "Wetness", -1300, 500), "HC": weather(m, "HoleCentre", -1500, 500), "Strength": ex(m, "ScalarParameter", -1300, 570, parameter_name="Strength", default_value=0.8)}
    c = custom(m, frame_hlsl() + DRIP_VS, "TD drip", pins, -800, 200, F3, (("Data", F3),))
    output(m, c, MP.MP_WORLD_POSITION_OFFSET)
    o = custom(m, DRIP_PS, "TD drip's look", {"C": uv(m, 0, -800, 0), "D": to_pixel(m, c, "Data", -500, 300),
                                              "Splash": tex_object(m, tex, -800, -200)}, -250, 60, F1)
    output(m, o, MP.MP_OPACITY)
    return finish(m)


def mat_sheets(tex_map, tex):
    m = rain_material("M_TD_RainSheets", (0.80, 0.86, 0.92))
    pins = {"WP": world_pos(m, -1300, 0), "Cam": ex(m, "CameraPositionWS", -1300, 80), "C": uv(m, 0, -1300, 220), "K": uv(m, 1, -1300, 290),
            "Rain": weather(m, "Rain", -1300, 430), "HC": weather(m, "HoleCentre", -1500, 430)}
    c = custom(m, map_hlsl().replace("#define TD_DEPTH", "//") + SHEET_VS, "TD rain curtain", pins, -800, 200, F3)
    output(m, c, MP.MP_WORLD_POSITION_OFFSET)
    o = custom(m, map_hlsl() + SHEET_PS, "TD rain curtain's drops", {
        "WP": ex(m, "WorldPosition", -800, -400), "C": uv(m, 0, -800, -300), "K": uv(m, 1, -800, -240), "T": ex(m, "Time", -800, -180),
        "Rain": weather(m, "Rain", -800, -120), "HC": weather(m, "HoleCentre", -1000, -120), "Streaks": tex_object(m, tex, -800, -50), "Map": map_object(m, tex_map, -1000, -50, "RainMap"),
        "Behind": ex(m, "SceneDepth", -800, 60), "Here": ex(m, "PixelDepth", -800, 120),
        "Strength": ex(m, "ScalarParameter", -1000, 120, parameter_name="Strength", default_value=1.0)}, -300, -200, F1)
    output(m, o, MP.MP_OPACITY)
    return finish(m)


def instance(name, parent, box=None, strength=None):
    path = DST + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    if box:
        mel.set_material_instance_vector_parameter_value(mi, "Box", unreal.LinearColor(box[0], box[1], box[2], 0.0))
    if strength is not None:
        mel.set_material_instance_scalar_parameter_value(mi, "Strength", strength)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    compile_now(mi)
    return mi


# label: (mesh, material, box in cm, strength)
LAYERS = (("Rain_Near", "SM_TD_RainStreaks", "MI_TD_RainStreaks_Near", (900.0, 900.0, 900.0), 0.50),
          ("Rain_Mid", "SM_TD_RainStreaks", "MI_TD_RainStreaks_Mid", (2600.0, 2600.0, 1500.0), 0.75),
          ("Rain_Sheets", "SM_TD_RainSheets", "MI_TD_RainSheets", None, 1.0),
          ("Rain_SplashNear", "SM_TD_RainSplash", "MI_TD_RainSplash_Near", (700.0, 700.0, 0.0), 0.95),
          ("Rain_SplashMid", "SM_TD_RainSplash", "MI_TD_RainSplash_Mid", (2400.0, 2400.0, 0.0), 1.50))


def step_textures():
    """What the wet ground reads too (td_ue_textured_materials.py and td_ue_city.py build it through ground())."""
    tc = unreal.TextureCompressionSettings
    import_texture("T_TD_RainRipple", tc.TC_VECTOR_DISPLACEMENTMAP)
    import_texture("T_TD_RainFlow", tc.TC_VECTOR_DISPLACEMENTMAP)
    # greyscale, not displacement: that one reads a picture's alpha, which a 16 bit grey picture does not have
    tex_map = import_texture("T_TD_RainMap", tc.TC_GRAYSCALE, mips=False, clamp=True)
    for k, v in (("never_stream", True), ("filter", unreal.TextureFilter.TF_BILINEAR)):
        tex_map.set_editor_property(k, v)
    eal.save_loaded_asset(tex_map, False)
    log("rain map %dx%d, ripples, running water" % (tex_map.blueprint_get_size_x(), tex_map.blueprint_get_size_y()))


def step_own():
    """The rain map of one mission's level, T_TD_RainMap_<TD_RAIN_NAME>: for a level where something stands that L_HalloranCourt does not have."""
    import shutil
    name = os.environ["TD_RAIN_NAME"]
    shutil.copy2(os.path.join(SRC, name, "T_TD_RainMap.png"), os.path.join(SRC, "T_TD_RainMap_%s.png" % name))
    tex = import_texture("T_TD_RainMap_" + name, unreal.TextureCompressionSettings.TC_GRAYSCALE, mips=False, clamp=True)
    for k, v in (("never_stream", True), ("filter", unreal.TextureFilter.TF_BILINEAR)):
        tex.set_editor_property(k, v)
    eal.save_loaded_asset(tex, False)
    log("own rain map %s %dx%d" % (name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))


def step_ground():
    """Every material the rain wets, made again by the scripts that own them (TD_RAIN_ONLY=M_REF_Asphalt: that one, and the
    paving slabs)."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    kit = ["M_REF_Asphalt", "M_HC_Brick", "M_HC_Concrete", "M_HC_BrokenCore", "M_HC_Plaster", "M_HC_FramePaint", "M_HC_SteelPaint"]
    kit = [n for n in kit if n in os.environ.get("TD_RAIN_ONLY", ",".join(kit))]
    os.environ.update({"TD_RAIN_NO_RUN": "1", "TD_CITY_NO_RUN": "1", "TD_TEXTURED_ONLY": ",".join(kit) or "none"})
    import td_ue_textured_materials  # noqa: F401  (it does its work when it is imported)
    import td_ue_city
    td_ue_city.mat_paving()
    for name, colour in td_ue_city.LINES.items():
        td_ue_city.mat_line(name, colour, 0.6)
    done = ["/Game/TheDrop/Materials/HC/" + n for n in kit] + ["/Game/TheDrop/City/Materials/M_City_" + n for n in ("Paving", "LineWhite", "LineYellow")]
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "td_ue_rim.py")):
        os.environ["TD_RIM_NO_RUN"] = "1"          # the street itself is the rim's ground: its road, its paint and its paths puddle too
        import td_ue_rim
        for name, make in (("M_Rim_Asphalt", lambda n: td_ue_rim.asphalt(n, True)), ("M_Rim_Path", lambda n: td_ue_rim.path(n, True)), ("M_Rim_Paint", td_ue_rim.paint)):
            make(name)
            done.append(td_ue_rim.BASE + "/Materials/" + name)
    for path in done:
        uses = 0
        m = eal.load_asset(path)
        for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
            uses += bool(mel.set_material_usage(m, u))
        mel.recompile_material(m)
        eal.save_loaded_asset(m, False)
        log("%s: %s%s" % (m.get_name(), compile_now(m), ", usage flags set again" if uses else ""))


def step_rain():
    tc = unreal.TextureCompressionSettings
    tex_map = eal.load_asset(RAINMAP)
    streaks = import_texture("T_TD_RainSheet", tc.TC_BC7)
    splash = import_texture("T_TD_RainSplash", tc.TC_BC7)
    meshes = {}
    for name in ("SM_TD_RainStreaks", "SM_TD_RainSplash", "SM_TD_RainSheets"):
        meshes[name], n, uvs = import_rain_mesh(name)
        log("%s: %d corners, %d UV sets" % (name, n, uvs))
    parent = {"SM_TD_RainStreaks": mat_streaks(tex_map), "SM_TD_RainSplash": mat_splash(tex_map, splash),
              "SM_TD_RainSheets": mat_sheets(tex_map, streaks)}
    for label, mesh, mi, box, strength in LAYERS:
        instance(mi, parent[mesh], box, strength)
    for name in sorted(parent) + ["SM_TD_RainDrips"]:
        if eal.does_asset_exist(DST + "/" + name):
            try:
                no_collision(eal.load_asset(DST + "/" + name))
            except Exception as e:  # noqa: the rain itself must still be saved
                unreal.log_warning("%s collision of %s: %s" % (TAG, name, e))
    log("materials: %s and %d instances" % (", ".join(sorted(m.get_name() for m in parent.values())), len(LAYERS)))


def step_splash():
    """The hits alone: their picture (blender/td_rain_textures.py splash) and how strong they are."""
    import_texture("T_TD_RainSplash", unreal.TextureCompressionSettings.TC_BC7)
    for label, mesh, mi, box, strength in LAYERS:
        if mesh == "SM_TD_RainSplash":
            instance(mi, eal.load_asset(DST + "/M_TD_RainSplash"), box, strength)
    log("the hits: picture and two instances")


def step_drips():
    """Drops off the edges of balconies, shelters, fascias, gutters and the torn floors (blender/td_rain_drips.py)."""
    mesh, n, uvs = import_rain_mesh("SM_TD_RainDrips", far=False)
    mat_drips(import_texture("T_TD_RainSplash", unreal.TextureCompressionSettings.TC_BC7))
    log("SM_TD_RainDrips: %d corners, %d UV sets" % (n, uvs))


def sky_script():
    import sys
    os.environ.update({"TD_RAIN_NO_RUN": "1", "TD_SKY_NO_RUN": "1"})
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import td_ue_sky_overcast
    return td_ue_sky_overcast


def step_sky():
    """The overcast dome's texture and material (td_ue_sky_overcast.py), here so that one editor run can do all of the weather."""
    log("%s made" % sky_script().assets().get_name())


def step_place():
    """The only step that opens the level: the weather's actors, each one replaced by label."""
    les, eas = open_level()
    for label, mesh, mi, _, _ in LAYERS:
        place_mesh(eas, label, eal.load_asset(DST + "/" + mesh), eal.load_asset(DST + "/" + mi), loc=CENTRE, sort=20)
    place_mesh(eas, "Rain_Drips", eal.load_asset(DST + "/SM_TD_RainDrips"), eal.load_asset(DST + "/M_TD_RainDrips"), sort=20)
    sky_script().place(eas)
    ours = sorted(a.get_actor_label() for a in eas.get_all_level_actors() if str(a.get_folder_path()) == FOLDER)
    log("in the level: %s; saved %s" % (", ".join(ours), les.save_current_level()))


STEPS = (("param", step_param), ("sounds", step_sounds), ("textures", step_textures), ("ground", step_ground),
         ("rain", step_rain), ("splash", step_splash), ("drips", step_drips), ("sky", step_sky), ("place", step_place)) + ((("own", step_own),) if os.environ.get("TD_RAIN_NAME") else ())


def run(tag, steps, want):
    """Runs the wanted steps (all of them without a list), each on its own so that one failure does not cost the others."""
    failed = []
    for name, step in steps:
        if want and name not in want:
            continue
        try:
            step()
        except Exception as e:  # noqa
            import traceback
            for line in traceback.format_exc().splitlines():
                unreal.log_warning("%s Traceback %s" % (tag, line))
            failed.append("%s: %s" % (name, e))
    unreal.log("%s %s" % (tag, "FAILED: " + "; ".join(failed) if failed else "done: " + (", ".join(want) or "all")))


if not os.environ.get("TD_RAIN_NO_RUN"):
    try:
        run(TAG, STEPS, [s for s in os.environ.get("TD_RAIN_STEPS", "").replace(" ", "").split(",") if s])
    finally:
        unreal.SystemLibrary.quit_editor()
