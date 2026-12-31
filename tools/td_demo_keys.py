"""THE DROP - plays mission 1.1 of the packaged test build with real keys, as somebody does who has never seen it: reads, waits, holds E, presses F, B and X.

    python tools/td_demo_keys.py            keys: waits half a minute first, so that the first text has to come again by itself
    python tools/td_demo_keys.py pad        chooses New Game with the pad's A button: the texts have to name the pad's buttons

Only the walk to the van is helped along by TD_Turn and TD_Walk, because the mouse cannot be sent to a window that is not in front.
"""
import ctypes
import sys
import time

import td_demo as d
import td_hisgame

p = d.p
E, F, B, X = (0x45, 0x12), (0x46, 0x21), (0x42, 0x30), (0x58, 0x2D)
U = ctypes.windll.user32


def now():
    return "%5.0f s: " % (time.time() - p.RUN["t"])


def down(h, key):
    U.PostMessageW(h, 0x0100, key[0], 1 | key[1] << 16)


def up(h, key):
    U.PostMessageW(h, 0x0101, key[0], ctypes.c_int32(0xC0000001 | key[1] << 16).value)


def tap(h, key, hold=0.1):
    down(h, key)
    time.sleep(hold)
    up(h, key)


def hold_until(h, key, pattern, seconds):
    """Holds the key until the log says so."""
    down(h, key)
    ok = d.until(pattern, seconds)
    up(h, key)
    print(now() + "held %s until %s: %s" % (chr(key[0]), pattern, ok))
    return ok


def taps_until(h, key, pattern, seconds, every=0.7):
    end, n = time.time() + seconds, 0
    while time.time() < end and not d.seen(pattern):
        tap(h, key)
        n += 1
        time.sleep(every)
    print(now() + "%s pressed %d times, %s: %s" % (chr(key[0]), n, pattern, d.seen(pattern)))
    return d.seen(pattern)


def play(h):
    print(now() + "the first text came again: %s" % d.until(r"\[TD mission\] prompt: Hold E", 40, 2))
    if not hold_until(h, E, r"1\.1 step: change over", 40):
        return
    time.sleep(3)
    if not taps_until(h, F, r"1\.1 step: Low Bank goes dark", 60):
        return
    if not hold_until(h, F, r"Not going up", 90):
        return
    if not taps_until(h, B, r"1\.1 step: done", 60):
        return
    time.sleep(2)
    if taps_until(h, X, r"off the rope: the van waits", 15, 1.5):
        print(now() + "the text about the van: %s" % d.until(r"prompt: Walk to the van", 15))


if __name__ == "__main__":
    pad = "pad" in sys.argv[1:]
    td_hisgame.start()
    time.sleep(12)
    if td_hisgame.he_plays():
        sys.exit("he is playing: later")
    if d.os.path.exists(p.log()):
        d.os.replace(p.log(), p.log() + ".before")
    shots = ["TD_In %s %d TD_Shot" % (d.M11, s) for s in ((5, 33) if not pad else (5,))]
    pid = p.start(",".join((["TD_RealLater 26 TD_HomeKey pad"] if pad else []) + shots), seconds=90 if pad else 330)
    if not pad:
        time.sleep(32)
        d.press(pid)
    if d.until(r"\[TD mission\] prompt:", 45):
        if pad:
            time.sleep(6)
        else:
            play(d.window(pid))
            time.sleep(2)
    p.RUN["p"].terminate()
    time.sleep(2)
    for line in p.lines(r"\[TD (travel|mission|home)\]|Fatal", 40):
        print(line)
    print("\n".join(p.shots()))
