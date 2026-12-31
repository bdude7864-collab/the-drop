"""THE DROP - copies changed C++ from the tree that builds to the one that is the copy, and with "demo" also into the public build's project.

    python tools/td_copy.py             TheDrop/Source/TheDrop -> unreal/Source/TheDrop
    python tools/td_copy.py demo        and -> C:\\TD_Build\\Demo\\TheDrop\\Source\\TheDrop

TheDrop.cpp and TheDrop.h differ between the first two by design and stay as they are. It prints what it copied, ready for tools\\td commit.
"""
import filecmp
import os
import shutil
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FROM = os.path.join(ROOT, "TheDrop", "Source", "TheDrop")
TO = [(os.path.join(ROOT, "unreal", "Source", "TheDrop"), {"TheDrop.cpp", "TheDrop.h"})]
if "demo" in sys.argv[1:]:
    TO.append((r"C:\TD_Build\Demo\TheDrop\Source\TheDrop", set()))

for to, but in TO:
    done = []
    for d, _, files in os.walk(FROM):
        for f in files:
            a = os.path.join(d, f)
            r = os.path.relpath(a, FROM)
            b = os.path.join(to, r)
            if r in but or not f.endswith((".cpp", ".h", ".cs")) or (os.path.exists(b) and filecmp.cmp(a, b, shallow=False)):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copyfile(a, b)
            done.append(r.replace("\\", "/"))
    print("%s: %d copied%s" % (os.path.relpath(to, ROOT) if to.startswith(ROOT) else to, len(done), "".join("\n   " + x for x in done)))
