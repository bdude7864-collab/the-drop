"""THE DROP - the owner plays. As long as a game or an editor that he has started himself runs, the queue starts nothing on the graphics card, and a test game of the queue that is
running just then is ended: two of them do not fit into 8 GB. Editor scripts are left to finish, because they may be saving.

  import td_hisgame; td_hisgame.start()        # once per Blender; td_queue asks he_plays()
"""
import builtins
import ctypes
import json
import subprocess
import threading
import time
from ctypes import wintypes

QUIET = 0x08000000


class _Entry(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD), ("parent", wintypes.DWORD),
                ("base", wintypes.LONG), ("flags", wintypes.DWORD), ("exe", wintypes.WCHAR * 260)]


def editors():
    """The process ids of everything that is an Unreal editor or a game run by it."""
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    h, out, e = k.CreateToolhelp32Snapshot(2, 0), [], _Entry()
    e.dwSize = ctypes.sizeof(_Entry)
    ok = k.Process32FirstW(wintypes.HANDLE(h), ctypes.byref(e))
    while ok:
        if e.exe.lower() in ("unrealeditor.exe", "unrealeditor-cmd.exe"):
            out.append(e.pid)
        ok = k.Process32NextW(wintypes.HANDLE(h), ctypes.byref(e))
    k.CloseHandle(wintypes.HANDLE(h))
    return out


def _lines(pids):
    c = "Get-CimInstance Win32_Process | Where-Object { @(%s) -contains $_.ProcessId } | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress" % ",".join(str(p) for p in pids)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", c], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=25, creationflags=QUIET)
    a = json.loads(r.stdout or "[]")
    return {x["ProcessId"]: x["CommandLine"] or "" for x in (a if isinstance(a, list) else [a])}


def his(line):
    """Ours carry their work in the command line; what he starts by hand does not."""
    if "-td_by_hand" in line:
        return True
    return "TheDrop.uproject" in line and not any(w in line for w in ("-ExecCmds", "-ExecutePythonScript", "-run=", "TD_", "-unattended"))


class _Power(ctypes.Structure):
    _fields_ = [("version", wintypes.ULONG), ("control", wintypes.ULONG), ("state", wintypes.ULONG)]


def _awake(pid):
    """A test game keeps its full speed when he works in another window: otherwise Windows puts it on the slow cores and every measurement is wrong."""
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = wintypes.HANDLE
    h = k.OpenProcess(0x0200 | 0x1000, False, pid)
    if h:
        s = _Power(1, 1, 0)
        k.SetProcessInformation(wintypes.HANDLE(h), 4, ctypes.byref(s), ctypes.sizeof(s))
        k.SetPriorityClass(wintypes.HANDLE(h), 0x00008000)
        k.CloseHandle(wintypes.HANDLE(h))


def _watch():
    known = {}
    while True:
        try:
            now = editors()
            known = {p: h for p, h in known.items() if p in now}
            new = [p for p in now if p not in known]
            if new:
                time.sleep(1.0)
                for p, line in _lines(new).items():
                    known[p] = (his(line), " -game" in line)
                    if not known[p][0] and known[p][1]:
                        _awake(p)
            plays = any(h for h, _g in known.values())
            builtins._td_he_plays = plays
            if plays:
                for p, (h, game) in list(known.items()):
                    if not h and game:
                        subprocess.run(["taskkill", "/pid", str(p), "/t", "/f"], stdin=subprocess.DEVNULL, capture_output=True, timeout=20, creationflags=QUIET)
                        builtins._td_ended = getattr(builtins, "_td_ended", 0) + 1
        except Exception as e:  # noqa: a watcher that dies helps nobody
            builtins._td_his_error = repr(e)
        time.sleep(3.0)


def he_plays():
    return bool(getattr(builtins, "_td_he_plays", False))


def start():
    if not getattr(builtins, "_td_his_thread", None):
        builtins._td_his_thread = threading.Thread(target=_watch, name="td_hisgame", daemon=True)
        builtins._td_his_thread.start()
