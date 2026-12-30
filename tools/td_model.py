"""THE DROP - runs one of our model scripts on this laptop, inside Blender and without changing Blender.

  tools\\td model blender/shaft31/td_shaft31.py Lining            writes what the script writes: export/shaft31/SM_Shaft31_Lining.fbx

The scripts were written on a Linux machine with OpenCV, SciPy, Pillow, scikit-image and g++. Here the ray library is compiled once by Visual Studio, and the four packages lie in tools/pylib (not in git; with the
owner's yes of 28 December 2026 from pypi.org, checksums compared, scanned by Defender; NumPy is Blender's own). How to get them again, into an empty folder and scanned before the second line:
  python -I -m pip --isolated download --only-binary :all: --index-url https://pypi.org/simple -c <file with numpy==2.3.4> -d <folder> scipy opencv-python-headless pillow scikit-image
  python -I -m pip --isolated install --no-index --no-deps --target tools/pylib <every wheel but numpy's>
Without that folder stand-ins take over: importing the packages works, and whoever really uses them is told which function is missing. Only the search for the nearest point (cKDTree) is replaced, by a slow one.
"""
import glob
import hashlib
import importlib.abc
import importlib.machinery
import os
import re
import runpy
import subprocess
import sys
import traceback
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
WORK = ROOT + "/TheDrop/Saved/ModelWork"
RAYS = ROOT + "/blender/garage/td_garage_rays.cpp"


# ------------------------------------------------------------------ outside: the ray library, then Blender
def rays():
    """td_garage_lib.py looks for its library under this name and calls g++ only if it is not there."""
    lib = "rays_%s.so" % hashlib.md5(open(RAYS, "rb").read()).hexdigest()[:8]
    if os.path.exists(WORK + "/" + lib):
        return
    os.makedirs(WORK, exist_ok=True)
    found = sorted(glob.glob("C:/Program Files*/Microsoft Visual Studio/*/*/VC/Auxiliary/Build/vcvars64.bat"))
    if not found:
        raise RuntimeError("no Visual Studio to compile " + RAYS)
    text = open(RAYS, encoding="utf-8").read()
    names = sorted(set(re.findall(r"^\s*(?:void|int|float)\s+(\w+)\s*\(", text[text.index('extern "C"'):], re.M)))
    open(WORK + "/rays.def", "w").write("EXPORTS\n" + "".join("  %s\n" % n for n in names))
    open(WORK + "/rays.bat", "w").write('@echo off\ncall "%s" >nul 2>nul\ncd /d "%s"\ncl /nologo /O2 /fp:fast /arch:AVX2 /EHsc /std:c++17 /DNOMINMAX /LD "%s" /Fe:%s /link /DEF:rays.def\n'
                                        % (found[-1], WORK, RAYS, lib))
    r = subprocess.run(["cmd", "/c", os.path.normpath(WORK + "/rays.bat")], capture_output=True, text=True, errors="replace")
    if not os.path.exists(WORK + "/" + lib):
        raise RuntimeError("the ray library was not built: " + (r.stdout + r.stderr)[-600:])


def run(blender, script, args, last=25):
    rays()
    env = dict(os.environ, TD_GARAGE_TMP=os.environ.get("TD_GARAGE_TMP", WORK))
    r = subprocess.run([blender, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", os.path.abspath(script), *args],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env)
    for x in [x for x in r.stdout.splitlines() if x.strip() and not x.startswith(("FBX export", "export finished", "Blender "))][-last:]:
        print(x[:260])
    return 1 if "Traceback (most recent call last)" in r.stdout else r.returncode


# ------------------------------------------------------------------ inside Blender
def nearest():
    import numpy as np

    class KDTree:
        def __init__(self, data, *a, **k):
            self.data = np.asarray(data, np.float64)
            self.n, self.m = self.data.shape

        def query(self, x, k=1, distance_upper_bound=np.inf, **kw):
            x = np.asarray(x, np.float64)
            q, sq = x.reshape(-1, self.m), (self.data ** 2).sum(1)
            D, I = np.empty((len(q), k)), np.empty((len(q), k), np.int64)
            step = max(1, int(3e7 // max(1, self.n)))
            for a in range(0, len(q), step):
                b = q[a:a + step]
                d2 = (b ** 2).sum(1)[:, None] - 2.0 * b @ self.data.T + sq[None]
                i = np.argpartition(d2, k - 1, 1)[:, :k]
                d = np.sqrt(((b[:, None] - self.data[i]) ** 2).sum(-1))
                o = np.argsort(d, 1)
                D[a:a + step], I[a:a + step] = np.take_along_axis(d, o, 1), np.take_along_axis(i, o, 1)
            far = D > distance_upper_bound
            D[far], I[far] = np.inf, self.n
            tail = () if k == 1 else (k,)
            return D.reshape(x.shape[:-1] + tail), I.reshape(x.shape[:-1] + tail)

    return KDTree


REAL = {"scipy.spatial.cKDTree": nearest, "scipy.spatial.KDTree": nearest}


class Missing(types.ModuleType):
    __path__ = []

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        full = self.__name__ + "." + name
        return REAL[full]() if full in REAL else Missing(full)

    def __call__(self, *a, **k):
        raise RuntimeError("%s is needed here, and that package is not installed" % self.__name__)


class Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        return importlib.machinery.ModuleSpec(name, self, is_package=True) if name.split(".")[0] in ("cv2", "scipy", "PIL") else None

    def create_module(self, spec):
        return Missing(spec.name)

    def exec_module(self, module):
        pass


def inside():
    sys.meta_path.append(Finder())
    sys.argv = sys.argv[sys.argv.index("--") + 1:]
    sys.path.insert(0, os.path.dirname(sys.argv[0]))
    sys.path.append(ROOT + "/tools/pylib")
    try:
        runpy.run_path(sys.argv[0], run_name="__main__")
    except SystemExit:
        pass
    except Exception:  # noqa: Blender would go on as if nothing had happened
        traceback.print_exc()


if __name__ == "__main__":
    inside()
