# ==========================================================================
#  THE DROP  -  bare trees grown by rule (Blender 5.3, numpy and mathutils only)
#
#  grow()    a tree as a skeleton of internodes. Self-organising growth: every bud looks for free space (markers scattered
#            through the crown's envelope) in a cone ahead of it, the tree shares its vigour out between main shoot and
#            side shoot at every fork, the lit buds grow, the starved branches drop off. The envelope carries what people do to a
#            street tree: the crown lifted over road and pavement, cut back from the house fronts.
#  thicken() the pipe model: a branch's cross-section is the sum of everything it carries, plus what it once carried.
#  settle()  thick wood is smoothed into curves, thin wood sags under its own weight and keeps its zigzag.
#  skin()    one tube per axis, its foot let into its parent's surface through a collar with the parent's own normals, so
#            no crease or ring shows. Vertex colour: R young smooth bark, G the furrowed foot, B a shade per branch,
#            A how deep in the crown (darker, greener wood inside).
#
#  Units: metres, Z up. A street tree's road side is -Y in Blender (Unreal local +Y), its house side +Y.
# ==========================================================================
import math

import numpy as np
from mathutils import kdtree


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def perp(d, rng=None):
    """Any unit vector at right angles to d."""
    a = np.array((0.0, 0.0, 1.0)) if abs(d[2]) < 0.9 else np.array((1.0, 0.0, 0.0))
    s = unit(np.cross(d, a))
    if rng is None:
        return s
    t = rng.uniform(0, 2 * math.pi)
    return s * math.cos(t) + np.cross(d, s) * math.sin(t)


def rot(v, axis, ang):
    """v turned about the unit axis by ang radians."""
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * float(np.dot(axis, v)) * (1 - c)


class Skeleton:
    """Internodes: node i ends at pos[i] and grew out of node par[i] (-1 for the root). main[i] is the node that continues
    its axis (-1 at a tip), lat[i] the side shoots."""

    def __init__(self):
        self.pos, self.par, self.dir, self.order, self.year = [], [], [], [], []
        self.main, self.lat = [], []
        self.side, self.tag = [], []                # side: the plane the next lateral bud sits in; tag: "" or a mark (stub, cut)
        self.alive_t, self.alive_l = [], []         # terminal and lateral bud alive

    def add(self, p, par, d, order, year, side, main, tag=""):
        i = len(self.pos)
        self.pos.append(np.asarray(p, float))
        self.par.append(par)
        self.dir.append(np.asarray(d, float))
        self.order.append(order)
        self.year.append(year)
        self.main.append(-1)
        self.lat.append([])
        self.side.append(side)
        self.tag.append(tag)
        self.alive_t.append(True)
        self.alive_l.append(True)
        if par >= 0:
            if main:
                self.main[par] = i
                self.alive_t[par] = False
            else:
                self.lat[par].append(i)
        return i

    def shoot(self, par, d, n, l, order, year, rng, main, bend=0.0, wobble=0.05, tag=""):
        """n internodes of length l from node par in direction d, turning up by bend per node."""
        d = unit(np.asarray(d, float))
        last = par
        for k in range(n):
            d = unit(d + np.array((0, 0, bend)) + rng.normal(0, wobble, 3))
            s = perp(d, rng) if k == 0 else unit(self.side[last] - d * np.dot(self.side[last], d))
            last = self.add(self.pos[last] + d * l, last, d, order, year, rot(s, d, math.pi + rng.normal(0, 0.45)), main or k > 0, tag)
        return last


def grow(sk, markers, cfg, rng, years, year0=1):
    """Grows sk into the markers for some years. cfg: L internode, see (perception radius in internodes), cone (half angle),
    occ (markers this close to wood are taken), lam (apical control), alpha (vigour), xi (pull to the light), eta
    (tropism, up +), nmax (internodes a shoot may make in a year), angle (of a side bud), shed (least light per node)."""
    L, see, occ = cfg["L"], cfg["see"] * cfg["L"], cfg["occ"]
    cosc = math.cos(math.radians(cfg["cone"]))
    ang = math.radians(cfg["angle"])
    trop = np.asarray(cfg.get("trop", (0, 0, 1)), float)
    free = np.ones(len(markers), bool)

    def clear(ids):
        if not len(ids):
            return
        t = kdtree.KDTree(len(ids))
        for k, i in enumerate(ids):
            t.insert(sk.pos[i], k)
        t.balance()
        for j in np.nonzero(free)[0]:
            if t.find(markers[j])[2] < occ:
                free[j] = False
    clear(range(len(sk.pos)))
    for y in range(year0, year0 + years):
        bp, bd, bn, bk = [], [], [], []             # bud position, direction, node, kind (1 terminal, 0 lateral)
        # planes lose many of their leading buds each spring (anthracnose, frost): a side bud takes over, hence the elbows
        for i in range(len(sk.pos)):
            if sk.alive_t[i] and sk.main[i] < 0 and sk.par[i] >= 0 and sk.year[i] < y and rng.random() < cfg.get("dieback", 0.0):
                sk.alive_t[i] = False
        for i in range(len(sk.pos)):
            if sk.par[i] == -2:
                continue
            if sk.alive_t[i] and sk.main[i] < 0:
                bp.append(sk.pos[i]); bd.append(sk.dir[i]); bn.append(i); bk.append(1)
            if sk.alive_l[i] and y - sk.year[i] <= cfg.get("budlife", 4):
                a = ang * rng.uniform(0.8, 1.15)
                bp.append(sk.pos[i]); bd.append(sk.dir[i] * math.cos(a) + sk.side[i] * math.sin(a)); bn.append(i); bk.append(0)
        if not bp:
            break
        BP, BD = np.array(bp), unit(np.array(bd))
        t = kdtree.KDTree(len(bp))
        for k in range(len(bp)):
            t.insert(bp[k], k)
        t.balance()
        V = np.zeros((len(bp), 3))
        Q = np.zeros(len(bp), int)
        kn = 6
        for j in np.nonzero(free)[0]:
            m = markers[j]
            for (co, k, dist) in t.find_n(m, kn):
                if dist > see:
                    break
                w = m - BP[k]
                if dist > 1e-6 and float(np.dot(w, BD[k])) > cosc * dist:
                    V[k] += w / dist
                    Q[k] += 1
                    break
        n = len(sk.pos)
        qt, ql = np.zeros(n), np.zeros(n)           # light of the terminal and the lateral bud
        idx = {}
        for k in range(len(bp)):
            q = 1.0 if Q[k] > 0 else 0.0
            if bk[k]:
                qt[bn[k]] = q
            else:
                ql[bn[k]] = q
            idx[(bn[k], bk[k])] = k
        S, N = np.zeros(n), np.ones(n)              # light and nodes of the subtree
        for i in range(n - 1, -1, -1):
            if sk.par[i] == -2:
                continue
            S[i] += qt[i] + ql[i]
            p = sk.par[i]
            if p >= 0:
                S[p] += S[i]
                N[p] += N[i]
        # shed what gets too little light for its size
        if y > year0 + 2 and cfg.get("shed", 0) > 0:
            for i in range(n):
                if sk.par[i] < 0 or sk.tag[i] == "keep":
                    continue
                p = sk.par[i]
                if sk.main[p] != i and N[i] >= 3 and S[i] / N[i] < cfg["shed"]:
                    drop(sk, i)
        v = np.zeros(n)
        grown = []
        roots = [i for i in range(n) if sk.par[i] == -1]
        for r in roots:
            v[r] = cfg["alpha"] * S[r]
        lam = cfg["lam"]
        for i in range(n):                          # parents come before their children
            if sk.par[i] == -2 or v[i] <= 0:
                continue
            m = sk.main[i]
            sm = (S[m] if m >= 0 else qt[i])
            lats = [c for c in sk.lat[i] if sk.par[c] != -2]
            sl = sum(S[c] for c in lats) + ql[i]
            tot = lam * sm + (1 - lam) * sl
            if tot <= 0:
                continue
            vm, vl = v[i] * lam * sm / tot, v[i] * (1 - lam) * sl / tot
            if m >= 0:
                v[m] = vm
            elif vm >= 1.0 and qt[i] > 0:
                grown.append((i, 1, vm))
            for c in lats:
                v[c] = vl * S[c] / sl if sl > 0 else 0.0
            if ql[i] > 0 and not lats and vl >= 1.0:
                grown.append((i, 0, vl))
        new = []
        for (i, kind, vig) in grown:
            k = idx.get((i, kind))
            if k is None or Q[k] == 0:
                continue
            ns = int(min(vig, cfg["nmax"]))
            l = L * min(vig / ns, 1.35) * rng.uniform(0.85, 1.12)
            d, V1 = BD[k], unit(V[k])
            if kind == 0:
                sk.alive_l[i] = False
            last = i
            order = sk.order[i] + (0 if kind else 1)
            for a in range(ns):
                d = unit(d + cfg["xi"] * V1 * (0.75 ** a) + cfg["eta"] * trop + rng.normal(0, cfg["wob"], 3))
                s = sk.side[last] if (kind or a) else perp(d, rng)
                s = s - d * np.dot(s, d)
                s = unit(s) if np.linalg.norm(s) > 1e-3 else perp(d, rng)
                last = sk.add(sk.pos[last] + d * l, last, d, order, y, rot(s, d, math.pi + rng.normal(0, cfg.get("twist", 0.5))), kind == 1 or a > 0)
                new.append(last)
        clear(new)
        if not new:
            break
    return free


def drop(sk, i):
    """Removes the branch that starts at node i."""
    p = sk.par[i]
    if p >= 0:
        if i in sk.lat[p]:
            sk.lat[p].remove(i)
        elif sk.main[p] == i:
            sk.main[p] = -1
            sk.alive_t[p] = False
    todo = [i]
    while todo:
        k = todo.pop()
        todo += [c for c in sk.lat[k]] + ([sk.main[k]] if sk.main[k] >= 0 else [])
        sk.par[k] = -2


def compact(sk):
    """The skeleton as arrays, dropped nodes gone. Order keeps parents before children."""
    keep = [i for i in range(len(sk.pos)) if sk.par[i] != -2]
    new = {o: k for k, o in enumerate(keep)}
    P = np.array([sk.pos[i] for i in keep])
    par = np.array([new.get(sk.par[i], -1) if sk.par[i] >= 0 else -1 for i in keep], int)
    kids = [[] for _ in keep]
    for k, p in enumerate(par):
        if p >= 0:
            kids[p].append(k)
    return {"P": P, "par": par, "kids": kids, "year": np.array([sk.year[i] for i in keep]), "tag": [sk.tag[i] for i in keep],
            "side": np.array([sk.side[i] for i in keep]), "main0": [new.get(sk.main[i], -1) if sk.main[i] >= 0 else -1 for i in keep]}


def thicken(T, tip=0.0026, per_m=1.3e-5, dbh=None, extra=None):
    """Radii by the pipe model: areas add up, and every metre of wood carries a little more for the twigs it has lost.
    dbh sets the trunk's diameter at 1.3 m by scaling per_m. extra: {node: area} for what was cut off."""
    P, par, n = T["P"], T["par"], len(T["P"])
    seg = np.zeros(n)
    ok = par >= 0
    seg[ok] = np.linalg.norm(P[ok] - P[par[ok]], axis=1)

    def run(pm):
        A = np.zeros(n)
        tips = np.array([len(k) == 0 for k in T["kids"]])
        A[tips] = tip * tip
        for i in range(n - 1, -1, -1):
            A[i] += pm * seg[i] + (extra.get(i, 0.0) if extra else 0.0)
            if par[i] >= 0:
                A[par[i]] += A[i]
        return np.sqrt(A)
    R = run(per_m)
    if dbh:
        k = int(np.argmin(np.abs(P[:, 2] - 1.3) + 10.0 * (np.arange(n) > 60)))
        lo, hi = 0.0, 4e-4
        for _ in range(30):
            mid = (lo + hi) / 2
            R = run(mid)
            lo, hi = (mid, hi) if R[k] < dbh / 2 else (lo, mid)
    T["R"] = R
    # the axis goes on through the thickest child, or the straightest of near equals
    T["main"] = np.full(n, -1)
    for i, k in enumerate(T["kids"]):
        if not k:
            continue
        d0 = P[i] - P[par[i]] if par[i] >= 0 else np.array((0, 0, 1.0))
        d0 = d0 / max(np.linalg.norm(d0), 1e-9)
        best, bv = k[0], -1e9
        for c in k:
            d = P[c] - P[i]
            s = R[c] / R[i] + 0.35 * float(np.dot(d, d0)) / max(np.linalg.norm(d), 1e-9)
            if s > bv:
                best, bv = c, s
        T["main"][i] = best
    return T


def axes(T):
    """Every axis as a list of nodes from its foot (the node it leaves its parent axis at) to its tip, parents first."""
    out, todo = [], [(-1, 0)]
    while todo:
        foot, i = todo.pop(0)
        ch = [i]
        while T["main"][ch[-1]] >= 0:
            ch.append(int(T["main"][ch[-1]]))
        out.append((foot, ch))
        for k in ch:
            for c in T["kids"][k]:
                if c != T["main"][k]:
                    todo.append((k, c))
    return out


def settle(T, rng, sag=1.0, smooth=1.0, zig=0.055):
    """Smooths thick wood into curves, lets thin wood hang by its own weight, and gives twigs their zigzag."""
    P, R, par = T["P"], T["R"], T["par"]
    n = len(P)
    ax = axes(T)
    off = np.zeros((n, 3))
    Q = P.copy()
    shift = np.zeros((n, 3))
    for foot, ch in ax:
        base = shift[foot] if foot >= 0 else np.zeros(3)
        ids = ([foot] if foot >= 0 else []) + ch
        X = P[ids] + base
        if foot >= 0:
            X[0] = Q[foot]
        r = R[ids]
        its = int(round(smooth * min(14, 2 + 260 * float(r[min(1, len(r) - 1)]))))
        w = np.clip((r - 0.003) / 0.02, 0.0, 1.0)[1:-1, None] * 0.5
        for _ in range(its):
            if len(X) > 2:
                X[1:-1] += w * (0.5 * (X[:-2] + X[2:]) - X[1:-1])
        Q[ids[(1 if foot >= 0 else 0):]] = X[(1 if foot >= 0 else 0):]
        shift[ch] = Q[ch] - P[ch]
    # sag: each segment turns down by (weight beyond x lever) / r^4, the stiff wood hardly, the long thin wood visibly
    if sag > 0:
        W = np.zeros(n)
        M = np.zeros((n, 3))
        seg = np.zeros(n)
        ok = par >= 0
        seg[ok] = np.linalg.norm(Q[ok] - Q[par[ok]], axis=1)
        m = R * R * seg + 1e-9
        for i in range(n - 1, -1, -1):
            W[i] += m[i]
            M[i] += m[i] * Q[i]
            if par[i] >= 0:
                W[par[i]] += W[i]
                M[par[i]] += M[i]
        com = M / W[:, None]
        D = np.zeros((n, 3))
        rotv = np.zeros((n, 3))
        out = Q.copy()
        for i in range(n):
            p = par[i]
            if p < 0:
                continue
            lever = com[i] - Q[p]
            h = math.hypot(lever[0], lever[1])
            a = sag * 2.2e-4 * W[i] * h / max(R[i], 0.0016) ** 4 * seg[i] * 1e-1
            a = min(a, 0.05)
            axis = np.array((lever[1], -lever[0], 0.0)) / max(h, 1e-6)          # turns the lever towards the ground
            rotv[i] = rotv[p] + axis * a
            v = Q[i] - Q[p]
            th = np.linalg.norm(rotv[i])
            if th > 1e-6:
                k = rotv[i] / th
                th = min(th, 0.7)
                v = v * math.cos(th) + np.cross(k, v) * math.sin(th) + k * np.dot(k, v) * (1 - math.cos(th))
            out[i] = out[p] + v
        Q = out
    # zigzag: thin wood steps from side to side at every bud
    if zig > 0:
        for foot, ch in ax:
            for a, i in enumerate(ch):
                if 0 < a < len(ch) - 1 and R[i] < 0.009:
                    d = Q[ch[a + 1]] - Q[ch[a - 1]]
                    s = T["side"][ch[0]]
                    s = s - d * np.dot(s, d) / max(np.dot(d, d), 1e-9)
                    L = np.linalg.norm(d) * 0.5
                    off[i] = s / max(np.linalg.norm(s), 1e-6) * zig * L * (1 if a % 2 else -1) * rng.uniform(0.5, 1.3)
        Q = Q + off
    T["P"] = Q
    T["axes"] = ax
    return T


# ------------------------------------------------------------------ the skin
class Mesh:
    """Vertices, normals, uvs and colours per vertex, triangles with a material index."""

    def __init__(self):
        self.v, self.n, self.uv, self.c, self.f, self.m = [], [], [], [], [], []
        self.count = 0

    def add(self, v, n, uv, c, f, m):
        v = np.asarray(v, float)
        self.v.append(v)
        self.n.append(np.asarray(n, float))
        self.uv.append(np.asarray(uv, float))
        self.c.append(np.asarray(c, float))
        f = np.asarray(f, int)
        self.f.append(f + self.count)
        self.m.append(np.full(len(f), m, int))
        self.count += len(v)

    def arrays(self):
        return (np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.uv), np.concatenate(self.c),
                np.concatenate(self.f), np.concatenate(self.m))

    def tris(self):
        return sum(len(f) for f in self.f)


def stitch(a0, na, b0, nb):
    """Triangles between two rings (first vertex index, sides), each with sides + 1 vertices; any two side counts."""
    if na == nb:
        i = np.arange(na)
        return np.concatenate([np.stack([a0 + i, a0 + i + 1, b0 + i + 1], 1), np.stack([a0 + i, b0 + i + 1, b0 + i], 1)])
    out, i, j = [], 0, 0
    while i < na or j < nb:
        if j >= nb or (i < na and (i + 1) / na <= (j + 1) / nb):
            out.append((a0 + i, a0 + i + 1, b0 + j))
            i += 1
        else:
            out.append((a0 + i, b0 + j + 1, b0 + j))
            j += 1
    return np.array(out)


def sides_for(r, fine=1.0):
    for lim, n in ((0.0054, 3), (0.0095, 4), (0.015, 5), (0.025, 7), (0.04, 9), (0.07, 12), (0.11, 17), (0.17, 25)):
        if r * fine < lim:
            return n
    return 36


def frames(X):
    """Tangents and a turning-free pair of normals along the points X."""
    t = np.zeros_like(X)
    t[1:-1] = X[2:] - X[:-2]
    t[0], t[-1] = X[1] - X[0], X[-1] - X[-2]
    t = unit(t)
    a = np.zeros_like(X)
    a[0] = perp(t[0])
    for i in range(1, len(X)):
        w = a[i - 1] - t[i] * np.dot(a[i - 1], t[i])
        nw = np.linalg.norm(w)
        a[i] = w / nw if nw > 1e-6 else perp(t[i])
    return t, a, np.cross(t, a)


def curve(X, r, step):
    """X and r resampled along a Catmull-Rom curve, spaced by step(radius)."""
    if len(X) < 3:
        return X, r
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
    s, pos = [0.0], 0.0
    while True:
        rr = float(np.interp(pos, L, r))
        pos += step(rr)
        if pos >= L[-1] - 0.4 * step(rr):
            break
        s.append(pos)
    s.append(L[-1])
    s = np.array(s)
    k = np.clip(np.searchsorted(L, s, side="right") - 1, 0, len(X) - 2)
    u = ((s - L[k]) / np.maximum(L[k + 1] - L[k], 1e-9))[:, None]
    p0, p1, p2, p3 = X[np.maximum(k - 1, 0)], X[k], X[k + 1], X[np.minimum(k + 2, len(X) - 1)]
    Y = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return Y, np.interp(s, L, r)


def fbm3(p, rng_seed, octaves=3, scale=1.0):
    """Cheap smooth noise from a few random waves, about -1..1."""
    q = np.random.default_rng(rng_seed)
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        K = q.normal(0, 1, (6, 3)) * scale * 2 ** o
        out = out + amp * np.sin(p @ K.T + q.uniform(0, 6.28, 6)).sum(-1) / 2.6
        tot += amp
        amp *= 0.5
    return out / tot


def skin(T, rng, bark=0, flare=1.0, lobes=8, scars=5, trunk_step=0.032, trunk_sides=60, ground=True, young=(0.045, 0.018), fine=1.0,
         foot_h=0.55, crown=None, aspect=2.0, bole_top=None):
    """Tubes over the settled skeleton. Returns a Mesh with one material slot index, bark."""
    P, R, ax = T["P"], T["R"], T["axes"]
    M = Mesh()
    cen = P[R < 0.01].mean(0) if (R < 0.01).any() else P.mean(0)
    spread = np.percentile(np.linalg.norm(P - cen, axis=1), 97)

    def colours(X, r, shade, foot):
        k = np.clip((young[0] - r) / (young[0] - young[1]), 0, 1)
        k = k * k * (3 - 2 * k)
        deep = np.clip(1.0 - np.linalg.norm(X - cen, axis=1) / spread, 0, 1)
        return np.stack([k, foot, np.full(len(X), shade), deep], 1)

    axis_of = {}                                    # node -> (tangent) for the collars
    for foot, ch in ax:
        Xa = P[([foot] if foot >= 0 else []) + ch]
        if len(Xa) > 1:
            tt = frames(Xa)[0]
            for k, i in enumerate(ch):
                axis_of[i] = tt[k + (1 if foot >= 0 else 0)]
        else:
            axis_of[ch[0]] = np.array((0, 0, 1.0))
    for ai, (foot, ch) in enumerate(ax):
        shade = float(np.clip(rng.normal(0.5, 0.2), 0, 1))
        if foot < 0:
            trunk(M, T, ch, rng, bark, flare, lobes, scars, trunk_step, trunk_sides, ground, colours, shade, foot_h, aspect, fine, bole_top)
            continue
        X = P[[foot] + ch]
        r = np.concatenate([[R[ch[0]]], R[ch]])
        # a side shoot is thinner than the wood it leaves, but not at once: it swells into its parent
        tube(M, X, r, rng, bark, colours, shade, P[foot], axis_of[foot], R[foot], fine, aspect)
    return M


def ring_block(M, X, N1, N2, r, ns, T0, bark, colours, shade, foot, v0, aspect, close=True, normals=None, k0=None):
    """Lays rings (centres X, frame N1/N2, radii r, side counts ns) and stitches them; the last closes to a bud."""
    m = len(X)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
    circ = np.maximum(2 * math.pi * r, 0.05)
    dv = np.zeros(m)
    dv[1:] = np.diff(L) / (aspect * 0.5 * (circ[1:] + circ[:-1]))
    vv = v0 + np.cumsum(dv)
    vs, ns_, uvs, cs, fs, start = [], [], [], [], [], []
    base = 0
    slope = np.zeros(m)
    slope[1:-1] = (r[2:] - r[:-2]) / np.maximum(L[2:] - L[:-2], 1e-6)
    slope = np.clip(slope, -0.8, 0.8)
    for i in range(m):
        n = int(ns[i])
        a = np.arange(n + 1) / n * 2 * math.pi
        e = np.cos(a)[:, None] * N1[i] + np.sin(a)[:, None] * N2[i]
        vs.append(X[i] + e * r[i])
        ns_.append(unit(e - T0[i] * slope[i]))
        uvs.append(np.stack([np.arange(n + 1) / n, np.full(n + 1, vv[i])], 1))
        start.append(base)
        base += n + 1
    col = colours(X, r, shade, foot)
    cs = np.concatenate([np.repeat(col[i:i + 1], int(ns[i]) + 1, 0) for i in range(m)])
    for i in range(m - 1):
        fs.append(stitch(start[i], int(ns[i]), start[i + 1], int(ns[i + 1])))
    V, NN, UV = np.concatenate(vs), np.concatenate(ns_), np.concatenate(uvs)
    if close:
        n = int(ns[-1])
        tip = X[-1] + T0[-1] * r[-1] * 3.2
        V = np.concatenate([V, tip[None]])
        NN = np.concatenate([NN, T0[-1][None]])
        UV = np.concatenate([UV, [[0.5, vv[-1] + 0.05]]])
        cs = np.concatenate([cs, col[-1:]])
        i = np.arange(n)
        fs.append(np.stack([start[-1] + i, start[-1] + i + 1, np.full(n, base)], 1))
    if normals is not None:
        for k, nn in normals.items():
            NN[start[k]:start[k] + int(ns[k]) + 1] = nn
    return V, NN, UV, cs, np.concatenate(fs), start


def tube(M, X, r, rng, bark, colours, shade, Pp, Pa, Rp, fine, aspect):
    """One side axis from its parent's centre line Pp (direction Pa, radius Rp) out to its tip."""
    r0 = r[0]
    thick = r0 > 0.011 and Rp > r0 * 1.02
    if r0 > 0.016:
        X, r = curve(X, r, lambda q: min(0.13, max(0.035, 1.5 * q)))
    t, a, b = frames(X)
    normals = None
    if thick:
        # the collar: the first ring lies on the parent's surface and takes its normals, two more lead over into the tube
        d = unit(X[min(2, len(X) - 1)] - X[0])
        n = sides_for(r0, fine)
        u = d - Pa * np.dot(d, Pa)
        un = np.linalg.norm(u)
        exit_ = Rp / max(un, 0.35)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
        s1, s2 = exit_ + 0.55 * r0, exit_ + 1.7 * r0
        if L[-1] > s2 * 1.15:
            f1 = perp(d)
            f2 = np.cross(d, f1)
            ang = np.arange(n + 1) / n * 2 * math.pi
            e = np.cos(ang)[:, None] * f1 + np.sin(ang)[:, None] * f2
            rho = min(1.62 * r0, 0.88 * Rp)
            q = Pp + e * rho
            w = (q - Pp) - ((q - Pp) @ Pa)[:, None] * Pa
            uu = max(float(np.dot(u, u)), 0.05)
            wu = w @ u
            disc = np.maximum(wu ** 2 - uu * ((w ** 2).sum(1) - (0.965 * Rp) ** 2), 0)
            s = np.clip((-wu + np.sqrt(disc)) / uu, exit_ - 3.2 * r0, exit_ + 3.0 * r0)
            ring0 = q + s[:, None] * d
            pn = ring0 - Pp
            pn = unit(pn - (pn @ Pa)[:, None] * Pa)
            keep = L > s2 * 1.12

            def at(sq):
                return np.array([np.interp(sq, L, X[:, c]) for c in range(3)])
            Xn = np.concatenate([[at(exit_)], [at(s1)], [at(s2)], X[keep]])
            sharp = 1.0 + 0.35 * float(np.clip((0.75 - un) / 0.5, 0, 1))      # a limb at a narrow angle swells more
            rn = np.concatenate([[rho], [1.30 * sharp * r0], [1.10 * sharp * r0], r[keep]])
            t, a, b = frames(Xn)
            # start the frame where ring 0 has its first vertex, so the strips do not twist
            a0 = unit(f1 - t[0] * np.dot(f1, t[0]))
            ca, sa = float(np.dot(a[0], a0)), float(np.dot(b[0], a0))
            a, b = a * ca + b * sa, -a * sa + b * ca
            ns = np.array([n if k < 3 else sides_for(rn[k], fine) for k in range(len(Xn))])
            V, NN, UV, C, F, st = ring_block(M, Xn, a, b, rn, ns, t, bark, colours, shade, np.zeros(len(Xn)), rng.uniform(0, 7), aspect)
            V[st[0]:st[0] + n + 1] = ring0
            NN[st[0]:st[0] + n + 1] = pn
            NN[st[1]:st[1] + n + 1] = unit(0.45 * pn + 0.55 * NN[st[1]:st[1] + n + 1])
            C[st[0]:st[1], 3] = 1.0                 # the crotch stays dark and damp
            M.add(V, NN, UV, C, F, bark)
            return
    ns = np.array([sides_for(q, fine) for q in r])
    V, NN, UV, C, F, st = ring_block(M, X, a, b, r, ns, t, bark, colours, shade, np.zeros(len(X)), rng.uniform(0, 7), aspect)
    M.add(V, NN, UV, C, F, bark)


def trunk(M, T, ch, rng, bark, flare, lobes, scars, step, sides, ground, colours, shade, foot_h, aspect, fine, bole_top):
    """The bole and the axis it runs on into: a fine displaced grid up to bole_top, then plain rings."""
    P, R = T["P"], T["R"]
    X, r = P[ch].copy(), R[ch].copy()
    if ground:
        X = np.concatenate([[X[0] - np.array((0, 0, 0.22))], X])
        r = np.concatenate([[r[0]], r])
    if bole_top is None:
        kids = [i for i in ch if len(T["kids"][i]) > 1 and R[i] > 0.5 * R[ch[0]]]
        bole_top = (P[kids[0]][2] if kids else P[ch[len(ch) // 2]][2]) + 0.35
    X, r = curve(X, r, lambda q: step if q > 0.05 else min(0.12, max(0.03, 1.5 * q)))
    t, a, b = frames(X)
    z = X[:, 2]
    nb = int(np.searchsorted(z, bole_top))
    nb = max(4, min(nb, len(X) - 3))
    ns = np.array([sides if k <= nb else min(sides, sides_for(r[k], fine)) for k in range(len(X))])
    foot = np.clip(1.0 - z / foot_h, 0, 1)
    V, NN, UV, C, F, st = ring_block(M, X, a, b, r, ns, t, bark, colours, shade, foot, 0.0, aspect)
    n = sides
    th = np.arange(n + 1) / n * 2 * math.pi
    seed = int(rng.integers(1 << 30))
    la = np.arange(lobes) / lobes * 2 * math.pi + rng.normal(0, 0.55 * math.pi / lobes, lobes)      # spread round it, unevenly
    lw = rng.uniform(0.55, 1.35, lobes)
    marks = []
    for _ in range(scars):
        marks.append((rng.uniform(0, 2 * math.pi), rng.uniform(1.5, max(1.7, bole_top - 0.3)), rng.uniform(0.035, 0.075) * (r[0] / 0.17) ** 0.5))
    G = np.zeros((nb + 1, n + 1, 3))
    cs = np.zeros((nb + 1, n + 1))
    for k in range(nb + 1):
        e = np.cos(th)[:, None] * a[k] + np.sin(th)[:, None] * b[k]
        lob = np.zeros(n + 1)
        for q, w in zip(la, lw):
            dq = np.angle(np.exp(1j * (th - q)))
            lob += w * np.exp(-(dq / 0.33) ** 2)
        zz = max(z[k], -0.05)
        F1 = flare * (0.40 * math.exp(-max(zz, 0) / 0.11) + 0.22 * math.exp(-max(zz, 0) / 0.42))
        rr = r[k] * (1.0 + F1 * (0.50 + 0.62 * lob))
        c3 = np.stack([np.cos(th) * 1.2, np.sin(th) * 1.2, np.full(n + 1, z[k] * 1.3)], 1)
        rr = rr * (1.0 + 0.035 * fbm3(c3, seed, 3, 1.1) + 0.018 * fbm3(c3 * np.array((3.0, 3.0, 0.7)), seed + 1, 2, 1.4))
        dark = np.zeros(n + 1)
        for (q, zq, rs) in marks:
            dq = np.angle(np.exp(1j * (th - q))) * r[k]
            rho = np.hypot(dq, (z[k] - zq) * 0.85) / rs
            rr += rs * (0.20 * np.exp(-((rho - 0.85) / 0.40) ** 2) - 0.10 * np.exp(-(rho / 0.5) ** 2))
            dark = np.maximum(dark, np.clip(1.25 - rho * 1.6, 0, 1))
        G[k] = X[k] + e * rr[:, None]
        cs[k] = dark
    G[:, n] = G[:, 0]
    dth = np.zeros_like(G)
    dth[:, 1:-1] = G[:, 2:] - G[:, :-2]
    dth[:, 0] = dth[:, n] = G[:, 1] - G[:, n - 1]
    dz = np.zeros_like(G)
    dz[1:-1] = G[2:] - G[:-2]
    dz[0], dz[-1] = G[1] - G[0], G[-1] - G[-2]
    nn = unit(np.cross(dth, dz))
    e0 = G - X[:nb + 1, None]
    if float((nn * e0).sum()) < 0:
        nn = -nn
    q = (nb + 1) * (n + 1)
    V[:q] = G.reshape(-1, 3)
    keep = q - 2 * (n + 1)
    NN[:keep] = nn.reshape(-1, 3)[:keep]
    C[:q, 1] = np.maximum(C[:q, 1], cs.reshape(-1))
    M.add(V, NN, UV, C, F, bark)
    M.trunk = {"X": X[:nb + 1], "r": r[:nb + 1], "grid": G, "marks": marks}


# ------------------------------------------------------------------ fruit and leaves
def ball(r, nu=7, nv=5):
    """A seed ball: a small sphere, (v, n, uv, faces)."""
    v, uv = [(0, 0, r)], [(0.5, 1)]
    for j in range(1, nv):
        p = math.pi * j / nv
        for i in range(nu + 1):
            q = 2 * math.pi * i / nu
            v.append((r * math.sin(p) * math.cos(q), r * math.sin(p) * math.sin(q), r * math.cos(p)))
            uv.append((i / nu, 1 - j / nv))
    v.append((0, 0, -r))
    uv.append((0.5, 0))
    f = [(0, 1 + i, 2 + i) for i in range(nu)]
    for j in range(nv - 2):
        a, b = 1 + j * (nu + 1), 1 + (j + 1) * (nu + 1)
        for i in range(nu):
            f += [(a + i, b + i, b + i + 1), (a + i, b + i + 1, a + i + 1)]
    a, e = 1 + (nv - 2) * (nu + 1), len(v) - 1
    f += [(a + i, e, a + i + 1) for i in range(nu)]
    v = np.array(v, float)
    return v, v / r, np.array(uv, float), np.array(f, int)


def hang_fruit(M, T, rng, n, slot, bark=0):
    """Strings of one to three seed balls under the thin wood, as planes carry them all winter."""
    R, P = T["R"], T["P"]
    tips = np.array([i for i in range(len(P)) if R[i] < 0.0042 and P[i][2] > 3.0])
    bv, bn, buv, bf = ball(1.0)
    for i in rng.choice(tips, min(n, len(tips)), replace=False):
        x = P[i].copy()
        lean = rng.normal(0, 0.16, 2)
        pts = [x]
        k = int(rng.choice((1, 2, 2, 3)))
        for s in range(k + 1):
            pts.append(pts[-1] + np.array((lean[0] * 0.03 + rng.normal(0, 0.004), lean[1] * 0.03 + rng.normal(0, 0.004), -rng.uniform(0.028, 0.045))))
        X = np.array(pts)
        t, a, b = frames(X)
        col = lambda Y, r, sh, ft: np.tile((1.0, 0.0, 0.35, 0.3), (len(Y), 1))
        V, N, UV, C, F, st = ring_block(M, X, a, b, np.full(len(X), 0.0011), np.full(len(X), 3), t, bark, col, 0.4, np.zeros(len(X)), 0.0, 2.0)
        M.add(V, N, UV, C, F, bark)
        for s in range(k):
            r = rng.uniform(0.0115, 0.0145)
            c = X[-1 - s] + rng.normal(0, 0.002, 3)
            sh = rng.uniform(0.2, 1.0)
            M.add(bv * r + c, bn, buv, np.tile((1.0, 0.0, sh, 0.4), (len(bv), 1)), bf, slot)


LEAF_POLAR = ((14, 0.545), (22, 0.60), (31, 0.415), (42, 0.55), (55, 0.70), (69, 0.505), (86, 0.385), (99, 0.47), (113, 0.54), (131, 0.39), (155, 0.33))


def leaf_outline(rng):
    """The outline of a plane leaf in its own plane, petiole at the origin, tip to +Y, about 1 long: five broad pointed lobes
    with a tooth or two on their shoulders, the bays between them a third of the way in. Clockwise from the petiole."""
    c = np.array((0.0, 0.26))

    def side(sg):
        out = []
        for a, r in LEAF_POLAR:
            q = math.radians(sg * (a + rng.normal(0, 1.8)))
            out.append(c + np.array((math.sin(q), math.cos(q))) * r * rng.uniform(0.92, 1.08))
        return out
    tip = c + np.array((rng.normal(0, 0.03), 1.0)) * 0.75 * rng.uniform(0.94, 1.06)
    return np.array([np.array((-0.03, 0.02))] + side(-1)[::-1] + [tip] + side(1) + [np.array((0.03, 0.02))])


def leaf(rng, size=0.16, curl=0.0, fold=0.0, petiole=0.0, inner=True, torn=0.0):
    """One leaf: vertices, normals (up), uv in the unit square, faces. curl bends its lobes up, fold creases it along
    the midrib, torn (0 to 1) is how much of its edge has rotted or been trodden away. The uv is the leaf's own plane, so the
    painted veins fit every shape."""
    o = leaf_outline(rng)
    c = np.array((0.0, 0.28))
    if torn > 0:
        k = np.arange(len(o))
        for _ in range(1 + int(torn * 3.9)):
            m, w = rng.uniform(1, len(o) - 2), rng.uniform(0.8, 1.2 + 2.8 * torn)
            bite = np.exp(-((k - m) / w) ** 2) * rng.uniform(0.35, 0.80)
            o = c + (o - c) * (1 - bite)[:, None]
    ring = c + (o - c) * 0.5
    pts2 = np.concatenate([[c], ring[1::3], o]) if inner else np.concatenate([[c], o])
    n1 = len(ring[1::3]) if inner else 0
    no = len(o)
    f = []
    if inner:
        idx = list(range(1, len(ring), 3))
        for k in range(n1 - 1):
            f.append((0, 1 + k, 1 + k + 1))
        for k in range(no - 1):
            j = min(range(n1), key=lambda q: abs(idx[q] - (k + 0.5)))
            f.append((1 + j, 1 + n1 + k, 1 + n1 + k + 1))
        for j in range(n1 - 1):
            m = None
            for k in range(no):
                a = min(range(n1), key=lambda q: abs(idx[q] - (k - 0.5)))
                b2 = min(range(n1), key=lambda q: abs(idx[q] - (k + 0.5)))
                if a == j and b2 == j + 1:
                    m = k
            if m is not None:
                f.append((1 + j, 1 + n1 + m, 1 + j + 1))
        f.append((0, 1 + n1 - 1, 1 + n1 + no - 1))
        f.append((0, 1 + n1 + no - 1, 1 + n1))
        f.append((0, 1 + n1, 1))
    else:
        f = [(0, 1 + k, 1 + k + 1) for k in range(no - 1)] + [(0, no, 1)]
    x, y = pts2[:, 0], pts2[:, 1]
    rr = np.hypot(x, y - 0.28)
    zz = curl * rr ** 2 * (1 + 0.5 * np.sin(3.0 * np.arctan2(x, y - 0.28) + rng.uniform(0, 6))) + fold * np.abs(x)
    zz += curl * 0.18 * np.sin(x * 9 + rng.uniform(0, 6)) * rr + 0.012 * rng.normal(0, 1, len(x)) * min(1.0, curl * 4 + 0.35)
    v = np.stack([x, y, zz], 1) * size
    uv = np.stack([x / 1.3 + 0.5, (y + 0.12) / 1.25], 1)
    f = np.array(f, int)
    # clockwise outline seen from above: turn the faces up
    nrm = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flip = nrm[:, 2] < 0
    f[flip] = f[flip][:, ::-1]
    nv = np.zeros_like(v)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(nv, f[:, k], fn)
    return v, unit(nv + 1e-12), uv, f


def to_object(M, name, mats):
    """The Mesh as a Blender object with custom normals, uv, colour and materials."""
    import bpy
    V, N, UV, C, F, S = M.arrays()
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32))
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", S.astype(np.int32))
    uv = me.uv_layers.new(name="UV0")
    uv.data.foreach_set("uv", UV[F.ravel()].astype(np.float32).ravel())
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", C[F.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob
