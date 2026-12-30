"""THE DROP - mission 1.2 "The Edge": the night level at the rim, over the streamed city.

  /Game/TheDrop/Maps/L_M1_TheEdge   this level: night lights, the fire engine and the rescue team's kit, people, the
                                    mission's actors. L_HalloranCourt (the city, the hole, the hanging block) is streamed in
                                    as an always-loaded sublevel, so whatever is improved there shows up here.

The city's own daylight is put out in the game by ATDNightLevel (World/); in the editor both are lit at once, so judge the
light in the game. Re-running replaces everything this script placed (tag TD_Edge) and nothing else, and saves only
L_M1_TheEdge. What the mission does is in unreal/Setup/SPEC_M12_TheEdge.md. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_edge.py -unattended

Unreal cm, X east, +Y south. The site is the old service road between the flats at (4430, 0) and the hanging block (x 6994
on), kept level by blender/td_rim_ground.py: standing ground x 5880..6380, y -640..-60, z -13 to -20, and a clean lip from
(6096, -882) over (6226, -810) to (6409, -759). Straight into the hole there is (0.31, -0.95).

The street has sagged towards the hole (road at -8, pavement at -10 by the engine), so everything stands on the heights that
td_ue_edge_ground.py measured, and the engine leans with the road (its pose is in export/fire/TD_Fire_lay.json, where
blender/td_fire_site_lay.py also led the hoses to its pump). What lies and stands round it all is in td_ue_edge_site.py.
"""
import json
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_edge_site as SITE  # noqa: E402

TAG = "[TD edge]"
MARK = "TD_Edge"
LEVEL = "/Game/TheDrop/Maps/L_M1_TheEdge"
CITY = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MATS = "/Game/TheDrop/Environment/Edge/Materials"
CM = "/Game/TheDrop/City/Meshes/"
L2 = "/Game/TheDrop/Environment/L2/"
FIRE = "/Game/TheDrop/Props/FireEngineGB/SM_FireEngineGB"      # the British one; Props/FireEngine holds the American, never for the missions
RESCUE = "/Game/TheDrop/Props/Rescue/"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

SODIUM = (255, 150, 62)
FLOOD = (236, 242, 255)
BLUE, AMBER = (52, 104, 255), (255, 140, 20)      # British emergency vehicles: blue only
POWER_CUT_X = 2600.0          # the street lamps east of this went out with the block; west of it they still burn

# ------------------------------------------------------------------ the layout
GROUND = SITE.Ground()
ENGINE = dict(at=(6040.0, 480.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0)         # on the road, its front at x 6450, facing the hole's side
ENGINE.update(SITE.engine_pose())
CREW_VAN = dict(at=(4210.0, 500.0, 0.0), yaw=0.0)
PLAYER = ((4560.0, 560.0, 110.0), 0.0)
CARS = [  # police cars across the road before the zebra crossing, a light bar on each roof
    ("SM_City_CarSedan", (2944.0, 498.0, 0.0), 62.0, "PoliceA"),
    ("SM_City_CarWagon", (2772.0, 944.0, 0.0), -118.0, "PoliceB"),
]
FLOODS = [  # tripod floods: place, what they light, candela, half cone
    ((5706.0, -404.0), (7300.0, -500.0, 700.0), 5200.0, 34.0),      # both outside the Y the two anchor ropes make
    ((6720.0, -190.0), (6260.0, -960.0, -120.0), 5200.0, 42.0),     # this one lights the rim where the rope goes over
    ((9150.0, 420.0), (8100.0, -300.0, 900.0), 5200.0, 34.0),
]
TOWER = dict(at=(5516.0, -566.0, 0.0), yaw=-14.0, height=640.0, aims=[(6230.0, -560.0, -20.0), (6900.0, -1500.0, -700.0)], candela=6500.0)
PEOPLE = [  # label, character, place, yaw, name, first talk row
    ("Captain", "Ruiz", (5930.0, 150.0, 15.0), 172.0, "Watch Manager Ruiz", "M12_Ruiz_01"),
    ("Moss", "Moss", (4390.0, 330.0, 0.0), -30.0, "Moss", ""),
    ("Crew_Pump", "Hale", (5556.0, 520.0, 0.0), 0.0, "Firefighter Hale", ""),          # at the pump
    ("Crew_Cordon", "Osei", (6916.0, 412.0, 0.0), 196.0, "Firefighter Osei", ""),      # at the cordon
]
OUTFIT = {"Moss": dict(kit="/Game/TheDrop/Characters/Moss/Kit/SKM_Moss_Kit", helmet="/Game/TheDrop/Characters/Moss/Kit/SM_Moss_Head",      # beanie, curls, headset
                       idle="/Game/TheDrop/Characters/Moss/Kit/AS_TD_Moss_Idle", hide=["Hair"]),
          "Priya": dict(kit="/Game/TheDrop/Characters/Priya/Kit/SKM_Priya_Kit", helmet="/Game/TheDrop/Characters/Priya/Kit/SM_Priya_Glasses",      # her glasses
                        idle="/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_Idle")}
IDLE_RATE = {"Crew_Cordon": 0.91}       # two who stand the same way must not sway together
# Where the crew goes: place, seconds there (0: walks past it) and the way they face there, round and round. td_ue_walkmap.py draws what stands in the way.
WAYS = {
    # between the litter bin and the engine's corner: on the other side of the bin the rope from the lamp column would lie across his way
    "Crew_Pump": [((5556.0, 520.0), 16.0, 0.0), ((5580.0, 335.0), 0.0, None), ((5630.0, 285.0), 0.0, None),
                  ((5760.0, 245.0), 11.0, 90.0),       # at the engine's side
                  ((6165.0, 248.0), 7.0, -90.0),       # past Ruiz's table, a look across to the edge
                  ((5700.0, 250.0), 0.0, None), ((5630.0, 285.0), 0.0, None), ((5580.0, 335.0), 0.0, None)],
    "Crew_Cordon": [((6916.0, 412.0), 13.0, 196.0), ((6900.0, 320.0), 0.0, None), ((6800.0, 160.0), 0.0, None), ((6690.0, 75.0), 0.0, None),
                    ((6500.0, 75.0), 9.0, -90.0),      # a look over the rail
                    ((6690.0, 75.0), 0.0, None), ((6800.0, 160.0), 0.0, None), ((6900.0, 320.0), 0.0, None)],
}
PACE = {"Crew_Pump": 112.0, "Crew_Cordon": 104.0}       # cm/s
LIP = ((6112.0, -873.0, -21.0), (6396.0, -763.0, -19.0))
NOT_YET = ("SM_City_Heras", "SM_Rim_Sign_Danger", "SM_Rim_Sign_Footpath")      # the council's fence goes up the next day, and these notices hang on it
KIT = (6060.0, 120.0, 90.0)             # the anchor kit on the command table
ROLLER = (6240.0, -794.0, -14.0)        # where the edge roller goes: the middle of the lip
EYES = {"FL": (418.0, -43.0, 52.0), "FR": (418.0, 43.0, 52.0)}     # the engine's front towing eyes in its own frame, if the mesh has no sockets
ANCHORS = [  # label, place (its height is over the ground there), name, group, good, what Eli says once he has looked, tapped and pulled, column radius
    ("Lamp", (5400.0, 240.0, 55.0), "Lamp column", "lamp", True, "Steel, set deep, dead straight. It rings solid.", 8.5),
    ("Bin", (5580.0, 212.0, 55.0), "Litter bin", "bin", False, "Four screws in a paving slab.", 0.0),
    ("Car", (6036.0, 995.0, 45.0), "Parked car", "car", False, "A plastic bumper, and a wet road under it.", 0.0),
]


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def asset(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def mine(a):
    return a.get_outermost().get_name() == LEVEL


# ------------------------------------------------------------------ the level itself
def open_level():
    """Opens L_M1_TheEdge (or makes it), takes out what an earlier run placed, and makes sure the city streams in."""
    if eal.does_asset_exist(LEVEL):
        if not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
    elif not les.new_level(LEVEL):
        raise RuntimeError("could not create " + LEVEL)
    old = [a for a in eas.get_all_level_actors() if mine(a) and MARK in [str(t) for t in a.tags]]
    if old:
        eas.destroy_actors(old)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    names = [l.get_outermost().get_name() for l in unreal.EditorLevelUtils.get_levels(world)]
    if CITY not in names:
        s = unreal.EditorLevelUtils.add_level_to_world(world, CITY, unreal.LevelStreamingAlwaysLoaded)
        log("streams %s: %s" % (CITY, s is not None))
    if not les.set_current_level_by_name(LEVEL.rsplit("/", 1)[-1]):
        log("could not make %s the current level by name" % LEVEL)
    cur = unreal.EditorLevelUtils.get_levels(world)[0].get_outermost().get_name()
    log("opened, %d old actors out; persistent level %s; levels %s" % (len(old), cur, names))
    return world


def tag(a, label, folder, tags=()):
    if a is None:
        raise RuntimeError("could not place " + label)
    if not mine(a):
        eas.destroy_actor(a)
        raise RuntimeError("%s went into %s, not into this level" % (label, a.get_outermost().get_name()))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.set_editor_property("tags", [unreal.Name(t) for t in (MARK,) + tuple(tags)])
    return a


def put(cls, label, loc, rot=(0.0, 0.0, 0.0), folder="Edge", tags=()):
    """rot: roll, pitch, yaw"""
    return tag(eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])), label, folder, tags)


def mesh(path, label, loc, yaw=0.0, folder="Edge/Props", tags=(), scale=1.0, mats=None, collide=True):
    m = asset(path)
    if m is None:
        return None
    a = tag(eas.spawn_actor_from_object(m, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)), label, folder, tags)
    if scale != 1.0:
        a.set_actor_scale3d(unreal.Vector(*(scale if isinstance(scale, tuple) else (scale,) * 3)))
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    for i, mm in (mats or {}).items():
        c.set_material(i, mm)
    if not collide:
        c.set_collision_profile_name("NoCollision")      # not set_collision_enabled: the mesh's own collision comes back on load
    return a


def ground(x, y, guess=-12.0):
    """Height of the broken ground round the hole (the rim's meshes are plain actors, so the editor can hit them)."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    try:
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 160.0), unreal.Vector(x, y, -260.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                     True, [], unreal.DrawDebugTrace.NONE, True)
        if hit is not None:
            return hit.to_tuple()[4].z          # the impact point
    except Exception as e:  # noqa
        unreal.log_warning("%s ground(%d, %d): %s" % (TAG, x, y, str(e)[:120]))
    return guess


def on_engine(x, y, z):
    """A point of the engine's own frame (Unreal cm, nose +X, nearside -Y) as a place in the level: the engine leans with the road."""
    r = unreal.Rotator(roll=ENGINE["roll"], pitch=ENGINE["pitch"], yaw=ENGINE["yaw"])
    v = unreal.MathLibrary.transform_location(unreal.Transform(location=unreal.Vector(*ENGINE["at"]), rotation=r), unreal.Vector(x, y, z))
    return (v.x, v.y, v.z)


def lens_on(actor, *names):
    """Lights the lenses of a mesh: the slots M_Fire_Lens<name> get their burning instance."""
    c = actor.get_component_by_class(unreal.StaticMeshComponent) if actor is not None else None
    for n in names:
        i = c.get_material_index("M_Fire_Lens" + n) if c is not None else -1
        m = asset("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_Lens%s_On" % n)
        if i >= 0 and m is not None:
            c.set_material(i, m)


def aim(frm, to):
    d = [t - f for f, t in zip(frm, to)]
    return (0.0, math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0])))


def light(cls, label, loc, rot, candela, colour, reach, folder="Edge/Lights", tags=(), inner=None, outer=None, shadows=True, size=6.0, haze=1.0):
    a = put(cls, label, loc, rot, folder, tags)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_editor_property("intensity", candela)
    c.set_editor_property("light_color", unreal.Color(r=colour[0], g=colour[1], b=colour[2], a=255))
    c.set_editor_property("attenuation_radius", reach)
    c.set_editor_property("source_radius", size)
    c.set_editor_property("cast_shadows", shadows)
    c.set_editor_property("volumetric_scattering_intensity", haze)
    if outer is not None:
        c.set_editor_property("outer_cone_angle", outer)
        c.set_editor_property("inner_cone_angle", outer * 0.55 if inner is None else inner)
    return a


def glow_material(name, colour, glow):
    """A lamp's face: its colour times the parameter Glow. Instances too."""
    path = MATS + "/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0)
    c.set_editor_property("constant", unreal.LinearColor(*[(v / 255.0) ** 2.2 for v in colour] + [1.0]))
    g = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 200)
    g.set_editor_property("parameter_name", "Glow")
    g.set_editor_property("default_value", glow)
    x = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 100)
    mel.connect_material_expressions(c, "", x, "A")
    mel.connect_material_expressions(g, "", x, "B")
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(x, "", MP.MP_EMISSIVE_COLOR)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


# ------------------------------------------------------------------ light
# The glow of the lamps still burning in the rest of the city, thrown back by the low cloud: cd/m2 just over the roofs. Strong enough that brick
# and road out of every lamp's reach stay at 3 to 5 percent on the screen while the eye is used to the floodlights, weak enough that the
# pools of light stay pools.
CLOUD_GLOW = 0.8
GLOW_LOW, GLOW_HIGH = (1.00, 0.71, 0.46), (0.60, 0.52, 0.46)              # dirty orange low down, warm grey overhead


def cloud_glow():
    """The cloud's picture for the sky light: 64 x 32 pixels round the horizon, written here and imported once."""
    path = "/Game/TheDrop/Environment/Edge/Materials/T_Edge_CloudGlow"
    if asset(path) is not None:
        return asset(path)
    src = os.path.join(ROOT, "export", "fire", "T_Edge_CloudGlow.hdr")
    rows = bytearray()
    for j in range(32):
        up = math.sin(math.pi * (0.5 - (j + 0.5) / 32.0))                                  # the sine of the height over the horizon
        k = 1.0 - math.exp(-3.0 * max(up, 0.0))
        c = [a + (b - a) * k if up > 0.0 else 0.0 for a, b in zip(GLOW_LOW, GLOW_HIGH)]
        m, e = math.frexp(max(c)) if max(c) > 0.0 else (0.0, 0)
        rows += bytes([int(v * m * 256.0 / max(c)) for v in c] + [e + 128] if max(c) > 0.0 else [0, 0, 0, 0]) * 64
    with open(src, "wb") as fh:
        fh.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 32 +X 64\n" + bytes(rows))
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", path.rsplit("/", 1)[0]), ("destination_name", path.rsplit("/", 1)[1]), ("replace_existing", True), ("automated", True), ("save", True)):
        task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = asset(path)
    if not isinstance(t, unreal.TextureCube):
        unreal.log_warning("%s the cloud's glow came in as %s" % (TAG, type(t).__name__))
        return None
    return t


def night(glow):
    sky = put(unreal.SkyLight, "NightSky", (6000.0, 0.0, 3000.0), folder="Edge/Lights")
    s = sky.get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    cube = cloud_glow()
    if cube is None:
        s.set_editor_property("real_time_capture", True)
        s.set_editor_property("intensity", 1.0)
    else:                                                      # not the dome's own picture: that is made for an eye used to the dark
        s.set_editor_property("real_time_capture", False)
        s.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        s.set_editor_property("cubemap", cube)
        s.set_editor_property("intensity", CLOUD_GLOW)
        s.set_editor_property("lower_hemisphere_is_black", True)
    fog = put(unreal.ExponentialHeightFog, "RainHaze", (6000.0, 0.0, -300.0), folder="Edge/Lights")
    f = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    for k, v in (("fog_density", 0.012), ("fog_height_falloff", 0.05), ("enable_volumetric_fog", True), ("volumetric_fog_scattering_distribution", 0.55),
                 ("volumetric_fog_extinction_scale", 1.6), ("volumetric_fog_distance", 7000.0),
                 ("fog_inscattering_luminance", unreal.LinearColor(*[0.32 * CLOUD_GLOW * c for c in GLOW_LOW], 1.0))):       # the far haze, lit by the same cloud
        try:
            f.set_editor_property(k, v)
        except Exception as e:  # noqa: a renamed setting must not stop the level
            unreal.log_warning("%s fog %s: %s" % (TAG, k, e))
    pp = put(unreal.PostProcessVolume, "NightEye", (6000.0, 0.0, 200.0), folder="Edge/Lights")
    pp.set_editor_property("unbound", True)
    st = pp.get_editor_property("settings")
    for k, v in (("auto_exposure_bias", -0.6), ("auto_exposure_low_percent", 60.0), ("auto_exposure_high_percent", 96.0)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)

    # street lamps that still burn: the nearest ones light the road, all of them show as points down the street
    with open(os.path.join(ROOT, "export", "city", "TD_City_Layout.json")) as fh:
        layout = json.load(fh)
    lamps = [it for b in layout["batches"].values() if b["mesh"] == "SM_City_Lamp" for it in b["items"]]
    burning = [l for l in lamps if l[0] < POWER_CUT_X or math.hypot(l[0] - 7930.0, l[1] + 3126.0) > 24000.0]
    heads = []
    for (x, y, z, yaw, sc) in burning:
        r = math.radians(yaw)
        heads.append((x - 155.0 * math.sin(r), y + 155.0 * math.cos(r), z + 751.0, yaw))
    act = put(unreal.TDInstancedSet, "StreetLamps_Lit", (0.0, 0.0, 0.0), folder="Edge/Lights")
    tb = unreal.TDInstanceBatch()
    m = asset("/Engine/BasicShapes/Cube")
    tb.set_editor_property("mesh", m)
    for k, v in (("collision", False), ("cast_shadow", False), ("lumen_scene", False)):
        tb.set_editor_property(k, v)
    tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw),
                                                           scale=unreal.Vector(0.16, 0.42, 0.02)) for (x, y, z, yw) in heads])
    act.set_editor_property("batches", [tb])
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_material(0, glow)
    near = sorted(heads, key=lambda h: math.hypot(h[0] - 4500.0, h[1] - 700.0))[:9]
    for i, (x, y, z, yw) in enumerate(near):
        light(unreal.SpotLight, "Sodium_%d" % (i + 1), (x, y, z - 6.0), (0.0, -90.0, 0.0), 1300.0, SODIUM, 3200.0, outer=72.0, inner=40.0, shadows=i < 3, size=14.0, haze=1.5)
    log("%d of %d street lamps burn, %d light the road" % (len(heads), len(lamps), len(near)))


def beacon(label, loc, colours, yaw0=0.0, candela=1500.0, reach=4200.0):
    """Turning beams, one actor per lamp: ATDEmergencyLights turns whatever is tagged TD_Emergency."""
    for i, col in enumerate(colours):
        light(unreal.SpotLight, "%s_Beam_%d" % (label, i + 1), loc, (0.0, -4.0, yaw0 + 360.0 * i / len(colours)), candela, col, reach, outer=17.0, inner=4.0,
              shadows=False, size=5.0, haze=2.0, tags=("TD_Emergency",))


def floods(face, steel):
    cube = "/Engine/BasicShapes/Cube"
    for i, ((x, y), to, cd, cone) in enumerate(FLOODS):
        n = "Flood_%d" % (i + 1)
        z = GROUND.z(x, y)
        r = aim((x, y, z + 237.0), to)
        stand = mesh(RESCUE + "SM_Rescue_Floodlight", n, (x, y, z), r[2]) or mesh(L2 + "SM_L2_WorkLight", n, (x, y, z), r[2])
        if stand is None:
            mesh(cube, n, (x, y, z + 105.0), r[2], scale=(0.05, 0.05, 2.1), mats={0: steel})
        lens_on(stand, "Scene")
        a = math.radians(r[2])                         # the light leaves from just before the two heads, 2.37 m up
        light(unreal.SpotLight, n + "_Light", (x + 16.0 * math.cos(a), y + 16.0 * math.sin(a), z + 237.0), r, cd, FLOOD, 6500.0, outer=cone, size=16.0, haze=1.3)
        log("%s stands at z %.1f" % (n, z))
    t = TOWER
    x, y, _ = t["at"]
    z, pitch, roll = GROUND.tilt(x, y, t["yaw"], 190.0, 210.0)
    tower = mesh(RESCUE + "SM_Rescue_LightTower", "LightTower", (x, y, z), t["yaw"])
    lens_on(tower, "Scene")
    if tower is None:
        mesh(cube, "LightTower_Trailer", (x, y, 60.0), t["yaw"], scale=(1.9, 1.3, 0.9), mats={0: steel})
        mesh(cube, "LightTower_Mast", (x, y, t["height"] / 2.0), t["yaw"], scale=(0.09, 0.09, t["height"] / 100.0), mats={0: steel})
        for k, dx in enumerate((-45.0, -15.0, 15.0, 45.0)):
            mesh(cube, "LightTower_Head_%d" % (k + 1), (x + dx, y, t["height"] + 12.0), 0.0, scale=(0.26, 0.10, 0.2), mats={0: face}, collide=False)
    a = math.radians(t["yaw"])
    for i, to in enumerate(t["aims"]):                 # one light for each pair of heads on the crossbar, 7.2 m up
        u, v = 104.0, 52.0 * (1 - 2 * i)
        p = (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), z + 716.0) if tower is not None else (x + 20.0 * (i - 0.5), y, t["height"] + 5.0)
        light(unreal.SpotLight, "LightTower_%d" % (i + 1), p, aim(p, to), t["candela"], FLOOD, 6500.0, outer=62.0 if i == 0 else 48.0, inner=30.0, size=26.0, haze=1.2)


# ------------------------------------------------------------------ vehicles, people, the mission
def roof_box():
    """The locker on the engine's roof (blender/td_roof_box.py) goes over the model's plain box, which was baked for nobody to see: from the pavement you do."""
    a = mesh("/Game/TheDrop/Props/FireEngineGB/SM_TD_RoofBox", "Engine_RoofBox", on_engine(35.0, -72.0, 252.5), ENGINE["yaw"], collide=False)
    if a is not None:
        a.set_actor_rotation(unreal.Rotator(roll=ENGINE["roll"], pitch=ENGINE["pitch"], yaw=ENGINE["yaw"]), False)
    return a


def vehicles(mats):
    ex, ey, ez = ENGINE["at"]
    lean = unreal.Rotator(roll=ENGINE["roll"], pitch=ENGINE["pitch"], yaw=ENGINE["yaw"])
    eng = mesh(FIRE, "FireEngine", ENGINE["at"], ENGINE["yaw"], tags=("TD_Emergency",))
    if eng is None:      # a stand-in of the right size until the model is in
        mesh("/Engine/BasicShapes/Cube", "FireEngine_StandIn", (ex, ey, 170.0), ENGINE["yaw"], scale=(8.2, 2.5, 2.9), mats={0: mats["red"]})
    else:
        eng.set_actor_rotation(lean, False)
        lens_on(eng, "Head", "Tail", "Marker", "Scene")
        # its pump and its open locker, built in the engine's own frame, and the light in them
        for n in ("PumpBay", "Locker"):
            a = mesh(RESCUE + "SM_Rescue_" + n, "Engine_" + n, ENGINE["at"], ENGINE["yaw"], folder="Edge/Props", collide=False)
            if a is not None:
                a.set_actor_rotation(lean, False)
                lens_on(a, "Work")
        roof_box()
        light(unreal.SpotLight, "Engine_Light_Pump", on_engine(-391.0, 0.0, 203.0), (0.0, -66.0, ENGINE["yaw"]), 120.0, (255, 244, 224), 420.0, outer=78.0, inner=50.0, size=14.0, haze=0.5)
        light(unreal.SpotLight, "Engine_Light_Locker", on_engine(57.0, -113.0, 207.0), (0.0, -62.0, ENGINE["yaw"] + 90.0), 110.0, (255, 244, 224), 420.0, outer=78.0, inner=50.0, size=14.0, haze=0.5)
        # the scene lamps along the roof's edge light the pavement by the command post and the road behind the engine
        for n, x, cd, sh in (("A", -40.0, 1500.0, True), ("B", -340.0, 900.0, False)):
            light(unreal.SpotLight, "Engine_Scene_" + n, on_engine(x, -136.0, 246.0), (0.0, -46.0, ENGINE["yaw"] - 90.0), cd, FLOOD, 1100.0, outer=72.0, inner=38.0, size=18.0, haze=0.8, shadows=sh)
    top = 293.0
    beacon("Engine_FrontL", on_engine(330.0, -80.0, top), (BLUE, BLUE), 0.0)
    beacon("Engine_FrontR", on_engine(330.0, 80.0, top), (BLUE, BLUE), 90.0)
    beacon("Engine_Rear", on_engine(-380.0, 0.0, top), (BLUE, BLUE), 45.0, candela=1100.0)
    for s in (-1, 1):
        light(unreal.SpotLight, "Engine_Head_%s" % ("L" if s < 0 else "R"), on_engine(EYES["FL"][0], s * 90.0, 80.0), (0.0, -5.0, ENGINE["yaw"]), 5200.0, (255, 236, 205), 5200.0,
              outer=30.0, inner=8.0, size=8.0, haze=1.6)
    vx, vy, _ = CREW_VAN["at"]
    vz = GROUND.z(vx, vy)
    van = mesh(CM + "SM_City_CarMinivan", "CrewVan", (vx, vy, vz), CREW_VAN["yaw"] + 180.0)
    if van is not None:
        bar = mesh(RESCUE + "SM_Rescue_LightBar_Amber", "CrewVan_LightBar", (vx - 40.0, vy, vz + 171.0), 0.0, collide=False, tags=("TD_Emergency",))
        if bar is None:
            mesh("/Engine/BasicShapes/Cube", "CrewVan_LightBar", (vx - 40.0, vy, vz + 181.0), 0.0, scale=(0.20, 0.95, 0.07), mats={0: mats["amber"]}, collide=False)
        beacon("CrewVan", (vx - 40.0, vy, vz + 200.0), (AMBER,), 0.0, candela=700.0, reach=2600.0)
    for (m, at, yaw, name) in CARS:
        z = GROUND.z(at[0], at[1])
        car = mesh(CM + m, name, (at[0], at[1], z), yaw)
        if car is not None:
            SITE.livery(car)
            b = car.get_component_by_class(unreal.StaticMeshComponent).static_mesh.get_bounding_box()
            a = math.radians(yaw)
            r = (at[0] - 14.0 * math.cos(a), at[1] - 14.0 * math.sin(a), z + b.max.z)
            mesh(RESCUE + "SM_Rescue_LightBar", name + "_LightBar", (r[0], r[1], r[2] - 1.5), yaw, collide=False, tags=("TD_Emergency",))
            beacon(name, (r[0], r[1], r[2] + 14.0), (BLUE, BLUE), yaw, candela=900.0, reach=3600.0)


def people():
    """A person is a MetaHuman (its built Blueprint) with the clothes, helmet and idle from td_ue_people.py; TDPerson puts them on. Who has no clothes yet
    stands there as the older, simpler model."""
    cls = getattr(unreal, "TDPerson", None)
    out = {}
    for (label, who, at, yaw, name, first) in PEOPLE:
        base, fire = "/Game/TheDrop/Characters/%s/" % who, "/Game/TheDrop/Characters/Fire/%s/" % who
        ground = GROUND.z(at[0], at[1])
        if cls is not None:
            a = put(cls, label, (at[0], at[1], ground + 90.0), (0.0, 0.0, yaw), "Edge/People")
            a.set_actor_location(unreal.Vector(at[0], at[1], ground + 90.0), False, False)      # spawning may push it out of the ground: it stands on it
            own = OUTFIT.get(who, {})
            kit, human = asset(own.get("kit", fire + "SKM_Fire_" + who)), unreal.load_object(None, "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s.BP_%s_C" % (who, who, who))
            if kit is not None and human is not None:
                idles = [own["idle"]] if own else [p for p in eal.list_assets(fire, recursive=False) if "/AS_TD_" in p]
                props(a, human=human, kit=kit, helmet=asset(own.get("helmet", fire + "SM_Fire_Helmet_" + who)), hidden_under_helmet=own.get("hide", []), idle=eal.load_asset(idles[0]) if idles else None, idle_rate=IDLE_RATE.get(label, 1.0), person_name=name, talk_first=first or "None")
            else:
                props(a, mesh=asset(base + "SK_" + who), idle=asset(base + "Anims/A_%s_Idle" % who), person_name=name, talk_first=first or "None")
        else:
            a = put(unreal.SkeletalMeshActor, label, (at[0], at[1], ground), (0.0, 0.0, yaw), "Edge/People")
            c = a.get_component_by_class(unreal.SkeletalMeshComponent)
            c.set_skinned_asset_and_update(asset(base + "SK_" + who))
            c.play_animation(asset(base + "Anims/A_%s_Idle" % who), True)
        if cls is not None and label in WAYS:
            props(a, way=[stop(*w) for w in WAYS[label]], pace=PACE[label])
        out[label] = a
    return out


def stop(at, wait, face):
    s = unreal.TDPersonStop()
    props(s, at=unreal.Vector2D(at[0], at[1]), wait=wait, face=face is not None, face_yaw=face or 0.0)
    return s


def props(o, **kw):
    """Sets what the C++ class has; a property that isn't there yet is logged, not fatal."""
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s %s.%s: %s" % (TAG, o.get_class().get_name(), k, str(e)[:120]))


def spots():
    """The things the mission has you use, and the things a sling could go round."""
    out = {}
    cls = getattr(unreal, "TDMissionSpot", None)
    if cls is not None:
        k = put(cls, "Spot_Kit", (KIT[0], KIT[1], GROUND.z(KIT[0], KIT[1]) + 84.0), folder="Edge/Gameplay")      # over the table's top
        props(k, spot_id="Kit", verb="Take", spot_name="Anchor kit", hold_seconds=1.2, box_half=unreal.Vector(45.0, 35.0, 25.0), hide_tag="TD_AnchorKit")
        r = put(cls, "Spot_Roller", ROLLER, folder="Edge/Gameplay")
        props(r, spot_id="Roller", verb="Set", spot_name="Edge roller", hold_seconds=2.0, box_half=unreal.Vector(45.0, 45.0, 30.0), reveal_tag="TD_EdgeRoller")
        out.update(kit=k, roller=r)
    cls = getattr(unreal, "TDAnchorSpot", None)
    if cls is not None:
        m = asset(FIRE)
        for n in EYES:
            k = m.find_socket("Anchor_" + n) if m is not None else None
            if k is not None:
                p = k.get_editor_property("relative_location")
                EYES[n] = (p.x, p.y, p.z)
        log("towing eyes: %s" % EYES)
        eyes = [("Eye_" + n, on_engine(x, y, z), "Tow eye", "engine", True, "Welded to the frame, and fifteen tonnes behind it.", 0.0)
                for n, (x, y, z) in EYES.items()]
        near = [(l, (x, y, GROUND.z(x, y + (30.0 if l == "Bin" else 0.0)) + z)) + tuple(r) for l, (x, y, z), *r in ANCHORS]
        for (label, at, name, group, good, verdict, radius) in eyes + near:
            a = put(cls, "Anchor_" + label, at, folder="Edge/Gameplay")
            props(a, spot_name=name, group=group, good=good, verdict=verdict, wrap_radius_cm=radius,
                  box_half=unreal.Vector(22.0, 22.0, 45.0) if radius > 0 else unreal.Vector(22.0, 22.0, 22.0))
    return out


def mission(folk):
    made = []
    put(unreal.PlayerStart, "PlayerStart_Edge", PLAYER[0], (0.0, 0.0, PLAYER[1]), "Edge/Gameplay")
    for cls, label, at in (("TDNightLevel", "TD_Night", (4600.0, 0.0, 300.0)), ("TDEmergencyLights", "TD_Beacons", (4700.0, 0.0, 300.0)),
                           ("TDRopeTestHarness", "TD_Rope", (4800.0, 0.0, 300.0)), ("TDMissionEdge", "TD_Mission_1_2", (4900.0, 0.0, 300.0))):
        c = getattr(unreal, cls, None)
        if c is None:
            continue
        made.append((cls, put(c, label, at, folder="Edge/Gameplay")))
    got = dict(made)
    used = spots()
    m = got.get("TDMissionEdge")
    if m is not None:
        props(m, captain=folk.get("Captain"), kit=used.get("kit"), roller=used.get("roller"), lip_from=unreal.Vector(*LIP[0]), lip_to=unreal.Vector(*LIP[1]))
    if "TDRopeTestHarness" in got:
        got["TDRopeTestHarness"].set_editor_property("show_readout", False)
    if "TDNightLevel" in got:
        props(got["TDNightLevel"], hide_meshes=[unreal.Name(n) for n in NOT_YET])
    log("mission actors: %s" % ", ".join(sorted(got)))
    return got


def night_only():
    """Only what the night takes out of the city, in every level that TD_NIGHT_LEVELS names (several with commas; without it this mission's)."""
    for path in os.environ.get("TD_NIGHT_LEVELS", LEVEL).split(","):
        if not les.load_level(path):
            raise RuntimeError("could not load " + path)
        found = [x for x in eas.get_all_level_actors() if x.get_class().get_name() == "TDNightLevel"]
        for x in found:                                                    # what a level hides already stays hidden
            had = [str(n) for n in x.get_editor_property("hide_meshes")]
            props(x, hide_meshes=[unreal.Name(n) for n in had + [k for k in NOT_YET if k not in had]])
            log("%s hid %s" % (x.get_actor_label(), ", ".join(had) or "nothing"))
        log("%s: %d night actors take out %s; saved %s" % (path, len(found), ", ".join(NOT_YET), les.save_current_level() if found else "nothing"))


def people_only():
    """Changes who stands there and leaves the rest of the level as it is."""
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    old = [x for x in eas.get_all_level_actors() if x.get_class().get_name() in ("TDPerson", "SkeletalMeshActor") and x.get_actor_label() in [w[0] for w in PEOPLE]]
    eas.destroy_actors(old)
    folk = people()
    for x in eas.get_all_level_actors():
        if x.get_class().get_name() == "TDMissionEdge":
            props(x, captain=folk.get("Captain"))
    log("people only: %s; saved %s" % ([(k, str(v.get_actor_location())) for k, v in folk.items()], les.save_current_level()))


def roof_only():
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    eas.destroy_actors([x for x in eas.get_all_level_actors() if x.get_actor_label() == "Engine_RoofBox"])
    a = roof_box()
    log("roof only: %s; saved %s" % (a.get_actor_location() if a else None, les.save_current_level()))


def main():
    if os.environ.get("TD_ONLY") == "roof":
        roof_only()
        return
    if os.environ.get("TD_ONLY") == "people":
        people_only()
        return
    if os.environ.get("TD_ONLY") == "night":
        night_only()
        return
    open_level()
    mats = {"sodium": glow_material("M_Edge_Sodium", SODIUM, 40.0), "face": glow_material("M_Edge_Flood", FLOOD, 90.0),
            "amber": glow_material("M_Edge_Amber", AMBER, 20.0), "red": glow_material("M_Edge_StandInRed", (120, 12, 10), 0.0),
            "steel": glow_material("M_Edge_Steel", (150, 152, 150), 0.0)}
    night(mats["sodium"])
    floods(mats["face"], mats["steel"])
    vehicles(mats)
    folk = people()
    mission(folk)
    SITE.dress(globals())
    n = len([a for a in eas.get_all_level_actors() if mine(a) and MARK in [str(t) for t in a.tags]])
    log("%d actors; saved %s" % (n, les.save_current_level()))


if not os.environ.get("TD_EDGE_NO_RUN"):       # mission 1.3's level script borrows the functions
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
