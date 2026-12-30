"""THE DROP - where can the player walk to in a level, and where does he fall? A flood over a grid with the player's own capsule, in the editor.

  q.ue("unreal/Python/td_ue_walkmap.py", tag="[TD walk]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M1_CornerShop", "TD_FROM": "x,y,z;x,y,z",
       "TD_YAW": "0", "TD_WATER": "z", "TD_NAME": "corner"}, timeout=600)

TD_FROM: places (cm) to start from, a little over the floor; without it the level's player start and every spot and gap of its mission. TD_YAW: which way the map's lines run. TD_WATER: height of standing water; deeper than TD_DEEP (145 cm)
turns him back. TD_OUT: a circle "x,y,r" that he should not leave. Writes review/q/walk_<name>.txt:
  o start   . floor   w wading   ~ too deep   # blocked   ! an edge with a drop of over TD_DROP (250 cm)   ? no floor at all below   X outside the circle
  T a trap: he gets down there and not back to a start
Steps up to 45 cm count as walking, and so does what he hauls himself up to, 185 cm at most, marked with a comma.
"""
import collections
import math
import os
import traceback

import unreal

TAG = "[TD walk]"
ENV = os.environ.get
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STEP = float(ENV("TD_STEP", "40"))
DEEP, DROP = float(ENV("TD_DEEP", "145")), float(ENV("TD_DROP", "250"))
RADIUS, HALF, UP, JUMP = 30.0, 60.0, 45.0, 185.0                         # crouching height: what he can pass bent double counts as open
V, SL = unreal.Vector, unreal.SystemLibrary


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(ENV("TD_LEVEL"))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    if ENV("TD_FROM"):
        starts = [tuple(float(v) for v in p.split(",")) for p in ENV("TD_FROM").split(";")]
    else:
        kinds = [k for k in (unreal.PlayerStart, getattr(unreal, "TDMissionSpot", None), getattr(unreal, "TDSqueeze", None)) if k]
        starts = [(p.x, p.y, p.z) for k in kinds for p in (a.get_actor_location() for a in actors if isinstance(a, k))]
    yaw = math.radians(float(ENV("TD_YAW", "0")))
    water = float(ENV("TD_WATER")) if ENV("TD_WATER") else None
    out = tuple(float(v) for v in ENV("TD_OUT").split(",")) if ENV("TD_OUT") else None
    ca, sa = math.cos(yaw), math.sin(yaw)
    ox, oy = starts[0][0], starts[0][1]
    skip = [a for a in actors if isinstance(a, unreal.Pawn)]

    def at(i, j):
        return ox + STEP * (i * ca - j * sa), oy + STEP * (i * sa + j * ca)

    def floor(x, y, top, reach):
        """The height a man's feet stand at under (x, y), looked for from `top` down."""
        hit = SL.sphere_trace_single_by_profile(world, V(x, y, top), V(x, y, top - reach), 24.0, "Pawn", False, skip, unreal.DrawDebugTrace.NONE, True)
        if not hit:
            return None, False
        t = hit.to_tuple()
        return t[4].z - 24.0, bool(t[1])                                   # where the ball lies, and whether it began inside something

    def clear(x, y, z):
        hit = SL.capsule_trace_single_by_profile(world, V(x, y, z + UP + HALF + 2.0), V(x, y, z + UP + HALF + 2.5), RADIUS, HALF, "Pawn", False, skip, unreal.DrawDebugTrace.NONE, True)
        return not hit

    def passes(x0, y0, z0, x1, y1, z1):
        z = max(z0, z1) + UP + HALF + 2.0
        hit = SL.capsule_trace_single_by_profile(world, V(x0, y0, z), V(x1, y1, z), RADIUS - 4.0, HALF, "Pawn", False, skip, unreal.DrawDebugTrace.NONE, True)
        return not hit

    seen, marks, falls, open_ = {}, {}, [], {}
    todo = collections.deque()
    for x, y, z in starts:
        i, j = round(((x - ox) * ca + (y - oy) * sa) / STEP), round((-(x - ox) * sa + (y - oy) * ca) / STEP)
        f, inside = floor(x, y, z + 60.0, 400.0)
        if ENV("TD_FROM"):
            unreal.log("%s start %.0f %.0f %.0f: floor %s" % (TAG, x, y, z, f))
        if inside:
            continue
        if f is not None:
            seen[(i, j)] = f
            marks[(i, j)] = "o"
            todo.append((i, j))
    limit = int(ENV("TD_CELLS", "14000"))
    while todo and len(seen) < limit:
        i, j = todo.popleft()
        z = seen[(i, j)]
        x, y = at(i, j)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (i + di, j + dj)
            if n in seen:
                continue
            nx, ny = at(*n)
            if out and math.hypot(nx - out[0], ny - out[1]) > out[2]:
                marks[n] = "X"
                falls.append(("OUT", nx, ny, z, 0.0))
                seen[n] = z
                continue
            f, inside = floor(nx, ny, z + JUMP + 24.0, JUMP + DROP + 24.0)
            if inside:
                marks.setdefault(n, "#")
                continue
            if f is None:
                low, _ = floor(nx, ny, z, 40000.0)
                if not passes(x, y, z, nx, ny, z):
                    marks.setdefault(n, "#")
                    continue
                marks[n] = "?" if low is None else "!"
                falls.append((marks[n], nx, ny, z, 0.0 if low is None else z - low))
                continue
            if f - z > JUMP or not clear(nx, ny, f):
                marks.setdefault(n, "#")
                continue
            open_[((i, j), n)] = passes(x, y, z, nx, ny, f)
            if not open_[((i, j), n)]:
                marks.setdefault(n, "#")
                continue
            deep = 0.0 if water is None else water - f
            if deep > DEEP:
                marks[n] = "~"
                continue
            seen[n] = f
            marks[n] = "w" if deep > 5.0 else "," if f - z > UP else "."
            todo.append(n)
    # and back again: from every place on the map to one of the starts?
    near = {}
    for a in seen:
        for d in ((1, 0), (0, 1)):
            b = (a[0] + d[0], a[1] + d[1])
            if b not in seen or marks.get(a) == "X" or marks.get(b) == "X":
                continue
            ok = open_.get((a, b), open_.get((b, a)))
            if ok is None:
                ok = passes(*at(*a), seen[a], *at(*b), seen[b])
            if ok:
                near.setdefault(a, []).append(b)
                near.setdefault(b, []).append(a)
    home = {k for k, m in marks.items() if m == "o"}
    todo = collections.deque(home)
    while todo:
        b = todo.popleft()
        for a in near.get(b, ()):
            if a not in home and seen[b] - seen[a] <= JUMP and seen[a] - seen[b] <= DROP:
                home.add(a)
                todo.append(a)
    traps = [k for k in seen if k not in home and marks[k] != "X"]
    for k in traps:
        marks[k] = "T"
        falls.append(("TRAP", *at(*k), seen[k], 0.0))
    left = set(traps)
    while left:
        heap = [left.pop()]
        size, way = 1, None
        while heap:
            a = heap.pop()
            for b in near.get(a, ()):
                if b in home:
                    if way is None or seen[b] - seen[a] < way[0]:
                        way = (seen[b] - seen[a], *at(*a), seen[a])
                elif b in left:
                    left.discard(b)
                    heap.append(b)
                    size += 1
        unreal.log("%s trap of %d cells: %s" % (TAG, size, "the lowest way out is up %.0f cm from %.0f %.0f %.0f" % way if way else "no way out at all"))
    il, ih = min(k[0] for k in marks), max(k[0] for k in marks)
    jl, jh = min(k[1] for k in marks), max(k[1] for k in marks)
    rows = ["%5.1f m  %s" % (i * STEP / 100.0, "".join(marks.get((i, j), " ") for j in range(jl, jh + 1)).rstrip()) for i in range(il, ih + 1)]
    path = os.path.join(ROOT, "review", "q", "walk_%s.txt" % ENV("TD_NAME", "map"))
    with open(path, "w", encoding="utf8", newline="\n") as fh:
        fh.write("lines: along yaw %s, one per %.0f cm; columns to the right from %.1f m\n" % (ENV("TD_YAW", "0"), STEP, jl * STEP / 100.0) + "\n".join(rows) + "\n\n")
        for f in falls:
            fh.write("%s %.0f %.0f from %.0f, %.0f cm down\n" % f)
    count = collections.Counter(marks.values())
    worst = [f for f in falls if f[0] in ("?", "TRAP", "OUT")]
    for f in worst[:: max(1, len(worst) // 12)][:12]:
        unreal.log("%s %s at %.0f %.0f %.0f" % ((TAG,) + f[:4]))
    unreal.log("%s %d cells%s, %s; %s" % (TAG, len(seen), " (stopped at the limit)" if len(seen) >= limit else "", dict(count), path))


try:
    main()
except Exception as e:  # noqa: BLE001
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
