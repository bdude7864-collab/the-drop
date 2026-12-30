"""THE DROP - mission 4.6, second place and the end: L_M4_Daylight, the edge of 1.8 in March.

  q.ue("unreal/Python/td_ue_day_edge.py", tag="[TD day edge]", who="lead", level=True, env={"TD_DAY": "level"}, timeout=1200)

TD_DAY: level (the default) saves L_M1_Cordon under the new name, takes 1.8's mission out and puts this one in; stand: only this mission's things, again; light: only the light. Places are metres in
the frame of td_ue_up_edge.py: the middle of the lip is the origin, x goes out into the hole. What stands there in only one of the three endings is in lists of its own, the mission shows them.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_UP_NO_RUN"] = "1"
import td_ue_up_edge as U  # noqa: E402

K, S, C, E, B, V, R = U.K, U.S, U.C, U.E, U.B, U.V, U.R
eal, eas, les = U.eal, U.eas, U.les
TAG = "[TD day edge]"
LEVEL = "/Game/TheDrop/Maps/L_M4_Daylight"
for M in (E, K, B, S, C, S.B, U):
    M.TAG = TAG
    M.LEVEL = LEVEL
E.MARK = "TD_M46"
S.PLAY = PLAY = "Day/Play"
S.THINGS = U.THINGS = THINGS = "Day/Things"
S.LIGHTS = LIGHTS = "Day/Lights"
at, on, ground, there, YAW, CHARS, P, MISSING = U.at, U.on, U.ground, U.there, U.YAW, U.CHARS, U.P, U.MISSING
# A morning in March after a dry week: high thin cloud, a sun that is worth something, and one can see to the other side.
LOOK = dict(sun_at=-58.0, sun_up=34.0, lux=7.5, kelvin=5600.0, wide=1.6, shafts=0.5, sky=2.6, sky_colour=(226, 236, 255), sky_mist=0.3, fog=0.012, fog_falloff=0.08, mist=0.55, glow=0.9, opaque=0.6, rain=0.0, wetness=0.10, puddles=0.08, gloom=0.12,
            bias=0.0, ev_min=-1.0, ev_max=12.0, slope=0.88)


def log(m):
    unreal.log("%s %s" % (TAG, m))


U.log = log


def comes(label, who, base, x, y, yaw, name, **kw):
    a = U.comes(label, who, base, x, y, yaw, name, **kw)
    if a is not None:
        a.set_folder_path("Day/People")
    return a


def far_wall():
    """The other side, as he sees it from the lamp: where it is, and which way it faces."""
    hits = []
    for z in (-14.0, -20.0, -26.0):
        for y in (-12.0, 0.0, 12.0):
            p, n = K.hit(at(9.0, 0.35 * y, z), at(400.0, 6.0 * y, z))
            if p is not None:
                hits.append(((p.x - U.O[0]) * U.OUT[0] / 100.0 + (p.y - U.O[1]) * U.OUT[1] / 100.0, p, n))
    if not hits:
        return None
    hits.sort(key=lambda h: h[0])
    far, p, n = hits[len(hits) // 2]
    log("the other side is %.0f m away" % far)
    look = V(-U.OUT[0], -U.OUT[1], 0.0)
    q = at(far, 0.0, -40.0)
    return unreal.Transform(location=V(q[0], q[1], q[2]), rotation=unreal.MathLibrary.make_rot_from_x(look), scale=V(1.0, 1.0, 1.0))


def stand():
    for a in [a for a in eas.get_all_level_actors() if E.mine(a)]:
        if str(a.get_folder_path()).startswith("Day/"):
            eas.destroy_actor(a)
    U.settle()                                                        # the same place as in 4.5
    every = [a for a in eas.get_all_level_actors() if E.mine(a)]
    folk = {a.get_actor_label(): a for a in every if isinstance(a, unreal.TDPerson)}
    only = {"charged": [], "sued": [], "delayed": [], "not_delayed": []}
    # the lamp of the first night
    lx, ly = -0.35, -0.62
    lantern = C.piece(S.CAMP + "Lantern", "Edge_Lantern", at(lx, ly, ground(lx, ly) + 0.62), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)
    U.lantern_post(lx, ly)
    lamp = E.put(unreal.PointLight, "Edge_Lantern_Light", at(lx, ly, ground(lx, ly) + 0.74), (0.0, 0.0, 0.0), LIGHTS)
    c = lamp.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=38.0, use_temperature=True, temperature=2700.0, attenuation_radius=1600.0, source_radius=3.0, cast_shadows=True, volumetric_scattering_intensity=1.0).items():
        c.set_editor_property(k, v)

    def spot(label, name, verb, place, hold, half):
        a = E.put(unreal.TDMissionSpot, "Spot_" + label, place, (0.0, 0.0, YAW), PLAY)
        E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half))
        return a
    lamp_spot = spot("Lamp", "the lamp", "Switch off", at(lx, ly, ground(lx, ly) + 0.74), 0.6, (16.0, 16.0, 22.0))

    # the first bolt, in the concrete that is left of the kerb; its number hangs on it
    bx, by = -0.62, 0.35
    bolt = C.piece(P + "River27/SM_River27_Bolt", "Bolt_One", at(bx, by, ground(bx, by) + 0.01), R(roll=0.0, pitch=90.0, yaw=YAW), THINGS, collide=False, loose=True)
    bolt.set_editor_property("tags", list(bolt.get_editor_property("tags")) + ["TD_Anchor"])
    if there(P + "River27/SM_River27_Tag"):
        tag = C.piece(P + "River27/SM_River27_Tag", "Bolt_One_Tag", at(bx + 0.03, by + 0.05, ground(bx, by) + 0.012), R(roll=90.0, pitch=0.0, yaw=YAW + 80.0), THINGS, collide=False, loose=True)
        tag.static_mesh_component.set_default_custom_primitive_data_float(0, 1.0)
        tag.attach_to_actor(bolt, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    bolt_spot = spot("Bolt", "number one", "Drill and set", at(bx, by, ground(bx, by) + 0.05), 4.0, (24.0, 24.0, 12.0))

    # who is there, and when
    # on a rope she wears a harness over the same clothes
    E.OUTFIT["Lena"] = dict(kit=CHARS + "Lena/" + "Kit/SKM_Lena_Kit_Rope") if eal.does_asset_exist(CHARS + "Lena/" + "Kit/SKM_Lena_Kit_Rope") else {}
    lena = S.person("Lena", "Lena", on(-1.05, 0.95), YAW + 160.0, "Dr Lena Ward")
    if lena is not None:
        S.helmet(lena)
        E.props(lena, hidden_under_helmet=["Hair"], faces_player=True)
        lena.set_folder_path("Day/People")
    theo_kit = next((k for k in (CHARS + "Theo/Kit/SKM_TheoCrypt_Kit", CHARS + "Theo/Kit/SKM_Theo_Kit") if there(k)), None)
    people = [comes("Theo", "Theo", "Theo", -3.3, 2.0, -20.0, "Theo", kit=theo_kit, idle=CHARS + "Theo/Kit/AS_TD_Theo_Crutches"), U.puts(folk.get("Moss"), -2.45, -1.52, 12.0), U.puts(folk.get("Captain"), -4.6, 3.6, -14.0),
              comes("Priya", "Priya", "Priya", -4.38, 0.70, -8.0, "Dr Priya Shah", helmet=there(CHARS + "Priya/Kit/SM_Priya_Glasses")), comes("Ana", "Ana", "Ana", -8.2, -3.4, 10.0, "Ana"), comes("Okafor", "Okafor", "Okafor", -6.8, -4.4, 20.0, "Mr Okafor")]
    for n in ("Crew_Pump", "Crew_Cordon"):
        if folk.get(n) is not None:
            eas.destroy_actor(folk[n])
    only["not_delayed"] += [a for a in people if a is not None]
    # Carrick's fence: where it became official it is gone
    only["not_charged"] = [a for a in every if str(a.get_folder_path()).startswith("Cordon/Hoarding")]
    if there(P + "Day46/SM_Day46_Board"):
        only["charged"].append(C.piece(P + "Day46/SM_Day46_Board", "Board", on(-5.2, -2.7), R(roll=0.0, pitch=0.0, yaw=YAW + 200.0), THINGS, collide=True, loose=True))
    else:
        MISSING.add("SM_Day46_Board")

    # and the last picture: the lamp on the left, the dark, and the other side
    view = E.put(unreal.CameraActor, "LastView", at(-1.55, -1.75, ground(-1.55, -1.75) + 0.96), (0.0, -11.8, YAW + 5.0), PLAY)
    cam = view.get_editor_property("camera_component")
    cam.set_editor_property("field_of_view", 57.0)
    cam.set_editor_property("constrain_aspect_ratio", False)
    star = C.piece("/Engine/BasicShapes/Sphere", "HerLamp", at(0.5, 0.0, -30.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.05, 0.05, 0.05), mats={0: E.glow_material("M_Edge_HeadLamp", (236, 242, 255), 400.0)}, collide=False, loose=True)
    star.static_mesh_component.set_cast_shadow(False)
    m = E.put(unreal.TDMissionDaylight, "Mission_46", at(0.0, 0.0, 0.0), (0.0, 0.0, YAW), PLAY)
    by_label = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    moon = E.put(unreal.DirectionalLight, "Moon", at(0.0, 0.0, 30.0), (0.0, -34.0, YAW + 27.0), LIGHTS)
    mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
    mc.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=0.16, use_temperature=True, temperature=9200.0, atmosphere_sun_light=False, cast_shadows=True, light_source_angle=0.6, indirect_lighting_intensity=1.0, volumetric_scattering_intensity=0.3).items():
        mc.set_editor_property(k, v)
    E.props(m, night_sky=[moon])
    E.props(m, edge=True, bolt_spot=bolt_spot, first_bolt=bolt, lamp_spot=lamp_spot, anchor_lamp=lamp, star=star, last_view=view, only_charged=only["charged"], not_delayed=only["not_delayed"],
            only_sued=[], only_delayed=[], day=[by_label[n] for n in ("MorningSun", "MorningSky", "MorningAir", "MorningFog") if n in by_label], not_charged=only["not_charged"], small_light=E.glow_material("M_Day46_Small", (150, 255, 214), 30.0))
    wall = far_wall()
    if wall is not None:
        E.props(m, far_wall=wall)
    for k, a in dict(lena=lena, loop_goes=U.first(CHARS + "Lena/Kit/AS_TD_Lena_Hangs", CHARS + "Rigger/Kit/AS_TD_Rigger_Hang")).items():
        if a is not None:
            E.props(m, **{k: a})
    # inside the fence, behind the people, with all of it before him
    q = on(-6.3, -0.3)
    E.put(unreal.PlayerStart, "Start_46", (q[0], q[1], q[2] + 100.0), (0.0, 0.0, YAW + 3.0), PLAY)
    log("mission placed: Lena %s, %d people, %d pieces of the fence, wall %s, %d of the day; stand-ins for: %s" % ("there" if lena else "missing", len(only["not_delayed"]), len(only["not_charged"]), "there" if wall else "missing",
                                                                                                              len([n for n in ("MorningSun", "MorningSky", "MorningAir", "MorningFog") if n in by_label]), ", ".join(sorted(MISSING)) or "nothing"))


def main():
    what = os.environ.get("TD_DAY", "level").split(",")
    try:
        if "level" in what:
            U.LEVEL = LEVEL
            U.level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        if "level" in what or "light" in what:
            K.morning(LOOK)
        if "level" in what or "stand" in what:
            stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_DAY_NO_RUN") != "1":
    main()
