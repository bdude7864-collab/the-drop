"""THE DROP - plays the small public build (mission 1.1, the film, the card at the end) by script and says what it complained about.

    python tools/td_demo.py play            from the home screen's New Game to the card and back home, with pictures
    python tools/td_demo.py card            only the film, the card after it and the way home
    python tools/td_demo.py look            only the home screen: does it start, one picture

The build is C:\\TD_Build\\Demo\\Out_Development\\Windows (TD_PACKED says another one). The Shipping build has no console: start that by hand.
It has its own Saved folder, so his game is not touched. The rope part of 1.1 is driven as unreal/Setup/README_M0_Setup.md describes.
New Game and the card's "any key" are pressed as real keys, sent to the game's own window: it does not need the front, so he can go on typing.
"""
import ctypes
import os
import sys
import time
from ctypes import wintypes

os.environ.setdefault("TD_PACKED", r"C:\TD_Build\Demo\Out_Development\Windows")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_packed as p
import td_hisgame

M11 = "L_M1_Graybridge"
STEPS = [(4, "TD_Shot"), (8, "TD_Rope+down+9"), (15, "TD_Shot"), (24, "TD_Rope+up+40"), (34, "TD_Shot"), (68, "TD_Rope+lip+14"), (86, "TD_Shot"),
         (88, "TD_Rope+out"), (92, "TD_Shot"), (96, "TD_M11+van")]
PLAY = ["TD_RealLater 25 TD_Shot"] + ["TD_In %s %d %s" % (M11, s, c) for s, c in STEPS] + ["TD_In L_C_Collapse %d TD_Shot" % s for s in (3, 9, 15, 21, 29)]
LOOK = ["TD_RealLater 25 TD_Shot", "TD_RealLater 30 quit"]
ENTER = (0x0D, 0x1C)


def window(pid):
    """The game's own window: the biggest visible one of the process."""
    u, best = ctypes.windll.user32, [0, None]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        owner, r = wintypes.DWORD(), wintypes.RECT()
        u.GetWindowThreadProcessId(h, ctypes.byref(owner))
        if owner.value == pid and u.IsWindowVisible(h):
            u.GetWindowRect(h, ctypes.byref(r))
            area = (r.right - r.left) * (r.bottom - r.top)
            if area > best[0]:
                best[:] = [area, h]
        return True
    u.EnumWindows(each, 0)
    return best[1]


def press(pid, key=ENTER):
    h = window(pid)
    if h:
        ctypes.windll.user32.PostMessageW(h, 0x0100, key[0], 1 | key[1] << 16)
        time.sleep(0.12)
        ctypes.windll.user32.PostMessageW(h, 0x0101, key[0], ctypes.c_int32(0xC0000001 | key[1] << 16).value)
    print("%5.0f s: Enter%s" % (time.time() - p.RUN["t"], "" if h else ": no window"))


def away(pid):
    """As if he had gone to another window: the game hears that it is no longer the one in front, and loses the keyboard."""
    h = window(pid)
    for message in (0x0006, 0x001C):            # WM_ACTIVATE, WM_ACTIVATEAPP: off
        ctypes.windll.user32.PostMessageW(h, message, 0, 0)
    print("%5.0f s: at another window" % (time.time() - p.RUN["t"]))


def seen(pattern, count=1):
    try:
        return len(p.lines(pattern, 99)) >= count
    except OSError:
        return False


def until(pattern, seconds, count=1):
    """Waits for a line in the log of this run."""
    end = time.time() + seconds
    while time.time() < end and p.state()["running"]:
        if seen(pattern, count):
            return True
        time.sleep(1)
    return False


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "play"
    td_hisgame.start()          # looks for a game he started himself; it needs a moment for the first look
    time.sleep(12)
    if td_hisgame.he_plays():
        sys.exit("he is playing: later")
    if os.path.exists(p.log()):                     # or the waiting below finds the lines of the run before
        os.replace(p.log(), p.log() + ".before")
    pid = p.start(",".join(LOOK if what == "look" else PLAY), level="/Game/TheDrop/Maps/L_C_Collapse" if what == "card" else "", seconds=70 if what == "look" else 330)
    if what != "look":
        if what == "play":
            time.sleep(15)
            away(pid)
            time.sleep(20)
            press(pid)                              # New Game is what the menu offers first
        if what == "play" and not until(r"\[TD travel\] to .*Graybridge", 20):
            print("New Game did not open the mission")
        elif until(r"\[TD cut\] .*: Road", 240) and (away(pid) or until(r"\[TD travel\] that was the last mission", 60)):
            time.sleep(8)
            press(pid)                              # the card: any key
            print("home again:", until(r"LoadMap: .*L_HalloranCourt", 40, 2 if what == "play" else 1))
            time.sleep(8)
        p.RUN["p"].terminate()
        time.sleep(2)
    while p.state()["running"]:
        time.sleep(1)
    print(p.state())
    for line in p.lines(r"\[TD (travel|mission|cut)\]|LoadMap: |Fatal", 40):
        print(line)
    n, bad = p.bad(9999)
    bad = [b for b in bad if "Failed to load '" not in b and "/Audio/" not in b]      # tools nobody has, and sounds the game counts by trying
    print(n, "different complaints, besides the usual ones:", len(bad))
    print("\n".join(bad[:25]))
    print("\n".join(p.shots()))
