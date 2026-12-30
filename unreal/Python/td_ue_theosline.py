"""THE DROP - mission 3.6 "Theo's Line": L_M3_TheosLine, the window of 3.4 with the passage behind it and Camp 4 a hundred and forty metres below.

  q.ue("unreal/Python/td_ue_theosline.py", tag="[TD theo36]", who="lead", level=True, env={"TD_THEO36": "level"}, timeout=1200)

The models of this mission come from td_ue_line36.py.

TD_THEO36: level (the default) makes the level out of the river's, as 3.4 does; stand: only the mission's own things. Places are metres in the frame of 3.4 (x out into the room, y along the wall, z
up, the sill is 0): unreal/Setup/SPEC_M36_TheosLine.md. What does not exist yet is a plain stand-in of the right size.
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

F, L, S, C, E, V, R = D.F, D.L, D.S, D.C, D.E, D.V, D.R
eal, eas, les = D.eal, D.eas, D.les
TAG = "[TD theo36]"
LEVEL = "/Game/TheDrop/Maps/L_M3_TheosLine"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = D.TAG = TAG
E.MARK = "TD_M36"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = D.LEVEL = LEVEL
PLAY, THINGS, at, log, MISSING, piece = D.PLAY, D.THINGS, D.at, D.log, D.MISSING, D.piece
P27, P28, P36 = D.P27, "/Game/TheDrop/Props/Pool28/SM_Pool28_", "/Game/TheDrop/Props/Line36/SM_Line36_"
FLOOR = D.FLOOR
CAVE, FIRE, OWN = "/Game/TheDrop/Characters/Theo/Kit/", "/Game/TheDrop/Characters/Firefighters/Kit/", "/Game/TheDrop/Characters/Ruiz/Kit/"
STEEL, RED, GREY = (120, 122, 126), (138, 36, 26), (150, 152, 150)


def there(path):
    return E.asset(path) if eal.does_asset_exist(path) else None


def small(name, label, p, stand_in, yaw=0.0, **kw):
    """A thing of this mission, or a plain one of its size; none of them can be walked into."""
    return piece(P36, name, label, p, yaw=yaw, collide=False, loose=True, stand_in=stand_in, **kw)


def people():
    if eal.does_asset_exist(CAVE + "SKM_TheoCave_Kit"):
        E.OUTFIT["Theo"] = dict(kit=CAVE + "SKM_TheoCave_Kit", idle=CAVE + "AS_TD_Theo_SitWall")
        if eal.does_asset_exist(CAVE + "SM_TheoCave_Helmet"):
            E.OUTFIT["Theo"]["helmet"] = CAVE + "SM_TheoCave_Helmet"
            E.OUTFIT["Theo"]["hide"] = ["Hair"]
    if eal.does_asset_exist(OWN + "SKM_Ruiz_Kit"):
        E.OUTFIT["Ruiz"] = dict(kit=OWN + "SKM_Ruiz_Kit", idle=OWN + "AS_TD_Ruiz_Idle")
    theo = S.person("Theo", "Theo", at(-2.6, -1.18, 0.0), 90.0, "Theo Mercer")
    ruiz = S.person("Ruiz", "Ruiz", at(-5.6, 0.85, 0.0), -12.0, "Ruiz")
    if ruiz is not None:
        S.helmet(ruiz)
    for p in (theo, ruiz):
        if p is not None:
            p.set_folder_path("Cathedral/People")
    return theo, ruiz


def surface(a, b):
    """Where the first thing between two places of the mission's frame is, in that frame."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    p, q = V(*at(*a)), V(*at(*b))
    hit = unreal.SystemLibrary.line_trace_single(w, p, q, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit is not None else None
    if not t or not t[0]:
        return None
    far = (V(t[4].x, t[4].y, t[4].z) - p).length() / max((q - p).length(), 0.01)
    return tuple(a[i] + (b[i] - a[i]) * far for i in range(3))


EDGE = (0.04, 1.20, 0.05)          # where the rope runs over the sill


def haul_line():
    """The pulleys hang at head height, as near to the wall as the rope allows: from there to the sill it has to run free of the rock. Gives the pulleys, their bolt, and the way along the rope."""
    bx, bz = -6.30, 1.55
    most = 1.60
    for i in range(24):
        x = -0.85 - 0.23 * i
        if x < bx:
            break
        k = (EDGE[0] - x) / (EDGE[0] - bx)
        z = EDGE[2] + (bz - EDGE[2]) * k
        rock = surface((x, 0.1, z), (x, 3.0, z))
        if rock is not None:
            most = min(most, EDGE[1] + (rock[1] - 0.07 - EDGE[1]) / k)
    rock = surface((bx, 0.1, bz), (bx, 3.0, bz))
    bolt = (bx, rock[1] if rock is not None else 1.49, bz + 0.03)
    block = (bx, max(0.75, min(most, bolt[1] - 0.06)), bz)
    log("the hauling rope: pulleys at y %.2f, their bolt at %.2f" % (block[1], bolt[1]))
    d = [block[i] - EDGE[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d))
    return block, bolt, lambda m, up=0.0: (EDGE[0] + d[0] / n * m, EDGE[1] + d[1] / n * m, EDGE[2] + d[2] / n * m + up)


def camp():
    """Three lamps on poles and what lies between them: from up here a handful of sparks."""
    cx, cy = 8.0, 4.0
    o = D.other
    for name, label, p, yaw in ((P27 + "GroundSheet", "Sheet_A", (cx + 1.9, cy + 1.3, FLOOR + 0.02), 24.0), (P27 + "GroundSheet", "Sheet_B", (cx + 1.0, cy + 3.4, FLOOR + 0.02), 205.0), (P28 + "HaulBag", "HaulBag_A", (cx - 1.1, cy + 2.3, FLOOR), 60.0),
                                (P28 + "HaulBag", "HaulBag_B", (cx + 3.4, cy + 0.2, FLOOR), 290.0)):
        o(name, label, p, yaw)
    for i, (x, y) in enumerate(((cx - 2.4, cy - 2.8), (cx + 3.0, cy - 2.6), (cx + 0.2, cy + 3.8))):
        o(P27 + "Lantern", "CampLantern_%d" % i, (x + 0.07, y, FLOOR + 1.93), 40.0 * i)
        D.beam("CampLamp_%d" % i, (x + 0.07, y, FLOOR + 1.80), 130.0, 0.0, 0.0, 34.0, kelvin=3000.0, spot_light=False, shadows=i == 0)


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Cathedral", "River", "Flood"):
            eas.destroy_actor(a)
    D.rock()
    camp()
    tin = (((0.05, 0.03, 0.05), (0.02, 0.0, 0.0), STEEL),)
    piece(P27, "Bolt", "Bolt_Rope", (-0.50, 1.49, 1.38), yaw=-90.0, collide=False, loose=True, stand_in=tin)
    hand = piece(P27, "Bolt", "Bolt_Hand", (-0.95, 1.49, 1.55), yaw=-90.0, collide=False, loose=True, stand_in=tin)
    hand.tags = list(hand.tags) + ["TD_Anchor"]
    D.on_rock(piece(P27, "Bolt", "Bolt_Last", D.LAST, yaw=0.0, collide=False, loose=True, stand_in=tin), D.LAST)
    pulleys, bolt, along = haul_line()
    turn = math.degrees(math.atan2(EDGE[1] - pulleys[1], EDGE[0] - pulleys[0]))
    piece(P27, "Bolt", "Bolt_Haul", bolt, yaw=-90.0, collide=False, loose=True, stand_in=tin)
    pair = []
    for name, label, x, turn in (("Crutch", "Crutch_A", -4.05, 86.0), ("CrutchTaped", "Crutch_B", -3.90, 97.0)):
        # it leans where the wall is: how far that is at the height of its cuff, and how high the floor lies at its foot
        wall = surface((x, -0.55, 1.02), (x, -3.2, 1.02))
        y = (wall[1] if wall is not None else -1.55) + 0.27
        floor = surface((x, y, 0.5), (x, y, -0.6))
        c = small(name, label, (x, y, floor[2] if floor is not None else 0.0), (((0.03, 0.03, 1.1), (0.0, 0.0, 0.55), GREY),), yaw=turn)
        c.set_actor_rotation(R(roll=0.0, pitch=13.5, yaw=c.get_actor_rotation().yaw), False)
        log("%s: wall %s, floor %s" % (label, wall and "%.2f" % wall[1], floor and "%.2f" % floor[2]))
        pair.append(c)
    crutches = D.tied_to(*pair)
    bag = small("EdgeBag", "EdgeBag", (-0.04, 1.174, 0.0), (((0.62, 0.36, 0.05), (0.0, 0.0, 0.02), RED),))
    grab = "/Game/TheDrop/Props/Rescue/SM_Haul_Clamp"
    clamp = D.other(grab, "Clamp", along(0.61), turn) or small("Runner", "Clamp", along(0.61), (((0.09, 0.03, 0.12), (0.0, 0.0, 0.0), STEEL),))
    second = D.other(grab, "SecondClamp", along(1.02), turn) or small("Runner", "SecondClamp", along(1.02), (((0.09, 0.03, 0.12), (0.0, 0.0, 0.0), STEEL),))
    block = small("FiveToOne", "Block", pulleys, (((0.16, 0.06, 0.12), (0.0, 0.0, 0.0), STEEL),), yaw=turn)
    runner = small("Runner", "Runner", along(1.23), (((0.14, 0.06, 0.12), (0.0, 0.0, 0.0), STEEL),), yaw=turn)
    knot = D.other("/Game/TheDrop/Gear/SM_Gear_JoiningKnot", "Knot", along(0.86), turn)
    if knot is not None:
        knot.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    # they all lie along the rope, which falls from the pulleys at head height to the sill: 13 degrees
    for thing in (clamp, second, block, runner, knot):
        if thing is not None:
            thing.set_actor_rotation(R(roll=0.0, pitch=-13.3, yaw=thing.get_actor_rotation().yaw), False)
    # the clamps have two slings each with a bolt at its end: they lie behind the clamp, away from the load, and go down to the floor half a metre further in
    for thing, m in ((clamp, 0.61), (second, 1.02)):
        c = along(m)
        floor = surface((c[0] - 0.52, c[1], c[2] + 0.4), (c[0] - 0.52, c[1], c[2] - 0.8))
        falls = math.degrees(math.atan2(max(0.0, c[2] - (floor[2] if floor is not None else 0.05) - 0.02), 0.52))
        thing.set_actor_rotation(R(roll=-falls, pitch=0.0, yaw=thing.get_actor_rotation().yaw - 90.0), False)
        log("%s: %.2f above the floor behind it, %.0f degrees" % (thing.get_actor_label(), c[2] - (floor[2] if floor is not None else 0.05), falls))
    for thing in (clamp, second):
        c, h = thing.get_actor_bounds(False)
        log("%s: from %.0f %.0f %.0f to %.0f %.0f %.0f" % ((thing.get_actor_label(),) + tuple(v for t in (c - h, c + h) for v in (t.x - D.F.ZERO.x, t.y - D.F.ZERO.y, t.z - D.F.ZERO.z))))
    lamp = D.beam("Theo_Lamp", (-14.0, 0.0, 1.55), 900.0, 16.0, 40.0, 60.0, kelvin=4300.0)
    lot = [D.beam("Lot_0", (95.0, 0.0, -40.0), 900000.0, 0.0, 0.0, 420.0, spot_light=False), D.beam("Lot_1", (20.0, -18.0, -84.0), 120000.0, 0.0, 0.0, 260.0, kelvin=5200.0, spot_light=False, shadows=False)]
    theo, ruiz = people()
    # the places on him as carrick has measured them: before him, to his right, up; he looks along +y
    def on_him(before, right, up):
        return (-2.6 - 0.01 * right, -1.18 + 0.01 * before, 0.01 * up)
    checks = (("Legs", "his leg loops", on_him(10, -15, 20), 6.0), ("Waist", "his waist belt", on_him(3, 17, 27), 7.0), ("Chest", "his chest strap", on_him(16, 0, 44), 6.0), ("Helmet", "his helmet strap", on_him(-4, 0, 74), 9.0), ("Ring", "the ring at his waist", on_him(15, 0, 28), 5.0))
    m = E.put(unreal.TDMissionTheo, "Mission_36", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, block_at=V(*pulleys), haul_bolt=V(*bolt), theo=theo, ruiz=ruiz, crutches=crutches, his_lamp=lamp, lot=lot, lot_candela=[900000.0, 120000.0], hand_line=hand, bag=bag, clamp=clamp, second_clamp=second, block=block, runner=runner, knot=knot,
            sit_anim=there(CAVE + "AS_TD_Theo_SitWall"), hang_anim=there(CAVE + "AS_TD_Theo_Hang"), lie_anim=there(CAVE + "AS_TD_Theo_Lie"),
            see_spots=[D.spot("See_" + n, what, "Check", p, 0.9, (r, r, r)) for n, what, p, r in checks],
            feel_spot=D.spot("Feel", "the rope", "A hand on", (-0.27, 1.34, 0.72), 1.0, (16.0, 14.0, 22.0)), bolt_spot=D.spot("Bolt", "the rebelay", "The rope out of", (D.ON_PILLAR + 0.15, 1.1, -14.0), 1.8, (18.0, 26.0, 26.0)),
            bag_spot=D.spot("Bag", "the rope, on the sill", "The bag under", (-0.05, 1.20, 0.12), 1.6, (26.0, 24.0, 14.0)), clamp_spot=D.spot("Clamp", "the rope", "The clamp on", along(0.61, 0.03), 1.4, (18.0, 14.0, 18.0)),
            pulley_spot=D.spot("Pulleys", "the pulleys", "Hang up", along(1.18, 0.04), 2.6, (16.0, 14.0, 18.0)), pull_spot=D.spot("Pull", "the rope", "Pull", (-4.35, 0.80, 0.95), 1.0, (20.0, 20.0, 24.0)),
            pass_spots=[D.spot("Pass_0", "the second clamp, under the knot", "Put on", along(0.61, 0.03), 1.4, (18.0, 14.0, 18.0)), D.spot("Pass_1", "him down on to it", "Let", along(1.23, 0.02), 1.2, (18.0, 14.0, 18.0)),
                        D.spot("Pass_2", "the pulley, off and on again behind the knot", "Take", along(1.23, 0.02), 2.6, (18.0, 14.0, 18.0)), D.spot("Pass_3", "the first clamp", "Take off", along(0.82, 0.02), 1.0, (18.0, 14.0, 18.0))],
            floor_z=FLOOR)
    S.start("Start_36", at(-1.5, 0.1, 1.0), 180.0, PLAY)
    log("mission placed: Theo %s, Ruiz %s; stand-ins for: %s" % (theo is not None, ruiz is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_THEO36", "level").split(","):
            F.level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_THEO36_NO_RUN") != "1":
    main()
