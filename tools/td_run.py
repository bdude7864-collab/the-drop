"""THE DROP - the job queue from a command line, for whoever works on this laptop itself and not through Blender's window.
tools\\td.bat calls it with Blender's own Python (it has numpy). Every call waits until its job is through and prints what matters.

  tools\\td build
  tools\\td ue unreal/Python/td_ue_x.py --tag "[TD x]" --env TD_A=1 --no-level --timeout 900 --last 25
  tools\\td game L_M4_Lake "@1920x1080 TD_Later 5 TD_M43 goto shore,TD_RealLater 14 TD_Shot,TD_RealLater 16 quit" --shots shore --seconds 120
  tools\\td tour 2.2 2.3                    missions by script from start to finish: frame rates, pictures, what went wrong
  tools\\td wander 2.2                      the same mission, played for 40 s a step by somebody who does not know the game
  tools\\td sheet 1756 1757 review/q/x.png --cols 3 --w 640 --out review/q/sheet.jpg      several pictures in one
  tools\\td trace bus                       reads review/q/lead/bus.utrace (see td_trace.record) and prints the dearest timers
  tools\\td bench L_M1_Bus41 "TD_Later 5 TD_M14 goto rig" --hold 200      how the frame rate holds, and what switches save (td_bench.py)
  tools\\td model blender/shaft31/td_shaft31.py Lining      runs a model script in Blender (shapes; see td_model.py)
  tools\\td rules mission35                the offline tests of the rules (all without a word), with Visual Studio's compiler
  tools\\td commit "What was done and why" path path ...
"""
import argparse
import builtins
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, ROOT + "/tools")
BLENDER = "C:/Program Files (x86)/Steam/steamapps/common/Blender/5.3/blender.exe"
# the queue keeps its state in builtins and asks Blender where Blender is; here nobody can be asked. The number makes this run's logs its own.
builtins._td_queue = {"n": int(time.time()) % 1000000, "jobs": {}, "cv": threading.Condition(), "last": {}, "blender": BLENDER, "threads": []}
import td_queue as q  # noqa: E402


def until_done(jid, limit):
    t = time.time()
    while time.time() - t < limit:
        g = q.get(jid)
        if g["state"] in ("done", "failed"):
            return g
        time.sleep(1.0)
    return q.get(jid)


def show(g):
    r = g["result"] or {}
    print("%s %s, waited %s s, took %s s" % (g["id"], g["state"], g["waited"], g["took"]))
    for k, v in r.items():
        if k in ("lines", "log") and isinstance(v, (list, tuple)):
            for x in v:
                print("  " + str(x)[:260])
        elif v not in (None, "", [], {}, False):
            print("%s: %s" % (k, str(v)[:1500]))
    return 0 if g["state"] == "done" and not r.get("error") and r.get("rc") in (0, None) else 1      # None: the script is through, its editor not yet


def sheet(pictures, out, cols=3, w=640, crop=None):
    """Several pictures in one, written where it is asked for: (how many, where)."""
    import td_look
    out = out if os.path.isabs(out) else ROOT + "/" + out
    paths = [p for p in map(td_look.path, pictures) if os.path.exists(p)]
    fd, names = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(fd, "w") as f:
        f.write("\n".join(paths))
    a = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ROOT + "/tools/td_sheet.ps1", "-List", names, "-Cols", str(cols), "-W", str(w), "-Out", out]
    subprocess.run(a + (["-Crop", ",".join("%.4f" % c for c in crop)] if crop else []), stdin=subprocess.DEVNULL, timeout=120, creationflags=0x08000000)
    os.remove(names)
    return len(paths), out


def brief(name, r):
    """What one has to know about a mission that was played by script, and its pictures on sheets of twelve."""
    print("== %s: %s s, %s" % (name, r["took"], r["fps"]))
    for x in r["slow"]:
        m = re.search(r"fps\] ([\d.]+),.*?game ([\d.]+), draw ([\d.]+), gpu ([\d.]+) ms; (\S+ at .*)", x)
        print("  slow: " + ("%s, game %s, draw %s, gpu %s, %s" % m.groups() if m else x))
    for x in r["wrong"]:
        print("  wrong: " + x)
    says = [x.split("shot ", 1)[1].split(": ", 1)[-1] for x in r["what"]]
    print("  shots: " + "; ".join("%d %s" % (n, says[i] if i < len(says) else "?") for i, n in enumerate(r["shots"])))
    print("  end: " + " | ".join(r["end"][-2:]))
    for i in range(0, len(r["shots"]), 12):
        print("  %d on %s" % sheet(r["shots"][i:i + 12], "review/q/tour_%s_%s.jpg" % (name, "abcdefgh"[i // 12]), 3, 660))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="what", required=True)
    s.add_parser("build")
    p = s.add_parser("ue")
    p.add_argument("script")
    p.add_argument("--tag", default="[TD")
    p.add_argument("--env", action="append", default=[])
    p.add_argument("--no-level", action="store_true")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--last", type=int, default=25)
    p = s.add_parser("game")
    p.add_argument("level")
    p.add_argument("cmds")
    p.add_argument("--shots", nargs="*", default=[])
    p.add_argument("--seconds", type=int, default=120)
    p.add_argument("--grep", nargs="*", default=["[TD"])
    p.add_argument("--last", type=int, default=40)
    for n in ("tour", "wander"):
        p = s.add_parser(n)
        p.add_argument("missions", nargs="+")
    p = s.add_parser("sheet")
    p.add_argument("pictures", nargs="+")
    p.add_argument("--cols", type=int, default=3)
    p.add_argument("--w", type=int, default=640)
    p.add_argument("--crop", nargs=4, type=float, help="left top width height, as shares of the picture")
    p.add_argument("--out", default="review/q/sheet.jpg")
    p = s.add_parser("trace")
    p.add_argument("name")
    p.add_argument("--top", type=int, default=20)
    p = s.add_parser("bench")
    p.add_argument("level")
    p.add_argument("first", help="commands that lead to the place")
    p.add_argument("--try", dest="tries", nargs="*", default=[], help='"label|commands on|commands off", several commands parted by ;')
    p.add_argument("--hold", type=float, default=0.0)
    p.add_argument("--set", dest="sets", default="")
    p.add_argument("--warm", type=float, default=0.0, help="seconds of play before the measuring begins: 150 and the processor has fallen to its slow speed")
    p.add_argument("--args", default="")
    p = s.add_parser("model")
    p.add_argument("script")
    p.add_argument("args", nargs="*")
    p = s.add_parser("rules")
    p.add_argument("words", nargs="*")
    p = s.add_parser("commit")
    p.add_argument("message")
    p.add_argument("paths", nargs="+")
    o = a.parse_args()
    me = "lead"

    if o.what == "build":
        return show(until_done(q.build(me), 14000))
    if o.what == "ue":
        env = dict(x.split("=", 1) for x in o.env)
        return show(until_done(q.ue(o.script, tag=o.tag, who=me, env=env, timeout=o.timeout, last=o.last, level=not o.no_level), o.timeout + 14000))
    if o.what == "game":
        level = o.level if o.level.startswith("/") else "/Game/TheDrop/Maps/" + o.level
        jid = q.game(o.cmds, shots=o.shots, who=me, level=level, grep=tuple(o.grep), wait=o.seconds + 90, seconds=o.seconds, last=o.last)
        return show(until_done(jid, o.seconds + 14000))
    if o.what == "bench":
        import td_bench
        return td_bench.run(q, until_done, o.level if o.level.startswith("/") else "/Game/TheDrop/Maps/" + o.level, o.first, o.tries, o.hold or 60.0, o.sets, o.args, start=22.0 + o.warm)
    if o.what in ("tour", "wander"):
        os.environ["TD_RANK"] = "1"
        import td_tour
        bad = 0
        for m in o.missions:
            for name, jid in (td_tour.queue(m) if o.what == "tour" else td_tour.wander(m)).items():
                g = until_done(jid, 16000)
                r = td_tour.report(jid) if o.what == "tour" else td_tour.noticed(jid)
                if o.what == "tour" and "shots" in r:
                    brief(name, r)
                else:
                    print("== %s: %s %s" % (name, g["state"], str((g["result"] or {}).get("error") or "")[:300]))
                    for k, v in (r.items() if isinstance(r, dict) else [("noticed", r)]):
                        for x in (v if k == "noticed" and isinstance(v, list) else [v]):
                            print("  %s: %s" % (k, str(x)[:900]))
                bad += g["state"] != "done"
        return 1 if bad else 0
    if o.what == "sheet":
        print("%s pictures in %s" % sheet([int(x) if x.isdigit() else x for x in o.pictures], o.out, o.cols, o.w, o.crop))
        return 0
    if o.what == "model":
        import td_model
        return td_model.run(os.path.dirname(os.path.dirname(BLENDER)) + "/blender.exe", o.script, o.args)
    if o.what == "rules":
        import td_rules
        return td_rules.run(o.words)
    if o.what == "trace":
        import td_trace
        td_trace.export(o.name)
        t = time.time()
        while time.time() - t < 90 and not os.path.exists(td_trace.LEAD + o.name + "_gpu.csv"):
            time.sleep(2)
        time.sleep(3)
        for part in ("gt", "rt", "gpu"):
            print("== " + part)
            for x in td_trace.says(o.name, part, o.top):
                print("  " + x)
        return 0
    if o.what == "commit":
        return show(until_done(q.commit(o.paths, o.message, me), 900))
    return 2


def let_go(longest=180.0):
    """A script's result comes back before its editor has closed. Whoever leaves then leaves the Unreal lock behind, and the next job waits for a dead one."""
    s, t = builtins._td_queue, time.time()
    while "hold_lock" in s and time.time() - t < longest:
        with s["hold_lock"]:
            if s["hold"] == 0:
                return
        time.sleep(0.3)


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    let_go()
    os._exit(code)        # the queue's threads never end by themselves
