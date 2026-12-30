"""THE DROP - build the editor target and run the game for a check, from Blender's Python (or any Python on Windows).

    import td_play
    td_play.build()                                   -> {"rc", "errs", "tail"}
    td_play.play("TD_Pistol,TD_Shot 3.5", shots=["td_pistol_hands"], grep=["[TD pistol]"])

  play() backs up TheDrop/Saved/SaveGames/TD_Progress.sav, starts the game on L_M0_RopeLab with the console commands,
  waits for as many TD_Shot screenshots as names given (copied to review/<name>.png), closes the game, puts the save
  back (checked by hash) and returns the log lines that contain any of the grep strings.
"""
import glob
import hashlib
import os
import shutil
import subprocess
import time

BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")
PROJ = BASE + "/TheDrop"
ENGINE = "C:/Program Files/Epic Games/UE_5.8/Engine"
SAVE = PROJ + "/Saved/SaveGames/TD_Progress.sav"
SHOTS = PROJ + "/Saved/Screenshots/WindowsEditor"
LOG = PROJ + "/Saved/Logs/TheDrop.log"


def build(wait=180):
    out = BASE + "/tools/ubt_build.log"
    with open(out, "w") as log:
        p = subprocess.Popen([ENGINE + "/Build/BatchFiles/Build.bat", "TheDropEditor", "Win64", "Development",
                              "-Project=" + PROJ + "/TheDrop.uproject", "-WaitMutex", "-FromMsBuild"],
                             stdout=log, stderr=subprocess.STDOUT)
        for _ in range(wait):
            if p.poll() is not None:
                break
            time.sleep(1)
    tail = open(out, encoding="utf-8", errors="ignore").read().splitlines()
    return {"rc": p.poll(), "errs": [l[-220:] for l in tail if "error" in l.lower()][:6], "tail": tail[-2:]}


def _md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def play(cmds, shots=(), grep=("[TD ",), last=12, wait=115, seconds=0.0, level="/Game/TheDrop/Maps/L_M0_RopeLab"):
    """shots: names for review/<name>.png, one per TD_Shot in cmds. With no shots, the game runs for `seconds`."""
    bak = BASE + "/tools/td_progress_backup_play.sav"
    if os.path.exists(bak):   # a run that was cut off before it could put the save back: that copy is the real save
        shutil.copy2(bak, SAVE)
        os.remove(bak)
    had_save = os.path.exists(SAVE)
    if had_save:
        shutil.copy2(SAVE, bak)
        h0 = _md5(SAVE)
    # what a test changes in the player's settings (TD_Set, TD_Quality) is put back as well
    prefs = BASE + "/TheDrop/Saved/Config/WindowsEditor/GameUserSettings.ini"
    kept = open(prefs, "rb").read() if os.path.exists(prefs) else None
    before = set(glob.glob(SHOTS + "/TD_Shot*.png"))
    size = ["-ResX=1280", "-ResY=720"]
    if cmds.startswith("@"):              # "@1920x1080 TD_Later ...": a picture of that size, even where the desktop is smaller
        size, cmds = cmds[1:].split(" ", 1)
        size = ["-ResX=%s" % size.split("x")[0], "-ResY=%s" % size.split("x")[1], "-ForceRes"]
    p = subprocess.Popen([ENGINE + "/Binaries/Win64/UnrealEditor.exe", PROJ + "/TheDrop.uproject", level, "-game", "-windowed"] + size
                         + ["-TDNoHome", "-ExecCmds=" + cmds] + os.environ.get("TD_GAME_ARGS", "").split(),       # say, -dpcvars=r.X=1 for what can only be set at the start
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    for _ in range(wait):
        time.sleep(1)
        if p.poll() is not None:      # it closed itself (the command quit, or a crash)
            break
        if shots and len(set(glob.glob(SHOTS + "/TD_Shot*.png")) - before) >= len(shots):
            break
        if not shots and seconds > 0 and time.time() - t0 > seconds:
            break
    time.sleep(1)
    subprocess.run(["taskkill", "/PID", str(p.pid)], capture_output=True)
    for _ in range(100):
        if p.poll() is not None:
            break
        time.sleep(1)
    if p.poll() is None:   # it ignored the polite close: a stuck game would hold up every run after it
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        time.sleep(3)
    new = sorted(set(glob.glob(SHOTS + "/TD_Shot*.png")) - before, key=os.path.getmtime)
    saved = []
    for name, src in zip(shots, new):
        with open(src, "rb") as f, open(BASE + "/review/" + name + ".png", "wb") as g:   # a plain copy hardlinks
            g.write(f.read())
        saved.append(name + ".png")
    restored = None
    if p.poll() is not None and had_save:
        shutil.copy2(bak, SAVE)
        restored = _md5(SAVE) == h0
        os.remove(bak)
    if kept is not None and p.poll() is not None:
        with open(prefs, "wb") as g:
            g.write(kept)
    lines = open(LOG, encoding="utf-8", errors="ignore").read().splitlines()
    hits = [l.split("LogTemp: Display: ")[-1][:170] for l in lines if any(g in l for g in grep)]
    return {"shots": saved, "exited": p.poll() is not None, "save_restored": restored, "log": hits[-last:]}
