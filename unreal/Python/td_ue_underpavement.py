"""THE DROP - mission 2.3's level, L_M2_UnderPavement: Dalton Street on the morning after 2.2, the crack in it, and what lies 18 m under that.

  q.ue("unreal/Python/td_ue_underpavement.py", tag="[TD under]", who="lead", level=True, env={"TD_UNDER": "level"}, timeout=1200)

TD_UNDER: level (the default) saves L_M2_StreetBelow under the new name, takes 2.2's own things out of it and places everything; stand: only the mission's own things, again.
Above, places are in the street's frame of td_ue_cornershop.py (s down the street, q to the right, in metres). Below, in the boardwalk's: along it from the place under the
opening, across it to the mud street's side. What a helper's mesh is not there for yet has a stand-in out of plain shapes; the log says which.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_BELOW_NO_RUN"] = "1"
import td_ue_streetbelow as S  # noqa: E402

C, E, D, V, R, M = S.C, S.E, S.D, S.V, S.R, unreal.MathLibrary
eal, eas, les = S.eal, S.eas, S.les
TAG = "[TD under]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_StreetBelow", "/Game/TheDrop/Maps/L_M2_UnderPavement"
S.TAG = E.TAG = S.B.TAG = C.TAG = TAG
E.MARK = "TD_M23"
E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = LEVEL
S.PLAY, S.THINGS, S.LIGHTS = PLAY, THINGS, LIGHTS = "Under/Play", "Under/Things", "Under/Lights"
NEW = "/Game/TheDrop/Props/Under23/SM_Under23_"
CUBE, ROUND = S.CUBE, S.ROUND
MISSING = S.MISSING
DROP = 1800.0      # cm from the road to the boards
YAW = math.degrees(math.atan2(C.DB["a"].y, C.DB["a"].x))      # the street's own direction; the old one runs under it


def log(m):
    unreal.log("%s %s" % (TAG, m))


def find(label):
    return next((a for a in eas.get_all_level_actors() if E.mine(a) and a.get_actor_label() == label), None)


def middle(a):
    o, _ = a.get_actor_bounds(False)
    return (o.x, o.y, o.z)


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):                      # what is open is still the old one
        raise RuntimeError("could not load " + LEVEL)
    keep = ("TD_Night", "TD_Rope")
    away = ("Staff", "Dot", "Plate_", "Lost_", "Level", "Light_White", "White", "Looter", "Far_", "PlateKnob")
    gone = []
    for a in eas.get_all_level_actors():
        if not E.mine(a):
            continue
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if (f.startswith("Below/Play") and n not in keep) or (f.startswith("Below/") and "Ring" not in f and n.startswith(away)) or f.startswith("Below/People") or n == "Crack":
            gone.append(n)
            eas.destroy_actor(a)
    left = sorted(a.get_actor_label() for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()).startswith("Below/") and "Ring" not in str(a.get_folder_path()))
    log("out: %s" % ", ".join(sorted(gone)))
    log("left of 2.2: %s" % ", ".join(left))


def road():
    """The street with a hole in it, and what closes the hole."""
    for label, name in (("Dalton_Street", "Street"), ("Dalton_Ground", "Ground")):
        a, m = find(label), E.asset(NEW + name)
        if a is None or m is None:
            MISSING.add("SM_Under23_" + name)
            continue
        c = a.static_mesh_component
        mats = [c.get_material(i) for i in range(c.get_num_materials())]
        c.set_static_mesh(m)
        for i, k in enumerate(mats):
            c.set_material(i, k)


def water(down=42.0, edge=15.2):
    """The flooded end has fallen by down cm over night (it goes somewhere), and its plane, which lies on under the road, begins at edge metres."""
    flat = V(C.DB["a"].x, C.DB["a"].y, 0.0).normal()
    o = V(*D(edge, 0.0, 0.0))
    plane, zone = find("Dalton_Water"), find("Dalton_Wade")
    if plane is None or zone is None or any(str(t) == "TD_Lower" for t in plane.tags):
        return
    lo, hi = plane.static_mesh_component.get_local_bounds()
    t = plane.static_mesh_component.get_world_transform()
    near = min((M.transform_location(t, V(x, y, 0.0)) - o).dot(flat) for x in (lo.x, hi.x) for y in (lo.y, hi.y))
    shift = max(0.0, -near)
    plane.set_actor_location(plane.get_actor_location() + flat * shift + V(0.0, 0.0, -down), False, False)
    half = zone.get_editor_property("trigger_half_extent")
    z = zone.get_actor_location()
    yaw = math.radians(zone.get_actor_rotation().yaw)
    reach = abs(half.x * (math.cos(yaw) * flat.x + math.sin(yaw) * flat.y)) + abs(half.y * (-math.sin(yaw) * flat.x + math.cos(yaw) * flat.y))
    back = max(0.0, -((z - o).dot(flat) - reach))
    zone.set_actor_location(z + flat * back, False, False)
    zone.set_editor_property("surface_z", zone.get_editor_property("surface_z") - down)
    plane.set_editor_property("tags", list(plane.tags) + [unreal.Name("TD_Lower")])
    log("the water: %.0f cm lower, its plane %.1f m on, where one wades %.1f m on; surface at %.0f" % (down, shift / 100.0, back / 100.0, zone.get_editor_property("surface_z")))


def cylinder(label, a, b, thick, material):
    """A rope between two points: a thin round thing, pulled tight."""
    d = [b[i] - a[i] for i in range(3)]
    n = math.sqrt(sum(k * k for k in d))
    rot = M.make_rot_from_z(V(*[k / n for k in d]))
    return C.piece(ROUND, label, [(a[i] + b[i]) / 2.0 for i in range(3)], rot, THINGS, scale=(thick / 100.0, thick / 100.0, n / 100.0), mats={0: material}, collide=False, loose=True)


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("Under/"):
            eas.destroy_actor(a)
    ground, thing, spot, paint = S.ground, S.thing, S.spot, S.paint
    road()
    water()
    flat = V(C.DB["a"].x, C.DB["a"].y, 0.0).normal()
    turn = 78.0
    crack = (7279.114, -1661.463, -8890.135)      # where 2.2 has its crack
    centre = V(*crack)
    rope_mat = E.asset("/Game/TheDrop/Props/Permit/Materials/MI_Permit_Rope_Orange") or paint("M_Under_Rope", (190, 84, 30), 0.8)
    black = paint("M_Under_Beam", (26, 22, 19), 0.7)

    E.put(unreal.PlayerStart, "Start_23", S.up(ground(3.1, 0.9), 100.0), (0.0, 0.0, YAW), PLAY)
    priya = S.person("Priya", "Priya", ground(10.1, 2.45), YAW + 25.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(E.tag(priya, "Priya", "Under/People") or priya)

    # the hole: its rim, the four loose slabs that close it, a beam's end that sticks out
    ex, ey = M.get_forward_vector(C.turn(turn)), M.get_right_vector(C.turn(turn))

    def near(x, y):
        """Round the opening: x along the crack to the houses' side, y up the street to the camp, in metres."""
        return centre + ex * (100.0 * x) + ey * (100.0 * y)
    rim = thing(NEW + "Rim", "Rim", crack, turn, None, lies=True)
    slabs = []
    for i, (x, y) in enumerate(((-0.45, -0.38), (0.45, -0.36), (-0.42, 0.40), (0.47, 0.38))):
        at = near(x, y)
        slabs.append(thing(NEW + "Slab_%d" % (i + 1), "Slab_%d" % (i + 1), crack, turn, lies=True) if eal.does_asset_exist(NEW + "Slab_%d" % (i + 1)) else
                     thing(NEW + "Slab_%d" % (i + 1), "Slab_%d" % (i + 1), (at.x, at.y, at.z - 11.0), turn, ((CUBE, (0.86, 0.72, 0.20), 0.0, (92, 90, 86)),), lies=True))

    def where(a):
        d = V(*middle(a)) - centre
        return d.dot(ex) / 100.0, d.dot(ey) / 100.0
    # in this order, from firm ground each time: the road's side by the water, the road's side by the camp, behind that by the camp, behind that by the water
    slabs.sort(key=lambda a: (where(a)[0] > 0.0, (where(a)[1] > 0.0) if where(a)[0] <= 0.0 else (where(a)[1] < 0.0)))
    stands = ((-1.62, -0.35), (-1.62, 0.40), (-0.30, 1.62), (0.30, -1.62))
    slab_spots = []
    for i, (a, (x, y)) in enumerate(zip(slabs, stands)):
        mx, my = where(a)
        n = math.hypot(x - mx, y - my)
        p = near(mx + 0.28 * (x - mx) / n, my + 0.28 * (y - my) / n)
        slab_spots.append(spot("Slab_%d" % (i + 1), "a loose slab", "Put the bar under", (p.x, p.y, p.z + 12.0), 1.1, (28.0, 28.0, 18.0)))
    end = thing(NEW + "BeamEnd", "BeamEnd", crack, turn, lies=True) if eal.does_asset_exist(NEW + "BeamEnd") else \
        thing(NEW + "BeamEnd", "BeamEnd", ground(12.9, 4.35), 20.0, ((CUBE, (0.28, 0.28, 0.9), 0.30, (30, 26, 22)),), lies=True)
    guard = C.piece(CUBE, "Guard", (crack[0], crack[1], crack[2] + 60.0), C.turn(turn), PLAY, scale=(2.1, 1.7, 5.0), collide=True, loose=True)
    guard.static_mesh_component.set_collision_profile_name("InvisibleWallDynamic")
    guard.set_actor_hidden_in_game(True)
    guard.set_is_temporarily_hidden_in_editor(True)

    # what he ties to: the lamp post's foot on one side, the black beam, the car's eye on the other side
    post = next((a for a in eas.get_all_level_actors() if E.mine(a) and a.get_actor_label().startswith("Dalton_Lamp_1")), None)
    pl = post.get_actor_location() if post is not None else V(*ground(7.4, 2.95))
    foot = (pl.x, pl.y, ground(7.6, 2.6)[2])
    car = find("Dalton_Car_3")
    eye = ground(16.25, 1.75)
    anchor = (crack[0], crack[1], crack[2] + 32.0)
    beam_top = middle(end)
    ties = [spot("Tie_Post", "the lamp post", "Knock on", (foot[0], foot[1], foot[2] + 62.0), 0.9, (20.0, 20.0, 62.0)),
            spot("Tie_Beam", "the black beam", "Knock on", (beam_top[0], beam_top[1], beam_top[2] + 6.0), 0.9, (26.0, 26.0, 40.0)),
            spot("Tie_Car", "the car", "Knock on", (eye[0], eye[1], eye[2] + 42.0), 0.9, (34.0, 60.0, 30.0))]
    ropes = [cylinder("TieRope_Post", (foot[0], foot[1], foot[2] + 38.0), anchor, 1.1, rope_mat), cylinder("TieRope_Beam", beam_top, anchor, 1.1, rope_mat),
             cylinder("TieRope_Car", (eye[0], eye[1], eye[2] + 40.0), anchor, 1.1, rope_mat)]
    wheel = ground(17.05, 0.85)
    brick = thing("/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Rubble_Brick_A", "Brick", wheel, 12.0, ((CUBE, (0.22, 0.10, 0.07), 0.035, (128, 58, 40)),), collide=False, lies=True)
    if car is not None:
        for c in car.get_components_by_class(unreal.StaticMeshComponent):
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
    brick_spot = spot("Brick", "a brick behind the wheel", "Put", S.up(wheel, 26.0), 0.8, (26.0, 26.0, 26.0))

    # a stone, three ropes, the place to clip in
    stone = thing("/Game/TheDrop/Environment/Hole/Meshes/SM_Hole_Rock_CobbleA", "Stone", S.up(crack, 75.0), 0.0, ((S.BALL, (0.09, 0.08, 0.07), 0.0, (110, 106, 98)),), collide=False, scale=0.6)
    stone_at = ground(12.0, 2.62)
    stone_spot = spot("Stone", "a stone into the crack", "Drop", S.up(stone_at, 40.0), 0.4, (24.0, 24.0, 34.0))
    rope_spots, coils = [], []
    for name, coil, (s, q) in (("20", "Coil_20", (10.15, 1.15)), ("30", "Coil_40", (9.75, 1.55)), ("50", "Coil_60", (9.3, 1.95))):
        at = ground(s, q)
        coils.append(thing("/Game/TheDrop/Props/Permit/SM_Permit_" + coil, "Coil_" + name, at, 25.0 * s, ((ROUND, (0.42, 0.42, 0.16), 0.08, (184, 78, 34)),), collide=False, lies=True))
        rope_spots.append(spot("Rope_" + name, "the rope of %s metres" % {"20": "twenty", "30": "thirty", "50": "fifty"}[name], "Take", S.up(at, 24.0), 0.6, (24.0, 24.0, 26.0)))
    p = near(-1.12, 0.10)
    clip = spot("Clip", "to the rope", "Clip in", (p.x, p.y, p.z + 24.0), 0.7, (26.0, 34.0, 26.0))

    # the way through the fill, and the beam
    if thing(NEW + "Shaft", "Shaft", crack, turn, lies=True) is None:
        pass
    # to one side of the way down, so that he hangs in front of its cut face and not on its edge
    aside = near(0.0, -0.48) - near(0.0, 0.0)
    beside = (crack[0] + aside.x, crack[1] + aside.y, crack[2])
    beam = thing(NEW + "Beam", "Beam", beside, turn, collide=False, lies=True) if eal.does_asset_exist(NEW + "Beam") else \
        thing(NEW + "Beam", "Beam", (crack[0] - 60.0, crack[1] - 40.0, crack[2] - 410.0), turn, ((CUBE, (3.2, 0.36, 0.36), 0.0, (30, 26, 22)),), collide=False)
    mud = thing(NEW + "BeamMud", "BeamMud", beside, turn, collide=False, lies=True) if eal.does_asset_exist(NEW + "BeamMud") else \
        thing(NEW + "BeamMud", "BeamMud", (crack[0] - 40.0, crack[1] - 30.0, crack[2] - 410.0), turn, ((CUBE, (0.9, 0.10, 0.26), 0.0, (92, 74, 54)),), collide=False)
    wipe = spot("Beam", "the mud off the beam", "Wipe", middle(mud), 1.4, (40.0, 40.0, 26.0))

    # the street under the street
    boards = V(crack[0], crack[1], crack[2] - DROP)
    side = V(math.cos(math.radians(YAW + 90.0)), math.sin(math.radians(YAW + 90.0)), 0.0)

    def low(along, across, high=0.0):
        p = boards + flat * (100.0 * along) + side * (100.0 * across)
        return (p.x, p.y, p.z + 100.0 * high)

    def there(path, label, at, yaw=0.0, collide=True, pitch=0.0, stand_in=(), loose=False):
        rot = R(roll=0.0, pitch=0.0, yaw=YAW + yaw)
        if pitch:
            rot = M.compose_rotators(R(roll=pitch, pitch=0.0, yaw=0.0), rot)
        if eal.does_asset_exist(NEW + path):
            return C.piece(NEW + path, label, at, rot, THINGS, collide=collide, loose=loose)
        MISSING.add("SM_Under23_" + path)
        root = None
        for i, (size, (x, y, z), colour) in enumerate(stand_in):
            p = V(*at) + M.get_forward_vector(rot) * (100.0 * x) + M.get_right_vector(rot) * (100.0 * y) + V(0.0, 0.0, 100.0 * z)
            a = C.piece(CUBE, "%s_%d" % (label, i), (p.x, p.y, p.z), rot, THINGS, scale=size, mats={0: paint("M_Under_Plain_%02x%02x%02x" % colour, colour, 0.75)}, collide=collide, loose=True)
            if root is None:
                root = a
            else:
                a.attach_to_actor(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
        return root

    mudc, brickc, woodc = (66, 54, 42), (112, 60, 46), (58, 48, 40)
    there("Cave", "Cave", low(0.0, 0.0), stand_in=(((46.0, 15.0, 0.4), (14.0, 2.0, -0.65), mudc), ((46.0, 0.4, 13.0), (14.0, -3.4, 6.0), mudc), ((46.0, 0.4, 13.0), (14.0, 8.0, 6.0), mudc),
                                                   ((0.4, 15.0, 13.0), (-7.0, 2.0, 6.0), mudc), ((0.4, 15.0, 13.0), (37.0, 2.0, 6.0), mudc)))
    for i in range(12):
        for y in (-0.9, 0.0, 0.9):
            there("Bearer", "Bearer_%d_%d" % (i, int(y * 10)), low(-4.3 + 3.6 * i + 1.8, y), collide=False, stand_in=(((3.6, 0.1, 0.15), (0.0, 0.0, -0.115), woodc),))
    front = (((5.3, 0.35, 6.4), (0.0, -0.18, 3.2), brickc), ((4.6, 0.10, 2.3), (0.0, 0.03, 1.6), (40, 34, 30)))
    small = (((4.4, 0.35, 6.4), (0.0, -0.18, 3.2), (104, 66, 48)), ((0.95, 0.08, 2.05), (1.1, 0.02, 1.02), (38, 46, 40)), ((1.2, 0.08, 1.4), (-0.8, 0.02, 1.7), (24, 24, 24)))
    there("Front_Webb", "Front_Webb", low(8.2, -1.36), stand_in=front)
    for i, x in enumerate((-2.0, 2.9, 13.6, 18.4, 23.2)):
        a = there("Front_House", "Front_House_%d" % i, low(x, -1.40 + 0.03 * (i % 3)), stand_in=small)
        if a is not None and i % 2:
            k = a.get_actor_scale3d()
            a.set_actor_scale3d(V(-k.x, k.y, k.z))
    there("Lamp", "GasLamp", low(5.35, -1.30, 3.05), collide=False, stand_in=(((0.05, 0.7, 0.05), (0.0, 0.35, 0.0), (22, 22, 22)), ((0.24, 0.24, 0.42), (0.0, 0.66, -0.16), (90, 92, 84))))
    # their lantern, once he has hung it on the lamp's ladder bar: the middle of the street has light then, and he sees the way back from anywhere in it
    hook = low(5.35, -0.72, 2.36)
    hung = [there("Lantern_On_The_Lamp", "Hung_Lantern", hook, stand_in=(((0.13, 0.13, 0.24), (0.0, 0.0, 0.0), (60, 24, 20)),), loose=True, collide=False)] if not eal.does_asset_exist(S.CAMP + "Lantern") else [
        S.thing(S.CAMP + "Lantern", "Hung_Lantern", (hook[0], hook[1], hook[2] - 14.0), 12.0, collide=False)]
    hung.append(S.lamp("Hung_Lantern_Light", (hook[0], hook[1], hook[2] - 6.0), 820.0, 3000.0, 2400.0, to=hung[0], size=5.0))
    lamp_spot = spot("StreetLamp", "the lantern on the old street lamp", "Hang", low(5.35, -0.80, 2.0), 1.5, (34.0, 34.0, 40.0))
    # further down the old street a ginnel goes off between two gables; today it is nailed up, mission 2.4 opens it
    if eal.does_asset_exist("/Game/TheDrop/Props/Under24/SM_Under24_Ginnel"):
        C.piece("/Game/TheDrop/Props/Under24/SM_Under24_Ginnel", "Ginnel", low(26.15, -1.40), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS)
        for n, (name, up) in enumerate((("A", 2.06), ("C", 1.74), ("B", 1.36), ("D", 1.04), ("E", 0.70), ("F", 0.36))):
            k = C.piece(NEW + "Plank_" + name, "Nailed_%d" % n, low(26.15 + 0.03 * (n % 3 - 1), -1.355 + 0.004 * n, up), None, THINGS, collide=False, scale=(1.0, 0.76, 1.0))
            if k is not None:
                k.set_actor_rotation(M.make_rot_from_yz(flat * (1.0 if n % 2 else -1.0) + V(0.0, 0.0, (0.02, -0.035, 0.012, 0.03, -0.02, 0.028)[n]), side), False)
        shut = C.piece(CUBE, "Mouth_Shut", low(26.15, -1.38, 1.1), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(1.5, 0.12, 2.2), collide=True)
        shut.set_actor_hidden_in_game(True)
        shut.set_is_temporarily_hidden_in_editor(True)
    signs, muds = [], []
    for name, at, pitch, size in (("Shop", low(9.55, -1.08, 0.22), -42.0, (3.6, 0.04, 0.5)), ("Row", low(3.22, -1.345, 2.02), 0.0, (0.95, 0.03, 0.20)), ("Notice", low(13.28, -1.325, 1.55), 0.0, (0.45, 0.03, 0.60))):
        board = there("Sign_" + name, "Sign_" + name, at, pitch=pitch, collide=False, stand_in=((size, (0.0, 0.0, 0.0), (168, 150, 104)),), loose=True)
        muds.append(there("Sign_" + name + "_Mud", "Mud_" + name, at, pitch=pitch, collide=False, stand_in=(((size[0] * 0.96, 0.02, size[2] * 0.96), (0.0, 0.03, 0.0), mudc),), loose=True))
        for it in (board, muds[-1]):
            if name == "Row" and it is not None:      # the brick between the door and the window is 90 cm wide
                it.set_actor_scale3d(V(0.85, 1.0, 0.85))
        signs.append(spot("Sign_" + name, "the mud off " + {"Shop": "the board", "Row": "the street's name", "Notice": "the notice"}[name], "Wipe", low((at[0] - boards.x) / 100.0 * 0.0 + {"Shop": 9.4, "Row": 3.22, "Notice": 13.28}[name],
                          {"Shop": -1.0, "Row": -1.24, "Notice": -1.24}[name], {"Shop": 0.34, "Row": 1.95, "Notice": 1.5}[name]), 1.1, (34.0, 34.0, 26.0)))

    m = E.put(unreal.TDMissionUnder, "Mission_23", crack, folder=PLAY)
    whole = [k for k in (E.asset(NEW + "Plank_" + c) for c in "ABCD") if k is not None]
    rotten = [k for k in (E.asset(NEW + "Plank_" + c) for c in "EF") if k is not None]
    if not whole or not rotten:
        MISSING.add("SM_Under23_Plank_*")
        cube = E.asset(CUBE)
        whole, rotten = whole or [cube], rotten or [cube]
        E.props(m, board_scale=V(0.172, 2.4, 0.04))
    ways = []
    for n, k in enumerate((((5.2, 0.5), (8.4, 0.9), (10.8, 1.3), (11.5, 2.0)), ((10.9, 1.4),), ((12.9, 1.9), (13.6, 2.3)), ((11.4, 1.5), (9.0, 1.5), (8.2, 1.9)), ((10.4, 1.0), (13.5, 0.3), (15.6, 0.5)), ((14.2, 0.7),))):
        ways += ([V(0.0, 0.0, 0.0)] if n else []) + [V(*ground(s, q)) for s, q in k]
    # and round the hole, from slab to slab; the last one to where he goes over the edge
    ways += [near(*stands[0])]
    for k in ((stands[1],), ((-1.55, 1.45), stands[2]), ((-1.55, 1.45), (-1.62, 0.0), (-1.50, -1.45), stands[3]), ((-1.50, -1.45), (-1.62, 0.0))):
        ways += [V(0.0, 0.0, 0.0)] + [near(x, y) for x, y in k]
    E.props(m, open_at=centre, anchor_at=V(*anchor), stone_spot=stone_spot, stone=stone, rope_spots=rope_spots, rope_things=coils, tie_spots=ties, tie_ropes=ropes, beam_end=end, car=car, car_rolls=flat * -11.0,
            brick_spot=brick_spot, brick=brick, slab_spots=slab_spots, slab_things=slabs, clip_spot=clip, guard=guard, wipe_spot=wipe, beam_mud=mud, boards_at=boards, boards_yaw=YAW, whole_boards=whole, rotten_boards=rotten,
            board_hole=E.asset(NEW + "PlankHole"), sign_spots=signs, sign_muds=muds, lamp_spot=lamp_spot, lamp_things=[k for k in hung if k is not None], priya=priya, her_edge=V(*ground(10.55, 2.55)), her_foot=V(*low(0.3, 0.0)), way=ways)
    m.set_actor_location(centre, False, False)      # so that the boards are laid in the editor, too
    log("mission placed: Priya %s, rim %s, car %s, lamp post %s; stand-ins for: %s" % (priya is not None, rim is not None, car is not None, post is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_UNDER", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_UNDER_NO_RUN") != "1":      # mission 2.4 stands on this level and uses what is in here
    main()
