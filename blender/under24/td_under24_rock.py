"""THE DROP - rock and passages of mission 2.4 "Old Low Bank": the ginnel and its 24 steps, the pit yard, the chapel in the rock, the boarded pit top, the tub, the stopping and its door.

  python3 blender/under24/td_under24_rock.py Walk Tiles Front Kit Chapel Ginnel Yard PitTop Tub AirDoor Stopping        any of them, in this order; writes export/under24,
                                                                                                 unreal/Python/td_ue_under24_rock.py brings it into the engine. Tiles needs 5 GB of memory

Linux side: python3 with bpy, numpy, OpenCV, scikit-image. The workbench is blender/garage/td_garage_lib.py. Sizes, pivots and openings: unreal/Setup/SPEC_M24_OldLowBank.md.
Everything here is written in metres in Unreal's own directions (x along the street, the passage goes to -y, z up); mirrored() turns it into Blender's. What one walks on and bumps into is
Walk: plain shapes with the steps as a ramp. The seen pieces keep within a few centimetres of them.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_UNDER24_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under24")))
os.environ["TD_UNDER23_OUT"] = os.environ["TD_BELOW22_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "under23"), os.path.join(HERE, "..", "below22")]

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

import td_under23_hole as H  # noqa: E402
from td_below22_kit import F, G, V3, fbm, rot, sm, unit  # noqa: E402

rng = np.random.default_rng
TAU = 2 * math.pi
RISE, RUN, STEPS = 4.6 / 24, 0.29, 24                                # the steps begin at y = -7 and end at the yard's floor
PIT = (-2.95, -11.40, 1.45)                                          # the pit in the yard's frame: its middle, half the opening in the floor
FRONT = (2.35, -3.20, -10.00, 3.45)                                  # the pit office in the yard's frame: its face, from y to y, how high it stands free
LINE = [(0.8, 0.0), (1.7, -0.15), (2.30, -1.1), (2.35, -3.2), (2.35, -10.0), (3.2, -10.9), (5.6, -11.4), (8.7, -11.9), (9.25, -13.2), (9.1, -16.7), (8.2, -17.45), (1.9, -17.6),
        (-1.9, -17.6), (-8.3, -17.5), (-9.2, -16.6), (-9.25, -12.45), (-9.25, -10.55), (-9.25, -9.0), (-9.25, -3.4), (-9.1, -0.9), (-8.2, -0.1), (-0.8, 0.0)]      # the foot of the yard's walls


DRIFT = (-9.25, -11.50, 0.95, 2.15)                                  # the way into the drift of mission 2.5, where the rails leave the yard: the wall, the middle, half its width, its height


def mirrored(V, T):
    """Unreal's metres as Blender's millimetres; the triangles keep looking to where they looked."""
    return np.asarray(V, float) * [1000.0, -1000.0, 1000.0], np.asarray(T)[:, ::-1]


# ------------------------------------------------------------------ plain shapes
class Plain:
    """Flat pieces, each turned towards a place it is seen from."""
    def __init__(self):
        self.P, self.mat = [], []

    def flat(self, pts, look, mat="Ground"):
        P = np.asarray(pts, float)
        n = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))
        if n @ (np.asarray(look, float) - P.mean(0)) > 0:             # Unreal's frame is left handed: counted the other way round it looks at you
            P = P[::-1]
        for i in range(1, len(P) - 1):
            self.P.append((P[0], P[i], P[i + 1]))
            self.mat.append(mat)

    def strip(self, A, B, look, mat="Ground"):
        for i in range(len(A) - 1):
            k = look(0.5 * (np.asarray(A[i]) + np.asarray(A[i + 1]))) if callable(look) else look
            self.flat([A[i], A[i + 1], B[i + 1], B[i]], k, mat)

    def box(self, c, half, R=np.eye(3), mat="Ground"):
        c, R = np.asarray(c, float), np.asarray(R, float)
        for a in range(3):
            for s in (-1, 1):
                e = [np.zeros(3) for _ in range(3)]
                for k in range(3):
                    e[k][k] = half[k]
                u, v = e[(a + 1) % 3], e[(a + 2) % 3]
                q = [s * e[a] + i * u + j * v for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                self.flat([c + R @ p for p in q], c + R @ (e[a] * s * 9), mat)

    def write(self, name):
        P = np.array(self.P)
        V, T = P.reshape(-1, 3), np.arange(3 * len(P)).reshape(-1, 3)
        # counted in Unreal's left handed frame already: only the places are mirrored, which turns the triangles round by itself
        V = V * [1000.0, -1000.0, 1000.0]
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        N = np.repeat(unit(n)[:, None], 3, 1)
        k = np.abs(n).argmax(1)[:, None]
        W = P.copy()
        uv = np.where((k == 2)[..., None], W[..., :2], np.where((k == 0)[..., None], np.stack([W[..., 1], -W[..., 2]], -1), np.stack([W[..., 0], -W[..., 2]], -1)))
        col = np.tile([0.8, 0.3, 0.0, 0.0], (len(V), 1))
        H.write(name, [dict(V=V, T=T, N=N, uv=[uv, np.full_like(uv, 1.0) * [1.0, 0.37], np.zeros_like(uv) + [0, 1.0]], col=col, mat="Ground")])


def tread(y):
    """The floor of the ginnel as one walks on it: flat, then over the edges of the steps."""
    return -np.clip(-7.0 - np.asarray(y, float), 0, RUN * STEPS) * RISE / RUN


def bore(y):
    """The ginnel's section at y: half its width, where the vault or roof begins, its crown."""
    y = np.asarray(y, float)
    k = sm(-7.0, -7.7, y)
    return 0.65 + 0.15 * k, tread(y) + 1.70 + 0.35 * k + 0.12 * sm(-12.9, -13.9, y), tread(y) + 2.35 - 0.02 * k + 0.17 * sm(-12.9, -13.9, y)


def arch(y, n=12):
    """That section as a line, from its left foot over the crown to its right one."""
    w, s, c = (float(v) for v in bore(y))
    z = float(tread(y))
    t = np.linspace(math.pi, 0, n + 1)
    return np.array([(-w, y, z)] + [(w * math.cos(a), y, s + (c - s) * math.sin(a)) for a in t] + [(w, y, z)])


def pointed(w, top, n=8):
    """A pointed doorway round x = 0, from its left foot to its right one: (x, z)."""
    spring = top - w * math.sqrt(3) / 2
    t = np.linspace(0, math.pi / 3, n + 1)
    right = np.stack([-w / 2 + w * np.cos(t), spring + w * np.sin(t)], 1)
    return np.concatenate([[(-w / 2, 0.0)], right[::1] * [-1, 1], right[-2::-1], [(w / 2, 0.0)]])


def room(n=16):
    """The chapel's section: (x, z)."""
    t = np.linspace(math.pi, 0, n + 1)
    return np.concatenate([[(-3.25, 0.0)], np.stack([3.25 * np.cos(t), 3.0 + 2.5 * np.sin(t)], 1), [(3.25, 0.0)]])


def spread(line, n):
    """The same line in n even steps, its corners kept as near as may be."""
    line = np.asarray(line, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n + 1)
    for v in s[1:-1]:
        q[1 + np.abs(q[1:-1] - v).argmin()] = v
    q.sort()
    return np.stack([np.interp(q, s, line[:, k]) for k in range(line.shape[1])], 1)


def ring(inner, outer, at, look, m):
    """A wall with an opening: from the opening's line to its outer line, both running from the left foot to the right one."""
    n = 40
    A, B = spread(inner, n), spread(outer, n)
    m.strip([at(*p) for p in A], [at(*p) for p in B], look)


FALLEN = (-10.90, 0.11)                                              # where the set has come down, and half its thickness


def fallen():
    """The beam that lies across the steps: its middle, its half sizes, how it is turned. 1.25 m are free under its lower end, 1.50 m under the other."""
    y = FALLEN[0]
    z = float(tread(y + FALLEN[1]))                                   # over the higher step
    a = math.atan2(0.25, 1.6)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])                  # its right end lies lower
    return np.array([0.0, y, z + 1.375 + FALLEN[1] / c]), (0.86, FALLEN[1], FALLEN[1]), R


def walk():
    m = Plain()                                                       # the ginnel
    ys = [0.0, -7.0, -7.35, -7.7, -12.9, -13.4, -14.0]
    A = [arch(y) for y in ys]
    for a, b in zip(A[:-1], A[1:]):
        mid = np.array([0.0, 0.5 * (a[0][1] + b[0][1]), 0.5 * (a[0][2] + b[0][2]) + 1.2])
        m.strip(a, b, mid)
        m.flat([a[0], a[-1], b[-1], b[0]], mid)
    gable = [(-1.6, 0.0), (-1.6, 6.6), (1.6, 6.6), (1.6, 0.0)]
    ring(A[0][:, [0, 2]], gable, lambda x, z: (x, 0.0, z), (0, 9.0, 2.0), m)
    for s in (-1, 1):
        m.flat([(1.6 * s, 0, -0.5), (1.6 * s, 0, 6.6), (1.6 * s, -3.2, 6.6), (1.6 * s, -3.2, -0.5)], (9 * s, -1.5, 3))
        m.flat([(0.65 * s, 0, 0), (1.6 * s, 0, 0), (1.6 * s, 0, -0.5), (0.65 * s, 0, -0.5)], (0, 9, 0))
    m.flat([(-0.65, 0, 0), (0.65, 0, 0), (0.65, 0, -0.5), (-0.65, 0, -0.5)], (0, 9, 0))
    foot = A[-1][:, [0, 2]]
    ring(foot, [(-0.95, foot[0][1]), (-0.95, -1.9), (0.95, -1.9), (0.95, foot[0][1])], lambda x, z: (x, -14.0, z), (0, -99, 0), m)
    c, h, R = fallen()
    m.box(c, h, R)
    m.write("SM_Under24_Ginnel_Walk")
    m = Plain()                                                       # the yard
    top = 7.2
    P = [np.array(p) for p in LINE]
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        lo = {3: FRONT[3], 11: 4.2, 15: DRIFT[3], len(P) - 1: 2.5}.get(i, 0.0)      # over the office, over the chapel's front, over the drift, over the steps
        e = b - a
        m.flat([(*a, lo), (*b, lo), (*b, top), (*a, top)], (*(0.5 * (a + b) + [e[1], -e[0]]), 0.5 * (lo + top)))      # the line runs so that the yard lies on this side of it
    x0, y0, y1, h = FRONT                                              # a pocket behind the office's front, for its room
    back, mid = x0 + 5.3, (x0 + 2.5, 0.5 * (y0 + y1), 1.5)
    for q in ([(x0, y0, -0.06), (back, y0, -0.06), (back, y1, -0.06), (x0, y1, -0.06)], [(x0, y0, h), (back, y0, h), (back, y1, h), (x0, y1, h)], [(x0, y0, -0.06), (back, y0, -0.06), (back, y0, h), (x0, y0, h)],
              [(x0, y1, -0.06), (back, y1, -0.06), (back, y1, h), (x0, y1, h)], [(back, y0, -0.06), (back, y1, -0.06), (back, y1, h), (back, y0, h)]):
        m.flat(q, mid)
    x, y, w, h = DRIFT                                                 # the drift's first metre, open at its far end
    a = [(x, y - w, 0.0), (x, y - w, h), (x, y + w, h), (x, y + w, 0.0)]
    b = [(x - 1.0, v, u) for _, v, u in a]
    m.strip(a, b, (x - 0.5, y, 1.0))
    m.flat([a[0], a[-1], b[-1], b[0]], (0, 0, 99))
    px, py, ph = PIT                                                   # the floor round the pit, and round the office's pocket
    for ax, ay, bx, by in ((-9.6, 0.3, px - ph, -17.9), (px - ph, 0.3, px + ph, py + ph), (px - ph, py - ph, px + ph, -17.9), (px + ph, 0.3, x0, -17.9), (x0, 0.3, 9.6, y0), (x0, y1, 9.6, -17.9)):
        m.flat([(ax, ay, 0), (bx, ay, 0), (bx, by, 0), (ax, by, 0)], (0, 0, 99))
    for ax, ay, bx, by in ((-9.6, 0.3, x0, -17.9), (x0, 0.3, 9.6, y0), (x0, y1, 9.6, -17.9)):
        m.flat([(ax, ay, top), (bx, ay, top), (bx, by, top), (ax, by, top)], (0, 0, -99))
    m.write("SM_Under24_Yard_Walk")
    m = Plain()                                                       # the chapel
    door = pointed(1.35, 2.55)
    ring(door, [(-2.0, 0.0), (-2.0, 4.4), (2.0, 4.4), (2.0, 0.0)], lambda x, z: (x, 0.0, z), (0, 9, 2), m)
    m.strip([(x, 0.0, z) for x, z in door], [(x, -0.6, z) for x, z in door], (0, -0.3, 1.2))
    S = room()
    ring(door, S, lambda x, z: (x, -0.6, z), (0, -9, 2), m)
    m.strip([(x, -0.6, z) for x, z in S], [(x, -10.6, z) for x, z in S], (0, -5.6, 2.4))
    for a, b in zip(S[1:-2], S[2:-1]):
        m.flat([(0, -10.6, 2.0), (a[0], -10.6, a[1]), (b[0], -10.6, b[1])], (0, 0, 2))
    m.flat([(0, -10.6, 2.0), (-3.25, -10.6, 3.0), (-3.25, -10.6, 0.0)], (0, 0, 2))
    m.flat([(0, -10.6, 2.0), (3.25, -10.6, 3.0), (3.25, -10.6, 0.0)], (0, 0, 2))
    m.flat([(0, -10.6, 2.0), (3.25, -10.6, 0.0), (-3.25, -10.6, 0.0)], (0, 0, 2))
    m.flat([(-0.675, 0.0, 0), (0.675, 0.0, 0), (0.675, -0.6, 0), (-0.675, -0.6, 0)], (0, 0, 9))
    m.flat([(-3.25, -0.6, 0), (3.25, -0.6, 0), (3.25, -8.2, 0), (-3.25, -8.2, 0)], (0, 0, 9))
    m.flat([(-3.25, -8.2, 0.18), (3.25, -8.2, 0.18), (3.25, -10.6, 0.18), (-3.25, -10.6, 0.18)], (0, 0, 9))
    m.flat([(-3.25, -8.2, 0), (3.25, -8.2, 0), (3.25, -8.2, 0.18), (-3.25, -8.2, 0.18)], (0, 9, 0))
    m.write("SM_Under24_Chapel_Walk")


# ------------------------------------------------------------------ the tiles: 4 x 4 m each, laid from the sides and from above by M_Under24_Rock
SIDE, N_ = 4000.0, 4096
MUD, DRY = (0.060, 0.047, 0.033), (0.122, 0.101, 0.074)              # the mud of Low Bank Row (td_ue_under23_street.py)
# the beds from the top of the tile down: how thick, what it is (m mudstone, i ironstone, s soft shale), how far it stands out in the wall (metres). One tile is 4 m, and the walls of the
# yard are built of the same beds, so that a ledge is where the picture has one
BEDS = [(0.46, "m", 0.03), (0.09, "i", 0.11), (0.34, "m", 0.00), (0.13, "s", -0.09), (0.52, "m", 0.05), (0.11, "i", 0.13), (0.27, "m", 0.02), (0.58, "m", -0.03), (0.08, "i", 0.08), (0.16, "s", -0.10),
        (0.41, "m", 0.04), (0.12, "i", 0.12), (0.30, "m", -0.02), (0.43, "m", 0.06)]


class Tile:
    """Fields over one tile that come round again on all four sides. x runs to the right, y down; heights in millimetres."""
    def __init__(self, rows=None):
        self.y = np.arange(N_) if rows is None else rows
        a = (np.arange(N_) + 0.5) / N_ * TAU
        self.c, self.s = np.cos(a).astype(F) * SIDE / TAU, np.sin(a).astype(F) * SIDE / TAU
        self.mm = SIDE / N_

    def at(self, y, sx, sy, off):
        """Places in space for the noise: the tile's width goes once round a cylinder."""
        P = np.empty((len(y), N_, 3), F)
        P[..., 0], P[..., 1] = self.c * sx + off, self.s * sx
        P[..., 2] = ((y + 0.5) * self.mm * sy)[:, None]
        return P.reshape(-1, 3)

    def noise(self, cell, seed, oct=4, gain=0.5, sx=1.0, sy=1.0):
        out = np.empty((N_, N_), F)
        for k in range(0, N_, 512):
            y = np.arange(k, k + 512)
            out[k:k + 512] = fbm(self.at(y, sx, sy, 0.0), cell, seed, oct, gain).reshape(512, N_)
        M = 640
        y = np.arange(M)
        w = sm(0, 1, (y + 0.5) / M)[:, None].astype(F)
        b = fbm(self.at(y + N_, sx, sy, 0.0), cell, seed, oct, gain).reshape(M, N_)
        out[:M] = (out[:M] * w + b * (1 - w)) / np.sqrt(w * w + (1 - w) ** 2)
        return out

    def plates(self, bed, cell, seed, sx, sy, jitter=1.0):
        """Broken plates: a number for each and how near its edge is, new ones in every bed."""
        f1, f2, i = (np.empty((N_, N_), F) for _ in range(3))
        for k in range(0, N_, 512):
            y = np.arange(k, k + 512)
            P = self.at(y, sx, sy, 0.0)
            P[:, 1] += bed[y].ravel() * 977.0
            a, b, c = G.cells(P, cell, seed, jitter)
            f1[y], f2[y], i[y] = a.reshape(512, N_), b.reshape(512, N_), c.reshape(512, N_)
        return f2 - f1, i % 1.0

    def save(self, name, col, h, rough, ao=None, lo=None, hi=None):
        g = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)), -(np.roll(h, -1, 0) - np.roll(h, 1, 0))], -1) / (2 * self.mm)
        n = g / np.sqrt(1 + (g ** 2).sum(-1, keepdims=True))
        if ao is None:
            ao = np.ones_like(h)
            for r, k, d in ((5, 0.45, 3.5), (22, 0.45, 12.0)):
                b = cv2.GaussianBlur(np.tile(h, (1, 1)), (0, 0), r, borderType=cv2.BORDER_WRAP if hasattr(cv2, "BORDER_WRAP_") else cv2.BORDER_REFLECT)
                ao *= 1 - k * sm(0.0, 1.0, (b - h) / d)
        if name in ("Rock", "Pick"):                                 # a lamp beside the eye throws no shadow that one could see: what is hollow has to be dark in the picture
            col = col * (0.22 + 0.78 * np.clip(ao, 0, 1) ** 1.3)[..., None]
        lo, hi = np.percentile(h, 0.5) if lo is None else lo, np.percentile(h, 99.5) if hi is None else hi
        im = np.concatenate([G.to_srgb(np.clip(col, 0.002, 1)), np.clip((h - lo) / (hi - lo), 0, 1)[..., None]], -1)
        cv2.imwrite(os.path.join(OUT, "T_Under24_%s_BCH.png" % name), (im[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))
        im = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, np.clip(rough, 0.04, 1), np.clip(ao, 0, 1)], -1)
        cv2.imwrite(os.path.join(OUT, "T_Under24_%s_NRA.png" % name), (im[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))
        if name in ("Sett", "Muck"):                                 # a floor is never nearer than the eyes are high
            for k in ("BCH", "NRA"):
                p = os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k))
                cv2.imwrite(p, cv2.resize(cv2.imread(p, -1), (N_ // 2, N_ // 2), interpolation=cv2.INTER_AREA))
        print("   tile %s: colour %s, heights %.0f to %.0f mm" % (name, col.reshape(-1, 3).mean(0).round(3), lo, hi), flush=True)


def lay(col, rough, m, c, r=None):
    m = np.clip(m, 0, 1).astype(F)
    col += (np.asarray(c, F) - col) * m[..., None]
    if r is not None:
        rough += (np.asarray(r, F) - rough) * m


def rock_tile():
    """Mudstone in thin broken plates, bands of ironstone that swell and pinch, rust under them, soft shale between."""
    t = Tile()
    edge = np.cumsum([0] + [b[0] for b in BEDS]) * 1000.0
    assert abs(edge[-1] - SIDE) < 1, edge
    n0, n1, n2, n3 = t.noise(800, 1, 3), t.noise(230, 2, 4), t.noise(45, 3, 4), t.noise(8, 4, 3)
    line = lambda k, cell, o=3: fbm(t.at(np.array([k * 700.0 / t.mm]), 1.0, 1.0, 0.0), cell, 5, o)      # noqa: E731      an edge's own wavering
    wav = 15 * line(0.3, 700) + 9 * line(0.6, 120) + 3.5 * line(0.9, 22, 4)      # what all the edges share: the beds lie on each other
    E = np.stack([edge[k] + wav + 0 * wav for k in range(len(edge))])
    for k, b_ in enumerate(BEDS):
        if b_[1] == "i":                                             # nodules in a row more than a band: here thick, there nearly gone
            mid, half = 0.5 * (edge[k] + edge[k + 1]), 0.5 * (edge[k + 1] - edge[k])
            half = half * np.clip(0.80 + 1.1 * line(2 + k, 420, 3) + 0.5 * line(30 + k, 130, 3), 0.10, 1.55)
            E[k], E[k + 1] = mid + wav - half + 6 * line(60 + k, 60, 4), mid + wav + half + 6 * line(90 + k, 60, 4)
    E = E.astype(F)
    y = ((np.arange(N_) + 0.5) * t.mm)[:, None].astype(F)
    y = y + 3.0 * n2 + 1.2 * n3
    y = np.where(y < E[0], y + SIDE, np.where(y >= E[-1], y - SIDE, y))
    bed = np.zeros((N_, N_), np.int32)
    for k in range(1, len(BEDS)):
        bed += y >= E[k][None]
    cols = np.arange(N_)[None]
    d, d2 = (y - E[bed, cols]).astype(F), (E[bed + 1, cols] - y).astype(F)      # millimetres under the bed's upper edge and over its lower one
    del y
    kind = np.array(["mis".index(b_[1]) for b_ in BEDS], np.int8)[bed]
    M, I, S = (kind == 0), (kind == 1), (kind == 2)
    del kind

    def plates(cell, seed, sx, sy, warp):
        """Like Tile.plates, but the edges are jagged: the places are shaken before they are asked for."""
        e, i = np.empty((N_, N_), F), np.empty((N_, N_), F)
        for k in range(0, N_, 512):
            r_ = np.arange(k, k + 512)
            P = t.at(r_, sx, sy, 0.0)
            P[:, 1] += bed[r_].ravel() * 977.0
            P[:, 2] += warp * (1.2 * n2[r_] + 0.22 * n3[r_] + 1.2 * n1[r_]).ravel()
            P[:, 0] += warp * (1.6 * np.roll(n2, 900, 1)[r_] + 0.30 * np.roll(n3, 500, 1)[r_]).ravel()
            a_, b_, c_ = G.cells(P, cell, seed, 1.0)
            e[r_], i[r_] = (b_ - a_).reshape(512, N_), (c_ % 1.0).reshape(512, N_)
        return e, i
    e1, i1 = plates(150.0, 11, 0.40, 1.7, 34.0)                      # plates about 35 x 9 cm
    e2, i2 = plates(46.0, 12, 0.34, 2.0, 15.0)                       # 13 x 2.3 cm
    e3, i3 = plates(15.0, 13, 0.5, 1.8, 6.0)
    b1, bi = plates(210.0, 15, 1.0, 0.35, 16.0)                      # the ironstone is cracked across into blocks
    j1, _ = plates(900.0, 14, 1.0, 0.40, 60.0)
    h = 10.0 * n1 + 2.2 * n2 + 0.6 * n3
    h += M * (30.0 * (i1 - 0.5) + 10.0 * (i2 - 0.5) + 3.0 * (i3 - 0.5))
    h += S * (-26.0 + 9.0 * (i2 - 0.5) + 6.0 * (i3 - 0.5) + 3 * n2)
    near = np.minimum(d, d2)
    h += I * (17.0 + 15.0 * (bi - 0.5) + 6.0 * n2 + 1.8 * n3 - 9.0 * sm(14, 0, near))
    some = sm(-0.05, 0.35, t.noise(300, 8, 3))                       # cracks stand open in places only
    cr = I * sm(0.045, 0.010, b1) * (0.4 + 0.6 * some) + M * sm(0.030, 0.006, e1) * some * 0.7
    jo = sm(0.012, 0.003, j1) * sm(0.05, 0.30, t.noise(520, 9, 3)) * ~S
    h -= 7.0 * np.clip(cr, 0, 1) + 10.0 * jo
    h -= 8.0 * sm(10, 1, d) * M                                      # a bed is broken back a little under the one above
    h = cv2.GaussianBlur(h, (0, 0), 0.8)
    cr = np.clip(cr + 0.8 * jo + 0.55 * M * sm(0.075, 0.015, e2) * sm(-0.2, 0.3, n1 + n2), 0, 1).astype(F)
    del near, some, d, d2, e1, e2, e3, b1, j1, jo                     # each of them is 67 MB
    col = np.empty((N_, N_, 3), F)
    tone = np.array([0.80, 1.0, 0.9, 0.78, 1.10, 1.0, 0.86, 0.95, 1.0, 0.72, 1.05, 1.0, 0.84, 0.98], F)[bed] * (1 + 0.42 * n0 + 0.30 * n1 + 0.18 * n2 + 0.12 * n3 + 0.70 * (i1 - 0.5) + 0.55 * (i2 - 0.5) + 0.25 * (i3 - 0.5))
    col[:] = np.array([0.074, 0.069, 0.061], F) * np.clip(tone, 0.3, 2)[..., None]
    del tone, i3
    rough = 0.70 + 0.10 * n2 + 0.05 * n3 + 0.12 * (i2 - 0.5)
    lay(col, rough, sm(0.0, 0.5, np.roll(n0, 1500, 1) + 0.4 * n2) * 0.45, np.array([0.066, 0.055, 0.041], F) * (1 + 0.25 * n2)[..., None], 0.78)      # browner where the water comes through
    lay(col, rough, S * 0.8, np.array([0.034, 0.032, 0.031], F) * (1 + 0.3 * n2 + 0.3 * (i2 - 0.5))[..., None], 0.60)
    fresh = I * sm(0.80, 0.86, bi)                                   # a block that broke lately shows its blue grey inside
    rust = np.array([0.142, 0.047, 0.016], F) * np.clip(1 + 0.55 * n2 + 0.35 * n1 + 0.7 * (bi - 0.5) + 0.2 * n3, 0.25, 2)[..., None]
    lay(col, rough, I * 0.92, rust, 0.80)
    lay(col, rough, I * sm(0.2, 0.7, n1 + 0.6 * n2) * 0.45, np.array([0.062, 0.036, 0.022], F), 0.74)
    lay(col, rough, fresh * 0.75, np.array([0.060, 0.061, 0.060], F) * (1 + 0.2 * n2)[..., None], 0.62)
    under = np.zeros((N_, N_), F)                                    # what ran out of the bands: rust on the beds below, in patches, not in lines
    y0 = ((np.arange(N_) + 0.5) * t.mm)[:, None].astype(F)
    for k, b_ in enumerate(BEDS):
        if b_[1] == "i":
            z = (y0 - E[k + 1][None]) % SIDE
            under = np.maximum(under, np.exp(-z / 170.0) * (z < 900))
    lay(col, rough, ~I * under * sm(-0.10, 0.60, n1 + 0.8 * n2 + 0.5 * (i1 - 0.5)) * 0.85, np.array([0.118, 0.046, 0.017], F) * (1 + 0.3 * n2)[..., None], 0.82)
    lay(col, rough, cr * 0.82, (0.012, 0.011, 0.010), 0.9)
    lay(col, rough, sm(0.30, 0.75, t.noise(320, 7, 4, 0.6)) * 0.5, np.array(DRY, F) * 0.72 * (1 + 0.2 * n2)[..., None], 0.92)      # dust and dried slurry
    t.save("Rock", col, h, rough)


def pick_tile():
    """Mudstone that men have cut back with picks: short grooves side by side, in swathes, over a flat face with the beds showing faintly."""
    t = Tile()
    r = rng(7)
    n1, n2, n3 = t.noise(260, 21, 4), t.noise(50, 22, 4), t.noise(8, 23, 3)
    way = t.noise(620, 24, 2)                                        # which way they stood
    h = 7.0 * n1 + 2.2 * n2 + 0.5 * n3
    cut = np.zeros((N_, N_), F)
    px = 1 / t.mm
    for _ in range(5600):
            x, y = r.uniform(0, SIDE), r.uniform(0, SIDE)
            w_ = float(way[int(y * px) % N_, int(x * px) % N_])
            a = math.radians((52 if w_ > 0.10 else 128 if w_ < -0.10 else 84) + 30 * w_ + r.normal(0, 5))
            L, W, D = float(np.exp(r.normal(4.90, 0.35)).clip(55, 270)), r.uniform(5.0, 10.5), r.uniform(2.5, 8.0)
            R = int(L * px) + 14
            cx, cy = int(x * px), int(y * px)
            v, u = np.mgrid[-R:R + 1, -R:R + 1].astype(F) * t.mm
            p = u * math.cos(a) + v * math.sin(a)                    # along the stroke, downwards
            c = -u * math.sin(a) + v * math.cos(a) + r.normal(0, 0.0006) * p * p + 1.2 * np.sin(p / r.uniform(9, 20))
            k = np.clip((p + 0.42 * L) / L, 0, 1)
            wide = W * (0.55 + 0.55 * k)
            g = D * np.clip(1 - np.abs(c) / wide, 0, 1) * sm(0, 0.16, k) * sm(1.0, 0.90, k) * (0.45 + 0.7 * k)      # it goes in deeper and ends where the stone burst off
            g[(p < -0.42 * L) | (p > 0.58 * L)] = 0
            yy, xx = np.arange(cy - R, cy + R + 1) % N_, np.arange(cx - R, cx + R + 1) % N_
            q = np.ix_(yy, xx)
            cut[q] = np.maximum(cut[q], g)
    z = t.noise(16, 25, 3, 0.5, 0.10, 1.0)                           # the beds, only a hint
    h += -1.35 * cut + 0.6 * z * (cut < 1)
    chip = sm(0.45, 0.7, t.noise(95, 26, 4, 0.55))                   # where a flake came off and took the marks with it
    h -= 5.0 * chip * (1 + 0.3 * n2)
    h = cv2.GaussianBlur(h, (0, 0), 0.9)
    col = np.empty((N_, N_, 3), F)
    col[:] = np.array([0.074, 0.070, 0.065], F) * np.clip(1 + 0.42 * n1 + 0.34 * n2 + 0.20 * n3 + 0.06 * z, 0.3, 2)[..., None]
    rough = 0.72 + 0.09 * n2 + 0.05 * n3
    lay(col, rough, sm(0.5, 3.0, cut) * sm(-0.35, 0.25, n1) * 0.85, np.array([0.150, 0.141, 0.125], F) * (1 + 0.15 * n2)[..., None], 0.80)      # the bruise a pick leaves is paler
    lay(col, rough, sm(0.16, 0.60, n1 + 0.5 * n2) * 0.60, np.array([0.108, 0.048, 0.020], F) * (1 + 0.3 * n2)[..., None], 0.82)
    lay(col, rough, chip * 0.5, np.array([0.050, 0.048, 0.046], F), 0.62)
    lay(col, rough, sm(0.30, 0.75, t.noise(300, 27, 4, 0.6)) * 0.5, np.array(DRY, F) * 0.75 * (1 + 0.2 * n2)[..., None], 0.93)
    t.save("Pick", col, h, rough)


def sett_tile():
    """Gritstone setts in courses, worn round, mud in the joints and over the low ones."""
    t = Tile()
    r = rng(31)
    n1, n2, n3 = t.noise(330, 41, 4), t.noise(36, 42, 4), t.noise(7, 43, 3)
    rows = 32
    ch = SIDE / rows
    x = ((np.arange(N_) + 0.5) * t.mm)[None] + 3.0 * n2
    y = ((np.arange(N_) + 0.5) * t.mm)[:, None] + 3.0 * np.roll(n2, 700, 1)
    row = np.floor(y / ch).astype(int) % rows
    u, half, idn = np.empty((N_, N_), F), np.empty((N_, N_), F), np.empty((N_, N_), np.int32)
    k = 0
    for j in range(rows):
        w = r.uniform(165, 265, int(SIDE / 215))
        w *= SIDE / w.sum()
        e = np.concatenate([[0], np.cumsum(w)]) + r.uniform(0, 200)
        q = row == j
        z = (x[q] - e[0]) % SIDE + e[0]
        i = np.clip(np.searchsorted(e, z, side="right") - 1, 0, len(w) - 1)
        u[q], half[q], idn[q] = z - 0.5 * (e[i] + e[i + 1]), 0.5 * w[i], k + i
        k += len(w)
    v = ((y % ch) - ch / 2).astype(F)
    a, b, up, tone, gone = r.normal(0, 0.028, k), r.normal(0, 0.030, k), r.normal(0, 4.0, k), r.uniform(0.65, 1.30, k), r.random(k) < 0.035
    dx, dy = half - np.abs(u), ch / 2 - np.abs(v)
    d = np.minimum(np.minimum(dx, dy), 26) - 8.0 * np.clip(1 - np.hypot(np.clip(dx, 0, 26), np.clip(dy, 0, 26)) / 26, 0, 1) - 5.0 + 2.2 * n2
    top = 0 - 15.0 * np.clip(1 - np.clip(d, 0, None) / 22, 0, 1) ** 2 + (a[idn] * u + b[idn] * v + up[idn]).astype(F) + 1.3 * n2 + 0.75 * n3
    top = np.where(gone[idn], -24 + 3 * n2, top)
    bed = -13.0 + 7.0 * n1 + 3.0 * n2 + 0.5 * n3
    stone = sm(-1.5, 2.0, top - bed) * (d > 0)
    h = np.where(d > 0, np.maximum(top, bed), bed)
    h = cv2.GaussianBlur(h, (0, 0), 0.8)
    col = np.empty((N_, N_, 3), F)
    col[:] = np.array(MUD, F) * np.clip(1 + 0.35 * n1 + 0.25 * n2, 0.3, 2)[..., None]
    rough = 0.62 + 0.14 * n2 + 0.05 * n3
    lay(col, rough, stone, np.array([0.076, 0.070, 0.062], F) * (tone[idn] * (1 + 0.16 * n2 + 0.22 * n3))[..., None], 0.66)
    lay(col, rough, stone * sm(4.0, -8.0, top - 3 * n1) * 0.75, np.array(MUD, F) * 1.15 * (1 + 0.25 * n2)[..., None], 0.75)
    t.save("Sett", col, h, rough)


def muck_tile():
    """The mud that came in with the water: trodden, wet in its hollows, stones in it."""
    t = Tile()
    r = rng(51)
    n1, n2, n3, n4 = t.noise(420, 61, 4), t.noise(80, 62, 4, 0.55), t.noise(18, 63, 4), t.noise(5, 64, 2)
    h = 11.0 * n1 + 6.5 * n2 + 1.6 * n3 + 0.35 * n4
    px = 1 / t.mm
    for _ in range(110):                                             # boots: a sole and a heel, pressed in unevenly, half run together again
        x, y, a = r.uniform(0, SIDE), r.uniform(0, SIDE), r.normal(math.pi / 2, 0.7)
        R = int(200 * px)
        v, u = np.mgrid[-R:R + 1, -R:R + 1].astype(F) * t.mm
        q = np.ix_(np.arange(int(y * px) - R, int(y * px) + R + 1) % N_, np.arange(int(x * px) - R, int(x * px) + R + 1) % N_)
        p, c = u * math.cos(a) + v * math.sin(a) + 9 * n2[q], -u * math.sin(a) + v * math.cos(a) + 9 * n3[q]
        e = np.minimum(np.hypot((p - 48) / 92, c / 47) - 1, np.hypot((p + 92) / 40, c / 36) - 1)
        f = r.uniform(0.2, 1.0)
        h[q] += f * (-12.0 * sm(0.10, -0.22, e) * (1 + 0.3 * p / 150) + 3.5 * np.exp(-((e - 0.22) / 0.16) ** 2))
    col = np.empty((N_, N_, 3), F)
    low = cv2.GaussianBlur(h, (0, 0), 30) - h
    col[:] = np.array(MUD, F) * np.clip(1 + 0.30 * n1 + 0.22 * n2 + 0.12 * n3, 0.3, 2)[..., None]
    rough = 0.60 + 0.14 * n2 + 0.08 * n3 - 0.22 * sm(0, 9, low)
    lay(col, rough, sm(-1, -9, low) * sm(-0.2, 0.4, n2) * 0.55, np.array(DRY, F) * (1 + 0.2 * n3)[..., None], 0.88)
    lay(col, rough, sm(2, 12, low) * 0.5, np.array(MUD, F) * 0.55, 0.34)
    for _ in range(900):                                             # stones and crumbs of brick
        x, y, s = r.uniform(0, SIDE), r.uniform(0, SIDE), float(np.exp(r.normal(1.9, 0.6)).clip(3, 26))
        R = int(1.5 * s * px) + 3
        v, u = np.mgrid[-R:R + 1, -R:R + 1].astype(F) * t.mm
        a, k = r.uniform(0, TAU), r.uniform(0.6, 1.0)
        g = np.full(u.shape, -1e3, F)
        for b in range(6):
            th = a + b * TAU / 6 + r.normal(0, 0.25)
            g = np.maximum(g, (u * math.cos(th) + v * math.sin(th) * k) - s * r.uniform(0.7, 1.0))
        q = np.ix_(np.arange(int(y * px) - R, int(y * px) + R + 1) % N_, np.arange(int(x * px) - R, int(x * px) + R + 1) % N_)
        m = sm(1.0, -1.0, g)
        h[q] = h[q] * (1 - m) + m * (h[q].mean() + 0.45 * s * np.clip(-g / s * 1.6, 0, 1) ** 0.6)
        c = np.array([(0.075, 0.071, 0.066), (0.135, 0.050, 0.028), (0.120, 0.112, 0.098), (0.115, 0.060, 0.030)][int(r.choice(4, p=[0.55, 0.15, 0.18, 0.12]))], F) * r.uniform(0.7, 1.2)
        col[q] += (c - col[q]) * (m * r.uniform(0.45, 1.0))[..., None]
    h = cv2.GaussianBlur(h, (0, 0), 0.8)
    t.save("Muck", col, h, rough)


def tiles():
    only = [a for a in os.environ.get("TD_TILES", "Rock,Pick,Sett,Muck").split(",")]
    for k, f in (("Rock", rock_tile), ("Pick", pick_tile), ("Sett", sett_tile), ("Muck", muck_tile)):
        if k in only:
            f()


# ------------------------------------------------------------------ sheets: surfaces out of grids of points, in metres, Unreal's directions
EDGES = np.cumsum([0] + [b[0] for b in BEDS])


def f_(P, cell, seed, o=4, g=0.5):
    P = np.asarray(P)
    return fbm(P.reshape(-1, 3).astype(F), cell, seed, o, g).reshape(P.shape[:-1])


def bed(z, soft=0.006):
    """How far the bed at this height stands out of the wall (metres), and which one it is. The picture on the rock comes round every 4 m from z = 0."""
    q = (-np.asarray(z, float)) % 4.0
    i = np.clip(np.searchsorted(EDGES, q, side="right") - 1, 0, len(BEDS) - 1)
    out = np.array([b[2] for b in BEDS])
    return out[i], i


def _thin(size):
    """The beds split into thin ones of about this height: their upper edges as metres down the tile."""
    r, out = rng(int(size * 1000)), []
    for a, (t, k, _) in zip(EDGES[:-1], BEDS):
        n = 1 if k == "i" else max(1, int(round(t / size)))
        w = r.uniform(0.6, 1.4, n)
        out += list(a + t * np.concatenate([[0], np.cumsum(w)[:-1]]) / w.sum())
    return np.array(out)


THIN = _thin(0.115)


def leaves(z, along, seed):
    """Mudstone comes off in leaves: every thin bed lies a little deeper or less deep than the next, and each is broken across at places of its own (metres)."""
    q = (-np.asarray(z, float)) % 4.0
    i = np.clip(np.searchsorted(THIN, q, side="right") - 1, 0, len(THIN) - 1)
    along = along + 0.07 * f_(np.stack([along, i * 3.1, 0 * q], -1), 0.4, seed + 2, 3)      # the same through the whole height of a leaf: else single points stand out like thorns
    P = np.stack([along, i * 5.3, 0 * q], -1).reshape(-1, 3).astype(F)
    a = (G.cells(P, 0.95, seed)[2] % 1.0).reshape(q.shape)
    b = (G.cells(P + V3(3.1, 0.4, 0).astype(F), 0.34, seed + 1)[2] % 1.0).reshape(q.shape)
    return 0.050 * (a - 0.5) + 0.022 * (b - 0.5) - 0.030 * sm(0.86, 0.90, a) + 0.045 * sm(0.12, 0.08, b)


def leaf_rows(z0, z1, every=1):
    """Rows for a wall of such beds: three to a leaf, two of them close by its edges. every: only so many edges."""
    e = np.array(sorted(k * 4.0 - b for k in range(int(z0 // 4) - 1, int(z1 // 4) + 2) for b in THIN))
    e = e[(e > z0 + 0.02) & (e < z1 - 0.02)][::every]
    lines = np.concatenate([[z0], e, [z1]])
    mid = 0.5 * (lines[1:] + lines[:-1])
    return np.unique(np.concatenate([[z0, z1], e - 0.004, e + 0.004, mid[np.diff(lines) > 0.05]]))


def levels(z0, z1, step):
    """Heights of a wall's rows: even steps, and a pair of rows at every edge between two beds, so that a ledge is a ledge."""
    z = list(np.arange(z0, z1, step)) + [z1]
    e = [k * 4.0 - b for k in range(int(z0 // 4) - 1, int(z1 // 4) + 2) for b in EDGES[:-1]]
    e = [v for v in e if z0 + 0.03 < v < z1 - 0.03]
    z = [v for v in z if all(abs(v - w) > 0.45 * step for w in e)] + [v + d for v in e for d in (-0.005, 0.005)]
    return np.array(sorted(z))


def sheet(P, look, mat="Rock", kind=1.0, wet=0.3, mud=0.0, soot=0.0, pool=0.0, worn=0.0, cav=None, uv0=None, keep=None, smooth=48.0, base=None):
    """A part for H.write out of points P (rows, columns, 3). look(middles) gives the way its faces look; keep(middles): which triangles stay, judged by where they were in base."""
    m, n = P.shape[:2]
    V, T = mirrored(P.reshape(-1, 3), H.lattice(P))
    c = V[T]
    fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    mid = c.mean(1) * [0.001, -0.001, 0.001]
    want = np.asarray(look(mid), float) * [1, -1, 1]
    if np.sign((fn * want).sum(1)).sum() < 0:
        T = T[:, ::-1]
    area = np.linalg.norm(fn, axis=1) > 1e-3
    if keep is not None:
        area &= keep(mid if base is None else np.asarray(base, float).reshape(-1, 3)[T].mean(1))
    T = T[area]
    full = lambda v: np.broadcast_to(np.asarray(v, float), (m, n)).ravel()      # noqa: E731
    if uv0 is None:
        s = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1)
        uv0 = np.stack([s, -P[..., 2]], -1)
    uv0 = np.asarray(uv0, float).reshape(-1, 2)
    d = dict(V=V, T=T, N=H.corner(V, T, smooth), mat=mat)
    d["uv"] = [uv0[T], np.stack([full(kind), np.full(m * n, 0.37)], -1)[T], np.stack([full(pool), full(worn)], -1)[T]]
    d["col"] = np.stack([np.clip(full(1.0 if cav is None else cav), 0, 1), np.clip(full(wet), 0, 1), np.clip(full(mud), 0, 1), np.clip(full(soot), 0, 1)], -1)
    return d


def hollow(d, r=3, scale=0.05):
    """Open (1) or hollow (0), from how far a place lies behind what is round it."""
    b = ndimage.gaussian_filter(d, r, mode="nearest")
    return np.clip(0.80 - (b - d) / scale * 0.5, 0.05, 1)


def loose(m, paint, name, w=4096, h=None, far=60.0):
    """Things out of the workbench (millimetres, Blender's frame): bakes the set and gives a part for each object."""
    A = G.Atlas(m, w, h or w, far=far, rays=28, name=name)
    paint(A)
    A.save(name)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Garage_%s_%s.png" % (name, k)), os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k)))
    V, out = A.P.reshape(-1, 3), {}
    for o in dict.fromkeys(i["obj"] for i in m.isl):
        q = np.isin(A.isl, [k for k, i in enumerate(m.isl) if i["obj"] == o])
        out[o] = dict(V=A.P[q].reshape(-1, 3), T=np.arange(3 * q.sum()).reshape(-1, 3), N=A.N[q], uv=[A.uv[q], 0 * A.uv[q], 0 * A.uv[q]], mat=name)
    return out


# ------------------------------------------------------------------ the chapel
def hewn(P, seed=0):
    """A face cut back by hand (metres, positive into the rock): nearly flat, but the beds break off square in it, some deeper than others."""
    lay_, i = bed(P[..., 2])
    s_ = P[..., 0] + P[..., 1]
    q = np.stack([s_ + 0.08 * f_(np.stack([s_, i * 2.7, 0 * s_], -1), 0.4, 104 + seed, 2), i * 7.7, 0 * lay_], -1).reshape(-1, 3).astype(F)
    a, b = (G.cells(q, c, 105 + seed + k)[2].reshape(lay_.shape) % 1.0 for k, c in enumerate((0.62, 0.24)))
    return 0.034 + 0.024 * f_(P, 1.3, 101 + seed, 2) + 0.009 * f_(P, 0.33, 102 + seed, 3) - 0.26 * lay_ + 0.040 * sm(0.55, 0.62, a) + 0.016 * (b - 0.5)


def front_set():
    """The chapel's front as one picture, 4.0 x 4.4 m: dressed rock, a smooth margin and a hood mould round the door, the name and the year cut in."""
    from PIL import Image, ImageDraw, ImageFont
    n = 4096
    X, Z = np.meshgrid(((np.arange(n) + 0.5) / n * 4.0 - 2.0).astype(F), (4.4 - (np.arange(n) + 0.5) / n * 4.4).astype(F))
    P = np.stack([X, 0 * X, Z], -1).astype(F)
    tile = cv2.imread(os.path.join(OUT, "T_Under24_Pick_BCH.png"), -1)
    tile = np.concatenate([tile, tile[: n // 10]])
    tile = cv2.resize(tile, (n, int(len(tile) * 4.0 / 4.4)))[:n] if False else cv2.resize(tile[: int(n * 1.1)], (n, n), interpolation=cv2.INTER_AREA)
    h = (tile[..., 3].astype(F) / 255 - 0.5) * 22.0
    rgb = tile[..., 2::-1].astype(F) / 255
    col = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(F)
    n1, n2, n3 = f_(P, 0.45, 1), f_(P, 0.07, 2), f_(P, 0.012, 3)
    # how far from the door's line: positive outside
    door = pointed(1.35, 2.55, 40)
    im = np.zeros((n, n), np.uint8)
    cv2.fillPoly(im, [np.stack([(door[:, 0] + 2) / 4 * n, (4.4 - door[:, 1]) / 4.4 * n], 1).round().astype(np.int32)], 1)
    im[int((4.4 - 0.02) / 4.4 * n):, int((2 - 0.675) / 4 * n):int((2 + 0.675) / 4 * n)] = 1
    d = cv2.distanceTransform(1 - im, cv2.DIST_L2, 5) * (4.0 / n)
    margin = sm(0.175, 0.165, d + 0.004 * n2)
    tool = np.sin((X * 0.94 + Z * 0.34) / 0.0135 * TAU + 2.2 * n2) * (0.9 + 0.6 * n1)      # the chisel's furrows on the margin
    flat = -2.0 + 1.2 * tool + 1.3 * n2 + 0.4 * n3 + 3.0 * n1
    h = h * (1 - margin) + flat * margin
    hood = np.exp(-((d - 0.245) / 0.034) ** 4) * sm(1.32, 1.40, Z)       # a plain mould over the arch, on two stops
    h = h * (1 - 0.8 * hood) + (46.0 + 1.5 * n2 + 0.5 * n3) * hood
    panel = sm(1.66, 1.64, np.abs(X)) * sm(2.905, 2.925, Z) * sm(3.835, 3.815, Z) * (1 - hood)
    h = h * (1 - panel) + (-16.0 + 0.45 * tool + 1.6 * n2 + 0.45 * n3 + 2.0 * n1) * panel      # sunk and rubbed smooth for the letters
    # letters: cut in with a chisel, their flanks meet in the middle
    S = 2
    pic = Image.new("L", (n * S // 1, n * S // 1), 0)
    dr = ImageDraw.Draw(pic)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    for p in (os.environ.get("TD_FONT", ""), "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf", font):
        if p and os.path.exists(p):
            font = p
            break
    r = rng(1861)

    def write_(text, z, cap, gap):
        fo = ImageFont.truetype(font, int(cap / 0.66 / 4.4 * n * S))
        w = [dr.textlength(c, font=fo) + gap * n * S / 4.0 for c in text]
        x = n * S / 2 - (sum(w) - gap * n * S / 4.0) / 2
        for c, q in zip(text, w):
            dr.text((x, (4.4 - z) / 4.4 * n * S + r.normal(0, 3)), c, font=fo, fill=255, anchor="ls")
            x += q
    write_("PRIMITIVE METHODIST", 3.48, 0.170, 0.024)
    write_("1861", 3.03, 0.255, 0.05)
    pic = cv2.resize(np.asarray(pic), (n, n), interpolation=cv2.INTER_AREA)
    e = cv2.distanceTransform((pic > 127).astype(np.uint8), cv2.DIST_L2, 5) * (4000.0 / n)
    v = np.minimum(e * 0.95, 13.0) * (1 + 0.12 * n2)
    v = v * (1 - 0.75 * sm(0.38, 0.62, f_(P, 0.21, 9, 4, 0.6)))          # worn away in places
    h = h - v
    h = cv2.GaussianBlur(h, (0, 0), 0.7)
    lin = lambda c: np.asarray(c, F)      # noqa: E731
    stone = lin((0.088, 0.080, 0.069)) * np.clip(1 + 0.20 * n1 + 0.16 * n2 + 0.10 * n3, 0.3, 2)[..., None]
    k = np.clip(margin + hood + panel, 0, 1)[..., None]
    col = col * (1 - k) + stone * k
    rough = 0.76 + 0.08 * n2 + 0.05 * n3
    run = f_(P * [1, 1, 0.07], 0.16, 11, 5, 0.6)                         # what ran down it: rust from a band above, soot, mud
    lay(col, rough, sm(0.10, 0.55, run + 0.3 * n1) * sm(1.2, 4.4, Z) * 0.5, lin((0.095, 0.054, 0.030)) * (1 + 0.3 * n2)[..., None], 0.84)
    lay(col, rough, sm(0.12, 0.6, -run + 0.3 * n1) * 0.45, (0.030, 0.027, 0.023), 0.80)
    lay(col, rough, sm(1.0, 6.0, v) * 0.55, (0.026, 0.023, 0.019), 0.88)      # dirt in the letters
    low = cv2.GaussianBlur(h, (0, 0), 9) - h
    tide = sm(1.55, 0.35, Z + 0.22 * n1 + 0.10 * n2)
    lay(col, rough, np.clip(tide * 1.0 + sm(1, 7, low) * 0.35 + 0.35 * sm(0.0, 0.5, n1 + 0.6 * n2), 0, 0.92), lin(MUD) * 1.15 * (1 + 0.3 * n2 + 0.15 * n3)[..., None], 0.82)
    ao = np.clip(1 - 0.55 * sm(0, 1, low / 11) - 0.35 * sm(0, 1, (cv2.GaussianBlur(h, (0, 0), 40) - h) / 40), 0.2, 1)
    return h, col, rough, ao, d


def baked(name, h, col, rough, ao, mm):
    """The three textures of a sheet out of its heights, without what the mesh itself carries (rel: heights left over)."""
    g = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * mm[0]), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * mm[1]), np.ones_like(h)], -1)
    g /= np.linalg.norm(g, axis=-1, keepdims=True)
    for k, im in (("BC", G.to_srgb(np.clip(col, 0.002, 1))), ("N", g * 0.5 + 0.5), ("ORM", np.stack([ao, np.clip(rough, 0.05, 1), 0 * ao], -1))):
        cv2.imwrite(os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k)), (np.clip(im, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))


def front():
    """Paints the front, keeps its heights for the mesh. Apart from the rest because it takes most of the memory."""
    h, col, rough, ao, _ = front_set()
    n = len(h)
    big = cv2.GaussianBlur(h, (0, 0), 8.0)
    big = big + (cv2.GaussianBlur(h, (0, 0), 3.0) - big) * 0.6
    np.save(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "front24.npy"), cv2.resize(big, (n // 2, n // 2), interpolation=cv2.INTER_AREA))
    baked("Front", h - big, col, rough, ao, (4000.0 / n, 4400.0 / n))      # the picture's normals carry what the mesh does not


def chapel():
    parts = []
    S = spread(room(40), 330)                                          # the section, about 4.6 cm a step
    ys = -0.6 - np.concatenate([[-0.17, -0.08], np.linspace(0.0, 10.0, 220), [10.09, 10.18, 10.28]])      # a little beyond the end walls, which are cut back unevenly
    t = np.gradient(S, axis=0)
    nrm = np.stack([t[:, 1], -t[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    nrm *= np.where((nrm * (np.array([0, 2.0]) - S)).sum(1) > 0, -1, 1)[:, None]      # out of the room
    B = np.stack([np.broadcast_to(S[:, 0], (len(ys), len(S))), np.broadcast_to(ys[:, None], (len(ys), len(S))), np.broadcast_to(S[:, 1], (len(ys), len(S)))], -1)
    nn = np.stack([nrm[:, 0], 0 * nrm[:, 0], nrm[:, 1]], -1)[None]
    z = B[..., 2]
    vault = sm(3.0, 4.2, z)
    d = hewn(B) + 0.10 * (0.05 - bed(z + 0.02 * f_(B, 0.9, 7, 2))[0])
    fell = sm(0.10, 0.45, f_(B, 1.7, 8, 3)) * sm(3.0, 3.9, z)         # in the vault slabs have come away along the beds
    d += fell * (0.13 + 0.07 * np.round(2.5 * f_(B, 0.55, 9, 2)) / 2.5 + 0.03 * f_(B, 0.2, 10, 3))
    d = np.where(z < 2.2, np.clip(d, -0.01, 0.16), d)
    P = B + nn * d[..., None]
    kind = 2.0 - fell * 0.95
    damp = np.clip(0.25 + 0.5 * f_(B, 1.3, 12, 3) + 0.25 * vault, 0.05, 0.9)
    mud = np.clip(sm(0.55, 0.05, z + 0.18 * f_(B, 0.5, 13, 3)) * 0.85 + 0.12 * sm(1.6, 0.4, z), 0, 1)
    lamp = np.exp(-(((B[..., 0]) / 0.7) ** 2 + ((B[..., 1] + 5.0) / 0.8) ** 2)) * vault      # over the hook the vault is black from the lantern
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))])
    uv0 = np.stack([np.broadcast_to(ys[:, None], z.shape), np.broadcast_to(-np.abs(s - s[-1] / 2)[None], z.shape)], -1)
    inside = lambda c: np.stack([-c[:, 0], 0 * c[:, 0], 2.0 - c[:, 2]], 1)      # noqa: E731
    parts.append(sheet(P, inside, kind=kind, wet=damp, mud=mud, soot=0.75 * lamp, cav=hollow(-d), uv0=uv0))
    # the end wall with two small niches
    niches = ((-1.45, 1.42), (1.45, 1.42))                             # their middle and their foot
    xs, zs = np.arange(-3.6, 3.61, 0.045), np.arange(-0.10, 5.96, 0.045)
    for nx, nz in niches:
        xs = np.concatenate([xs[(xs < nx - 0.16) | (xs > nx + 0.16)], nx + np.array([-0.142, -0.13]), nx + np.linspace(-0.12, 0.12, 9), nx + np.array([0.13, 0.142])])
        zs = np.concatenate([zs[(zs < nz - 0.02) | (zs > nz + 0.42)], nz + np.array([-0.010, 0.0]), nz + np.linspace(0.02, 0.40, 15)]) if nx < 0 else zs
    xs, zs = np.sort(xs), np.sort(zs)
    X, Z = np.meshgrid(xs, zs)
    B = np.stack([X, 0 * X - 10.6, Z], -1)
    d = hewn(B, 20) + 0.10 * (0.05 - bed(Z)[0])
    soot = 0 * X
    for nx, nz in niches:
        u, w = X - nx, Z - nz
        top = 0.24 + 0.13 * np.sqrt(np.clip(1 - (u / 0.131) ** 2, 0, 1))
        hole = (np.abs(u) < 0.131) & (w > -0.002) & (w < top)
        d = np.where(hole, 0.21 - 0.05 * np.abs(u) / 0.13, d)
        rise = np.clip(w - 0.20, 0, None)
        soot = np.maximum(soot, np.exp(-(u / (0.055 + 0.16 * rise)) ** 2) * np.exp(-rise / 0.75) * (w > 0.18))
        soot = np.where(hole, np.maximum(soot, 0.35 + 0.65 * sm(0.05, 0.3, w)), soot)
    d = np.where(Z < 2.2, np.clip(d, -0.01, 0.30), d)
    k = np.stack([0 * d, -d, 0 * d], -1)
    S1 = S * [1.03, 1.0] + [0, 0]

    def within(c, grow=1.05):
        """Inside the room's section, a little beyond it."""
        q = np.stack([c[:, 0], c[:, 2] - 1.8], 1)
        a = np.arctan2(q[:, 1], q[:, 0])
        ref = S1 - [0, 1.8]
        ra = np.arctan2(ref[:, 1], ref[:, 0])
        o = np.argsort(ra)
        lim = np.interp(a, ra[o], np.linalg.norm(ref, axis=1)[o], period=TAU)
        return np.linalg.norm(q, axis=1) < lim * grow
    damp = np.clip(0.25 + 0.5 * f_(B, 1.3, 14, 3), 0.05, 0.9)
    parts.append(sheet(B + k, lambda c: np.tile([0, 1.0, 0], (len(c), 1)), kind=2.0, wet=damp * (1 - soot), mud=np.clip(sm(0.50, 0.16, Z + 0.15 * f_(B, 0.5, 15, 3)) * 0.8, 0, 1), soot=np.clip(soot * 0.95, 0, 1), cav=hollow(-d),
                       uv0=np.stack([X, -Z], -1), keep=within, smooth=40))
    # the wall in which the door is, from inside
    door = spread(pointed(1.35, 2.55, 24), 150)
    c0 = np.array([0.0, 1.35])
    out = door + 0.03 * unit(door - c0)
    out[[0, -1], 1] = 0
    A, R_ = out, spread(room(40), 150)
    k = np.linspace(0, 1, 46)[:, None, None] ** 1.1
    Q = A[None] * (1 - k) + (R_ * [1.05, 1.02])[None] * k
    B = np.stack([Q[..., 0], 0 * Q[..., 0] - 0.6, Q[..., 1]], -1)
    d = (hewn(B, 40) + 0.10 * (0.05 - bed(B[..., 2])[0])) * sm(0.0, 0.12, k[..., 0])
    parts.append(sheet(B + np.stack([0 * d, d, 0 * d], -1), lambda c: np.tile([0, -1.0, 0], (len(c), 1)), kind=2.0, wet=np.clip(0.25 + 0.5 * f_(B, 1.3, 16, 3), 0, 0.9), mud=sm(0.6, 0.05, B[..., 2] + 0.15 * f_(B, 0.5, 17, 3)) * 0.85,
                       cav=hollow(-d), uv0=np.stack([B[..., 0], -B[..., 2]], -1)))
    # the way through: a chamfer, the reveal, a chamfer; its feet are worn by shoulders and barrows
    prof = [(0.0, 0.030), (-0.030, 0.0)] + [(-y, 0.0) for y in np.linspace(0.07, 0.53, 11)] + [(-0.570, 0.0), (-0.600, 0.030)]
    P = []
    for y, o in prof:
        q = door + o * unit(door - c0)
        q[[0, -1], 1] = 0
        P.append(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    P = np.array(P)
    e = unit((P - [0, 0, 1.35]) * [1, 0, 1])
    d = (0.010 * f_(P, 0.35, 61, 4) + 0.012 * sm(0.2, 0.9, P[..., 2]) * sm(1.7, 1.0, P[..., 2])) * np.array([0, 0.5] + [1] * 11 + [0.5, 0])[:, None]
    parts.append(sheet(P + e * d[..., None], lambda c: np.stack([-c[:, 0], 0 * c[:, 0], 1.35 - c[:, 2]], 1), kind=2.0, wet=0.35, mud=sm(1.2, 0.1, P[..., 2] + 0.3 * f_(P, 0.4, 62, 3)) * 0.8, worn=0.6, cav=0.85, smooth=35))
    # the front
    f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "front24.npy")
    if not os.path.exists(f):
        front()
    big = np.load(f)
    n = len(big)
    kk = np.linspace(0, 1, 104)[:, None, None]
    rect = spread([(-2.0, 0.0), (-2.0, 4.4), (2.0, 4.4), (2.0, 0.0)], 300)
    A = spread(pointed(1.35, 2.55, 24), 300)
    A = A + 0.03 * unit(A - c0)
    A[[0, -1], 1] = 0
    near = A[None] * (1 - kk) + rect[None] * kk
    px = np.clip((near[..., 0] + 2) / 4 * n - 0.5, 0, n - 1).astype(F), np.clip((4.4 - near[..., 1]) / 4.4 * n - 0.5, 0, n - 1).astype(F)
    hm = cv2.remap(big.astype(F), px[0], px[1], cv2.INTER_LINEAR) * 0.001
    hm = hm * sm(0.0, 0.02, kk[..., 0])
    border = np.minimum(2.0 - np.abs(near[..., 0]), 4.4 - near[..., 1])
    hm = hm - 0.16 * sm(0.13, 0.0, border)                             # its edge goes back behind the yard's rock
    P = np.stack([near[..., 0], hm, near[..., 1]], -1)
    f = sheet(P, lambda c: np.tile([0, 1.0, 0], (len(c), 1)), mat="Front", uv0=np.stack([(near[..., 0] + 2) / 4, near[..., 1] / 4.4], -1), smooth=60)
    parts.append(f)
    # the floor: cut level once, worn along the middle, a step up before the rail
    ys = np.concatenate([np.linspace(0.02, -8.10, 150), [-8.165, -8.185, -8.195, -8.200, -8.206, -8.215, -8.235], np.linspace(-8.28, -10.75, 46)])
    X, Y = np.meshgrid(np.linspace(-3.45, 3.45, 126), ys)
    Q = np.stack([X, Y, 0 * X], -1)
    n1, n2 = f_(Q, 0.9, 71, 4), f_(Q, 0.22, 72, 4)
    way = np.exp(-(X / 0.55) ** 2)
    zz = 0.010 * n1 + 0.006 * n2 - 0.018 * way * sm(0, -1.0, Y) + 0.010
    up = sm(-8.186, -8.206, Y - 0.010 * f_(Q, 0.5, 73, 3) + 0.018 * way)
    zz = zz + 0.18 * up - 0.02 * way * up * sm(-8.5, -8.2, Y)
    zz = np.where(Y > -0.62, np.minimum(zz, 0.0), zz)
    keepf = lambda c: (c[:, 1] < -0.40) | (np.abs(c[:, 0]) < 0.70)      # noqa: E731
    n3 = f_(Q, 0.09, 74, 3)
    mudf = np.clip(0.62 + 0.45 * n1 + 0.2 * n2 + 0.45 * sm(2.3, 3.2, np.abs(X)) - 0.35 * way - 0.55 * sm(-8.1, -8.3, Y), 0, 1)
    sill = sm(-1.5, -0.7, Y + 0.25 * n2)                             # the threshold: bare stone where feet went, mud in from both sides, no edge between them
    mudf = mudf * (1 - sill) + sill * np.clip(0.50 + 0.55 * n2 + 0.35 * n3 + 0.45 * sm(0.30, 0.66, np.abs(X)) - 0.25 * way, 0, 1)
    pool = np.clip(0.75 * sm(0.18, 0.5, -n1) * sm(-1.4, -2.4, Y) * sm(-7.9, -7.0, Y) - 0.15, 0, 1)
    parts.append(sheet(np.stack([X, Y, zz], -1), lambda c: np.tile([0, 0, 1.0], (len(c), 1)), kind=2.0, wet=np.clip(0.5 + 0.4 * n1, 0, 1) * (1 - 0.6 * sill), mud=mudf, pool=pool * (1 - sill), worn=0.80, cav=0.9, uv0=np.stack([X, Y], -1), keep=keepf, smooth=40))
    parts.append(chain())
    H.write("SM_Under24_Chapel", parts)


def iron(A, seed=5):
    """Wrought iron that has hung in the wet for a hundred and thirty years."""
    n1, n2, n3 = fbm(A.p, 60, seed, 4), fbm(A.p, 11, seed + 1, 4), fbm(A.p, 2.4, seed + 2, 3)
    A.lay(np.ones(A.k), np.array([0.034, 0.024, 0.018], F) * (1 + 0.4 * n2 + 0.3 * n3)[:, None], 0.72, 0.35)
    A.lay(sm(-0.15, 0.35, n1 + 0.7 * n2) * 0.8, np.array([0.082, 0.036, 0.016], F) * (1 + 0.5 * n2 + 0.3 * n3)[:, None], 0.92, 0.0)
    A.lay(sm(0.7, 0.3, A.ao) * 0.6, (0.018, 0.013, 0.010), 0.95, 0.0)
    A.h += 0.35 * n2 + 0.22 * n3


def chain():
    """From the vault to the lantern's hook: its bowl hangs 2.45 m over the floor, at x 0, y -5.0."""
    m = G.Mesh()
    t = np.linspace(0, TAU, 25)
    link_ = np.stack([np.clip(np.cos(t) * 1.6, -1, 1) * 10.5, 0 * t, np.sin(t) * 13.0 + np.sign(np.sin(t)) * 14.0 * np.abs(np.sin(t)) ** 0.3], 1)
    link_[-1] = link_[0]
    lib = []
    for i in range(3):
        L = G.Mesh()
        L.seat = V3(4000 + 200 * i, 0, 0)
        L.tube("chain", link_ * [1 + 0.05 * i, 1, 1 - 0.03 * i] + L.seat, 4.6 + 0.3 * i, n=7, caps=False, obj="_lib", smooth=70)
        m += L
        lib.append(L)
    r = rng(12)
    z, i = 2450.0 + 118.0, 0
    while z < 5640:
        m.copies(lib[int(r.integers(0, 3))], rot((0, 0, 1), 90.0 * (i % 2) + r.normal(0, 9)) @ rot((0, 1, 0), r.normal(0, 2.0)), (r.normal(0, 0.8), 5000 + r.normal(0, 0.8), z), obj="chain")
        z, i = z + 43.0, i + 1
    a = np.concatenate([np.linspace(math.pi * 1.02, math.pi * 2.45, 22)])
    bowl = np.stack([26 * np.cos(a), 0 * a, 26 * np.sin(a)], 1) + V3(0, 5000, 2450 + 26 + 7)
    up = np.array([[0, 5000, 2450 + 100], [-2, 5000, 2450 + 82], [-14, 5000, 2450 + 62], [-24, 5000, 2450 + 46]])
    path = np.concatenate([up, bowl[1:]])
    path = G.spline(path, 90)
    m.tube("hook", path, np.interp(np.linspace(0, 1, len(path)), [0, 0.15, 0.8, 1], [6.5, 7.5, 6.5, 2.5]), n=9, obj="chain", smooth=70)
    e = np.linspace(0, TAU, 19)
    m.tube("eye", np.stack([0 * e, 13 * np.cos(e), 13 * np.sin(e)], 1) + V3(0, 5000, 2450 + 112), 5.0, n=7, caps=False, obj="chain", smooth=70)
    p = loose(m, iron, "Iron", 1024, 1024)["chain"]
    return p


# ------------------------------------------------------------------ the pit yard
def yard_line(step=0.085):
    """The foot of the yard's walls as points every few centimetres, every corner kept: places, the way out of the yard, which stretch of LINE, metres along it."""
    P = [np.array(p) for p in LINE]
    at, st = [], []
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        n = max(2, int(round(np.linalg.norm(b - a) / step)))
        for k in range(n):
            at.append(a + (b - a) * k / n)
            st.append(i)
    at.append(P[0])
    st.append(0)
    at, st = np.array(at), np.array(st)
    t = np.roll(at[:-1], -1, 0) - np.roll(at[:-1], 1, 0)
    t = np.concatenate([t, t[:1]])
    for k in range(3):                                               # corners turn over half a metre
        t = np.concatenate([(np.roll(t[:-1], 1, 0) + t[:-1] + np.roll(t[:-1], -1, 0)) / 3, t[:1]])
    out = np.stack([-t[:, 1], t[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1)[:, None]
    e = P[1] - P[0]
    if out[1] @ np.array([-e[1], e[0]]) < 0:
        out = -out
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(at, axis=0), axis=1))])
    return at, out, st, s


def rim(P, st):
    """How near a place of the wall is to one of its openings (metres; negative inside of it)."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    a = np.where(y > -1.5, np.maximum(np.abs(x) - 0.80, z - 2.50), 9.0)
    b = np.where(y < -16.0, np.maximum(np.abs(x) - 1.90, z - 4.20), 9.0)
    c = np.where((x > 1.6) & (x < 3.6), np.maximum(np.maximum(y + 3.26, -9.94 - y), z - 3.40), 9.0)
    x0, y0, w, h = DRIFT
    e = np.where(x < -8.0, np.maximum(np.abs(y - y0) - w, z - h), 9.0)
    return np.minimum(np.minimum(np.minimum(a, b), c), e)


def ragged(P):
    """The drift was hacked through the wall, not cut: how far a place near its edge is moved away from the opening (never into it), across and up."""
    x0, y0, w, h = DRIFT
    y, z = P[..., 1], P[..., 2]
    yc, zc = np.clip(y, y0 - w, y0 + w), np.minimum(z, h)
    Q = np.stack([0 * y, yc, zc], -1)
    o = np.clip(0.040 + 0.075 * f_(Q, 0.42, 251, 3) + 0.030 * f_(Q, 0.11, 252, 2), 0.0, 0.11)
    a, b = np.abs(y - y0) - w, z - h
    near = np.clip(1 - np.maximum(np.maximum(a, b), 0) / 0.30, 0, 1) * (np.maximum(a, b) > -1e-4)
    return np.stack([0 * y, np.sign(y - y0) * o * near * (a > -1e-4), o * near * (b > -1e-4)], -1)


def roof(x, y):
    """The fill over the yard: 6.5 to 8 m, lower to the walls, and down on the office."""
    Q = np.stack([x, y, 0 * x], -1)
    n = 0.75 * f_(Q, 3.4, 201, 3) + 0.30 * f_(Q, 1.0, 202, 4) + 0.10 * f_(Q, 0.33, 203, 3)
    side = np.minimum(np.minimum(9.25 - np.abs(x), -y), y + 17.6)
    z = 7.35 + n - 1.2 * sm(1.8, -0.2, side) + 0.5 * np.exp(-(((x + 2.95) / 2.4) ** 2 + ((y + 11.4) / 2.4) ** 2))
    k = np.minimum(np.minimum(x - 2.27, -3.1 - y), y + 10.1) + 0.10 * f_(Q, 0.8, 204, 3)      # inside of what the office stands under
    g = np.clip(-k, 0, None)
    loose_ = sm(0.05, 0.9, g)
    over = 3.38 + 2.2 * g ** 0.88 + 0.10 * n + loose_ * (0.85 * f_(Q, 1.5, 205, 3) + 0.50 * f_(Q, 0.55, 206, 3) + 0.10 * np.round(3 * f_(Q, 0.8, 207, 2)))
    return np.minimum(z, np.where(x > 0.2, over, 99.0)), n


def yard():
    parts = []
    at, out, st, s = yard_line()
    z = np.concatenate([leaf_rows(-0.12, 3.6), leaf_rows(3.6, 7.7, 2)[1:]])
    for v in (2.5, 4.2, DRIFT[3]):                                   # a row just at the head of every opening
        z = np.append(z[np.abs(z - v) > 0.03], v)
    z = np.unique(z)[::-1]
    Z, S = np.meshgrid(z, s, indexing="ij")
    B = np.stack([np.broadcast_to(at[:, 0], Z.shape), np.broadcast_to(at[:, 1], Z.shape), Z], -1)
    lay_, i = bed(Z)
    f = 0.8 + 0.9 * f_(B, 3.0, 211, 2)
    # blocks: every bed is broken into its own pieces, one deeper than the next
    q = np.stack([S + 0.10 * f_(np.stack([S, i * 2.9, 0 * S], -1), 0.5, 212, 3), i * 7.7, 0 * S], -1).reshape(-1, 3).astype(F)
    a_, b_, id_ = G.cells(q, 0.85, 213)
    c_, d_, ie_ = G.cells(q * [1.0, 1.0, 1.0] + [3.3, 1.1, 0], 0.30, 214)
    step = ((id_ % 1.0).reshape(Z.shape) - 0.5) * 0.11 + ((ie_ % 1.0).reshape(Z.shape) - 0.5) * 0.030 + 1.25 * leaves(Z, S, 231)
    n1, n2 = f_(B, 2.6, 215, 3), f_(B, 0.5, 216, 4)
    r = rim(B, st)
    by_men = np.clip(sm(2.5, 1.5, Z + 0.7 * n1) * sm(-0.35, 0.15, n1 + 0.4 * f_(B, 5.0, 217, 2)) + sm(1.3, 0.3, r) + sm(3.2, 2.2, Z) * sm(-14.2, -15.8, B[..., 1]), 0, 1)
    wild = 0.14 + 0.24 * n1 - f * lay_ + step + 0.05 * n2
    tame = 0.05 + 0.05 * n1 - 0.10 * lay_ + hewn(B, 60) + 0.30 * leaves(Z, S, 231)
    d = wild * (1 - by_men) + tame * by_men
    d = np.maximum(d, -0.05 - 0.06 * sm(2.2, 3.2, Z))
    d -= 1.15 * sm(4.9, 7.7, Z) ** 1.4                                # overhead it leans in to the fill
    d = d * sm(0.0, 0.38, r)
    shed = (B[..., 0] < -8.0) & (B[..., 1] < -3.0) & (B[..., 1] > -8.2) & (Z < 3.0)
    d = np.where(shed, np.maximum(d, 0.0), d)                         # room for the lamp shed
    behind = (B[..., 1] < -16.6) & (np.abs(B[..., 0]) < 4.0) & (Z < 6.2)      # 0.6 m behind this wall is the chapel: it must not come through there
    d = np.where(behind, np.minimum(d, 0.22 + 0.03 * n2), d)
    P = B + np.concatenate([out, 0 * out[:, :1]], 1)[None] * d[..., None]
    P = P + np.where((B[..., 0] < -8.9)[..., None], ragged(B), 0.0)
    n3 = f_(B, 1.4, 218, 4)
    seep = sm(0.0, 0.45, f_(B * [1, 1, 0.12], 0.9, 219, 4))           # where water comes down
    wet = np.clip(0.22 + 0.55 * seep + 0.3 * sm(1.2, 0.0, Z) - 0.2 * by_men, 0.05, 1)
    mud = np.clip(0.95 * sm(0.75, 0.10, Z + 0.30 * n3) + 0.28 * sm(3.0, 0.8, Z) * sm(-0.1, 0.5, n3) + 0.45 * sm(5.6, 6.8, Z + 0.4 * n3), 0, 1)
    sooty = 0.55 * np.exp(-(((B[..., 0] + 9.2) / 0.9) ** 2 + ((B[..., 1] + 5.6) / 2.2) ** 2)) * sm(1.4, 2.4, Z) * sm(4.8, 3.0, Z)      # lamps have burned there
    away = np.concatenate([out, 0 * out[:, :1]], 1)
    where = lambda c: -away[np.abs(((c[:, None, :2] - at[None]) ** 2).sum(-1)).argmin(1)]      # noqa: E731

    def keep(c):
        q = np.empty(len(c))
        for k in range(0, len(c), 40000):
            q[k:k + 40000] = rim(c[k:k + 40000], None)
        over = (c[:, 0] > 2.0) & (c[:, 0] < 2.9) & (c[:, 1] < -3.32) & (c[:, 1] > -9.88)      # there the fill comes down on the office
        return (q > 0) & ~over
    look = lambda c: np.concatenate([where(c[k:k + 20000]) for k in range(0, len(c), 20000)])      # noqa: E731
    parts.append(sheet(P, look, kind=1.0 + by_men, wet=wet, mud=mud, soot=sooty, cav=hollow(-d, 2, 0.10), uv0=np.stack([S, -Z], -1), keep=keep, smooth=42, base=B))
    # the fill over it
    xs = np.unique(np.concatenate([np.arange(-10.2, 0.6, 0.14), np.arange(0.6, 2.62, 0.045), np.arange(2.7, 10.2, 0.16)]))
    ys = np.arange(-17.95, 0.95, 0.14)
    X, Y = np.meshgrid(xs, ys)
    zz, n = roof(X, Y)
    Q = np.stack([X, Y, zz], -1)
    top = sheet(Q, lambda c: np.tile([0, 0, -1.0], (len(c), 1)), mat="Ground", kind=1.0, uv0=np.stack([X, -zz], -1), smooth=60)
    m1, m2 = f_(Q, 1.8, 221, 3), f_(Q, 0.5, 222, 3)
    full = lambda v: np.broadcast_to(v, X.shape).ravel()      # noqa: E731
    top["uv"][1] = np.stack([full(np.clip(1.0 + sm(0.1, 0.6, m1) * 0.8, 1, 2)), np.full(X.size, 0.37)], -1)[top["T"]]
    top["uv"][2] = np.stack([np.zeros(X.size), np.full(X.size, 0.35)], -1)[top["T"]]
    top["col"] = np.stack([full(np.clip(0.62 + 0.4 * m2 + 0.25 * m1, 0.05, 1)), full(np.clip(0.08 + 0.30 * sm(0, 0.5, m1), 0, 1)), full(0.3 * sm(0.1, 0.6, m2)), full(0.15 * sm(0.2, 0.7, m1))], -1)
    parts.append(top)
    # the floor: setts, the mud on them, water in the low places
    px, py, ph = PIT
    fit = lambda a, b, step, extra: np.unique(np.concatenate([np.array([v for v in np.arange(a, b, step) if all(abs(v - e) > 0.4 * step for e in extra)]), extra]))      # noqa: E731
    X, Y = np.meshgrid(fit(-10.35, 9.9, 0.092, [px - ph, px + ph, 2.45]), fit(-18.0, 0.35, 0.092, [py - ph, py + ph, FRONT[1], FRONT[2], -17.60]))
    Q = np.stack([X, Y, 0 * X], -1)
    side = np.full(X.shape, 9.0)
    pts = at[::4]
    side = np.sqrt(((Q[..., None, :2] - pts[None, None]) ** 2).sum(-1).min(-1))
    n1, n2, n3 = f_(Q, 2.6, 231, 3), f_(Q, 0.7, 232, 4), f_(Q, 0.2, 233, 3)
    path = np.minimum(np.abs(X) + 0.0 * Y, 99)                          # from the steps to the chapel feet have kept the setts free
    way = np.exp(-(path / 1.1) ** 2)
    rail = sm(0.75, 0.45, np.abs(Y - py)) * sm(-4.2, -4.8, X)
    openings = np.minimum(np.hypot(X, Y), np.minimum(np.hypot(X, Y + 17.6), np.where(X > 1.0, np.maximum(np.abs(Y + 6.6) - 3.4, 0) + np.abs(X - 2.35), 9)))
    heap = np.clip(1 - side / (0.42 + 0.35 * np.clip(n1 + 0.4, 0, 1)), 0, 1) ** 1.6 * sm(0.5, 1.4, openings) * (1 - rail) * sm(0.85, 1.25, np.abs(Y - DRIFT[1]) + 9.0 * (X > -5.0))
    cover = np.clip(0.55 + 0.46 * n1 + 0.30 * n2 - 0.26 * way + 0.5 * heap + 0.25 * rail, 0, 1)
    zz = 0.012 * n1 + 0.010 * n2 * (0.3 + cover) + 0.004 * n3 - 0.004 + heap * (0.20 + 0.08 * n2)
    pool = np.clip(1.0 * sm(0.18, 0.55, -(n1 + 0.45 * n2)) * (1 - 2.5 * heap) - 0.02, 0, 1) * sm(0.2, 0.5, side)
    zz -= 0.012 * pool

    def on(c):
        pit = (np.abs(c[:, 0] - px) < ph) & (np.abs(c[:, 1] - py) < ph)
        office = (c[:, 0] > 2.45) & (c[:, 1] < FRONT[1]) & (c[:, 1] > FRONT[2])
        door = (np.abs(c[:, 0]) < 1.9) & (c[:, 1] < -17.60)          # there the chapel's own threshold lies
        return ~pit & ~office & ~door
    parts.append(sheet(np.stack([X, Y, zz], -1), lambda c: np.tile([0, 0, 1.0], (len(c), 1)), kind=3.0, wet=np.clip(0.45 + 0.4 * n1 + 0.2 * way, 0, 1), mud=cover, pool=pool, cav=0.95, uv0=np.stack([X, Y], -1), keep=on, smooth=55))
    # the first metre of the drift: hacked out narrow and square, its corners knocked round by tubs
    x0, y0, w, dh = DRIFT
    line = spread([(-w, -0.10), (-w, dh), (w, dh), (w, -0.10)], 100)
    xs = x0 - np.concatenate([[0.0], np.linspace(0.03, 1.06, 26)])
    B = np.stack([np.broadcast_to(xs[:, None], (len(xs), len(line))), y0 + np.broadcast_to(line[:, 0], (len(xs), len(line))), np.broadcast_to(line[:, 1], (len(xs), len(line)))], -1)
    n = unit(np.stack([0 * line[:, 0], np.sign(line[:, 0]) * (np.abs(line[:, 0]) > w - 1e-6), 1.0 * (line[:, 1] > dh - 1e-6)], 1) + 1e-6)
    k = np.clip((x0 - xs) / 0.12, 0, 1)[:, None]
    d = np.maximum(hewn(B, 90) + 0.03 + 0.05 * f_(B, 0.6, 91, 3), 0.0) * k
    parts.append(sheet(B + n[None] * d[..., None] + ragged(B[:1]) * (1 - k)[..., None], lambda c: np.stack([0 * c[:, 0], y0 - c[:, 1], 1.0 - c[:, 2]], 1), kind=1.75, wet=0.45, mud=np.clip(sm(0.7, 0.05, B[..., 2] + 0.2 * f_(B, 0.4, 92, 3)), 0, 1), cav=hollow(-d),
                       uv0=np.stack([B[..., 0] + B[..., 1], -B[..., 2]], -1), smooth=40))
    # behind the office's front: dark rock round garage's room
    x0, y0, y1, h = FRONT
    for (o, u, v), face in ((((x0, y0, -0.06), (5.3, 0, 0), (0, y1 - y0, 0)), (0, 0, 1)), (((x0, y0, h), (5.3, 0, 0), (0, y1 - y0, 0)), (0, 0, -1)), (((x0, y0, -0.06), (5.3, 0, 0), (0, 0, h + 0.06)), (0, -1, 0)),
                            (((x0, y1, -0.06), (5.3, 0, 0), (0, 0, h + 0.06)), (0, 1, 0)), (((x0 + 5.3, y0, -0.06), (0, y1 - y0, 0), (0, 0, h + 0.06)), (-1, 0, 0))):
        a, b = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 1, 14), indexing="ij")
        Q = np.array(o) + a[..., None] * np.array(u) + b[..., None] * np.array(v)
        Q = Q - np.array(face) * (0.06 + 0.05 * f_(Q, 1.0, 241, 3))[..., None]
        parts.append(sheet(Q, lambda c, face=face: np.tile(np.array(face, float), (len(c), 1)), kind=1.0, wet=0.5, mud=0.4, cav=0.5))
    k = kit_part("yard")
    if k is not None:
        parts.append(k)
    print("   triangles: %s" % [(p["mat"], len(p["T"])) for p in parts])
    H.write("SM_Under24_Yard", parts)


def kit_part(obj):
    f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit24_%s.npz" % obj)
    if not os.path.exists(f):
        print("   no %s yet: run Kit first" % f)
        return None
    d = np.load(f, allow_pickle=False)
    return dict(V=d["V"], T=d["T"], N=d["N"], uv=[d["uv"], 0 * d["uv"], 0 * d["uv"]], mat=str(d["mat"]))


# ------------------------------------------------------------------ timber and iron (millimetres, Blender's frame: y the other way round)
def low(x, y, z):
    """A place in Unreal's metres as Blender's millimetres."""
    return np.array([x * 1000.0, -y * 1000.0, z * 1000.0])


def turned(a, b):
    """The turn that lays a piece, long along x, from a to b."""
    x = unit(np.asarray(b, float) - np.asarray(a, float))
    u = np.array([0, 0, 1.0]) if abs(x[2]) < 0.9 else np.array([0, 1.0, 0])
    y = unit(np.cross(u, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def round_wood(part, L, r0, seed, taper=0.06, n=14, seg=18, ends=(True, True)):
    """A pit prop: a trunk with its bark off, a little bent, long along x round its seat."""
    m = G.Mesh()
    m.seat = V3(20000 + 4000 * seed, 0, 0)
    r = rng(seed)
    t = np.linspace(-L / 2, L / 2, seg + 1)
    path = np.stack([t, 9 * np.sin(t / L * 2.2 + r.uniform(0, 6)), 7 * np.sin(t / L * 3.1 + r.uniform(0, 6))], 1) + m.seat
    m.tube(part, path, r0 * (1 + taper * t / L + 0.035 * np.sin(t / 170.0 + seed)), n=n, caps=True, obj="_lib", smooth=50)
    return m


def squared(part, size, seed, n=22):
    """A squared timber, long along x: its edges knocked and rotten, its faces not quite flat."""
    m = G.Mesh()
    m.seat = V3(20000 + 4000 * seed, 0, 0)

    def bend(P):
        k = 0.026 * size[1]
        w = lambda c, i: fbm(np.asarray(P, F).reshape(-1, 3), c, seed + i, 3).reshape(P.shape[:-1])      # noqa: E731
        return P + np.stack([0 * P[..., 0], k * w(700, 0) + 0.5 * k * w(130, 1), k * w(700, 2) + 0.5 * k * w(130, 3)], -1)
    m.box(part, m.seat, size, r=0.07 * min(size[1:]), seg=2, n=(n, 3, 3), deform=bend, obj="_lib", smooth=50)
    return m


def splinters(m, at, M, r0, seed, obj, k=13, long=(90, 330)):
    """Where a timber broke: fibres of all lengths round the end, which looks along M's x."""
    r = rng(seed)
    for i in range(k):
        a, q = r.uniform(0, TAU), math.sqrt(r.uniform(0, 1)) * r0 * 0.86
        L, w = r.uniform(*long) * (1.1 - 0.5 * q / r0), r.uniform(0.10, 0.24) * r0
        b = np.array([-60.0, q * math.cos(a), q * math.sin(a)])
        e = b + [60 + L, r.normal(0, 0.10) * L, r.normal(0, 0.10) * L]
        path = np.stack([b + (e - b) * t for t in (0, 0.35, 0.7, 1.0)])
        m.tube("split", path @ M.T + at, np.array([w, w * 0.85, w * 0.5, 2.0]), n=5, caps=True, obj=obj, smooth=30)


def grain(A):
    """The place in the piece itself, x along it, mm. A tube only knows how far along, the angle and the radius: laid like that the grain would run round the log and not along it."""
    l = np.where(A.on("post")[:, None], A.l[:, [2, 0, 1]], A.l)      # a post is a box that stands
    return np.where(A.on("prop", "leg", "split", "rod")[:, None], np.stack([l[:, 0], l[:, 2] * np.cos(l[:, 1]), l[:, 2] * np.sin(l[:, 1])], -1), l).astype(F)


def wood(A, wet=0.5, mud=0.3):
    """Pit timber: black brown, slimy, white mould in places, checks along the grain."""
    p, l = A.p, grain(A)
    n1, n2, n3 = fbm(p, 420, 1, 4), fbm(p, 60, 2, 4), fbm(p, 7, 3, 4)
    w = A.on("prop", "cap", "beam", "plank", "split", "collar", "leg", "sleeper", "post")
    g = fbm(l * V3(0.045, 1, 1).astype(F) + V3(0, 0, 0).astype(F), 9.0, 4, 5, 0.6)
    g2 = fbm(l * V3(0.02, 1, 1).astype(F), 26.0, 5, 3)
    A.lay(w * 1.0, np.array([0.030, 0.0215, 0.0145], F) * np.clip(1 + 0.55 * g + 0.3 * n1 + 0.2 * n3, 0.2, 2)[:, None], 0.70)
    A.lay(w * sm(0.05, 0.6, n1 + 0.5 * g) * 0.55, np.array([0.062, 0.044, 0.029], F) * (1 + 0.25 * n2)[:, None], 0.80)      # where the skin came off
    A.lay(w * sm(0.045, 0.012, np.abs(g2)) * sm(0.0, 0.35, n1 + 0.4 * n2) * 0.95, (0.005, 0.004, 0.003), 0.95)
    A.h += w * (1.1 * g + 0.5 * n2 + 0.15 * n3 - 5.0 * sm(0.045, 0.012, np.abs(g2)) * sm(0.0, 0.35, n1 + 0.4 * n2))
    A.lay(A.on("split") * 0.8, np.array([0.088, 0.062, 0.038], F) * (1 + 0.4 * g)[:, None], 0.86)
    A.lay(w * sm(0.40, 0.62, fbm(p, 130, 9, 5, 0.6)) * 0.55, np.array([0.150, 0.148, 0.130], F) * (1 + 0.2 * n3)[:, None], 0.95)      # mould
    A.lay(w * sm(0.25, 0.6, fbm(p, 210, 10, 4)) * 0.4, (0.022, 0.026, 0.013), 0.45)                                              # slime
    fe = A.on("rail", "rod", "strap", "bolt")
    A.lay(fe * 1.0, np.array([0.046, 0.026, 0.017], F) * (1 + 0.4 * n2 + 0.35 * n3)[:, None], 0.86, 0.15)
    A.lay(fe * sm(-0.1, 0.4, n1 + 0.7 * n2) * 0.85, np.array([0.100, 0.043, 0.018], F) * (1 + 0.45 * n2 + 0.3 * n3)[:, None], 0.94, 0.0)
    A.h += fe * (0.5 * n2 + 0.35 * n3 + 0.9 * sm(0.1, 0.5, n2))
    A.lay(sm(0.62, 0.25, A.ao) * 0.7, (0.012, 0.010, 0.008), 0.95, 0.0)
    m_ = sm(0.05, 0.6, n1 + 0.6 * n2 + 0.5 * (0.6 - A.ao)) * mud * (0.5 + 0.8 * np.clip(A.n[:, 2], 0, 1))
    A.lay(m_, np.array(MUD, F) * 1.1 * (1 + 0.3 * n2 + 0.15 * n3)[:, None], 0.84, 0.0)
    A.r += (0.38 + 0.1 * n2 - A.r) * sm(-0.1, 0.5, fbm(p, 300, 12, 3)) * wet * w * 0.5
    A.c *= np.where(w[:, None], np.array([0.46, 0.49, 0.54], F), F(0.8))
    A.r = np.where(w, np.clip(0.72 + 0.35 * (A.r - 0.65), 0.58, 0.85), A.r)
    A.ao = A.ao * np.where(w, 0.45, 0.8)


RAIL = [(-34, 0), (34, 0), (34, 7), (7, 14), (6, 40), (19, 45), (19, 60), (13, 64), (-13, 64), (-19, 60), (-19, 45), (-6, 40), (-7, 14), (-34, 7), (-34, 0)]


def rail(m, a, b, obj, n=16, wob=4.0, seed=1):
    a, b = np.asarray(a, float), np.asarray(b, float)
    x = unit(b - a)
    y = np.cross([0, 0, 1.0], x)
    t = np.linspace(0, 1, n + 1)
    P = np.asarray(RAIL, float)
    c = a[None] + (b - a)[None] * t[:, None] + y[None] * (wob * np.sin(t * 9 + seed))[:, None] + np.array([0, 0, 1.0])[None] * (0.5 * wob * np.sin(t * 6 + 2 * seed))[:, None]
    Q = c[:, None] + P[None, :, :1] * y + P[None, :, 1:] * np.array([0, 0, 1.0])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = np.linalg.norm(b - a)
    U, W = np.meshgrid(t * L, s, indexing="ij")
    m.grid("rail", Q, np.stack([U, W], -1), None, flip=False, obj=obj, smooth=35)


def outwards(m, k0):
    """Turns the islands since k0 round where they look inwards: seen from the middle of each closed piece."""
    for i in m.isl[k0:]:
        P = i["P"]
        c = P.reshape(-1, 3).mean(0)
        x = unit(np.linalg.svd((P.reshape(-1, 3) - c)[::7], full_matrices=False)[2][0])
        q = P.mean(1) - c
        q = q - (q @ x)[:, None] * x
        if (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * q).sum() < 0:
            i["P"], i["UV"], i["L"] = P[:, ::-1], i["UV"][:, ::-1] * [-1, 1], i["L"][:, ::-1]


SETS_AT = (-9.30, -12.40, -13.93)                             # where timber sets stand; one more has come down at FALLEN


def kit():
    """Everything of wood and iron in the ginnel and in the yard, baked together: each kind of piece is made two or three times and set down again and again."""
    m = G.Mesh()
    props_ = [round_wood("prop", 2350.0, 76 + 5 * i, i + 1) for i in range(3)]
    caps = [squared("cap", (1900.0, 170.0, 150.0), 5), squared("cap", (1720.0, 215.0, 215.0), 6)]
    beams = [squared("beam", (3600.0, 300.0, 300.0), 8, 30), squared("beam", (2700.0, 260.0, 250.0), 9, 26)]
    planks = [squared("plank", (1700.0, 185.0, 32.0), 11), squared("plank", (1500.0, 160.0, 30.0), 12), squared("sleeper", (1150.0, 190.0, 110.0), 13, 12)]
    for q in props_ + caps + beams + planks:
        m += q
    r = rng(1894)

    def lay_(lib, a, b, obj, roll=0.0):
        """Sets a piece down so that its middle and its length lie from a to b; what is too long goes on into the wall."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        m.copies(lib, turned(a, b) @ rot((1, 0, 0), roll), 0.5 * (a + b), obj=obj)
    g = "ginnel"
    for k, y in enumerate(SETS_AT):
        z = float(tread(y - 0.08))
        h = 2.06 if k < 2 else 2.30
        w = 0.765 if k < 2 else 0.785
        for s_ in (-1, 1):
            lay_(props_[(k + (s_ > 0)) % 3], low(w * s_ * 1.01 + r.normal(0, 0.008), y + r.normal(0, 0.02), z + h - 2.35), low(w * s_ - 0.012 * s_ + r.normal(0, 0.008), y + r.normal(0, 0.02), z + h), g, r.uniform(0, 360))
        lay_(caps[0], low(-0.95, y + r.normal(0, 0.01), z + h + 0.07 + r.normal(0, 0.012)), low(0.95, y + r.normal(0, 0.01), z + h + 0.07 + r.normal(0, 0.012)), g, r.choice([0, 180]))
    # the set that came down: its cap lies across, one prop still stands, the other one is broken
    c, half, R = fallen()
    e = R @ np.array([0.86, 0, 0])
    lay_(caps[1], low(*(c - e)), low(*(c + e)), g, 7.0)
    y = FALLEN[0]
    z = float(tread(y - 0.08))
    lay_(props_[1], low(-0.775, y - 0.02, z - 0.72), low(-0.735, y - 0.03, z + 1.62), g, 40)
    lay_(props_[2], low(0.80, y - 0.10, z - 1.75), low(0.74, y - 0.14, z + 0.60), g, 110)
    splinters(m, low(0.74, y - 0.14, z + 0.60), turned(low(0.80, y - 0.10, z - 1.75), low(0.74, y - 0.14, z + 0.60)), 72, 31, g)
    a, b = low(0.63, y - 0.45, float(tread(y - 0.45)) + 0.09), low(0.70, y - 1.75, float(tread(y - 1.75)) + 0.09)
    M = turned(a, b)
    lay_(props_[0], a + (a - b) * 0.9, b + (b - a) * 0.0, g, 70) if False else None
    lib = round_wood("prop", 1250.0, 74, 17, seg=10)
    m += lib
    lay_(lib, a, b, g, 60)
    splinters(m, a, turned(b, a), 70, 32, g)
    # boards behind the props, where stone kept coming
    for y0, s_, n_ in ((-9.95, -1, 4), (-9.45, 1, 2), (-11.7, 1, 4), (-13.15, -1, 3)):
        for k in range(n_):
            q = y0 + r.normal(0, 0.05)
            zz = float(tread(q)) + 0.42 + 0.33 * k + r.normal(0, 0.03)
            t_ = r.normal(0, 0.05)
            lay_(planks[k % 2], low(s_ * 0.862, q + 0.80, zz + 0.80 * RISE / RUN * 0.92 + t_), low(s_ * 0.862, q - 0.80, zz - 0.80 * RISE / RUN * 0.92 - t_), g, 90 if s_ < 0 else 270)
    # the handrail, right hand going down: its third holder has come out of the wall and it hangs there
    x = 0.615
    ys = np.linspace(-6.75, -13.75, 57)
    off = np.exp(-((ys + 10.75) / 0.75) ** 2)
    zs = np.where(ys > -7.0, 0.93 + 0.0 * ys, tread(ys) + 0.93) - 0.17 * off
    path = np.stack([low(x - 0.10 * o, v, w) for v, w, o in zip(ys, zs, off)])
    path = G.spline(path, 226)                                       # in lengths: one long strip would decide how fine all the others can be
    for k in range(0, 225, 45):
        m.tube("rod", path[k:k + 46], 17.0, n=10, caps=k in (0, 180), obj=g, smooth=70)
    for k, v in enumerate((-7.10, -8.90, -10.75, -12.05, -13.55)):
        w = float(tread(v)) + 0.93
        if k == 2:
            q = low(x - 0.10, v, w - 0.17)
            m.tube("rod", np.stack([q + V3(0, 0, -12), q + V3(12, 4, -60), q + V3(55, 10, -96), q + V3(118, 16, -110)]), 9.0, n=7, obj=g, smooth=60)
            continue
        q = low(x, v, w)
        m.tube("rod", np.stack([q + V3(0, 0, -10), q + V3(4, 0, -58), q + V3(60, 0, -84), q + V3(250, 0, -90)]), 10.0, n=7, obj=g, smooth=60)
        m.box("strap", q + V3(172, 0, -88), (10, 78, 78), r=3, obj=g)
    # the yard: rails from the pit to the wall, what is left of the headgear
    o = "yard"
    for s_ in (-1, 1):
        k0 = len(m.isl)
        for a_, b_ in ((-4.62, -7.05), (-7.065, -9.49)):              # cut off where the stopping was built
            rail(m, low(a_, PIT[1] + 0.305 * s_, -0.022 + r.normal(0, 0.003)), low(b_, PIT[1] + 0.305 * s_ + r.normal(0, 0.006), -0.026 + r.normal(0, 0.003)), o, seed=s_ + 3)
        outwards(m, k0)
    for k in range(6):
        v = -4.95 - 0.78 * k + r.normal(0, 0.04)
        lay_(planks[2], low(v, PIT[1] - 0.58, -0.092 + r.normal(0, 0.008)), low(v + r.normal(0, 0.03), PIT[1] + 0.58, -0.092 + r.normal(0, 0.008)), o)
    px, py = PIT[:2]
    for k, (a_, b_, lib, w_) in enumerate((((px - 1.5, py - 1.2, 8.3), (px - 0.75, py - 0.45, 5.05), beams[0], 150), ((px + 1.7, py + 1.1, 8.6), (px + 1.05, py + 0.30, 5.55), beams[0], 150),
                                           ((px + 0.5, py - 2.1, 8.2), (px + 0.1, py - 0.7, 5.95), beams[1], 128), ((px - 2.2, py + 1.3, 7.9), (px - 0.2, py + 0.95, 6.35), beams[1], 128))):
        a_, b_ = low(*a_), low(*b_)
        L = (3600.0 if lib is beams[0] else 2700.0)
        a_ = b_ - unit(b_ - a_) * L
        lay_(lib, a_, b_, o, 90 * k + r.normal(0, 14))
        splinters(m, b_, turned(a_, b_), w_ * 1.02, 40 + k, o, k=22, long=(110, 560))
    parts = loose(m, wood, "Kit", 4096, 4096, 90.0)
    for q in (g, o):
        d = parts[q]
        np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit24_%s.npz" % q), V=d["V"], T=d["T"], N=d["N"], uv=d["uv"][0], mat="Kit")
        print("   %s: %d triangles" % (q, len(d["T"])))


# ------------------------------------------------------------------ the ginnel
BRICK = 2.70                                                         # metres once round garage's brick tile: twelve stretchers, thirty-six courses
END = -8.46                                                          # so far down the brick lining goes; then it is the bare rock


def lining(y, n=44, foot=0.30, grow=0.0):
    """The brick lining's section at y as points, and how far up each one lies on the bricks."""
    t = float(tread(y))
    w = 0.65 + grow
    up = np.linspace(t - foot, t + 1.70, n)
    a = np.linspace(math.pi, 0, 2 * n)[1:-1]
    P = np.concatenate([np.stack([np.full(n, -w), up], 1), np.stack([w * np.cos(a), t + 1.70 + w * np.sin(a)], 1), np.stack([np.full(n, w), up[::-1]], 1)])
    v = np.concatenate([up, t + 1.70 + np.minimum(math.pi - a, a) * 0.65, up[::-1]])
    v2 = np.concatenate([up, t + 1.70 + (math.pi - a) * 0.65, t + 1.70 + math.pi * 0.65 + (up[-1] - up[::-1])])
    return np.stack([P[:, 0], np.full(len(P), y), P[:, 1]], 1), np.where(True, v2, v)


def bore_line(y, n=130, foot=0.22):
    """The rock's section at y, from the left foot over the crown to the right one, with the way out of it."""
    w, sp, c = (float(v) for v in bore(y))
    t = float(tread(y))
    m = int(n * 0.31)
    a = np.linspace(math.pi, 0, n - 2 * m + 2)[1:-1]
    P = np.concatenate([np.stack([np.full(m, -w), np.linspace(t - foot, sp, m)], 1), np.stack([w * np.cos(a), sp + (c - sp) * np.sin(a)], 1), np.stack([np.full(m, w), np.linspace(sp, t - foot, m)], 1)])
    N = np.concatenate([np.tile([-1.0, 0], (m, 1)), np.stack([np.cos(a) * 0.75, np.sin(a)], 1), np.tile([1.0, 0], (m, 1))])
    N /= np.linalg.norm(N, axis=1)[:, None]
    return P, N


def ginnel():
    parts = []
    round_ = lambda c: np.stack([-c[:, 0], 0 * c[:, 0], tread(c[:, 1]) + 1.3 - c[:, 2]], 1)      # noqa: E731
    front = lambda c: np.tile([0, 1.0, 0], (len(c), 1))      # noqa: E731
    F0 = -0.04                                                       # the gables' faces lie a little behind the house fronts beside them
    # the lining: walls and vault
    ys = np.concatenate([[F0 + 0.0, F0 - 0.012], np.arange(F0 - 0.05, END, -0.05), [END]])
    L = [lining(y) for y in ys]
    P, v = np.stack([q[0] for q in L]), np.stack([q[1] for q in L])
    out = np.stack([P[..., 0], 0 * P[..., 0], np.clip(P[..., 2] - (tread(P[..., 1]) + 1.70), 0, None)], -1)
    out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-6)
    d = 0.014 * f_(P, 1.1, 301, 3) + 0.004 * f_(P, 0.12, 302, 3) + 0.012 * sm(0.30, 0.50, f_(P, 0.33, 303, 3))      # it bulges, and here and there the frost has taken the faces off
    d[0] += 0.014                                                    # the corner is worn round
    parts.append(sheet(P + out * d[..., None], round_, mat="Brick", uv0=np.stack([-P[..., 1] / BRICK, v / BRICK], -1), smooth=50))
    a, b = lining(END)[0], lining(END, grow=0.24)[0]
    b[:, 2] = np.where(np.abs(b[:, 0]) > 0.88, a[:, 2], b[:, 2])
    k = np.linspace(0, 1, 5)[:, None, None]
    Q = a[None] * (1 - k) + b[None] * k
    parts.append(sheet(Q, lambda c: np.tile([0, -1.0, 0], (len(c), 1)), mat="Brick", uv0=np.stack([Q[..., 0] / BRICK, Q[..., 2] / BRICK], -1)))
    # the gables' faces with the arch between them
    door = spread(np.concatenate([[(-0.65, -0.5)], arch(0.0, 40)[1:-1][:, [0, 2]], [(0.65, -0.5)]]), 170)
    rect = spread([(-1.6, -0.5), (-1.6, 6.6), (1.6, 6.6), (1.6, -0.5)], 170)
    k = np.linspace(0, 1, 70)[:, None, None] ** 1.25
    Q = door[None] * (1 - k) + rect[None] * k
    P = np.stack([Q[..., 0], np.full(Q.shape[:2], F0), Q[..., 1]], -1)
    P[..., 1] += 0.012 * f_(P, 1.6, 305, 3) * sm(0, 0.15, k[..., 0]) - 0.014 * (k[..., 0] < 1e-6)
    parts.append(sheet(P, front, mat="Brick", uv0=np.stack([(Q[..., 0] + 5) / BRICK, Q[..., 1] / BRICK], -1), smooth=50))
    t = np.linspace(-0.12, math.pi + 0.12, 90)                       # two rings of bricks on end over the mouth
    for q, y in ((0, F0 + 0.010), (1, F0 + 0.006)):
        e = np.linspace(0.652 + 0.114 * q, 0.764 + 0.114 * q, 5)
        R_, T_ = np.meshgrid(e, t, indexing="ij")
        P = np.stack([R_ * np.cos(T_), np.full(R_.shape, y), 1.70 + R_ * np.sin(T_)], -1)
        P[..., 1] += 0.004 * f_(P, 0.09, 307, 2)
        parts.append(sheet(P, front, mat="Brick", uv0=np.stack([(R_ - 0.652 - 0.114 * q + 0.225 * (3 + q)) / BRICK, 0.68 * T_ / BRICK + 0.011], -1), smooth=50))
    for s_ in (-1, 1):                                               # their sides, and what lies on top of them
        Y, Z = np.meshgrid(np.linspace(F0, -3.2, 24), np.linspace(-0.5, 6.62, 48))
        P = np.stack([np.full(Y.shape, 1.6 * s_), Y, Z], -1)
        parts.append(sheet(P, lambda c, s_=s_: np.tile([1.0 * s_, 0, 0], (len(c), 1)), mat="Brick", uv0=np.stack([Y / BRICK, Z / BRICK], -1)))
    X, Y = np.meshgrid(np.linspace(-1.66, 1.66, 34), np.linspace(0.02, -3.2, 34))
    P = np.stack([X, Y, 0 * X], -1)
    P[..., 2] = 6.52 + 0.30 * f_(P, 0.9, 309, 3) + 0.10 * f_(P, 0.25, 310, 3) + 0.35 * sm(0.0, -1.8, Y)
    P[..., 2] = np.where((np.abs(X) > 1.61) | (Y > F0), 6.45, P[..., 2])
    top = sheet(P, lambda c: np.tile([0, 0, 1.0], (len(c), 1)), mat="Ground", kind=1.0, wet=0.3, cav=0.8)
    top["uv"][2] = top["uv"][2] + [0, 0.35]
    parts.append(top)
    # rock from the end of the bricks down to the yard
    ys = np.concatenate([np.arange(-7.80, -14.0, -0.032), [-14.03]])
    q = [bore_line(y) for y in ys]
    B = np.stack([np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1) for (p, _), y in zip(q, ys)])
    N = np.stack([np.stack([n[:, 0], 0 * n[:, 0], n[:, 1]], 1) for _, n in q])
    h = B[..., 2] - tread(B[..., 1])
    crown = sm(1.7, 2.25, h)
    n1, n2 = f_(B, 1.5, 315, 3), f_(B, 0.33, 316, 4)
    by_men = np.clip(sm(-0.25, 0.25, n1 + 0.35 * sm(1.6, 0.6, h)) * (1 - 0.8 * crown), 0, 1)

    def broken(B):
        """The beds and their blocks. The rows of this sheet go down with the steps and cut across the beds: an edge has to be as wide as the rows are apart, or it comes out as a saw."""
        up = B + [0, 0, 4.6]
        lay_, i = bed(up[..., 2])
        q = np.stack([B[..., 1] + 0.08 * f_(B, 0.4, 312, 3) + 3.0 * (B[..., 0] > 0), i * 7.7, 0 * lay_], -1).reshape(-1, 3).astype(F)
        return ((G.cells(q, 0.55, 313)[2] % 1.0).reshape(lay_.shape) - 0.5) * 0.07 - 0.38 * lay_, hewn(up, 80)
    k = [broken(B + o) for o in np.array([(0, 0, 0), (0, 0.022, 0.022), (0, -0.022, -0.022), (0, 0.022, -0.022), (0, -0.022, 0.022), (0, 0, 0.034), (0, 0, -0.034)])]
    wild, cut = np.mean([v[0] for v in k], 0), np.mean([v[1] for v in k], 0)
    d = (0.055 + 0.045 * n1 + wild + 0.022 * n2) * (1 - by_men) + (0.02 + cut) * by_men
    d += crown * (0.05 + 0.07 * np.clip(n1, 0, 1)) + 0.22 * np.exp(-((B[..., 1] - FALLEN[0]) / 0.62) ** 2) * sm(1.2, 2.1, h)      # where the set gave way the roof has come down after it
    d = np.maximum(d, -0.015) * sm(-14.02, -13.80, B[..., 1])
    wet = np.clip(0.42 + 0.6 * f_(B * [1, 1, 0.15], 0.8, 317, 4) + 0.25 * crown, 0.1, 1)
    mud = np.clip(0.9 * sm(0.42, 0.04, h + 0.16 * n2) + 0.40 * sm(1.6, 0.3, h) * sm(-0.1, 0.5, n1), 0, 1)
    parts.append(sheet(B + N * d[..., None], round_, mat="RockUp", kind=1.0 + by_men, wet=wet, mud=mud, cav=hollow(-d, 2, 0.08), uv0=np.stack([B[..., 1], -B[..., 2]], -1), smooth=42))
    a = np.stack([B[-1][:, 0], np.full(B.shape[1], -13.975), B[-1][:, 2]], 1)
    b = spread([(-1.2, -4.85), (-1.2, -1.68), (1.2, -1.68), (1.2, -4.85)], len(a) - 1)
    b = np.stack([b[:, 0], np.full(len(b), -13.975), b[:, 1]], 1)
    k = np.linspace(-0.03, 1, 12)[:, None, None]
    Q = a[None] * (1 - k) + b[None] * k
    Q[..., 1] += 0.012 * f_(Q, 0.4, 318, 3)
    parts.append(sheet(Q, lambda c: np.tile([0, -1.0, 0], (len(c), 1)), mat="RockUp", kind=1.6, wet=0.5, mud=0.2, cav=0.7))
    # the flat part: setts, dished along the middle, mud in from the street
    X, Y = np.meshgrid(np.linspace(-0.70, 0.70, 34), np.concatenate([np.arange(0.20, -6.93, -0.042), [-6.965]]))
    P = np.stack([X, Y, 0 * X], -1)
    n1, n2 = f_(P, 1.3, 321, 3), f_(P, 0.3, 322, 4)
    way = np.exp(-(X / 0.24) ** 2)
    edge = sm(0.42, 0.66, np.abs(X) + 0.06 * n2)
    P[..., 2] = -0.002 - 0.016 * way + 0.008 * n1 + 0.006 * n2 + 0.035 * edge
    parts.append(sheet(P, lambda c: np.tile([0, 0, 1.0], (len(c), 1)), mat="RockUp", kind=3.0, wet=0.65, mud=np.clip(0.60 + 0.4 * n1 + 0.3 * n2 + 0.45 * edge + 0.35 * sm(-1.6, 0.1, Y) - 0.18 * way, 0, 1),
                       pool=np.clip(0.55 * way * sm(-0.1, 0.35, n1) + 0.35 * sm(0.2, 0.5, -n2) * way, 0, 1), cav=0.9, keep=lambda c: (np.abs(c[:, 0]) < 0.655) | (c[:, 1] < F0), smooth=55))
    # the steps
    xs = np.linspace(-0.90, 0.90, 46)
    rows, up = [], []
    r = rng(24)
    rows.append(np.stack([xs, np.full(len(xs), -6.95), np.full(len(xs), -0.002)], 1))
    up.append(1.0)
    for j in range(STEPS):
        ye, zt, zb = -7.0 - RUN * j, -j * RISE, -(j + 1) * RISE
        mid, amp = r.normal(0.02, 0.07), r.uniform(0.016, 0.030)
        w = np.exp(-((xs - mid) / 0.25) ** 2)
        w0 = np.exp(-((xs - r.normal(0.02, 0.07)) / 0.25) ** 2) if j else w * 0.5
        e = np.stack([xs, np.full(len(xs), ye), np.full(len(xs), zt)], 1)
        chip = 0.010 * np.clip(f_(e, 0.10, 331, 3) + 0.2, 0, 1) + 0.030 * sm(0.42, 0.6, f_(e, 0.22, 332, 3))
        tilt = r.normal(0, 0.004) * xs / 0.8
        for dy, z, k, f in ((0.050, zt, 0.55, 1.0), (0.020, zt - 0.003, 0.95, 1.0), (0.004, zt - 0.011, 1.0, 0.7), (0.000, zt - 0.026, 1.0, 0.2), (0.003, zt - 0.075, 0.5, 0.1), (0.010, zb + 0.035, 0.1, 0.1),
                            (0.012, zb + 0.004, 0.0, 0.6), (-0.022, zb, 0.15, 1.0), (-0.085, zb, 0.35, 1.0), (-0.150, zb, 0.5, 1.0), (-0.205, zb, 0.55, 1.0)):
            if j == STEPS - 1 and dy < -0.03:
                k = 0.1
            above = dy >= 0.0 and z > zb + 0.05
            y = ye + dy + (chip + 0.014 * w * amp / 0.022) * (above and dy < 0.03)
            z = z - (amp * w * k if not above else amp * w * k) - chip * 0.5 * (above and dy < 0.03) + tilt * (f > 0.5)
            q = np.stack([xs, np.broadcast_to(y, xs.shape), np.broadcast_to(z, xs.shape)], 1)
            q[:, 2] += 0.0035 * f_(q, 0.16, 333, 3) * (f > 0.5)
            q[:, 1] += 0.004 * f_(q, 0.12, 334, 3)
            rows.append(q)
            up.append(f)
    rows.append(np.stack([xs, np.full(len(xs), -14.10), np.full(len(xs), -4.603)], 1))
    up.append(1.0)
    P, up = np.array(rows), np.array(up)[:, None]
    n1, n2 = f_(P, 0.8, 335, 3), f_(P, 0.2, 336, 4)
    way = np.exp(-(P[..., 0] / 0.28) ** 2)
    parts.append(sheet(P, lambda c: np.tile([0, -0.55, 1.0], (len(c), 1)), mat="RockUp", kind=2.0, wet=np.clip(0.60 + 0.4 * n1, 0, 1), mud=np.clip((0.40 + 0.35 * n1 + 0.3 * n2 + 0.6 * sm(0.35, 0.75, np.abs(P[..., 0])) - 0.15 * way) * (0.35 + 0.65 * up), 0, 1),
                       pool=np.clip(0.40 * way * (up > 0.9) * sm(-0.2, 0.3, n1), 0, 1), worn=np.broadcast_to(0.55 + 0.40 * up, P.shape[:2]), cav=np.broadcast_to(0.45 + 0.5 * up, P.shape[:2]), smooth=38))
    k = kit_part("ginnel")
    if k is not None:
        parts.append(k)
    print("   triangles: %s" % [(p["mat"], len(p["T"])) for p in parts])
    H.write("SM_Under24_Ginnel", parts)


# ------------------------------------------------------------------ the pit top and the tub (millimetres, Blender's frame)
def pit_top():
    """A collar of old timber round the shaft, boarded over by order of 1893, and what is left of the headgear's four legs."""
    m = G.Mesh()
    o = "SM_Under24_PitTop"
    r = rng(32)
    collar = [squared("collar", (3200.0, 250.0, 186.0), 41 + i, 26) for i in range(2)]
    plank = [squared("plank", (3080.0, w, 68.0), 51 + i, 26) for i, w in enumerate((292.0, 262.0, 236.0))]
    batten = squared("plank", (2860.0, 196.0, 52.0), 61, 24)
    lining = squared("sleeper", (2760.0, 188.0, 40.0), 66, 20)
    for q in collar + plank + [batten, lining]:
        m += q

    def put(lib, c, along, obj=o, roll=0.0, tilt=0.0, yaw=0.0):
        M = {"x": np.eye(3), "y": rot((0, 0, 1), 90)}[along]
        m.copies(lib, rot((0, 0, 1), yaw) @ M @ rot((0, 1, 0), tilt) @ rot((1, 0, 0), roll), np.asarray(c, float), obj=obj)
    for lvl in range(2):                                             # two courses, their ends crossing at the corners like a log hut's
        z = 95.0 + 190.0 * lvl
        for s_ in (-1, 1):
            a, b = (("x", (0, 1475.0 * s_, z)), ("y", (1475.0 * s_, 0, z - 8))) if lvl == 0 else (("y", (1475.0 * s_, 0, z)), ("x", (0, 1475.0 * s_, z + 6)))
            put(collar[(lvl + (s_ > 0)) % 2], np.array(a[1]) + r.normal(0, 5, 3) * [1, 1, 0.3], a[0], roll=180 * int(r.integers(0, 2)), yaw=r.normal(0, 0.25))
            q = squared("collar", (2700.0, 250.0, 178.0), 71 + 2 * lvl + (s_ > 0), 22)
            m += q
            put(q, np.array(b[1]) + r.normal(0, 4, 3) * [1, 1, 0.3], b[0], yaw=r.normal(0, 0.25))
    y, k = -1530.0, 0
    lie = [0, 2, 1, 0, 1, 2, 0, 1, 2, 0, 1, 0]
    while y < 1330 and k < len(lie):
        w = (292.0, 262.0, 236.0)[lie[k]]
        y += w / 2
        t = 380.0 + 34.0 + r.normal(0, 3)
        if k == 4:                                                   # one has slipped, its end lies on the next
            put(plank[lie[k]], (118.0, y + 6, t + 10), "x", tilt=-0.45, yaw=1.5)
        else:
            put(plank[lie[k]], (r.normal(0, 26), y, t), "x", roll=180 * int(r.integers(0, 2)) + r.normal(0, 0.6), yaw=r.normal(0, 0.28), tilt=r.normal(0, 0.12))
        y += w / 2 + r.uniform(18, 58)
        k += 1
    for x, yw in ((-890.0, 1.4), (930.0, -2.1)):
        put(batten, (x, 10, 380 + 68 + 27), "y", yaw=yw, tilt=0.2)
    for z in (300.0, 100.0, -95.0, -290.0, -485.0, -680.0, -875.0):   # a metre of the shaft's boards under it
        for s_ in (-1, 1):
            put(lining, (0, 1345.0 * s_, z), "x", roll=90)
            put(lining, (1345.0 * s_, 0, z + 8), "y", roll=90)
    X, Y = np.meshgrid(np.linspace(-1420, 1420, 3), np.linspace(-1420, 1420, 3), indexing="ij")
    m.grid("black", np.stack([X, Y, 0 * X - 990.0], -1), np.stack([X, Y], -1) * 0.05, None, obj=o, dens=0.05)
    for i, (sx, sy, h) in enumerate(((-1, -1, 980.0), (1, -1, 760.0), (1, 1, 1080.0), (-1, 1, 690.0))):      # the legs, sawn off in a hurry
        L = G.Mesh()
        L.seat = V3(0, 0, 0)

        def lean(P, sx=sx, sy=sy, h=h, i=i):
            z = P[..., 2]
            top = np.where(z > h * 0.93, (P[..., 0] - 1428 * sx) * 0.10 * (-1) ** i + (P[..., 1] - 1428 * sy) * 0.05, 0)
            w = lambda c, j: fbm(np.asarray(P, F).reshape(-1, 3), c, 80 + 5 * i + j, 3).reshape(P.shape[:-1])      # noqa: E731
            return P + np.stack([-0.085 * sx * z + 7 * w(500, 0) + 3 * w(110, 1), -0.085 * sy * z + 7 * w(500, 2) + 3 * w(110, 3), top], -1)
        m.box("leg", (1428.0 * sx, 1428.0 * sy, h / 2 - 20), (272, 266, h + 40), r=16, seg=2, n=(3, 3, 14), deform=lean, obj=o, skip=("-z",), smooth=50)
        for zz in (h * 0.42,):
            q = V3(1428 * sx * (1 - 0.0) - 0.085 * sx * zz, 1428 * sy - 0.085 * sy * zz, zz)
            m.box("strap", q, (292, 286, 58), r=4, n=(3, 3, 1), obj=o)
            for u in (-1, 1):
                m.lathe("bolt", [(0.1, 0), (17, 0), (17, 9), (8, 14), (0.1, 15)][::-1], n=6, M=rot((0, 1, 0), 90 * sx), at=q + V3(146 * sx, 62 * u, 0), obj=o, smooth=40)
    lib = G.Mesh()                                                    # nails in the boards
    lib.seat = V3(0, 9000, 0)
    lib.lathe("bolt", [(0.1, 4.5), (6, 3.6), (9.5, 0.5), (9.5, -3)], n=7, at=lib.seat, obj="_lib", smooth=60)
    m += lib
    for x in (-1440, -890, 930, 1440):
        for v in np.arange(-1450, 1300, 142.0):
            m.copies(lib, rot((0, 0, 1), r.uniform(0, 90)), (x + r.normal(0, 22), v + r.normal(0, 16), (449.0 if abs(x) > 1000 else 501.0) + r.normal(0, 1.2)), obj=o)

    def paint(A):
        wood(A, 0.7, 0.75)
        l = A.l
        end = A.on("leg") * (A.n[:, 2] > 0.75)                       # the saw's work: rings, and the saw's own lines across them
        q = np.hypot(A.p[:, 0] - 1428 * np.sign(A.p[:, 0]) * 0.93 + 40, A.p[:, 1] - 1428 * np.sign(A.p[:, 1]) * 0.93 - 30)
        rings = np.sin((q + 6 * fbm(A.p, 60, 91, 3)) / 1.5)
        A.lay(end * 1.0, np.array([0.066, 0.048, 0.032], F) * (1 + 0.30 * rings + 0.3 * fbm(A.p, 40, 92, 4))[:, None], 0.86)
        A.h += end * (0.5 * rings + 0.9 * np.sin(A.p[:, 0] / 2.3 + 0.8 * A.p[:, 1] / 9.0))
        A.lay(A.on("black") * 1.0, (0.0012, 0.0011, 0.0010), 1.0, 0.0)
        deep = sm(330.0, -500.0, A.p[:, 2]) * A.on("sleeper")
        A.c *= (1 - 0.92 * deep)[:, None]                            # no lamp gets far down there
        A.ao = np.where(A.on("black"), 0.05, A.ao * (1 - 0.7 * deep))
        up = sm(0.6, 0.9, A.n[:, 2]) * (A.p[:, 2] > 360) * A.on("plank")
        n1, n2 = fbm(A.p, 330, 93, 4), fbm(A.p, 45, 94, 4)
        A.lay(up * sm(-0.05, 0.45, n1 + 0.4 * n2) * 0.85, np.array(MUD, F) * 1.15 * (1 + 0.3 * n2)[:, None], 0.80, 0.0)
        A.h += up * sm(-0.05, 0.45, n1 + 0.4 * n2) * (1.5 + 1.5 * n2)
    d = loose(m, paint, "Pit", 4096, 4096, 120.0)[o]
    H.write(o, [d])


def tub():
    """An ore tub: riveted plates on a wooden frame, four small wheels for a track of 0.61 m, rusted through in places, half full of mud."""
    m = G.Mesh()
    o = "SM_Under24_Tub"

    def loop(hx, hy, rr, z, n=9):
        """A rectangle with round corners, once round."""
        c = []
        for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            a = np.linspace(0, math.pi / 2, n) + k * math.pi / 2
            c.append(np.stack([sx * (hx - rr) + rr * np.cos(a), sy * (hy - rr) + rr * np.sin(a)], 1))
        q = np.concatenate(c + [c[0][:1]])
        e = [q[0]]
        for a, b in zip(q[:-1], q[1:]):                              # points along the straight sides too
            k = max(1, int(np.linalg.norm(b - a) / 42))
            e += [a + (b - a) * i / k for i in range(1, k + 1)]
        e = np.array(e)
        return np.column_stack([e, np.full(len(e), z)])
    lv = [(300, 0.0, 0), (306, 0.02, 0), (360, 0.10, 0), (440, 0.25, 0), (520, 0.38, 0), (600, 0.51, 0), (680, 0.64, 0), (760, 0.77, 0), (840, 0.89, 0), (893, 0.98, 0), (895, 0.98, 9), (945, 1.0, 9), (950, 1.0, 5),
          (950, 1.0, -7), (945, 1.0, -9), (893, 0.98, -9), (800, 0.84, -9), (700, 0.68, -9), (600, 0.51, -9), (500, 0.35, -9)]      # height, how far the slope is up, plate outside or inside
    n = len(loop(700, 400, 70, 0))
    P = []
    for z, k, t in lv:
        hx, hy = 620 + 80 * k + t, 270 + 130 * k + t
        q = loop(700, 400, 70, z)
        P.append(np.column_stack([q[:, 0] * hx / 700, q[:, 1] * hy / 400, q[:, 2]]))
    P = np.array(P)
    Q = P.astype(F).reshape(-1, 3) * V3(1, 1, 1).astype(F)
    dent = (9.0 * fbm(Q, 330, 5, 3) + 3.0 * fbm(Q, 90, 6, 3)).reshape(P.shape[:2]) - 16 * np.exp(-(((P[..., 0] - 250) / 170) ** 2 + ((P[..., 2] - 640) / 120) ** 2)) * (P[..., 1] > 0)
    P[..., :2] += unit(P[..., :2] / [700, 400]) * dent[..., None]
    P[:, -1] = P[:, 0]
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[9], axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 5], axis=0), axis=1))])
    cut = [0, 29, 58, n - 1] if n > 60 else [0, n // 2, n - 1]
    k0 = len(m.isl)
    for a, b in zip(cut[:-1], cut[1:]):
        U, W = np.meshgrid(v, s_[a:b + 1], indexing="ij")
        for i, j, name in ((0, 14, "plate"), (13, len(lv), "within")):
            m.grid(name, P[i:j, a:b + 1], np.stack([W[i:j], U[i:j]], -1), None, flip=False, obj=o, smooth=40)
    for i in m.isl[k0:]:                                             # plates look out, their insides look in
        q = i["P"]
        nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        side = (nn * (q.mean(1) * [1, 1, 0])).sum()
        if (side < 0) == (i["part"] == "plate"):
            i["P"], i["UV"], i["L"] = q[:, ::-1], i["UV"][:, ::-1] * [-1, 1], i["L"][:, ::-1]
    lib = G.Mesh()
    lib.seat = V3(0, 3000, 0)
    lib.lathe("rivet", [(0.1, 6.5), (6, 5.2), (10, 1.5), (10.5, -2)], n=8, at=lib.seat, obj="_lib", smooth=70)
    m += lib

    def rivet(x, y, z, out):
        out = unit(np.asarray(out, float))
        u = unit(np.cross(out, [0.1, 0.2, 1.0]))
        m.copies(lib, np.stack([u, np.cross(out, u), out], 1), (x, y, z), obj=o)

    def at(i, z):
        """A place on the outside of the plates."""
        j = np.interp(z, P[:10, i, 2], np.arange(10))
        a, b = int(j), min(int(j) + 1, 9)
        q = P[a, i] + (P[b, i] - P[a, i]) * (j - a)
        return q, unit(np.array([q[0] / 700 ** 2, q[1] / 400 ** 2, -0.0002]))
    for i in range(0, n - 1):
        x, y = P[5, i, :2]
        if i % 2 == 0 and not (abs(x) > 560 and abs(y) > 260):
            q, e = P[10, i] * 0.5 + P[11, i] * 0.5, unit(np.array([0 if abs(y) > 0.8 * 400 * (0.27 + 0.13) / 0.4 and abs(x) < 640 else np.sign(x), np.sign(y) if abs(x) < 640 else 0, 0]) + 1e-9)
            rivet(*q, e)
    for i in np.unique(np.concatenate([np.abs(P[5, :, 0] - x).argsort()[:4] for x in (-585.0, 585.0)])):
        for z in range(330, 880, 74):
            q, e = at(i, z)
            rivet(*q, [0, np.sign(q[1]), -0.15])
    for y in (-190.0, 190.0):                                         # the frame, axles, wheels
        m.box("sleeper", (0, y, 262), (1360, 96, 78), r=8, n=(16, 1, 1), obj=o)
        for x in (-660, 660):
            m.box("strap", (x, y, 262), (20, 112, 92), r=3, obj=o)
    w = G.Mesh()
    w.seat = V3(0, 3600, 0)
    prof = [(18, 34), (40, 34), (46, 22), (52, 12), (118, 9), (127, 27), (146, 26), (150, 24), (151, -22), (176, -26), (177, -35), (146, -37), (128, -33), (118, -16), (52, -20), (46, -34), (18, -34)]
    w.lathe("wheel", prof[::-1], n=36, M=rot((1, 0, 0), 90), at=w.seat, obj="_lib", smooth=35)
    m += w
    for x in (-360.0, 360.0):
        m.tube("rod", np.array([[x, -392, 152], [x, -130, 152], [x, 130, 152], [x, 392, 152]], float), 19.0, n=10, obj=o, smooth=60)
        for y in (-305.0, 305.0):
            m.copies(w, rot((0, 0, 1), 0 if y > 0 else 180) @ rot((0, 1, 0), 37.0 * (x > 0) + 20 * (y > 0)), (x, y + 24 * np.sign(y), 152), obj=o)
        for y in (-190.0, 190.0):
            m.box("strap", (x, y, 186), (110, 74, 92), r=8, obj=o)
    for s in (-1, 1):                                                 # hook and ring to couple it
        a = np.linspace(0, TAU, 21)
        m.tube("rod", np.stack([s * (748 + 36 * np.cos(a)), 6 * np.sin(2 * a), 246 + 44 * np.sin(a) - 30], 1), 9.0, n=8, caps=False, obj=o, smooth=60)
        m.tube("rod", np.array([[s * 640, 0, 262], [s * 690, 0, 262], [s * 726, 0, 262], [s * 736, 0, 250]], float), 13.0, n=8, obj=o, smooth=60)
    X, Y = np.meshgrid(np.linspace(-665, 665, 60), np.linspace(-365, 365, 34), indexing="ij")
    Q = np.stack([X, Y, 0 * X], -1).astype(F).reshape(-1, 3)
    ux, uy = X / 665, Y / 365
    z = 668 + (70 * fbm(Q, 520, 21, 3) + 26 * fbm(Q, 130, 22, 4) + 8 * fbm(Q, 35, 23, 3)).reshape(X.shape) - 60 * np.clip(X / 665, -1, 1) - 40 * sm(0.75, 1.0, np.maximum(np.abs(X) / 665, np.abs(Y) / 365))
    k = (z - 300) / 600                                              # it ends in the plates, whatever its height
    m.grid("muck", np.stack([ux * (616 + 80 * k), uy * (266 + 130 * k), z], -1), np.stack([X, Y], -1), None, obj=o, smooth=60)

    def paint(A):
        p = A.p
        n1, n2, n3 = fbm(p, 260, 1, 4), fbm(p, 42, 2, 4), fbm(p, 6, 3, 4)
        muck, timb = A.on("muck"), A.on("sleeper")
        fe = ~muck & ~timb
        A.lay(fe * 1.0, np.array([0.050, 0.027, 0.017], F) * (1 + 0.35 * n2 + 0.3 * n3)[:, None], 0.88, 0.1)
        A.lay(fe * sm(-0.15, 0.4, n1 + 0.7 * n2) * 0.85, np.array([0.112, 0.047, 0.019], F) * (1 + 0.4 * n2 + 0.3 * n3)[:, None], 0.94, 0.0)
        A.lay(fe * sm(0.25, 0.6, fbm(p, 90, 4, 5, 0.6)) * 0.7, np.array([0.030, 0.021, 0.017], F) * (1 + 0.3 * n3)[:, None], 0.70, 0.2)
        scale = sm(0.12, 0.16, fbm(p, 55, 5, 4, 0.6))                 # rust that comes off in sheets
        A.h += fe * (0.6 * n2 + 0.4 * n3 + 1.3 * scale)
        A.lay(fe * sm(0.02, 0.10, np.abs(fbm(p, 55, 5, 4, 0.6) - 0.14)) * 0, (0, 0, 0), 0.9)
        g = fbm(p * V3(0.05, 1, 1).astype(F), 9.0, 6, 5)
        A.lay(timb * 1.0, np.array([0.030, 0.021, 0.014], F) * (1 + 0.5 * g + 0.3 * n2)[:, None], 0.75, 0.0)
        A.h += timb * 1.0 * g
        c, _, i = G.cells(p, 46.0, 8)
        st = muck * sm(0.40, 0.30, c) * ((i % 1.0) > 0.62)
        A.lay(muck * 1.0, np.array(MUD, F) * (1 + 0.35 * n1 + 0.25 * n2 + 0.12 * n3)[:, None], 0.62, 0.0)
        A.lay(st * 0.85, np.array([0.066, 0.060, 0.054], F) * (0.6 + 0.8 * (i * 7.1 % 1.0))[:, None], 0.75, 0.0)
        A.h += muck * (2.2 * n2 + 0.8 * n3 + 5.0 * st)
        run = fbm(p * V3(1, 1, 0.10).astype(F), 70, 11, 5, 0.6)
        A.lay(~muck * np.clip(sm(0.62, 0.25, A.ao) * 0.8 + sm(430, 150, p[:, 2] + 60 * n1) * 0.75 + 0.5 * sm(0.05, 0.5, run) * (p[:, 2] > 300), 0, 0.93), np.array(MUD, F) * 1.1 * (1 + 0.3 * n2 + 0.15 * n3)[:, None], 0.84, 0.0)
    d = loose(m, paint, "Tub", 2048, 2048, 60.0)[o]
    H.write(o, [d])


# ------------------------------------------------------------------ the stopping of 1894 and its door
STOP = (1.20, -0.15, 2.45, 0.34)                                     # half its width, its foot, its top, how thick: one and a half bricks
CLEAR = (0.46, 0.12, 1.74)                                           # the clear opening: half its width, sill, head; the oak round it is 0.10 m wide


def stop_set():
    """The wall as one picture: English bond laid in a hurry, lime smeared over the joints, black sweat that comes through and runs down."""
    n = 4096
    w, z0, z1, _ = STOP
    X, Z = np.meshgrid(((np.arange(n) + 0.5) / n * 2 * w - w).astype(F), (z1 - (np.arange(n) + 0.5) / n * (z1 - z0)).astype(F))
    P = np.stack([X, 0 * X, Z], -1).astype(F)
    n0, n1, n2, n3 = f_(P, 1.1, 401, 2), f_(P, 0.30, 402, 4), f_(P, 0.045, 403, 4), f_(P, 0.007, 404, 3)
    r = rng(1894)
    z = Z + 0.010 * n0 + 0.0022 * n1 + 0.0010 * n2
    x = X + 0.004 * n1 + 0.0010 * np.roll(n2, 700, 1)
    c = np.floor(z / 0.075).astype(int)
    odd = (c % 2) == 1
    size = np.where(odd, 0.1125, 0.225)
    off = r.normal(0, 0.007, 64)[c % 64] + np.where(odd, 0.056, 0.0)
    i = np.floor((x + off) / size).astype(int)
    u, v = (x + off) - (i + 0.5) * size, z - (c + 0.5) * 0.075
    hx, hz = size / 2, np.full(X.shape, 0.0375)
    over = (np.abs(X) < 0.70) & (Z > 1.865) & (Z < 2.095)               # bricks on end over the frame's head
    k = np.floor(x / 0.075).astype(int)
    u, v = np.where(over, x - (k + 0.5) * 0.075, u), np.where(over, Z - 1.98, v)
    hx, hz = np.where(over, 0.0375, hx), np.where(over, 0.1125, hz)
    ident = np.where(over, k * 7 + 5000, i * 131 + c * 17) % 4096
    t1, t2, t3, t4 = r.random(4096)[ident], r.normal(0, 1, 4096)[ident], r.normal(0, 1, 4096)[ident], r.random(4096)[ident]
    d = (np.minimum(hx - np.abs(u), hz - np.abs(v)) - 0.0052 + 0.0011 * n2 + 0.0005 * n3) * 1000      # millimetres inside a brick's edge
    brick = 1.6 * t2 + 14 * u * t3 + 1.3 * n2 + 0.45 * n3 - 4.0 * np.clip(1 - np.clip(d, 0, None) / 5.0, 0, 1) ** 2 - 5.0 * sm(0.42, 0.6, f_(P, 0.075, 405, 4)) * (t1 > 0.55)
    joint = -4.5 + 5.5 * n1 + 4.5 * f_(P, 0.028, 406, 3) + 0.8 * n3
    joint = np.where(sm(0.1, 0.5, f_(P, 0.5, 407, 3)) > 0.5, joint + 2.6, joint)      # here somebody pressed it in and never struck it off
    on = sm(-0.7, 0.7, brick - joint) * (d > 0)
    h = np.where(d > 0, np.maximum(brick, joint), joint)
    h = cv2.GaussianBlur((h + 6.0 * n0).astype(F), (0, 0), 0.8)
    col = np.empty(X.shape + (3,), F)
    col[:] = np.array([0.185, 0.165, 0.130], F) * np.clip(1 + 0.25 * n1 + 0.2 * n2 + 0.12 * n3, 0.3, 2)[..., None]      # lime
    rough = 0.90 + 0.05 * n2
    b = np.stack([0.095 + 0.070 * t1, 0.036 + 0.026 * t1 + 0.010 * t4, 0.023 + 0.014 * t4], -1).astype(F)
    b = np.where((t4 > 0.86)[..., None], np.array([0.036, 0.027, 0.025], F), b)
    lay(col, rough, on, b * np.clip(1 + 0.22 * n1 + 0.20 * n2 + 0.16 * n3, 0.3, 2)[..., None], 0.88)
    lay(col, rough, on * sm(0.05, 0.6, n2 + 0.6 * n1) * 0.35, np.array([0.170, 0.150, 0.118], F), 0.92)      # lime wiped over the bricks
    q = P * np.array([1, 1, 0.075], F)
    run = f_(q, 0.085, 408, 5, 0.6) + 0.35 * f_(q, 0.35, 409, 3)
    seep = sm(0.02, 0.42, run + 0.30 * n0) * sm(2.45, 1.5, Z + 0.35 * n1)
    lay(col, rough, seep * 0.88, np.array([0.0085, 0.0080, 0.0070], F) * (1 + 0.4 * n2)[..., None], 0.50)      # the sweat: black, it never dries
    lay(col, rough, sm(0.20, 0.55, -run + 0.15 * n1) * sm(1.2, 2.2, Z) * 0.45, np.array([0.300, 0.285, 0.245], F) * (1 + 0.2 * n2)[..., None], 0.95)      # and what lime it brought with it
    low_ = cv2.GaussianBlur(h, (0, 0), 7) - h
    lay(col, rough, sm(1.0, 5.0, low_) * 0.55, (0.030, 0.026, 0.021), 0.92)
    lay(col, rough, np.clip(sm(0.62, 0.10, Z + 0.12 * n1 + 0.05 * n2), 0, 0.95), np.array(MUD, F) * 1.1 * (1 + 0.3 * n2 + 0.15 * n3)[..., None], 0.82)
    ao = np.clip(1 - 0.60 * sm(0, 1, low_ / 6) - 0.25 * sm(0, 1, (cv2.GaussianBlur(h, (0, 0), 30) - h) / 12), 0.2, 1) * (1 - 0.35 * seep)
    return h, col, rough, ao


def stopping():
    H.write("SM_Under24_Stopping", stopping_parts())


def stopping_parts():
    """The wall and its oak as parts, for its own mesh and for the cross-cut of mission 2.5, which has the same one."""
    parts = []
    w, z0, z1, deep = STOP
    f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "stop24.npy")
    if not os.path.exists(f):
        h, col, rough, ao = stop_set()
        n = len(h)
        big = cv2.GaussianBlur(h, (0, 0), 7.0)
        np.save(f, cv2.resize(big, (n // 2, n // 2), interpolation=cv2.INTER_AREA))
        baked("Stop", h - big, col, rough, ao, (2000.0 * w / n, 1000.0 * (z1 - z0) / n))
        del h, col, rough, ao
    big = np.load(f)
    n = len(big)
    a, s0, hd = CLEAR[0] + 0.095, z0, CLEAR[2] + 0.095                # the hole in the bricks lies under the oak
    hole = spread([(-a, z0), (-a, hd), (a, hd), (a, z0)], 220)
    rect = spread([(-w, z0), (-w, z1), (w, z1), (w, z0)], 220)
    k = np.linspace(0, 1, 74)[:, None, None]
    Q = hole[None] * (1 - k) + rect[None] * k
    px = np.clip((Q[..., 0] + w) / (2 * w) * n - 0.5, 0, n - 1).astype(F), np.clip((z1 - Q[..., 1]) / (z1 - z0) * n - 0.5, 0, n - 1).astype(F)
    r_ = cv2.remap(big.astype(F), px[0], px[1], cv2.INTER_LINEAR) * 0.001
    uv = np.stack([(Q[..., 0] + w) / (2 * w), (Q[..., 1] - z0) / (z1 - z0)], -1)
    for y, s_ in ((0.0, 1.0), (-deep, -1.0)):
        P = np.stack([Q[..., 0], y + s_ * (r_ - 0.004), Q[..., 1]], -1)
        u = uv if s_ > 0 else np.stack([1 - uv[..., 0], uv[..., 1]], -1)
        if s_ < 0:
            P[..., 0] = -P[..., 0]
            u = uv
        parts.append(sheet(P, lambda c, s_=s_: np.tile([0, s_, 0], (len(c), 1)), mat="Stop", uv0=u, smooth=50))
    y = np.linspace(0.004, -deep - 0.004, 10)                          # the hole's sides, where the oak does not hide them
    P = np.stack([np.stack([hole[:, 0], np.full(len(hole), v), hole[:, 1]], 1) for v in y])
    m_ = np.broadcast_to(y[:, None], P.shape[:2])
    u = np.stack([(np.where(np.abs(P[..., 0]) >= a - 1e-6, P[..., 0] + np.sign(P[..., 0]) * -m_, P[..., 0]) + w) / (2 * w), (np.where(np.abs(P[..., 0]) >= a - 1e-6, P[..., 2], P[..., 2] - m_) - z0) / (z1 - z0)], -1)
    parts.append(sheet(P, lambda c: np.stack([-c[:, 0], 0 * c[:, 0], 0.9 - c[:, 2]], 1), mat="Stop", uv0=np.clip(u, 0.002, 0.998), smooth=40))
    f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit24_frame.npz")
    if not os.path.exists(f):
        air_door()
    parts.append(kit_part("frame"))
    return parts


def air_door():
    """The leaf: two layers of tarred boards laid across each other, long strap hinges, a ring, a wedge on a chain. With it the oak frame, which hangs on the wall's mesh."""
    m = G.Mesh()
    o, g = "SM_Under24_AirDoor", "frame"
    r = rng(77)

    def board(part, c, size, seed, obj, nn=(1, 1, 1), warp=1.6, foot=False):
        def bend(P):
            f = lambda q, j: fbm(np.asarray(P, F).reshape(-1, 3), q, seed + j, 3).reshape(P.shape[:-1])      # noqa: E731
            D = np.stack([warp * 0.6 * f(260, 0), warp * f(300, 1) + 0.35 * f(40, 2), 0 * P[..., 0]], -1)
            if foot:                                                 # its foot is eaten away by the wet
                D[..., 2] = sm(60.0, 0.0, P[..., 2]) * (10 + 16 * np.clip(f(45, 3) + 0.3 * f(14, 4), -0.4, 1.2))
            return P + D
        m.box(part, c, size, r=2.6, seg=1, n=nn, deform=bend, obj=obj, smooth=45)
    x = 0.0
    for i, w in enumerate((176, 186, 172, 184, 176)):                 # upright outside, looking to the yard
        board("tar", (x + w / 2, 12.5, 800.0 + r.normal(0, 1.5)), (w - 3.0, 24.0, 1600.0), 100 + 9 * i, o, (4, 1, 34), foot=True)
        x += w + 1.4
    z = 0.0
    for i, w in enumerate((205, 196, 204, 190, 208, 196, 200, 194)):  # lying inside
        board("tar", (450.0, 38.0, z + w / 2), (897.0, 24.5, w - 3.0), 200 + 9 * i, o, (18, 1, 4))
        z += w + 0.9
    for hz in (330.0, 1270.0):                                       # the straps, wrought, broad at the pin and running out into a point
        t = np.linspace(0, 1, 26)
        half = np.interp(t, [0, 0.06, 0.12, 0.80, 0.86, 0.90, 1.0], [27, 27, 24, 17, 12, 21, 1.5])
        X = -6 + 742 * t
        edge = np.array([(-1, 0.0), (-1, 5.0), (-0.86, 6.6), (0.86, 6.6), (1, 5.0), (1, 0.0)])
        Q = np.stack([np.stack([X, np.full(26, -(e[1])) - 0.8 * fbm(np.stack([X, 0 * X + hz, 0 * X], 1).astype(F), 90, 7, 3), hz + half * e[0]], 1) for e in edge], 1)
        k0 = len(m.isl)
        m.grid("strap", Q, np.stack(np.meshgrid(X, [0, 5, 9, 45, 49, 54], indexing="ij"), -1), None, obj=o, smooth=40)
        q = m.isl[k0]
        nn = np.cross(q["P"][:, 1] - q["P"][:, 0], q["P"][:, 2] - q["P"][:, 0]).sum(0)
        if nn[1] > 0:
            q["P"], q["UV"], q["L"] = q["P"][:, ::-1], q["UV"][:, ::-1] * [-1, 1], q["L"][:, ::-1]
        m.lathe("strap", [(9, -27), (17, -27), (18, -25), (18, 25), (17, 27), (9, 27)], n=16, at=(-14, -9, hz), obj=o, smooth=40)      # the eye
        m.lathe("rod", [(0.1, -36), (8.6, -36), (8.6, 40), (6, 44), (0.1, 45)], n=12, at=(-14 - 460, -9, 120 + hz), obj=g, smooth=40)      # its pin, on the frame
        m.box("strap", (-14 - 460 - 30, -7, 120 + hz - 32), (74, 14, 26), r=3, obj=g)
        for bx in (40, 150, 285, 420, 555, 680):
            m.lathe("bolt", [(0.1, 6.5), (6, 5.4), (10.5, 1.8), (11.5, -2)], n=9, M=rot((1, 0, 0), 90), at=(bx + r.normal(0, 3), -6.2, hz + r.normal(0, 1.5)), obj=o, smooth=60)
    for i in range(5):                                               # clenched nails
        for z in range(90, 1590, 98):
            if min(abs(z - 330), abs(z - 1270)) < 36:
                continue
            q = (28 + 178 * i + (z // 98 % 2) * 118 + r.normal(0, 5), -0.4, z + r.normal(0, 5))
            m.lathe("bolt", [(0.1, 2.6), (4, 2.0), (6.0, 0.2), (6.2, -2)], n=6, M=rot((1, 0, 0), 90), at=q, obj=o, smooth=60)
    c = V3(792, 0, 905)                                               # a ring to pull it by
    m.lathe("strap", [(0.1, 5.0), (40, 5.0), (43, 3.4), (43, -1)], n=22, M=rot((1, 0, 0), 90), at=c, obj=o, smooth=40)
    t = np.linspace(0, math.pi, 12)
    m.tube("rod", np.stack([11 * np.cos(t), -4 - 15 * np.sin(t), 0 * t], 1) + c, 4.6, n=8, obj=o, smooth=60)
    t = np.linspace(0, TAU, 33)
    m.tube("rod", np.stack([53 * np.sin(t), -14 - 3.0 * (1 - np.cos(t)) * 0 - 0 * t, -46 + 53 * np.cos(t)], 1) + c + V3(0, 0, -4), 6.4, n=10, caps=False, obj=o, smooth=70)
    c = V3(610, 0, 1120)                                              # the wedge on its chain
    t = np.linspace(0, math.pi, 9)
    m.tube("rod", np.stack([9 * np.cos(t), -2 - 14 * np.sin(t), 0 * t], 1) + c, 3.6, n=7, obj=o, smooth=60)
    zc = c[2] - 9
    for k in range(9):
        t = np.linspace(0, TAU, 17)
        L = np.stack([6.6 * np.cos(t), 0 * t, 12.5 * np.sin(t)], 1) @ rot((0, 0, 1), 90.0 * (k % 2) + r.normal(0, 10)).T
        m.tube("rod", L + V3(c[0], -13 - 1.0 * k, zc - 9), 2.7, n=6, caps=False, obj=o, smooth=60)
        zc -= 19.5

    def wedge(P):
        q = P - V3(c[0], -30, zc - 112)
        return P + np.stack([0 * q[..., 0], -q[..., 1] * 0.80 * np.clip((zc - q[..., 2] * 0 - P[..., 2]) / 225, 0, 1), 0 * q[..., 0]], -1)
    m.box("wedge", V3(c[0], -30, zc - 112), (64, 46, 222), r=4, n=(2, 2, 8), deform=wedge, obj=o, smooth=45)
    # the frame: sill, posts, head, pegged; its middle is the opening's
    a, s0, hd = 1000 * CLEAR[0], 1000 * CLEAR[1], 1000 * CLEAR[2]
    for c, size, nn, sd in (((0, 78, s0 / 2 - 6), (2 * a + 330, 176, s0 + 12), (20, 3, 3), 300), ((-a - 50, 70, (s0 + hd) / 2), (100, 150, hd - s0 + 8), (3, 3, 30), 310), ((a + 50, 70, (s0 + hd) / 2), (100, 150, hd - s0 + 8), (3, 3, 30), 320),
                            ((0, 74, hd + 52), (2 * a + 330, 160, 104), (22, 3, 3), 330)):
        board("oak", np.array(c, float) + [0, 0, 0], size, sd, g, nn, warp=3.2)
    for sx in (-1, 1):                                               # stops the leaf shuts against
        board("oak", (sx * (a - 14), 96, (s0 + hd) / 2), (28, 60, hd - s0 - 2), 340 + sx, g, (1, 1, 24), warp=1.2)
        for z in (hd + 30, hd + 74, s0 - 34):
            m.lathe("peg", [(0.1, 7), (9, 6), (10, 3), (10, -4)], n=8, M=rot((1, 0, 0), 90), at=(sx * (a + 50 + r.normal(0, 8)), -4, z), obj=g, smooth=40)
    board("oak", (0, 96, hd - 14), (2 * a - 58, 60, 28), 350, g, (18, 1, 1), warp=1.2)

    def paint(A):
        p, l = A.p, A.l
        n1, n2, n3 = fbm(p, 300, 1, 4), fbm(p, 46, 2, 4), fbm(p, 6, 3, 4)
        tar, oak, wed = A.on("tar"), A.on("oak", "peg"), A.on("wedge")
        size = np.zeros((A.k, 3), F)
        flat_ = np.abs(l[:, 2]) * 0
        up = np.zeros(A.k, bool)                                     # which way the grain runs: along the longest side of each board
        for j, i in enumerate(A.m.isl if hasattr(A, "m") else m.isl):
            pass
        q = A.p
        along = np.where(tar & (p[:, 1] < 26) | (oak & (np.abs(p[:, 0]) > a - 40) & (p[:, 2] > s0) & (p[:, 2] < hd)) | wed, p[:, 2], p[:, 0])
        across = np.where(along == p[:, 2], p[:, 0], p[:, 2])
        g_ = fbm(np.stack([along * 0.040, across, p[:, 1]], 1).astype(F), 8.0, 4, 5, 0.6)
        ck = fbm(np.stack([along * 0.016, across + 6 * n1, p[:, 1]], 1).astype(F), 23.0, 5, 3)
        wood_ = tar | oak | wed
        A.lay(tar * 1.0, np.array([0.0105, 0.0095, 0.0085], F) * (1 + 0.35 * n2 + 0.3 * n3)[:, None], 0.60)
        A.lay(tar * sm(0.18, 0.55, g_ + 0.5 * n1) * 0.55, np.array([0.027, 0.021, 0.016], F) * (1 + 0.3 * n2)[:, None], 0.78)      # where the tar has worn off
        A.lay((oak | wed) * 1.0, np.array([0.030, 0.0235, 0.0170], F) * (1 + 0.45 * g_ + 0.3 * n1)[:, None], 0.74)
        A.h += wood_ * (0.55 * g_ + 0.25 * n2 + 0.10 * n3)
        cr = wood_ * sm(0.040, 0.010, np.abs(ck)) * sm(0.05, 0.35, n1 + 0.4 * n2)
        A.lay(cr * 0.95, (0.004, 0.0035, 0.003), 0.95)
        A.h -= 2.6 * cr
        A.h += tar * 0.8 * sm(0.30, 0.45, fbm(p * V3(1, 1, 0.12).astype(F), 26, 6, 4))      # runs of tar
        fe = A.on("strap", "rod", "bolt")
        A.lay(fe * 1.0, np.array([0.034, 0.021, 0.015], F) * (1 + 0.35 * n2 + 0.3 * n3)[:, None], 0.80, 0.2)
        A.lay(fe * sm(-0.1, 0.45, n1 + 0.8 * n2) * 0.8, np.array([0.075, 0.033, 0.015], F) * (1 + 0.4 * n2 + 0.3 * n3)[:, None], 0.92, 0.0)
        A.h += fe * (0.45 * n2 + 0.3 * n3)
        zz = p[:, 2] + 0.0
        foot = sm(430.0, 60.0, zz + 90 * n1 + 40 * n2) * (tar | fe)
        A.lay(foot * 0.55, np.array([0.016, 0.0145, 0.0105], F) * (1 + 0.4 * n2)[:, None], 0.44)      # wet, slimy
        A.lay(foot * sm(0.15, 0.5, fbm(p, 60, 8, 5, 0.6)) * sm(200, 20, zz) * 0.7, np.array([0.150, 0.148, 0.130], F) * (1 + 0.2 * n3)[:, None], 0.95)      # mould at its foot
        A.lay(sm(0.60, 0.2, A.ao) * 0.7, (0.006, 0.005, 0.0045), 0.95, 0.0)
        A.lay((oak & (zz < 330)) * sm(330, 60, zz + 60 * n1) * 0.7, np.array(MUD, F) * (1 + 0.3 * n2)[:, None], 0.84)
        A.ao = A.ao * np.where(wood_, 0.45, 0.8)
        A.r = np.where(wood_, np.clip(A.r, 0.46, 0.92), A.r)
    parts = loose(m, paint, "Door", 4096, 4096, 40.0)
    H.write(o, [parts[o]])
    d = parts[g]
    np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit24_frame.npz"), V=d["V"], T=d["T"], N=d["N"], uv=d["uv"][0], mat="Door")


if __name__ == "__main__":
    import time
    os.makedirs(OUT, exist_ok=True)
    for what in sys.argv[1:]:
        t0 = time.time()
        {"Walk": walk, "Tiles": tiles, "Front": front, "Chapel": chapel, "Yard": yard, "Kit": kit, "Ginnel": ginnel, "PitTop": pit_top, "Tub": tub, "AirDoor": air_door, "Stopping": stopping}[what]()
        print("%s done in %.0f s" % (what, time.time() - t0), flush=True)
