"""THE DROP - pictures of script runs on one small sheet, for whoever looks at them from far away.

  import td_look
  td_look.since("17:20")                      numbers of the pictures taken since then today, in the order in which they were taken
  td_look.sheet([1457, 1458, 1459])           review/q/st/sheet.gdoc, a jpg three pictures wide; crop=(left, top, width, height) as shares

The game gives a new picture the lowest number that is free, so the numbers say nothing about the order.
Why .gdoc: Google Drive hangs a second name on every new file for its backup, and a file with two names cannot be fetched. It leaves its own kind alone.
"""
import glob
import os
import shutil
import subprocess
import threading
import time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SHOTS = os.path.join(ROOT, "TheDrop", "Saved", "Screenshots", "WindowsEditor")
OUT = os.path.join(ROOT, "review", "q", "st", "sheet.gdoc")


def path(n):
    if isinstance(n, str):                      # a picture with a name of its own, as td_queue gives them: "review/q/hair_Hale_0.png"
        return os.path.join(ROOT, *n.split("/"))
    return os.path.join(SHOTS, "TD_Shot%05d.png" % n)


def since(when, until=None):
    def at(x):
        return x if not isinstance(x, str) else time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + (x if x.count(":") == 2 else x + ":00"), "%Y-%m-%d %H:%M:%S"))
    f = [(os.path.getmtime(p), int(p[-9:-4])) for p in glob.glob(os.path.join(SHOTS, "TD_Shot*.png"))]
    return [n for t, n in sorted(f) if t >= at(when) and (until is None or t < at(until))]


def sheet(numbers, cols=3, w=640, crop=None, plain=False):
    raw = os.path.join(os.environ.get("TEMP", ROOT), "td_sheet_raw.jpg")
    names = os.path.join(os.environ.get("TEMP", ROOT), "td_sheet_list.txt")
    with open(names, "w") as f:
        f.write("\n".join(path(n) for n in numbers))
    if os.path.exists(raw):
        os.remove(raw)
    a = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ROOT, "tools", "td_sheet.ps1"), "-List", names, "-Cols", str(cols), "-W", str(w), "-Out", raw]
    if plain:                                                 # to show somebody: no numbers in the corner, and less squeezed
        a += ["-Plain", "-Q", "92"]
    if crop:
        a += ["-Crop", ",".join("%.4f" % c for c in crop)]
    p = subprocess.Popen(a, creationflags=0x08000000, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def again():
        p.wait(60)
        if not os.path.exists(raw):
            return
        shutil.copyfile(raw, OUT)
    if os.path.exists(OUT):
        os.remove(OUT)
    threading.Thread(target=again, daemon=True).start()
    return len([n for n in numbers if os.path.exists(path(n))])
