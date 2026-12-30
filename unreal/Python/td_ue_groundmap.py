"""THE DROP - how high the ground is in a level, as a map of numbers (cm under a height), with what lies there. For planning where somebody has to walk.

    TD_LEVEL=/Game/.. TD_FRAME=wx,wy,tx,ty,nx,ny TD_T=-8,2.5,0.25 TD_N=0.25,6.25,0.25 TD_Z=-5300,-5950 TD_SKIP=TD_Bus41
    TD_UP=1: the room over the ground there instead of its height (cm, 400 at most)
Prints @@MAP@@ rows (n along the rows, t across), heights in cm below the first of TD_Z; a dot where nothing is.
"""
import os

import unreal

env = os.environ.get
if env("TD_LEVEL"):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(env("TD_LEVEL"))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
f = [float(v) for v in env("TD_FRAME").split(",")]
t0, t1, ts = (float(v) for v in env("TD_T").split(","))
n0, n1, ns = (float(v) for v in env("TD_N").split(","))
za, zb = (float(v) for v in env("TD_Z").split(","))
skip = [a for a in eas.get_all_level_actors() if any(str(k) in env("TD_SKIP", "").split(",") for k in a.tags) or a.get_class().get_name() in ("TDRockfallZone", "TDMissionSpot", "TDHaulRig")]
names, rows = {}, []
n = n0
while n <= n1 + 1e-6:
    row, who, t = [], [], t0
    while t <= t1 + 1e-6:
        x, y = f[0] + 100 * (t * f[2] + n * f[4]), f[1] + 100 * (t * f[3] + n * f[5])
        h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, za), unreal.Vector(x, y, zb), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, skip, unreal.DrawDebugTrace.NONE, True)
        p = h.to_tuple() if h is not None else None
        if p is None or not p[0]:
            row.append("   .")
            who.append(".")
        else:
            if env("TD_UP"):
                u = unreal.SystemLibrary.line_trace_single(world, p[4] + unreal.Vector(0, 0, 8), p[4] + unreal.Vector(0, 0, 400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, skip, unreal.DrawDebugTrace.NONE, True)
                u = u.to_tuple() if u is not None else None
                row.append("%4d" % (400 if u is None or not u[0] else round(u[4].z - p[4].z)))
            else:
                row.append("%4d" % round(za - p[4].z))
            lab = p[9].get_actor_label() if p[9] is not None else "?"
            who.append(names.setdefault(lab, chr(97 + len(names) % 26)))
        t += ts
    rows.append("n%5.2f %s  %s" % (n, "".join(row), "".join(who)))
    n += ns
unreal.log("@@MAP@@ t from %.2f to %.2f in steps of %.2f; cm under %d" % (t0, t1, ts, za))
for r in rows:
    unreal.log("@@MAP@@ " + r)
unreal.log("@@MAP@@ " + ", ".join("%s %s" % (v, k) for k, v in names.items()))
unreal.SystemLibrary.quit_editor()
