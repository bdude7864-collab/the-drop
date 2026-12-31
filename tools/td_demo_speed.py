"""THE DROP - what does the packaged test build cost on this screen? Opens 1.1 in the player's own full screen and in a 1920x1080 window, with the engine's own
numbers in the corner, and takes a picture of each.

    python tools/td_demo_speed.py           review/q/speed.jpg: left the whole screen, right the window
"""
import os
import subprocess
import sys
import time

import td_demo_screens as d
import td_hisgame

s = d.s
MAP = "/Game/TheDrop/Maps/L_M1_Graybridge"


def run(num, args):
    s.T = time.time()
    subprocess.Popen([os.path.join(d.BUILD, "TheDrop.exe"), MAP] + args + ["-ExecCmds=TD_RealLater 8 stat+unit,TD_RealLater 9 stat+fps"], cwd=d.BUILD)
    h = None
    while time.time() - s.T < 40 and h is None:
        time.sleep(0.5)
        h = s.window(s.games())
    if h:
        time.sleep(32)
        s.picture(s.window(s.games()) or h, num)
    for pid in s.games():
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    time.sleep(2)


if __name__ == "__main__":
    td_hisgame.start()
    time.sleep(12)
    if td_hisgame.he_plays() or s.games():
        sys.exit("somebody plays: later")
    run(201, [])
    run(202, ["-windowed", "-ResX=1920", "-ResY=1080", "-ForceRes"])
    from PIL import Image
    out = []
    for n in (201, 202):
        im = Image.open(os.path.join(d.OUT, "ship_%d.jpg" % n))
        out.append(im.crop((im.width * 2 // 3, 0, im.width, im.height // 2)).resize((900, round(900 * (im.height // 2) / (im.width // 3)))))
    sheet = Image.new("RGB", (1800, max(p.height for p in out)))
    for i, p in enumerate(out):
        sheet.paste(p, (i * 900, 0))
    sheet.save(os.path.join(d.OUT, "speed.jpg"), quality=90)
    print("done", sheet.size)
