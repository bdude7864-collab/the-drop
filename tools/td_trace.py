"""THE DROP - what a frame is spent on: Unreal Insights without its window.

  td_trace.record("bus", 14, 6)            -> the console commands for a game that records from second 14 to second 20
  td_trace.export("bus")                   -> starts UnrealInsights (about 15 s), which writes review/q/lead/bus_gt.csv, bus_rt.csv and bus_all.csv
  td_trace.says("bus", "gt", 25)           -> the 25 dearest timers of the game thread in milliseconds a frame, their own time first
  td_trace.says("bus", "gt", 25, incl=True, has="Component")
"""
import csv
import os
import subprocess

ROOT = "C:/THE_DROP/"
LEAD = ROOT + "review/q/lead/"
INSIGHTS = "C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealInsights.exe"


def record(name, at, seconds):
    return "TD_RealLater %d r.RDG.Events+1,TD_RealLater %d Trace.File+%s%s.utrace+default,TD_RealLater %d Trace.Stop" % (at - 1, at, LEAD, name, at + seconds)      # it writes over no old file


def export(name):
    rsp = LEAD + name + ".rsp"
    with open(rsp, "w") as f:
        for part, threads in (("gt", "GameThread"), ("rt", "RenderThread*"), ("gpu", "NoSuchThread")):
            f.write('TimingInsights.ExportTimerStatistics "%s%s_%s.csv" -threads="%s" -maxTimerCount=5000\n' % (LEAD, name, part, threads))
    for part in ("gt", "rt", "gpu"):
        if os.path.exists(LEAD + name + "_" + part + ".csv"):
            os.remove(LEAD + name + "_" + part + ".csv")
    subprocess.Popen('"%s" -OpenTraceFile="%s%s.utrace" -ABSLOG="%s%s_ins.log" -AutoQuit -NoUI -ExecOnAnalysisCompleteCmd="@=%s"' % (INSIGHTS, LEAD, name, LEAD, name, rsp), creationflags=0x08000000)


def says(name, part="gt", top=25, incl=False, has=None):
    path = LEAD + name + "_" + part + ".csv"
    if not os.path.exists(path):
        return "not there yet"
    rows = {}
    with open(path, encoding="utf-8-sig", errors="ignore") as f:
        for r in csv.DictReader(f):
            n = r.get("Name") or r.get("TimerName")
            c = int(float(r["Count"]))
            i, e = [float(r[k]) for k in ("Incl", "Excl")]
            old = rows.get(n, (0, 0.0, 0.0))
            rows[n] = (old[0] + c, old[1] + i, old[2] + e)
    frames = next((rows[k][0] for k in ("FEngineLoop_Tick", "FEngineLoop::Tick", "FDeferredShadingSceneRenderer_InitViews", "BeginRenderingViewFamily") if k in rows), None)
    if frames is None:
        frames = max(1, int(round(6 * 40)))
    if part == "gpu":
        gt = LEAD + name + "_gt.csv"
        if os.path.exists(gt):
            with open(gt, encoding="utf-8-sig", errors="ignore") as f:
                for r in csv.DictReader(f):
                    if (r.get("Name") or r.get("TimerName")) in ("FEngineLoop_Tick", "FEngineLoop::Tick"):
                        frames = int(float(r["Count"]))
    k = 1 if incl else 2
    out = sorted(((v[k] / frames * 1000.0, n, v[0] / frames) for n, v in rows.items() if not has or has.lower() in n.lower()), reverse=True)[:top]
    return ["frames %d" % frames] + ["%.2f %s x%.1f" % (t, n[:70], c) for t, n, c in out]
