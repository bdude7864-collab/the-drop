"""THE DROP - the offline tests of the rules (unreal/RopeTests) with the compiler of this laptop.

  tools\\td rules                 all of them, about a minute
  tools\\td rules mission35 rig   only those whose name holds one of the words

unreal/RopeTests/build_and_run.sh stays the one list of what belongs together: its g++ lines are read here and given to Visual Studio's cl, without the runs under the sanitizers,
which that compiler does not have. What it builds lies under TheDrop/Intermediate and is in nobody's way: no Unreal, no queue.
"""
import concurrent.futures
import glob
import os
import re
import shlex
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "unreal", "RopeTests")
OUT = os.path.join(ROOT, "TheDrop", "Intermediate", "RopeTests")
FLAGS = ["/nologo", "/std:c++17", "/permissive-", "/O2", "/W3", "/utf-8", "/EHs-c-", "/GR-", "/D_HAS_EXCEPTIONS=0", "/D_USE_MATH_DEFINES", "/D_CRT_SECURE_NO_WARNINGS"]


def compiler():
    """The environment that Visual Studio's own setup file makes, or None."""
    found = sorted(glob.glob(r"C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat"))
    if not found:
        return None
    said = subprocess.run('cmd /s /c ""%s" >nul 2>&1 && set"' % found[-1], capture_output=True, text=True, errors="replace").stdout
    env = dict(x.split("=", 1) for x in said.splitlines() if "=" in x)
    return env if "INCLUDE" in env else None


def lines():
    """(name, sources, folders for headers) of every test in the shell script."""
    with open(os.path.join(HERE, "build_and_run.sh"), encoding="utf-8") as f:
        text = f.read().replace("\\\n", " ")
    v, tests = {"HERE": HERE.replace("\\", "/"), "OUT": "OUT"}, []

    def full(s):
        return re.sub(r"\$\{?(\w+)\}?", lambda m: v.get(m.group(1), ""), s)

    for x in text.splitlines():
        x = x.strip()
        m = re.match(r'(\w+)="(.*?)"', x)
        if m and m.group(1) not in ("HERE", "OUT"):
            v[m.group(1)] = full(m.group(2))
        elif x.startswith("g++") and "fsanitize" not in x:
            w = shlex.split(full(x))
            tests.append((os.path.basename(w[w.index("-o") + 1]), [y for y in w if y.endswith(".cpp")], [y[2:] for y in w if y.startswith("-I")]))
    return tests


def one(test, env):
    name, sources, heads = test
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    exe = os.path.join(d, name + ".exe")
    if os.path.exists(exe):
        os.remove(exe)                                                       # an old one must not pass for the new one
    c = subprocess.run(["cl"] + FLAGS + ["/I" + os.path.normpath(h) for h in heads] + [os.path.normpath(s) for s in sources] + ["/Fo" + d + "\\", "/Fe" + exe],
                       capture_output=True, text=True, errors="replace", env=env, shell=True, cwd=d)
    if not os.path.exists(exe):
        return name, None, "\n".join([x for x in c.stdout.splitlines() if "error" in x][:4]) or c.stdout[-400:] + c.stderr[-400:]
    r = subprocess.run([exe], capture_output=True, text=True, errors="replace", cwd=HERE)
    return name, r.returncode, (r.stdout + r.stderr).strip()


def run(words=()):
    env = compiler()
    if env is None:
        print("Visual Studio's compiler was not found")
        return 2
    tests = [t for t in lines() if not words or any(w in t[0] for w in words)]
    passed, bad = 0, 0
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for name, code, said in pool.map(lambda t: one(t, env), tests):
            n = re.findall(r"(\d+)[^\d\n]*(?:passed|ok\b)", said)
            passed += int(n[-1]) if n and code == 0 else 0
            if code == 0:
                continue
            bad += 1
            print("== %s: %s" % (name, "does not compile" if code is None else "FAILED (%s)" % code))
            told = said.splitlines()
            print("   " + "\n   ".join([x for x in told if "FAIL" in x or "stuck" in x][:12] + told[-3:])[:2000])
    print("%d programs, %d of them wrong, %d checks passed" % (len(tests), bad, passed))
    return 1 if bad else 0
