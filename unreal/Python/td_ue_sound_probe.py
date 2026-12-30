# THE DROP - is the descender sound playing, and how loud, while you rappel (Play, clipped in):
#   py "C:/THE_DROP/unreal/Python/td_ue_sound_probe.py" 5
# then hold E. Logs the rope speed and the descender sound's volume and pitch every 0.25 s.
import sys
import unreal

TAG = "[TD sound probe]"
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
rope = pawn.get_component_by_class(unreal.TDRopeComponent)
state = {"t": 0.0, "next": 0.0, "rows": [], "handle": None}


def sample(dt):
    state["t"] += dt
    if state["t"] >= state["next"]:
        state["next"] += 0.25
        audio = [a for a in unreal.GameplayStatics.get_player_pawn(world, 0).get_components_by_class(unreal.AudioComponent)]
        playing = [a for a in audio if a.is_playing()]
        desc = ", ".join("vol %.2f pitch %.2f" % (a.volume_multiplier, a.pitch_multiplier) for a in playing) or "silent"
        state["rows"].append("%.2fs %.2fm/s %s" % (state["t"], abs(rope.get_feed_speed()) / 100.0, desc))
    if state["t"] > SECONDS:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.log("%s clipped %s | %s" % (TAG, rope.is_clipped_in(), " | ".join(state["rows"])))


state["handle"] = unreal.register_slate_post_tick_callback(sample)
