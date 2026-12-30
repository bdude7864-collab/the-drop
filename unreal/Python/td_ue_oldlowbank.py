"""THE DROP - mission 2.4's level, L_M2_OldLowBank: the street under the street, the ginnel in it, the pit yard, the pit office, the lamp room and the chapel.

  q.ue("unreal/Python/td_ue_oldlowbank.py", tag="[TD lowbank]", who="lead", level=True, env={"TD_LOWBANK": "level"}, timeout=1200)

TD_LOWBANK: level (the default) saves L_M2_UnderPavement under the new name, takes out everything that is above the old street, what streams in included, and places the new
things; stand: only the mission's own things, again. All places are in the old street's frame: along the boards (yaw -54), across them (+ away from the houses), up, metres.
What a helper's mesh is not there for yet has a stand-in out of plain shapes; the log says which.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_UNDER_NO_RUN"] = "1"
import td_ue_underpavement as U  # noqa: E402

S, C, E, V, R, M = U.S, U.C, U.E, U.V, U.R, unreal.MathLibrary
eal, eas, les = U.eal, U.eas, U.les
TAG = "[TD lowbank]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_UnderPavement", "/Game/TheDrop/Maps/L_M2_OldLowBank"
S.TAG = E.TAG = S.B.TAG = C.TAG = U.TAG = TAG
E.MARK = "TD_M24"
E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = U.LEVEL = LEVEL
S.PLAY, S.THINGS, S.LIGHTS = PLAY, THINGS, LIGHTS = "LowBank/Play", "LowBank/Things", "LowBank/Lights"
NEW, OLD = "/Game/TheDrop/Props/Under24/SM_Under24_", "/Game/TheDrop/Props/Under23/SM_Under23_"
CUBE = S.CUBE
MISSING = S.MISSING
YAW = U.YAW
ZERO = V(7279.114, -1661.463, -8890.135 - U.DROP)
ALONG = V(math.cos(math.radians(YAW)), math.sin(math.radians(YAW)), 0.0)
ACROSS = V(-ALONG.y, ALONG.x, 0.0)
DOWN = -4.6                      # m, the yard
MOUTH = 26.15                    # m along the boards
WOOD, IRON, STONE, BRICK, PAPER, BRASS = (58, 46, 36), (44, 42, 40), (96, 90, 80), (104, 60, 46), (176, 164, 134), (140, 112, 52)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def low(s, q, u=0.0):
    p = ZERO + ALONG * (100.0 * s) + ACROSS * (100.0 * q)
    return (p.x, p.y, p.z + 100.0 * u)


def v3(p):
    return p if isinstance(p, unreal.Vector) else V(*p)


def put(name, label, at, yaw=0.0, stand_in=(), collide=True, loose=False, pitch=0.0, roll=0.0, old=False, scale=1.0):
    """yaw: 0 has the thing's +x down the boards and its +y away from the houses. stand_in: [((size in m), (place in m in its own frame), colour)]."""
    rot = R(roll=roll, pitch=pitch, yaw=YAW + yaw)
    path = (OLD if old else NEW) + name
    if eal.does_asset_exist(path):
        return C.piece(path, label, at, rot, THINGS, collide=collide, loose=loose, scale=scale)
    MISSING.add(path.rsplit("/", 1)[-1])
    root = None
    for i, (size, (x, y, z), colour) in enumerate(stand_in):
        p = v3(at) + M.get_forward_vector(rot) * (100.0 * x) + M.get_right_vector(rot) * (100.0 * y) + M.get_up_vector(rot) * (100.0 * z)
        a = C.piece(CUBE, "%s_%d" % (label, i), (p.x, p.y, p.z), rot, THINGS, scale=size, mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % colour, colour, 0.8)}, collide=collide, loose=loose or i > 0 or len(stand_in) > 1)
        if root is None:
            root = a
        else:
            a.attach_to_actor(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return root


def spot(label, name, verb, at, hold, half, yaw=0.0):
    at = v3(at)
    a = E.put(unreal.TDMissionSpot, "Spot_" + label, (at.x, at.y, at.z), (0.0, 0.0, YAW + yaw), PLAY)
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half))
    return a


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):                      # what is open is still the old one
        raise RuntimeError("could not load " + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    out = 0
    for lv in unreal.EditorLevelUtils.get_levels(world):
        if lv.get_outermost().get_name() != LEVEL and unreal.EditorLevelUtils.remove_level_from_world(lv):
            out += 1
    stays = ("Cave", "Bearer_", "Front_", "GasLamp", "Sign_", "Shaft")
    keep = ("TD_Night", "TD_Rope", "NightEye", "NightSky", "RainHaze")
    gone, left = 0, []
    for a in eas.get_all_level_actors():
        if not E.mine(a) or isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if n in keep or (f == "Under/Things" and n.startswith(stays) and "Mud" not in n):
            left.append(n)
            if f == "Under/Things":
                a.set_folder_path("OldStreet")
            continue
        eas.destroy_actor(a)
        gone += 1
    log("%d streamed levels and %d actors out; left: %s" % (out, gone, ", ".join(sorted(k for k in left if not k.startswith("Bearer")))))


def boards():
    """The same boards as in 2.3, one by one, and one floor under all of them."""
    whole = ["Plank_" + c for c in "ABCDEF"]

    def mixed(i):
        return (((i + 4099) & 0xFFFFFFFF) * 2654435761 & 0xFFFFFFFF) >> 7
    n = 0
    for b in range(-24, 200):
        h, g = mixed(b * 7 + 3), mixed(b)
        c = 4 + h // 100 % 2 if h % 100 < 12 else h // 100 % 4
        a = put(whole[c], "Board_%03d" % (b + 24), low((b + 0.5) * 0.18, 0.0, 0.0004 * (g // 64 % 17 - 8)), yaw=(0.0 if g % 2 == 0 else 180.0) + 0.05 * (g // 2 % 25 - 12), collide=False, old=True,
                stand_in=(((0.172, 2.4, 0.04), (0.0, 0.0, -0.02), WOOD),))
        if a is not None:
            a.set_folder_path("OldStreet/Boards")
            n += 1
    floor = C.piece(CUBE, "Boards_Floor", low(0.09 * 176, 0.0, -0.10), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(40.3, 2.4, 0.2), collide=True)
    floor.set_actor_hidden_in_game(True)
    floor.set_is_temporarily_hidden_in_editor(True)
    return n


def mouth(spots=True):
    """The ginnel, and six planks nailed over its mouth in three pairs, from the top."""
    put("Ginnel", "Ginnel", low(MOUTH, -1.40), stand_in=(((1.3, 7.0, 0.1), (0.0, -3.5, -0.05), STONE),))
    things, places = [], []
    for i, (hi, lo) in enumerate(((2.06, 1.74), (1.36, 1.04), (0.70, 0.36))):
        pair = []
        for k, u in enumerate((hi, lo)):
            n = 2 * i + k
            pair.append(put("Plank_" + "ACBDEF"[n], "Nailed_%d" % n, low(MOUTH + 0.03 * (n % 3 - 1), -1.355 + 0.004 * n, u), yaw=90.0 + (0.0 if n % 2 else 180.0), roll=0.0, pitch=0.0, collide=False, loose=True, old=True,
                            scale=(1.0, 0.76, 1.0), stand_in=(((0.172, 1.8, 0.04), (0.0, 0.0, 0.0), WOOD),)))
            # lying flat it runs across the boards; here it stands on its edge and runs along the houses
            pair[-1].set_actor_rotation(M.make_rot_from_yz(ALONG * (1.0 if n % 2 else -1.0) + V(0.0, 0.0, (0.02, -0.035, 0.012, 0.03, -0.02, 0.028)[n]), ACROSS), False)
        pair[1].attach_to_actor(pair[0], "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
        things.append(pair[0])
        if spots:
            places.append(spot("Board_%d" % (i + 1), "a board", "Lever off", low(MOUTH, -1.27, (hi + lo) / 2.0), 1.1, (52.0, 10.0, 30.0)))
    shut = C.piece(CUBE, "Mouth_Shut", low(MOUTH, -1.38, 1.1), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(1.5, 0.12, 2.2), collide=True, loose=True)
    shut.set_actor_hidden_in_game(True)
    shut.set_is_temporarily_hidden_in_editor(True)
    return things, places, shut


def eye():
    """The night eye of the street above looks at a town that lights the clouds. There is no town here."""
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.PostProcessVolume) and E.mine(a):
            st = a.get_editor_property("settings")
            for k, v in (("auto_exposure_bias", 0.0), ("auto_exposure_low_percent", 66.0), ("auto_exposure_high_percent", 96.0)):
                st.set_editor_property("override_" + k, True)
                st.set_editor_property(k, v)
            a.set_editor_property("settings", st)


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith(("LowBank/", "OldStreet/Boards", "Below/People")):
            eas.destroy_actor(a)
    eye()
    n = boards()
    E.put(unreal.PlayerStart, "Start_24", low(9.4, 0.25, 1.0), (0.0, 0.0, YAW), PLAY)
    priya = S.person("Priya", "Priya", low(12.3, 0.75), YAW + 175.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("LowBank/People")
    nailed, board_spots, shut = mouth()

    # the yard and what stands in it
    put("Yard", "Yard", low(MOUTH, -15.40, DOWN), stand_in=(((18.5, 17.6, 0.2), (0.0, -8.8, -0.1), STONE),))
    # where the rails end a wall closes the old workings off; its door is mission 2.5's
    put("Stopping", "Stopping", low(16.65, -26.90, DOWN), yaw=-90.0, stand_in=(((1.9, 0.35, 2.15), (0.0, -0.17, 1.07), BRICK),))
    put("AirDoor", "AirDoor", low(16.65, -26.45, DOWN + 0.13), yaw=-90.0, stand_in=(((0.90, 0.05, 1.60), (0.45, 0.0, 0.80), WOOD),))
    put("PitTop", "PitTop", low(23.2, -26.8, DOWN), yaw=4.0, stand_in=(((3.2, 3.2, 0.5), (0.0, 0.0, 0.25), WOOD),))
    put("Tub", "Tub", low(19.6, -26.8, DOWN + 0.04), yaw=0.0, stand_in=(((1.4, 0.8, 0.95), (0.0, 0.0, 0.48), IRON),))

    # the pit office: its front looks down the yard (-s), the room lies behind it; x of the office runs to the steps' side
    face = 90.0
    ox, oq = 28.5, -23.0

    def office(x, y, z=0.0):
        """A place in the office's own frame: x along its front, y out of the door."""
        return low(ox - y, oq + x, DOWN + z)
    walls = [((2.0, 0.25, 3.4), (-1.42, -0.12, 1.7), BRICK), ((3.9, 0.25, 0.85), (2.45, -0.12, 0.42), BRICK), ((3.9, 0.25, 1.0), (2.45, -0.12, 2.9), BRICK), ((1.2, 0.25, 1.6), (1.1, -0.12, 1.6), BRICK), ((1.2, 0.25, 1.6), (3.8, -0.12, 1.6), BRICK),
             ((0.97, 0.25, 1.3), (0.0, -0.12, 2.72), BRICK), ((6.6, 0.2, 3.0), (1.0, -5.0, 1.5), STONE), ((0.2, 4.7, 3.0), (-2.2, -2.6, 1.5), STONE), ((0.2, 4.7, 3.0), (4.2, -2.6, 1.5), STONE), ((6.6, 4.8, 0.08), (1.0, -2.6, -0.03), WOOD), ((6.6, 4.8, 0.1), (1.0, -2.6, 3.0), STONE)]
    put("Office", "Office", office(0.0, 0.0), yaw=face, stand_in=walls)
    door = put("OfficeDoor", "OfficeDoor", office(-0.465, -0.10), yaw=face, loose=True, stand_in=(((0.93, 0.045, 2.03), (0.465, 0.0, 1.02), WOOD),))
    dx, dy = 1.6, -3.0
    put("Desk", "Desk", office(dx, dy), yaw=face, stand_in=(((1.6, 0.85, 0.06), (0.0, 0.0, 0.73), WOOD), ((0.42, 0.75, 0.7), (-0.56, 0.0, 0.35), WOOD), ((0.42, 0.75, 0.7), (0.56, 0.0, 0.35), WOOD)))
    top = 0.762
    sx, sy = dx - 0.46, dy - 0.13                  # near the sitter's edge: whoever leans over it has his lamp in the wet page
    put("Slope", "Slope", office(sx, sy, top), yaw=face, stand_in=(((0.56, 0.42, 0.06), (0.0, 0.0, 0.10), WOOD),))
    # the book lies on the slope, its foot towards whoever sits there
    tilt = 40.0
    book = office(sx, sy, top + 0.05 + 0.21 * math.tan(math.radians(tilt)) + 0.012)
    up_page = M.normal(V(*office(0.0, 0.0)) * 0.0 + V(*[(a - b) for a, b in zip(office(0.0, -1.0), office(0.0, 0.0))]) * (math.sin(math.radians(tilt)) / 100.0) + V(0.0, 0.0, math.cos(math.radians(tilt))))
    right = V(*[(a - b) / 100.0 for a, b in zip(office(1.0, 0.0), office(0.0, 0.0))])
    lie = M.make_rot_from_xz(right, up_page)
    report = []
    for name, colour in (("Report_A", PAPER), ("Report_B", PAPER)):
        a = put(name, name, book, yaw=face, collide=False, loose=True, stand_in=(((0.46, 0.29, 0.03), (0.0, 0.0, 0.015), colour),))
        a.set_actor_rotation(lie, False)
        report.append(a)
    pad = office(dx + 0.16, dy - 0.14, top)
    put("Blotter", "Blotter", pad, yaw=face, collide=False, stand_in=(((0.52, 0.38, 0.012), (0.0, 0.0, 0.006), PAPER),))
    plan = office(2.6, -4.82, 1.55)
    put("Plan", "Plan", plan, yaw=face, collide=False, stand_in=(((1.25, 0.02, 0.9), (0.0, 0.0, 0.0), PAPER),))
    put("Chair", "Chair", office(dx + 0.95, dy - 1.25), yaw=face + 200.0, stand_in=(((0.45, 0.45, 0.45), (0.0, 0.0, 0.22), WOOD), ((0.45, 0.05, 0.5), (0.0, -0.2, 0.7), WOOD)))
    put("Shelf", "Shelf", office(-1.93, -2.2), yaw=face - 90.0, stand_in=(((1.8, 0.32, 2.0), (0.0, 0.0, 1.0), WOOD),))
    put("PlanChest", "PlanChest", office(3.45, -1.05), yaw=face + 180.0, stand_in=(((1.1, 0.8, 0.9), (0.0, 0.0, 0.45), WOOD),))
    put("Safe", "Safe", office(-1.6, -4.45), yaw=face + 8.0, stand_in=(((0.6, 0.6, 0.9), (0.0, 0.0, 0.45), IRON),))
    put("Clock", "Clock", office(1.15, -4.84, 2.05), yaw=face, collide=False, stand_in=(((0.35, 0.12, 0.6), (0.0, 0.0, 0.0), WOOD),))

    # the lamp room
    shed = -90.0
    put("LampShed", "LampShed", low(20.4, -21.0, DOWN), yaw=shed, stand_in=(((4.0, 3.4, 0.05), (0.0, -1.7, 2.7), IRON), ((4.0, 0.05, 2.7), (0.0, -3.4, 1.35), IRON)))
    put("TallyBoard", "TallyBoard", low(17.45, -21.0, DOWN), yaw=shed, stand_in=(((1.56, 0.04, 1.12), (0.0, 0.0, 1.45), WOOD),))
    put("LampShelf", "LampShelf", low(18.6, -19.35, DOWN), yaw=180.0, stand_in=(((2.4, 0.35, 0.05), (0.0, 0.0, 1.1), WOOD),))
    # sixty hooks, nineteen of them empty: never the same number in a row, and one gap of three where a family worked
    empty = {3, 7, 8, 9, 14, 18, 21, 26, 27, 30, 33, 38, 39, 41, 46, 50, 51, 55, 58}
    assert len(empty) == 19
    for h in range(60):
        if h + 1 in empty:
            continue
        x, z = -0.66 + 0.12 * (h % 12), 1.87 - 0.21 * (h // 12)
        a = put("Tally", "Tally_%02d" % (h + 1), low(17.45 + 0.047, -21.0 - x, DOWN + z), yaw=shed, collide=False, roll=0.0, stand_in=(((0.038, 0.004, 0.038), (0.0, 0.0, -0.02), BRASS),))
        if a is not None:
            a.add_actor_local_rotation(R(roll=0.0, pitch=(h * 37 % 13 - 6) * 0.9, yaw=(h * 53 % 11 - 5) * 1.6), False, False)
    slate = low(17.47, -22.38, DOWN + 1.45)
    put("Slate", "Slate", slate, yaw=shed, collide=False, stand_in=(((1.0, 0.03, 0.6), (0.0, 0.0, 0.0), (26, 28, 30)),))

    # the chapel
    put("Chapel", "Chapel", low(MOUTH, -33.0, DOWN), stand_in=(((6.5, 10.0, 0.2), (0.0, -5.6, -0.1), STONE), ((0.3, 10.0, 5.5), (-3.4, -5.6, 2.7), STONE), ((0.3, 10.0, 5.5), (3.4, -5.6, 2.7), STONE), ((6.5, 0.3, 5.5), (0.0, -10.8, 2.7), STONE)))
    for i, (s, q, w) in enumerate(((24.45, -35.5, 0.0), (24.42, -36.75, 1.2), (24.50, -38.0, -0.8), (27.86, -35.45, 0.6), (27.90, -36.8, -1.5), (27.95, -38.0, 7.0))):
        put("Pew_A" if i % 2 == 0 else "Pew_B", "Pew_%d" % i, low(s, q, DOWN), yaw=180.0 + w, stand_in=(((2.3, 0.4, 0.45), (0.0, 0.0, 0.22), WOOD), ((2.3, 0.05, 0.5), (0.0, -0.2, 0.7), WOOD)))
    rail = -40.7
    put("Rail", "Rail", low(MOUTH, rail, DOWN), stand_in=(((3.4, 0.15, 0.05), (0.0, 0.0, 0.855), WOOD), ((3.4, 0.05, 0.05), (0.0, 0.0, 0.1), WOOD)))
    harmonium = low(28.95, -39.3, DOWN)
    put("Harmonium", "Harmonium", harmonium, yaw=90.0, stand_in=(((1.15, 0.55, 1.2), (0.0, 0.0, 0.6), WOOD),))
    put("HymnBoard", "HymnBoard", low(29.28, -37.4, DOWN + 1.9), yaw=90.0, collide=False, stand_in=(((0.45, 0.04, 0.7), (0.0, 0.0, 0.0), WOOD),))
    put("Candles", "Candles", low(24.95, rail, DOWN + 0.88), collide=False, stand_in=(((0.35, 0.12, 0.05), (0.0, 0.0, 0.025), PAPER),))

    # the lantern, the camp
    lantern = C.piece(S.CAMP + "Lantern", "Lantern", low(11.0, 0.3, 0.5), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)
    lantern.static_mesh_component.set_cast_shadow(False)      # its light stands in it
    S.lamp("Lantern_Light", low(11.0, 0.3, 0.63), 640.0, 3000.0, 1900.0, to=lantern, size=4.0)
    places = [office(dx + 0.68, dy - 0.10, top), office(dx, dy, 1.90), low(27.68, rail, DOWN + 0.882), low(26.9, -40.1, DOWN + 0.01), low(MOUTH, -38.0, DOWN + 2.22)]
    lantern_spots = [spot("Lantern_Desk", "the lantern beside the pad", "Put", V(*places[0]) + V(0.0, 0.0, 12.0), 0.5, (15.0, 15.0, 15.0)), spot("Lantern_Hook", "the lantern on the hook over the desk", "Hang", V(*places[1]) + V(0.0, 0.0, 16.0), 0.5, (22.0, 22.0, 18.0)),
                     spot("Lantern_Rail", "the lantern on the rail", "Put", V(*places[2]) + V(0.0, 0.0, 12.0), 0.5, (17.0, 17.0, 15.0)), spot("Lantern_Floor", "the lantern on the floor", "Put", V(*places[3]) + V(0.0, 0.0, 10.0), 0.5, (17.0, 17.0, 12.0))]
    bags = C.piece("/Game/TheDrop/Props/Below22/SM_Below22_Bags", "Camp_Bags", low(28.1, -42.35, DOWN + 0.18), R(roll=0.0, pitch=0.0, yaw=YAW + 90.0), THINGS, collide=False, loose=True)
    stove = C.piece(S.CAMP + "Stove", "Camp_Stove", low(25.3, -41.85, DOWN + 0.18), R(roll=0.0, pitch=0.0, yaw=YAW + 40.0), THINGS, collide=False, loose=True)
    parts = [spot("Part_Bags", "the sleeping bags", "Roll out", low(28.1, -42.35, DOWN + 0.40), 1.2, (60.0, 60.0, 26.0)), spot("Part_Stove", "the stove", "Set up", low(25.3, -41.85, DOWN + 0.40), 1.2, (32.0, 32.0, 24.0)),
             spot("Part_Lantern", "the lantern on the old hook", "Hang", low(MOUTH, -38.0, DOWN + 2.0), 0.9, (30.0, 30.0, 34.0))]
    key = spot("Keys", "a key", "Press", low(28.58, -39.3, DOWN + 0.86), 0.25, (12.0, 50.0, 16.0))

    # what can be read: the middle of it, its face, and where whoever reads it stands
    level_to_reader = V(ALONG.x, ALONG.y, 0.0)
    flat_up = V(0.0, 0.0, 1.0)

    def readable(label, name, at, faces, reader, half, pressed=False, wet=False, yaw=0.0):
        p = unreal.TDReadable()
        s = spot(label, name, "Photograph", v3(at) + faces * 5.0, 1.3, half, yaw)
        for k, v in dict(spot=s, at=v3(at), faces=faces, reader=reader, pressed=pressed, wet=wet).items():
            p.set_editor_property(k, v)
        return p
    book_mid = V(*book) + up_page * 2.5
    papers = [readable("Pages", "the report", (book_mid.x, book_mid.y, book_mid.z), up_page, level_to_reader, (18.0, 24.0, 12.0), wet=True), readable("LastPage", "the last page", (book_mid.x, book_mid.y, book_mid.z), up_page, level_to_reader, (18.0, 24.0, 12.0), wet=True),
              readable("Pad", "the desk pad", V(*pad) + V(0.0, 0.0, 1.2), flat_up, level_to_reader, (17.0, 24.0, 6.0), pressed=True), readable("Plan", "the plan on the wall", V(*plan) - ALONG * 1.5, ALONG * -1.0, ALONG * -1.0, (8.0, 60.0, 44.0)),
              readable("Board", "the tally board", low(17.52, -21.0, DOWN + 1.45), ALONG, ALONG, (8.0, 78.0, 54.0)), readable("Names", "the names on the rail", low(MOUTH, rail, DOWN + 0.883), flat_up, ACROSS, (150.0, 10.0, 7.0), pressed=True)]
    turn = spot("Turn", "the page", "Turn", V(book_mid.x, book_mid.y, book_mid.z) + up_page * 6.0, 0.6, (18.0, 24.0, 12.0))
    chalk = spot("Chalk", "a stroke", "Chalk", V(*slate) + ALONG * 4.0 + V(0.0, 0.0, 8.0), 0.22, (6.0, 48.0, 22.0))
    enough = spot("Enough", "the chalk down", "Put", V(*slate) + ALONG * 6.0 + V(0.0, 0.0, -36.0), 0.6, (10.0, 40.0, 7.0))
    door_spot = spot("Door", "the door", "Put the bar in", office(0.0, 0.04, 1.05), 1.4, (12.0, 44.0, 60.0))

    m = E.put(unreal.TDMissionLowBank, "Mission_24", (ZERO.x, ZERO.y, ZERO.z), (0.0, 0.0, YAW), PLAY)
    E.props(m, priya=priya, board_spots=board_spots, board_things=nailed, mouth_shut=shut, door_spot=door_spot, door=door, door_turns=98.0, papers=papers, turn_spot=turn, report_first=report[0], report_last=report[1], chalk_spot=chalk,
            enough_spot=enough, chalk_at=V(*slate) + ALONG * 2.2 + ACROSS * 40.0 + V(0.0, 0.0, 13.0), chalk_right=ACROSS * -1.0, chalk_shape=E.asset(CUBE), chalk_look=S.paint("M_Low_Chalk", (196, 194, 186), 0.95), lantern=lantern, lantern_candela=51.0,
            lantern_spots=lantern_spots, lantern_places=[V(*p) for p in places], part_spots=parts, part_things=[bags, stove], key_spot=key, knock_at=V(*low(25.0, -40.5, DOWN - 3.0)), her_rail=V(*low(25.2, -39.8, DOWN)), her_camp=V(*low(25.4, -39.5, DOWN)))
    log("mission placed: %d boards, Priya %s, %d papers, lantern %s; stand-ins for: %s" % (n, priya is not None, len(papers), lantern is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_LOWBANK", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_LOWBANK_NO_RUN") != "1":
    main()
