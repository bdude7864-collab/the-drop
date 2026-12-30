"""THE DROP - mission 1.8's level, L_M1_Cordon: the rim three mornings after the collapse, by daylight for the first time in a mission.

    q.ue("unreal/Python/td_ue_cordon.py", tag="[TD cordon]", who="lead", level=True)      TD_CORDON=level | stand | light

    level (the default) makes everything; stand: only what stands on the ground or hangs in the wall; light: only the morning's light, once more. TD_LOOK="fog=0.1,lux=5" changes LOOK.
    Several looks in one go: td_ue_look.py with TD_HOOK=td_ue_cordon and TD_TRIES="{'a': {}, 'b': {'fog': 0.1}}", views named a_..., b_...

The level is made new each time out of the functions of 1.2 and 1.4 (td_ue_edge.py, td_ue_bus41.py), so what changes there changes here as well. The night is
not theirs any more: the lamps are out, the rain has stopped, and the sun stands low behind the hole in thin fog, so that everything between it and Eli is a
shape first and a thing second. The city's own daylight is put out in the game by ATDNightLevel as in the night missions, because this morning has its own.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_BUS41_NO_RUN"] = "1"
import td_ue_bus41 as B  # noqa: E402

E, F, H = B.E, B.F, B.H
TAG = "[TD cordon]"
E.TAG = F.TAG = H.TAG = B.TAG = TAG
E.MARK = "TD_M18"
E.LEVEL = B.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M1_Cordon"
V, eal, eas, les = unreal.Vector, B.eal, B.eas, B.les
LIGHT = "Cordon/Light"
MATS = "/Game/TheDrop/Environment/Cordon/Materials"
LOOK_FROM = (6.5, 5.25)               # on the shelf, metres along the wall and out of it: level ground at its right end, an arm's length from the drop
FENCE_Y = 245.0
GATE_X, GATE_Y = 3640.0, 560.0        # the hoarding across the road; the player begins outside, before the open gate
PLAYER = ((3300.0, 560.0), 0.0)

# The morning, all of it. sun_at: where it stands (degrees, seen from the gate straight ahead is 0 and to the left is negative); sun_up: how high; lux through
# the mist; wide: how big it is behind the haze, which is how soft the shadows are. sky also stands in for the light that bounces about in a street.
LOOK = {"sun_at": -33.0, "sun_up": 14.0, "lux": 4.8, "kelvin": 5900.0, "wide": 4.0, "shafts": 1.4, "rayleigh": 0.018, "mie": 0.006, "sky": 3.0, "sky_colour": (255, 250, 242), "sky_mist": 0.8,
        "fog": 0.10, "fog_falloff": 0.06, "fog_z": -100.0, "mist": 0.50, "glow": 2.1, "glow_size": 8.0, "opaque": 0.93, "forward": 0.62, "extinction": 1.0, "reach": 9000.0,
        "bias": -0.15, "low": 20.0, "high": 90.0, "ev_min": -1.0, "ev_max": 7.0, "shadow": 0.66, "highlight": 0.72, "toe": 0.52, "slope": 0.86,
        "rain": 0.0, "wetness": 0.62, "puddles": 0.55, "gloom": 0.70, "night": 0.0, "blackout": 1.0}
WEATHER = ("rain", "wetness", "puddles", "gloom", "night", "blackout")
for _part in filter(None, os.environ.get("TD_LOOK", "").split(",")):
    _k, _v = _part.split("=")
    LOOK[_k.strip()] = float(_v)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def setp(c, **kw):
    """Sets what the engine knows; a setting that was renamed is reported and does not stop the level."""
    for k, v in kw.items():
        try:
            c.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s.%s: %s" % (TAG, c.get_class().get_name(), k, e))


def light_actors():
    out = {}
    for label, cls in (("MorningSun", unreal.DirectionalLight), ("MorningAir", unreal.SkyAtmosphere), ("MorningSky", unreal.SkyLight), ("MorningFog", unreal.ExponentialHeightFog),
                       ("MorningEye", unreal.PostProcessVolume)):
        out[label] = next((a for a in eas.get_all_level_actors() if E.mine(a) and a.get_actor_label() == label), None) or E.put(cls, label, (6000.0, 0.0, 3000.0), folder=LIGHT)
    return out


def morning(v=None):
    """Makes the light or sets it once more. v: LOOK with changes."""
    v = dict(LOOK, **(v or {}))
    a = light_actors()
    a["MorningSun"].set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-v["sun_up"], yaw=v["sun_at"] + 180.0), False)
    c = a["MorningSun"].get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, intensity=v["lux"], use_temperature=True, temperature=v["kelvin"], light_source_angle=v["wide"], atmosphere_sun_light=True, cast_volumetric_shadow=True,
         volumetric_scattering_intensity=v["shafts"], shadow_bias=0.65, shadow_slope_bias=0.75)
    setp(a["MorningAir"].get_component_by_class(unreal.SkyAtmosphereComponent), mie_scattering_scale=v["mie"], mie_anisotropy=0.76, rayleigh_scattering_scale=v["rayleigh"])
    s = a["MorningSky"].get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(s, real_time_capture=True, intensity=v["sky"], light_color=unreal.Color(r=v["sky_colour"][0], g=v["sky_colour"][1], b=v["sky_colour"][2], a=255), lower_hemisphere_is_black=True,
         volumetric_scattering_intensity=v["sky_mist"])      # ATDMissionCordon takes this away on the way down: nothing shades it
    a["MorningFog"].set_actor_location(V(6000.0, 0.0, v["fog_z"]), False, False)
    f = a["MorningFog"].get_component_by_class(unreal.ExponentialHeightFogComponent)
    grey = lambda k, r=1.0, g=1.0, b=1.0: unreal.LinearColor(k * r, k * g, k * b, 1.0)      # noqa: E731
    # beyond the volume that the lights reach it is one pale grey, warm towards the sun: the atmosphere's own blue would fill the hole with ink
    setp(f, fog_density=v["fog"], fog_height_falloff=v["fog_falloff"], enable_volumetric_fog=True, volumetric_fog_scattering_distribution=v["forward"], volumetric_fog_extinction_scale=v["extinction"],
         volumetric_fog_distance=v["reach"], volumetric_fog_albedo=unreal.Color(r=244, g=245, b=248, a=255), fog_max_opacity=v["opaque"],
         sky_atmosphere_ambient_contribution_color_scale=grey(0.0), fog_inscattering_luminance=grey(v["mist"], 0.96, 1.0, 1.04),
         directional_inscattering_luminance=grey(v["glow"], 1.0, 0.86, 0.66), directional_inscattering_exponent=v["glow_size"], directional_inscattering_start_distance=1500.0)
    eye = a["MorningEye"]
    eye.set_editor_property("unbound", True)
    eye.set_editor_property("priority", -50.0)
    st = eye.get_editor_property("settings")
    st.set_editor_property("override_auto_exposure_method", True)
    st.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    for k, x in (("auto_exposure_low_percent", v["low"]), ("auto_exposure_high_percent", v["high"]), ("auto_exposure_bias", v["bias"]), ("auto_exposure_min_brightness", v["ev_min"]),
                 ("auto_exposure_max_brightness", v["ev_max"]), ("local_exposure_shadow_contrast_scale", v["shadow"]), ("local_exposure_highlight_contrast_scale", v["highlight"]),
                 ("local_exposure_detail_strength", 1.0), ("film_toe", v["toe"]), ("film_slope", v["slope"])):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, x)
    eye.set_editor_property("settings", st)
    for x in eas.get_all_level_actors():
        if E.mine(x) and isinstance(x, unreal.TDNightLevel):
            E.props(x, **{k: v[k] for k in WEATHER})
    return v


# For td_ue_look.py with TD_HOOK=td_ue_cordon: a view called "b_road" is taken with the changes under "b".
TRIES = {}
if os.environ.get("TD_TRIES"):
    import ast
    TRIES = ast.literal_eval(os.environ["TD_TRIES"])


def before(view):
    v = morning(TRIES.get(view.split("_")[0], {}))
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mpc = eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather")
    for k in WEATHER:
        unreal.MaterialLibrary.set_scalar_parameter_value(w, mpc, k.title(), v[k])


def lamps_out():
    """Everything the night missions lit by lamps, once the lamps are off: the light actors go, the glass and the stands stay."""
    gone = [a for a in eas.get_all_level_actors() if E.mine(a) and isinstance(a, unreal.Light) and str(a.get_folder_path()) != LIGHT and not isinstance(a, unreal.DirectionalLight)]
    n = len(gone)
    eas.destroy_actors(gone)
    # and their glass: every material of ours that still glows gets a twin that does not
    mel, twins = unreal.MaterialEditingLibrary, {}
    for a in eas.get_all_level_actors():
        if not E.mine(a):
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if not isinstance(m, unreal.MaterialInstanceConstant) or mel.get_material_instance_scalar_parameter_value(m, "Glow") <= 0.0:
                    continue
                name = m.get_name()
                if name not in twins:
                    path = MATS + "/" + name + "_Out"
                    t = eal.load_asset(path) if eal.does_asset_exist(path) else eal.duplicate_asset(m.get_path_name().split(".")[0], path)
                    mel.set_material_instance_scalar_parameter_value(t, "Glow", 0.0)
                    mel.update_material_instance(t)
                    eal.save_loaded_asset(t)
                    twins[name] = t
                c.set_material(i, twins[name])
    log("%d lamps are out, and the glass of %d kinds: %s" % (n, len(twins), ", ".join(sorted(twins))))


def rim():
    dark = {k: E.glow_material("M_Edge_%s_Off" % k.title(), c, 0.0) for k, c in (("sodium", (60, 58, 54)), ("face", (150, 152, 150)), ("amber", (120, 66, 14)), ("red", (120, 12, 10)), ("steel", (150, 152, 150)))}
    E.CREW_VAN = dict(at=(4560.0, 925.0, 0.0), yaw=0.0)      # at the kerb this time
    E.PEOPLE = [(l, w, (4010.0, 395.0, 0.0) if l == "Moss" else at, 184.0 if l == "Moss" else yaw, name, "M18_Ruiz_01" if l == "Captain" else "") for l, w, at, yaw, name, first in E.PEOPLE]
    E.floods(dark["face"], dark["steel"])
    E.vehicles(dark)
    folk = E.people()
    E.SITE.dress(vars(E))
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label() == "AnchorKit":
            eas.destroy_actor(a)
    lamps_out()
    return folk


PLACE = "Cordon/Play"
SWING = 95.0
PROPS = "/Game/TheDrop/Props/Cordon/"
OUT_AT = 1.35                 # m: how high over the shelf his lowest anchor is
STEPS = (-3340.0, -2200.0, -780.0)      # his other three, cm: on the lower ledge, half way, and under the edge; where the rope hangs within an arm of the wall
BOARD, STALL = (5905.0, 40.0), (5010.0, 168.0)


MISSING = set()


def drawn(name, label, at, along=(1.0, 0.0), folder="Cordon/Props", flip=False, collide=True, movable=False, scale=1.0):
    """One of the props, its long side (its own X) along the given direction."""
    m = E.asset(PROPS + name)
    if m is None:
        MISSING.add(name)
        return None
    a = E.put(unreal.StaticMeshActor, label, at, (0.0, 0.0, math.degrees(math.atan2(along[1], along[0])) + (180.0 if flip else 0.0)), folder)
    c = a.static_mesh_component
    if movable:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(m)
    if not collide:
        c.set_collision_profile_name("NoCollision")
    a.set_actor_scale3d(V(scale, scale, scale))
    return a


def hit(a, b, skip=()):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    h = unreal.SystemLibrary.line_trace_single(world, V(*a), V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, list(skip), unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h is not None else None
    return (t[4], t[6]) if t is not None and t[0] else (None, None)


def wall(fr, t, z, far=4.0):
    """The wall's surface there and which way it faces."""
    skip = [a for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()).startswith("Cordon/")]
    at, n = hit(fr.at(t, far, z), fr.at(t, -5.0, z), skip)
    if at is None:
        raise RuntimeError("no wall at t %.1f, z %.0f" % (t, z))
    return at, n


def wall_or_none(fr, t, z, far=4.0):
    try:
        return wall(fr, t, z, far)
    except RuntimeError:       # past a corner of the hole
        return None, None


def in_wall(name, label, at, n, movable=False, drop=0.0):
    """Something bolted to the wall: its X out of it, its Z up."""
    a = drawn(name, label, (at.x, at.y, at.z), collide=False, movable=movable)
    if a is not None:
        a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xz(n, V(0.0, 0.0, 1.0)), False)
        if drop:
            a.add_actor_local_rotation(unreal.Rotator(roll=drop, pitch=0.0, yaw=0.0), False, False)
    return a


MARKS = 6                             # SB-07 is the first he finds; the ones below it count down to 01


def mark_material(number):
    """Old spray paint, a ring and a number (tools/make_cordon_marks.py): one material, and an instance for each number."""
    mel, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    tex, src = "T_Cordon_Mark_%02d" % number, os.path.join(ROOT, "export", "cordon", "marks", "T_Cordon_Mark_%02d.png" % number)
    folder = MATS.rsplit("/", 1)[0] + "/Textures"
    disk = os.path.join(ROOT, "TheDrop", "Content", folder[len("/Game/"):], tex + ".uasset")
    if not eal.does_asset_exist(folder + "/" + tex) or os.path.getmtime(src) > os.path.getmtime(disk):
        t = unreal.AssetImportTask()
        for k, v in dict(filename=src, destination_path=folder, destination_name=tex, automated=True, replace_existing=True, save=False).items():
            t.set_editor_property(k, v)
        tools.import_asset_tasks([t])
        a = eal.load_asset(folder + "/" + tex)
        a.set_editor_property("srgb", False)
        a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
        eal.save_loaded_asset(a, False)
    master, name = MATS + "/M_Cordon_Mark", "MI_Cordon_Mark_%02d" % number
    if not eal.does_asset_exist(master):
        m = tools.create_asset("M_Cordon_Mark", MATS, unreal.Material, unreal.MaterialFactoryNew())
        P = unreal.MaterialProperty
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        x = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
        x.set_editor_property("parameter_name", "Mark")
        x.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
        x.set_editor_property("texture", eal.load_asset(folder + "/" + tex))
        mel.connect_material_property(x, "R", P.MP_OPACITY)
        c = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, -250)
        c.set_editor_property("parameter_name", "Paint")
        c.set_editor_property("default_value", unreal.LinearColor(0.33, 0.028, 0.016, 1.0))
        mel.connect_material_property(c, "", P.MP_BASE_COLOR)
        r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300)
        r.set_editor_property("r", 0.86)
        mel.connect_material_property(r, "", P.MP_ROUGHNESS)
        mel.recompile_material(m)
        eal.save_loaded_asset(m, False)
    if not eal.does_asset_exist(MATS + "/" + name):
        i = tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, eal.load_asset(master))
        mel.set_material_instance_texture_parameter_value(i, "Mark", eal.load_asset(folder + "/" + tex))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    i = eal.load_asset(MATS + "/" + name)
    if mel.get_material_instance_vector_parameter_value(i, "Paint").r < 0.32:
        mel.set_material_instance_vector_parameter_value(i, "Paint", unreal.LinearColor(0.33, 0.028, 0.016, 1.0))
        eal.save_loaded_asset(i, False)
    return i


def mark(label, number, at, m, eye=None):
    """The ring sits round the bolt, the number under it. A decal looks along its own X, into the wall; its picture's foot is its Y.
    Whoever sprayed them did it as a road painter does: drawn out, so that they read from the place above from which one looks along the wall (eye)."""
    down = V(0.0, 0.0, -1.0)
    turn = unreal.MathLibrary.make_rot_from_xy(m * -1.0, down)
    foot = unreal.MathLibrary.transform_direction(unreal.Transform(rotation=turn), V(0.0, 1.0, 0.0))
    side = unreal.MathLibrary.transform_direction(unreal.Transform(rotation=turn), V(0.0, 0.0, 1.0))
    tall = wide = 1.0
    if eye is not None:
        sight = unreal.MathLibrary.normal(at - eye)
        shows = lambda v: (v - sight * unreal.MathLibrary.dot_vector_vector(v, sight)).length()
        tall, wide = (min(2.6, 1.0 / max(shows(v), 0.1)) for v in (foot, side))
    c = at + foot * (64.0 * tall * (0.5 - 150.0 / 512.0))
    a = E.put(unreal.DecalActor, label, (c.x, c.y, c.z), folder=PLACE)
    a.set_actor_rotation(turn, False)
    d = a.get_editor_property("decal")
    d.set_editor_property("decal_material", mark_material(number))
    d.set_editor_property("decal_size", V(22.0 + 14.0 * (wide - 1.0), 32.0 * tall, 32.0 * wide))


def runs(label, at, m, w, h):
    """Rust and lime that ran down the rock from a bolt: that is what the lamp finds first."""
    a = E.put(unreal.DecalActor, label, (at.x, at.y, at.z - 50.0 * h + 3.0), folder=PLACE)
    a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xy(m * -1.0, V(0.0, 0.0, -1.0)), False)
    c = a.get_editor_property("decal")
    c.set_editor_property("decal_material", E.asset("/Game/TheDrop/Environment/Court/Materials/MI_Court_Runs"))
    c.set_editor_property("decal_size", V(16.0, 50.0 * h, 50.0 * w))


def person(label, who, base, at, yaw, sits=False, name="", first="None", way="Idle", idle=None, **kw):
    """Somebody with a face of their own (/Characters/<base>/Kit)."""
    human = unreal.load_object(None, "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s.BP_%s_C" % (who, who, who)) if eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (who, who)) else None
    d = "/Game/TheDrop/Characters/%s/Kit/" % base
    kit = E.asset(d + "SKM_%s_Kit" % base)
    if human is None or kit is None:
        unreal.log_warning("%s %s is not there yet" % (TAG, label))
        return None
    z = E.GROUND.z(at[0], at[1]) + (at[2] if len(at) > 2 else 0.0) + (62.0 if sits else 90.0)
    a = E.put(unreal.TDPerson, label, (at[0], at[1], z), (0.0, 0.0, yaw), "Cordon/People")
    E.props(a, sits=sits, human=human, kit=kit, idle=E.asset(idle or d + "AS_TD_%s_%s" % (base, way)), person_name=name or who, talk_first=first, **kw)
    a.set_actor_location(V(at[0], at[1], z), False, False)
    return a


def hoarding():
    """Carrick's fence across the road, brand new, and its gate, which stands open. Every piece looks out to the street with its X; the picture goes over A, L, R, B."""
    out, half = {}, 180.0
    z = lambda y: E.GROUND.z(GATE_X, y)
    n = 0
    for side, order in ((-1.0, "AB"), (1.0, "BA")):
        y, k = GATE_Y + side * (half + 4.0), 0
        while abs(y - GATE_Y) < 760.0:
            mid = y + side * 122.0
            drawn("SM_Cordon_Hoarding_" + order[k % 2], "Hoarding_%d" % (n + 1), (GATE_X, mid, z(mid)), (-1.0, 0.0), "Cordon/Hoarding")
            y += side * 244.0
            n, k = n + 1, k + 1
        name = "L" if side < 0.0 else "R"
        # the leaves stand open into the site, a little more than square; ATDMissionCordon swings them shut by GateSwing
        g = drawn("SM_Cordon_Gate_" + name, "Gate_" + name, (GATE_X, GATE_Y + side * half, z(GATE_Y + side * half)), (-1.0, 0.0), "Cordon/Hoarding", movable=True)
        if g is not None:
            g.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0 + side * SWING), False)
        out[name] = g
    return out


def ramp(fr, ground, t0=1.5, t1=4.8, n=4.95, long_=323.0):
    """A slab of the road that leans on the rubble at the shelf's right end: the way up to where one can look down. It is laid twice: the first time to see how far
    its worn top lies under its highest point."""
    m = B.solid(B.RIM + "SM_Rim_Slab_C")
    b = m.get_bounding_box()
    z0 = max(ground(t0 + 0.25, n + d) for d in (-0.5, 0.0, 0.5)) + 7.0
    z1 = max(ground(t1 + e, n + d) for e in (-0.2, 0.0, 0.2) for d in (-0.4, 0.0, 0.4)) + 1.0
    up = math.asin(min(0.45, max(0.0, (z1 - z0) / long_)))
    run = long_ * math.cos(up) / 100.0
    turn = unreal.MathLibrary.make_rot_from_xy(V(fr.t[0] * math.cos(up), fr.t[1] * math.cos(up), math.sin(up)), V(-fr.n[0], -fr.n[1], 0.0))
    mid = unreal.MathLibrary.transform_direction(unreal.Transform(rotation=turn), V((b.min.x + b.max.x) / 2.0, (b.min.y + b.max.y) / 2.0, b.max.z))
    a = E.put(unreal.StaticMeshActor, "Cordon_Ramp", fr.at(t0, n, z0), (0.0, 0.0, 0.0), "DeadAir/Traces")
    a.static_mesh_component.set_static_mesh(m)
    a.set_actor_rotation(turn, False)
    plane = lambda t: z0 + (t - t0) * 100.0 * math.tan(up)
    lift = 0.0
    for _ in range(2):
        c = fr.at(t0 + run / 2.0, n, plane(t0 + run / 2.0) + lift)
        a.set_actor_location(V(c[0] - mid.x, c[1] - mid.y, c[2] - mid.z), False, False)
        low = sorted(plane(t) - ground(t, n + d) for t in (t0 + 0.6, t0 + 1.2, t0 + 1.8, t0 + 2.4) for d in (-0.4, 0.0, 0.4))
        lift += low[len(low) // 2]
    log("a slab leans on the rubble from t %.1f, z %.0f to t %.1f, z %.0f (%.0f degrees), lifted by %.0f; along it %s" % (
        t0, z0, t0 + run, plane(t0 + run), math.degrees(up), lift, " ".join("%.0f" % ground(t0 - 0.3 + 0.3 * i, n) for i in range(16))))


def round_the_corner(eye, down_there, before, skip):
    """A place on the rock beside the one who looks down, within reach of his hand and out of what he sees while he looks there: only somebody who turns round finds it.
    before: where his eyes were on the way there; from none of them it can be seen."""
    way = math.degrees(math.atan2(down_there.y - eye.y, down_there.x - eye.x))
    best = None
    for i in range(60):
        turn = -180.0 + 6.0 * i
        if abs(turn) < 66.0:
            continue
        for tip in range(-48, 6, 6):
            a, b = math.radians(way + turn), math.radians(tip)
            d = V(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
            p, m = hit((eye.x, eye.y, eye.z), (eye.x + d.x * 205.0, eye.y + d.y * 205.0, eye.z + d.z * 205.0), skip)
            if p is None or abs(m.z) > 0.6:
                continue
            far, faces, up = (p - eye).length(), -(d.x * m.x + d.y * m.y + d.z * m.z), p.z - (eye.z - 158.0)
            if far < 85.0 or faces < 0.25 or not 55.0 < up < 165.0:
                continue
            c = p + m * 9.0
            hidden = sum(hit(e, (c.x, c.y, c.z), skip)[0] is not None for e in before)
            # the rock round it catches its light: how much of it lies near
            near = sum(hit((c.x, c.y, c.z), (c.x + 90.0 * math.cos(g), c.y + 90.0 * math.sin(g), c.z + h), skip)[0] is not None for g in (0.0, 0.8, 1.6, 2.4, 3.1, 3.9, 4.7, 5.5) for h in (-30.0, 30.0))
            score = 3.0 * hidden + 0.12 * near - 0.012 * abs(far - 135.0) - 0.010 * abs(up - 120.0) - 0.012 * abs(abs(turn) - 100.0) + faces
            if best is None or score > best[0]:
                best = (score, p, m, turn, far, up, hidden)
    if best is None:
        raise RuntimeError("no rock within reach of the place he looks from")
    _, p, m, turn, far, up, hidden = best
    log("the light stick hangs %.0f degrees to his side, %.0f cm from his eyes, %.0f cm over his feet; out of sight from %d of %d places on the way" % (turn, far, up, hidden, len(before)))
    return p, m


def anchors(fr):
    """His four, the old ones, the mud, and far down beside them what has to be found."""
    got = {"take": [], "hanger": [], "kara": [], "mud": []}

    def spot(label, name, at, verb, what, hold, half):
        a = E.put(unreal.TDMissionSpot, "Cordon_" + label, at, folder=PLACE)
        E.props(a, spot_id=name, verb=verb, spot_name=what, hold_seconds=hold, box_half=V(*half), enabled=False)
        return a

    xyz = lambda p: (p.x, p.y, p.z)
    # the lowest: in the wall over the shelf, two steps from the foot of the rope
    end = 2.1
    floor = B.drop(fr, end, 1.45, start=-5450.0)
    places = [(end, floor + 100.0 * OUT_AT)] + [(0.42, z) for z in STEPS]
    for i, (t, z) in enumerate(places):
        at, n = wall(fr, t, z)
        for kind, name in (("stud", "Own_Stud"), ("hanger", "Own_Hanger"), ("kara", "Own_Kara")):
            a = in_wall("SM_Cordon_" + name, "Own_%d_%s" % (i, kind), at, n, movable=kind != "stud")
            if kind in got and a is not None:
                got[kind].append(a)
        got["take"].append(spot("TakeOut_%d" % i, "TakeOut_%d" % i, xyz(at + n * 9.0), "Take out", "the anchor", 4.2, (24, 24, 24)))
        got.setdefault("at", []).append((round(t, 2), round(z), [round(q) for q in xyz(at)]))
    at, n = wall(fr, end + 0.17, floor + 100.0 * OUT_AT - 5.0)
    got["bolt"] = in_wall("SM_Cordon_Bolt_Tag", "Old_01_Tag", at, n)
    for k in "ABC":
        a = in_wall("SM_Cordon_Mud_" + k, "Old_01_Mud_" + k, at, n, movable=True)
        if a is not None:
            got["mud"].append(a)
    got["wipe"] = spot("Wipe", "Wipe", xyz(at + n * 7.0), "Wipe", "the mud away", 0.8, (16, 16, 16))
    # where he holds his face close to it: sockets of the mesh, or until it has them a guess
    for k, guess in (("Tag", at + n * 4.0 - V(0.0, 0.0, 5.0)), ("Eye", at + n * 3.0 - V(0.0, 0.0, 3.0))):
        got[k], got[k + "Out"] = guess, n
        sock = got["bolt"].static_mesh_component.static_mesh.find_socket(k) if got["bolt"] is not None else None
        if sock is not None:
            here = got["bolt"].get_actor_transform()
            rel = sock.get_editor_property("relative_rotation")
            got[k] = unreal.MathLibrary.transform_location(here, sock.get_editor_property("relative_location"))
            got[k + "Out"] = unreal.MathLibrary.transform_direction(here, unreal.MathLibrary.get_forward_vector(rel))
        else:
            unreal.log_warning("%s the old bolt has no socket %s" % (TAG, k))
    got["back"] = spot("ClipBack", "ClipBack", (0.0, 0.0, 0.0), "Clip", "back in", 0.9, (30, 30, 30))
    got["back"].set_actor_location(got["take"][2].get_actor_location(), False, False)

    # The line of old bolts goes down the wall to the right of the shelf, which is upright there. Under the rest of the shelf the rock falls back, and from above
    # one sees nothing of it. The place to look from is the top of the rubble on that side; each bolt goes where it can be seen from there.
    rnd = unreal.RandomStream(18)
    f = lambda lo, hi: unreal.MathLibrary.random_float_in_range_from_stream(rnd, lo, hi)
    skip = [a for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()).startswith("Cordon/")]
    foot = lambda t, n: B.drop(fr, t, n, start=-5450.0, end=-6400.0)
    ramp(fr, foot)
    got["end"] = fr.at(LOOK_FROM[0], LOOK_FROM[1], foot(*LOOK_FROM))
    eye = V(got["end"][0], got["end"][1], got["end"][2] + 158.0)
    # he does not stand to the centimetre: what is to be seen has to be seen from a step to every side as well
    eyes = [xyz(eye)] + [(x, y, max(foot(t, n), got["end"][2] - 25.0) + 156.0) for t, n in ((LOOK_FROM[0] + a, LOOK_FROM[1] + b) for a, b in ((0.3, 0.0), (-0.3, 0.0), (0.0, 0.3), (0.0, -0.3)))
                           for x, y, _ in (fr.at(t, n, 0.0),)]
    sees = lambda q, of=None: all(hit(e, xyz(q), skip)[0] is None for e in eyes[:of])
    face = lambda t, z: wall_or_none(fr, t, z, 24.0)

    def seen(z, ts, of=None):
        """The places on the wall at that height that can be seen from there: (p, m, t, how far)."""
        out = []
        for t in ts:
            p, m = face(t, z)
            if p is None or abs(m.z) > 0.7 or not sees(p + m * 9.0, of):
                continue
            # the whole mark round it has to lie open and more or less flat
            whole = 0
            for dt, dz in ((-0.30, 16.0), (0.30, 16.0), (-0.30, -40.0), (0.30, -40.0)):
                q, u = face(t + dt, z + dz)
                whole += q is not None and (q - p).length() < 75.0 and u.x * m.x + u.y * m.y + u.z * m.z > 0.75 and sees(q + u * 6.0, 1)
            far = (p - eye).length()
            facing = -((p.x - eye.x) * m.x + (p.y - eye.y) * m.y + (p.z - eye.z) * m.z) / far
            if facing > (0.2 if of else 0.32) and whole >= (3 if of else 4):
                out.append((p, m, t, far / 100.0, facing))
        return out

    ts = [7.0 + 0.2 * i for i in range(46)]
    z, t, old = eye.z - 270.0, None, []
    for i in range(MARKS):
        got_one = seen(z, ts) or seen(z, ts, 1)
        if got_one:
            c = max(got_one, key=lambda c: c[4] / max(c[3], 4.0) - (0.0 if t is None else 0.010 * abs(c[2] - t)))      # how wide it looks from there
            t = c[2]
        else:
            t = (t or 9.0) + f(-0.12, 0.2)
            p, m = face(t, z)
            c = None if p is None else (p, m, t, 0.0, 0.0)
        if c is not None:
            old.append(c)
            in_wall("SM_Cordon_Bolt_" + "BC"[i % 2], "Old_%02d" % (i + 2), c[0], c[1], drop=f(-14.0, 14.0))
            runs("Old_%02d_Runs" % (i + 2), c[0], c[1], f(0.22, 0.34), f(1.3, 2.1))
            mark("Old_%02d_Mark" % (i + 2), MARKS - i, c[0], c[1], eye)
        z -= f(370.0, 420.0)
    got["second"], got["third"] = old[0][0] + old[0][1] * 5.0, old[1][0] + old[1][1] * 5.0
    got["way"] = [V(*fr.at(a, b, foot(a, b))) for a, b in ((1.1, 2.0), (end, 1.55))]
    got["out"] = [V(*fr.at(a, b, foot(a, b))) for a, b in ((0.7, 3.4), (1.1, 4.95), (3.2, 4.95), (5.0, 5.1))]
    log("one looks from t %.1f, n %.1f, z %.0f; the bolts from there, metres (0: out of sight), and how much of its face each shows: %s" % (LOOK_FROM + (got["end"][2], " ".join("%.1f/%.2f" % (o[3], o[4]) for o in old))))

    # the stick: somebody has tied it to a bolt at the height of his chest, round the corner from the place he looks from
    before = [(q.x, q.y, q.z + 158.0) for q in got["out"][1:]] + [(q.x, q.y, q.z + 158.0) for q in (V(*fr.at(t_, n_, foot(t_, n_))) for t_, n_ in ((5.6, 5.2),))]
    p, m = round_the_corner(eye, got["second"], before, skip)
    in_wall("SM_Cordon_Bolt_C", "Old_Stick", p, m)
    s = E.put(unreal.StaticMeshActor, "Old_LightStick", xyz(p + m * 5.5 - V(0.0, 0.0, 13.0)), (0.0, 0.0, 0.0), PLACE)
    s.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    s.static_mesh_component.set_static_mesh(E.asset("/Game/TheDrop/Props/Rescue/SM_Light_Stick"))
    s.static_mesh_component.set_collision_profile_name("NoCollision")
    s.static_mesh_component.set_cast_shadow(False)
    s.set_actor_rotation(unreal.Rotator(roll=7.0, pitch=9.0, yaw=40.0), False)
    got["stick"], got["grab"] = s, spot("Stick", "Stick", xyz(p + m * 10.0 - V(0.0, 0.0, 10.0)), "Take", "the light stick", 0.8, (18, 18, 20))
    log("anchors at %s; the first old bolt at %s, second %s, third %s; the stick at %s" % (
        got["at"], [round(q) for q in xyz(got["bolt"].get_actor_location())] if got["bolt"] else "-", [round(q) for q in xyz(got["second"])], [round(q) for q in xyz(got["third"])], [round(q) for q in xyz(p)]))
    return got


def play(fr):
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    x, y = PLAYER[0]
    E.put(unreal.PlayerStart, "PlayerStart_Cordon", (x, y, E.GROUND.z(x, y) + 98.0), (0.0, 0.0, PLAYER[1]), PLACE)
    day = E.put(unreal.TDNightLevel, "TD_Morning", (4600.0, 0.0, 300.0), folder=PLACE)
    E.props(day, hide_meshes=[unreal.Name(n) for n in E.NOT_YET], **{k: LOOK[k] for k in WEATHER})
    rope = E.put(unreal.TDRopeTestHarness, "TD_Rope", (4800.0, 0.0, 300.0), folder=PLACE)
    rope.set_editor_property("show_readout", False)
    gate = hoarding()
    g = anchors(fr)
    gz = E.GROUND.z(*BOARD)
    drawn("SM_Cordon_Board", "Board", (BOARD[0], BOARD[1], gz), (-1.0, 0.0), "Cordon/Props")
    drawn("SM_Cordon_Stall", "Stall", (STALL[0], STALL[1], E.GROUND.z(*STALL)), (0.0, 1.0), "Cordon/Props")
    # what people have left, on the pavement before the gate: three panels of site fence in a row, their front to the road
    for k, fx in (("A", 3440.0), ("B", 3092.0), ("C", 2744.0)):
        at = (fx, FENCE_Y, E.GROUND.z(fx, FENCE_Y))
        drawn("SM_Cordon_Fence", "Fence_" + k, at, (0.0, 1.0), "Cordon/Props")
        drawn("SM_Cordon_Flowers_" + k, "Flowers_" + k, at, (0.0, 1.0), "Cordon/Props", collide=False)
    # until the two of them are made somebody else stands in their places, so that the mission can be played
    lyle = person("Lyle", "Lyle", "Lyle", (5600.0, 130.0), 12.0, name="Mr Lyle") or person("Lyle", "Gareth", "Gareth", (5600.0, 130.0), 12.0, name="Mr Lyle",
                                                                                              idle="/Game/TheDrop/Characters/Lyle/Kit/AS_TD_Lyle_Idle")      # Gareth's own sits
    boss = person("Carrick", "Carrick", "Carrick", (5705.0, 315.0), -63.0, name="Owen Carrick", helmet=E.asset("/Game/TheDrop/Characters/Carrick/Kit/SM_Carrick_Hat"), hidden_under_helmet=[]) or person("Carrick", "Callum", "Callum", (5705.0, 315.0), -63.0, name="Owen Carrick")
    joyce = person("Joyce", "Joyce", "Joyce", (STALL[0] - 118.0, STALL[1] - 62.0), 78.0, sits=True, name="Joyce", faces_player=False)
    drawn_chair = E.mesh("/Game/TheDrop/Props/Home/Meshes/SM_Home_Chair_B", "Joyce_Chair", (STALL[0] - 118.0, STALL[1] - 62.0, E.GROUND.z(STALL[0] - 118.0, STALL[1] - 62.0)), 78.0, "Cordon/Props")
    import td_ue_people as P
    ox, oy = STALL[0] + 10.0, STALL[1] - 74.0
    okafor = E.put(unreal.TDPerson, "MrOkafor", (ox, oy, E.GROUND.z(ox, oy) + 62.0), (0.0, 0.0, 90.0), "Cordon/People")
    E.props(okafor, person_name="Mr Okafor", sits=True, faces_player=False)
    E.props(okafor, **P.okafor())
    okafor.set_actor_location(V(ox, oy, E.GROUND.z(ox, oy) + 62.0), False, False)
    for i in range(2):
        E.mesh("/Game/TheDrop/Environment/Shop/Meshes/SM_Shop_Crate", "Okafor_Crate_%d" % (i + 1), (ox, oy, E.GROUND.z(ox, oy) + 33.0 * i), 4.0 + 7.0 * i, "Cordon/Props")
    lorry = [E.mesh(E.CM + "SM_City_CarCarter", "Carrick_Car", (4350.0, 690.0, E.GROUND.z(4350.0, 690.0)), 3.0, "Cordon/Party")]
    corners = [fr.at(t, n_, 0.0) for t in (-10.0, 6.0) for n_ in (-0.6, 14.0)]
    box = unreal.Box(V(min(q[0] for q in corners), min(q[1] for q in corners), -6420.0), V(max(q[0] for q in corners), max(q[1] for q in corners), -5520.0))
    line = E.put(unreal.TDMissionSpot, "Cordon_Line", fr.at(0.03, 1.6, B.drop(fr, 0.03, 1.6) + 110.0), folder=PLACE)
    E.props(line, spot_id="Line", verb="Clip in", spot_name="to your rope", hold_seconds=1.2, box_half=V(26.0, 26.0, 90.0), enabled=False)
    phone = E.put(unreal.TDMissionSpot, "Cordon_PickUp", (x, y, 250.0), folder=PLACE)
    E.props(phone, spot_id="PickUp", verb="Pick up", spot_name="", hold_seconds=0.0, box_half=V(40.0, 40.0, 40.0), enabled=False)
    out = V(fr.n[0], fr.n[1], 0.0)
    m = E.put(unreal.TDMissionCordon, "Cordon_Mission", fr.at(0.0, 6.0, -5400.0), folder=PLACE)
    E.props(m, captain=by.get("Captain"), council=lyle, boss=boss, with_boss=[a for a in lorry if a is not None], take_out=g["take"], hangers=g["hanger"], karabiners=g["kara"], clip_back=g["back"],
            wipe=g["wipe"], mud=g["mud"], tag_at=g["Tag"], tag_out=g["TagOut"], eye_at=g["Eye"], eye_out=g["EyeOut"], second_at=g["second"], third_at=g["third"], stick=g["stick"], take_stick=g["grab"], pick_up=phone, line=line, end_at=V(*g["end"]), way=g["way"], way_out=g["out"], gate_left=gate.get("L"), gate_right=gate.get("R"),
            gate_swing=SWING, gate_at=V(GATE_X, GATE_Y, E.GROUND.z(GATE_X, GATE_Y)), gate_out=V(-1.0, 0.0, 0.0), lip_z=-20.0, shelf=box, wall_at=V(*fr.at(1.3, 1.6, B.drop(fr, 1.3, 1.6))), out_of_wall=out)
    log("Lyle %s, Carrick %s, Joyce %s, gate %s, %d mud, %d hangers" % (lyle is not None, boss is not None, joyce is not None, sorted(k for k, a in gate.items() if a), len(g["mud"]), len(g["hanger"])))


def level():
    data = B.frame()
    fr = B.Frame(data)
    E.open_level()
    morning()
    rim()
    B.shelf(fr, data)
    B.ledges(fr)
    B.rope()
    import td_ue_ring
    td_ue_ring.ring(E, TAG, -6500.0, -5250.0, skip=(123.5, 6.5))
    n = len([a for a in eas.get_all_level_actors() if E.mine(a) and E.MARK in [str(t) for t in a.tags]])
    log("%d actors; saved %s" % (n, les.save_current_level()))


def stand():
    """What stands on the ground or hangs in the wall, placed in the saved level: in a level that has only just been made the rubble's instances cannot be hit yet."""
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    eas.destroy_actors([a for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()) != LIGHT
                        and (str(a.get_folder_path()).startswith(("Cordon/", "DeadAir/")) or a.get_actor_label() == "Bus41_StepUp")])
    play(B.Frame(B.frame()))
    log("placed; saved %s; not there yet: %s" % (les.save_current_level(), ", ".join(sorted(MISSING)) or "nothing"))


def again():
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    log("the light once more: %s; saved %s" % (morning(), les.save_current_level()))


if not os.environ.get("TD_CORDON_NO_RUN"):
    try:
        what = os.environ.get("TD_CORDON", "level").split(",")
        if "level" in what:
            level()
        if "level" in what or "stand" in what:
            stand()
        if "light" in what:
            again()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
