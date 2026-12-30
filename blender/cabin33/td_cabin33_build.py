"""THE DROP - mission 3.3 "Finding Lena": the cabin on its eight posts, its door, the drain with its headwall, the jetty, the punt and the washing line, built board by board.
python3 blender/cabin33/td_cabin33_build.py [Cabin Door Channel Wall Jetty Punt Line ...]          writes export/cabin33/SM_Cabin33_*.fbx and the _Walk shapes

Metres in the mission's own frame, which is Unreal's: x along the river, y towards it, z up; the land lies at 1.30, the cabin's floor at 1.50, the river at 0.35 (unreal/Setup/SPEC_M33_FindingLena.md).
The surfaces are the tiles of td_cabin33_tiles.py. What is special about a place stands in the colours of the points: red how far the upper layer (tar, paint, zinc, the skin of the concrete) has gone,
green how damp or slimy it is, blue soot on wood and rust that has run on metal and concrete, alpha how open. The second set of UVs says how much of the sky a place sees (there wood goes grey and the
frost lies), and how far it lies beside the nails of its board, in metres (the rain runs down from them); 10 and more instead: no nails, and how pale the place has been worn.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cabin33")))
os.environ["TD_KIT_PREFIX"] = "Cabin33"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import td_crypt31_build as B  # noqa: E402  its way of turning sheets of points into a file
from td_below22_kit import G, sm, unit  # noqa: E402

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
nz, lattice, block_at, solid = B.nz, B.lattice, B.block_at, B.solid
FLOOR, GROUND = 1.50, 1.30
SUN = unit(np.array([0.15, -0.74, 0.65]))                            # where the light has come from for forty years: the south, half way up
SIZE = {"Tar": (1.2, 2.4), "New": (1.2, 2.4), "Inner": (1.2, 2.4), "Paint": (1.2, 2.4)}  # of a tile: across, along; all others 2.4 m
WOOD = tuple(SIZE)


class Heap:
    """The parts of one mesh, before their colours are known."""

    def __init__(self):
        self.p, self.to = [], ""                                     # to: the mesh of its own into which the next parts go, if any

    def add(self, V, T, uv, mat, out, edge=0.0, gone=None, damp=None, blue=None, smooth=40.0, who=0.5, cold=1.0, mark=10.0):
        """V (n, 3) metres; out: the way its triangles must look, one direction a triangle or one for all; cold: nought where warm water keeps the frost away."""
        V, T = np.asarray(V, float), np.asarray(T, int)
        P = V[T]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        o = np.asarray(out, float)
        if (n * o).sum() < 0:
            T = T[:, ::-1]
        full = lambda a: np.full(len(V), np.nan) if a is None else np.broadcast_to(np.asarray(a, float).ravel() if np.ndim(a) else a, (len(V),)).copy()      # noqa: E731
        self.p.append(dict(to=self.to, V=V, T=T, uv=np.asarray(uv, float).reshape(len(V), 2), mat=mat, edge=full(edge), gone=full(gone), damp=full(damp), blue=full(blue), cold=full(cold), mark=full(mark), smooth=smooth, who=np.full(len(V), who)))

    def sheet(self, P, uv, mat, out, **k):
        self.add(P.reshape(-1, 3), lattice(*P.shape[:2]), uv, mat, out, **k)


def board(H, a, b, out, w, t, seed, mat="Tar", step=0.075, worn=1.0, back=True, cut=(0.0, 0.0), cup=0.0, bow=0.003, ends=(True, True), flat=False, nails=None, pale=None, **k):
    """A board from a to b (the middle of its section), its face looking along `out`. cut: how far its ends run on from one edge to the other; back=False: nobody sees its other side;
    nails: how far beside its middle its nails are; pale: where it has been worn, a function of the place."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    o = np.asarray(out, float)
    o = unit(o - d * (o @ d))
    s = np.cross(d, o)
    r0 = rng(seed)
    n = max(2, int(math.ceil(L / step)))
    y = np.linspace(0, L, n + 1)
    r = min(0.0045, t * 0.3)
    S = np.array([-w / 2 + r, -w / 6, w / 6, w / 2 - r, w / 2, w / 2, w / 2 - r, -w / 2 + r, -w / 2, -w / 2, -w / 2 + r])
    O = np.array([t / 2, t / 2, t / 2, t / 2, t / 2 - r, -t / 2 + r, -t / 2, -t / 2, -t / 2 + r, t / 2 - r, t / 2])
    E = np.array([0.7, 0, 0, 0.7, 1, 0.9, 0.5, 0.5, 0.9, 1, 0.7])
    if not back:
        q = [8, 9, 0, 1, 2, 3, 4, 5]
        S, O, E = S[q], O[q], E[q]
    m = len(S)
    c = a + d * y[:, None]
    P = c[:, None] + s * S[None, :, None] + o * O[None, :, None]
    if bow:
        w1, w2 = (nz(np.stack([y, 0 * y + seed * 3.7 + j, 0 * y], 1), 0.9, seed % 97 + j, 2) for j in (0, 1))
        P = P + s * (w1 * bow)[:, None, None] + o * (w2 * bow * (0.0 if flat else 0.6))[:, None, None]
    if cup:
        P = P + o * (cup * ((2 * S / w) ** 2 - 0.33))[None, :, None]
    Q = P + [0, 0, seed * 0.713]
    chip = worn * E[None] * (0.0022 * np.clip(0.4 + nz(Q, 0.05, 7, 3), 0, 2) + 0.010 * sm(0.22, 0.55, nz(Q, 0.13, 8, 3)))
    P = P - (s * (S / w * 2)[None, :, None] + o * (O / t * 2)[None, :, None] * (0.6 if not flat else 0.25)) * chip[..., None]
    jag = r0.normal(0, 0.0035 * worn, (2, m))
    jag[:, -1] = jag[:, 0] if back else jag[:, -1]
    for e, g in ((0, 0), (-1, 1)):
        P[e] += d * ((jag[g] if worn else 0) + cut[g] * S / w)[:, None]
    per = np.concatenate([[0], np.cumsum(np.hypot(np.diff(S), np.diff(O)))])
    sx, sz = SIZE.get(mat, (2.4, 2.4))
    off = r0.uniform(0, 1, 2)
    uv = np.stack([np.broadcast_to(per / sx + off[0], (n + 1, m)), np.broadcast_to((y / sz)[:, None] + off[1], (n + 1, m))], -1)
    who = r0.uniform(0, 1)
    rowe = np.exp(-np.minimum(y, L - y) / 0.05)[:, None]
    edge = np.clip(E[None] * 0.8 + 0.55 * rowe, 0, 1)
    ax = lambda v: None if v is None else (np.broadcast_to(v, P.shape[:2]) if not callable(v) else v(P))      # noqa: E731
    kw = {q: ax(k[q]) for q in ("gone", "damp", "blue") if q in k}
    if nails is not None:
        kw["mark"] = np.broadcast_to(S[None] - nails, P.shape[:2])
    elif pale is not None:
        kw["mark"] = 10.0 + np.clip(pale(P), 0, 1)
    T = lattice(n + 1, m)
    ref = (P.reshape(-1, 3)[T].mean(1) - (np.repeat(c[:-1], m - 1, 0)[np.r_[:n * (m - 1), :n * (m - 1)]] + d * L / n / 2 - (0 if back else 1) * o * t / 2))
    H.add(P.reshape(-1, 3), T, uv.reshape(-1, 2), mat, ref, edge=edge, who=who, **kw)
    for e, on, sg in ((0, ends[0], -1), (-1, ends[1], 1)):
        if on:
            ring = P[e] if back else P[e]
            q = ring[:-1] if back else ring
            V = np.concatenate([q, [q.mean(0)]])
            i = np.arange(len(q))
            TT = np.stack([i, (i + 1) % len(q), np.full(len(q), len(q))], 1)
            flat_uv = np.stack([(V - c[e]) @ s / sx + off[0], (V - c[e]) @ o / sz + off[1]], 1)
            H.add(V, TT, flat_uv, mat, d * sg, who=who, **{"edge": 0.9, "blue": 0.55 if mat in ("Tar", "New") else None, **{q_: (None if v is None else np.append(v[e][:len(q)], v[e].mean())) for q_, v in kw.items() if q_ != "mark"}})      # end grain drinks and goes dark


def lathe(H, prof, at, mat, n=24, axis=(0, 0, 1), arc=(0, TAU), **k):
    """prof: (radius, height), from below to above on the outside."""
    prof = np.asarray(prof, float)
    z = unit(np.asarray(axis, float))
    x = unit(np.cross(z, [0.31, 0.95, 0.1]))
    y = np.cross(z, x)
    th = np.linspace(arc[0], arc[1], n + 1)
    e = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y
    P = np.asarray(at, float) + e[:, None] * prof[None, :, :1] + z * prof[None, :, 1:]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    r = max(prof[:, 0].max(), 1e-3)
    uv = np.stack(np.broadcast_arrays(th[:, None] * r / 2.4, s[None] / 2.4), -1)
    T = lattice(*P.shape[:2])
    dz, dr = np.gradient(prof[:, 1]), np.gradient(prof[:, 0])
    N = unit(e[:, None] * dz[None, :, None] - z * dr[None, :, None]).reshape(-1, 3)
    H.add(P.reshape(-1, 3), T, uv, mat, N[T].mean(1), **k)


def tube(H, path, r, mat, n=8, out=1.0, **k):
    P = np.asarray(path, float)
    t = unit(np.gradient(P, axis=0))
    x, fr = np.array([0.13, 0.2, 0.97]), []
    for i in range(len(P)):
        x = unit(x - t[i] * (x @ t[i]))
        fr.append(x)
    a = np.array(fr)
    b = np.cross(t, a)
    th = np.linspace(0, TAU, n + 1)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    N = np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None]
    V = P[:, None] + N * r[:, None, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    uv = np.stack(np.broadcast_arrays(th[None] * r.mean() / 1.2, s[:, None] / 2.4), -1)
    T = lattice(*V.shape[:2])
    H.add(V.reshape(-1, 3), T, uv, mat, N.reshape(-1, 3)[T].mean(1) * out, **k)
    for e, sg in ((0, -1), (-1, 1)):
        q = np.concatenate([V[e][:-1], [P[e]]])
        i = np.arange(n)
        H.add(q, np.stack([i, (i + 1) % n, np.full(n, n)], 1), q[:, :2] / 2.4, mat, t[e] * sg, **{a_: v for a_, v in k.items() if np.ndim(v) == 0})


def plane(H, a, b, c, d, mat, out, n=(2, 2), uv=None, **k):
    """A flat piece between four corners."""
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing="ij")
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d))
    P = ((1 - u) * (1 - v))[..., None] * a + (u * (1 - v))[..., None] * b + (u * v)[..., None] * c + ((1 - u) * v)[..., None] * d
    U = np.stack([u, v], -1) if uv == "own" else np.stack([u * np.linalg.norm(b - a), v * np.linalg.norm(d - a)], -1) / 2.4
    H.sheet(P, U, mat, out, **k)


# ------------------------------------------------------------------ what time has done to it
def finish(H, home=(0.0, 0.0, 0.0), far=12.0):
    """The rays and the colours: gives the parts as the crypt's builder writes them, with the sky in a second set of UVs. home: where the origin of the mesh lies in the mission's frame."""
    P0 = np.concatenate([p["V"][p["T"]] for p in H.p if p["mat"] not in ("Glass",)]) * 1000
    out = []
    V = np.concatenate([p["V"] for p in H.p])
    N = []
    for p in H.p:
        a = np.zeros_like(p["V"])
        q = p["V"][p["T"]]
        f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        for j in range(3):
            np.add.at(a, p["T"][:, j], f)
        N.append(unit(a))
    N = np.concatenate(N)
    X = V * 1000 + N * 3.0
    ao = G.open_sky(P0, X, N, 28, 260.0, 0.5).astype(float)
    sky = G.open_sky(P0, X + N * 4.0, np.broadcast_to([0, 0, 1.0], X.shape), 40, far * 1000, 0.5).astype(float)
    sun = G.open_sky(P0, X + N * 4.0, np.broadcast_to(SUN, X.shape), 36, far * 1000, 0.5).astype(float) * np.clip(N @ SUN * 1.25, 0, 1)
    o = 0
    for p in H.p:
        k = slice(o, o + len(p["V"]))
        o += len(p["V"])
        q = dict(P=V[k], N=N[k], ao=ao[k], sky=sky[k], sun=sun[k], edge=p["edge"], who=p["who"])
        gone, damp, blue = RULES.get(p["mat"], RULES["Tar"])(**q)
        gone, damp, blue = (np.where(np.isnan(p[a]), b, p[a]) for a, b in (("gone", gone), ("damp", damp), ("blue", blue)))
        one = B.part(p["V"] - np.asarray(home), p["T"], p["uv"], np.stack([gone, damp, blue, np.clip(0.25 + 0.95 * ao[k], 0, 1) * (0.68 + 0.32 * p["who"] if p["mat"] in ("Tar", "New", "Inner") else 1.0)], -1), p["mat"], p["smooth"])
        one["to"] = p["to"]
        one["sky"] = np.stack([np.clip(sky[k] * p["cold"], 0, 1), p["mark"]], 1)
        out.append(one)
    return out


def r_tar(P, N, ao, sky, sun, edge, who):
    n1, n2 = nz(P, 1.3, 71), nz(P * [1, 1, 0.3], 0.35, 72)
    side = np.abs(N[:, 2]) < 0.6
    foot = sm(1.95, 1.45, P[:, 2] + 0.25 * n1) * side
    gone = 0.14 + 0.80 * sm(0.04, 0.55, sun) + 0.26 * n1 + 0.16 * n2 + 0.34 * (who - 0.5) + 0.14 * edge + 0.25 * foot * (sun > 0.05) + 0.25 * np.clip(N[:, 2], 0, 1)
    low = sm(1.80, 1.50, P[:, 2] + 0.16 * n1 + 0.06 * n2) * side      # the lowest hand's breadths never dry: dark, a little green
    damp = np.clip(0.95 * low + 0.35 * sm(0.3, 0.0, sun) * sm(0.05, 0.4, n1) + 0.5 * sm(1.25, 0.6, P[:, 2]), 0, 1)
    below = np.clip(2.16 - P[:, 2], 0, None)                         # what the rain has carried down from the brackets of the sill, which stands at x -1.6
    x = np.min(np.abs(P[:, :1] - np.array([-2.55, -1.6, -0.65])), 1)
    run = 0.62 * np.exp(-(x / (0.024 + 0.02 * below)) ** 2) * np.exp(-below / 0.42) * (P[:, 2] < 2.18) * (P[:, 1] < -7.05) * (N[:, 1] < -0.3) * (P[:, 1] > -7.16)
    return gone, damp, run


def r_paint(P, N, ao, sky, sun, edge, who):
    n1, n2 = nz(P, 0.7, 73), nz(P * [1, 1, 0.35], 0.16, 74)
    foot = sm(2.0, 1.52, P[:, 2] + 0.15 * n1)
    return 0.10 + 0.42 * sm(0.05, 0.6, sun) + 0.40 * n1 + 0.30 * n2 + 0.42 * edge + 0.40 * foot + 0.15 * (who - 0.5), 0.5 * foot * (0.5 + n1), np.zeros(len(P))


def r_inner(P, N, ao, sky, sun, edge, who):
    n1 = nz(P, 0.9, 75)
    soot = sm(3.2, 4.2, P[:, 2] + 0.3 * n1) * 0.40 + 0.75 * np.exp(-(((P[:, 0] - 2.35) / 0.55) ** 2 + ((P[:, 1] + 3.35) / 0.6) ** 2)) * sm(1.6, 2.4, P[:, 2]) + 0.5 * (1 - ao)
    return np.ones(len(P)), np.clip(0.18 * (who - 0.5) + 0.12 * n1 + 0.1, 0, 1), np.clip(soot + 0.18 * n1, 0, 1)


def r_tin(P, N, ao, sky, sun, edge, who):
    n1, n2 = nz(P, 0.8, 76), nz(P, 0.2, 77)
    return 0.28 + 0.75 * (who - 0.45) + 0.40 * n1 + 0.22 * n2 + 0.35 * edge, np.zeros(len(P)), np.clip(0.5 * edge + 0.3 * n1, 0, 1)


def r_concrete(P, N, ao, sky, sun, edge, who):
    n1, n2 = nz(P, 0.9, 78), nz(P, 0.22, 79)
    return 0.05 + 0.24 * n1 + 0.16 * n2 + 0.62 * edge, np.clip(0.1 + 0.25 * n1, 0, 1), np.zeros(len(P))


RULES = {"Tar": r_tar, "New": r_tar, "Paint": r_paint, "Inner": r_inner, "Tin": r_tin, "Concrete": r_concrete, "Glass": r_concrete, "Label": r_concrete, "Chalk": r_concrete, "Fire": r_concrete, "Inside": r_concrete}


def walk(name, pieces):
    o = np.cumsum([0] + [len(v) for v, _ in pieces])
    V, T = np.concatenate([v for v, _ in pieces]), np.concatenate([t + k for (_, t), k in zip(pieces, o)])
    B.write("SM_Cabin33_%s_Walk" % name, [B.part(V, T, V[:, :2], np.ones((len(V), 4)), "Tar", 20.0)])


# ------------------------------------------------------------------ the cabin
X0, X1, Y0, Y1 = -3.095, 3.095, -7.095, -2.905                       # the faces of its boards; cover strips and casings stand 18 mm before them
EAVE, RIDGE, YR, PORCH = 4.02, 4.86, -5.0, (-1.40, 3.70)             # where the roof begins, its ridge, and where it ends over the porch
DOOR, WIN, SEA = (0.0, 0.9, 1.5, 3.5), (1.5, 2.5, 2.4, 3.2), (-0.6, 0.6, 2.3, 3.3)       # x, x, z, z of the openings: the door and the window in the south, the window over the water
PIPE = (2.35, -3.42)


def roof_z(y):
    return EAVE + (RIDGE - EAVE) * (1 - np.abs(np.asarray(y) - YR) / (YR + 7.05))


def spans(lo, hi, holes):
    """What is left of a line when the holes are taken out of it."""
    e = [(lo, hi)]
    for a, b in holes:
        e = [q for x, y in e for q in ((x, min(y, a)), (max(x, b), y)) if q[1] - q[0] > 0.012]
    return e


RAILS = (1.64, 2.66, 3.74)                                           # the heights at which the boards are nailed; M_Cabin33_Layers knows them too


def upright(H, at, lo, hi, z0, top, out, seed, holes=(), mat="Tar", wide=0.178, strips=True, back=False, newer=()):
    """A wall of upright boards with a strip over every joint. at(s, d): the place s metres along the wall, d in front of it; holes: (s, s, z, z); top: a height or a function of the place; newer: where a board has been replaced not long ago."""
    r = rng(seed)
    out = np.asarray(out, float)
    marks = sorted({lo, hi, *(h[0] for h in holes), *(h[1] for h in holes)})
    marks = [q for q in marks if lo <= q <= hi]
    tops = top if callable(top) else lambda s: top                   # noqa: E731
    k = 0

    def pieces(s):
        return spans(z0, float(tops(s)), [(h[2], h[3]) for h in holes if h[0] - 0.002 < s < h[1] + 0.002])

    def put(s, w, t, d, za, zb):
        nonlocal k
        k += 1
        hi_ = float(tops(s))
        slope = (float(tops(s + 0.05)) - float(tops(s - 0.05))) / 0.1 * w / 2 if zb > hi_ - 0.02 else 0.0
        a, b = (*at(s, d), za + (r.normal(0, 0.006) if za < z0 + 0.01 else 0.0)), (*at(s, d), zb)
        side = np.cross([0, 0, 1.0], out) @ (np.array([*at(s + 1, 0), 0]) - np.array([*at(s, 0), 0]))
        fresh_ = t > 0.02 and any(abs(s - q) < w / 2 for q in newer)
        off = r.normal(0, 0.007) if t < 0.02 else r.choice([-1, 1]) * w * r.uniform(0.10, 0.30)
        board(H, a, b, out, w, t, seed * 1000 + k, "New" if fresh_ else mat, cut=(0.0, slope * np.sign(side)), cup=r.normal(0, 0.0012), back=back, bow=0.002, nails=off * side, **(dict(gone=1.0) if fresh_ else {}))
        for z in RAILS:
            if za + 0.03 < z < zb - 0.03:
                lathe(H, [(0.0046, -0.001), (0.0042, 0.0010), (0.0020, 0.0019), (0.0, 0.0021)], (*at(s + off, d + t / 2), z), "Tin", 7, out, gone=1.0, blue=0.7)
    for a, b in zip(marks[:-1], marks[1:]):
        n = max(1, int(round((b - a) / wide)))
        w = r.uniform(0.85, 1.15, n)
        e = a + np.concatenate([[0], np.cumsum(w * (b - a) / w.sum())])
        for i in range(n):
            for za, zb in pieces((e[i] + e[i + 1]) / 2):
                put((e[i] + e[i + 1]) / 2, e[i + 1] - e[i] - 0.004, 0.022, -0.011 + r.normal(0, 0.0012), za, zb)
            if strips and i:
                for za, zb in pieces(e[i]):
                    put(e[i] + r.normal(0, 0.004), r.uniform(0.040, 0.052), 0.018, 0.0085, za + 0.004, zb - 0.004)
        if strips and b < hi and not any(abs(b - q) < 0.01 for h in holes for q in h[:2]):
            for za, zb in pieces(b):
                put(b, 0.046, 0.018, 0.0085, za, zb)


def level(H, at, lo, hi, z0, z1, out, seed, holes=(), mat="Inner", wide=0.135, t=0.02, step=0.16):
    """A lining of boards that lie level. at(s, d) as before."""
    r = rng(seed)
    n = int(round((z1 - z0) / wide))
    h = (z1 - z0) / n
    for i in range(n):
        z = z0 + (i + 0.5) * h
        for a, b in spans(lo, hi, [(q[0], q[1]) for q in holes if q[2] < z + h * 0.45 and q[3] > z - h * 0.45]):
            cutat = [a] + ([a + (b - a) * r.uniform(0.3, 0.7)] if b - a > 3.2 else []) + [b]
            for p, q in zip(cutat[:-1], cutat[1:]):
                board(H, (*at(p + 0.001, -t / 2 + r.normal(0, 0.0008)), z), (*at(q - 0.001, -t / 2 + r.normal(0, 0.0008)), z), out, h - 0.0022, t, seed * 1000 + i * 7 + int(q * 10), mat, step=step, worn=0.45, back=False, bow=0.0, ends=(False, False))


def floor(H, x0, x1, y0, y1, z, seed, mat, wide=0.15, gap=0.004, t=0.03, blue=None, **k):
    r = rng(seed)
    n = int(round((y1 - y0) / wide))
    h = (y1 - y0) / n
    for i in range(n):
        y = y0 + (i + 0.5) * h
        marks = [x0, x1] if x1 - x0 < 4 else [x0, x0 + (x1 - x0) * r.uniform(0.3, 0.7), x1]
        for a, b in zip(marks[:-1], marks[1:]):
            down = abs(r.normal(0, 0.0008))
            board(H, (a + 0.0015, y, z - t / 2 - down), (b - 0.0015, y, z - t / 2 - down), (0, 0, 1), h - gap, t, seed * 1000 + i * 3 + int(b * 7), mat, step=0.12, worn=0.7, back=False, bow=0.0, flat=True, blue=blue, **k)


def corrugated(H, x0, x1, a, b, seed, who, lift=0.0):
    """A sheet of corrugated iron from the point a (y, z) up to b, seen from both sides; its waves run up and down."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.hypot(*(b - a))
    d = (b - a) / L
    n = np.array([-d[1], d[0]]) * (1 if d[0] > 0 else -1)
    pitch = 0.0762
    x = np.arange(x0, x1 + 1e-6, pitch / 8)
    y = np.linspace(0, L, int(L / 0.09) + 1)
    X, Y = np.meshgrid(x, y, indexing="ij")
    Q = np.stack([X, Y + seed * 3.1, 0 * X], -1)
    dent = 0.006 * nz(Q, 0.5, 90, 3) + 0.0035 * nz(Q, 0.16, 91, 3)
    curl = np.exp(-Y / 0.10) * (0.016 * np.clip(nz(Q * [1, 0, 0], 0.35, 92, 2) + 0.15, 0, 1))         # its lower edge has been bent by ladders and snow
    h = 0.0092 * np.cos(X / pitch * TAU) + dent + curl + lift
    e = np.maximum(np.exp(-Y / 0.05), 0.8 * np.exp(-np.minimum(X - x0, x1 - X) / 0.03))
    crest = np.cos(X / pitch * TAU)
    nail = np.zeros_like(X)
    for yn in np.arange(0.09, L, 0.72):
        for xn in np.arange(np.ceil(x0 / pitch) * pitch, x1, pitch * 3):
            r2 = np.hypot(X - xn, (Y - yn) * 0.9)
            nail = np.maximum(nail, np.exp(-(r2 / 0.022) ** 2))
            nail = np.maximum(nail, 0.75 * np.exp(-((X - xn) / 0.012) ** 2) * sm(0.0, -0.02, Y - yn) * np.exp((Y - yn) / 0.35))
    n1, n2 = nz(Q, 0.75, 93, 3), nz(Q * [1, 0.3, 1], 0.2, 94, 4)
    gone = np.clip(0.14 + 0.85 * who + 0.42 * n1 + 0.26 * n2 + 0.45 * e + 0.55 * nail - 0.10 * crest, 0, 1)
    blue = np.clip(0.55 * nail + 0.35 * e * (0.5 + n2) + 0.4 * who * sm(0.0, 0.4, n2), 0, 1)
    uv = np.stack([X * 1.12, Y], -1) / 2.4 + rng(seed).uniform(0, 1, 2)
    for sg in (1, -1):
        P = np.stack([X, a[0] + d[0] * Y + n[0] * (h + sg * 0.0008), a[1] + d[1] * Y + n[1] * (h + sg * 0.0008)], -1)
        H.sheet(P, uv, "Tin", np.array([0, n[0], n[1]]) * sg, gone=gone if sg > 0 else np.clip(gone * 0.7 + 0.1, 0, 1), blue=blue * (1 if sg > 0 else 0.4), edge=e, smooth=60.0, who=who)
    for yn in np.arange(0.09, L, 0.72):
        for xn in np.arange(np.ceil(x0 / pitch) * pitch, x1, pitch * 3):
            lathe(H, [(0.0105, -0.001), (0.0095, 0.0025), (0.005, 0.0045), (0.0, 0.005)], (xn, a[0] + d[0] * yn + n[0] * (0.0095 + lift), a[1] + d[1] * yn + n[1] * (0.0095 + lift)), "Tin", 8, (0, n[0], n[1]), gone=1.0, blue=0.6)


def casing(H, x0, x1, z0, z1, y, out, seed, w=0.085, sill=False, mat="Paint"):
    """Four boards round an opening, on the face of the wall."""
    d = 0.006 * out
    for i, x in enumerate((x0 - w / 2, x1 + w / 2)):
        board(H, (x, y + d, z0 - (0.004 if sill else 0.0)), (x, y + d, z1 + 0.002), (0, out, 0), w, 0.024, seed + i, mat, bow=0.0015)
    board(H, (x0 - w - 0.012, y + d * 1.4, z1 + w / 2), (x1 + w + 0.012, y + d * 1.4, z1 + w / 2), (0, out, 0), w, 0.026, seed + 3, mat, bow=0.0015)
    if sill:
        board(H, (x0 - w - 0.02, y + 0.020 * out, z0 - 0.017), (x1 + w + 0.02, y + 0.020 * out, z0 - 0.017), (0, 0.10 * out, 1), 0.105, 0.030, seed + 4, mat, bow=0.0015)


def window(H, x0, x1, z0, z1, y, nx, nz_, seed, frost=1.0):
    """A sash with its panes, in the middle of the wall; seen from both sides."""
    f, b, t = 0.052, 0.022, 0.036
    for i, (a, c) in enumerate((((x0 + f / 2, y, z0), (x0 + f / 2, y, z1)), ((x1 - f / 2, y, z0), (x1 - f / 2, y, z1)))):
        board(H, a, c, (0, -1, 0), f, t, seed + i, "Paint", bow=0.0, worn=0.6)
    for i, z in enumerate((z0 + f / 2, z1 - f / 2)):
        board(H, (x0 + f, y, z), (x1 - f, y, z), (0, -1, 0), f, t, seed + 3 + i, "Paint", bow=0.0, worn=0.6)
    xs, zs = np.linspace(x0 + f, x1 - f, nx + 1), np.linspace(z0 + f, z1 - f, nz_ + 1)
    for i, x in enumerate(xs[1:-1]):
        board(H, (x, y, z0 + f), (x, y, z1 - f), (0, -1, 0), b, t * 0.8, seed + 6 + i, "Paint", bow=0.0, worn=0.6)
    for i, z in enumerate(zs[1:-1]):
        board(H, (x0 + f, y, z), (x1 - f, y, z), (0, -1, 0), b, t * 0.7, seed + 9 + i, "Paint", bow=0.0, worn=0.6)
    for a, b_ in zip(xs[:-1], xs[1:]):
        for c, e in zip(zs[:-1], zs[1:]):
            plane(H, (a, y + 0.004, c), (b_, y + 0.004, c), (b_, y + 0.004, e), (a, y + 0.004, e), "Glass", (0, -1, 0), uv="own", gone=0.0, damp=0.0, blue=0.0)
    for x, sg in ((x0, -1), (x1, 1)):                                # the lining of the opening
        board(H, (x + 0.011 * sg, -7.025 if y < -5 else -2.975, z0 - 0.01), (x + 0.011 * sg, -7.025 if y < -5 else -2.975, z1 + 0.01), (-sg, 0, 0), 0.152, 0.022, seed + 12 + sg, "Paint", bow=0.0, worn=0.5, back=False)
    for z, sg in ((z0, -1), (z1, 1)):
        board(H, (x0 - 0.02, -7.025 if y < -5 else -2.975, z + 0.011 * sg), (x1 + 0.02, -7.025 if y < -5 else -2.975, z + 0.011 * sg), (0, 0, -sg), 0.152, 0.022, seed + 15 + sg, "Paint", bow=0.0, worn=0.5, back=False)


def rust(H, *a, **k):
    board(H, *a, mat="Tin", bow=0.0, gone=0.92, blue=0.5, **k)


def cabin():
    H = Heap()
    south, north = (lambda s, d: (s, Y0 - d)), (lambda s, d: (s, Y1 + d))
    east, west = (lambda s, d: (X1 + d, s)), (lambda s, d: (X0 - d, s))
    # the walls: tarred boards outside, narrow boards inside
    hole_s, hole_n = (DOOR, WIN), (SEA, (0.86, 1.64, 1.5, 3.42))
    upright(H, south, X0, X1, 1.415, EAVE - 0.02, (0, -1, 0), 11, hole_s, newer=(-2.32, -0.70, 2.74))
    upright(H, north, X0, X1, 1.415, EAVE - 0.02, (0, 1, 0), 12, hole_n)
    gable = lambda s: float(roof_z(s)) - 0.055                        # noqa: E731
    upright(H, east, Y0, Y1, 1.415, gable, (1, 0, 0), 13, newer=(-5.75,))
    upright(H, west, Y0, Y1, 1.415, gable, (-1, 0, 0), 14)
    for i, (x, y, o) in enumerate(((X0, Y0, (0, -1, 0)), (X1, Y0, (0, -1, 0)), (X0, Y0, (-1, 0, 0)), (X1, Y0, (1, 0, 0)), (X0, Y1, (0, 1, 0)), (X1, Y1, (0, 1, 0)), (X0, Y1, (-1, 0, 0)), (X1, Y1, (1, 0, 0)))):
        o = np.array(o, float)                                       # two boards on every corner
        c = np.array([x, y, 0.0]) + o * 0.011 + np.array([-np.sign(x) * 0.045 if o[0] == 0 else 0.0, -np.sign(y + 5) * 0.045 if o[1] == 0 else 0.0, 0])
        board(H, c + [0, 0, 1.41], c + [0, 0, EAVE - 0.03], o, 0.105, 0.022, 600 + i, "Tar")
    I = 0.145
    H.to = "Room"                                                    # the room is a mesh of its own: the bounced light sees only a few sides of each mesh
    level(H, lambda s, d: (s, Y0 + I - d), X0 + 0.1, X1 - 0.1, FLOOR, 4.0, (0, 1, 0), 21, [(DOOR[0] - 0.005, DOOR[1] + 0.005, *DOOR[2:]), WIN])
    level(H, lambda s, d: (s, Y1 - I + d), X0 + 0.1, X1 - 0.1, FLOOR, 4.0, (0, -1, 0), 22, [SEA, (0.86, 1.64, 1.5, 3.42)])
    level(H, lambda s, d: (X1 - I + d, s), Y0 + 0.1, Y1 - 0.1, FLOOR, 4.0, (-1, 0, 0), 23)
    level(H, lambda s, d: (X0 + I - d, s), Y0 + 0.1, Y1 - 0.1, FLOOR, 4.0, (1, 0, 0), 24)
    H.to = ""
    # a dark skin in the middle of the walls and over the ceiling, so that no light comes through a joint
    dark = dict(gone=1.0, blue=1.0, damp=0.0)
    for x0, x1, z0, z1 in ((X0 + .07, DOOR[0] - .024, 1.4, 4.05), (DOOR[1] + .024, WIN[0] - .024, 1.4, 4.05), (WIN[1] + .024, X1 - .07, 1.4, 4.05), (WIN[0] - .024, WIN[1] + .024, 1.4, WIN[2] - .024), (WIN[0] - .024, WIN[1] + .024, WIN[3] + .024, 4.05), (DOOR[0] - .024, DOOR[1] + .024, DOOR[3] + .024, 4.05)):
        for o in (-1, 1):
            plane(H, (x0, Y0 + 0.07, z0), (x1, Y0 + 0.07, z0), (x1, Y0 + 0.07, z1), (x0, Y0 + 0.07, z1), "Inner", (0, o, 0), **dark)
    for x0, x1, z0, z1 in ((X0 + .07, SEA[0] - .024, 1.4, 4.05), (SEA[1] + .024, X1 - .07, 1.4, 4.05), (SEA[0] - .024, SEA[1] + .024, 1.4, SEA[2] - .024), (SEA[0] - .024, SEA[1] + .024, SEA[3] + .024, 4.05)):
        for o in (-1, 1):
            plane(H, (x0, Y1 - 0.07, z0), (x1, Y1 - 0.07, z0), (x1, Y1 - 0.07, z1), (x0, Y1 - 0.07, z1), "Inner", (0, o, 0), **dark)
    for x in (X0 + 0.07, X1 - 0.07):
        for o in (-1, 1):
            plane(H, (x, Y0 + 0.07, 1.4), (x, Y1 - 0.07, 1.4), (x, Y1 - 0.07, 4.05), (x, Y0 + 0.07, 4.05), "Inner", (o, 0, 0), **dark)
    for o in (-1, 1):
        plane(H, (X0 + .07, Y0 + .07, 4.045), (X1 - .07, Y0 + .07, 4.045), (X1 - .07, Y1 - .07, 4.045), (X0 + .07, Y1 - .07, 4.045), "Inner", (0, 0, o), **dark)
        plane(H, (X0 + .02, Y0 + .02, 1.455), (X1 - .02, Y0 + .02, 1.455), (X1 - .02, Y1 - .02, 1.455), (X0 + .02, Y1 - .02, 1.455), "Inner", (0, 0, o), **dark)
    # ceiling, floor, porch
    H.to = "Room"
    for i in range(27):
        y = Y0 + I + (i + 0.5) * (Y1 - Y0 - 2 * I) / 27
        board(H, (X0 + 0.1, y, 4.012), (X1 - 0.1, y, 4.012), (0, 0, -1), 0.1420, 0.02, 25000 + i, "Inner", step=0.2, worn=0.4, back=False, bow=0.0, ends=(False, False))
    for a, b, o in (((X0 + I, Y0 + I), (X1 - I, Y0 + I), (0, 1)), ((X0 + I, Y1 - I), (X1 - I, Y1 - I), (0, -1)), ((X0 + I, Y0 + I), (X0 + I, Y1 - I), (1, 0)), ((X1 - I, Y0 + I), (X1 - I, Y1 - I), (-1, 0))):
        d = np.array([*o, 0]) * 0.009                                # a strip where the walls meet the ceiling
        board(H, np.array([*a, 3.982]) + d, np.array([*b, 3.982]) + d, (*o, 0), 0.045, 0.019, 25200 + int(a[0] * 10 + b[1] * 7), "Inner", step=0.2, worn=0.5, bow=0.0)
    for y in (-5.9, -4.1):
        board(H, (X0 + 0.1, y, 3.94), (X1 - 0.1, y, 3.94), (0, 0, -1), 0.09, 0.125, 25100 + int(y * 10), "Inner", step=0.12, worn=1.0)
    path = lambda P: np.clip(0.10 + 0.20 * nz(P, 0.7, 95) + 0.55 * np.exp(-(((P[..., 0] - 2.35) / 0.5) ** 2 + ((P[..., 1] + 4.1) / 0.35) ** 2)) + 0.25 * np.exp(-(((P[..., 0] - 0.45) / 0.5) ** 2 + ((P[..., 1] + 6.7) / 0.35) ** 2)), 0, 1)      # noqa: E731
    floor(H, X0 + 0.1, X1 - 0.1, Y0 + 0.12, Y1 - 0.12, FLOOR, 31, "Inner", 0.148, 0.0028, blue=path)
    H.to = ""
    floor(H, -3.05, 3.05, Y1 + 0.004, -1.60, FLOOR - 0.012, 32, "Tar", 0.142, 0.009, gone=1.0)
    board(H, (-3.05, -1.585, 1.425), (3.05, -1.585, 1.425), (0, 1, 0), 0.13, 0.032, 3301, "Tar")
    board(H, (0.0 - 0.02, -7.05, FLOOR - 0.014), (0.92, -7.05, FLOOR - 0.014), (0, -0.12, 1), 0.155, 0.040, 3302, "Tar", gone=1.0)                          # the threshold
    # what carries it
    for i, x in enumerate((-2.86, -0.98, 0.98, 2.86)):
        board(H, (x, -7.0, 1.37), (x, -1.62, 1.37), (0, 0, 1), 0.13, 0.15, 3400 + i, "Tar", step=0.15)
        for y, z0 in ((-6.75, 0.55), (-1.86, -0.9)):
            t = np.linspace(0, 1, 16)
            q = np.stack([x + 0.012 * np.sin(3 * t + i), y + 0.010 * np.cos(2 * t + i), z0 + (1.30 - z0) * t], 1)
            tube(H, q, 0.082 + 0.006 * np.sin(9 * t + i) - 0.010 * np.exp(-((q[:, 2] - 0.36) / 0.10) ** 2), "Tar", 14, gone=np.repeat(np.clip(0.30 + 0.7 * sm(0.75, 0.40, q[:, 2]), 0, 1), 15), damp=np.repeat(sm(0.62, 0.36, q[:, 2]), 15))
    # the step at the door
    for i in range(4):
        y = -7.215 - 0.193 * i
        board(H, (-0.5, y, 1.421), (1.4, y, 1.421), (0, 0, 1), 0.186, 0.038, 3500 + i, "Tar", gone=1.0, flat=True, bow=0.0015, pale=lambda P: 0.95 * np.exp(-((P[..., 0] - 0.45) / 0.46) ** 2 - ((P[..., 1] + 7.47) / 0.30) ** 2) * (0.75 + 0.5 * nz(P, 0.25, 98)))
    for x in (-0.36, 0.45, 1.26):
        board(H, (x, -7.86, 1.345), (x, -7.14, 1.345), (0, 0, 1), 0.09, 0.11, 3600 + int(x * 10), "Tar")
    # openings
    casing(H, DOOR[0], DOOR[1], FLOOR - 0.02, DOOR[3], Y0, -1, 4000)
    for x, sg in ((DOOR[0], -1), (DOOR[1], 1)):
        board(H, (x + 0.011 * sg, -7.022, FLOOR), (x + 0.011 * sg, -7.022, DOOR[3] + 0.02), (-sg, 0, 0), 0.146, 0.022, 4010 + sg, "Paint", bow=0.0, back=False)
        board(H, (x - 0.006 * sg, -7.087, FLOOR + 0.01), (x - 0.006 * sg, -7.087, DOOR[3]), (0, -1, 0), 0.012, 0.016, 4014 + sg, "Paint", bow=0.0)
    board(H, (DOOR[0] - 0.02, -7.022, DOOR[3] + 0.011), (DOOR[1] + 0.02, -7.022, DOOR[3] + 0.011), (0, 0, -1), 0.146, 0.022, 4018, "Paint", bow=0.0, back=False)
    casing(H, *WIN, Y0, -1, 4100, sill=True)
    window(H, *WIN, -7.045, 2, 2, 4200)
    casing(H, *SEA, Y1, 1, 4300, sill=True)
    window(H, *SEA, -2.955, 3, 2, 4400)
    H.to = "Room"
    casing(H, WIN[0], WIN[1], WIN[2], WIN[3], Y0 + I, 1, 4500, w=0.07, mat="Inner")
    casing(H, SEA[0], SEA[1], SEA[2], SEA[3], Y1 - I, -1, 4600, w=0.07, mat="Inner")
    casing(H, DOOR[0], DOOR[1], FLOOR, DOOR[3], Y0 + I, 1, 4700, w=0.07, mat="Inner")
    # the way out to the porch: a door of boards that has not been opened this winter
    for i in range(5):
        x = 0.86 + 0.156 * (i + 0.5)
        for y, o, m in ((Y1 - 0.02, 1, "Paint"), (Y1 - I + 0.03, -1, "Inner")):
            H.to = "" if o > 0 else "Room"
            board(H, (x, y, 1.505), (x, y, 3.415), (0, o, 0), 0.1535, 0.024, 4800 + i + 10 * o, m, back=False, bow=0.0)
    H.to = ""
    casing(H, 0.86, 1.64, FLOOR - 0.02, 3.42, Y1, 1, 4820)
    H.to = "Room"
    casing(H, 0.86, 1.64, FLOOR, 3.42, Y1 - I, -1, 4830, w=0.07, mat="Inner")
    for z in (1.85, 3.05):
        H.to = "Room"
        board(H, (0.875, Y1 - I + 0.012, z), (1.625, Y1 - I + 0.012, z), (0, -1, 0), 0.115, 0.024, 4840 + int(z * 10), "Inner")
        H.to = ""
        rust(H, (0.80, Y1 + 0.004, z), (1.42, Y1 + 0.004, z), (0, 1, 0), 0.034, 0.005, 4850 + int(z * 10))
    H.to = "Room"
    rust(H, (1.50, Y1 - I - 0.012, 2.45), (1.74, Y1 - I - 0.012, 2.45), (0, -1, 0), 0.030, 0.016, 4870)                                   # its bolt
    H.to = ""
    # the roof
    s0, s1 = float(roof_z(-7.50)), PORCH[1]
    r = rng(77)
    w = 0.762
    for i in range(9):
        x = -3.42 + i * w
        who = float(np.clip(r.uniform(0.10, 0.62) + (0.4 if i in (2, 7) else 0), 0, 1))
        corrugated(H, x, x + w + 0.06, (-7.50, s0 + 0.075), (YR + 0.015, RIDGE + 0.075), 50 + i, who, 0.0016 * (i % 2))
        who = float(np.clip(r.uniform(0.15, 0.70) + (0.35 if i == 4 else 0), 0, 1))
        corrugated(H, x, x + w + 0.06, (-2.86, float(roof_z(-2.86)) + 0.075), (YR - 0.015, RIDGE + 0.075), 70 + i, who, 0.0016 * (i % 2))
        corrugated(H, x, x + w + 0.06, (PORCH[0], s1 + 0.045), (-2.76, float(roof_z(-2.86)) + 0.058), 90 + i, float(np.clip(who + r.normal(0, 0.15), 0, 1)), 0.0016 * (i % 2))
    for sg in (-1, 1):                                               # the ridge is a bent sheet
        x, v = np.meshgrid(np.linspace(-3.44, 3.50, 60), np.linspace(0, 1, 7), indexing="ij")
        dy, slope = 0.19 * v * sg, (RIDGE - EAVE) / (YR + 7.05)
        z = RIDGE + 0.098 - np.abs(dy) * slope + 0.004 * nz(np.stack([x, dy, 0 * x], -1), 0.3, 96) + 0.010 * np.exp(-(v / 0.12) ** 2) - 0.006 * (v > 0.95)
        for o in (1, -1):
            H.sheet(np.stack([x, YR + dy, z + 0.001 * o], -1), np.stack([x, v * 0.2], -1) / 2.4, "Tin", (0, 0, o), gone=np.clip(0.45 + 0.5 * nz(np.stack([x, dy, 0 * x], -1), 0.5, 97) + 0.4 * v ** 4, 0, 1), blue=0.3 * v, smooth=60.0)
    for i, x in enumerate(np.linspace(-3.30, 3.30, 9)):              # rafters: their tails look out at the eaves
        z = lambda y: float(roof_z(y)) + 0.012                        # noqa: E731
        board(H, (x, -7.44, z(-7.44)), (x, YR, z(YR)), (0, 0, 1), 0.05, 0.09, 5000 + i, "Tar", step=0.2)
        board(H, (x, -2.90, z(-2.90)), (x, YR, z(YR)), (0, 0, 1), 0.05, 0.09, 5020 + i, "Tar", step=0.2)
        board(H, (x, -1.46, s1 - 0.022), (x, -2.90, float(roof_z(-2.86)) - 0.012), (0, 0, 1), 0.05, 0.085, 5040 + i, "Tar", step=0.2)
    for i, x in enumerate((-3.36, 3.41)):                            # the boards at the gables
        o = (np.sign(x), 0, 0)
        board(H, (x, -7.50, s0 + 0.005), (x, YR, RIDGE + 0.005), o, 0.15, 0.022, 5100 + i, "Tar", cut=(0.0, 0.0))
        board(H, (x, -2.86, float(roof_z(-2.86)) + 0.005), (x, YR, RIDGE + 0.005), o, 0.15, 0.022, 5110 + i, "Tar")
        board(H, (x, PORCH[0], s1 - 0.01), (x, -2.86, float(roof_z(-2.86)) - 0.004), o, 0.12, 0.022, 5120 + i, "Tar")
    board(H, (-3.36, PORCH[0] - 0.09, s1 - 0.075), (3.41, PORCH[0] - 0.09, s1 - 0.075), (0, 1, 0), 0.12, 0.06, 5130, "Tar")
    # the porch: posts, rail
    for i, x in enumerate((-2.98, -0.98, 0.98, 2.98)):
        board(H, (x, -1.68, 1.49), (x, -1.68, s1 - 0.10), (0, 1, 0), 0.095, 0.095, 5200 + i, "Tar")
        if i < 3:
            for z in (1.98, 2.42):
                board(H, (x + 0.05, -1.66, z), (x + 1.92 + (0.04 if i != 1 else 0), -1.66, z + 0.006), (0, 1, 0), 0.10 if z > 2.2 else 0.085, 0.028, 5210 + i * 3 + int(z * 10), "Tar", gone=0.85)
    for x in (-3.0, 3.0):
        for z in (1.98, 2.42):
            board(H, (x, -1.72, z), (x, Y1 + 0.02, z), (np.sign(x), 0, 0), 0.09, 0.028, 5230 + int(x * 3 + z * 10), "Tar")
    H.to = "Inside"
    # inside: the table, the bunk's frame, a shelf, the sheet of tin under the stove
    for i in range(5):
        y = -5.40 + 0.164 * (i + 0.5) - 0.01
        board(H, (-1.63 + 0.004 * (i % 3), y, FLOOR + 0.765 - 0.0145), (-0.17 - 0.005 * (i % 2), y, FLOOR + 0.765 - 0.0145), (0, 0, 1), 0.162, 0.029, 5300 + i, "Inner", bow=0.0, flat=True, worn=0.8)
    for x in (-1.53, -0.27):
        for y in (-5.32, -4.67):
            board(H, (x, y, FLOOR), (x, y, FLOOR + 0.736), (0, 1, 0), 0.06, 0.06, 5310 + int(x * 10 + y * 7), "Inner", bow=0.0)
        board(H, (x, -5.29, FLOOR + 0.685), (x, -4.70, FLOOR + 0.685), (1, 0, 0), 0.095, 0.024, 5320 + int(x * 10), "Inner", bow=0.0)
    for y in (-5.32, -4.67):
        board(H, (-1.50, y, FLOOR + 0.685), (-0.30, y, FLOOR + 0.685), (0, 1, 0), 0.095, 0.024, 5330 + int(y * 10), "Inner", bow=0.0)
    x0, x1, y0, y1 = X0 + I + 0.02, -2.02, -5.02, Y1 - I - 0.02      # the bunk
    board(H, (x1, y0, 1.86), (x1, y1, 1.86), (1, 0, 0), 0.20, 0.032, 5400, "Inner")
    board(H, (x0, y0, 1.86), (x1, y0, 1.86), (0, -1, 0), 0.20, 0.032, 5401, "Inner")
    for i, (x, y) in enumerate(((x1 - 0.02, y0 + 0.03), (x1 - 0.02, y1 - 0.05), (x0 + 0.05, y0 + 0.03))):
        board(H, (x, y, FLOOR), (x, y, 2.02 if i < 2 else 1.95), (1, 0, 0), 0.07, 0.07, 5410 + i, "Inner")
    for i in range(9):
        y = y0 + 0.12 + 0.205 * i
        board(H, (x0, y, 1.85), (x1, y, 1.85), (0, 0, 1), 0.12, 0.022, 5420 + i, "Inner", back=False, step=0.3)
    board(H, (-2.62, Y1 - I - 0.115, 2.96), (-0.92, Y1 - I - 0.115, 2.96), (0, 0, 1), 0.21, 0.026, 5500, "Inner", flat=True)
    for x in (-2.45, -1.10):
        board(H, (x, Y1 - I - 0.004, 2.93), (x, Y1 - I - 0.21, 2.93), (0, 0, -1), 0.032, 0.03, 5510 + int(x * 10), "Inner")
        board(H, (x, Y1 - I - 0.012, 2.72), (x, Y1 - I - 0.012, 2.95), (0, -1, 0), 0.035, 0.024, 5520 + int(x * 10), "Inner")
    plane(H, (1.98, -4.36, FLOOR + 0.004), (2.90, -4.36, FLOOR + 0.004), (2.90, -3.08, FLOOR + 0.004), (1.98, -3.08, FLOOR + 0.004), "Tin", (0, 0, 1), (30, 30), gone=0.62, blue=0.35)
    return H


def furniture():
    """The stove, the bed and the things on the shelf: they are painted as a whole by td_cabin33_small.py (set Inside), here only their shape is laid on that sheet again."""
    import td_cabin33_small as S
    make, _, W, H_, _, cut = S.GROUPS["Inside"]
    m = G.Mesh(cut=cut)
    make(m)
    G.pack(m.isl, W, H_, 4)
    N, vid = G.corner_normals(m.isl)
    P, uv = (np.concatenate([i[k] for i in m.isl]) for k in ("P", "tex"))
    slot = np.concatenate([np.full(len(i["P"]), S.SLOTS.get(i["part"], "Inside"), object) for i in m.isl])
    V = np.zeros((vid.max() + 1, 3))
    V[vid.ravel()] = P.reshape(-1, 3)
    V += [0.0, 5000.0, 1000 * FLOOR]                                 # its origin is the middle of the floor; millimetres, y turned round
    ok = (vid[:, 0] != vid[:, 1]) & (vid[:, 1] != vid[:, 2]) & (vid[:, 0] != vid[:, 2])
    return [dict(V=V, T=vid[ok & (slot == k)], N=N[ok & (slot == k)], uv=uv[ok & (slot == k)], col=np.ones((len(V), 4)), sky=np.zeros((len(V), 2)), mat=k) for k in dict.fromkeys(slot)]


def walk_cabin():
    b = block_at
    y0, y1 = -7.10, Y0 + 0.145
    out = [b(-3.1, 3.1, -7.1, -1.60, 1.30, FLOOR), b(-3.1, 0.0, y0, y1, 1.5, 4.0), b(0.9, 1.5, y0, y1, 1.5, 4.0), b(2.5, 3.1, y0, y1, 1.5, 4.0), b(1.5, 2.5, y0, y1, 1.5, 2.4), b(1.5, 2.5, y0, y1, 3.2, 4.0), b(0.0, 0.9, y0, y1, 3.5, 4.0),
           b(-3.1, -2.95, -7.1, -2.9, 1.5, 4.0), b(2.95, 3.1, -7.1, -2.9, 1.5, 4.0), b(-3.1, -0.6, -3.05, -2.9, 1.5, 4.0), b(0.6, 3.1, -3.05, -2.9, 1.5, 4.0), b(-0.6, 0.6, -3.05, -2.9, 1.5, 2.3), b(-0.6, 0.6, -3.05, -2.9, 3.3, 4.0),
           b(-3.4, 3.4, -7.5, -1.4, 4.0, 4.12), b(-0.5, 1.4, -7.9, -7.1, 1.25, 1.44), b(-1.63, -0.17, -5.40, -4.59, 2.23, 2.265), b(-2.95, -2.02, -5.02, -3.05, 1.5, 2.06), b(2.12, 2.58, -4.02, -3.40, 1.5, 2.18), b(-3.03, 3.03, -1.70, -1.62, 1.5, 2.46),
           b(-3.03, -2.97, -2.9, -1.62, 1.5, 2.46), b(2.97, 3.03, -2.9, -1.62, 1.5, 2.46)]
    out += [b(x - 0.08, x + 0.08, y - 0.08, y + 0.08, z, 1.31) for x in (-2.86, -0.98, 0.98, 2.86) for y, z in ((-6.75, 0.55), (-1.86, -0.9))]
    return out


# ------------------------------------------------------------------ its door
HINGE = (0.0, -7.05, 1.5)


def door():
    """Boards, three ledges and a brace, old paint; a thumb latch. The hinges are at x 0.01, it opens inwards. Built where it hangs, for the sake of the light."""
    H = Heap()
    x0, y0, z0 = HINGE
    e = x0 + 0.01 + np.array([0, 0.168, 0.352, 0.523, 0.70, 0.88])

    def worn(P):                                                     # hands at the latch, boots at the foot
        x, z = P[..., 0] - x0, P[..., 2] - z0
        n1, n2 = nz(P, 0.55, 121), nz(P * [1, 1, 0.3], 0.14, 122)
        return np.clip(0.20 + 0.42 * n1 + 0.34 * n2 + 0.62 * np.exp(-((x - 0.80) / 0.10) ** 2 - ((z - 1.02) / 0.20) ** 2) + 0.75 * sm(0.42, 0.04, z + 0.12 * n1) + 0.10 * sm(1.7, 0.9, z), 0, 1)
    for i in range(5):
        c, w = (e[i] + e[i + 1]) / 2, e[i + 1] - e[i] - 0.0035
        board(H, (c, y0 - 0.013, z0 + 0.010), (c, y0 - 0.013, z0 + 1.990), (0, -1, 0), w, 0.022, 7000 + i, "Paint", step=0.05, bow=0.0, back=False, worn=0.9, gone=worn, damp=lambda P: 0.7 * sm(0.25, 0.02, P[..., 2] - z0))
        board(H, (c, y0 - 0.008, z0 + 0.010), (c, y0 - 0.008, z0 + 1.990), (0, 1, 0), w, 0.020, 7010 + i, "Inner", step=0.10, bow=0.0, back=False, worn=0.5)
        for z in (0.22, 1.02, 1.80):
            for dx in (-0.045, 0.045):
                lathe(H, [(0.0052, -0.001), (0.0046, 0.0012), (0.002, 0.0022), (0.0, 0.0024)], (c + dx, y0 - 0.0238, z0 + z + 0.012 * np.sign(dx)), "Tin", 7, (0, -1, 0), gone=1.0, blue=0.7)
    for i, z in enumerate((0.22, 1.02, 1.80)):
        board(H, (x0 + 0.045, y0 + 0.0135, z0 + z), (x0 + 0.855, y0 + 0.0135, z0 + z), (0, 1, 0), 0.125, 0.023, 7020 + i, "Inner", bow=0.0)
    for i, (a, b) in enumerate((((0.09, 0.30), (0.80, 0.94)), ((0.09, 1.10), (0.80, 1.72)))):
        board(H, (x0 + a[0], y0 + 0.0125, z0 + a[1]), (x0 + b[0], y0 + 0.0125, z0 + b[1]), (0, 1, 0), 0.10, 0.021, 7030 + i, "Inner", bow=0.0)
    for z in (0.22, 1.80):                                           # strap hinges on the ledges
        rust(H, (x0 + 0.004, y0 + 0.0275, z0 + z), (x0 + 0.52, y0 + 0.0275, z0 + z), (0, 1, 0), 0.036, 0.005, 7040 + int(z * 10))
        lathe(H, [(0.0, -0.030), (0.0085, -0.030), (0.0085, 0.030), (0.0, 0.030)], (x0 + 0.004, y0 + 0.030, z0 + z), "Tin", 12, gone=0.95, blue=0.4)
        for x in (0.10, 0.24, 0.38, 0.49):
            lathe(H, [(0.0065, 0.0), (0.0055, 0.0025), (0.0, 0.0038)], (x0 + x, y0 + 0.030, z0 + z), "Tin", 8, (0, 1, 0), gone=1.0, blue=0.4)
    # the latch: a plate with a bow to hold, a thumb piece; inside, the bar and its keeper
    x, z = x0 + 0.825, z0 + 1.03
    rust(H, (x, y0 - 0.0265, z - 0.125), (x, y0 - 0.0265, z + 0.105), (0, -1, 0), 0.042, 0.005, 7050)
    q = np.array([(x, y0 - 0.028, z - 0.095), (x, y0 - 0.050, z - 0.085), (x, y0 - 0.064, z - 0.045), (x, y0 - 0.066, z), (x, y0 - 0.056, z + 0.045), (x, y0 - 0.028, z + 0.060)])
    tube(H, G.spline(q, 24), np.interp(np.linspace(0, 1, 24), [0, 0.2, 0.5, 0.8, 1], [0.006, 0.0065, 0.0095, 0.0065, 0.006]), "Tin", 10, gone=0.35, blue=0.2)
    rust(H, (x, y0 - 0.024, z + 0.078), (x, y0 - 0.060, z + 0.086), (0, 0, 1), 0.022, 0.005, 7051)
    rust(H, (x, y0 - 0.0262, z - 0.24), (x, y0 - 0.0262, z - 0.17), (0, -1, 0), 0.036, 0.003, 7052)
    lathe(H, [(0.0055, 0.0), (0.0055, 0.0009), (0.0, 0.0009)], (x, y0 - 0.0280, z - 0.200), "Inner", 12, (0, -1, 0), gone=1.0, blue=1.0)
    rust(H, (x - 0.17, y0 + 0.0305, z + 0.075), (x + 0.075, y0 + 0.0305, z + 0.079), (0, 1, 0), 0.024, 0.007, 7053)
    for a in (-0.02, 0.03):
        rust(H, (x + a, y0 + 0.0385, z + 0.045), (x + a, y0 + 0.0385, z + 0.125), (0, 1, 0), 0.012, 0.006, 7054 + int(a * 100))
    return H


# ------------------------------------------------------------------ the drain
MID, SOLE, HALF = 16.0, 1.095, 0.45


def sole(y):
    return SOLE - 0.0014 * (np.asarray(y) + 17.5)


def slime(z, y, n1, n2):
    """How green a place in the channel is: thick up to ten centimetres over the sole, a thin brown film for a hand above it."""
    up = z - sole(y)
    line = 0.100 + 0.006 * n1 + 0.004 * n2
    return np.clip(0.86 * sm(0.010, -0.012, up - line) * (0.82 + 0.4 * n1) + 0.34 * np.exp(-((up - line) / 0.007) ** 2) + 0.42 * sm(0.09, 0.0, up - line) * (0.55 + n2), 0, 1)


def channel():
    H = Heap()
    y = np.arange(-20.80, -3.799, 0.05)
    c = 0.018
    left = [(-0.600, 0.70), (-0.600, 0.95), (-0.600, 1.15), (-0.600, 1.28), (-0.600, 1.36), (-0.600, 1.425 - c), (-0.600 + c * 0.3, 1.425 - c * 0.3), (-0.600 + c, 1.425), (-0.555, 1.425), (-0.505, 1.425), (-0.450 - c, 1.425), (-0.450 - c * 0.3, 1.425 - c * 0.3), (-0.450, 1.425 - c)]
    down = [(-0.450, 1.425 - c - (1.425 - c - 1.110) * q) for q in np.linspace(0, 1, 16)[1:]]
    prof = left + down + [(-0.446, 1.100), (-0.435, 1.0955)]
    s_ = [(q, 1.095) for q in np.linspace(-0.42, 0.42, 25)]
    prof = np.array(prof + s_ + [(-a, b) for a, b in reversed(prof)])
    base = prof[:, 1] < 1.2
    X, Y = np.meshgrid(prof[:, 0], y)
    Z = np.broadcast_to(prof[:, 1], X.shape) + np.where((np.abs(prof[:, 0]) < 0.4505) & base, sole(Y) - SOLE, 0.0)
    P = np.stack([MID + X, Y, Z], -1)
    n1, n2 = nz(P, 0.8, 131), nz(P, 0.16, 132, 4)
    arris = np.exp(-((np.abs(prof[:, 0]) - 0.453) / 0.02) ** 2 - ((prof[:, 1] - 1.418) / 0.02) ** 2) + 0.7 * np.exp(-((np.abs(prof[:, 0]) - 0.597) / 0.02) ** 2 - ((prof[:, 1] - 1.418) / 0.02) ** 2)
    bite = arris[None] * (0.004 + 0.034 * sm(0.18, 0.50, nz(P * [0.2, 1, 0.2], 0.32, 133, 4)))
    side = np.sign(prof[:, 0])[None]
    inner = np.abs(prof[:, 0])[None] < 0.525
    P[..., 0] += np.where(inner, 1, -1) * side * bite * 0.6
    P[..., 2] -= bite
    joint = np.min(np.abs(Y[..., None] - np.array([-16.6, -12.35, -8.1])), -1)
    g = sm(0.030, 0.004, joint)
    flatbed = (np.abs(prof[:, 0]) < 0.43)[None] & base[None]
    P[..., 2] += flatbed * (0.004 * n2 - 0.003 * sm(0.0, 0.4, n1)) - g * np.where(flatbed, 0.010, 0.0) - g * (prof[:, 1] > 1.42)[None] * 0.012
    P[..., 0] -= g * 0.010 * np.where(inner & ~flatbed, -side, side) * (~flatbed)
    gone = np.clip(0.02 + 0.22 * n1 + 0.16 * n2 + 1.05 * arris[None] * sm(0.10, 0.34, nz(P * [0.2, 1, 0.2], 0.32, 133, 4)) + 0.35 * arris[None] + flatbed * (0.34 + 0.45 * n1) + 0.8 * g * (~flatbed), 0, 1)
    green = np.where((np.abs(prof[:, 0]) < 0.4505)[None], slime(P[..., 2], Y, n1, n2), 0.30 * sm(1.36, 1.28, P[..., 2]) + 0.12 + 0.3 * n1)
    green = np.where(flatbed, np.clip(0.80 + 0.35 * n1 + 0.30 * nz(P * [1, 0.12, 1], 0.12, 134), 0.35, 1), green)
    run = np.exp(-((Y + 16.6) / 0.035) ** 2) * sm(1.40, 1.20, P[..., 2]) * (~flatbed) * inner
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    uv = np.stack([Y, np.broadcast_to(s[None], Y.shape)], -1) / 2.4
    T = lattice(*P.shape[:2])
    e = np.gradient(prof, axis=0)
    N = np.broadcast_to(unit(np.stack([-e[:, 1], 0 * s, e[:, 0]], 1))[None], P.shape).reshape(-1, 3)
    H.add(P.reshape(-1, 3), T, uv, "Concrete", N[T].mean(1), gone=gone, damp=green, blue=np.clip(0.9 * run, 0, 1), smooth=42.0,
          cold=np.where((np.abs(prof[:, 0]) < 0.4505)[None], sm(0.13, 0.24, P[..., 2] - sole(Y) + 0.05 * n1), 1.0))
    for yy, o in ((y[-1], 1), (y[0], -1)):                           # the ends
        for a, b, z0, z1 in ((-0.600, -0.450, 0.70, 1.425), (0.450, 0.600, 0.70, 1.425), (-0.450, 0.450, 0.70, float(sole(yy)))):
            plane(H, (MID + a, yy, z0), (MID + b, yy, z0), (MID + b, yy, z1), (MID + a, yy, z1), "Concrete", (0, o, 0), (9, 9), gone=0.55, damp=0.6, blue=0.0)
    return H


def walk_channel():
    y0, y1 = -20.8, -3.8
    return [block_at(MID - 0.60, MID - 0.45, y0, y1, 0.70, 1.425), block_at(MID + 0.45, MID + 0.60, y0, y1, 0.70, 1.425), block_at(MID - 0.45, MID + 0.45, y0, y1, 0.70, SOLE)]


WALL = dict(x0=13.5, x1=18.5, y0=-21.30, y1=-20.80, z0=0.70, z1=3.10, cx=16.0, cz=1.555, r=0.45)


def crack_x(z):
    """The crack climbs from the pipe's mouth to the top."""
    z = np.asarray(z, float)
    return 16.30 + 0.30 * (z - 1.9) + 0.045 * nz(np.stack([0 * z, 0 * z, z], -1), 0.5, 141, 5, 0.6)


def headwall():
    H, W = Heap(), WALL
    cx, cz, R = W["cx"], W["cz"], W["r"] + 0.085
    a = np.linspace(0, TAU, 289)
    ca, sa = np.cos(a), np.sin(a)
    far = np.minimum(np.where(ca > 0, (W["x1"] - cx), (cx - W["x0"])) / np.maximum(np.abs(ca), 1e-6), np.where(sa > 0, (W["z1"] - cz), (cz - W["z0"])) / np.maximum(np.abs(sa), 1e-6))
    t = np.concatenate([[0, 0.004, 0.012], np.linspace(0.03, 1, 62)])
    rr = R + (far[:, None] - R) * t[None] ** 1.12
    X, Z = cx + rr * ca[:, None], cz + rr * sa[:, None]
    X, Z = np.clip(X, W["x0"], W["x1"]), np.clip(Z, W["z0"], W["z1"])
    P = np.stack([X, np.full(X.shape, W["y1"]), Z], -1)
    n1, n2 = nz(P, 0.9, 142), nz(P, 0.18, 143, 4)
    edge = np.minimum(np.minimum(X - W["x0"], W["x1"] - X), W["z1"] - Z)
    lost = np.exp(-edge / 0.05) * sm(0.05, 0.40, nz(P, 0.42, 144, 4) + 0.1)
    dx = X - crack_x(Z)
    ck = np.exp(-(dx / 0.009) ** 2) * (Z > cz + 0.35)
    spall = sm(0.16, 0.05, np.abs(dx) + 0.12 * n2) * sm(0.10, 0.40, nz(P, 0.5, 145, 3)) * (Z > 1.9) + sm(0.20, 0.08, np.hypot(X - 16.42, Z - 2.55) + 0.12 * n2)
    P[..., 1] += -0.05 * lost - 0.020 * ck - 0.022 * np.clip(spall, 0, 1) * (1 + 0.6 * n2) + 0.0035 * n1 - 0.006 * np.exp(-edge / 0.012)
    gone = np.clip(0.04 + 0.22 * n1 + 0.16 * n2 + 1.1 * lost + 1.1 * np.clip(spall, 0, 1) + 0.25 * ck, 0, 1)
    below = np.clip(2.52 - Z, 0, None)                               # the rust runs out of the crack where a bar lies in it
    rust_ = sm(0.110 + 0.07 * below, 0.0, np.abs(X - 16.44 - 0.02 * nz(P * [0, 0, 1], 0.4, 146))) * sm(2.60, 2.50, Z) * np.exp(-below / 1.15) * (1.05 + 0.6 * nz(P * [1, 1, 0.08], 0.05, 147)) + 0.6 * ck
    wet = np.clip(sm(1.75, 1.15, Z + 0.3 * n1) * 0.8 + 0.5 * np.exp(-((X - cx) / 0.6) ** 2) * sm(1.7, 1.2, Z) + 0.25 * sm(2.85, 3.05, Z) + 0.35 * sm(0.05, 0.45, nz(P * [1, 1, 0.12], 0.30, 148)) * sm(1.9, 3.0, Z), 0, 1)
    H.sheet(P, np.stack([X, Z], -1) / 2.4, "Concrete", (0, 1, 0), gone=gone, damp=wet, blue=np.clip(rust_, 0, 1), smooth=42.0)
    # its back, its ends, its top with a worn edge
    plane(H, (W["x0"], W["y0"], W["z0"]), (W["x1"], W["y0"], W["z0"]), (W["x1"], W["y0"], W["z1"]), (W["x0"], W["y0"], W["z1"]), "Concrete", (0, -1, 0), (50, 25))
    for x, o in ((W["x0"], -1), (W["x1"], 1)):
        plane(H, (x, W["y0"], W["z0"]), (x, W["y1"], W["z0"]), (x, W["y1"], W["z1"]), (x, W["y0"], W["z1"]), "Concrete", (o, 0, 0), (12, 40))
    x, v = np.meshgrid(np.linspace(W["x0"], W["x1"], 100), np.linspace(0, 1, 16), indexing="ij")
    P = np.stack([x, W["y0"] + 0.5 * v, np.full(x.shape, W["z1"])], -1)
    front = np.exp(-(1 - v) * 0.5 / 0.05) * sm(0.05, 0.40, nz(np.stack([x, np.full(x.shape, W["y1"]), np.full(x.shape, W["z1"])], -1), 0.42, 144, 4) + 0.1)
    P[..., 2] += 0.004 * nz(P, 0.3, 149) - 0.045 * front - 0.03 * np.exp(-((x - crack_x(3.1)) / 0.012) ** 2)
    H.sheet(P, P[..., :2] / 2.4, "Concrete", (0, 0, 1), gone=np.clip(0.18 + 0.4 * nz(P, 0.5, 150) + 1.0 * front, 0, 1), damp=np.clip(0.55 + 0.7 * nz(P, 0.4, 151), 0, 1), blue=0.0)
    # the mouth: the end of the pipe stands four centimetres out of the wall; behind it three metres of pipe that go nowhere
    r0 = W["r"]
    prof = np.array([(R, -0.02), (R, 0.030), (R - 0.004, 0.038), (R - 0.012, 0.042), (r0 + 0.040, 0.043), (r0 + 0.012, 0.042), (r0 + 0.003, 0.037), (r0, 0.027), (r0, -0.05), (r0, -0.2), (r0, -0.4), (r0, -0.7), (r0, -1.1), (r0, -1.6), (r0, -2.2), (r0, -3.0)])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    e = np.stack([ca, 0 * ca, sa], -1)
    P = np.array([cx, W["y1"], cz]) + e[:, None] * prof[None, :, :1] + np.array([0, 1.0, 0]) * prof[None, :, 1:]
    lip = np.exp(-((s - s[4]) / 0.05) ** 2)
    chip = lip[None] * sm(0.15, 0.45, nz(P, 0.13, 152, 4))
    P[..., 1] -= 0.018 * chip
    up = P[..., 2] - float(sole(-20.8))
    wet = np.clip(0.95 * sm(0.015, -0.015, up - 0.105 - 0.01 * nz(P, 0.2, 153)) + 0.45 * sm(0.30, 0.10, up) + 0.25, 0, 1)
    T = lattice(*P.shape[:2])
    k = np.arange(len(prof))[np.unravel_index(T[:, 0], P.shape[:2])[1]]
    m = P.reshape(-1, 3)[T].mean(1)
    N = np.where((k >= 7)[:, None], (np.array([cx, 0, cz]) - m) * [1, 0, 1], np.where((k >= 3)[:, None], np.array([0, 1.0, 0]), (m - np.array([cx, 0, cz])) * [1, 0, 1]))
    H.add(P.reshape(-1, 3), T, np.stack([np.broadcast_to(a[:, None] * 0.47, P.shape[:2]), np.broadcast_to(s[None], P.shape[:2])], -1) / 2.4, "Concrete", N, gone=np.clip(0.12 + 0.9 * chip + 0.3 * lip[None] + 0.3 * nz(P, 0.4, 154), 0, 1), damp=wet,
          blue=np.clip(np.broadcast_to(sm(-0.10, -1.5, prof[:, 1])[None], P.shape[:2]) * 1.0, 0, 1) * 0.0, smooth=50.0)
    q = np.linspace(0, TAU, 41)
    V = np.concatenate([np.stack([cx + r0 * np.cos(q), np.full(41, W["y1"] - 3.0), cz + r0 * np.sin(q)], 1), [[cx, W["y1"] - 3.0, cz]]])
    i = np.arange(40)
    H.add(V, np.stack([i, i + 1, np.full(40, 41)], 1), V[:, [0, 2]] / 2.4, "Inner", (0, 1, 0), gone=1.0, blue=1.0, damp=1.0)
    x = float(crack_x(2.52))
    tube(H, G.spline(np.array([(x + 0.09, -20.83, 2.545), (x + 0.03, -20.815, 2.54), (x - 0.04, -20.812, 2.535), (x - 0.13, -20.835, 2.53)]), 14), 0.0075, "Tin", 8, gone=1.0, blue=0.5)                      # the bar
    return H


def walk_wall():
    W = WALL
    out = [block_at(W["x0"], 15.55, W["y0"], W["y1"], W["z0"], W["z1"]), block_at(16.45, W["x1"], W["y0"], W["y1"], W["z0"], W["z1"]), block_at(15.55, 16.45, W["y0"], W["y1"], 2.0, W["z1"]), block_at(15.55, 16.45, W["y0"], W["y1"], W["z0"], 1.10)]
    return out + [block_at(15.55, 16.45, -23.9, -23.8, 0.9, 2.2)]


# ------------------------------------------------------------------ the jetty, the punt, the washing line
def jetty():
    H, r = Heap(), rng(8)
    top, x0, x1, y0, y1 = 0.92, 4.30, 5.70, -2.15, 5.35
    y = y0
    i = 0
    while y < y1 - 0.08:
        w = r.uniform(0.125, 0.155)
        if i not in (23, 37):                                        # two of them have gone
            sag = r.normal(0, 0.004)
            a, b = r.normal(0, 0.022, 2)
            board(H, (x0 + a, y + w / 2, top - 0.0165 + sag), (x1 + b, y + w / 2, top - 0.0165 - sag), (0, 0, 1), w, 0.033, 8000 + i, "Tar", step=0.06, cup=r.normal(0, 0.002), gone=0.62 if i in (12, 13, 31) else 1.0, damp=lambda P: np.clip(0.25 + 0.5 * nz(P, 0.5, 161), 0, 1), worn=1.3, pale=lambda P: 0.7 * np.exp(-((P[..., 0] - 5.0) / 0.34) ** 2))
            for x in (4.52, 5.48):
                for dy in (-0.03, 0.03):
                    lathe(H, [(0.0055, -0.001), (0.0045, 0.001), (0.0, 0.0018)], (x + r.normal(0, 0.008), y + w / 2 + dy, top + 0.0002), "Tin", 7, gone=1.0, blue=0.6)
        y += w + r.uniform(0.007, 0.016)
        i += 1
    for i, x in enumerate((4.52, 5.48)):
        for j, (a, b) in enumerate(((-2.1, 1.6), (1.6, 5.30))):
            board(H, (x, a, 0.795), (x, b, 0.795), (0, 0, 1), 0.085, 0.175, 8100 + 2 * i + j, "Tar", step=0.12, gone=0.7, damp=0.5)
    for j, y in enumerate((-1.0, 1.55, 3.45, 5.20)):
        board(H, (4.24, y + 0.10, 0.70), (5.76, y + 0.10, 0.70), (0, 1, 0), 0.15, 0.06, 8110 + j, "Tar", gone=0.7, damp=0.6)
        for i, x in enumerate((4.24, 5.76)):
            high = 1.62 if j == 3 and i == 1 else 1.30 if j == 3 else 1.02 + 0.05 * r.normal()
            t = np.linspace(-1.5 if y > 0 else -0.4, high, 34)
            q = np.stack([x + 0.03 * np.sin(2.1 * t + i + j) - 0.03 * (t - high) * (1 if i else -1) * 0.5, y + 0.02 * np.cos(1.7 * t + j), t], 1)
            rad = 0.078 - 0.013 * np.exp(-((t - 0.42) / 0.13) ** 2) + 0.004 * np.sin(5 * t + j) - 0.012 * np.exp(-(high - t) / 0.03)
            tube(H, q, rad, "Tar", 16, gone=np.repeat(np.clip(0.55 + 0.6 * sm(0.9, 0.4, t), 0, 1), 17), damp=np.repeat(np.clip(1.0 * sm(0.60, 0.42, t) + 0.25, 0, 1), 17))
    q = np.linspace(0, 1, 60)                                        # the punt's rope, twice round the high post
    c = np.array([5.76, 5.20])
    ring = np.stack([c[0] + 0.03 * np.sin(2.1 * 1.35 + 4) + 0.088 * np.cos(q * 13), c[1] + 0.088 * np.sin(q * 13), 1.34 - 0.055 * q], 1)
    hang = G.spline(np.array([ring[-1], [5.90, 5.12, 1.18], [6.02, 4.85, 0.90], [6.18, 4.40, 0.72], [6.42, 3.98, 0.70]]), 40)
    tube(H, np.concatenate([ring, hang[1:]]), 0.0075, "Inner", 8, gone=1.0, blue=0.05, damp=0.1)
    return H


def walk_jetty():
    return [block_at(4.28, 5.72, -2.15, 5.35, 0.70, 0.92)] + [block_at(x - 0.08, x + 0.08, y - 0.08, y + 0.08, -1.2, z) for y, z in ((-1.0, 1.0), (1.55, 1.0), (3.45, 1.0), (5.20, 1.3)) for x in (4.24, 5.76)]


def punt():
    """Flat below, five metres long, square at both ends; tarred outside, grey inside. Its water line is z 0."""
    H = Heap()
    x = np.linspace(-2.5, 2.5, 84)
    q = np.abs(x) / 2.5
    half = 0.60 - 0.13 * q ** 2.2                                    # half its width at the rail
    rail, keel = 0.275 + 0.045 * q ** 3, -0.085 + 0.24 * sm(0.62, 1.0, q)
    for sg in (-1, 1):
        for out in (1, -1):
            v = np.linspace(0, 1, 13)
            Y = (half[:, None] - 0.085 * (1 - v[None]) - (0.0 if out > 0 else 0.026)) * sg
            Z = keel[:, None] + (rail - keel)[:, None] * v[None] + (0.0 if out > 0 else 0.012 * (1 - v[None]))
            P = np.stack([np.broadcast_to(x[:, None], Y.shape), Y, Z], -1)
            lap = np.exp(-((v - 0.52) / 0.045) ** 2)
            P[..., 1] += sg * out * (0.006 * (v < 0.52) - 0.004 * lap)[None] + 0.004 * nz(P, 0.4, 171)
            L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(half)))])
            uv = np.stack([np.broadcast_to(v[None] * 0.40 / 1.2 + 0.2 * sg, Y.shape), np.broadcast_to(L[:, None] / 2.4, Y.shape)], -1)
            H.sheet(P, uv, "Tar", (0, sg * out, 0), gone=np.clip((0.20 if out > 0 else 0.72) + 0.4 * nz(P, 0.7, 172) + 0.35 * sm(0.85, 1.0, v)[None], 0, 1), damp=np.clip(sm(0.06, -0.02, Z) * (1 if out > 0 else 0.5), 0, 1))
        L = np.stack([x, (half + 0.004) * sg, rail + 0.004], 1)      # the rail
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
        ring = np.array([(-0.032, -0.014), (-0.032, 0.012), (-0.027, 0.017), (0.027, 0.017), (0.032, 0.012), (0.032, -0.030), (-0.032, -0.030), (-0.032, -0.014)])
        P = L[:, None] + ring[None, :, :1] * np.array([0, 1.0, 0]) + ring[None, :, 1:] * np.array([0, 0, 1.0])
        T = lattice(*P.shape[:2])
        m = P.reshape(-1, 3)[T].mean(1)
        c = np.stack([m[:, 0], np.interp(m[:, 0], x, half) * sg, np.interp(m[:, 0], x, rail)], 1)
        per = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ring, axis=0).T))])
        H.add(P.reshape(-1, 3), T, np.stack(np.broadcast_arrays(per[None] / 1.2, s[:, None] / 2.4), -1), "Tar", (m - c) * [0, 1, 1], gone=np.clip(0.75 + 0.5 * nz(P, 0.4, 173), 0, 1), damp=0.1)
    for out in (-1, 1):                                              # the bottom, from below and from above
        v = np.linspace(-1, 1, 19)
        Y = (half[:, None] - 0.085 - (0.0 if out < 0 else 0.02)) * v[None]
        P = np.stack([np.broadcast_to(x[:, None], Y.shape), Y, np.broadcast_to(keel[:, None] + (0.0 if out < 0 else 0.030), Y.shape)], -1)
        P[..., 2] += 0.004 * nz(P, 0.3, 174) - 0.007 * np.exp(-((np.mod(P[..., 1] / 0.17 + 0.5, 1) - 0.5) / 0.05) ** 2) * out
        H.sheet(P, np.stack([P[..., 1] / 1.2, P[..., 0] / 2.4], -1), "Tar", (0, 0, out), gone=0.25 if out < 0 else np.clip(0.95 + 0.4 * nz(P, 0.5, 175), 0, 1), damp=1.0 if out < 0 else np.clip(0.45 + 0.6 * nz(P, 0.7, 176), 0, 1))
    for i, sg in enumerate((-1, 1)):                                 # its ends, three seats
        for out in (1, -1):
            board(H, (sg * (2.49 - 0.014 * (out < 0)), -0.42, 0.235), (sg * (2.49 - 0.014 * (out < 0)), 0.42, 0.235), (sg * out, 0, 0), 0.165, 0.028, 8300 + i * 2 + out, "Tar", back=False, bow=0.0)
    for i, (a, w) in enumerate(((-2.18, 0.42), (-0.55, 0.24), (1.95, 0.55))):
        n = 2 if w > 0.3 else 1
        for j in range(n):
            xx = a + (j - (n - 1) / 2) * w / n
            hw = float(np.interp(abs(xx) / 2.5, [0, 1], [0.60, 0.60])) - 0.13 * (abs(xx) / 2.5) ** 2.2 - 0.045
            board(H, (xx, -hw, 0.215), (xx, hw, 0.215), (0, 0, 1), w / n - 0.006, 0.026, 8310 + i * 3 + j, "Tar", gone=1.0, damp=0.15)
    for i, xx in enumerate((-1.35, 0.35, 1.2)):                      # ribs
        hw = 0.60 - 0.13 * (abs(xx) / 2.5) ** 2.2 - 0.11
        board(H, (xx, -hw, -0.030), (xx, hw, -0.030), (0, 0, 1), 0.045, 0.04, 8330 + i, "Tar", gone=0.9, damp=0.6)
        for sg in (-1, 1):
            board(H, (xx, sg * (hw + 0.005), -0.05), (xx, sg * (hw + 0.072), 0.255), (0, -sg, 0.2), 0.04, 0.03, 8340 + i * 2 + sg, "Tar", gone=0.9, damp=0.3)
    q = np.linspace(0, 1, 40)                                        # the pole lies in it, a rope at its nose
    tube(H, np.stack([-2.35 + 4.1 * q, -0.20 + 0.36 * q + 0.01 * np.sin(q * 5), 0.262 - 0.0 * q], 1), 0.019 - 0.003 * q, "Tar", 12, gone=1.0, damp=0.0)
    lathe(H, [(0.024, -0.05), (0.026, 0.0), (0.022, 0.05)], (-2.33, -0.198, 0.262), "Tin", 12, (1, 0.09, 0), gone=0.9, blue=0.4)
    t = np.linspace(0, TAU * 2.6, 110)
    tube(H, np.stack([1.45 + (0.17 - 0.012 * t / 3) * np.cos(t), 0.05 + (0.15 - 0.010 * t / 3) * np.sin(t), -0.045 + 0.006 * t / TAU + 0.004 * np.sin(5 * t)], 1), 0.0075, "Inner", 7, gone=1.0, blue=0.1, damp=0.2)
    return H


def line():
    """Two posts and a line between them; a few pegs. The mesh stands at (-6.5, -8.0, 0)."""
    H = Heap()
    for i, x in enumerate((-2.6, 2.6)):
        lean = 0.05 * (1 if i else -1)
        board(H, (x - lean, 0.0, GROUND - 0.45), (x + lean * 0.2, 0.01, 3.235), (0, -1, 0), 0.085, 0.080, 8400 + i, "Tar", step=0.06, gone=0.9, damp=lambda P: 0.8 * sm(1.75, 1.35, P[..., 2]))
        board(H, (x - 0.02, -0.30, 3.11), (x + 0.02, 0.30, 3.12), (0, 0, 1), 0.075, 0.045, 8410 + i, "Tar", gone=0.95)
        s = np.sign(x)
        tube(H, G.spline(np.array([(x + s * 0.03, 0.0, 3.08), (x + s * 0.45, 0.0, 2.35), (x + s * 0.95, 0.0, 1.28)]), 20), 0.004, "Tin", 6, gone=0.8, blue=0.3)
        lathe(H, [(0.0, -0.02), (0.012, -0.02), (0.010, 0.05), (0.0, 0.05)], (x + s * 0.95, 0.0, 1.30), "Tin", 8, gone=1.0, blue=0.4)
    x = np.linspace(-2.6, 2.6, 120)
    z = 3.137 - 0.040 * (1 - (x / 2.6) ** 2)
    tube(H, np.stack([x, 0 * x, z], 1), 0.0030, "Inner", 7, gone=1.0, blue=0.0, damp=0.1)
    tube(H, np.stack([x, 0 * x + 0.24, 3.150 - 0.055 * (1 - (x / 2.6) ** 2)], 1), 0.0030, "Inner", 7, gone=1.0, blue=0.0, damp=0.1)
    r = rng(4)
    for xx in (-2.05, -1.74, -1.68, 1.15, 1.21, 1.72):               # clothes pegs that stay out all winter
        zz = float(np.interp(xx, x, z))
        for sg in (-1, 1):
            board(H, (xx, sg * 0.0062, zz - 0.050), (xx + r.normal(0, 0.003), sg * 0.0042, zz + 0.026), (0, sg, 0), 0.0095, 0.0058, 8420 + int(xx * 100) + sg, "Tar", step=0.01, worn=0.12, gone=1.0, bow=0.0)
    return H


def sill():
    """The shelf for the jars, under the eaves beside the door. Origin in its middle, x along it."""
    H = Heap()
    board(H, (-1.15, 0.0, 0.0), (1.15, 0.0, 0.0), (0, 0, 1), 0.180, 0.036, 8500, "Tar", step=0.05, gone=1.0, damp=0.05, flat=True, pale=lambda P: np.clip(0.25 + 0.6 * nz(P, 0.2, 99), 0, 1))
    for x in (-0.95, 0.0, 0.95):
        board(H, (x, 0.090, -0.030), (x, -0.075, -0.030), (0, 0, -1), 0.036, 0.028, 8510 + int(x * 10), "Tar", gone=0.8)
        board(H, (x, 0.076, -0.20), (x, 0.076, -0.02), (0, -1, 0), 0.036, 0.026, 8520 + int(x * 10), "Tar", gone=0.7)
        a = np.array([(x, 0.070, -0.185), (x, 0.0, -0.110), (x, -0.062, -0.045)])
        board(H, a[0], a[2], (0, -1, -1), 0.034, 0.022, 8530 + int(x * 10), "Tar", gone=0.8)
    return H


def slate_post():
    """The post the slate hangs on; it looks along +x. A nail for the watch, a tin with chalk, a little roof of two boards."""
    H = Heap()
    board(H, (-0.072, 0.0, -0.45), (-0.066, 0.004, 1.60), (1, 0, 0), 0.092, 0.092, 8600, "Tar", step=0.05, gone=0.95, damp=lambda P: 0.9 * sm(0.42, 0.02, P[..., 2]))
    for i, sg in enumerate((-1, 1)):
        board(H, (-0.150, sg * 0.150, 1.585), (0.095, sg * 0.150, 1.585), (0, sg * 0.36, 1), 0.325, 0.018, 8610 + i, "Tar", step=0.05, gone=0.9)
    board(H, (-0.022, -0.21, 0.905), (-0.022, 0.21, 0.905), (1, 0, 0), 0.05, 0.02, 8620, "Tar", gone=0.95)                                  # the slate stands on this
    tube(H, np.array([(-0.03, -0.002, 0.793), (0.0, -0.002, 0.795), (0.012, -0.002, 0.799), (0.014, -0.002, 0.807)]), 0.0021, "Tin", 6, gone=0.9, blue=0.3)
    lathe(H, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.052), (0.0318, 0.054), (0.0300, 0.055), (0.0285, 0.052), (0.0285, 0.004), (0.0, 0.004)], (0.006, 0.115, 0.930), "Tin", 26, gone=0.5, blue=0.3)
    for a, b in ((0.004, 0.110), (0.010, 0.122), (-0.002, 0.120)):
        tube(H, np.array([(a, b, 0.934), (a + 0.012, b + 0.010, 0.996)]), 0.0048, "Chalk", 8, gone=0.0, damp=0.0, blue=0.0)
    return H


def jar_label():
    """A jam label, 55 x 45, bent round the jar; it looks along +x and its middle stands 5 mm before the glass. Its UVs are the label itself, 0 to 1 (upwards here, downwards in Unreal): M_Cabin33_Label draws the print and the number."""
    H = Heap()
    a, z = np.meshgrid(np.linspace(-1, 1, 19) * 0.0275 / 0.0377, np.linspace(-0.0225, 0.0225, 7), indexing="ij")
    r = 0.0377 + 0.0010 * sm(0.80, 1.0, np.abs(a) / (0.0275 / 0.0377)) * (z > 0)                       # a corner has come loose
    P = np.stack([r * np.cos(a) - 0.043, -r * np.sin(a), z], -1)      # whoever reads it has -y on the right
    for sg in (1, -1):
        H.sheet(P if sg > 0 else P - np.stack([np.cos(a), -np.sin(a), 0 * a], -1) * 0.0002, np.stack([(a / (0.0275 / 0.0377) + 1) / 2, 0.5 + z / 0.045], -1), "Label", (sg, 0, 0), gone=0.0, damp=0.0, blue=0.0, smooth=80.0)
    return H


def sign():
    """The mark of a survey station, burnt into the door's casing with a poker: a triangle of 4 cm with a dot in it. It looks along +x and lies on wood that begins 2 mm behind its origin."""
    H = Heap()
    c = np.array([(0.0, 0.0225), (0.0205, -0.0125), (-0.0200, -0.0130)])
    for i in range(3):
        a, b = c[i], c[(i + 1) % 3]
        t = np.linspace(-0.07, 1.05, 26)
        m = a + (b - a) * t[:, None]
        n = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
        w = 0.0021 * (0.8 + 0.5 * np.sin(np.clip(t, 0, 1) * PI)) + 0.0006 * nz(np.stack([m[:, 0] * 9, m[:, 1] * 9, 0 * t + i], 1), 0.05, 201 + i)
        P = np.stack([np.stack([np.full(26, -0.0019 + 0.0005 * (abs(q) < 0.5)), m[:, 0] + n[0] * w * q, m[:, 1] + n[1] * w * q], 1) for q in (-1, -0.45, 0.45, 1)], 1)
        H.sheet(P, P[..., 1:] / 1.2, "Inner", (1, 0, 0), gone=1.0, blue=1.0, damp=0.0)
    lathe(H, [(0.0030, 0.0), (0.0026, 0.0005), (0.0, 0.0006)], (-0.0019, 0.0004, -0.0008), "Inner", 14, (1, 0, 0), gone=1.0, blue=1.0, damp=0.0)
    return H


HOMES = {"Door": HINGE, "Punt": (0.0, 0.0, 0.0)}
ALL = {"Cabin": (cabin, walk_cabin), "Door": (door, lambda: [block_at(0.01, 0.89, -0.025, 0.027, 0.01, 1.99)]), "Channel": (channel, walk_channel), "Wall": (headwall, walk_wall), "Jetty": (jetty, walk_jetty), "Punt": (punt, lambda: [block_at(-2.5, 2.5, -0.58, 0.58, -0.08, 0.28)]),
       "Line": (line, None), "Sill": (sill, None), "JarLabel": (jar_label, None), "Sign": (sign, None), "SlatePost": (slate_post, lambda: [block_at(-0.12, -0.02, -0.05, 0.05, -0.3, 1.6)])}

WALKS = {"Woodpile": lambda: [block_at(-2.72, -0.68, -7.52, -7.16, 1.25, 1.96)], "ChoppingBlock": lambda: [solid(B.eight(3.35, -8.65, 0.20), 1.25, 1.73)]}      # what td_cabin33_logs.py makes

if __name__ == "__main__":
    import time
    for n in sys.argv[1:] or [*ALL, *WALKS]:
        if n in WALKS:
            walk(n, WALKS[n]())
            continue
        t0 = time.time()
        make, body = ALL[n]
        parts = finish(make(), HOMES.get(n, (0.0, 0.0, 0.0)))
        if n == "Cabin":                                             # panes are a mesh of their own: what one looks through cannot be Nanite
            B.write("SM_Cabin33_Panes", [p for p in parts if p["mat"] == "Glass"])
            B.write("SM_Cabin33_Room", [p for p in parts if p["to"] == "Room"])
            B.write("SM_Cabin33_Inside", [p for p in parts if p["to"] == "Inside"] + furniture())
            parts = [p for p in parts if p["mat"] != "Glass" and not p["to"]]
        B.write("SM_Cabin33_" + n, parts)
        if body:
            walk(n, body())
        print("%.0f s" % (time.time() - t0), flush=True)
