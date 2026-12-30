"""THE DROP - plays missions through by script, one after the other, to see what they look like now and whether they still go through.

  import td_tour
  td_tour.queue("1.2 1.3 1.4")          puts them into the queue (td_queue); without a name: all of them. {mission: job}
  td_tour.report("u2701")               how it went: from when to when, what did not work, which pictures were taken (td_look.sheet shows them)
  td_tour.wander("2.2 2.3")             the same missions, but played by somebody who does not know them (TD_Wander): 40 s in every step in which one goes about freely
  td_tour.noticed("u2702")              what he noticed: where he was stuck, fell, stood in something or saw out of the world
"""
import re
import time

import td_look
import td_queue as q

MAPS = "/Game/TheDrop/Maps/"
# mission: level, command, seconds at the most
ALL = {
    "1.2": ("L_M1_TheEdge", "TD_M12 auto quit", 420), "1.3": ("L_M1_TheCourt", "TD_M13 auto quit", 480), "1.4": ("L_M1_Bus41", "TD_M14 auto quit", 600),
    "1.5": ("L_M1_DeadAir", "TD_M15 auto quit", 600), "1.6": ("L_M1_Aftershock", "TD_M16 auto quit", 600), "1.7": ("L_M1_CornerShop", "TD_M17 auto quit", 700),
    "1.8": ("L_M1_Cordon", "TD_M18 auto quit", 700), "2.1": ("L_M2_Permit", "TD_M21 auto quit", 700), "2.2": ("L_M2_StreetBelow", "TD_M22 auto quit", 700),
    "2.3": ("L_M2_UnderPavement", "TD_M23 auto quit", 700), "2.4": ("L_M2_OldLowBank", "TD_M24 auto quit", 700), "2.5": ("L_M2_BadAir", "TD_M25 auto quit", 700),
    "2.6": ("L_M2_FloodPulse", "TD_M26 auto quit", 950), "2.7": ("L_M2_River", "TD_M27 auto quit", 700), "2.8": ("L_M2_Pool", "TD_M28 auto quit", 600),
    "2.8b": ("L_M2_Cut", "TD_M28 auto quit", 600), "2.8c": ("L_M2_Edge", "TD_M28 auto quit", 600), "3.1": ("L_M3_BackDoor", "TD_M31 auto quit", 700),
    "3.2": ("L_M3_NightWork", "TD_M32 auto quit", 800), "3.3": ("L_M3_Cabin", "TD_M33 auto quit", 700), "3.4": ("L_M3_Cathedral", "TD_M34 auto quit", 800),
    "3.5": ("L_M3_BathtubRing", "TD_M35 auto quit", 800), "3.6": ("L_M3_TheosLine", "TD_M36 auto quit", 800), "3.7": ("L_M3_StoryBreaks", "TD_M37 auto quit", 800),
    "3.7b": ("L_M3_Stall", "TD_M37 auto quit", 600), "4.1": ("L_M4_LastSupplies", "TD_M41 auto quit", 900), "4.2": ("L_M4_Sump", "TD_M42 auto quit", 1100),
    "4.3": ("L_M4_Lake", "TD_M43 auto seen quit", 700), "4.4": ("L_M4_Storm", "TD_M44 auto quit", 700), "4.5": ("L_M4_WhiteFloor", "TD_M45 auto sling quit", 600),
    "4.5b": ("L_M4_OldStreet", "TD_M45 auto quit", 600), "4.5c": ("L_M4_Rim", "TD_M45 auto quit", 500), "4.6": ("L_M4_Hearing", "TD_M46 auto full quit", 600),
    "4.6b": ("L_M4_Daylight", "TD_M46 auto full quit", 400), "5.1": ("L_M5_FirstLine", "TD_M51 auto quit", 1000),
}
# other ways through a mission, only on demand: 4.5r he trusts the bad bolt, 4.6p and 4.6q the ending with half of the proof
OTHER = {
    "4.5r": ("L_M4_WhiteFloor", "TD_M45 auto risk quit", 600), "4.6p": ("L_M4_Hearing", "TD_M46 auto partial quit", 600), "4.6q": ("L_M4_Daylight", "TD_M46 auto partial quit", 400),
}
# in which steps of a mission one goes about freely
STEPS = {
    "1.3": "roof search gas ana crib lift", "1.4": "word over down shelf look rig", "1.5": "case over listen set lip", "1.6": "front shake gap reach prop wind clear", "1.7": "ring street wade under shove down climb out back",
    "1.8": "list paper clip descend mud below second last edge gate", "2.1": "meet ramp set table evening go", "2.2": "hang street survey place camp", "2.3": "morning stone anchor open down below signs",
    "2.4": "air down yard papers chapel camp", "2.5": "knock drift down fresh cache back", "2.6": "foot marks signs up rise wait down", "2.7": "gap tags signals bank over fix camp",
    "2.8": "follow wall crack pages line falls", "2.8b": "cut hide", "2.8c": "rim", "3.1": "crypt plate stone anchors brick timbers refuge bottom", "3.2": "tape level drill window shelf gap man heading",
    "3.3": "van path cabin ditch float lena second", "3.4": "camp window ropes sill void knot floor camp4 room", "3.5": "camp walk line up ring down", "3.6": "meet check over floor bolt rig slack pass sill",
    "3.7": "visitor table face lamp", "3.7b": "stall answer", "4.1": "empty lay blind bell look men", "4.2": "bank lamp line end brown slot share up air", "4.3": "float dark pipe read eye", "4.4": "lake pull smudge bank phone leave",
    "4.5": "wait falls bolt sill chapel", "4.5b": "yard steps row", "4.5c": "end hook over light", "4.6": "comes things stairs asks finding", "4.6b": "march edge bolt lamp night",
    "5.1": "check over hold come shelf change up lamp",
}
WRONG = ("NOT ", "STUCK", "refused", "held by", "no such", "missing", "stand-in")


def queue(names="", who="lead", size="1920x1080"):
    """At his own size of picture and quality; the frame rate goes into the log every ten seconds."""
    out = {}
    for n in names.split() or ALL:
        level, cmd, longest = ALL.get(n) or OTHER[n]
        out[n] = q.game("@%s TD_Later 5 %s,TD_RealLater 6 TD_Fps+10" % (size, cmd), shots=[], who=who, level=MAPS + level, seconds=longest, wait=longest + 90, grep=("[TD m", "[TD mission]", "[TD fps]", "[TD bus", "Fatal", "Assert", "Ensure"), last=900)
    return out


def faults(lines):
    """Each fault once. A prompt more than fifty metres away is only parked until its turn comes: that is no fault."""
    out, seen = [], set()
    for x in lines:
        far, kind = re.search(r"NOT up: (\d+) cm", x), re.sub(r"-?[\d.]+", "#", x)
        if kind in seen or (far and int(far.group(1)) > 5000):
            continue
        seen.add(kind)
        out.append(x)
    return out


def report(job, tail=6):
    j = q._state()["jobs"][job]
    if j["state"] != "done":
        return {"state": j["state"]}
    log = [str(x) for x in (j.get("result") or {}).get("log", [])]
    a, b = j["t1"], j.get("t2") or time.time()
    line = lambda x: x[x.find("[TD"):][:210] if "[TD" in x else x[-210:]
    fps = [(float(x.split("[TD fps] ")[1].split(",")[0]), line(x)) for x in log if "[TD fps]" in x]
    slow = sorted(fps)[:4]
    return {"fps": "%d times, middle %.0f" % (len(fps), sorted(f for f, _ in fps)[len(fps) // 2]) if fps else "", "slow": [x for _, x in slow], "from": time.strftime("%H:%M:%S", time.localtime(a)), "took": int(b - a), "shots": td_look.since(a, b), "what": [line(x) for x in log if "shot " in x and "[TD m" in x],
            "wrong": faults([line(x) for x in log if any(w in x for w in WRONG) or "Fatal" in x or "Ensure" in x])[:20], "end": [line(x) for x in log[-tail:]]}


def wander(names="", who="lead", seconds=40, size="1920x1080", dice=7):
    out = {}
    for n in names.split() or STEPS:
        level, cmd, _ = ALL[n]
        do, t = [], 6
        for step in STEPS[n].split():
            do += ["TD_RealLater %d %s+goto+%s" % (t, cmd.split()[0], step), "TD_RealLater %d TD_Wander+%d+%d" % (t + 3, seconds, dice)]
            t += seconds + 5
        out[n] = q.game("@%s TD_RealLater 5 TD_Fps+10,%s,TD_RealLater %d quit" % (size, ",".join(do), t), shots=[], who=who, level=MAPS + level, seconds=t + 60, wait=t + 150,
                        grep=("[TD wander]", " step: ", "[TD fps]", "Fatal", "Assert", "Ensure", "Accessed None"), last=400)
    return out


def noticed(job, most=40):
    j = q._state()["jobs"][job]
    if j["state"] != "done":
        return {"state": j["state"]}
    log = [str(x) for x in (j.get("result") or {}).get("log", [])]
    out, step = [], ""
    for x in log:
        if " step: " in x:
            step = x.split(" step: ")[1].split(";")[0].split(",")[0][:30]
        elif "[TD wander]" in x and " begins" not in x:
            out.append("%s | %s" % (step, x.split("[TD wander] ")[1][:230]))
        elif any(w in x for w in ("Fatal", "Assert", "Ensure", "Accessed None")):
            out.append("%s | %s" % (step, x[-230:]))
    fps = sorted((float(x.split("[TD fps] ")[1].split(",")[0]), x.split("[TD fps] ")[1][:150]) for x in log if "[TD fps]" in x)
    return {"took": int((j.get("t2") or time.time()) - j["t1"]), "n": len(out), "noticed": out[:most], "slow": [x for _, x in fps[:5]], "middle": fps[len(fps) // 2][0] if fps else 0}


def matrix(level, cmd, tries, who="lead", at=22, each=10, size="1920x1080"):
    """What a console variable is worth at one place: tries = ["", "r.X 0", "r.Y 1;r.Z 0"], each for ten seconds, and after each the old value again.
    The game itself says what the old values are, so give (new, old) pairs: ("r.X 0", "r.X 1")."""
    do, t = ["TD_RealLater %d TD_Fps+5" % (at - 5)], at
    for new, old in tries:
        for x in new.split(";"):
            do.append("TD_RealLater %d %s" % (t, x.strip().replace(" ", "+")))
        t += each
        for x in old.split(";"):
            do.append("TD_RealLater %d %s" % (t, x.strip().replace(" ", "+")))
        t += each
    return q.game("@%s %s,%s,TD_RealLater %d quit" % (size, cmd, ",".join(do), t + 2), shots=[], who=who, level=MAPS + level, seconds=t + 60, wait=t + 150, grep=("[TD fps]",), last=200)


def matrix_says(job, tries, at=22, each=10):
    j = q._state()["jobs"][job]
    if j["state"] != "done":
        return j["state"]
    import re
    log = [x for x in map(str, (j.get("result") or {}).get("log", [])) if "[TD fps]" in x]
    rows = [tuple(float(v) for v in re.search(r"\[TD fps\] ([\d.]+), .*? game ([\d.]+), draw ([\d.]+), gpu ([\d.]+)", x).groups()) for x in log]
    places = [re.search(r"; (\w+) at", x).group(1) for x in log]          # a mission that goes on by itself makes all of it worthless
    # two lines every ten seconds: the second one of each pair is after the change has settled
    out, base = [], None
    for i, (new, old) in enumerate(tries):
        a, b = rows[4 * i + 1:4 * i + 3], rows[4 * i + 3:4 * i + 5]
        mean = lambda r, k: sum(x[k] for x in r) / max(len(r), 1)
        out.append("%s: draw %.1f, gpu %.1f; without it draw %.1f, gpu %.1f" % (new, mean(a, 2), mean(a, 3), mean(b, 2), mean(b, 3)))
    return {"rows": len(rows), "first": rows[:2], "says": out, "places": sorted(set(places)), "left the first one after": next((i for i, p in enumerate(places) if p != places[0]), None)}


def ab(level, cmd, pairs, who="lead", at=22, each=3, times=6, size="1920x1080"):
    """The same question asked properly: (new, old) again and again, three seconds each, so that a laptop that gets warm does not answer it."""
    do, t = ["TD_RealLater %d TD_Fps+1" % (at - 2)], at
    for new, old in pairs:
        for _ in range(times):
            for x in (new, old):
                for y in x.split(";"):
                    do.append("TD_RealLater %d %s" % (t, y.strip().replace(" ", "+")))
                t += each
    return q.game("@%s %s,%s,TD_RealLater %d quit" % (size, cmd, ",".join(do), t + 1), shots=[], who=who, level=MAPS + level, seconds=t + 60, wait=t + 150, grep=("[TD fps]", "[TD later]"), last=900)


def ab_says(job, pairs, at=22, each=3, times=6):
    import re
    j = q._state()["jobs"][job]
    if j["state"] != "done":
        return j["state"]
    # the queue keeps the lines without their times: they stand in the game's own log
    import glob
    import os
    mark = pairs[0][0].split(";")[0].strip().replace(" ", "+")
    log = []
    for f in sorted(glob.glob(os.path.join(q.ROOT, "TheDrop", "Saved", "Logs", "TheDrop*.log")), key=os.path.getmtime, reverse=True)[:12]:
        lines = open(f, errors="replace").read().splitlines()
        if any("Command Line" in x and mark in x for x in lines):
            log = [x for x in lines if "[TD fps]" in x]
            break
    when = lambda x: (lambda m: 3600 * int(m.group(1)) + 60 * int(m.group(2)) + int(m.group(3)) + int(m.group(4)) / 1000.0)(re.search(r"(\d\d)\.(\d\d)\.(\d\d):(\d+)\]", x))
    rows = [(when(x),) + tuple(float(v) for v in re.search(r"\[TD fps\] ([\d.]+), .*? game ([\d.]+), draw ([\d.]+), gpu ([\d.]+)", x).groups()) for x in log]
    if not rows:
        return "no lines"
    zero, out = rows[0][0] - 1.0 - (at - 2), []       # the first line comes a second after the counting began
    t = at
    for new, old in pairs:
        have = [[], []]
        for _ in range(times):
            for k in (0, 1):
                have[k] += [r for r in rows if t + 1.4 <= r[0] - zero <= t + each + 0.4]
                t += each
        m = [[sum(r[c] for r in h) / max(len(h), 1) for c in (1, 3, 4)] for h in have]
        out.append("%s: %.1f fps, draw %.1f, gpu %.1f; %s: %.1f fps, draw %.1f, gpu %.1f (%d, %d seconds)" % ((new,) + tuple(m[0]) + (old,) + tuple(m[1]) + (len(have[0]), len(have[1]))))
    return out
