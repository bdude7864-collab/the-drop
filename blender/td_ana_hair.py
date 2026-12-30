"""THE DROP - Ana's hair: ribbons for a strand texture, from the hairline back into a messy bun, and loose ends that give in to gravity."""
import bpy  # noqa: F401  (mathutils comes with it)
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

import td_ana_body as B


def make(which='pinned', gdir=(0.17, 0, -0.985), floor=0.0, seed=7):
    rng = np.random.default_rng(seed)
    rig = B.figure()[1]; fin = B.posed(which); h = rig.i['head']; R, q = fin['R'][h], fin['Q'][h]
    f = B.face_rig(); m = f.d['mesh'][f.d['meshes'].index('head_lod2_mesh')]
    r0 = B.features(B.z(m['P'].astype(float))); T = B.tris(m)[0]
    tree = BVHTree.FromPolygons([tuple(p) for p in r0], [tuple(map(int, t)) for t in T]); N = B.normals(r0, T)
    g = R.T @ B.unit(gdir)                         # gravity in the head's own rest frame
    C = np.array([0, 0.0, 1.585])                  # middle of the skull
    BUN = np.array([0.012, 0.094, 1.640])          # where the hair is tied: high on the back of the head
    def hairline(p):
        """> 0 inside the hair. The line runs over the forehead, down by the temples, round the ears to the nape."""
        x, y, zz = abs(p[0]), p[1], p[2]
        front = 1.643 - 0.30 * max(0, x - 0.030) - 0.004 * np.cos(x * 130)
        if y < -0.030: line = front - 0.32 * max(0, y + 0.075)
        elif y < 0.018: line = 1.600 - (y + 0.030) * 0.55
        else: line = 1.573 - (y - 0.018) * 1.0
        return zz - max(line, 1.500)
    a = r0[T]; area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1)
    def roots(n):
        out = []
        while len(out) < n:
            t = rng.choice(len(T), p=area / area.sum()); u = np.sort(rng.random(2)); w = np.array([u[0], u[1] - u[0], 1 - u[1]])
            p = w @ r0[T[t]]
            if p[2] > 1.49 and hairline(p) > 0 and not (abs(p[0]) > 0.066 and -0.02 < p[1] < 0.03 and p[2] < 1.60): out.append((p, B.unit(w @ N[T[t]])))
        return out
    def surf(p, lift):
        loc, nor, _, d = tree.find_nearest(Vector(p)); loc, nor = np.array(loc), np.array(nor)
        if np.dot(loc - C, nor) < 0: nor = -nor
        s = np.dot(p - loc, nor)
        return p if s > lift else loc + nor * lift
    ribbons = []                                   # (points, widths, side vectors, strand column)
    def over(p, end, lift, k=9, wob=0.004):
        """Along the skull from p to end, lift off the skin in the middle."""
        pts = []
        w1, w2 = rng.normal(0, wob, 3), rng.normal(0, wob, 3)
        for t in np.linspace(0, 1, k):
            c = p * (1 - t) + end * t + (w1 * np.sin(np.pi * t) + w2 * np.sin(2 * np.pi * t))
            rr = (np.linalg.norm(p - C) * (1 - t) + np.linalg.norm(end - C) * t)
            c = C + B.unit(c - C) * max(np.linalg.norm(c - C), rr * 0.98)
            c = surf(c, 0.0015 + lift * np.sin(np.pi * min(1, t * 1.15)) ** 0.7 + 0.002 * t)
            pts.append(c)
        return np.array(pts)
    def add(pts, w, col, up=None, taper=(0.75, 1.0, 0.5)):
        pts = np.asarray(pts); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        ups = np.array([B.unit(x - C) for x in pts]) if up is None else np.tile(up, (len(pts), 1)) if np.ndim(up) == 1 else up
        s = np.cross(d, ups); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
        for i in range(1, len(s)):
            if np.dot(s[i], s[i - 1]) < 0: s[i] = -s[i]
        t = np.linspace(0, 1, len(pts)); ww = w * np.interp(t, (0, .5, 1), taper)
        ribbons.append((pts, ww, s, col))
    # three layers, the lowest dense and flat, the top looser
    for n, lift, w, k in ((170, 0.0020, 0.019, 8), (120, 0.0055, 0.016, 9), (70, 0.0095, 0.012, 9)):
        for p, nn in roots(n):
            e = BUN + rng.normal(0, 0.010, 3) * (1, 0.5, 1)
            add(over(p, e, lift * rng.uniform(.7, 1.3), k), w * rng.uniform(.8, 1.2), int(rng.integers(0, 4)))
    # the bun: hanks wound round and round, not tidy
    ax = B.unit([0.05, 0.86, 0.52]); u = B.unit(np.cross(ax, [1, 0, 0])); v = np.cross(ax, u); BC = BUN + ax * 0.018
    for i in range(46):
        a0 = rng.uniform(0, 2 * np.pi); turns = rng.uniform(.55, 1.15) * rng.choice([-1, 1], p=[.2, .8]); r1 = rng.uniform(0.012, 0.031); h0 = rng.uniform(-0.010, 0.024); tilt = rng.normal(0, .35, 2)
        t = np.linspace(0, 1, 12); an = a0 + turns * 2 * np.pi * t; rr = r1 * (1 + 0.12 * np.sin(3 * an + a0)) + 0.004 * np.sin(np.pi * t)
        hh = h0 + 0.012 * np.sin(an + a0) + tilt[0] * rr * np.cos(an) + (0.030 - rr) * 0.35
        pts = BC + np.outer(rr * np.cos(an), u) + np.outer(rr * np.sin(an), v) + np.outer(hh, ax)
        out = np.array([B.unit(x - (BC + ax * 0.004)) for x in pts])
        add(pts, rng.uniform(.010, .018), int(rng.integers(0, 4)), up=out, taper=(.6, 1, .5))
    def loose(p, d0, L, w, k=9, stiff=0.55, up=None, curl=0.5):
        """A free lock: leaves the head along d0 and gives in to gravity; stops at the skin and on the floor."""
        pts = [np.array(p)]; d = B.unit(d0); st = L / (k - 1); ph = rng.uniform(0, 6.28); sd = B.unit(np.cross(d, g) + 1e-6)
        for i in range(1, k):
            d = B.unit(d * stiff + g * (1 - stiff) * (0.35 + i / k) + sd * np.sin(ph + i * 0.9) * 0.16 * curl + rng.normal(0, 0.05, 3))
            x = surf(pts[-1] + d * st, 0.0035)
            wz = R @ (x - rig.P[h]) + q
            if wz[2] < floor + 0.004:
                wz[2] = floor + 0.004 + rng.uniform(0, .004); x = R.T @ (wz - q) + rig.P[h]
                d = B.unit(d - g * np.dot(d, g))
            pts.append(x)
        add(pts, w, 4 + int(rng.integers(0, 3)), up=up, taper=(.55, 1, .35))
    # ends sticking out of the bun
    for i in range(26):
        a0 = rng.uniform(0, 2 * np.pi); o = np.cos(a0) * u + np.sin(a0) * v
        loose(BC + o * 0.026 + ax * rng.uniform(-.005, .02), o + ax * rng.uniform(-.2, .9), rng.uniform(.04, .11), rng.uniform(.004, .009), stiff=.8)
    # strands at the temples and over the forehead, by the ears, at the nape
    spots = []
    for s in (-1, 1):
        spots += [((s * 0.052, -0.070, 1.628), 5, (s * .5, -.6, -.4), (.07, .14)), ((s * 0.066, -0.036, 1.598), 6, (s * .5, -.3, -.8), (.08, .17)), ((s * 0.070, 0.028, 1.575), 5, (s * .5, .2, -.9), (.06, .13)), ((s * 0.035, 0.066, 1.535), 6, (s * .4, .6, -.6), (.05, .11))]
    spots += [((0.0, -0.085, 1.645), 5, (.2, -.8, .2), (.05, .11)), ((0.03, -0.080, 1.643), 4, (.4, -.7, .0), (.06, .12))]
    for c, n, dd, (l0, l1) in spots:
        for i in range(n):
            p = surf(np.array(c) + rng.normal(0, .007, 3), .001)
            loose(p, np.array(dd) + rng.normal(0, .25, 3), rng.uniform(l0, l1), rng.uniform(.0035, .008), k=10, stiff=.62)
    # single hairs that stand off the head
    for p, nn in roots(90):
        t = B.unit(BUN - p); loose(p, nn * rng.uniform(.25, .9) + t * .9 + rng.normal(0, .2, 3), rng.uniform(.03, .08), .0022, k=6, stiff=.9)
    # to mesh: rest frame of the head, then posed
    Vs, Fs, UVs = [], [], []
    COLS = 7
    for pts, ww, s, col in ribbons:
        b0 = len(Vs); k = len(pts)
        for i in range(k):
            t = i / (k - 1)
            for e in (-1, 1):
                Vs.append(pts[i] + s[i] * ww[i] * 0.5 * e); UVs.append(((col + 0.5 + e * 0.46) / COLS, 1 - t))
        for i in range(k - 1): Fs.append((b0 + 2 * i, b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2))
    Vr = np.array(Vs); UV = np.array(UVs)
    N3 = np.array([B.unit(p - C) for p in Vr])
    post = lambda x: (x - rig.P[h]) @ R.T + q
    Vp = post(Vr); Vp[:, 2] = np.maximum(Vp[:, 2], floor + .002)
    # shading normals: mostly the head's roundness, so the cards light as one mass
    F = Fs; tri = np.array([(a, b, c) for a, b, c, d in F] + [(a, c, d) for a, b, c, d in F])
    n = B.normals(Vp, tri); r = N3 @ R.T; n = np.where((n * r).sum(1, keepdims=True) < 0, -n, n); n = n * .45 + r * .55; n /= np.linalg.norm(n, axis=1, keepdims=True)
    return dict(V=Vp, F=F, UV=UV, N=n, rest=Vr, BUN=post(BC))
