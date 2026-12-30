"""THE DROP - the cutscene "Low Bank, 2:14 a.m." between the missions 1.1 and 1.2: its shots, and what happens when.

  q.ue("unreal/Python/td_ue_cutscene.py", tag="[TD cutscene]", who="lead")                                        into L_C_Collapse
  q.ue("unreal/Python/td_ue_cutscene.py", tag="[TD cutscene]", who="lead", env={"TD_CUT": "kitchen"})             the kitchen's two shots alone, into L_C_Test
  q.ue("unreal/Python/td_ue_cutscene.py", tag="[TD cutscene]", who="lead", env={"TD_CUT": "street"})              all but the kitchen, into L_C_Collapse

The level itself (street, road, roofs, night) comes from td_ue_collapse.py, the kitchen (L_C_Kitchen, streamed in far beside the city) from
td_ue_kitchen_set.py. This script adds the player of the cutscene (ATDCutscene, tag TD_CutActor), the tilting room (ATDCutRoom) and the streamed
kitchen, and nothing else; a new run replaces them. Times are seconds after the beginning of the named shot. To try something, change a number here,
run it again and look at it with TD_Cut or TD_Cut hold <seconds>.
"""
import os
import sys
import traceback
import types

import unreal

TAG, MARK = "[TD cutscene]", "TD_CutActor"
ONLY = os.environ.get("TD_CUT", "")
MAPS = "/Game/TheDrop/Maps/"
KITCHEN = MAPS + "L_C_Kitchen"
LEVEL = MAPS + ("L_C_Test" if ONLY == "kitchen" else "L_C_Collapse")
FAR = unreal.Vector(0.0, 0.0, 0.0) if ONLY == "kitchen" else unreal.Vector(-250000.0, 250000.0, 0.0)      # 3.5 km beside the city, where no lamp of it reaches
SOUND, AMB = "/Game/TheDrop/Audio/Cut/S_TD_Cut_", "/Game/TheDrop/Audio/"
LIGHTER = 0.0 if ONLY == "kitchen" else 0.9            # the rainy night of L_C_Collapse darkens every picture, the kitchen's too
V, eal = unreal.Vector, unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def struct(cls, **kw):
    s = cls()
    for k, v in kw.items():
        s.set_editor_property(k, v)
    return s


def key(t, at, look, fov=60.0, roll=0.0):
    return struct(unreal.TDCutKey, time=t, at=V(*at) if isinstance(at, tuple) else at, look_at=V(*look) if isinstance(look, tuple) else look, fov=fov, roll=roll)


def shot(name, seconds, keys, **kw):
    return struct(unreal.TDCutShot, name=name, seconds=seconds, keys=keys, **kw)


def cue(shot_, t, do, tag="", amount=1.0, seconds=0.0, where=(0, 0, 0), asset=None, text=""):
    a = eal.load_asset(asset) if asset else None
    if asset and a is None:
        unreal.log_warning("%s %s is missing" % (TAG, asset))
    return struct(unreal.TDCutCue, shot=shot_, time=t, do=getattr(unreal.TDCut, do), tag=tag, amount=amount, seconds=seconds, where=V(*where), asset=a, text=unreal.Text(text))


def camera(tag):
    """Where a camera that stands in the kitchen's level is, what it sees and how wide."""
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.CameraActor) and tag in [str(t) for t in a.tags]:
            at, rot = a.get_actor_location(), a.get_actor_rotation()
            return at, at + rot.get_forward_vector() * 100.0, a.camera_component.get_editor_property("field_of_view"), rot.get_forward_vector(), rot.get_right_vector()
    raise RuntimeError("no camera %s in the kitchen" % tag)


def kitchen():
    at, look, fov, fwd, right = camera("Cut_CamClose")
    shots = [shot("Glass", 6.2, [key(0.0, at - fwd * 4.0, look, fov), key(6.2, at + fwd * 2.5 + right * 1.2, look, fov)], hand=0.10, aperture=5.6, focus=57.0, exposure=LIGHTER)]
    at, look, fov, fwd, right = camera("Cut_CamWide")
    shots.append(shot("Tilt", 7.4, [key(0.0, at, look, fov), key(7.4, at + fwd * 8.0, look, fov)], hand=0.45, aperture=5.6, focus=300.0, fade_out=0.8, eye=0.02, room_share=0.62, exposure=0.4 * LIGHTER))
    g, t = "Glass", "Tilt"
    cues = [
        cue(g, 0.0, "SKY", amount=0.0), cue(t, 0.0, "SKY", amount=0.0),                              # the lamp over the table is all the light there is
        cue(g, 0.0, "SOUND", "Rain", 0.30, 0.6, asset=AMB + "Weather/S_TD_Rain_Under"),
        cue(g, 1.4, "ROOM_SHAKE", amount=0.10, seconds=1.2),
        cue(g, 1.2, "SOUND", "Rattle", 0.75, asset=SOUND + "Rattle"),
        cue(g, 0.9, "SOUND", "Roar", 0.55, 1.2, asset=AMB + "Graybridge/S_TD_GB_Rumble"),
        cue(g, 2.6, "SHOW", "Cut_Clock213", 0.0), cue(g, 2.6, "SHOW", "Cut_Clock214", 1.0),        # 2:14
        cue(g, 2.9, "ROOM_SHAKE", amount=0.45, seconds=2.3),
        cue(g, 5.2, "ROOM_SHAKE", amount=0.9, seconds=0.9),
        cue(g, 5.5, "JOLT", amount=0.16, seconds=0.9),
        # three drops: the crockery goes with the first two, the table and the cooker with the last; only then the light
        cue(t, 0.02, "ROOM_LOOSE"),
        cue(t, 0.45, "ROOM_TILT", amount=6.5, seconds=0.34, where=(1, 0, 0)),
        cue(t, 0.75, "JOLT", amount=0.75, seconds=1.1), cue(t, 0.74, "SOUND", "Bang", 0.8, asset=AMB + "Court/S_TD_Wood_Bang"),
        cue(t, 0.80, "SOUND", "Groan", 0.7, asset=AMB + "Court/S_TD_Block_Groan_01"),
        cue(t, 1.45, "ROOM_TILT", amount=12.5, seconds=0.75, where=(1, 0, 0)),
        cue(t, 1.3, "SOUND", "Scrape", 0.8, 0.2, asset=SOUND + "Scrape"),
        cue(t, 2.18, "JOLT", amount=0.6, seconds=0.9), cue(t, 2.16, "SOUND", "Bang", 0.6, asset=SOUND + "Cracks"),
        cue(t, 2.75, "ROOM_TILT", amount=18.0, seconds=0.95, where=(1, 0, 0)),
        cue(t, 3.68, "JOLT", amount=1.0, seconds=1.8), cue(t, 3.66, "SOUND", "Groan", 0.8, asset=AMB + "Court/S_TD_Block_Groan_02"),
        cue(t, 4.5, "GLOW", "Cut_Window", 0.0, 1.0), cue(t, 4.6, "LIGHTS", "Cut_Street", 0.0, 1.2),
        cue(t, 4.6, "ROOM_DARK", seconds=1.9), cue(t, 4.6, "SOUND", "Power", 0.65, asset=SOUND + "Power"),
        cue(t, 6.7, "HUSH", "Rain", seconds=0.6), cue(t, 6.7, "HUSH", "Rattle", seconds=0.5),
    ]
    if ONLY != "kitchen":
        cues += [cue("Road", 0.0, "SKY", amount=1.0), cue("Roofs", 0.0, "SKY", amount=1.0)]
    return shots, cues


def place(cls, at, label):
    a = eas.spawn_actor_from_class(cls, at, unreal.Rotator(0, 0, 0))
    if a.get_outermost().get_name() != LEVEL:
        eas.destroy_actor(a)
        raise RuntimeError("%s went into %s, not into this level" % (label, a.get_outermost().get_name()))
    a.set_actor_label(label)
    a.tags = [MARK]
    a.set_folder_path("Cutscene")
    return a


def run():
    if ONLY == "kitchen" and not eal.does_asset_exist(LEVEL):
        les.new_level(LEVEL)
    elif not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    old = [a for a in eas.get_all_level_actors() if MARK in [str(t) for t in a.tags]]
    if old:
        eas.destroy_actors(old)
    names = [l.get_outermost().get_name() for l in unreal.EditorLevelUtils.get_levels(world)]
    if ONLY != "street" and KITCHEN not in names:
        s = unreal.EditorLevelUtils.add_level_to_world_with_transform(world, KITCHEN, unreal.LevelStreamingAlwaysLoaded, unreal.Transform(FAR, unreal.Rotator(0, 0, 0), V(1, 1, 1)))
        log("the kitchen is streamed in: %s" % (s is not None))
    if not les.set_current_level_by_name(LEVEL.rsplit("/", 1)[-1]):
        log("could not make %s the current level by name" % LEVEL)
    shots, cues = kitchen() if ONLY != "street" else ([], [])
    if ONLY != "kitchen":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import td_cut_script as script                       # the whole film: unreal/Python/td_cut_script.py
        shots, cues = script.film(types.SimpleNamespace(**globals()), shots, cues)
    a = place(unreal.TDCutscene, V(0, 0, 200) + FAR, "TD_Cutscene")
    a.set_editor_property("shots", shots)
    a.set_editor_property("cues", cues)
    a.set_editor_property("not_there", [] if ONLY == "kitchen" else script.not_there())
    a.set_editor_property("then_open", "" if ONLY == "kitchen" else "L_M1_TheEdge")
    if ONLY == "street":
        log("%d shots, %.1f s, %d cues, no kitchen, saved %s" % (len(shots), sum(s.get_editor_property("seconds") for s in shots), len(cues), les.save_current_level()))
        return
    r = place(unreal.TDCutRoom, V(0, 0, 0) + FAR, "TD_CutRoom")
    r.set_editor_property("knocks", {k: eal.load_asset(SOUND + "Knock_" + k) for k in ("China", "Glass", "Metal", "Wood", "Soft")})
    r.set_editor_property("breaks", {k: eal.load_asset(SOUND + "Break_" + k) for k in ("China", "Glass")})
    if ONLY == "kitchen" and not [x for x in eas.get_all_level_actors() if isinstance(x, unreal.PlayerStart)]:
        p = place(unreal.PlayerStart, V(0, 900, 100), "PlayerStart")
        p.tags = []
    log("%d shots, %.1f s, %d cues, saved %s" % (len(shots), sum(s.get_editor_property("seconds") for s in shots), len(cues), les.save_current_level()))


try:
    run()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
