"""THE DROP - puts the committed brick and concrete tiles back into the Unreal project.

Run while no editor or game is open:  q.alone("blender/td_facade_old_tiles.py", who="facade")
Twelve files only: T_HC_Brick_* and T_HC_Concrete_*, the PNGs in export/textures (with the times they had, which
td_ue_textured_materials.py compares) and the assets in /Game/TheDrop/Textures/HC. They come out of the last commit as they are
there (git cat-file --filters, so neither the index nor any other file is touched). For when the new tiles of
td_facade_tiles.py have been imported and are not wanted.
"""
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import td_git  # noqa: E402

TIMES = {"Brick_BC": 1796527857.054, "Brick_N": 1796527859.068, "Brick_ORM": 1796527857.683,
         "Concrete_BC": 1796528387.690, "Concrete_N": 1796528389.984, "Concrete_ORM": 1796528388.390}
result = {}
for n, rel in [(n, "export/textures/T_HC_%s.png" % n) for n in TIMES] + [(n, "TheDrop/Content/TheDrop/Textures/HC/T_HC_%s.uasset" % n) for n in TIMES]:
    dst = os.path.join(ROOT, *rel.split("/"))
    before = os.path.getsize(dst)
    fd, tmp = tempfile.mkstemp(suffix=".tmp", dir=os.path.dirname(dst))
    with os.fdopen(fd, "wb") as f:
        p = subprocess.run([td_git.GIT, "cat-file", "--filters", "HEAD:" + rel], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=f,
                           stderr=subprocess.PIPE, timeout=120, creationflags=td_git.NO_WINDOW)
    size = os.path.getsize(tmp)
    if p.returncode or size < 100000:                  # a pointer file or an error, never the texture itself
        os.remove(tmp)
        result[rel[-24:]] = "left alone: %s" % p.stderr.decode("utf-8", "replace")[-200:]
        continue
    os.replace(tmp, dst)
    if rel.endswith(".png"):
        os.utime(dst, (TIMES[n], TIMES[n]))
    result[rel[-24:]] = [before, size]
result["time"] = time.strftime("%H:%M:%S")
