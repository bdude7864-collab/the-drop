"""THE DROP - mission 1.4 "Bus 41" in Unreal: the bus, the shelf it hangs on, and the night level over the streamed city.

  /Game/TheDrop/Environment/Bus41/   SM_Bus41_Shell, _Inside, _Glass, _Seat, _DriverSeat (blender/td_fire_bake.py -- bus41) and
                                     SM_Bus41_Shelf (blender/td_bus41_shelf.py -- export)
  /Game/TheDrop/Maps/L_M1_Bus41      the rim as in mission 1.2 (td_ue_edge.py's own functions), the rope rigged already, the shelf 57 m
                                     down with what lies on it, the bus with its seats, its lights, the mission's actors

    q.ue("unreal/Python/td_ue_bus41.py", tag="[TD bus41]", who="...", level=False, env={"TD_BUS41": "assets"}, timeout=1800)
    q.ue("unreal/Python/td_ue_bus41.py", tag="[TD bus41]", who="...", env={"TD_BUS41": "level"})

TD_BUS41 is a list with commas: assets (textures, materials, bus, shelf), kit (what the haul and the looking at people take, from
blender/td_fire_bake.py -- haul, into /Game/TheDrop/Props/Rescue), level, or stones, ledges, bus, play (one of them in the saved level). Places come from export/bus41/TD_Bus41_Shelf.json ("frame"):
t metres along the wall, n metres out of it. What belongs to the bus carries the tag TD_Bus41, so ATDBusShift can take it along. Running it again
replaces what it placed (tag TD_M14) and saves L_M1_Bus41 alone. What the mission does: unreal/Setup/SPEC_M14_Bus41.md.
"""
import json
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
for _k in ("TD_EDGE_NO_RUN", "TD_UE_FIRE_NO_RUN", "TD_HOLE_NO_RUN"):
    os.environ[_k] = "1"
import td_ue_edge as E  # noqa: E402
import td_ue_fire_engine as F  # noqa: E402
import td_ue_hole as H  # noqa: E402

TAG = "[TD bus41]"
E.TAG = F.TAG = H.TAG = TAG
E.MARK = "TD_M14"
E.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M1_Bus41"
ROOT = E.ROOT
SRC = os.path.join(ROOT, "export", "bus41").replace("\\", "/")
DIR = "/Game/TheDrop/Environment/Bus41"
RIM = "/Game/TheDrop/Environment/Rim/Meshes/"
RESCUE = "/Game/TheDrop/Props/Rescue"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
BUS = "TD_Bus41"

SETS = {"BusSkin": (0.7, 0.7), "BusBelly": (0.7, 0.5), "BusIn": (0.45, 0.0), "BusFit": (0.35, 0.0), "BusSeat": (0.4, 0.0)}      # grain close up, how wet the rain makes it
# lamps of an old bus: bulbs behind ribbed glass and tubes behind a diffuser, no rows of diodes. slot, colour, glow
LAMPS = {"BusTail": ((0.80, 0.010, 0.005), 7.0), "BusBrake": ((0.90, 0.014, 0.006), 26.0), "BusAmber": ((1.0, 0.30, 0.008), 20.0), "BusHead": ((1.0, 0.93, 0.78), 60.0),
         "BusStrip": ((0.93, 1.0, 0.90), 9.0), "BusSign": ((1.0, 0.045, 0.012), 7.0)}
SEATS = [(x, s * 0.755, 0.76) for x in (-1.92, -2.69, -3.46, -4.23) for s in (-1, 1)] + [(x, s * 0.755, 0.36) for x in (-0.42, 0.36) for s in (-1, 1)] + [(1.14, -0.755, 0.36), (1.92, -0.755, 0.36)]
DRIVER = (4.52, -0.72, 0.52)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def warn(m):
    unreal.log_warning("%s %s" % (TAG, m))


def frame():
    with open(SRC + "/TD_Bus41_Shelf.json") as f:
        return json.load(f)


# ------------------------------------------------------------------ assets
def assets():
    with open(os.path.join(F.SRC, "TD_Fire_bus41.json")) as f:
        man = json.load(f)
    F.textures(list(SETS))
    worn = eal.load_asset(F.MAT_DIR + "/M_Fire_Worn")
    for s, (det, wet) in SETS.items():
        mi = F.instance("M_Fire_" + s, worn)
        for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
            mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_%s_%s" % (s, t)))
        for p, v in (("TreadAmt", 0.0), ("DetailAmt", det), ("WetAmt", wet)):
            mel.set_material_instance_scalar_parameter_value(mi, p, v)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    lens = eal.load_asset(F.MAT_DIR + "/M_Fire_Lens")
    for n, (c, on) in LAMPS.items():
        for suffix, glow in (("", 0.0), ("_On", on)):
            mi = F.instance("M_Fire_Lens%s%s" % (n, suffix), lens)
            mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(c[0], c[1], c[2], 1.0))
            mel.set_material_instance_scalar_parameter_value(mi, "Glow", glow)
            mel.set_material_instance_scalar_parameter_value(mi, "Lights", 0.0)
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi)
    F.DIRS["bus41"] = DIR
    F.meshes("bus41", man)
    stop_sign()
    H.SRC, H.MESH = SRC, DIR
    H.meshes(["SM_Bus41_Shelf"])
    log("assets are in")


def slot(mesh, name, material):
    """Puts a material on every slot of that name."""
    n = 0
    for i, m in enumerate(mesh.get_editor_property("static_materials")):
        if str(m.get_editor_property("material_slot_name")) == name:
            mesh.set_material(i, material)
            n += 1
    if n:
        eal.save_loaded_asset(mesh, False)
    return n


def stop_sign():
    """The sign over the gangway is dark: a copy of the bus sign's unlit lamp under the slot's own name. Saved here, or the meshes point to nothing."""
    path = F.MAT_DIR + "/M_Fire_LensStop"
    if not eal.does_asset_exist(path):
        eal.duplicate_asset(F.MAT_DIR + "/M_Fire_LensBusSign", path)
    eal.save_asset(path, False)
    dark = eal.load_asset(path)
    n = sum(slot(eal.load_asset("%s/SM_Bus41_%s" % (DIR, k)), "M_Fire_LensStop", dark) for k in ("Inside", "Shell"))
    log("the dark sign is on %d slots" % n)


def band():
    """The band round a wrist: matt plastic that has been in a bag, in the colour the game gives it (Colour)."""
    folder, name = RESCUE + "/Materials", "M_TD_Band"
    if eal.does_asset_exist(folder + "/" + name):
        return eal.load_asset(folder + "/" + name)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    P = unreal.MaterialProperty
    c = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, 0)
    c.set_editor_property("parameter_name", "Colour")
    c.set_editor_property("default_value", unreal.LinearColor(0.42, 0.030, 0.020, 1.0))
    grain = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -900, 250)
    for k, v in (("scale", 0.9), ("levels", 4), ("output_min", 0.0), ("output_max", 1.0)):
        grain.set_editor_property(k, v)
    dull = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    dull.set_editor_property("code", "return C.rgb * lerp(0.62, 1.0, saturate(N * 1.3)) + 0.012 * saturate(N - 0.6);")
    dull.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for n in ("C", "N"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        pins.append(i)
    dull.set_editor_property("inputs", pins)
    mel.connect_material_expressions(c, "", dull, "C")
    mel.connect_material_expressions(grain, "", dull, "N")
    mel.connect_material_property(dull, "", P.MP_BASE_COLOR)
    for value, prop, y in ((0.62, P.MP_ROUGHNESS, 400), (0.35, P.MP_SPECULAR, 500)):
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, y)
        e.set_editor_property("r", value)
        mel.connect_material_property(e, "", prop)
    m.set_editor_property("used_with_nanite", True)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def stretchers():
    """The two that are hauled over the ground (blender/td_fire_stretcher_haul.py); they wear what those of mission 1.3 wear."""
    F.DIRS["hauled"] = RESCUE
    F.meshes("hauled", {"what": "hauled", "sets": [], "sockets": {}, "meshes": {
        "SM_Rescue_Stretcher_Haul": {"tris": 33000, "slots": ["M_Fire_Hero"], "hulls": 1, "size": [2.16, 0.66, 0.3]},
        "SM_Rescue_Stretcher_HaulLoaded": {"tris": 110000, "slots": ["M_Fire_Hero", "M_Fire_Load"], "hulls": 1, "size": [2.16, 0.66, 0.5]}}})


def kit():
    with open(os.path.join(F.SRC, "TD_Fire_haul.json")) as f:
        man = json.load(f)
    F.textures(["HaulKit"])
    mi = F.instance("M_Fire_HaulKit", eal.load_asset(F.MAT_DIR + "/M_Fire_Worn"))
    for p, t in (("BaseColor", "BC"), ("ORM", "ORM"), ("Normal", "N")):
        mel.set_material_instance_texture_parameter_value(mi, p, F.tex("T_Fire_HaulKit_" + t))
    for p, v in (("TreadAmt", 0.0), ("DetailAmt", 0.35), ("WetAmt", 0.4)):
        mel.set_material_instance_scalar_parameter_value(mi, p, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    F.DIRS["haul"] = RESCUE
    F.meshes("haul", man)
    stretchers()
    log("the band has its colour on %d slots" % slot(eal.load_asset(RESCUE + "/SM_Triage_Band"), "M_Fire_LensBand", band()))
    stop_sign()


# ------------------------------------------------------------------ places
class Frame:
    """The shelf's own frame (t along the wall, n out of it, metres) and the bus's (Unreal cm, nose +X, right side +Y)."""

    def __init__(self, data):
        f = data["frame"]
        self.f, self.wall, self.n, self.t = f, f["wall"], f["n"], f["t"]
        b = f["bus"]
        self.bus = unreal.Transform(location=unreal.Vector(*b["at"]), rotation=unreal.Rotator(roll=b["roll"], pitch=b["pitch"], yaw=b["yaw"]), scale=unreal.Vector(1, 1, 1))
        self.yaw = b["yaw"]

    def at(self, t, n, z):
        return (self.wall[0] + 100.0 * (t * self.t[0] + n * self.n[0]), self.wall[1] + 100.0 * (t * self.t[1] + n * self.n[1]), z)

    def z(self, t, n):
        """The shelf's ground there, from the table (half a metre between points)."""
        g = self.f["grid"]
        a, b = (t - g["t"][0]) / g["t"][2], (n - g["n"][0]) / g["n"][2]
        rows = g["z"]
        i, j = min(max(int(a), 0), len(rows[0]) - 2), min(max(int(b), 0), len(rows) - 2)
        u, v = min(max(a - i, 0.0), 1.0), min(max(b - j, 0.0), 1.0)
        return 100.0 * ((rows[j][i] * (1 - u) + rows[j][i + 1] * u) * (1 - v) + (rows[j + 1][i] * (1 - u) + rows[j + 1][i + 1] * u) * v)

    def on(self, x, y, z):
        """A point of the bus as Blender has it (metres, nearside +Y) in the level."""
        v = unreal.MathLibrary.transform_location(self.bus, unreal.Vector(100.0 * x, -100.0 * y, 100.0 * z))
        return (v.x, v.y, v.z)

    def turn(self, yaw=0.0, pitch=0.0, roll=0.0):
        """A direction in the bus's frame as (roll, pitch, yaw) in the level."""
        r = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), self.bus.rotation.rotator())
        return (r.roll, r.pitch, r.yaw)


def bus_mesh(fr, name, label, at=(0.0, 0.0, 0.0), yaw=0.0, tags=(), collide=True):
    r = fr.turn(yaw)
    a = E.mesh(name if name.startswith("/") else DIR + "/" + name, label, fr.on(*at), 0.0, "Bus41/Bus", (BUS,) + tuple(tags), collide=collide)
    if a is None:
        warn("%s is not imported" % name)
        return None
    a.set_actor_rotation(unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), False)
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    return a


def lamp(a, slot, on):
    """Gives a mesh's lens slot its burning material."""
    c = a.static_mesh_component if a is not None else None
    i = c.get_material_index("M_Fire_Lens" + slot) if c is not None else -1
    m = E.asset(F.MAT_DIR + "/M_Fire_Lens" + on)
    if i >= 0 and m is not None:
        c.set_material(i, m)
    else:
        warn("no lens %s for %s" % (slot, on))


def bus(fr):
    shell = bus_mesh(fr, "SM_Bus41_Shell", "Bus41_Shell")
    inside = bus_mesh(fr, "SM_Bus41_Inside", "Bus41_Inside", tags=("TD_StoppingSign",))
    bus_mesh(fr, "SM_Bus41_Glass", "Bus41_Glass", collide=False)
    for i, s in enumerate(SEATS):
        bus_mesh(fr, "SM_Bus41_Seat", "Bus41_Seat_%02d" % (i + 1), s)
    bus_mesh(fr, "SM_Bus41_DriverSeat", "Bus41_DriverSeat", DRIVER)
    for slot, on in (("Head", "BusHead_On"), ("Tail", "BusTail_On"), ("Red", "BusBrake_On"), ("Amber", "BusAmber")):
        lamp(shell, slot, on)
    lamp(inside, "Work", "BusStrip_On")
    lamp(inside, "Stop", "BusSign")
    L, T = "Bus41/Lights", (BUS, "TD_BusLight")
    # the tubes along the ceiling: one light a bay, straight down; the first two cast shadows, so the seats and the poles stand in the picture
    for i, (x, cd) in enumerate(((-3.55, 46.0), (-0.75, 46.0), (1.95, 40.0), (4.55, 18.0))):
        a = E.put(unreal.RectLight, "Bus41_Tubes_%d" % (i + 1), fr.on(x, 0.0, 2.63), fr.turn(0.0, -90.0), L, T)      # right under the ceiling: what is above a light's plane stays dark
        c = a.get_component_by_class(unreal.RectLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", cd), ("light_color", unreal.Color(r=226, g=240, b=222, a=255)), ("attenuation_radius", 900.0), ("source_width", 150.0),
                     ("source_height", 190.0), ("barn_door_angle", 88.0), ("cast_shadows", i < 3), ("volumetric_scattering_intensity", 0.5)):
            c.set_editor_property(k, v)
    # its dipped beams point into the hole; the brake lamps make the slab and the wall behind it red
    for s, cd in ((-1, 5200.0), (1, 3400.0)):
        E.light(unreal.SpotLight, "Bus41_Beam_%s" % ("Off" if s < 0 else "Near"), fr.on(5.92, s * 0.955, 0.77), fr.turn(0.0, -3.0), cd, (255, 226, 176), 6500.0, L, T, inner=9.0, outer=27.0, shadows=s < 0,
                size=7.0, haze=1.6)
        E.light(unreal.PointLight, "Bus41_Brake_%s" % ("Off" if s < 0 else "Near"), fr.on(-6.05, s * 1.02, 0.80), (0, 0, 0), 9.0, (255, 26, 10), 520.0, L, T, shadows=s < 0, size=5.0, haze=1.2)
    ramp(fr)
    way_in(fr)
    aboard(fr)
    hum(fr)
    return shell


def ramp(fr, low=(-0.10, 0.36), high=(-1.37, 0.765), wide=0.62):
    """The bus lies nose down, so the risers of the two steps in the gangway lean over him who comes up from the front, and nobody gets over them on
    his feet. An unseen ramp lies on their edges; it goes with the bus."""
    long_, rise = low[0] - high[0], high[1] - low[1]
    a = E.put(unreal.StaticMeshActor, "Bus41_Ramp", fr.on((low[0] + high[0]) / 2.0, 0.0, (low[1] + high[1]) / 2.0 - 0.02), fr.turn(0.0, -math.degrees(math.atan2(rise, long_))), "Bus41/Bus", (BUS,))
    c = a.static_mesh_component
    c.set_static_mesh(E.asset("/Engine/BasicShapes/Cube"))
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_collision_profile_name("InvisibleWallDynamic")
    c.set_editor_property("cast_shadow", False)
    a.set_actor_scale3d(unreal.Vector(math.hypot(long_, rise), wide, 0.04))
    a.set_actor_hidden_in_game(True)
    return a


# who is on the bus: where they sit (x, y and the floor there, as the seats) and the row they begin with
ABOARD = (("Callum", (-5.24, 0.92, 0.76), "M14_Callum_01"), ("Joyce", (-0.42, 0.533, 0.36), "M14_Joyce_01"), ("Gareth", DRIVER, "M14_Gareth_01"))


def aboard(fr):
    """The three of them, sitting (clothes and loops: td_ue_people.py), and Joyce's bag on the place beside her."""
    cls = getattr(unreal, "TDPerson", None)
    out = {}
    for who, (x, y, z), first in ABOARD:
        base, human = "/Game/TheDrop/Characters/%s/Kit/" % who, unreal.load_object(None, "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s.BP_%s_C" % (who, who, who))
        kit = E.asset(base + "SKM_%s_Kit" % who)
        if cls is None or kit is None or human is None:
            warn("%s is not there yet" % who)
            continue
        at = fr.on(x, y, z + 0.62)                                                   # ATDPerson::SitsAt
        a = E.put(cls, "Bus41_" + who, at, fr.turn(), "Bus41/People", (BUS,))
        E.props(a, sits=True, human=human, kit=kit, idle=E.asset(base + "AS_TD_%s_Idle" % who), person_name=who, talk_first=first)
        a.set_actor_location(unreal.Vector(*at), False, False)                       # spawning may have pushed it out of the seat
        out[who] = a
    bus_mesh(fr, RESCUE + "/SM_Bus41_Handbag", "Bus41_JoycesBag", (-0.33, 0.985, 0.862), collide=False, tags=("TD_JoycesBag",))
    return out


def hum(fr):
    """The tubes: heard inside and just outside."""
    s = E.asset("/Game/TheDrop/Audio/Bus/S_TD_Bus_Hum")
    if s is None:
        return
    a = E.put(unreal.AmbientSound, "Bus41_Hum", fr.on(-1.0, 0.0, 2.45), (0, 0, 0), "Bus41/Sounds", (BUS, "TD_BusHum"))
    c = a.get_component_by_class(unreal.AudioComponent)
    far = unreal.SoundAttenuationSettings()
    for k, v in (("attenuation_shape_extents", unreal.Vector(280.0, 0.0, 0.0)), ("falloff_distance", 900.0)):
        far.set_editor_property(k, v)
    for k, v in (("sound", s), ("volume_multiplier", 0.35), ("override_attenuation", True), ("attenuation_overrides", far)):
        c.set_editor_property(k, v)


# what he can get under when stones come down the wall: slabs of the road that have caught in it. Mesh, t, n, z (m), yaw (0 = out of the wall, + to the right),
# roll (their outer edge hangs), and what lies on them: mesh, along the slab, across it (cm), yaw
LEDGES = (("SM_Rim_Slab_E", 1.75, 2.95, -23.3, 61.0, -7.0, (("Chunk_A", -40, 20, 30), ("Chunk_D", 55, 35, 200), ("Chunk_F", 10, 55, 95), ("Kerb_B", 20, 10, 12))),
          ("SM_Rim_Slab_C", -2.35, 1.15, -38.8, -62.0, 9.0, (("Chunk_C", 60, -30, 70), ("Chunk_B", -50, -45, 140), ("KerbWide_C", -5, -20, 100), ("Chunk_E", 95, 5, 10), ("Chunk_F", -95, -15, 250))))


def ledges(fr):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out = math.degrees(math.atan2(fr.n[1], fr.n[0]))
    n = 0
    for i, (name, t, far, z, yaw, roll, load) in enumerate(LEDGES):
        a = E.put(unreal.StaticMeshActor, "Bus41_Ledge_%d" % (i + 1), fr.at(t, far, 100.0 * z), (roll, 0.0, out + yaw), "Bus41/Wall", ("TD_Ledge",))
        a.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(solid(RIM + name))
        here = a.get_actor_transform()
        for k, (what, x, y, turn) in enumerate(load):
            v = unreal.MathLibrary.transform_location(here, unreal.Vector(x, y, 0.0))
            hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(v.x, v.y, v.z + 90.0), unreal.Vector(v.x, v.y, v.z - 60.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
            top = hit.to_tuple()[4].z if hit is not None and hit.to_tuple()[0] else v.z
            m = solid(RIM + "SM_Rim_" + what)
            low = m.get_bounding_box().min.z
            b = E.put(unreal.StaticMeshActor, "Bus41_Ledge_%d_%s" % (i + 1, what), (v.x, v.y, top - low - 3.0), (roll, 0.0, out + yaw + turn), "Bus41/Wall", ("TD_Ledge",))
            b.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(m)
            n += 1
    log("two ledges in the wall, %d stones on them" % n)


STEP = (-5.03, 2.36, 60.0)       # t, n of its middle, how much its upper edge stands over the lower one (cm)


def step_up(fr):
    """A broken piece of the road that leans on the slab under the bus's tail: without it that slab's edge is half a metre high on the side he comes from."""
    t, n, rise = STEP
    run = math.sqrt(114.0 ** 2 - rise ** 2)
    low, high = t + run / 200.0, t - run / 200.0
    z = drop(fr, low + 0.06, n)
    m = solid(RIM + "SM_Rim_Slab_D")
    a = E.put(unreal.StaticMeshActor, "Bus41_StepUp", fr.at(t, n, z), (0.0, 0.0, 0.0), "Bus41/Shelf", ("TD_StepUp",))
    a.static_mesh_component.set_static_mesh(m)
    up = unreal.Vector(-fr.t[0] * run, -fr.t[1] * run, rise).normal()
    turn = unreal.MathLibrary.make_rot_from_yx(up, unreal.Vector(-fr.n[0], -fr.n[1], 0.0))
    a.set_actor_rotation(turn, False)
    # the mesh's origin is not in its middle: the middle of its upper face goes where it is wanted
    b = m.get_bounding_box()
    mid = unreal.MathLibrary.transform_direction(unreal.Transform(rotation=turn), unreal.Vector((b.min.x + b.max.x) / 2.0, (b.min.y + b.max.y) / 2.0, b.max.z))
    x, y, _ = fr.at(t, n, 0.0)
    a.set_actor_location(unreal.Vector(x - mid.x, y - mid.y, z + rise / 2.0 + 2.0 - mid.z), False, False)
    log("the step up: from %.2f to %.2f at n %.2f, z %.0f to %.0f; the slab's top there %.0f" % (low, high, n, z, z + rise, drop(fr, high - 0.12, n)))
    return a


def shelf(fr, data):
    a = E.mesh(DIR + "/SM_Bus41_Shelf", "Bus41_Shelf", (0.0, 0.0, 0.0), 0.0, "Bus41/Shelf")
    if a is None:
        raise RuntimeError("SM_Bus41_Shelf is not imported")
    stones(E.put(unreal.TDInstancedSet, "Bus41_Rubble", (0.0, 0.0, 0.0), folder="Bus41/Shelf"), data)


def solid(path):
    """A mesh somebody can stand on. The rim's slabs and chunks have no collision of their own (nobody walks on them up there): those get a twin in the
    bus's folder that stops people with its own triangles, so nothing changes in the city."""
    m = E.asset(path)
    if m is None:
        return None
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    own = m.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if own or sms.get_simple_collision_count(m) + sms.get_convex_collision_count(m) > 0:
        return m
    twin = DIR + "/Solid/" + path.rsplit("/", 1)[-1] + "_Solid"
    if not eal.does_asset_exist(twin):
        t = eal.duplicate_asset(path, twin)
        t.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(t, False)
    return E.asset(twin)


def stones(act, data):
    batches, n, lost = [], 0, []
    for b in data["batches"]:
        m = solid(b["mesh"]) if b["collision"] else E.asset(b["mesh"])
        if m is None:
            lost.append(b["mesh"].split("/")[-1])
            continue
        tb = unreal.TDInstanceBatch()
        for k, v in (("mesh", m), ("collision", bool(b["collision"])), ("cull_distance", float(b["cull"])), ("cast_shadow", True), ("lumen_scene", bool(b["lumen"]))):
            tb.set_editor_property(k, v)
        tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(i[0], i[1], i[2]), rotation=unreal.Rotator(roll=i[3], pitch=i[4], yaw=i[5]), scale=unreal.Vector(i[6], i[7], i[8]))
                                              for i in b["items"]])
        batches.append(tb)
        n += len(b["items"])
    act.set_editor_property("batches", batches)
    act.rebuild()
    if lost:
        warn("not there: " + ", ".join(lost))
    log("the shelf with %d things in %d batches" % (n, len(batches)))


def way_in(fr):
    """The pane in the back window and the way through it."""
    cls, gap = getattr(unreal, "TDBreakableGlass", None), getattr(unreal, "TDSqueeze", None)
    if cls is None or gap is None:
        warn("no way in: the classes are not built")
        return None
    r = fr.turn(90.0)
    pane = E.put(cls, "Bus41_BackPane", fr.on(-5.665, 0.985, 1.425), r, "Bus41/Gameplay", (BUS,))
    E.props(pane, width_cm=197.0, height_cm=80.0, thickness_cm=0.5, start_as=unreal.TDPaneStart.INTACT, real_room=True)
    r = fr.turn()
    a = E.put(gap, "Bus41_WayIn", fr.on(-5.665, 0.0, 1.82), r, "Bus41/Gameplay", (BUS,))
    into = unreal.MathLibrary.inverse_transform_location
    here = unreal.Transform(location=unreal.Vector(*fr.on(-5.665, 0.0, 1.82)), rotation=unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), scale=unreal.Vector(1, 1, 1))
    feet = into(here, unreal.Vector(*fr.at(-6.10, 2.28, 100.0 * -56.22)))                    # on the slab that holds the tail
    E.props(a, gap_name="back window", pane=pane, outside_feet=feet, inside_feet=unreal.Vector(178.0, 0.0, -106.0), box_half=unreal.Vector(22.0, 96.0, 42.0), seconds=2.6,
            eyes=[unreal.Vector(-58.0, 0.0, 20.0), unreal.Vector(-6.0, 0.0, -2.0), unreal.Vector(48.0, 0.0, 4.0)])
    return a


# ------------------------------------------------------------------ the rim, with the rope rigged
MASTER = (6172.0, -613.0)
PLAYER = ((6275.0, -470.0), -82.0)
FOLK = {"Captain": ((6398.0, -560.0), 158.0), "Crew_Cordon": ((6050.0, -712.0), -48.0)}


def rim():
    mats = {"sodium": E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0), "face": E.glow_material("M_Edge_Flood", E.FLOOD, 90.0), "amber": E.glow_material("M_Edge_Amber", E.AMBER, 20.0),
            "red": E.glow_material("M_Edge_StandInRed", (120, 12, 10), 0.0), "steel": E.glow_material("M_Edge_Steel", (150, 152, 150), 0.0)}
    E.night(mats["sodium"])
    E.floods(mats["face"], mats["steel"])
    E.vehicles(mats)
    E.PEOPLE = [(l, w, FOLK[l][0] + (0.0,) if l in FOLK else at, FOLK[l][1] if l in FOLK else yaw, name, "M14_Ruiz_01" if l == "Captain" else first) for l, w, at, yaw, name, first in E.PEOPLE]
    E.WAYS = {k: v for k, v in E.WAYS.items() if k not in FOLK}
    folk = E.people()
    E.SITE.dress(vars(E))
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label() == "AnchorKit":                        # it is in use
            eas.destroy_actor(a)
    return folk


def rope():
    used = E.spots()
    for k in ("kit", "roller"):
        if used.get(k) is not None:
            eas.destroy_actor(used[k])
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    lamp_, eye = by.get("Anchor_Lamp"), by.get("Anchor_Eye_FR")
    for l, a in by.items():
        if l.startswith("Anchor_") and a not in (lamp_, eye):
            eas.destroy_actor(a)
    m = E.put(unreal.TDMasterPoint, "MasterPoint", (MASTER[0], MASTER[1], E.GROUND.z(*MASTER)), folder="Edge/Gameplay")
    E.props(m, rigged_a=lamp_, rigged_b=eye, rigged_roller=unreal.Vector(*E.ROLLER), rigged_height_cm=20.0)
    return m


def drop(fr, t, n, start=-5480.0, end=-5850.0):
    """How high the shelf is there, with the slabs and stones that lie on it (cm). The bus is not asked."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    x, y, _ = fr.at(t, n, 0.0)
    not_these = [a for a in eas.get_all_level_actors() if E.mine(a) and (BUS in [str(k) for k in a.tags] or str(a.get_folder_path()) == "Bus41/Play")]
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, start), unreal.Vector(x, y, end), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, not_these, unreal.DrawDebugTrace.NONE, True)
    if hit is None or not hit.to_tuple()[0]:
        return fr.z(t, n)
    return hit.to_tuple()[4].z


AISLE = -6.0             # t of the bus's middle line
WALL_N = 0.54            # the wall there, just over the shelf (tools/td_wall_probe.py)


def play(fr):
    """What the mission works with: the stones, the bus's own actor, the haul, who has to be looked over, the things to use, and the mission itself."""
    V = unreal.Vector
    need = [n for n in ("TDRockfallZone", "TDBusShift", "TDHaulRig", "TDCasualty", "TDMissionBus") if getattr(unreal, n, None) is None]
    if need:
        warn("not built yet: " + ", ".join(need))
        return
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    place = "Bus41/Play"
    out, along = V(fr.n[0], fr.n[1], 0.0), V(fr.t[0], fr.t[1], 0.0)

    def rocks(label, name, t, z, **kw):
        a = E.put(unreal.TDRockfallZone, label, fr.at(t, 0.0, z), folder=place)
        E.props(a, zone_id=name, across=along, out_of_wall=out, **kw)
        return a

    wall = rocks("Bus41_RocksWall", "wall", 0.0, -2800.0, top_z=-1150.0, bottom_z=-4700.0, source_z=-250.0, unrest=0.38, lanes=5, lane_width=95.0, depth=520.0)
    shelf_ = rocks("Bus41_RocksShelf", "shelf", -4.6, -5500.0, top_z=-5250.0, bottom_z=-5760.0, source_z=-3300.0, unrest=0.10, lanes=7, lane_width=100.0, depth=330.0)

    r = fr.turn()
    s = E.put(unreal.TDBusShift, "Bus41_Shift", fr.on(0.0, 0.0, 0.0), r, place)
    nose = fr.on(1.0, 0.0, 0.0)
    here = fr.on(0.0, 0.0, 0.0)
    E.props(s, pivot=V(*fr.f["tail"]), lip=V(*fr.f["lip"]), slide_dir=V(*[nose[i] - here[i] for i in range(3)]).normal(), max_slide_cm=85.0, fall_depth=3300.0)

    # the stretcher's way: along the aisle, up the two steps, over the back bench and the sill, down on the slab, to the wall
    sill = [(-1.02, 0.40), (-1.38, 0.79), (-4.55, 0.79), (-5.02, 1.10), (-5.50, 1.45), (-5.70, 1.46)]
    inside = lambda x0: [(x0, 0.39)] + [q for q in sill if q[0] < x0]
    after, last = [], None
    n = 3.55
    top = fr.on(-5.70, 0.0, 1.46)[2]
    while n > 0.95:
        z = drop(fr, AISLE, n) + 2.0
        z = max(z, (top if last is None else last) - 22.0)              # it does not fall straight down behind the sill
        after.append(V(*fr.at(AISLE, n, z)))
        last = z
        n -= 0.2
    way = lambda x0: [V(*fr.on(x, 0.0, z)) for x, z in inside(x0)] + after
    long_ = lambda ps: sum((ps[i + 1] - ps[i]).length() for i in range(len(ps) - 1))
    gareth, joyce = way(3.00), way(1.00)
    # it comes to rest with its head end 45 cm from the wall
    stop = max(0.0, 100.0 * (2.18 - 0.95))
    rest = fr.at(AISLE, 2.18, drop(fr, AISLE, 2.18))
    hands = fr.at(AISLE + 0.72, 1.45, drop(fr, AISLE + 0.72, 1.45))
    anchor = fr.at(AISLE, WALL_N + 0.52, -5550.0)
    rig = E.put(unreal.TDHaulRig, "Bus41_Haul", hands, folder=place)
    E.props(rig, anchor=V(*anchor), out_of_wall=out, hands_at=V(*hands), line=gareth, line_in_bus=len(inside(3.00)), bus=s, stop_short_cm=stop, load_kg=98.0, slope_degrees=26.0, friction=0.35,
            travel_cm=300.0, snags_m=[3.6, long_(gareth[:len(inside(3.00))]) / 100.0 - 0.75], rig_id="Haul")
    bag = E.put(unreal.StaticMeshActor, "Bus41_GearBag", fr.at(AISLE + 1.35, 0.98, drop(fr, AISLE + 1.35, 0.98)), (0.0, 0.0, 40.0), place, ("Haul_Gear",))
    bag.static_mesh_component.set_static_mesh(E.asset(RESCUE + "/SM_Rescue_RopeBag_Yellow"))
    bag.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    def spot(label, name, at, verb, what, hold, half, tags=()):
        a = E.put(unreal.TDMissionSpot, "Bus41_" + label, at, folder=place, tags=tags)
        E.props(a, spot_id=name, verb=verb, spot_name=what, hold_seconds=hold, box_half=V(*half), enabled=False)
        return a

    up = lambda p, dz: (p[0], p[1], p[2] + dz)
    spot("Spot_Pulley", "Haul_Pulley", up(fr.at(AISLE + 1.35, 0.98, drop(fr, AISLE + 1.35, 0.98)), 22.0), "Take", "the pulleys", 1.5, (30, 30, 28))
    spot("Spot_Clamp", "Haul_Clamp", anchor, "Bolt on", "the anchor and its clamp", 2.5, (34, 34, 34))
    spot("Spot_Line", "Haul_Line", up(fr.at(AISLE, 1.25, rest[2]), 28.0), "Tie in", "the stretcher", 1.5, (34, 34, 26))
    carry = spot("Spot_Carry", "Carry", up(rest, 40.0), "Take in", "the stretcher", 0.8, (62, 62, 34))
    winch = spot("Spot_Winch", "Winch", up(rest, 50.0), "Hook on", "the crew's rope", 1.5, (62, 62, 40))
    seat = spot("Spot_Lever", "Lever", fr.on(4.66, -0.40, 0.80), "Pull", "the lever under the seat", 3.0, (36, 36, 34), (BUS,))      # it reaches through the cab's door, or the door is all one can look at
    s1 = spot("Spot_StrapGareth", "StrapGareth", fr.on(2.20, 0.0, 0.74), "Strap in", "Gareth", 4.0, (48, 36, 34), (BUS,))
    s2 = spot("Spot_StrapJoyce", "StrapJoyce", fr.on(0.12, 0.10, 0.78), "Strap in", "Joyce", 3.0, (48, 40, 38), (BUS,))
    foot = fr.at(0.03, 1.6, drop(fr, 0.03, 1.6))
    ride = spot("Spot_Ride", "Ride", up(foot, 128.0), "Clip in", "and call it", 1.0, (26, 26, 80))

    def hurt(who, right, **kw):
        a = E.put(unreal.TDCasualty, "Bus41_Look" + who, fr.on(0.0, 0.0, 3.2), folder=place)
        E.props(a, casualty_id=who, person=by.get("Bus41_" + who), **kw)
        return a

    c = hurt("Callum", 3, walks=True, bleeds=False, talks=True, look_walk="He could. He does not dare to", look_talk="", band_left=False)
    j = hurt("Joyce", 2, walks=False, bleeds=False, talks=True, look_walk="Not on that hip", look_talk="More about him than about herself")
    g = hurt("Gareth", 1, walks=False, bleeds=True, talks=True, look_walk="The dash has his leg", look_bleed="It has filled his boot", look_talk="Quieter than before", bleed_minutes=9.0, band_left=False, box_half=V(36.0, 62.0, 42.0))      # out through the cab's door too

    corners = [fr.at(t, n_, 0.0) for t in (-10.0, 3.0) for n_ in (-0.6, 12.4)]
    box = unreal.Box(V(min(q[0] for q in corners), min(q[1] for q in corners), -6320.0), V(max(q[0] for q in corners), max(q[1] for q in corners), -5520.0))
    m = E.put(unreal.TDMissionBus, "Bus41_Mission", fr.at(0.0, 6.0, -5400.0), folder=place)
    E.props(m, captain=by.get("Captain"), step_foot=V(*fr.at(STEP[0] + 0.75, STEP[1], drop(fr, STEP[0] + 0.75, STEP[1]))), callum_state=c, joyce_state=j, gareth_state=g, rig=rig, wall_zone=wall, shelf_zone=shelf_, bus=s, back_window=by.get("Bus41_WayIn"), driver_seat=by.get("Bus41_DriverSeat"),
            free_seat=seat, carry=carry, strap_gareth=s1, strap_joyce=s2, winch=winch, ride_up=ride, shelf=box, lip_z=-20.0, line_gareth=gareth, line_joyce=joyce, gareth_in_bus=len(inside(3.00)),
            joyce_in_bus=len(inside(1.00)), snags_gareth=[3.6, long_(gareth[:len(inside(3.00))]) / 100.0 - 0.75], kg_gareth=98.0, kg_joyce=71.0)
    log("the mission: the way %.1f m and %.1f m, of which it stops %.1f m short; hands at %s, anchor at %s, rest at %s, rope's foot %s; after the sill %s; missing: %s" % (
        long_(gareth) / 100.0, long_(joyce) / 100.0, stop / 100.0, [round(q) for q in hands], [round(q) for q in anchor], [round(q) for q in rest], [round(q) for q in foot],
        [round(q.z) for q in after], [k for k in ("Captain", "Bus41_Callum", "Bus41_Joyce", "Bus41_Gareth", "Bus41_WayIn", "Bus41_DriverSeat") if k not in by]))


def mission(fr, folk):
    x, y = PLAYER[0]
    E.put(unreal.PlayerStart, "PlayerStart_Bus41", (x, y, E.GROUND.z(x, y) + 98.0), (0.0, 0.0, PLAYER[1]), "Edge/Gameplay")
    got = {}
    for cls, label, at in (("TDNightLevel", "TD_Night", (4600.0, 0.0, 300.0)), ("TDEmergencyLights", "TD_Beacons", (4700.0, 0.0, 300.0)), ("TDRopeTestHarness", "TD_Rope", (4800.0, 0.0, 300.0))):
        got[cls] = E.put(getattr(unreal, cls), label, at, folder="Edge/Gameplay")
    got["TDRopeTestHarness"].set_editor_property("show_readout", False)
    had = [str(n) for n in got["TDNightLevel"].get_editor_property("hide_meshes")]
    E.props(got["TDNightLevel"], hide_meshes=[unreal.Name(n) for n in had + [k for k in E.NOT_YET if k not in had]])
    return got


def level():
    data = frame()
    fr = Frame(data)
    E.open_level()
    folk = rim()
    shelf(fr, data)
    ledges(fr)
    step_up(fr)
    bus(fr)
    rope()
    mission(fr, folk)
    play(fr)
    import td_ue_ring
    td_ue_ring.ring(E, TAG, -6500.0, -5250.0, skip=(123.5, 6.5))
    n = len([a for a in eas.get_all_level_actors() if E.mine(a) and E.MARK in [str(t) for t in a.tags]])
    log("%d actors; saved %s" % (n, les.save_current_level()))


def part(what):
    """Changes one thing in the saved level and leaves the rest as it is: "stones" on the shelf, the "ledges" in the wall, or the "bus" with its lights and the people in it."""
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    data = frame()
    own = [a for a in eas.get_all_level_actors() if E.mine(a)]
    if what == "stones":
        stones(next(a for a in own if a.get_actor_label() == "Bus41_Rubble"), data)
    elif what == "ledges":
        eas.destroy_actors([a for a in own if a.get_actor_label().startswith("Bus41_Ledge_")])
        ledges(Frame(data))
    elif what == "steps":
        eas.destroy_actors([a for a in own if a.get_actor_label() == "Bus41_StepUp"])
        step_up(Frame(data))
    elif what == "play":
        eas.destroy_actors([a for a in own if str(a.get_folder_path()) == "Bus41/Play"])
        play(Frame(data))
    else:
        eas.destroy_actors([a for a in own if E.MARK in [str(t) for t in a.tags] and (BUS in [str(t) for t in a.tags] or str(a.get_folder_path()) == "Bus41/Play")])
        bus(Frame(data))
        play(Frame(data))
    log("%s only; saved %s" % (what, les.save_current_level()))


if not os.environ.get("TD_BUS41_NO_RUN"):
    try:
        what = os.environ.get("TD_BUS41", "assets,level").split(",")
        if "assets" in what:
            assets()
        if "kit" in what:
            kit()
        if "level" in what:
            level()
        if "stretchers" in what:
            stretchers()
        for w in ("stones", "ledges", "steps", "bus") + (() if "bus" in what else ("play",)):
            if w in what:
                part(w)
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
