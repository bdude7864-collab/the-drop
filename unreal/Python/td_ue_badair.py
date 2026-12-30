"""THE DROP - mission 2.5's level, L_M2_BadAir: Old Low Bank as mission 2.4 left it, and behind the wall in the pit yard the drift with its dip.

  q.ue("unreal/Python/td_ue_badair.py", tag="[TD badair]", who="lead", level=True, env={"TD_BADAIR": "level"}, timeout=1200)

TD_BADAIR: level (the default) saves L_M2_OldLowBank under the new name, takes 2.4's play out and places the new things; stand: only the mission's own things, again.
Places are metres t along the drift's middle line from the door (unreal/Setup/M25_Drift.json), right of it, up over its floor. What a mesh is not there for yet has a
stand-in out of plain shapes; the log says which.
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
os.environ["TD_LOWBANK_NO_RUN"] = "1"
import td_ue_oldlowbank as L  # noqa: E402

S, C, E, V, R, M = L.S, L.C, L.E, L.V, L.R, L.M
eal, eas, les = L.eal, L.eas, L.les
TAG = "[TD badair]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_OldLowBank", "/Game/TheDrop/Maps/L_M2_BadAir"
S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M25"
E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
S.PLAY = L.PLAY = PLAY = "BadAir/Play"
S.THINGS = L.THINGS = THINGS = "BadAir/Things"
S.LIGHTS = L.LIGHTS = "BadAir/Lights"
P24, P25 = "/Game/TheDrop/Props/Under24/SM_Under24_", "/Game/TheDrop/Props/Under25/SM_Under25_"
YAW, DOWN, low, MISSING = L.YAW, L.DOWN, L.low, L.MISSING
WOOD, IRON, STONE, BRICK, PAPER = L.WOOD, L.IRON, L.STONE, L.BRICK, L.PAPER
YELLOW, STEEL, CLAY = (150, 118, 40), (128, 130, 130), (112, 84, 62)
with open(os.path.join(HERE, "..", "Setup", "M25_Drift.json"), encoding="utf8") as fh:
    WAY = json.load(fh)["points"]


def log(m):
    unreal.log("%s %s" % (TAG, m))


def at(t, right=0.0, up=0.0):
    """(s, q, u) and the heading in the street's frame, degrees."""
    k = min(max(t / 0.25, 0.0), len(WAY) - 1.001)
    i, x = int(k), k - int(k)
    a, b = WAY[i], WAY[i + 1]
    s, q, u = (a[j] + (b[j] - a[j]) * x for j in (1, 2, 3))
    d = (b[4] - a[4] + 180.0) % 360.0 - 180.0
    h = math.radians(a[4] + d * x)
    if t < 0.0:
        s, q = s + math.cos(h) * t, q + math.sin(h) * t
    return (s - math.sin(h) * right, q + math.cos(h) * right, u + up), math.degrees(h)


def spot3(p):
    return low(p[0], p[1], p[2])


def put(name, label, p, yaw=0.0, stand_in=(), new=True, **kw):
    L.NEW = P25 if new else P24
    a = L.put(name, label, spot3(p), yaw=yaw, stand_in=stand_in, **kw)
    L.NEW = P24
    return a


def wall(t, side, up, skip=()):
    """Where the drift's wall is, looked for from the middle: the place, and the way it faces. Without a mesh: 0.86 m from the middle."""
    p, h = at(t, 0.0, up)
    way = math.radians(h + 90.0 * (1.0 if side > 0 else -1.0))
    d = L.ALONG * math.cos(way) + L.ACROSS * math.sin(way)
    a = V(*spot3(p))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(world, a, a + d * 420.0, unreal.TraceTypeQuery.ECC_VISIBILITY if hasattr(unreal.TraceTypeQuery, "ECC_VISIBILITY") else unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, list(skip), unreal.DrawDebugTrace.NONE, True)
    if hit is not None:
        t_ = hit.to_tuple()
        if t_[0]:
            n = t_[7]
            return t_[5], V(n.x, n.y, 0.25 * n.z).normal()
    return a + d * 86.0, d * -1.0


def on_wall(name, label, t, side, up, stand_in, collide=False):
    """+y out of the wall, z up."""
    p, n = wall(t, side, up)
    path = P25 + name
    rot = M.make_rot_from_yz(n, V(0.0, 0.0, 1.0))
    if eal.does_asset_exist(path):
        return C.piece(path, label, (p.x, p.y, p.z), rot, THINGS, collide=collide), p, n
    MISSING.add(path.rsplit("/", 1)[-1])
    size, colour = stand_in
    c = p + n * (50.0 * size[1])
    return C.piece(L.CUBE, label, (c.x, c.y, c.z), rot, THINGS, scale=size, mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % colour, colour, 0.8)}, collide=collide), p, n


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    gone = 0
    for a in eas.get_all_level_actors():
        if not E.mine(a) or isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if f.startswith("LowBank/") and (f.endswith(("/Play", "/People", "/Lights")) and n != "Boards_Floor" or n.startswith(("Nailed_", "Lantern", "Camp_", "Report_A", "AirDoor"))):
            eas.destroy_actor(a)
            gone += 1
        elif n == "OfficeDoor":
            a.add_actor_world_rotation(R(roll=0.0, pitch=0.0, yaw=98.0), False, False)
    log("%d actors of mission 2.4 out" % gone)


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("BadAir/"):
            eas.destroy_actor(a)
    # Camp 2, as it was left: he starts there
    E.put(unreal.PlayerStart, "Start_25", low(26.15, -36.1, DOWN + 1.0), (0.0, 0.0, YAW + 90.0), PLAY)
    priya = S.person("Priya", "Priya", low(24.9, -37.4, DOWN), YAW + 40.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("BadAir/People")
    C.piece("/Game/TheDrop/Props/Below22/SM_Below22_Bags", "Camp_Bags", low(28.1, -42.35, DOWN + 0.18), R(roll=0.0, pitch=0.0, yaw=YAW + 90.0), THINGS, collide=False)
    C.piece(S.CAMP + "Stove", "Camp_Stove", low(25.3, -41.85, DOWN + 0.18), R(roll=0.0, pitch=0.0, yaw=YAW + 40.0), THINGS, collide=False)
    hook = low(26.15, -38.0, DOWN + 2.22)
    lantern = C.piece(S.CAMP + "Lantern", "Lantern", hook, R(roll=0.0, pitch=0.0, yaw=YAW + 25.0), THINGS, collide=False, loose=True)
    lantern.static_mesh_component.set_cast_shadow(False)
    S.lamp("Lantern_Light", (hook[0], hook[1], hook[2] + 13.0), 640.0, 3000.0, 1900.0, to=lantern, size=4.0)

    # the door in the wall (the wall itself stands there since 2.4)
    door = put("AirDoor", "AirDoor", (16.65, -26.45, DOWN + 0.13), yaw=-90.0, new=False, loose=True, stand_in=(((0.90, 0.05, 1.60), (0.45, 0.0, 0.80), WOOD),))
    reads = [S_spot("Read_High", "the meter in, up high" , "Hold", (16.72, -26.9, DOWN + 1.60), 1.2, (12.0, 40.0, 12.0)), S_spot("Read_Low", "the meter in, down low", "Hold", (16.72, -26.9, DOWN + 0.26), 1.2, (12.0, 40.0, 12.0))]
    wedge = S_spot("Wedge", "the wedge", "Knock out", (16.76, -27.24, DOWN + 0.80), 0.9, (12.0, 12.0, 26.0))
    shut = S_spot("Shut", "the door, and put the wedge in", "Shut", (17.10, -26.52, DOWN + 0.95), 1.3, (46.0, 14.0, 60.0))

    # the drift
    begin = WAY[0]
    drift = put("Drift", "Drift", (begin[1], begin[2], begin[3]))
    if drift is None or not eal.does_asset_exist(P25 + "Drift"):
        MISSING.add("SM_Under25_Drift")
        if drift is not None:
            eas.destroy_actor(drift)
        for k in range(0, 208, 4):
            (s, q, u), h = at(k * 0.25 + 0.5)
            wide = 2.8 if 37.5 < k * 0.25 < 46.0 else 1.75
            slope = math.degrees(math.atan2(at(k * 0.25 + 1.0)[0][2] - at(k * 0.25)[0][2], 1.0))
            rot = R(roll=0.0, pitch=slope, yaw=YAW + h)
            grey = {0: S.paint("M_Low_Plain_605a50", STONE, 0.9)}
            C.piece(L.CUBE, "Drift_Floor_%d" % k, low(s, q, u - 0.10), rot, THINGS, scale=(1.12, wide + 0.5, 0.2), mats=grey)
            C.piece(L.CUBE, "Drift_Roof_%d" % k, low(s, q, u + 2.12), rot, THINGS, scale=(1.12, wide + 0.5, 0.2), mats=grey)
            for side in (-1, 1):
                if side > 0 and 39.0 <= k * 0.25 < 41.0:
                    continue
                p, _ = at(k * 0.25 + 0.5, side * (wide / 2.0 + 0.1), 1.0)
                C.piece(L.CUBE, "Drift_Wall_%d_%d" % (k, side), spot3(p), rot, THINGS, scale=(1.16, 0.2, 2.3), mats=grey)
    put("Rails", "Rails", (begin[1], begin[2], begin[3]), collide=False)
    n = 0
    t = 1.35
    while t < 49.0:
        if not (37.2 < t < 46.3) and all(abs(t - k) > 0.42 for k in (1.9, 9.0, 12.0, 15.0, 18.0, 21.5, 25.0, 25.2, 26.0, 26.4)):
            p, h = at(t)
            kind = "A" if n % 5 in (0, 2, 3) else "B" if n % 5 == 1 else "C"
            put("Set_" + kind, "Set_%02d" % n, p, yaw=h - 90.0 + (180.0 if n % 2 else 0.0) + 2.2 * math.sin(7.1 * n), stand_in=(((0.16, 0.16, 1.98), (-0.74, 0.0, 0.99), WOOD), ((0.16, 0.16, 1.98), (0.74, 0.0, 0.99), WOOD), ((1.66, 0.17, 0.17), (0.0, 0.0, 2.065), WOOD)))
        n += 1
        t += 1.55 + 0.16 * math.sin(3.7 * n)
    winze, h = at(50.0)
    put("WinzeTop", "WinzeTop", winze, yaw=h + 90.0, stand_in=(((2.1, 0.2, 0.4), (0.0, -0.95, 0.2), WOOD), ((2.1, 0.2, 0.4), (0.0, 0.95, 0.2), WOOD)))

    # the three bolts, and what is written by the third
    bolts = []
    for i, (t, up, word, verb) in enumerate(((9.0, 1.28, "the bolt", "Look at"), (15.0, 1.22, "the next one", "Look at"), (26.0, 0.62, "what is written there", "Read"))):
        _, p, nrm = on_wall("Bolt_%d" % (112 + i), "Bolt_%d" % (112 + i), t, 1, up, ((0.07, 0.03, 0.10), STEEL))
        q = p + nrm * 8.0
        if i == 2:
            q = q + V(0.0, 0.0, -16.0)
        bolts.append(spot_at("Bolt_%d" % (112 + i), word, verb, q, 0.7 if i < 2 else 1.2, (16.0, 16.0, 16.0) if i < 2 else (52.0, 52.0, 22.0)))
    line, facing = wall(26.45, 1, 0.42)
    ink = "/Game/TheDrop/Props/Under25/MI_Under25_GasLine"
    ink = ink if eal.does_asset_exist(ink) else "/Game/TheDrop/Props/Under25/Materials/MI_Under25_GasLine"
    if eal.does_asset_exist(ink):
        a = E.put(unreal.DecalActor, "GasLine", (line.x, line.y, line.z), (0.0, 0.0, 0.0), THINGS)
        a.set_actor_rotation(M.make_rot_from_xz(facing * -1.0, V(0.0, 0.0, 1.0)), False)
        a.decal.set_editor_property("decal_material", eal.load_asset(ink))
        a.decal.set_editor_property("decal_size", V(16.0, 55.0, 21.0))
    else:
        MISSING.add("MI_Under25_GasLine")
        C.piece(L.CUBE, "GasLine", (line.x + facing.x, line.y + facing.y, line.z), M.make_rot_from_yz(facing, V(0.0, 0.0, 1.0)), THINGS, scale=(1.0, 0.01, 0.02), mats={0: S.paint("M_Low_Plain_967628", YELLOW, 0.8)}, collide=False)

    # candles
    stubs, lights = [], []
    for i, (t, up) in enumerate(((12.0, 0.55), (18.0, 0.55), (21.5, 0.55), (25.0, 0.35))):
        a, p, nrm = on_wall("Stub", "Stub_%d" % (i + 1), t, 1, up, ((0.08, 0.08, 0.08), CLAY))
        stubs.append(a)
        lights.append(spot_at("Stub_%d" % (i + 1), "the stub", "Light", p + nrm * 8.0 + V(0.0, 0.0, 7.0), 0.7, (13.0, 13.0, 13.0)))

    # the fan, its duct, the second door
    fan = put("Fan", "Fan", (18.55, -29.25, DOWN), yaw=35.0, loose=True, stand_in=(((0.46, 0.42, 0.48), (0.0, 0.0, 0.24), YELLOW),))
    blades = None
    if eal.does_asset_exist(P25 + "FanBlades"):
        f = V(*low(18.55, -29.25, DOWN + 0.26))
        blades = C.piece(P25 + "FanBlades", "FanBlades", (f.x, f.y, f.z), R(roll=0.0, pitch=0.0, yaw=YAW + 35.0), THINGS, collide=False, loose=True)
        blades.attach_to_actor(fan, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    fan_at, side = 1.9, -0.56
    p = {k: at(t, r, u)[0] for k, (t, r, u) in dict(set=(fan_at, side, 0.25), switch=(fan_at, side + 0.05, 0.44), end=(fan_at + 0.62, side, 0.42), lay=(25.2, -0.40, 0.12), door=(40.0, 3.76, 0.95), line=(26.2, 0.8, 0.5), box=(42.5, -2.28, 0.46), hole=(49.15, 0.0, 0.42)).items()}
    fan_spot = S_spot("Fan", "the fan", "Take", (18.55, -29.25, DOWN + 0.26), 0.8, (30.0, 30.0, 28.0))
    fan_place = S_spot("Fan_Place", "the fan here", "Set down", p["set"], 0.8, (34.0, 34.0, 26.0))
    switch = S_spot("Fan_Switch", "the fan", "Start", p["switch"], 0.35, (24.0, 24.0, 12.0))
    duct = S_spot("Duct", "the duct's end", "Take", p["end"], 0.6, (24.0, 24.0, 30.0))       # so high that one sees it over the fan
    lay = S_spot("Duct_End", "the duct's end here", "Lay", p["lay"], 1.0, (42.0, 42.0, 16.0))
    end = put("DuctEnd", "DuctEnd", at(25.2, side)[0], yaw=at(25.2)[1] - 90.0, loose=True, collide=False, stand_in=(((0.34, 0.6, 0.30), (0.0, 0.3, 0.15), YELLOW),))
    second, h = at(40.45, 3.875, 0.13)
    far = put("AirDoor", "FarDoor", second, yaw=h - 180.0, new=False, loose=True, stand_in=(((0.90, 0.05, 1.60), (0.45, 0.0, 0.80), WOOD),))
    far_spot = S_spot("Far_Door", "the bar off the second door", "Take", p["door"], 1.3, (46.0, 46.0, 60.0))

    # somebody else's things
    niche, h = at(42.5, -2.30, 0.30)
    face = h + 90.0 - 90.0            # +y towards the drift: that way is right of the middle line
    box = put("Box", "Box", niche, yaw=face + 7.0, stand_in=(((0.35, 0.27, 0.15), (0.0, 0.0, 0.075), YELLOW),))
    lid = None
    if eal.does_asset_exist(P25 + "BoxLid"):
        # its hinge is at the back edge of the box, on top
        b = box.get_actor_location() + box.get_actor_right_vector() * -13.0 + V(0.0, 0.0, 12.0)
        lid = C.piece(P25 + "BoxLid", "BoxLid", (b.x, b.y, b.z), box.get_actor_rotation(), THINGS, collide=False, loose=True)
    put("Bag", "Bag", at(42.95, -2.34, 0.30)[0], yaw=face - 20.0, stand_in=(((0.30, 0.30, 0.55), (0.0, 0.0, 0.27), (74, 76, 52)),))
    box_spot = S_spot("Box", "the box", "Open", p["box"], 0.9, (26.0, 26.0, 16.0))
    winze_spot = S_spot("Winze", "a stone down the shaft", "Drop", p["hole"], 0.7, (50.0, 50.0, 24.0))
    pull = S_spot("Pull", "her", "Pull", at(26.0, 0.0, 0.3)[0], 1.0, (46.0, 46.0, 30.0))

    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    ana = "/Game/TheDrop/Characters/Ana/Kit/AS_TD_Ana_Idle"
    if not eal.does_asset_exist(ana):
        ana = next((str(a.package_name) for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/TheDrop/Characters", True) if str(a.asset_name) == "AS_TD_Ana_Idle"), ana)
    m = E.put(unreal.TDMissionBadAir, "Mission_25", (L.ZERO.x, L.ZERO.y, L.ZERO.z), (0.0, 0.0, YAW), PLAY)
    E.props(m, way=[V(w[1], w[2], w[3]) for w in WAY], priya=priya, her_lie=E.asset(ana), her_sit=E.asset(kit + "Sit"), her_stand=E.asset(kit + "Idle"), door=door, read_spots=reads, wedge_spot=wedge, shut_spot=shut, bolt_spots=bolts, pull_spot=pull,
            fan=fan, fan_blades=blades, fan_spot=fan_spot, fan_place_spot=fan_place, switch_spot=switch, duct_spot=duct, duct_end_spot=lay, duct_end=end, duct_flat=E.asset(P25 + "DuctFlat") or E.asset(L.CUBE), duct_full=E.asset(P25 + "DuctFull") or E.asset(L.CUBE),
            **{k: E.asset(P25 + n) for k, n in (("duct_going", "DuctGoing"), ("duct_neck", "DuctNeck"), ("duct_neck_flat", "DuctNeckFlat"), ("duct_end_flat", "DuctEndFlat")) if eal.does_asset_exist(P25 + n)})
    E.props(m,
            fan_at=fan_at, duct_to=25.2, duct_side=side, far_door=far, far_door_spot=far_spot, stub_spots=lights, stubs=stubs, flame_glow=E.glow_material("M_Under_Flame", (255, 158, 62), 34.0), box_spot=box_spot, box_lid=lid, winze_spot=winze_spot,
            winze_at=V(*spot3(at(50.0, 0.0, -9.0)[0])))
    log("mission placed: Priya %s, %d sets, %d points; stand-ins for: %s" % (priya is not None, n, len(WAY), ", ".join(sorted(MISSING)) or "nothing"))


def S_spot(label, name, verb, p, hold, half):
    return L.spot(label, name, verb, spot3(p), hold, half)


def spot_at(label, name, verb, p, hold, half):
    return L.spot(label, name, verb, p, hold, half)


def main():
    try:
        if "level" in os.environ.get("TD_BADAIR", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_BADAIR_NO_RUN") != "1":
    main()
