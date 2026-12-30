"""THE DROP - daylight for one person: a level of our own that streams L_HalloranCourt in, untouched, and stands Owen Carrick on its street, to see him in the game itself.

  q.ue("unreal/Python/td_ue_carrick_stage.py", tag="[TD stage]", who="carrick", level=True, env={"TD_AT": "4700,520,170"}, timeout=900)
  q.views([("carrick_face", (x, y, z, pitch, yaw, 0))], who="carrick", level="/Game/TheDrop/Dev/L_Dev_Carrick")

TD_AT: x, y and the way they look. TD_WHO: names out of td_ue_people.py that have a function of their own there (carrick,lyle): they stand side by side. TD_LOOP: Talk instead of Idle
for the first. Writes review/q/carrick_stage.json with where they stand and the cameras round each: face, face34, whole, side, back, hands, collar, nape, shoes, low. Nothing in it belongs to a mission.
"""
import json
import math
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_people as people  # noqa: E402

NIGHT = os.environ.get("TD_NIGHT", "0") == "1"                     # a second level of the same kind, in the dark, to see them by a head lamp
LEVEL = "/Game/TheDrop/Dev/L_Dev_Carrick" + ("Night" if NIGHT else "")
MOODS = {"carrick": ("CALM", 0.55, "RELIEVED", 0.45), "lyle": ("TIRED", 0.60, "WORRIED", 0.25), "priya": ("CALM", 0.40, "TIRED", 0.24)}
NAMES, TALL = {"carrick": "Owen Carrick", "lyle": "Peter Lyle", "priya": "Dr Priya Shah"}, {"lyle": 0.935, "priya": 0.890}
COURT = "/Game/TheDrop/Maps/L_HalloranCourt"
eas, eal = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EYE = 66.0                                                       # BugItGo puts his feet and body there, the camera is this much higher
X, Y, YAW = [float(v) for v in os.environ.get("TD_AT", "4700,520,170").split(",")]


def log(m):
    unreal.log("[TD stage] " + str(m))


def ground(w, x, y):
    h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 400), unreal.Vector(x, y, -400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return (t[4].z, t[9].get_name() if t[9] else None) if t and t[0] else (0.0, None)


def cameras(X, Y, z, tall):
    a = math.radians(YAW)
    f, r = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    out = {}
    for n, ahead, side, up, look, over in (("face", 62, -9, 172, 170, 0), ("face34", 52, 44, 173, 170, 0), ("whole", 250, -45, 150, 96, 0), ("side", 20, 255, 140, 96, 0), ("back", -245, 60, 150, 100, 0),
                                           ("hands", 78, -22, 118, 98, 14), ("collar", 46, 16, 158, 152, 0), ("nape", -58, 22, 172, 160, 0), ("shoes", 92, 30, 74, 8, 8), ("low", 150, -20, 70, 112, 0)):
        up, look = up * tall, look * tall
        x, y = X + f[0] * ahead + r[0] * side, Y + f[1] * ahead + r[1] * side
        dx, dy, dz = X + f[0] * over - x, Y + f[1] * over - y, look - up
        out[n] = [round(v, 2) for v in (x, y, z + up - EYE, math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx)), 0.0)]
    return out


try:
    if eal.does_asset_exist(LEVEL):
        les.load_level(LEVEL)
        for a in eas.get_all_level_actors():
            if a.get_outermost().get_name() == LEVEL:
                eas.destroy_actor(a)
    else:
        les.new_level(LEVEL)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if COURT not in [s.get_outermost().get_name() for s in unreal.EditorLevelUtils.get_levels(w)]:
        unreal.EditorLevelUtils.add_level_to_world(w, COURT, unreal.LevelStreamingAlwaysLoaded)
    les.set_current_level_by_name(LEVEL.rsplit("/", 1)[-1])
    out = {}
    side = (-math.sin(math.radians(YAW)), math.cos(math.radians(YAW)))
    for i, who in enumerate(os.environ.get("TD_WHO", "carrick").split(",")):
        x, y = X + side[0] * 330.0 * i, Y + side[1] * 330.0 * i      # so far apart that nobody stands in the other's side view
        z, on = ground(w, x, y)
        p = eas.spawn_actor_from_class(unreal.TDPerson, unreal.Vector(x, y, z + 90.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=YAW))
        for k, v in dict(getattr(people, who)(), person_name=NAMES.get(who, who), faces_player=False).items():
            p.set_editor_property(k, v)
        mood = p.get_editor_property("resting_mood")                # the faces suggested for the list UsualOf in TDHumanComponent.cpp
        for k, v in zip(("mood", "strength", "under", "under_strength"), MOODS.get(who, ())):
            mood.set_editor_property(k, getattr(unreal.TDMood, v) if isinstance(v, str) else v)
        p.set_editor_property("resting_mood", mood)
        if os.environ.get("TD_LOOP") and i == 0:
            p.set_editor_property("idle", eal.load_asset("/Game/TheDrop/Characters/%s/Kit/AS_TD_%s_%s" % (who.capitalize(), who.capitalize(), os.environ["TD_LOOP"])))
        out[who] = {"at": [x, y, z], "views": cameras(x, y, z, TALL.get(who, 1.0))}
        log("%s stands at %.0f %.0f %.1f on %s, level %s" % (who, x, y, z, on, p.get_outermost().get_name()))
    if NIGHT:
        eas.spawn_actor_from_class(unreal.TDNightLevel, unreal.Vector(X, Y, 200.0), unreal.Rotator())
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(X + 400 * math.cos(math.radians(YAW)), Y + 400 * math.sin(math.radians(YAW)), z + 100), unreal.Rotator(roll=0.0, pitch=0.0, yaw=YAW + 180.0))
    json.dump(out, open(os.path.join(people.ROOT, "review", "q", "carrick_stage.json"), "w"))
    log("saved %s" % les.save_current_level())
except Exception:
    unreal.log_error("[TD stage] FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
