"""Unpacks review/q/push.zip (made by Claude's workspace, paths as in this repo) and says what changed."""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def unpack(name="push.zip"):
    changed = []
    with zipfile.ZipFile(os.path.join(ROOT, "review", "q", name)) as z:
        for n in z.namelist():
            if n.endswith("/") or ".." in n or os.path.isabs(n):
                continue
            path, data = os.path.join(ROOT, *n.split("/")), z.read(n)
            if os.path.exists(path):
                with open(path, "rb") as f:
                    if f.read() == data:
                        continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".new", "wb") as f:
                f.write(data)
            os.replace(path + ".new", path)      # the backup of the Documents folder may hold the old file open: this still works
            changed.append(n)
    return changed


def fresh(path, seconds=9.0):
    """Google Drive's backup links every new file within a second, and a linked file cannot be fetched. This keeps putting a new copy in its place for a while."""
    import threading
    import time
    data = open(path, "rb").read()

    def run():
        end = time.time() + seconds
        while time.time() < end:
            try:
                with open(path + ".new", "wb") as f:
                    f.write(data)
                os.replace(path + ".new", path)
            except OSError:
                pass
            time.sleep(0.03)
    threading.Thread(target=run, daemon=True).start()


def offer(paths, name="offer.tmp", seconds=12.0):
    """Packs files of the project (paths inside THE_DROP) into review/q/<name> and keeps it fresh, ready to be fetched."""
    import zipfile
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    target = os.path.join(root, "review", "q", name)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in paths:
            z.write(os.path.join(root, f), f)
    fresh(target, seconds)
    return target, os.path.getsize(target)
