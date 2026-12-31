"""THE DROP - starts the released build as a player does and plays its first minute with real keys: home screen, New Game, a stretch down the rope.

    python tools/td_demo_ship.py [folder with TheDrop.exe]

A Shipping build has no console and writes no log, so this looks at it from outside: keys go to its own window, pictures are taken of that window
(review/q/ship_<n>.jpg), and it says whether the game was still alive at the end. Its saves lie in %LOCALAPPDATA%\\TheDrop, not in the project.
"""
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "pylib")]
from PIL import Image
import td_hisgame

FOLDER = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else r"C:\TD_Build\Demo\Out_Shipping\Windows"
T = 0.0
u, g = ctypes.windll.user32, ctypes.windll.gdi32
for f in (u.GetWindowDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
    f.restype = ctypes.c_void_p
g.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
g.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
g.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
g.DeleteObject.argtypes = g.DeleteDC.argtypes = [ctypes.c_void_p]
g.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
u.PrintWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, ctypes.c_uint]
u.ReleaseDC.argtypes = [wintypes.HWND, ctypes.c_void_p]


u.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # true pixels: on an enlarged screen Windows tells everybody else smaller numbers


def games():
    """The processes of this build, and no other: the starter TheDrop.exe and the game that it starts."""
    q = "Get-CimInstance Win32_Process -Filter \"Name like 'TheDrop%'\" | ForEach-Object { \"$($_.ProcessId)|$($_.ExecutablePath)\" }"
    out = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True).stdout
    rows = [r.split("|", 1) for r in out.split() if "|" in r] if " " not in FOLDER else [r.split("|", 1) for r in out.splitlines() if "|" in r]
    return [int(p) for p, path in rows if path.lower().startswith(FOLDER.lower())]


def window(pids):
    best = [0, None]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        owner, r = wintypes.DWORD(), wintypes.RECT()
        u.GetWindowThreadProcessId(h, ctypes.byref(owner))
        if owner.value in pids and u.IsWindowVisible(h):
            u.GetWindowRect(h, ctypes.byref(r))
            area = (r.right - r.left) * (r.bottom - r.top)
            if area > best[0]:
                best[:] = [area, h]
        return True
    u.EnumWindows(each, 0)
    return best[1]


def key(h, code, scan, hold=0.12):
    u.PostMessageW(h, 0x0100, code, 1 | scan << 16)
    time.sleep(hold)
    u.PostMessageW(h, 0x0101, code, ctypes.c_int32(0xC0000001 | scan << 16).value)


def picture(h, n):
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    w, t = r.right - r.left, r.bottom - r.top
    dc = u.GetWindowDC(h)
    mem = g.CreateCompatibleDC(dc)
    bmp = g.CreateCompatibleBitmap(dc, w, t)
    g.SelectObject(mem, bmp)
    u.PrintWindow(h, mem, 2)                    # 2: also what the graphics card draws
    head = (ctypes.c_uint32 * 10)(40, w, (-t) & 0xFFFFFFFF, 1 | 32 << 16)
    buf = ctypes.create_string_buffer(w * t * 4)
    g.GetDIBits(mem, bmp, 0, t, buf, head, 0)
    g.DeleteObject(bmp); g.DeleteDC(mem); u.ReleaseDC(h, dc)
    p = os.path.join(HERE, "..", "review", "q", "ship_%d.jpg" % n)
    im = Image.frombuffer("RGB", (w, t), buf, "raw", "BGRX", 0, 1)
    im.save(p, quality=88)
    print("%4.0f s: picture %d, %dx%d, mean brightness %.0f" % (time.time() - T, n, w, t, sum(im.resize((32, 18)).convert("L").tobytes()) / 576))


def main():
    global T
    td_hisgame.start()
    time.sleep(12)
    if td_hisgame.he_plays():
        sys.exit("he is playing: later")
    T = time.time()
    subprocess.Popen([os.path.join(FOLDER, "TheDrop.exe"), "-windowed", "-ResX=1600", "-ResY=900"], cwd=FOLDER)
    h = None
    while h is None and time.time() - T < 60:
        time.sleep(2)
        h = window(games())
    print("%4.0f s: %s" % (time.time() - T, "a window" if h else "no window"))
    if h:
        time.sleep(max(0, 45 - (time.time() - T)))
        h = window(games())
        picture(h, 1)
        key(h, 0x0D, 0x1C)                          # Enter: New Game
        time.sleep(28)
        h = window(games())
        picture(h, 2)
        key(h, 0x45, 0x12, 5.0)                     # E held: down the rope
        picture(h, 3)
        time.sleep(6)
        picture(h, 4)
    left = games()
    net = "Get-NetUDPEndpoint -OwningProcess %s -ErrorAction SilentlyContinue | ForEach-Object { 'UDP ' + $_.LocalAddress + ':' + $_.LocalPort }; Get-NetTCPConnection -OwningProcess %s -ErrorAction SilentlyContinue | ForEach-Object { 'TCP ' + $_.State + ' ' + $_.RemoteAddress }"
    print("doors open to the network:", subprocess.run(["powershell", "-NoProfile", "-Command", net % (",".join(map(str, left)), ",".join(map(str, left)))], capture_output=True, text=True).stdout.split("\n") if left else "-")
    print("still running:", len(left), "processes")
    for pid in left:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


if __name__ == "__main__":
    main()
