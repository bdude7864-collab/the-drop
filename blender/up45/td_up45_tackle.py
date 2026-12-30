"""THE DROP - mission 4.5: the tackle: the hook that comes down over the edge, the sawn end of the last rope, the sling round the rock, the post at the edge that the lantern hangs on.

  python3 blender/up45/td_up45_tackle.py [Hook,RopeEnd,Sling,Lantern_Post]            writes export/up45/SM_Up45_<name>.fbx, T_Up45_<name>_*

Hook: origin in the eye at its top; the loop of the cable that holds it goes up from there to z +137 mm, where the drawn cable begins. RopeEnd: origin at its top, it hangs down 70 cm.
Sling: origin where the karabiner hangs, x away from the rock; its strands go up and to both sides and end behind x -50 mm. Lantern_Post: origin on the ground in the
middle of its tube; a bolt sticks out of its clamp towards +y in Unreal, and SM_TD_Camp_Lantern hangs on it with its foot at (0, 85, 620) mm. Millimetres here, y the other way round than in Unreal."""
import sys

from td_up45_kit import FIRA, F, G, KRABS, PI, TAU, V3, bake, cells, coat, edges, fbm, krab, math, mud, np, paint_krabs, read, rng, rot, scrapes, sm, spline, strap, unit, webbing, words, write

YELLOW = (0.50, 0.37, 0.018)
AY, AX = rot((1, 0, 0), 90), rot((0, 1, 0), 90)


def loft(m, part, P, side, a, b, nv=20, **k):
    """A bar along a path in one plane; side: the normal of that plane. a, b: half its thickness in the plane and across it, a number for each point."""
    P = np.asarray(P, float)
    T = unit(np.gradient(P, axis=0))
    S = np.broadcast_to(np.asarray(side, float), P.shape)
    N = np.cross(S, T)
    th = np.linspace(0, TAU, nv + 1)
    c, s = np.cos(th), np.sin(th)
    c, s = np.sign(c) * np.abs(c) ** 0.82, np.sign(s) * np.abs(s) ** 0.82
    X = P[:, None] + N[:, None] * (a[:, None] * c)[..., None] + S[:, None] * (b[:, None] * s)[..., None]
    u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.hypot(np.diff(c), np.diff(s)))])
    r = float(np.mean((a + b) / 2))
    L = np.stack([np.repeat(u[:, None], nv + 1, 1), np.repeat(th[None], len(P), 0), np.zeros((len(P), nv + 1))], -1)
    m.grid(part, X, np.stack([np.repeat(u[:, None], nv + 1, 1), np.repeat(v[None] * r, len(P), 0)], -1), L, **k)


# ------------------------------------------------------------------ the hook
BOWL, SEC = V3(-1, 0, -260), 31.0


def bowl(f):
    """The middle of the hook's bar at an angle f from its lowest point, towards its back."""
    return BOWL + SEC * V3(math.sin(f), 0, -math.cos(f))


STROPS = ((-0.50, 448.0, 16.0, 0.7, 1), (0.42, 322.0, -26.0, -0.9, 0))    # place in the bowl, length, how far it hangs aside, its turn, the colour of its thread


def strop(m, i, f, long, aside, turn):
    """A band sewn to a loop: over the bar of the hook, both sides sewn together below it, round the karabiner."""
    C, inw, tau = bowl(f), V3(-math.sin(f), 0, math.cos(f)), V3(math.cos(f), 0, math.sin(f))
    ra, rb = 16.6, 14.8
    end = V3(C[0] + aside, 11.0 * (1 - 2 * i), C[2] - long + 104)
    far = np.linalg.norm(end - C)
    half = []                                                          # (middle, half the distance of the two sides, direction of the width)
    for t in np.concatenate([np.linspace(0, 0.30, 22)[1:], np.linspace(0.30, 1, 26)[1:]]):
        g = turn * float(sm(0.02, 1.0, t))
        e = float(sm(0, 0.12, t))
        s = tau * (1 - e) + V3(1, 0, 0) * e
        s = unit(np.array([s[0] * math.cos(g), math.sin(g), s[2]]))
        half.append((C + (end - C) * V3(sm(0, 1, t), sm(0, 1, t), t), 1.5 + (rb - 1.5) * float(sm(70, 0, t * far)) ** 1.4 + 5.3 * float(sm(34, 0, (1 - t) * far)) ** 1.3, s))
    w = np.linspace(0, PI / 2, 9)[1:]
    legs = []
    for sg in (1, -1):
        over = [(C + inw * ra * math.cos(x) + V3(0, sg * rb * math.sin(x), 0), tau) for x in w]
        legs.append(over + [(c + sg * h * unit(np.cross(V3(0, 0, 1), s)), s) for c, h, s in half])
    s = half[-1][2]
    off = unit(np.cross(V3(0, 0, 1), s))
    under = [(end - off * 6.8 * math.sin(x) - V3(0, 0, 6.8 * math.cos(x)), s) for x in np.linspace(-PI / 2, PI / 2, 11)[1:-1]]
    run = legs[1][::-1] + [(C + inw * ra, tau)] + legs[0] + under + [legs[1][-1]]
    strap(m, "Hook", "strop%d" % i, np.array([p for p, _ in run]), np.array([s for _, s in run]), 16.0, 2.4, 1.1)
    krab(m, "Hook", rot((0, 0, 1), math.degrees(math.atan2(s[1], s[0])) + 90 + 9 * (1 - 2 * i)), end + V3(0, 0, -1.6), 1.0)
    c, _, s = half[16]                                                 # a label, one side of it sewn in
    off = unit(np.cross(V3(0, 0, 1), s))
    m.slab("label%d" % i, np.array([(-13, -20), (13, -20), (13, 20), (-13, 20)], float), [], 0.7, 0.15,
           lambda p, h: c + (p[:, :1] + 12) * s + p[:, 1:2] * V3(0, 0, 1) + (h + 2.7 + 5.0 * sm(0, 14, p[:, 0]) ** 2)[:, None] * off, step=4.0, obj="Hook", dens=1.4)


def hook(m):
    k = dict(obj="Hook", dens=1.0)
    t = np.linspace(0, TAU, 45)
    # the eye, the loop of the cable through it, the thimble, the sleeve that is pressed on
    m.tube("eye", np.stack([23 * np.sin(t), 0 * t, 23 * np.cos(t)], 1), 9.0, 18, caps=False, **k)
    q = spline(np.array([(0, -5.6, 72), (0, -8, 58), (0, -15.5, 36), (0, -15, 17), (0, 0, 6.5), (0, 15, 17), (0, 15.5, 36), (0, 8, 58), (0, 5.6, 72), (0, 5.5, 88), (0, 5.0, 101), (0, 1.5, 116), (0, 0, 128), (0, 0, 137)], float), 74)
    m.tube("wire", q, 5.0, 12, obj="Hook", dens=1.6)
    m.tube("wire", [(0, -5.6, 70), (0, -5.6, 90), (0.6, -6.2, 109)], 5.0, 12, obj="Hook", dens=1.6)
    i = (q[:, 2] < 61) & (np.arange(len(q)) < 50)
    d = np.gradient(q[i], axis=0)
    strap(m, "Hook", "thimble", q[i] + unit(np.stack([0 * d[:, 0], -d[:, 2], d[:, 1]], 1)) * 5.9, V3(1, 0, 0), 13.0, 1.8, 1.4)
    m.box("ferrule", (0, 0, 82), (17, 27, 42), 8, seg=3, **k)
    # the ball in two halves, the boss under the eye, the swivel
    a = np.linspace(-PI / 2 + 0.34, PI / 2 - 0.34, 34)
    r, z = 74 * np.cos(a), -92 + 74 * np.sin(a)
    r = r - 3.0 * np.exp(-((z + 92) / 1.6) ** 2)
    m.lathe("ball", np.concatenate([[(0.01, z[0])], np.stack([r, z], 1), [(0.01, z[-1])]]), 52, smooth=50, cuts=(1, 17, 34), **k)
    m.lathe("eye", [(27, -28), (27, -18), (23, -13), (14, -12), (0.01, -12)], 28, smooth=35, **k)
    for s in (0.55, 0.55 + PI):                                        # two bolts that hold the halves together
        m.lathe("steel", [(17, 6), (17, 12.5), (15.5, 14), (0.01, 14)], 6, rot((0, 0, 1), math.degrees(s)) @ AX, (math.cos(s) * 63, math.sin(s) * 63, -92), smooth=25, **k)
    m.lathe("steel", [(0.01, -190), (24, -190), (30, -186), (30, -174), (27, -170), (27, -164), (33, -161), (33, -150)], 40, smooth=35, **k)
    for s in np.arange(6) / 6 * TAU:
        m.lathe("steel", [(5, 0), (5, 4), (4, 5), (0.01, 5)], 6, rot((0, 0, 1), math.degrees(s)) @ AX, (29 * math.cos(s), 29 * math.sin(s), -180), smooth=25, **k)
    # the hook itself, thick in its bowl and thin at its point
    P = np.array([(0, 0, -184), (0, 0, -204), (9, 0, -221), (24, 0, -238)] + [tuple(bowl(f)) for f in (1.45, 1.0, 0.5, 0.0, -0.5, -1.0, -1.45)] + [(-35, 0, -246), (-43, 0, -233)], float)
    c, u, at = spline(P, 74), np.linspace(0, 1, 74), [0, 0.08, 0.20, 0.42, 0.62, 0.80, 0.93, 0.985, 1]
    loft(m, "hook", c, V3(0, 1, 0), np.interp(u, at, [13, 13, 13.5, 16, 16.5, 13, 9, 6.5, 3.0]), np.interp(u, at, [13, 13, 12, 12.5, 13.5, 11, 8, 6.0, 3.0]), 26, **k)
    d = unit(c[-1] - c[-2])
    m.lathe("hook", [(3.4, -0.5), (2.4, 1.2), (0.01, 1.8)], 16, np.stack([np.cross(V3(0, 1, 0), d), V3(0, 1, 0), d], 1), c[-1], smooth=60, **k)
    # the latch: sheet metal on a pin through the neck, its end inside the point
    a, b = V3(-3, 0, -211), V3(-35.5, 0, -240.5)
    d = unit(b - a)
    n = np.cross(d, V3(0, 1, 0))
    L = np.linalg.norm(b - a)
    o = np.array([(-6, -15.5), (10, -15.5), (L - 6, -9.5), (L + 2, -6), (L + 2, 6), (L - 6, 9.5), (10, 15.5), (-6, 15.5)], float)
    m.slab("latch", o, [], 2.2, 0.7, lambda p, h: a + p[:, :1] * d + p[:, 1:2] * V3(0, 1, 0) + (h + 4 + 3.0 * np.sin(np.clip(p[:, 0] / L, 0, 1) * PI))[:, None] * n, step=3.0, **k)
    for s in (-1, 1):
        e = np.array([(-7, -9), (9, -9), (13, 5), (-7, 5)], float)
        m.slab("latch", e, [], 2.2, 0.6, lambda p, h, s=s: a + p[:, :1] * d + p[:, 1:2] * n + (h + s * 15.0)[:, None] * V3(0, 1, 0), step=3.0, **k)
    m.lathe("steel", [(0.01, -21), (6.5, -21), (7, -20), (7, -17), (4, -16.8), (4, 16.8), (7, 17), (7, 20), (6.5, 21), (0.01, 21)], 14, AY, a - n * 1.5, smooth=35, **k)
    t = np.linspace(0, TAU * 5, 90)
    m.tube("steel", a - n * 1.5 + 5.8 * np.cos(t)[:, None] * d + 5.8 * np.sin(t)[:, None] * n + np.linspace(-6, 6, 90)[:, None] * V3(0, 1, 0), 0.9, 6, obj="Hook", dens=0.8)
    for i, (f, long, aside, turn, _) in enumerate(STROPS):
        strop(m, i, f, long, aside, turn)


def paint_hook(A):
    p, l = A.p, A.l
    e = edges(A)
    n1, n2, n3 = fbm(p, 60, 1), fbm(p, 15, 2), fbm(p, 2.6, 3, 3)
    A.lay(np.ones(A.k, F), (0.06, 0.06, 0.06), 0.8, 0.0)
    # the cable, its sleeve, the thimble
    w = A.on("wire")
    twist = np.sin(l[:, 1] * 6 + l[:, 0] * TAU / 58.0)
    A.lay(w, (0.135, 0.130, 0.122), 0.50, 0.8)
    A.h += w * (0.40 * twist + 0.06 * np.sin(l[:, 1] * 36 - l[:, 0] * TAU / 14))
    A.lay(w * sm(0.2, -0.8, twist) * 0.8, (0.026, 0.022, 0.018), 0.85, 0.1)
    A.lay(w * sm(0.0, 0.4, n1 + 0.5 * n3) * 0.5, (0.100, 0.052, 0.028), 0.88, 0.1)
    s = A.on("ferrule")
    A.lay(s, (0.235, 0.233, 0.226), 0.55, 0.6)
    A.h -= s * 0.35 * sm(1.0, 0.3, np.abs((p[:, 2] - 82) % 13 - 6.5))
    A.lay(s * sm(-0.1, 0.4, n2), (0.120, 0.116, 0.105), 0.78, 0.3)
    s = A.on("thimble", "latch")
    A.lay(s, (0.250, 0.250, 0.245), 0.48, 0.75)
    A.lay(s * sm(0.05, 0.35, n2 + 0.5 * n3), (0.125, 0.066, 0.034), 0.86, 0.15)
    s = A.on("steel", "eye")
    A.lay(s, (0.120, 0.115, 0.108), 0.52, 0.65)
    A.lay(s * sm(-0.05, 0.35, n2 + 0.4 * n3), (0.092, 0.047, 0.026), 0.88, 0.1)
    A.lay(s * sm(0.35, 0.8, e) * 0.8, (0.260, 0.255, 0.245), 0.40, 0.85)
    # yellow paint on the ball and the hook: gone from the bowl, the point, all round the ball's belly where it knocks against things
    on = A.on("ball", "hook")
    inner = A.on("hook") * sm(8, -3, np.hypot(p[:, 0] - BOWL[0], p[:, 2] - BOWL[2]) - 18) * sm(-236, -248, p[:, 2])
    point = A.on("hook") * sm(-28, -38, p[:, 0]) * sm(-262, -240, p[:, 2])
    belly = A.on("ball") * (0.55 * np.exp(-((p[:, 2] + 104) / 26) ** 2) + 0.35 * sm(-140, -160, p[:, 2]))
    worn = sm(0.42, 0.60, np.maximum(np.maximum(inner, point), belly) + 0.55 * n1 + 0.65 * n2 + 0.45 * n3)
    knock = scrapes(p[:, [0, 2, 1]] @ rot((0, 0, 1), 62).astype(F), 9, 0.22, 60.0, 1.1)
    coat(A, on, YELLOW, 11, np.maximum(e, 0.25), 0.10, np.maximum(worn, knock), 0.62, 0.30, 0.55, size=5.5)
    A.lay(np.maximum(inner, 0.6 * point) * on * sm(-0.25, 0.1, n2 + 0.3), (0.270, 0.265, 0.255), 0.34, 0.9)
    px = 8.0
    im = np.zeros((int(30 * px), int(120 * px)), F)
    words(im, px, "1 t   13 kg", 60, 22, 19, FIRA % "Bold", gap=0.8)
    a = np.arctan2(p[:, 1], p[:, 0])
    for turn in (0.0, PI):                                             # cast into the ball's upper half, on both sides
        d = np.angle(np.exp(1j * (a - turn + PI / 2)))
        A.h += 1.1 * read(im, px, 60 + d * 62, 15 - (p[:, 2] + 62)) * A.on("ball") * (np.abs(d) < 1.0) * (p[:, 2] > -78) * (p[:, 2] < -46)
    grease = A.on("steel", "ball", "hook") * np.exp(-((p[:, 2] + 190) / 16) ** 2)
    A.lay(np.clip(grease * (0.9 + 1.2 * n2), 0, 0.9), (0.026, 0.022, 0.017), 0.46, 0.0)
    # strops, thread, labels
    for i, (f, long, _, _, pale) in enumerate(STROPS):
        on = A.on("strop%d" % i)
        webbing(A, on, (0.250, 0.020, 0.018), 60 + i, 16.0)
        u = p[:, 2] - bowl(f)[2] + 4
        for a_, b_ in ((-62, -118), (182 - long, 130 - long)):
            zig = np.abs(((u / 7.0) % 1) * 2 - 1) * 11.5 - 5.75
            st = on * (u < a_) * (u > b_) * np.maximum(sm(0.9, 0.3, np.abs(l[:, 1] - zig)), sm(0.9, 0.3, np.abs(np.abs(l[:, 1]) - 6.0)))
            A.lay(st * 0.9, (0.220, 0.208, 0.175) if pale else (0.035, 0.030, 0.028), 0.86)
            A.h += st * 0.35
        la = A.on("label%d" % i)
        im = np.zeros((int(40 * 20), int(26 * 20)), F)
        for y, s, h in ((9, "22 kN", 5.2), (18, "%d cm" % round(long / 10), 4.0), (26, "keep dry", 3.0), (34, "0%d / 18" % (4 + 3 * i), 3.0)):
            words(im, 20, s, 13, y, h, FIRA % "Medium", gap=0.2)
        A.lay(la, (0.245, 0.236, 0.208), 0.88)
        A.lay(la * read(im, 20, l[:, 0] + 13, 20 - l[:, 1]) * 0.85, (0.045, 0.042, 0.040), 0.86)
        A.lay(la * np.clip(0.30 + 1.0 * n1 + 0.8 * n2, 0, 0.7), (0.105, 0.088, 0.064), 0.92)
    paint_krabs(A)
    A.lay(np.clip(0.10 + 0.9 * n1 + 0.5 * n2, 0, 0.42) * ~w, (0.080, 0.067, 0.050), 0.90, 0.0)
    A.lay(sm(0.60, 0.15, A.ao) * 0.6, (0.036, 0.030, 0.023), 0.90, 0.0)
    A.h += 0.04 * n3


# ------------------------------------------------------------------ the sawn end
RR, SHEATH, LONG = 5.5, 634.0, 700.0


def line(s):
    """The rope's middle at s millimetres from its top."""
    s = np.asarray(s, float)
    return np.stack([15 * (s / LONG) ** 2.2 + 5 * np.sin(s / 140) * (s / LONG), 9 * np.sin(s / 210) * (s / LONG) ** 1.3, -s], -1)


def hair(m, part, at, d, long, r, g, curl=0.45):
    """One thread that stands off, thin and bent."""
    a = unit(d + g.normal(0, curl, 3))
    b = unit(a + g.normal(0, curl, 3) + V3(0, 0, -0.35))
    m.tube(part, [at, at + a * long * 0.4, at + a * long * 0.4 + b * long * 0.35, at + a * long * 0.4 + b * long * 0.6 + g.normal(0, 0.05 * long, 3)], [r, r, r * 0.8, r * 0.4], 3, obj="RopeEnd", dens=0.5)


def ropeend(m):
    k = dict(obj="RopeEnd")
    g = rng(12)
    # the sheath: pushed back, so it stands in folds before its end, which is ragged
    s = np.concatenate([np.linspace(0, 520, 66), np.linspace(520, SHEATH, 70)[1:]])
    n = 28
    th = np.linspace(0, TAU, n + 1)
    e = sm(560, SHEATH, s)
    r = RR + 1.5 * e + 0.75 * e * np.sin((SHEATH - s) / 2.1) + 0.9 * sm(SHEATH - 7, SHEATH, s)
    c, d = line(s), unit(np.gradient(line(s), axis=0))
    a = unit(np.cross(d, V3(0, 1, 0)))
    b = np.cross(d, a)
    X = c[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])
    rag = 3.0 * np.sin(3 * th + 0.6) + 2.2 * np.sin(5 * th + 2.0) + 1.5 * np.sin(8 * th)
    X[:, :, 2] -= (rag * sm(SHEATH - 26, SHEATH, s)[:, None])
    along = np.repeat(s[:, None], n + 1, 1)
    L = np.stack([along, np.broadcast_to(th, along.shape), 0 * along], -1)
    for i, j, dens in ((0, 60, 0.8), (59, len(s), 1.5)):
        m.grid("sheath", X[i:j], np.stack([along, th * RR + 0 * along], -1)[i:j], L[i:j], dens=dens, smooth=70, **k)
    inn = c[-24:, None] + (r[-24:, None, None] - 0.9) * (np.cos(th)[None, :, None] * a[-24:, None] + np.sin(th)[None, :, None] * b[-24:, None])
    inn[:, :, 2] -= rag * sm(SHEATH - 26, SHEATH, s[-24:])[:, None]
    m.grid("sheath", inn, np.stack([along, th * RR + 0 * along], -1)[-24:], L[-24:], flip=True, dens=0.6, smooth=70, **k)
    # the core: thirteen strands of three plies, white, coming apart
    s = np.concatenate([np.linspace(SHEATH - 30, SHEATH, 5)[:-1], np.linspace(SHEATH, LONG, 26)])
    c, d = line(s), unit(np.gradient(line(s), axis=0))
    for i, (rr, t) in enumerate([(0.0, 0.0)] + [(2.15, q * TAU / 4) for q in range(4)] + [(4.1, q * TAU / 8 + 0.3) for q in range(8)]):
        far = sm(SHEATH - 4, LONG, s) ** 1.6
        out = g.uniform(9, 27) * (0.35 if rr < 1 else 0.6 if rr < 3 else 1.0)
        t2 = t + s / 42.0 + g.normal(0, 0.25) * far
        u = np.cos(t2)[:, None] * a[-1] + np.sin(t2)[:, None] * b[-1]
        w = 1.9 * far * np.sin(s / 3.9 + g.uniform(0, 6))
        P = c + u * (rr * 0.92 + out * far)[:, None] + np.cross(d, u) * w[:, None] + d * (g.uniform(-24, 9) * far)[:, None]
        m.tube("strand", P, 1.08 * np.interp(np.arange(len(P)), [0, len(P) - 5, len(P) - 1], [1, 1.05, 1.35]), 9, dens=1.3, smooth=60, **k)
        f = unit(P[-1] - P[-2])
        for _ in range(11):                                            # its end, a small brush
            hair(m, "strandhair", P[-1] + g.normal(0, 0.55, 3) - f * 0.6, f, g.uniform(4, 11), 0.20, g, 0.38)
    # the fur of the sheath: thick at its end, thin above it on the side that lay on the edge
    s = np.linspace(0, LONG, 200)
    for i in range(210):
        end = i < 130
        q = SHEATH - (0.5 + 7 * g.random() ** 2 if end else 8 + 150 * g.random() ** 1.6)
        t = g.uniform(0, TAU) if end else g.normal(0.0, 0.8)
        c0, d0 = line(q), unit(line(q + 1) - line(q))
        u = math.cos(t) * a[-1] + math.sin(t) * b[-1]
        rad = RR + (2.4 if end else 1.4 * float(sm(560, SHEATH, q)))
        hair(m, "hair%d" % (i % 9 == 0), c0 + u * rad - V3(0, 0, 2.0 if end else 0), unit(u * (0.8 if end else 1.0) + d0 * (1.1 if end else 0.4)), g.uniform(7, 21) if end else g.uniform(2, 6.5), 0.21, g)
    m.lathe("strand", [(0.01, 0), (RR * 0.96, -0.4)], 20, dens=0.4, **k)


def paint_ropeend(A):
    p, l = A.p, A.l
    along, th = l[:, 0], l[:, 1]
    n1, n2, n3 = fbm(p, 70, 1), fbm(p, 14, 2), fbm(p, 2.0, 3, 3)
    A.lay(np.ones(A.k, F), (0.27, 0.25, 0.205), 0.90, 0.0)
    # the braid of M_TD_Rope: sixteen strands each way, two of them orange, 1.55 to the centimetre
    sh = A.on("sheath")
    s = np.stack([th * 16 / TAU + along * 0.155, th * 16 / TAU - along * 0.155])
    c, f = np.floor(s), np.abs(s - np.floor(s) - 0.5) * 2
    over = np.mod((c[0] + c[1]) * 0.5, 1) < 0.25
    edge, run = np.where(over, f[0], f[1]), np.where(over, f[1], f[0])
    relief = (1 - 0.70 * sm(0.55, 1.0, edge)) * (1 - 0.28 * run * run)
    tracer = np.mod(np.where(over, c[0], c[1]), 16) == 0
    yarn = 0.90 + 0.10 * np.sin(np.where(over, s[1], s[0]) * 37.0)
    rub = sm(470, 600, along)                                          # where it lay on the edge: grey, its colour gone
    A.lay(sh * tracer * (1 - 0.6 * rub), (0.42, 0.105, 0.018), 0.90)
    A.lay(sh * np.clip(0.30 + 0.9 * n1 + 0.5 * n2 + 0.30 * rub, 0, 0.85) * 0.75, (0.095, 0.083, 0.064), 0.93)
    A.lay(sh * rub * np.clip(0.35 + 1.4 * n2 + 0.8 * n3, 0, 0.8), (0.235, 0.222, 0.190), 0.95)
    A.c *= np.where(sh, relief * yarn, 1.0)[:, None]
    A.h += sh * (0.50 * relief + 0.10 * n3 + 0.25 * rub * n3)
    st = A.on("strand")
    ply = np.abs(np.sin(1.5 * th + along * TAU / 9.0))
    A.lay(st, np.array([0.255, 0.246, 0.218], F) * (0.78 + 0.26 * ply ** 0.5 + 0.06 * np.sin(6 * th + along * 2.2) + 0.08 * n3)[:, None], 0.90)
    A.h += st * (0.30 * ply ** 0.5 + 0.06 * np.sin(6 * th + along * 2.2))
    A.lay(st * np.clip(0.18 + 0.7 * n1 + 0.7 * n2, 0, 0.55), (0.150, 0.132, 0.100), 0.92)
    A.lay(A.on("strandhair"), (0.240, 0.232, 0.206), 0.92)
    A.lay(A.on("hair0"), (0.250, 0.235, 0.198), 0.94)
    A.lay(A.on("hair1"), (0.300, 0.090, 0.022), 0.94)
    A.lay((sh | st) * sm(0.55, 0.15, A.ao) * 0.7, (0.060, 0.052, 0.040), 0.94)


# ------------------------------------------------------------------ the sling round the rock
def sling(m):
    rr, turn_ = 6.5, 28.0                                              # the karabiner stands a little open to who comes, and its bar with it
    u = V3(math.cos(math.radians(turn_)), math.sin(math.radians(turn_)), 0)
    for i, sg in enumerate((1, -1)):
        hub = V3(0, 0, 5.4) + u * 6.9 * sg
        far = V3(-34, sg * 432, 288)
        d = unit(far * [0, 1, 1])
        n = np.cross(V3(1, 0, 0), d) * sg                               # upwards, across the strands
        t = np.linspace(0, 1, 46)
        s = t * np.linalg.norm(far)
        g = sm(60, 330, s) * PI / 2 * (1 if i else 0.94) + 0.10 * np.sin(s / 60 + i)      # flat on the bar here, flat on the rock there
        mid = hub + (far - hub) * t[:, None] + n * (-3.0 * np.sin(PI * t) * (1 + i))[:, None]
        width = unit(np.cos(g)[:, None] * u + np.sin(g)[:, None] * n)
        off = unit(np.cross(width, unit(np.gradient(mid, axis=0)))) * sg
        half = 1.35 + (rr - 1.35) * sm(66, 0, s) ** 1.2 + 1.8 * np.sin(PI * t) ** 2 * (0.6 + 0.4 * np.sin(5 * t + i))
        # round the rock's edge: towards -x, out of sight
        w = np.linspace(0, 1, 15)[1:]
        q = far + unit(far) * 62 * np.sin(w * 1.25)[:, None] + V3(-1, 0, 0) * (95 * (1 - np.cos(w * 1.45)) / (1 - math.cos(1.45)))[:, None]
        legs = []
        for up in (1, -1):
            leg = mid + off * (up * half)[:, None]
            turn = q + (leg[-1] - mid[-1]) + V3(1, 0, 0) * 1.2 * up
            legs.append((np.concatenate([leg, turn]), np.concatenate([width, np.repeat(width[-1:], len(turn), 0)])))
        a = np.linspace(PI / 2, 3 * PI / 2, 15)[1:-1]
        bight = hub + rr * (np.cos(a)[:, None] * d + np.sin(a)[:, None] * off[0])
        P = np.concatenate([legs[0][0][::-1], bight, legs[1][0]])
        S = np.concatenate([legs[0][1][::-1], np.repeat(u[None], len(bight), 0), legs[1][1]])
        strap(m, "Sling", "tape%d" % i, P, S, 11.0, 2.2, 1.0)
        if i == 0:                                                     # where the band's two ends lie on each other and are sewn
            j = (s > 150) & (s < 262)
            strap(m, "Sling", "sewn", (mid + off * (half + 2.2)[:, None])[j], width[j], 11.0, 2.0, 1.2)
            c = int(np.argmin(np.abs(s - 300)))
            c, w1, o1, t1 = mid[c] + off[c] * (half[c] + 1.6), width[c], off[c], unit(mid[c + 1] - mid[c])
            m.slab("label", np.array([(-17, -6), (17, -6), (17, 26), (-17, 26)], float), [], 0.6, 0.12, lambda p, h: c + p[:, :1] * t1 + p[:, 1:2] * w1 + (h + 6.0 * sm(4, 26, p[:, 1]) ** 2)[:, None] * o1, step=4.0, obj="Sling", dens=1.3)
    krab(m, "Sling", rot((0, 0, 1), turn_), (0, 0, 0), 1.2)


def paint_sling(A):
    p, l = A.p, A.l
    A.lay(np.ones(A.k, F), (0.06, 0.06, 0.06), 0.8, 0.0)
    n1, n2, n3 = fbm(p, 60, 1), fbm(p, 15, 2), fbm(p, 1.7, 3, 3)
    for i, part in enumerate(("tape0", "tape1", "sewn")):
        on = A.on(part)
        webbing(A, on, (0.235, 0.018, 0.016), 30 + i, 11.0, (0.215, 0.203, 0.175), 2.1)
        if part == "sewn":
            u = l[:, 0] % 16.0
            st = on * (u < 9.5) * np.maximum(sm(0.45, 0.15, np.abs((l[:, 1] + 5.5) % 1.5 - 0.75)), 0)
            A.lay(st * 0.9, (0.215, 0.203, 0.175), 0.88)
            A.h += st * 0.3
    tape = A.on("tape0", "tape1", "sewn")
    rock = sm(300, 420, np.abs(p[:, 1]))                                # rubbed on the rock: fur and grit
    A.lay(tape * rock * np.clip(0.35 + 1.2 * n2 + 0.7 * n3, 0, 0.8), (0.215, 0.130, 0.105), 0.95)
    A.lay(tape * rock * np.clip(0.25 + 1.2 * n1 + 0.8 * n3, 0, 0.7), (0.120, 0.105, 0.080), 0.95)
    A.h += tape * rock * 0.25 * n3
    la = A.on("label")
    im = np.zeros((int(32 * 20), int(34 * 20)), F)
    for y, s, h in ((8, "22 kN", 5.4), (17, "120 cm", 4.4), (25, "11 mm", 3.4)):
        words(im, 20, s, 17, y, h, FIRA % "Medium", gap=0.2)
    A.lay(la, (0.245, 0.236, 0.208), 0.88)
    A.lay(la * read(im, 20, l[:, 0] + 17, 26 - l[:, 1]) * 0.85, (0.045, 0.042, 0.040), 0.88)
    A.lay(la * np.clip(0.30 + 1.0 * n1 + 0.8 * n2, 0, 0.7), (0.105, 0.088, 0.064), 0.92)
    paint_krabs(A)
    A.lay(sm(0.60, 0.15, A.ao) * 0.55, (0.036, 0.030, 0.023), 0.92, 0.0)


# ------------------------------------------------------------------ the post for the lantern
AT = 850.0                                                             # how high the bolt is that the lantern's wire hangs on


def post(m):
    """A stub of scaffold tube knocked into the ground, a half coupler on it."""
    k = dict(obj="Lantern_Post", dens=1.0)
    m.lathe("tube", [(24.15, -300), (24.15, 100), (24.15, 500), (24.15, 942), (25.0, 946), (24.7, 949), (22.6, 950.4), (20.8, 949.4), (20.15, 944), (20.15, 800), (0.01, 800)], 36, smooth=50, cuts=(1, 2, 3, 9), **k)
    ring = [(24.4, -25), (29.6, -25), (31.4, -23), (31.4, -10), (30.2, -8), (30.2, 8), (31.4, 10), (31.4, 23), (29.6, 25), (24.4, 25)]
    for a in (0.20, PI + 0.20):
        m.lathe("forged", ring, 22, at=(0, 0, AT), arc=(a, a + PI - 0.40), smooth=40, cuts=(1, 8), **k)
    for s in (-1, 1):                                                  # where the bolt pulls its two halves together, and their hinge
        m.box("forged", (45, s * 8.5, AT), (38, 8.5, 34), 3.5, seg=2, **k)
        m.box("forged", (-33, s * 7.0, AT), (15, 8, 40), 3, seg=2, **k)
    m.lathe("forged", [(0.01, -26), (4, -26), (7, -24.5), (7, 24.5), (4, 26), (0.01, 26)], 18, at=(-41, 0, AT), smooth=40, **k)
    nut = [(0.01, 0), (9.4, 0), (10.9, 1.2), (10.9, 9.0), (9.4, 10.2), (0.01, 10.2)]
    m.lathe("bolt", [(0.01, -21), (6, -21), (6, 30.5), (5, 32), (0.01, 32)], 16, AY, (50, 0, AT), smooth=35, **k)
    m.lathe("nut", nut, 6, AY, (50, -13.0, AT), smooth=25, **k)
    m.lathe("nut", [(6.2, 0), (13, 0), (13, 2.2), (6.2, 2.2)], 24, AY, (50, -12.9, AT), smooth=30, **k)
    m.box("nut", (50, 16.0, AT), (24, 7, 13), 2.0, seg=1, **k)
    # the bolt in front, that the lantern's wire lies on, 51 mm from the post's middle; a second nut keeps it from sliding off
    out = rot((1, 0, 0), 90)
    m.lathe("nut", [(0.01, 29), (10.5, 29), (11.6, 30.5), (11.6, 38.5), (10.2, 40), (0.01, 40)], 6, out @ rot((0, 0, 1), 12), (0, 0, AT), smooth=25, **k)
    m.lathe("bolt", [(5.95, 30), (5.95, 91), (5.0, 92.6), (0.01, 92.6)], 18, out, (0, 0, AT), smooth=35, **k)
    m.lathe("nut", [(6.0, 73), (12.5, 73), (12.5, 75), (6.0, 75)], 24, out, (0, 0, AT), smooth=30, **k)
    m.lathe("nut", [(6.0, 75.2), (9.4, 75.2), (10.9, 76.4), (10.9, 84), (9.0, 86.4), (6.0, 86.4)], 6, out @ rot((0, 0, 1), 41), (0, 0, AT), smooth=25, **k)


def paint_post(A):
    p, l = A.p, A.l
    z = p[:, 2]
    e = edges(A)
    n1, n2, n3 = fbm(p, 150, 1), fbm(p, 24, 2), fbm(p, 3.2, 3, 3)
    A.lay(np.ones(A.k, F), (0.06, 0.06, 0.06), 0.8, 0.0)
    # galvanised tube: a pattern of crystals gone dull, white bloom, rings where other clamps have bitten, somebody's blue mark, cement, rust at the cut end
    t = A.on("tube")
    a = np.arctan2(p[:, 1], p[:, 0]) * 24.15
    flat = np.stack([a, z, 0 * z], 1).astype(F)
    _, _, c = cells(flat + 2 * n3[:, None], 11.0, 5)
    A.lay(t, np.array([0.178, 0.181, 0.180], F) * (0.80 + 0.36 * c + 0.12 * n2)[:, None], 0.62, 0.55)
    A.lay(t * np.clip(0.28 + 1.1 * n1 + 0.7 * n2, 0, 0.75), (0.205, 0.205, 0.196), 0.86, 0.10)
    mark = t * (np.abs(z - 700 - 6 * np.sin(a / 21)) < 62)
    coat(A, mark, (0.018, 0.060, 0.150), 41, np.zeros(A.k, F), 0.20, scrapes(np.stack([a, z, 0 * a], 1).astype(F), 43, 0.30, 60.0, 1.6), 0.66, 0.35, 0.0, (0.150, 0.150, 0.146), 7.0, ((0.190, 0.192, 0.190), 0.60, 0.50))
    for z0, s in ((AT - 25, 1), (AT + 25, 1), (318, 2), (372, 3), (556, 4), (601, 5)):
        bite = t * sm(1.7, 0.5, np.abs(z - z0 - 1.6 * np.sin(a / 24.15 + s))) * sm(-0.20, 0.15, fbm(np.stack([a, z * 0.2, 0 * a + 40 * s], 1).astype(F), 17, 51, 2))
        A.lay(bite, (0.085, 0.070, 0.056), 0.80, 0.3)
        A.h -= 0.30 * bite
    line = t * scrapes(np.stack([z, a, 0 * a], 1).astype(F), 55, 0.16, 130.0, 0.9)
    A.lay(line * 0.8, (0.250, 0.252, 0.248), 0.45, 0.8)
    cem = t * sm(0.02, 0.12, fbm(flat, 34, 57, 4) - 0.10 - 0.34 * sm(120, 620, z))
    A.lay(cem, np.array([0.150, 0.146, 0.136], F) * (1 + 0.35 * n3)[:, None], 0.95, 0.0)
    A.h += cem * (0.5 + 0.5 * n3)
    cut = t * np.clip(sm(930, 947, z + 8 * n2) + sm(18, 0, 0 * z + 24.15 - np.hypot(p[:, 0], p[:, 1])) * 0, 0, 1) + t * sm(1.0, 2.2, 24.15 - np.hypot(p[:, 0], p[:, 1]))
    A.lay(np.clip(cut, 0, 1), (0.098, 0.048, 0.025), 0.92, 0.05)
    A.lay(np.clip(cut, 0, 1) * sm(0.0, 0.3, n2 + 0.5 * n3), (0.052, 0.030, 0.020), 0.94, 0.0)
    run = t * sm(800, 940, z + 60 * n1) * sm(0.10, 0.40, fbm(np.stack([a, z * 0.05, 0 * a], 1).astype(F), 8, 59, 3) + 0.2 * n1)
    A.lay(run * 0.7, (0.112, 0.060, 0.032), 0.90, 0.05)
    # the coupler: forged, plated yellow once
    f = A.on("forged", "nut", "bolt")
    A.lay(f, np.array([0.150, 0.124, 0.070], F) * (1 + 0.35 * n2)[:, None], 0.60, 0.55)
    A.lay(f * sm(-0.12, 0.22, n2 + 0.7 * n3), (0.096, 0.050, 0.027), 0.90, 0.08)
    A.lay(f * sm(0.10, 0.45, n1 + 0.5 * n2), (0.055, 0.034, 0.023), 0.92, 0.05)
    A.lay(f * sm(0.45, 0.9, e + 0.5 * n3) * 0.75, (0.215, 0.206, 0.185), 0.45, 0.85)
    A.h += A.on("forged") * (0.18 * n3 + 0.25 * n2) + A.on("bolt") * 0.50 * np.sin(l[:, 0] * 0 + np.where(np.abs(p[:, 0]) < 20, p[:, 1], p[:, 1]) * TAU / 1.75)
    lie = A.on("bolt") * (np.abs(p[:, 0]) < 7) * sm(7, 3, np.abs(p[:, 1] + 51)) * sm(0.2, 0.9, A.n[:, 2])
    A.lay(lie, (0.260, 0.255, 0.240), 0.38, 0.9)                          # rubbed bright by the wire
    A.lay(sm(0.62, 0.20, A.ao) * 0.7, (0.036, 0.030, 0.023), 0.92, 0.0)
    keep = np.maximum(t, 0).astype(F)
    c0, r0 = A.c.copy(), A.r.copy()
    mud(A, 61, 260.0, 1.0, 0.0, (0.092, 0.072, 0.050))
    A.c, A.r = c0 + (A.c - c0) * keep[:, None], r0 + (A.r - r0) * keep
    A.h += 0.05 * n3


def build(names):
    if "Hook" in names:
        m = G.Mesh()
        m.cut = 190.0
        KRABS.clear()
        hook(m)
        A = bake("Hook", m, paint_hook, 2048, 2048, rays=32, far=45.0)
        write("Hook", [(A, "Hook", "Hook")], [((0, 0, -92), (128, 128, 150)), ((0, 0, -235), (90, 36, 150))])


    if "RopeEnd" in names:
        m = G.Mesh()
        ropeend(m)
        A = bake("RopeEnd", m, paint_ropeend, 2048, 1024, rays=28, far=14.0)
        write("RopeEnd", [(A, "RopeEnd", "RopeEnd")])
    if "Sling" in names:
        m = G.Mesh()
        m.cut = 150.0
        KRABS.clear()
        sling(m)
        A = bake("Sling", m, paint_sling, 2048, 1024, rays=28, far=30.0)
        write("Sling", [(A, "Sling", "Sling")])
    if "Lantern_Post" in names:
        m = G.Mesh()
        m.cut = 420.0
        post(m)
        A = bake("Lantern_Post", m, paint_post, 2048, 1024, rays=28, far=40.0)
        write("Lantern_Post", [(A, "Lantern_Post", "Lantern_Post")], [((0, 0, 475), (50, 50, 950))])


if __name__ == "__main__":
    build(sys.argv[1].split(",") if len(sys.argv) > 1 else ["Hook", "RopeEnd", "Sling", "Lantern_Post"])
