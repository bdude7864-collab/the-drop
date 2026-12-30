"""THE DROP - mission 2.8, second place: L_M2_Cut, Camp 1 on the street of 2.2 once more, and the haul line that hangs down to it.

  q.ue("unreal/Python/td_ue_cut.py", tag="[TD cut]", who="lead", level=True, env={"TD_CUT": "level"}, timeout=1200)

TD_CUT: level (the default) saves L_M2_StreetBelow under the new name, takes 2.2's mission, its spots and its people out, and places this one; stand: only the mission's own things.
The street's frame D(s, q, up) is td_ue_cornershop's: s down the street from the end below the rope, q to the right, in metres. The mission stands at the foot of the line, turned like it.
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

C, E, B, D, V = S.C, S.E, S.B, S.D, S.V
eal, eas, les = S.eal, S.eas, S.les
TAG = "[TD cut]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_StreetBelow", "/Game/TheDrop/Maps/L_M2_Cut"
S.TAG = E.TAG = B.TAG = C.TAG = TAG
E.MARK = "TD_M28"
PLAY, THINGS = "Cut/Play", "Cut/Things"
P28 = "/Game/TheDrop/Props/Pool28/SM_Pool28_"
FOOT = (2.3, 0.0)                      # of the haul line: s, q. The parked car begins at s 3, the tarp at s 3.5


def log(m):
    unreal.log("%s %s" % (TAG, m))


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL) or not les.load_level(LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    gone = 0
    for a in eas.get_all_level_actors():
        kind = a.get_class().get_name()
        if kind in ("TDMissionBelow", "TDPerson", "TDMissionSpot", "PlayerStart") or a.get_actor_label().startswith(("Lost_", "Drop_", "Hold_")):
            eas.destroy_actor(a)
            gone += 1
    log("%d things of 2.2 out" % gone)


def stand():
    S.PLAY, S.THINGS = PLAY, THINGS
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()).startswith("Cut/") or a.get_class().get_name() == "TDPerson":      # everybody of 2.2 is out already, so whoever is here came with an earlier run
            eas.destroy_actor(a)
    along = C.DB["a"]
    yaw = math.degrees(math.atan2(along.y, along.x))
    foot, ground, up = S.ground(*FOOT), S.ground, S.up
    here = lambda x, y, cm=0.0: up(ground(FOOT[0] + x, FOOT[1] + y), cm)      # noqa: E731
    priya = S.person("Priya", "Priya", here(0.5, -1.9), yaw + 110.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
    box = S.thing(P28 + "SampleBox", "SampleBox", here(-0.7, -0.5), 30.0, ((S.CUBE, (0.40, 0.30, 0.16), 0.08, (150, 152, 150)),), collide=False)
    heap = S.thing(P28 + "RopeHeap", "RopeHeap", foot, 0.0, ((S.ROUND, (3.2, 3.2, 0.22), 0.11, (150, 140, 120)),), collide=False)
    burst = S.thing(P28 + "HaulBag", "HaulBag", here(0.5, 0.2), 35.0, ((S.CUBE, (0.45, 0.45, 0.9), 0.45, (120, 34, 28)),), collide=False)
    end = S.thing(P28 + "CutEnd", "CutEnd", here(0.9, -0.8, 24.0), 20.0, ((S.CUBE, (0.6, 0.011, 0.011), 0.0, (170, 160, 140)),), collide=False)
    for a in (box, heap, burst, end):
        if a is not None:
            for k in [a] + list(a.get_attached_actors()):
                k.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sp = dict(box_spot=S.spot("Box", "the box onto the line", "Hang", here(0.0, 0.0, 90.0), 1.0, (30.0, 30.0, 34.0)), pull_spot=S.spot("Pull", "the line", "Pull", here(0.0, 0.0, 150.0), 0.45, (16.0, 16.0, 40.0)),
              end_spot=S.spot("End", "the end of it", "Look at", here(0.9, -0.8, 30.0), 0.8, (36.0, 26.0, 20.0)))
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    rope = "/Game/TheDrop/Materials/M_TD_Rope"
    S.start("Start_28", here(-1.7, 0.5, 100.0), yaw, PLAY)
    m = E.put(unreal.TDMissionNotes, "Mission_28", foot, (0.0, 0.0, yaw), PLAY)
    # her doorway: the houses' side of the street, five metres on
    E.props(m, place=2, next_level="L_M2_Edge", priya=priya, her_stand=E.asset(kit + "Idle"), her_sit=E.asset(kit + "Sit"), rope_paint=eal.load_asset(rope) if eal.does_asset_exist(rope) else None, box=box, heap=heap, burst=burst, cut_end=end,
            her_shelter=V(5.7, -4.3, 0.0), **sp)
    log("mission placed: Priya %s, box %s, heap %s; stand-ins for: %s" % (priya is not None, box is not None, heap is not None, ", ".join(sorted(S.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_CUT", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        E.LEVEL = B.LEVEL = C.LEVEL = S.LEVEL = LEVEL
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_CUT_NO_RUN") != "1":
    main()
