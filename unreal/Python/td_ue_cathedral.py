"""THE DROP - mission 3.4 "The Cathedral": L_M3_Cathedral, the window at the end of Lena's map and the room behind it.

  q.ue("unreal/Python/td_ue_cathedral.py", tag="[TD cathedral]", who="lead", level=True, env={"TD_CATHEDRAL": "level"}, timeout=1200)

TD_CATHEDRAL: level (the default) saves the river's level under the new name, takes everything out but what every dark level needs, and places the mission; stand: only the mission's own things.
Places are metres in the mission's frame: the middle of the window's sill, the room towards +x, z up; its floor lies at -140 (unreal/Setup/SPEC_M34_TheCathedral.md). Boxes stand for what has
not been built yet.
"""
import math
import os
import random
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_RIVER_NO_RUN"] = "1"
import td_ue_river as W  # noqa: E402

F, L, S, C, E, V, R = W.F, W.L, W.S, W.C, W.E, W.V, W.R
eal, eas, les = W.eal, W.eas, W.les
TAG = "[TD cathedral]"
LEVEL = "/Game/TheDrop/Maps/L_M3_Cathedral"
F.FROM = "/Game/TheDrop/Maps/L_M2_River"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M34"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
F.PLAY = S.PLAY = L.PLAY = PLAY = "Cathedral/Play"
F.THINGS = S.THINGS = L.THINGS = THINGS = "Cathedral/Things"
S.LIGHTS = L.LIGHTS = "Cathedral/Lights"
P27, P34, P24 = "/Game/TheDrop/Props/River27/SM_River27_", "/Game/TheDrop/Props/Cathedral34/SM_Cathedral34_", "/Game/TheDrop/Props/Under24/SM_Under24_"
CUBE, CYLINDER, MISSING, at, put, spot, log = F.CUBE, "/Engine/BasicShapes/Cylinder", F.MISSING, F.at, F.put, F.spot, F.log
ROCK, DARK, WHITE, RING, IRON, ROPE_A, ROPE_B, YELLOW, TIN = (92, 84, 72), (62, 56, 48), (206, 204, 196), (176, 170, 152), (72, 50, 38), (188, 184, 172), (150, 58, 40), (176, 140, 40), (150, 152, 150)
FLOOR, RING_AT = -140.0, -121.0
LONG, HALF = 295.0, 105.0
rng = random.Random(34)

LENA = "/Game/TheDrop/Characters/Lena/Kit/"
if eal.does_asset_exist(LENA + "SKM_Lena_Kit"):                      # she has clothes of her own; without them somebody of her size stands in
    E.OUTFIT["Lena"] = dict(kit=LENA + "SKM_Lena_Kit", idle=LENA + "AS_TD_Lena_Idle")


def piece(of, name, label, p, **kw):
    F.P26 = of
    return put(name, label, p, **kw)


def other(path, label, p, yaw=0.0, scale=1.0, mats=None):
    """Something that another place in the game has already; loose, and nobody bumps into it."""
    if not eal.does_asset_exist(path):
        MISSING.add(path.rsplit("/", 1)[-1])
        return None
    return C.piece(path, label, at(*p), R(roll=0.0, pitch=0.0, yaw=yaw), THINGS, collide=False, loose=True, scale=scale, **({} if mats is None else dict(mats=mats)))


def tied_to(root, *more):
    """What hangs on the first of them comes and goes with it."""
    keep = unreal.AttachmentRule.KEEP_WORLD
    for a in more:
        if root is not None and a is not None:
            a.attach_to_actor(root, "", keep, keep, keep, False)
    return root


def on_rock(a, p, out=0.008, turns=True):
    """Moves a thing at p (metres) that looks into the room, along x, to where the rock behind it really is. The first rough pillar was a box 32 cm thicker than the modelled one:
    its bolts hung 33 cm in front of the rock, in the air."""
    if a is None:
        return a
    c, n = V(*at(*p)), V(1.0, 0.0, 0.0)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(w, c + n * 100.0, c - n * 160.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [a], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit is not None else None
    if not t or not t[0]:
        log("no rock behind %s" % a.get_actor_label())
        return a
    m = V(t[7].x, t[7].y, t[7].z)
    a.set_actor_location(V(t[5].x, t[5].y, t[5].z) + m * (100.0 * out), False, False)
    if turns:
        a.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(m), False)
    log("%s: the rock is %.0f cm behind where it was put, and looks %.2f %.2f %.2f" % (a.get_actor_label(), c.x - t[5].x, m.x, m.y, m.z))
    return a


LAST = (-0.35, 1.1, -14.0)                                            # the last bolt, in the pillar: on_rock() takes it to the stone
ON_PILLAR = -0.67                                                    # and that is where the stone is


def rock():
    """The passage and the wall round the window, what runs away under it, the pillar with the last bolt; and, far off, a room."""
    piece(P34, "Window", "Window", (0.0, 0.0, 0.0), stand_in=(((8.0, 3.2, 0.5), (-4.0, 0.0, -0.25), DARK), ((8.0, 0.8, 3.0), (-4.0, -1.9, 1.3), ROCK), ((8.0, 0.8, 3.0), (-4.0, 1.9, 1.3), ROCK), ((8.0, 4.6, 0.8), (-4.0, 0.0, 2.6), ROCK), ((0.5, 4.6, 3.0), (-8.0, 0.0, 1.3), ROCK),
                                                                      ((1.6, 60.0, 40.0), (-0.8, 0.0, 22.2), ROCK), ((1.6, 28.4, 6.0), (-0.8, -15.7, -0.8), ROCK), ((1.6, 28.4, 6.0), (-0.8, 15.7, -0.8), ROCK), ((1.6, 3.2, 3.3), (-0.8, 0.0, -2.15), ROCK)))
    piece(P34, "Pillar", "Pillar", (0.0, 0.0, 0.0), stand_in=(((2.6, 1.6, 5.0), (-1.65, 1.1, -14.4), ROCK), ((3.0, 60.0, 14.0), (-4.2, 0.0, -10.6), ROCK)))
    piece(P34, "Wall", "Wall", (0.0, 0.0, 0.0), stand_in=[((8.0, 200.0, 26.0), (-8.0 - 4.4 * i, 0.0, -28.0 - 24.0 * i), DARK) for i in range(5)])
    piece(P34, "Floor", "Floor", (0.0, 0.0, 0.0), stand_in=(((360.0, 240.0, 1.0), (135.0, 0.0, FLOOR - 0.5), WHITE),))
    walls = (((4.0, 230.0, 236.0), (LONG + 2.0, 0.0, FLOOR + 118.0), ROCK), ((340.0, 4.0, 236.0), (135.0, HALF + 2.0, FLOOR + 118.0), ROCK), ((340.0, 4.0, 236.0), (135.0, -HALF - 2.0, FLOOR + 118.0), ROCK), ((4.0, 230.0, 236.0), (-38.0, 0.0, FLOOR + 118.0), ROCK))
    ring = (((0.2, 230.0, 1.3), (LONG - 0.1, 0.0, RING_AT), RING), ((340.0, 0.2, 1.3), (135.0, HALF - 0.1, RING_AT), RING), ((340.0, 0.2, 1.3), (135.0, -HALF + 0.1, RING_AT), RING), ((0.2, 230.0, 1.3), (-35.9, 0.0, RING_AT), RING))
    piece(P34, "Room", "Room", (0.0, 0.0, 0.0), stand_in=walls + ring)
    if eal.does_asset_exist(P34 + "Blocks"):                         # then the columns stand in the Room, and what fell lies there too
        piece(P34, "Blocks", "Blocks", (0.0, 0.0, 0.0))
        return
    for i, (x, y, wide) in enumerate(((118.0, 34.0, 13.0), (78.0, -52.0, 10.0), (168.0, -22.0, 17.0), (205.0, 58.0, 12.0), (52.0, 74.0, 9.0), (240.0, -66.0, 15.0))):
        C.piece(CYLINDER, "Column_%d" % i, at(x, y, FLOOR + 118.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(wide, wide, 236.0), mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % ROCK, ROCK, 0.85)})
    for i in range(46):
        x, y, s = rng.uniform(-14.0, 150.0), rng.uniform(-70.0, 70.0), rng.uniform(0.5, 1.0) ** 3 * 5.0
        if abs(x - 6.0) < 14.0 and abs(y - 3.0) < 12.0:
            continue
        C.piece(CUBE, "Block_%d" % i, at(x, y, FLOOR + 0.2 * s), R(roll=rng.uniform(-14.0, 14.0), pitch=rng.uniform(-14.0, 14.0), yaw=rng.uniform(0.0, 360.0)), THINGS, scale=(s * rng.uniform(0.8, 1.6), s, 0.7 * s), mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % WHITE, WHITE, 0.85)})


def beam(label, p, candela, inner, outer, reach, kelvin=6000.0, shadows=True, spot_light=True):
    a = E.put(unreal.SpotLight if spot_light else unreal.PointLight, label, at(*p), (0.0, 0.0, 0.0), S.LIGHTS)
    c = a.get_component_by_class(unreal.SpotLightComponent if spot_light else unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    kw = dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=candela, use_temperature=True, temperature=kelvin, attenuation_radius=100.0 * reach, source_radius=3.0, cast_shadows=shadows, volumetric_scattering_intensity=1.0)
    if spot_light:
        kw.update(inner_cone_angle=inner, outer_cone_angle=outer)
    for k, v in kw.items():
        c.set_editor_property(k, v)
    return a


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Cathedral", "River", "Flood"):
            eas.destroy_actor(a)
    rock()
    wax = {0: S.paint("M_Low_Plain_%02x%02x%02x" % WHITE, WHITE, 0.45)}
    candle = C.piece(CYLINDER, "Candle", at(-3.1, -1.15, 0.016), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.042, 0.042, 0.032), mats=wax, collide=False, loose=True)
    C.piece(CYLINDER, "Candle_Pool", at(-3.09, -1.14, 0.003), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.105, 0.085, 0.006), mats=wax, collide=False, loose=True)
    piece(P34, "Mat", "Mat", (-3.9, -0.95, 0.0), yaw=8.0, stand_in=(((1.7, 0.55, 0.012), (0.0, 0.0, 0.006), (70, 96, 70)),), collide=False)
    tag = piece(P27, "Tag", "Tag_74", (-1.6, 1.47, 1.45), yaw=-90.0, collide=False, loose=True, stand_in=(((0.004, 0.024, 0.024), (0.0, 0.0, 0.0), TIN),))
    tag.static_mesh_component.set_default_custom_primitive_data_float(0, 74.0)
    bolts = [piece(P27, "Bolt", "Bolt_%d" % i, p, yaw=yaw, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.05), (0.02, 0.0, 0.0), TIN),)) for i, (p, yaw) in enumerate((((-0.55, -1.49, 1.30), 90.0), ((-0.50, 1.49, 1.38), -90.0)))]
    last = on_rock(piece(P27, "Bolt", "Bolt_Last", LAST, yaw=0.0, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.05), (0.02, 0.0, 0.0), TIN),)), LAST)
    coil = "/Game/TheDrop/Props/Permit/SM_Permit_Coil_"
    coils = tied_to(other(coil + "100", "Coils", (-2.45, 0.78, 0.0), 70.0), other(coil + "60", "Coils_B", (-1.95, 1.02, 0.0), 200.0))
    tied = tied_to(other(coil + "100", "TiedCoils", (-2.38, 0.86, 0.0), 40.0, 1.06), other(coil + "60", "TiedCoils_B", (-2.30, 0.90, 0.07), 160.0, 1.02))
    drone = piece(P34, "Drone", "Drone", (1.6, -0.9, 0.9), loose=True, collide=False, stand_in=[((0.20, 0.13, 0.07), (0.0, 0.0, 0.0), (30, 31, 33))] + [((0.24, 0.02, 0.012), (0.14 * math.cos(math.radians(90.0 * i + 45.0)), 0.14 * math.sin(math.radians(90.0 * i + 45.0)), 0.02), (40, 41, 43)) for i in range(4)])
    if eal.does_asset_exist(P34 + "Rotor"):
        tied_to(drone, *[C.piece(P34 + "Rotor", "Drone_Rotor_%d" % i, at(1.6 + sx * 0.098, -0.9 + sy * 0.112, 0.9 + 0.0305), R(roll=0.0, pitch=0.0, yaw=50.0 * i), THINGS, collide=False, loose=True) for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)))])
    lamp = beam("Drone_Lamp", (2.0, -0.9, 0.9), 60000.0, 7.0, 15.0, 260.0)
    lot = [beam("Lot_0", (95.0, 0.0, -40.0), 900000.0, 0.0, 0.0, 420.0, spot_light=False), beam("Lot_1", (20.0, -18.0, -84.0), 120000.0, 0.0, 0.0, 260.0, kelvin=5200.0, spot_light=False, shadows=False)]
    camp, poles, lamps, spots = (8.0, 4.0, FLOOR), [], [], []
    P28, P5 = "/Game/TheDrop/Props/Pool28/SM_Pool28_", "/Game/TheDrop/Props/Rescue/SM_Rescue_"
    cx, cy = camp[0], camp[1]
    things = [t for t in (other(P27 + "GroundSheet", "Sheet_A", (cx + 1.9, cy + 1.3, FLOOR + 0.02), 24.0), other(P27 + "GroundSheet", "Sheet_B", (cx + 1.0, cy + 3.4, FLOOR + 0.02), 205.0), other(P27 + "Stove", "Stove", (cx - 0.3, cy + 0.9, FLOOR), 130.0),
                          other(P28 + "HaulBag", "HaulBag_A", (cx - 1.1, cy + 2.3, FLOOR), 60.0), other(P28 + "HaulBag", "HaulBag_B", (cx + 3.4, cy + 0.2, FLOOR), 290.0), other(P28 + "DryBag", "DryBag", (cx + 0.6, cy + 1.9, FLOOR), 15.0),
                          other(P28 + "SampleBox", "SampleBox", (cx - 1.7, cy + 1.2, FLOOR), 340.0), other(P5 + "RopeBag_Red", "RopeBag", (cx - 3.0, cy + 1.7, FLOOR), 100.0)) if t is not None]
    for i, (x, y) in enumerate(((camp[0] - 2.4, camp[1] - 2.8), (camp[0] + 3.0, camp[1] - 2.6), (camp[0] + 0.2, camp[1] + 3.8))):
        # a tent pole, stuck into the gypsum, and a lantern on its end
        pole = C.piece(CYLINDER, "LampPole_%d" % i, at(x, y, FLOOR + 0.93), R(roll=2.5 * (i - 1), pitch=2.0 - 1.6 * i, yaw=0.0), THINGS, scale=(0.016, 0.016, 2.0), mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % TIN, TIN, 0.45)}, collide=False, loose=True)
        poles.append(tied_to(pole, other(P27 + "Lantern", "CampLantern_%d" % i, (x + 0.07, y, FLOOR + 1.93), 40.0 * i)))
        a = beam("CampLamp_%d" % i, (x + 0.07, y, FLOOR + 1.80), 130.0, 0.0, 0.0, 34.0, kelvin=3000.0, spot_light=False, shadows=i == 0)
        lamps.append(a)
        spots.append(spot("Lamp_%d" % i, "the lamp", "Switch on", (x, y, FLOOR + 1.35), 0.8, (22.0, 22.0, 60.0)))
    things += poles
    priya = S.person("Priya", "Priya", at(-2.7, -0.55, 0.0), 10.0, "Dr Priya Shah")
    who = "Lena" if eal.does_asset_exist(LENA + "SKM_Lena_Kit") else "Joyce"
    lena = S.person("Lena", who, at(-1.9, -0.75, 0.0), -10.0, "Dr Lena Ward")
    for p in (priya, lena):
        if p is not None:
            S.helmet(p)
            if p is lena:
                E.props(p, hidden_under_helmet=["Hair"])
            p.set_folder_path("Cathedral/People")
    m = E.put(unreal.TDMissionCathedral, "Mission_34", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    star = C.piece("/Engine/BasicShapes/Sphere", "WindowStar", at(0.4, 0.2, 1.4), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.05, 0.05, 0.05), mats={0: E.glow_material("M_Edge_HeadLamp", (236, 242, 255), 400.0)}, collide=False, loose=True)
    if star is not None:
        star.static_mesh_component.set_cast_shadow(False)
    E.props(m, window_star=star, priya=priya, lena=lena, candle=candle, tag_plate=tag, drone=drone, drone_lamp=lamp, lot=lot, lot_candela=[900000.0, 120000.0],
            send_spots=[spot("Up", "Up", "Tell Moss:", (0.75, -0.2, 2.85), 0.2, (34.0, 60.0, 26.0)), spot("Across", "Across", "Tell Moss:", (1.10, 0.0, 1.62), 0.2, (20.0, 60.0, 30.0)), spot("Down", "Down", "Tell Moss:", (0.85, 0.0, 0.10), 0.2, (30.0, 60.0, 22.0))],
            tie_spot=spot("Tie", "the two ropes", "Tie together", (-2.3, 0.95, 0.25), 6.0, (36.0, 48.0, 24.0)),
            knock_spots=[spot("Knock_0", "her bolt", "Knock on", (-0.55, -1.36, 1.30), 0.3, (16.0, 12.0, 16.0)), spot("Knock_1", "her other bolt", "Knock on", (-0.50, 1.36, 1.38), 0.3, (16.0, 12.0, 16.0))],
            anchor_spot=spot("Anchor", "the rope", "Clip in", (-0.50, 1.33, 1.38), 2.4, (16.0, 12.0, 16.0)), pillar_spot=spot("Pillar", "the last bolt", "Drill and set", (ON_PILLAR + 0.13, 1.1, -14.0), 4.5, (14.0, 24.0, 24.0)),
            lamp_spots=spots, old_bolts=bolts, pillar_bolt=last, coils=coils, tied_coils=tied, camp_things=things, camp_lamps=lamps, floor_z=FLOOR, camp_at=V(*camp), column=V(118.0, 34.0, -20.0), middle=V(95.0, 0.0, -40.0))
    S.start("Start_34", at(-4.2, 0.35, 1.0), 0.0, PLAY)
    log("mission placed: Priya %s, Lena %s (%s); stand-ins for: %s" % (priya is not None, lena is not None, who, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_CATHEDRAL", "level").split(","):
            F.level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_CATHEDRAL_NO_RUN") != "1":
    main()
