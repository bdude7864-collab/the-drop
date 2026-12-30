"""THE DROP - mission 3.7 "The Story Breaks", second place: L_M3_Stall, the road before Carrick's hoarding at six in the evening, with Mr Okafor's stall and a small telly on three crates.

  q.ue("unreal/Python/td_ue_stall37.py", tag="[TD stall37]", who="lead", level=True, env={"TD_STALL": "level"}, timeout=1200)

TD_STALL: level (the default) makes the level out of the functions of 1.2 (night, rain, the lamps that still burn) and 1.8 (hoarding, stall, flowers) and places everything; stand: only what stands
in it; studio: two people more, before the hoarding with a light on each, so that the pictures for the telly can be taken there (stand once more afterwards: they are gone then).
The city itself streams in, as in all missions above ground. Places are cm of the world, +y is south; the mission's own frame is metres from TELLY, x along the road to the hoarding.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_CORDON_NO_RUN"] = "1"
os.environ["TD_EDGE_NO_RUN"] = "1"
os.environ["TD_STORY37_NO_RUN"] = "1"
import td_ue_story37 as T  # noqa: E402
import td_ue_cordon as C  # noqa: E402
import td_ue_people as P  # noqa: E402

E, S, V, eal, eas, les = C.E, T.S, unreal.Vector, C.eal, C.eas, C.les
TAG = "[TD stall37]"
E.TAG = C.TAG = C.F.TAG = C.H.TAG = C.B.TAG = S.TAG = T.TAG = TAG
E.MARK = "TD_M37S"
E.LEVEL = C.B.LEVEL = C.LEVEL = S.LEVEL = T.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M3_Stall"
NEW, TV = "/Game/TheDrop/Props/Story37/SM_Story37_", "/Game/TheDrop/Props/Story37/Textures/T_Story37_Tv_"
CHARS = "/Game/TheDrop/Characters/"
PLAY, WHO, THINGS, LIGHTS = "Stall/Play", "Stall/People", "Stall/Things", "Stall/Lights"
TABLE, TELLY = (3150.0, 498.0), (3150.0, 604.0)
START = (2440.0, 720.0)
SCREEN_UP = 99.0 + 20.6                 # three crates of 33, and half of the telly
MISSING = set()
# who stops at the stall: which mesh, how far from the telly and at how many degrees (0: straight before it, + to the south), mirrored or not. The first three have been there before him.
CROWD = [("A", 1.75, 34.0, 1), ("B", 2.1, -40.0, 1), ("C", 2.9, 54.0, 1), ("D", 3.0, -22.0, 1), ("C", 3.3, -52.0, -1), ("B", 3.2, 24.0, -1), ("A", 3.7, 4.0, -1), ("D", 4.0, 41.0, -1),
         ("C", 3.9, -36.0, 1), ("B", 4.5, 27.0, 1), ("A", 4.5, -12.0, 1), ("C", 4.7, 59.0, -1), ("D", 5.0, -46.0, 1), ("B", 5.0, 14.0, -1), ("A", 5.2, -27.0, -1), ("C", 5.5, 47.0, 1),
         ("B", 5.6, 34.0, 1), ("D", 5.8, -3.0, -1), ("A", 6.0, -57.0, 1), ("C", 6.1, 21.0, -1), ("B", 6.2, -37.0, -1), ("A", 6.4, 56.0, 1), ("D", 6.7, -16.0, 1), ("C", 6.8, 9.0, 1),
         ("B", 7.0, -48.0, 1), ("A", 7.1, 44.0, -1), ("C", 7.3, 29.0, -1), ("B", 7.5, -28.0, -1)]
# the lamps round the hole, as far as they can be seen from here over the hoarding: where the mast stands and where its lamp looks
MASTS = [((5500.0, 190.0), (7000.0, -1700.0, -900.0)), ((6150.0, 250.0), (7100.0, -1500.0, -800.0)), ((5800.0, 960.0), (7600.0, -2100.0, -1200.0)),
         ((6950.0, 340.0), (3500.0, 520.0, 100.0)), ((7650.0, 380.0), (3700.0, 700.0, 300.0)), ((9150.0, 420.0), (4300.0, 640.0, 400.0))]
PICTURES = ("Before", "Evening", "Notebook", "Slate", "Gauge", "Bolt", "Core", "Paper", "Rope", "Film", "Report", "Names", "FacePriya", "FaceRuiz", "FaceLena", "FaceTheo", "FaceEli", "Live")


def log(m):
    unreal.log("%s %s" % (TAG, m))


def ground(p):
    return E.GROUND.z(p[0], p[1])


def there(path):
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    MISSING.add(path.rsplit("/", 1)[-1])
    return None


def prop(name, label, p, yaw=0.0, up=0.0, collide=True, folder=THINGS, path=None):
    """One of this mission's things on the ground (or so many cm over it), or nothing as long as it does not exist."""
    path = path or NEW + name
    if there(path) is None:
        return None
    return E.mesh(path, label, (p[0], p[1], ground(p) + up), yaw, folder, collide=collide)


def one(label, who, p, yaw, name, sits=False, **kw):
    a = S.person(label, who, (p[0], p[1], ground(p)), yaw, name)
    if a is None:
        MISSING.add(who)
        return None
    a.set_folder_path(WHO)
    E.props(a, sits=sits, **kw)
    if sits:
        a.set_actor_location(V(p[0], p[1], ground(p) + 62.0), False, False)
    return a


def to_telly(p):
    return math.degrees(math.atan2(TELLY[1] - p[1], TELLY[0] - p[0]))


def around(far, deg):
    """So many metres from the telly, on the side to which it looks."""
    a = math.radians(180.0 - deg)
    return TELLY[0] + 100.0 * far * math.cos(a), TELLY[1] + 100.0 * far * math.sin(a)


def the_stall():
    C.SWING = 0.0                                                         # the gate is shut
    C.hoarding()
    for k, fx in (("A", 3440.0), ("B", 3092.0), ("C", 2744.0)):           # what people have left, and a month later there is more of it
        p = (fx, C.FENCE_Y, ground((fx, C.FENCE_Y)))
        C.drawn("SM_Cordon_Fence", "Fence_" + k, p, (0.0, 1.0), THINGS)
        C.drawn("SM_Cordon_Flowers_" + k, "Flowers_" + k, p, (0.0, 1.0), THINGS, collide=False)
    C.drawn("SM_Cordon_Stall", "Stall", (TABLE[0], TABLE[1], ground(TABLE)), (-1.0, 0.0), THINGS)
    crate = "/Game/TheDrop/Environment/Shop/Meshes/SM_Shop_Crate"
    for i in range(3):
        prop("", "Telly_Crate_%d" % (i + 1), TELLY, (3.0, -4.0, 1.5)[i], 33.0 * i, path=crate)
    telly = prop("Telly", "Telly", TELLY, 176.0, 99.0)
    if telly is not None:
        telly.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        telly.set_actor_scale3d(V(1.25, 1.25, 1.25))                      # a set for a small living room, not one for a kitchen shelf
    awning = prop("Awning", "Awning", (3150.0, 530.0), 180.0)
    if awning is not None:
        awning.static_mesh_component.set_default_custom_primitive_data_float(0, 5000.0)      # the glass of its bulb
    # SM_Story37_AwningDrip stays out: its drops are as long as a hand and shine
    # he has moved the cabbages: they lie in the crates to the right of the telly, and what else there is in winter to the left of the table
    for i, (p, n) in enumerate((((3152.0, 656.0), 2), ((3098.0, 664.0), 1), ((3104.0, 398.0), 1), ((3152.0, 396.0), 2))):
        for k in range(n):
            prop("", "Veg_Stand_%d%d" % (i, k), p, (2.0, -5.0, 86.0, 93.0)[i] + 3.0 * k, 33.0 * k, path=crate)
    for name, label, p, yaw, up in (("Veg_Savoy", "Savoy_1", (3143.0, 648.0), 20.0, 58.0), ("Veg_Savoy", "Savoy_2", (3164.0, 664.0), 215.0, 59.0), ("Veg_White", "White_1", (3089.0, 655.0), 0.0, 25.0),
                                    ("Veg_White", "White_2", (3107.0, 672.0), 130.0, 26.0), ("Veg_White", "White_3", (3100.0, 661.0), 250.0, 41.0), ("Veg_Red", "Red_1", (3086.0, 676.0), 75.0, 27.0),
                                    ("Veg_Leaves", "Leaves", (3066.0, 648.0), 12.0, 0.4), ("Veg_Crate", "Leeks", (3104.0, 398.0), 178.0, 33.0), ("Veg_Oranges", "Oranges", (3152.0, 396.0), 183.0, 66.0),
                                    ("Veg_Card_Cabbage", "Card_1", (3090.0, 664.0), 172.0, 38.0), ("Veg_Card_Leeks", "Card_2", (3110.0, 384.0), 186.0, 47.0), ("Veg_Card_Oranges", "Card_3", (3146.0, 404.0), 176.0, 77.0)):
        prop(name, label, p, yaw, up, collide=False)
    prop("List", "List", (3634.0, 770.0), 180.0, collide=False)
    prop("ListJars", "ListJars", (3634.0, 770.0), 180.0, collide=False)
    # ---- light: the bulb over the stall, what the telly throws on the faces, candles
    z = ground(TELLY)
    E.light(unreal.PointLight, "Stall_Bulb", (3125.0, 530.0, z + 191.0), (0.0, 0.0, 0.0), 20.0, (255, 196, 128), 1500.0, LIGHTS, size=3.0, haze=1.0)
    lit = E.light(unreal.SpotLight, "Telly_Light", (TELLY[0] - 19.0, TELLY[1], z + SCREEN_UP), (0.0, 0.0, 176.0), 15.0, (188, 212, 255), 1400.0, LIGHTS, outer=78.0, inner=30.0, size=13.0, haze=1.0)
    for i, y in enumerate((742.0, 800.0)):
        E.light(unreal.PointLight, "List_Candle_%d" % (i + 1), (3612.0, y, ground((3612.0, y)) + 22.0), (0.0, 0.0, 0.0), 1.6, (255, 148, 60), 420.0, LIGHTS, size=1.0, shadows=False, haze=0.6)
    return telly, lit


def people():
    who = {}
    sit = CHARS + "Gareth/Kit/AS_TD_Gareth_Idle"
    E.OUTFIT["Lena"] = E.OUTFIT.get("Lena") or dict(kit=CHARS + "Lena/Kit/SKM_Lena_Kit", idle=CHARS + "Lena/Kit/AS_TD_Lena_Idle")
    crypt = CHARS + "Theo/Kit/SKM_TheoCrypt_Kit"
    for s in (CHARS + "Theo/Kit/AS_TD_Theo_Sit", CHARS + "Hana/Kit/AS_TD_Hana_Sit", sit):
        if eal.does_asset_exist(s):
            sit = s
            break
    if eal.does_asset_exist(crypt):
        E.OUTFIT["Theo"] = dict(kit=crypt, idle=sit)
    chair = (3018.0, 716.0)
    turn = to_telly(chair)
    E.mesh("/Game/TheDrop/Props/Home/Meshes/SM_Home_Chair_B", "Theo_Chair", (chair[0], chair[1], ground(chair)), turn, THINGS)
    who["Theo"] = one("Theo", "Theo", chair, turn, "Theo Mercer", sits=True, faces_player=False)
    for label, p, name in (("Priya", (3058.0, 428.0), "Dr Priya Shah"), ("Lena", (2925.0, 748.0), "Dr Lena Ward"), ("Ruiz", (2880.0, 462.0), "Ruiz")):
        who[label] = one(label, label, p, to_telly(p), name)
    ox, oy = TABLE[0] + 74.0, TABLE[1] - 10.0
    a = E.put(unreal.TDPerson, "MrOkafor", (ox, oy, ground((ox, oy)) + 62.0), (0.0, 0.0, 180.0), WHO)
    E.props(a, person_name="Mr Okafor", sits=True, faces_player=False)
    E.props(a, **P.okafor())
    a.set_actor_location(V(ox, oy, ground((ox, oy)) + 62.0), False, False)
    for i in range(2):
        E.mesh("/Game/TheDrop/Environment/Shop/Meshes/SM_Shop_Crate", "Okafor_Crate_%d" % (i + 1), (ox, oy, ground((ox, oy)) + 33.0 * i), 4.0 + 7.0 * i, THINGS)
    who["Okafor"] = a
    return who


def crowd():
    """Still people, one mesh each. The same mesh comes back mirrored, a little larger or smaller and in another coat."""
    out = []
    for i, (kind, far, deg, side) in enumerate(CROWD):
        path = "/Game/TheDrop/Props/Story37/People/SM_Story37_Person_" + kind
        if there(path) is None:
            continue
        p = around(far, deg)
        a = E.mesh(path, "Watcher_%02d_%s" % (i + 1, kind), (p[0], p[1], ground(p)), to_telly(p) + (-9.0, 6.0, 12.0, -4.0, 0.0)[i % 5], "Stall/Crowd", collide=False)
        k = 1.0 + 0.04 * ((i * 7) % 5 - 2) / 2.0
        a.set_actor_scale3d(V(k, k * side, k))
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k2, v2 in (("cast_shadow", i < 6), ("affect_dynamic_indirect_lighting", False), ("affect_distance_field_lighting", False), ("visible_in_ray_tracing", False),
                       ("shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.RIGID)):      # that they breathe is not to be seen in a shadow
            c.set_editor_property(k2, v2)
        c.set_default_custom_primitive_data_float(0, (0.0, 0.07, 0.0, 0.56, -0.05)[i % 5] if i > 3 else 0.0)
        c.set_default_custom_primitive_data_float(1, (-0.2, -0.5, 0.0, -0.65)[i % 4] if i > 3 else -0.15)
        out.append(a)
    return out


def rim():
    """The masts are dark until his answer has been given: every one has a lamp of its own, and its glass is lit by custom primitive data 0."""
    lamps, masts = [], []
    old = "/Game/TheDrop/Props/Rescue/SM_Rescue_LightTower"
    for i, (p, to) in enumerate(MASTS):
        z = E.ground(*p) if hasattr(E, "ground") else ground(p)
        z = z if z is not None else ground(p)
        turn = E.aim((p[0], p[1], z + 850.0), to)
        path = NEW + "Mast" if eal.does_asset_exist(NEW + "Mast") else old
        high = 863.0 if path != old else 716.0
        m = E.mesh(path, "Rim_Mast_%d" % (i + 1), (p[0], p[1], z), turn[2], "Stall/Rim")
        if path == old:
            MISSING.add("SM_Story37_Mast")
        a = math.radians(turn[2])
        lamp = E.light(unreal.SpotLight, "Rim_Lamp_%d" % (i + 1), (p[0] + 40.0 * math.cos(a), p[1] + 40.0 * math.sin(a), z + high), turn, 9000.0 if i < 3 else 6500.0, E.FLOOD, 9000.0, "Stall/Rim",
                       outer=44.0, inner=20.0, size=30.0, haze=1.3, shadows=False)
        lamps.append(lamp)
        masts.append(m)
    return lamps, masts


def stand():
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    eas.destroy_actors([a for a in eas.get_all_level_actors() if E.mine(a) and (str(a.get_folder_path()).startswith(("Stall/", "Cordon/", "Below/", "Door/")))])
    x, y = START
    E.put(unreal.PlayerStart, "Start_Stall", (x, y, ground(START) + 98.0), (0.0, 0.0, -9.0), PLAY)
    n = E.put(unreal.TDNightLevel, "TD_Night", (3150.0, 560.0, 300.0), folder=PLAY)
    E.props(n, hide_meshes=[unreal.Name(k) for k in E.NOT_YET], rain=0.55, wetness=0.95, puddles=0.8)
    rope = E.put(unreal.TDRopeTestHarness, "TD_Rope", (3300.0, 560.0, 300.0), folder=PLAY)
    rope.set_editor_property("show_readout", False)
    telly, lit = the_stall()
    # shadows are a quarter of the picture's time here: the bulb and the nearest street lamp keep theirs
    for x in eas.get_all_level_actors():
        if E.mine(x) and x.get_actor_label() in ("Sodium_2", "Sodium_3", "Telly_Light"):
            x.get_component_by_class(unreal.LightComponent).set_editor_property("cast_shadows", False)
    who = people()
    watch = crowd()
    lamps, masts = rim()
    m = E.put(unreal.TDMissionNews, "Mission_37_Stall", (TELLY[0], TELLY[1], ground(TELLY)), (0.0, 0.0, 0.0), PLAY)
    shows = {k: there(TV + k) for k in PICTURES}
    E.props(m, street=True, people=[a for a in who.values() if a is not None], telly=telly, screen_slot=unreal.Name("Screen"), pictures={unreal.Name(k): t for k, t in shows.items() if t is not None}, telly_light=lit,
            watchers=watch, rim_lamps=lamps, rim_masts=[a for a in masts if a is not None], stall_at=V(-0.98, 0.04, 0.0), rim_at=V(29.0, -2.6, 6.8))
    log("placed: %s; %d stop and look; %d lamps on the rim; not there yet: %s" % (", ".join(sorted(k for k, a in who.items() if a is not None)), len(watch), len(lamps), ", ".join(sorted(MISSING)) or "nothing"))


def studio():
    """Hana with her microphone and Carrick, before the hoarding in the rain, for the pictures on the telly. TD_Close <name> puts the camera before them."""
    hana = CHARS + "Hana/Kit/"
    E.OUTFIT["Hana"] = dict(kit=hana + "SKM_Hana_Kit", idle=hana + "AS_TD_Hana_Mic")
    boss = CHARS + "Carrick/Kit/"
    E.OUTFIT["Carrick"] = dict(kit=boss + "SKM_Carrick_Kit", idle=boss + "AS_TD_Carrick_Idle", helmet=boss + "SM_Carrick_Hat")
    E.OUTFIT["Eli"] = dict(kit=CHARS + "Eli/Kit/SKM_Eli_Kit", idle=CHARS + "Lena/Kit/AS_TD_Lena_Idle")
    for i, (who, y, name) in enumerate((("Hana", 860.0, "Hana Lee"), ("Carrick", 1010.0, "Owen Carrick"), ("Eli", 140.0, "Eli"))):
        p = (3560.0, y)
        a = one(who, who, p, 180.0, name, faces_player=False)
        if a is None:
            continue
        for k, (dx, dy, up, cd, col) in enumerate(((-190.0, -95.0, 215.0, 95.0, (255, 244, 230)), (-120.0, 130.0, 190.0, 16.0, (150, 180, 255)))):
            at = (p[0] + dx, p[1] + dy, ground(p) + up)
            E.light(unreal.SpotLight, "Studio_%s_%d" % (who, k), at, E.aim(at, (p[0], p[1], ground(p) + 158.0)), cd, col, 900.0, LIGHTS, outer=34.0, inner=16.0, size=9.0, haze=0.6)
    hers = {k: v for k, v in (("M_Hana_Cup", "M_Hana_Nothing"), ("M_Hana_Mic", "MI_Hana_Things"), ("M_Hana_MicSign", "MI_Hana_Sign")) if eal.does_asset_exist(hana + v)}
    for a in eas.get_all_level_actors():
        if E.mine(a) and a.get_actor_label() == "Hana":
            E.props(a, kit_paint={unreal.Name(k): eal.load_asset(hana + v) for k, v in hers.items()})
            log("Hana holds her microphone: %s" % ", ".join(sorted(hers)))
    log("the studio stands")


def main():
    what = os.environ.get("TD_STALL", "level").split(",")
    try:
        if "level" in what:
            E.open_level()
            E.night(E.glow_material("M_Edge_Sodium", E.SODIUM, 40.0))
            log("the night stands; saved %s" % les.save_current_level())
        stand()
        if "studio" in what:
            studio()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_STALL_NO_RUN") != "1":
    main()
