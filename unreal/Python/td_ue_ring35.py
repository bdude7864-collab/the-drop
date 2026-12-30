"""THE DROP - mission 3.5 "Bathtub Ring": L_M3_BathtubRing, the great room of 3.4 with Camp 4 standing in it, and the rib on the nearest column.

  q.ue("unreal/Python/td_ue_ring35.py", tag="[TD ring35]", who="lead", level=True, env={"TD_RING35": "level"}, timeout=1200)

TD_RING35: level (the default) makes the level out of the river's, as 3.4 does; stand: only the mission's own things. Places are metres in the mission's frame: the foot of the rib, x into the
rock, y to the right, z up (unreal/Setup/SPEC_M35_BathtubRing.md); at() is still the frame of 3.4.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_CATHEDRAL_NO_RUN"] = "1"
import td_ue_cathedral as D  # noqa: E402

F, L, S, C, E, V, R, W = D.F, D.L, D.S, D.C, D.E, D.V, D.R, D.W
eal, eas, les = D.eal, D.eas, D.les
TAG = "[TD ring35]"
LEVEL = "/Game/TheDrop/Maps/L_M3_BathtubRing"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = D.TAG = TAG
E.MARK = "TD_M35"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = D.LEVEL = LEVEL
PLAY, THINGS = D.PLAY, D.THINGS
P34, P27, P28 = D.P34, D.P27, "/Game/TheDrop/Props/Pool28/SM_Pool28_"
SPHERE = "/Engine/BasicShapes/Sphere"
at, log, MISSING = D.at, D.log, D.MISSING
FOOT, YAW = (47.21, 66.38, D.FLOOR - 0.02), 57.86
CO, SI = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
LINES = [1.26 + 2.86 * k for k in range(6)]
HOLDS = [(-0.16, -1.75, 21.35), (-0.42, 1.70, 20.33), (-0.47, 0.0, 22.19)]
CAMP = (D.CAMP_AT if hasattr(D, "CAMP_AT") else (8.0, 4.0, D.FLOOR))


def of(x, y, z=0.0):
    """A place of this mission in the metres of 3.4."""
    return (FOOT[0] + x * CO - y * SI, FOOT[1] + x * SI + y * CO, FOOT[2] + z)


def back(x, y, z):
    """And the other way round."""
    dx, dy = x - FOOT[0], y - FOOT[1]
    return (dx * CO + dy * SI, -dx * SI + dy * CO, z - FOOT[2])


def spot(label, name, verb, p, hold, half):
    a = D.spot(label, name, verb, of(*p), hold, half)
    a.set_actor_rotation(R(roll=0.0, pitch=0.0, yaw=YAW), False)
    return a


def rock():
    D.rock()
    if not eal.does_asset_exist(P34 + "Rib35"):
        MISSING.add("Rib35")
        C.piece(F.CUBE, "Rib", at(*of(2.5, 0.0, 12.0)), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, scale=(5.0, 7.0, 25.0), mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % D.ROCK, D.ROCK, 0.85)})
        return None
    C.piece(P34 + "Rib35", "Rib", at(*of(0.0, 0.0, 0.0)), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS)
    return C.piece(P34 + "Flake35", "Flake", at(*of(-0.10, -1.75, 20.86)), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)


def camp():
    """Camp 4 as they left it last night."""
    cx, cy, z = CAMP
    o = D.other
    for name, label, p, yaw in ((P27 + "GroundSheet", "Sheet_A", (cx + 1.9, cy + 1.3, z + 0.02), 24.0), (P27 + "GroundSheet", "Sheet_B", (cx + 1.0, cy + 3.4, z + 0.02), 205.0), (P27 + "Stove", "Stove", (cx - 0.3, cy + 0.9, z), 130.0),
                                (P28 + "HaulBag", "HaulBag_A", (cx - 1.1, cy + 2.3, z), 60.0), (P28 + "HaulBag", "HaulBag_B", (cx + 3.4, cy + 0.2, z), 290.0), (P28 + "DryBag", "DryBag", (cx + 0.6, cy + 1.9, z), 15.0),
                                ("/Game/TheDrop/Props/Rescue/SM_Rescue_RopeBag_Red", "RopeBag", (cx - 3.0, cy + 1.7, z), 100.0)):
        o(name, label, p, yaw)
    tin = {0: S.paint("M_Low_Plain_%02x%02x%02x" % D.TIN, D.TIN, 0.45)}
    for i, (x, y) in enumerate(((cx - 2.4, cy - 2.8), (cx + 3.0, cy - 2.6), (cx + 0.2, cy + 3.8))):
        C.piece(D.CYLINDER, "LampPole_%d" % i, at(x, y, z + 0.93), R(roll=2.5 * (i - 1), pitch=2.0 - 1.6 * i, yaw=0.0), THINGS, scale=(0.016, 0.016, 2.0), mats=tin, collide=False, loose=True)
        o(P27 + "Lantern", "CampLantern_%d" % i, (x + 0.07, y, z + 1.93), 40.0 * i)
        D.beam("CampLamp_%d" % i, (x + 0.07, y, z + 1.80), 130.0, 0.0, 0.0, 34.0, kelvin=3000.0, spot_light=False, shadows=i == 0)
    # one more, that he has carried over: at the foot of the rib
    C.piece(D.CYLINDER, "LampPole_3", at(*of(-4.6, 2.9, 0.93)), R(roll=1.5, pitch=-2.0, yaw=0.0), THINGS, scale=(0.016, 0.016, 2.0), mats=tin, collide=False, loose=True)
    o(P27 + "Lantern", "CampLantern_3", of(-4.55, 2.9, 1.93), 10.0)
    D.beam("CampLamp_3", of(-4.55, 2.9, 1.80), 130.0, 0.0, 0.0, 34.0, kelvin=3000.0, spot_light=False)


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Cathedral", "River", "Flood"):
            eas.destroy_actor(a)
    flake = rock()
    camp()
    drone = D.piece(P34, "Drone", "Drone", of(-3.6, 1.5, 2.3), yaw=YAW, loose=True, collide=False, stand_in=[((0.20, 0.13, 0.07), (0.0, 0.0, 0.0), (30, 31, 33))])
    if eal.does_asset_exist(P34 + "Rotor"):
        D.tied_to(drone, *[C.piece(P34 + "Rotor", "Drone_Rotor_%d" % i, at(*of(-3.6 + sx * 0.098, 1.5 + sy * 0.112, 2.3305)), R(roll=0.0, pitch=0.0, yaw=50.0 * i), THINGS, collide=False, loose=True) for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)))])
    lamp = D.beam("Drone_Lamp", of(-3.3, 1.5, 2.3), 26000.0, 9.0, 21.0, 90.0)
    eye = D.piece(P27, "Bolt", "Eye", of(*HOLDS[2]), yaw=YAW + 180.0, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.05), (0.02, 0.0, 0.0), D.TIN),))
    eye.set_actor_hidden_in_game(True)                               # nothing but the hole is there
    black = {0: S.paint("M_Low_Plain_%02x%02x%02x" % (8, 7, 6), (8, 7, 6), 0.95)}
    hole = C.piece(SPHERE, "CoreHole", at(*of(-0.13, -0.35, 18.95)), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, scale=(0.012, 0.030, 0.030), mats=black, collide=False, loose=True)
    W.onto(hole, of(-0.13, -0.35, 18.95), YAW + 180.0, out=0.001)
    box = D.other(P28 + "SampleBox_Open", "SampleBox", of(-4.3, -1.3, 0.02), YAW + 200.0) or D.piece(P28, "SampleBox", "SampleBox", of(-4.3, -1.3, 0.02), yaw=YAW + 200.0, collide=False, stand_in=(((0.40, 0.30, 0.16), (0.0, 0.0, 0.08), (120, 122, 118)),))
    rod = C.piece("/Game/TheDrop/Props/Crypt31/SM_Crypt31_Core", "CoreRod", at(*of(-4.3, -1.3, 0.13)), R(roll=0.0, pitch=0.0, yaw=YAW + 160.0), THINGS, collide=False, loose=True)      # whole and wet; by 3.7 they have sawn it
    cx, cy, z = CAMP
    priya = S.person("Priya", "Priya", at(cx - 1.8, cy - 1.6, z), YAW, "Dr Priya Shah")
    who = "Lena" if eal.does_asset_exist(D.LENA + "SKM_Lena_Kit") else "Joyce"
    lena = S.person("Lena", who, at(cx + 1.2, cy - 2.2, z), 95.0, "Dr Lena Ward")
    for p in (priya, lena):
        if p is not None:
            S.helmet(p)
            if p is lena:
                E.props(p, hidden_under_helmet=["Hair"])
            p.set_folder_path("Cathedral/People")
    m = E.put(unreal.TDMissionRing, "Mission_35", at(*of(0.0, 0.0, 0.0)), (0.0, 0.0, YAW), PLAY)
    E.props(m, priya=priya, lena=lena, drone=drone, drone_lamp=lamp, flake=flake, eye=eye, core_hole=hole, core_rod=rod,
            send_spots=[spot("Flake", "the flake", "Over", (-2.60, -0.48, 2.70), 0.2, (22.0, 22.0, 22.0)), spot("Ledge", "the ledge", "Over", (-2.60, 0.48, 2.70), 0.2, (22.0, 22.0, 22.0)),
                        spot("Hole", "the hole", "Through", (-2.35, 0.0, 3.05), 0.2, (22.0, 22.0, 22.0))],
            pull_spot=spot("Pull", "the cord", "Pull on", (-2.55, 0.0, 1.15), 1.0, (18.0, 18.0, 34.0)),
            line_spots=[spot("Line_%d" % i, "the white line", "The tape on", (-0.16, 0.12, h), 0.4, (16.0, 46.0, 14.0)) for i, h in enumerate(LINES)],
            photo_spot=spot("Photo", "the ring", "Photograph", (-0.26, 0.42, 19.05), 0.4, (16.0, 30.0, 34.0)), drill_spot=spot("Core", "the ring", "Drill a core out of", (-0.24, -0.35, 18.95), 7.0, (16.0, 20.0, 20.0)),
            box_spot=spot("Box", "its box", "The core into", (-4.3, -1.3, 0.22), 1.2, (26.0, 24.0, 18.0)),
            hold_at=[V(*h) for h in HOLDS], line_at=LINES, camp_at=V(*back(cx - 3.4, cy + 0.2, z)), far_wall=V(-60.0, -160.0, 30.0))
    S.start("Start_35", at(cx - 3.4, cy + 0.35, z + 1.0), YAW, PLAY)
    log("mission placed: Priya %s, Lena %s (%s); stand-ins for: %s" % (priya is not None, lena is not None, who, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_RING35", "level").split(","):
            F.level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_RING35_NO_RUN") != "1":
    main()
