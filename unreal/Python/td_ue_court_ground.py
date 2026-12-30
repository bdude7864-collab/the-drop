"""THE DROP - what mission 1.3 needs to know about the ground and the hanging block, measured in L_HalloranCourt (never saved).

    q.ue("unreal/Python/td_ue_court_ground.py", tag="[TD court ground]", who="below")

Writes export/home/TD_Court_Ground.json:
  x0, y0, step, nx, ny, z, mesh, names   heights along the hole's west rim, where the rope team stands (cm, row by row, y in the outer loop)
  edge       for the floors 0 to 5 and the roof (6): how far north each slab reaches, every 10 cm along the block, metres in the block's own
             upright frame (x from its west corner, y north into the hole), and how high its top is there
  ways       tries of the stretcher's way: for a flat end and a rim end, how many of 60 places along the line the hanging basket would touch
             something, and what
"""
import json
import math
import os
import traceback

import unreal

TAG = "[TD court ground]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "export", "home", "TD_Court_Ground.json")
X0, X1, Y0, Y1, STEP = 4900.0, 7000.0, -3200.0, -500.0, 20.0
LEAN, BLOCK_X = math.radians(10.0), 70.0
CARGO = (110.0, 34.0, 14.0)                 # half the basket: along the line, across it, high
HANG = 142.0                                # its middle under the line
FLAT_ENDS = [(7431.0, -835.0, 700.0), (7431.0, -850.0, 705.0), (7431.0, -835.0, 715.0), (7431.0, -860.0, 715.0), (7460.0, -850.0, 710.0), (7400.0, -850.0, 710.0)]
RIM_ENDS = [(5600.0, -2480.0, 122.0), (5560.0, -2760.0, 125.0), (5700.0, -1900.0, 120.0), (5500.0, -3000.0, 125.0)]


def B(x, y, z):
    return (100.0 * (BLOCK_X + x), -100.0 * (y * math.cos(LEAN) + z * math.sin(LEAN)), 100.0 * (-y * math.sin(LEAN) + z * math.cos(LEAN)))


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
    Q = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1

    def named(t):
        c = t[10]
        m = c.get_editor_property("static_mesh") if isinstance(c, unreal.StaticMeshComponent) else None
        return m.get_name() if m else (c.get_name() if c else "?")

    def trace(a, b):
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), Q, True, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit is not None else (False,)
        return (t[4], named(t)) if t[0] else None
    nx, ny = int((X1 - X0) / STEP) + 1, int((Y1 - Y0) / STEP) + 1
    names, rows, what = {}, [], []
    for j in range(ny):
        for i in range(nx):
            h = trace((X0 + i * STEP, Y0 + j * STEP, 260.0), (X0 + i * STEP, Y0 + j * STEP, -400.0))
            rows.append(None if h is None else round(h[0].z, 1))
            what.append(None if h is None else names.setdefault(h[1], len(names)))
    # the slabs' torn edges: straight down in the block's own frame onto the slab, only the building's own floors count
    edge = {}
    for k in range(7):
        top = 3.0 * k + 0.25
        row = []
        for i in range(181):
            x = min(17.98, max(0.02, 0.1 * i))

            def on(y):
                a, b = B(x, y, top + 0.05), B(x, y, top - 0.60)
                skip = []
                h = trace(a, b)
                return h is not None and "Floor" in h[1]
            lo, hi = 5.0, 10.5
            if not on(lo):
                row.append(None)
                continue
            y = lo                                           # outwards by 10 cm until it stops, then halves
            while y < hi and on(y + 0.1):
                y += 0.1
            s = 0.05
            for _ in range(4):
                if on(y + s):
                    y += s
                s *= 0.5
            row.append(round(y, 3))
        edge[str(k)] = row
    # the stretcher's way
    ways = {}
    for f in FLAT_ENDS:
        for r in RIM_ENDS:
            d = [r[i] - f[i] for i in range(3)]
            yaw = math.degrees(math.atan2(d[1], d[0]))
            hits = []
            for i in range(61):
                u = i / 60.0 if i > 24 else i / 24.0 * 0.25                # closer steps at the block's edge
                if i > 24:
                    u = 0.25 + (i - 24) / 36.0 * 0.75
                sag = 25.0 * 4 * u * (1 - u) + 24.0 * 4 * u * (1 - u)
                p = [f[k] + d[k] * u for k in range(3)]
                c = unreal.Vector(p[0], p[1], p[2] - sag - HANG)
                hit = unreal.SystemLibrary.box_trace_single(world, c, unreal.Vector(c.x, c.y, c.z + 0.5), unreal.Vector(*CARGO), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), Q, True, [], unreal.DrawDebugTrace.NONE, True)
                t = hit.to_tuple() if hit is not None else (False,)
                if t[0]:
                    hits.append("%.3f %s" % (u, named(t)))
            ways["%d,%d,%d > %d,%d,%d" % (f + r)] = hits
    with open(OUT, "w") as fh:
        json.dump({"x0": X0, "y0": Y0, "step": STEP, "nx": nx, "ny": ny, "z": rows, "mesh": what, "names": names, "edge": edge, "ways": ways}, fh)
    unreal.log("%s %d x %d heights, %d hit nothing; edges of %d slabs; ways: %s" % (TAG, nx, ny, sum(z is None for z in rows), len(edge), {k: len(v) for k, v in ways.items()}))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
