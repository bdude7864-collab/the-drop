"""THE DROP - pictures of the things of mission 1.8 with td_ue_look.py, but with every texture loaded in full before the first one is taken (the editor without a window streams them in too
late for a thing seen from ten centimetres). Same settings through the environment as td_ue_look.py; saves nothing.

Two more settings stand things on the ground: TD_GROUND="SM_Cordon_Board:300,170,180;..." (name or path, x, y, yaw; the ground is looked for from above), and TD_GVIEWS, views as in TD_VIEWS whose
height counts from the ground under the first of them.
"""
import os

import unreal

os.environ.setdefault("TD_VIEWS", "")
for c in ("r.TextureStreaming 0", "r.Streaming.FullyLoadUsedTextures 1", "r.Streaming.PoolSize 6000"):
    unreal.SystemLibrary.execute_console_command(None, c)
_look = os.path.join(os.path.dirname(os.path.abspath(__file__)), "td_ue_look.py")
_ns = dict(globals(), __file__=_look)
exec(compile(open(_look, encoding="utf8").read(), _look, "exec"), _ns)


def ground(w, x, y):
    h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 260.0), unreal.Vector(x, y, -400.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h is not None else 0.0


def stand():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    first = None
    spots = []
    for put in [p for p in os.environ.get("TD_GROUND", "").split(";") if p]:
        path, n = put.split(":")
        x, y, yaw = (float(v) for v in n.split(","))
        spots.append((path if path.startswith("/") else "/Game/TheDrop/Props/Cordon/" + path, x, y, ground(w, x, y), yaw))
    for path, x, y, z, yaw in spots:
        first = z if first is None else first
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.static_mesh_component.set_static_mesh(unreal.EditorAssetLibrary.load_asset(path))
        unreal.log("[TD look] %s stands at %.1f %.1f %.1f" % (path.rsplit("/", 1)[-1], x, y, z))
    for v in [q for q in os.environ.get("TD_GVIEWS", "").split(";") if q]:
        name, nums = v.split(":")
        n = nums.split(",")
        n[2] = "%.2f" % (float(n[2]) + (first or 0.0))
        _ns["VIEWS"].append(name + ":" + ",".join(n))


try:
    stand()
except Exception as e:  # noqa: the pictures come all the same
    unreal.log_error("[TD look] FAILED: %s" % e)
