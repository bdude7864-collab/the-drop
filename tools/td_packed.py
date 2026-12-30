"""THE DROP - runs a packaged build by script, like td_queue.game() does with the editor: console commands, pictures, the log afterwards.

    import td_packed as p
    p.start("TD_RealLater 20 TD_Shot,TD_RealLater 24 quit", level="")                 # the home screen
    p.start("TD_M12 auto", level="/Game/TheDrop/Maps/L_M1_TheEdge", seconds=200)
    p.state(); p.bad(); p.shots()

It never touches the saves of the game folder: a packaged build has its own Saved folder. Only the process started here is ever closed.
"""
import glob
import os
import re
import subprocess
import threading
import time

ROOT = r"C:\TD_Build\Builds"
DEMO = os.environ.get("TD_PACKED", "")        # a build somewhere else, for example C:\TD_Build\Demo\Out_Development\Windows
RUN = {}


def build():
    if DEMO:
        return DEMO
    b = sorted(glob.glob(os.path.join(ROOT, "M2_Playtest_*", "Windows")), key=os.path.getmtime)
    return b[-1] if b else None


def start(cmds="", level="", size=(1920, 1080), seconds=60.0, extra=()):
    """Starts the build; it is closed after so many seconds if it has not closed itself."""
    old = RUN.get("p")
    if old is not None and old.poll() is None:
        raise RuntimeError("the last run is still going")
    w = build()
    exe = os.path.join(w, "TheDrop", "Binaries", "Win64", "TheDrop.exe")
    exe = exe if os.path.exists(exe) else os.path.join(w, "TheDrop.exe")
    a = [exe] + ([level] if level else []) + ["-windowed", "-ResX=%d" % size[0], "-ResY=%d" % size[1], "-ForceRes", "-nosplash", "-unattended", "-log"] + list(extra)
    if cmds:
        a.append('-ExecCmds=%s' % cmds)
    RUN.update(p=subprocess.Popen(a, cwd=w, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), t=time.time(), cmds=cmds)

    def end(p=RUN["p"], t=time.time() + seconds):
        while p.poll() is None and time.time() < t:
            time.sleep(0.5)
        if p.poll() is None:
            p.terminate()
    threading.Thread(target=end, daemon=True).start()
    return RUN["p"].pid


def log():
    return os.path.join(build(), "TheDrop", "Saved", "Logs", "TheDrop.log")


def lines(pattern, last=30, width=170):
    out = []
    for l in open(log(), encoding="utf8", errors="ignore"):
        if re.search(pattern, l):
            out.append(re.sub(r"^\[[\d.]+-([\d.:]+)\]\[\s*\d+\]", r"\1 ", l.strip())[:width])
    return out[-last:]


def bad(last=40):
    """What a packaged game complains about: things that were not cooked, materials that cannot be drawn."""
    seen, out = set(), []
    for l in lines(r"Error:|Failed to (load|find|compile)|Couldn't find|missing usage|Default Material|not cooked|SkipPackage|Can't find|Ensure", 4000):
        k = re.sub(r"^[\d.:]+ ", "", l)
        if k not in seen:
            seen.add(k)
            out.append(l)
    return len(out), out[:last]


def shots():
    d = os.path.join(build(), "TheDrop", "Saved")
    return [p for p in sorted(glob.glob(os.path.join(d, "**", "*.png"), recursive=True), key=os.path.getmtime) if os.path.getmtime(p) >= RUN.get("t", 0)]


def state():
    p = RUN.get("p")
    return {"running": p is not None and p.poll() is None, "code": p.poll() if p else None, "seconds": round(time.time() - RUN.get("t", time.time())), "shots": len(shots())}
