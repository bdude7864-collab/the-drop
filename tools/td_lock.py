"""THE DROP - one Unreal at a time, for Python (tools/unreal_lock.bat is the same lock for a shell). The editor, a game test,
a C++ build and a cook share the same DLLs and shader cache, and two agents work in this folder, so whoever starts one
takes the lock first. The lock is the folder TheDrop/Saved/UNREAL_LOCK: making a folder either works or fails.

    import td_lock
    with td_lock.held("Claude", "street trees"):
        ...run the editor...
"""
import contextlib
import ctypes
import os
import re
import shutil
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = os.path.join(ROOT, "TheDrop", "Saved", "UNREAL_LOCK")
QUEUE = os.path.join(ROOT, "TheDrop", "Saved", "UNREAL_QUEUE")


def owner():
    """The lock's owner line, or None if it is free."""
    if not os.path.isdir(LOCK):
        return None
    try:
        with open(os.path.join(LOCK, "owner.txt"), encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return "?"


def _alive(pid):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k.OpenProcess(0x1000, False, pid)           # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.get_last_error() == 5         # it is there and not ours
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return code.value == 259                        # STILL_ACTIVE


def _left(o):
    """True if whoever took the lock is gone and nothing that needs it runs any more: a script that gave up waiting left it behind, and everybody after it waited for an hour and a half."""
    m = re.search(r" : pid (\d+)", o or "")
    if m is None or _alive(int(m.group(1))):
        return False
    try:
        out = subprocess.run(["tasklist", "/NH", "/FO", "CSV"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return False
    return bool(out) and not any(n in out for n in ("unrealeditor", "unrealbuildtool", '"cl.exe"', '"link.exe"', "unrealpak", "shadercompileworker"))


def _ticket():
    """Everybody who waits has a file here, named after the time he came. Tours (TD_RANK=1) stand behind everything else, because each takes ten minutes."""
    os.makedirs(QUEUE, exist_ok=True)
    p = os.path.join(QUEUE, "%s_%017.6f_%d" % (os.environ.get("TD_RANK", "0"), time.time(), os.getpid()))
    open(p, "w").close()
    return p


def _first(mine):
    """True if nobody stands before us. Whoever waits touches his file at every look, so a file nobody has touched for 40 s belongs to nobody."""
    try:
        os.utime(mine)
    except OSError:
        open(mine, "w").close()
    for n in sorted(os.listdir(QUEUE)):
        p = os.path.join(QUEUE, n)
        if n == os.path.basename(mine):
            return True
        try:
            if time.time() - os.path.getmtime(p) < 40.0:
                return False
            os.remove(p)
        except OSError:
            pass
    return True


def take(who, what, wait=1800.0):
    """Waits up to `wait` seconds for the lock, in the order in which they came. True once it is ours."""
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    mine = _ticket()
    try:
        return _take(who, what, wait, mine)
    finally:
        with contextlib.suppress(OSError):
            os.remove(mine)


def _take(who, what, wait, mine):
    t0 = time.time()
    empty = looks = 0
    while True:
        try:
            if not _first(mine):
                if time.time() - t0 > wait:
                    return False
                time.sleep(2.0)
                continue
            os.mkdir(LOCK)
            with open(os.path.join(LOCK, "owner.txt"), "w", encoding="utf-8") as f:
                f.write("%s : %s : %s : pid %d\n" % (who, what, time.strftime("%Y-%m-%d %H:%M:%S"), os.getpid()))
            return True
        except FileExistsError:
            # a folder with no owner in it, three looks running, is one that Windows emptied but did not remove (a
            # scanner had it open): nobody holds it
            empty = 0 if os.path.exists(os.path.join(LOCK, "owner.txt")) else empty + 1
            if empty >= 3:
                _remove()
                empty = 0
                continue
            looks += 1
            if looks % 8 == 0:
                o = owner()
                if _left(o) and owner() == o:
                    _remove()
                    continue
            if time.time() - t0 > wait:
                return False
            time.sleep(2.0)


def _remove():
    for _ in range(20):
        try:
            os.chmod(LOCK, 0o777)      # Windows sometimes marks the folder read-only, and then it can't be removed
        except OSError:
            pass
        shutil.rmtree(LOCK, ignore_errors=True)
        if not os.path.isdir(LOCK):
            return True
        time.sleep(0.25)
    return False


def free(who):
    """Frees the lock if it is ours."""
    o = owner()
    if o is not None and o.lower().startswith(who.lower() + " :"):
        return _remove()
    return False


@contextlib.contextmanager
def held(who, what, wait=1800.0):
    if not take(who, what, wait):
        raise TimeoutError("the Unreal lock is still held by: %s" % owner())
    try:
        yield
    finally:
        free(who)
