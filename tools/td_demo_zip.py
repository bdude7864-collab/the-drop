"""THE DROP - packs the released build into the zip that goes on the release page, with the short read-me on top, and reads it back.

    python tools/td_demo_zip.py 0.1.0

The big container is packed already, so it is only stored; that keeps this under a minute. GitHub takes files up to 2 GiB.
"""
import hashlib
import os
import sys
import time
import zipfile

VERSION = sys.argv[1] if len(sys.argv) > 1 else "0.1.0"
FROM = r"C:\TD_Build\Demo\Out_Shipping\Windows"
TO = r"C:\TD_Build\Demo\THE_DROP_v%s_Windows.zip" % VERSION
READ_ME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "READ_ME_FIRST.txt")
t = time.time()
n = 0
with zipfile.ZipFile(TO, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    z.write(READ_ME, "THE_DROP/READ_ME_FIRST.txt")
    for d, _, files in os.walk(FROM):
        for f in files:
            p = os.path.join(d, f)
            if f.startswith("Manifest_") or f.endswith(".pdb") or "\\Saved\\" in p:
                continue
            z.write(p, "THE_DROP/" + os.path.relpath(p, FROM).replace("\\", "/"), zipfile.ZIP_STORED if f.endswith((".ucas", ".pak")) else None)
            n += 1
size = os.path.getsize(TO)
print("%d files, %.0f MiB, %s 2 GiB, %.0f s" % (n, size / 2**20, "under" if size < 2**31 else "OVER", time.time() - t))
with zipfile.ZipFile(TO) as z:
    print("damaged:", z.testzip())
    print("on top:", sorted({i.filename.split("/")[1] for i in z.infolist()}))
h = hashlib.sha256()
with open(TO, "rb") as f:
    for b in iter(lambda: f.read(1 << 24), b""):
        h.update(b)
print("sha256", h.hexdigest(), "%.0f s" % (time.time() - t))
