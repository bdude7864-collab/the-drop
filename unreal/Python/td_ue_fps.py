# THE DROP - frame time during Play (a quick performance check of whatever the camera sees):
#   py "C:/THE_DROP/unreal/Python/td_ue_fps.py" 6
# Logs the average and the slowest 5 % of frames after the given seconds. PIE runs inside the editor, so a packaged
# build will be faster; compare runs against each other, not against a target.
import sys
import unreal

TAG = "[TD fps]"
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0
state = {"t": 0.0, "dts": [], "handle": None}


def sample(dt):
    state["t"] += dt
    if state["t"] > 0.5:   # skip the hitch of starting
        state["dts"].append(dt)
    if state["t"] > SECONDS + 0.5:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        d = sorted(state["dts"])
        avg = sum(d) / len(d)
        p95 = d[int(len(d) * 0.95) - 1]
        unreal.log("%s %d frames: average %.1f ms (%.0f fps), slowest 5 %% %.1f ms (%.0f fps)"
                   % (TAG, len(d), avg * 1000, 1.0 / avg, p95 * 1000, 1.0 / p95))


state["handle"] = unreal.register_slate_post_tick_callback(sample)
