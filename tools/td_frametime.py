"""THE DROP - how long the frames take, measured in the running game with Unreal's own CSV profiler.

    import td_frametime as f
    job = f.start("/Game/TheDrop/Maps/L_M1_TheEdge", "TD_M12 auto", first=14, last=74)   # seconds after the start, through the queue
    f.summary()                                                                          # the newest recording, once the job is done

The game runs from the editor's binaries (-game). There the game thread is slower than in a packaged build, the graphics card is not.
"""
import csv
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_queue as q

CSVS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "TheDrop", "Saved", "Profiling", "CSV")
PARTS = ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime")


def start(level, commands="", first=14.0, last=74.0, size="1920x1080", who="lead"):
    cmds = [c for c in (commands, "TD_RealLater 3.2 r.VSync+0", "TD_RealLater 3.3 t.MaxFPS+0",
                        "TD_RealLater %g CsvProfile+Start" % first, "TD_RealLater %g CsvProfile+Stop" % last) if c]
    return q.game("@%s " % size + ", ".join(cmds), shots=[], who=who, level=level, grep=("CsvProfiler", "TD m1", "TD M1"), last=30,
                  seconds=last + 26, wait=int(last + 90))


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def summary(path=None):
    """Milliseconds: the middle frame, the slowest 5 and 1 in 100, and the worst stretches by the clock of the recording."""
    path = path or max(glob.glob(os.path.join(CSVS, "**", "*.csv"), recursive=True), key=os.path.getmtime)
    with open(path, encoding="utf-8", errors="ignore", newline="") as f:
        rows = list(csv.reader(f))
    head = rows[0]
    where = {name: head.index(name) for name in PARTS if name in head}
    frames = []
    for r in rows[1:]:
        v = {k: _number(r[i]) if i < len(r) else None for k, i in where.items()}
        if len(r) >= len(head) - 1 and v.get("FrameTime"):
            frames.append(v)
    out = {"file": os.path.basename(path), "frames": len(frames)}
    if not frames:
        return out
    for k in where:
        a = sorted(v[k] for v in frames if v[k] is not None)
        if a:
            out[k] = [round(a[min(int(len(a) * p), len(a) - 1)], 1) for p in (0.5, 0.95, 0.99)]
    total = sum(v["FrameTime"] for v in frames)
    out["fps"] = round(1000.0 * len(frames) / total, 1)
    out["over 33 ms, %"] = round(100.0 * sum(v["FrameTime"] > 33.4 for v in frames) / len(frames), 2)
    out["over 100 ms"] = sum(v["FrameTime"] > 100.0 for v in frames)
    clock, slow = 0.0, {}
    for v in frames:
        clock += v["FrameTime"] / 1000.0
        slow.setdefault(int(clock // 5) * 5, []).append(v["FrameTime"])
    out["slowest 5 s"] = sorted(((s, round(sum(a) / len(a), 1), round(max(a), 1)) for s, a in slow.items()), key=lambda x: -x[1])[:3]
    return out


if __name__ == "__main__":
    print(summary(sys.argv[1] if len(sys.argv) > 1 else None))
