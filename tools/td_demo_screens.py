"""THE DROP - does the packaged game fit the screen? Starts it at several window sizes and says where the window lies on the screen, with pictures.

    python tools/td_demo_screens.py                 as a player starts it, then 1280x720, 1024x768 and 1920x1200 windows
    python tools/td_demo_screens.py player 1280x720 only these

For each: the loading screen a few seconds in and the home screen, side by side in review/q/screens.jpg. The words at the bottom left (HALLORAN COURT, the menu's
last line) and the rope on the right have to be in the picture, and the window has to lie on the screen. His owner's laptop shows Windows at 250 %.
"""
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

import td_demo_ship as s
import td_hisgame

BUILD = os.environ.get("TD_PACKED", r"C:\TD_Build\Demo\Out_Development\Windows")
s.FOLDER = BUILD
OUT = os.path.join(s.HERE, "..", "review", "q")


def look(name, args):
    s.T = time.time()
    subprocess.Popen([os.path.join(BUILD, "TheDrop.exe")] + args, cwd=BUILD)
    h, shots = None, []
    while time.time() - s.T < 40 and h is None:
        time.sleep(0.5)
        h = s.window(s.games())
    if h is None:
        print(name, "no window")
        return shots
    r, sw, sh = wintypes.RECT(), s.u.GetSystemMetrics(0), s.u.GetSystemMetrics(1)
    first = time.time()
    n = 0
    for at in (3.0, 5.0, 26.0):
        time.sleep(max(0.0, first + at - time.time()))
        h = s.window(s.games()) or h
        s.u.GetWindowRect(h, ctypes.byref(r))
        n += 1
        num = 100 + 10 * len(DONE) + n
        s.picture(h, num)
        shots.append(num)
        on = r.left >= -16 and r.top >= -16 and r.right <= sw + 16 and r.bottom <= sh + 16
        print("  %s: window %d,%d to %d,%d on a screen of %dx%d: %s" % (name, r.left, r.top, r.right, r.bottom, sw, sh, "fits" if on else "HANGS OVER"))
    for pid in s.games():
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    time.sleep(2)
    return shots


DONE = []
if __name__ == "__main__":
    want = sys.argv[1:] or ["player", "1280x720", "1024x768", "1920x1200"]
    td_hisgame.start()
    time.sleep(12)
    if td_hisgame.he_plays() or s.games():
        sys.exit("somebody plays: later")
    for w in want:
        DONE.append((w, look(w, [] if w == "player" else ["-windowed", "-ResX=%s" % w.split("x")[0], "-ResY=%s" % w.split("x")[1], "-ForceRes"])))
    from PIL import Image
    W = 700
    rows = []
    for w, shots in DONE:
        pics = [Image.open(os.path.join(OUT, "ship_%d.jpg" % n)) for n in shots[1:]]
        rows.append([p.resize((W, round(p.height * W / p.width))) for p in pics])
    sheet = Image.new("RGB", (W * 2, sum(max([p.height for p in r] or [0]) for r in rows)))
    y = 0
    for r in rows:
        for i, p in enumerate(r):
            sheet.paste(p, (i * W, y))
        y += max([p.height for p in r] or [0])
    sheet.save(os.path.join(OUT, "screens.jpg"), quality=88)
    print("sheet", sheet.size)
