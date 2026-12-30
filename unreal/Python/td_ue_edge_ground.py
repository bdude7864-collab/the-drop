"""THE DROP - the height of the ground at mission 1.2's rescue site, for the hoses, cables and tape that lie on it.

    q.ue("unreal/Python/td_ue_edge_ground.py", tag="[TD ground]", who="below")

Loads L_HalloranCourt (never saves it), looks straight down every 10 cm over the site and writes export/fire/TD_Edge_Ground.json:
x0, y0, step, nx, ny and the heights in cm row by row (y runs in the outer loop), with the names of the meshes that were hit, and under "people" the three places kept free for people with their ground and facing.
Where nothing is hit the height is null and the reader uses 15 for the pavement and 0 for the road. The street has sagged towards the
hole: at the service road's mouth the pavement lies at -10 and the road at -8, so nothing here may count on 15 and 0. blender/td_fire_site.py lays its hoses and cables on this.
"""
import json
import os
import traceback

import unreal

TAG = "[TD ground]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "export", "fire", "TD_Edge_Ground.json")
X0, X1, Y0, Y1, STEP = 2700.0, 7300.0, -960.0, 1420.0, 10.0
PEOPLE = {  # places that the kit leaves free for people: x, y, facing (Unreal yaw). Their ground z is added below
    "officer": (5930.0, 150.0, 172.0),          # at the end of the command table, looking up the street at whoever arrives
    "pump": (5556.0, 520.0, 0.0),               # the pump operator behind the engine, facing the open panel, a hose on either side
    "cordon": (6916.0, 412.0, 196.0),           # inside the tape across the road, back to the hanging block, watching the site
}
THROUGH = ("SM_City_Heras", "SM_City_Lamp")            # the fence is not there on the first night; nothing stands on a lamp


def main():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/TheDrop/Maps/L_HalloranCourt")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # Meshes are compiled in the background after loading and cannot be hit until they are done: asking for a number waits for each
    sms, seen = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem), set()
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property("static_mesh")
            if m is not None and m.get_path_name() not in seen:
                seen.add(m.get_path_name())
                sms.get_number_verts(m, 0)
    unreal.log("%s %d meshes ready" % (TAG, len(seen)))
    nx, ny = int((X1 - X0) / STEP) + 1, int((Y1 - Y0) / STEP) + 1
    names, rows, what = {}, [], []
    for j in range(ny):
        for i in range(nx):
            x, y = X0 + i * STEP, Y0 + j * STEP
            z = n = None
            top = 130.0
            for _ in range(5):
                hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, -420.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                             True, [], unreal.DrawDebugTrace.NONE, True)
                t = hit.to_tuple() if hit is not None else (False,)
                if not t[0]:
                    break
                c = t[10]
                m = c.get_editor_property("static_mesh") if isinstance(c, unreal.StaticMeshComponent) else None
                name = m.get_name() if m else (c.get_name() if c else "?")
                if name in THROUGH:
                    top = t[4].z - 1.0
                    continue
                z = round(t[4].z, 1)
                n = names.setdefault(name, len(names))
                break
            rows.append(z)
            what.append(n)
    def height(x, y):
        v = [rows[(int((y - Y0) / STEP) + b) * nx + int((x - X0) / STEP) + a] for a in (0, 1) for b in (0, 1)]
        v = [z for z in v if z is not None]
        return round(sum(v) / len(v), 1) if v else None
    if sum(z is not None for z in rows) < 0.5 * len(rows):
        raise RuntimeError("only %d of %d places were hit: the old file stays" % (sum(z is not None for z in rows), len(rows)))
    people = {k: {"x": x, "y": y, "z": height(x, y), "yaw": w} for k, (x, y, w) in PEOPLE.items()}
    with open(OUT, "w") as f:
        json.dump({"people": people, "x0": X0, "y0": Y0, "step": STEP, "nx": nx, "ny": ny, "z": rows, "mesh": what, "names": names}, f)
    unreal.log("%s people %s" % (TAG, people))
    unreal.log("%s %d x %d heights, %d hit nothing, meshes %s" % (TAG, nx, ny, sum(z is None for z in rows), names))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
