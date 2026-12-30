"""THE DROP - what a console switch costs or saves, measured on the running game.

  tools\\td bench L_M1_Bus41 "TD_Later 5 TD_M14 goto rig" --try "one RHI thread|r.RHICmd.ParallelTranslate.Enable 0|r.RHICmd.ParallelTranslate.Enable 1" "..."
        each switch for one window, with the usual state before and after it: what it does to the work of a frame
  tools\\td bench L_M1_Bus41 "TD_Later 5 TD_M14 goto rig" --hold 200 --set "r.X 0;r.Y 1" --args "-dpcvars=r.Z=1"
        how the frame rate holds over so many seconds

The laptop gives its processor and its graphics card one small budget of power. After two or three minutes of play the processor falls from 3.4 to 1.3 GHz, and milliseconds measured then and before
cannot be compared. What can be compared is the work: the time of all threads times the clock, as millions of cycles for each frame.
"""
import ctypes
import ctypes.wintypes as wt
import datetime
import glob
import os
import re
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
LOGS = ROOT + "/TheDrop/Saved/Logs/TheDrop*.log"
BASE_MHZ = 2400.0                                              # what Windows calls 100 % of this processor
K = ctypes.WinDLL("kernel32", use_last_error=True)
K.OpenProcess.restype = K.CreateToolhelp32Snapshot.restype = wt.HANDLE


class Entry(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD), ("heap", ctypes.c_size_t), ("module", wt.DWORD), ("threads", wt.DWORD), ("parent", wt.DWORD),
                ("pri", ctypes.c_long), ("flags", wt.DWORD), ("exe", ctypes.c_char * 260)]


def game_pid():
    """The game that this process has started, or None."""
    shot, e, me = wt.HANDLE(K.CreateToolhelp32Snapshot(2, 0)), Entry(), os.getpid()
    e.size = ctypes.sizeof(Entry)
    more, got = K.Process32First(shot, ctypes.byref(e)), None
    while more:
        if e.parent == me and e.exe.lower() == b"unrealeditor.exe":
            got = e.pid
        more = K.Process32Next(shot, ctypes.byref(e))
    K.CloseHandle(shot)
    return got


def cpu_seconds(pid):
    h = K.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    t = [wt.FILETIME() for _ in range(4)]
    ok = K.GetProcessTimes(wt.HANDLE(h), *map(ctypes.byref, t))
    K.CloseHandle(wt.HANDLE(h))
    return sum((x.dwHighDateTime << 32) + x.dwLowDateTime for x in t[2:]) / 1e7 if ok else None


class Clock:
    """The processor's real speed in per cent of its rated one."""
    def __init__(self):
        self.p, self.q, self.c = ctypes.windll.pdh, wt.HANDLE(), wt.HANDLE()
        self.p.PdhOpenQueryW(None, 0, ctypes.byref(self.q))
        self.p.PdhAddEnglishCounterW(self.q, "\\Processor Information(_Total)\\% Processor Performance", 0, ctypes.byref(self.c))
        self.p.PdhCollectQueryData(self.q)

    def read(self):
        class V(ctypes.Structure):
            _fields_ = [("status", wt.DWORD), ("value", ctypes.c_double)]
        v = V()
        self.p.PdhCollectQueryData(self.q)
        return v.value if self.p.PdhGetFormattedCounterValue(self.c, 0x200, None, ctypes.byref(v)) == 0 and v.status in (0, 1) else None


class Watch(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.rows, self.on = [], True

    def run(self):
        clock, pid, was, at = Clock(), None, None, 0.0
        while self.on:
            time.sleep(1.5)
            k, p = clock.read(), game_pid()
            c, now = cpu_seconds(p) if p else None, time.time()
            if p and p == pid and c is not None and was is not None and k:
                self.rows.append((now, (c - was) / (now - at), k))
            pid, was, at = p, c, now


def windows(mark, length, rows):
    """For each line of TD_Fps in the log of the game that was started with this mark: its numbers, and what the processor did meanwhile."""
    log = next((f for f in sorted(glob.glob(LOGS), key=os.path.getmtime, reverse=True)[:5] if mark in open(f, encoding="utf-8", errors="ignore").read(20000)), None)
    out = []
    for x in open(log, encoding="utf-8", errors="ignore") if log else ():
        m = re.match(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\].*\[TD fps\] ([\d.]+), the slowest hundredth ([\d.]+); game ([\d.]+), draw ([\d.]+), gpu ([\d.]+)", x)
        if not m:
            continue
        g = [int(v) for v in m.groups()[:7]]
        end = datetime.datetime(*g[:6], g[6] * 1000, datetime.timezone.utc).timestamp()
        q = [r for r in rows if end - length + 1.0 <= r[0] <= end + 0.3]
        f = [float(v) for v in m.groups()[7:]]
        if q:
            cores, clock = (sum(r[i] for r in q) / len(q) for i in (1, 2))
            out.append(dict(fps=f[0], worst=f[1], game=f[2], draw=f[3], gpu=f[4], cores=cores, clock=clock, work=cores * clock / 100.0 * BASE_MHZ / max(f[0], 1.0)))
    return out


def run(q, until_done, level, first, tries, hold, sets, args, start=22.0, window=10.0):
    plus = lambda c: c.strip().replace(" ", "+")
    mark, labels, t = "TD_Fps+%g" % (window + 0.001 * (int(time.time()) % 97)), [], start
    cmds = "@1920x1080 " + first + "".join(",TD_RealLater %g %s" % (start - 4, plus(c)) for c in sets.split(";") if c.strip())
    if tries:
        cmds, t = cmds + ",TD_RealLater %g %s" % (t, mark), t + window + 0.6
        labels.append("usual")
        for x in tries:
            name, on, off = (x + "||").split("|")[:3]
            for what, state in ((name, on), ("usual", off)):
                cmds += "".join(",TD_RealLater %g %s" % (t, plus(c)) for c in state.split(";") if c.strip()) + ",TD_RealLater %g %s" % (t + 2.0, mark)
                t += window + 2.6
                labels.append(what)
    else:
        cmds, t = cmds + ",TD_RealLater %g %s" % (t, mark), t + hold
    cmds += ",TD_RealLater %g quit" % (t + 0.5)
    os.environ["TD_GAME_ARGS"] = args
    w = Watch()
    w.start()
    g = until_done(q.game(cmds, who="lead", level=level, seconds=t + 90, wait=int(t + 150), last=1), t + 14000)
    w.on = False
    a = windows(mark, window, w.rows)
    if not a:
        print("nothing measured: %s" % str(g["result"])[:400])
        return 1
    if tries:
        for i, (n, r) in enumerate(zip(labels, a)):
            more = ""
            if n != "usual" and 0 < i < len(a) - 1:
                more = "   work %+.0f %%, draw %+.1f ms" % (100.0 * (2.0 * r["work"] / (a[i - 1]["work"] + a[i + 1]["work"]) - 1.0), r["draw"] - (a[i - 1]["draw"] + a[i + 1]["draw"]) / 2.0)
            print("%-28s fps %4.1f (worst %4.1f)  game %4.1f draw %4.1f gpu %4.1f  %4.1f threads at %3.0f %% = %4.0f M cycles a frame%s" % (n[:28], r["fps"], r["worst"], r["game"], r["draw"], r["gpu"], r["cores"], r["clock"], r["work"], more))
        return 0
    for k, form in (("fps", "%5.1f"), ("worst", "%5.1f"), ("game", "%5.1f"), ("draw", "%5.1f"), ("gpu", "%5.1f"), ("clock", "%5.0f"), ("work", "%5.0f")):
        print("%-6s" % k + " ".join(form % r[k] for r in a))
    h = a[len(a) // 2:]
    print("second half: " + ", ".join("%s %.1f" % (k, sum(r[k] for r in h) / len(h)) for k in ("fps", "worst", "draw", "gpu", "clock", "work")))
    return 0
