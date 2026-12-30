"""THE DROP - the climb of mission 3.5 "Bathtub Ring": a rib of flowstone on the nearest column of the great room, with the ring, six thin lines, a nose with a hole in it and a ledge that slopes; and the
flake that is not part of it.

  python3 blender/cathedral34/td_rib35_rock.py [Rib Flake]       writes export/cathedral34/SM_Cathedral34_Rib35, _Rib35_Walk, _Flake35

Metres in the mission's own frame (unreal/Setup/SPEC_M35_BathtubRing.md): it stands at the foot of the rib, x into the rock, y to the right, z up, the floor at 0.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import td_cathedral34_rock as R  # noqa: E402
from td_cathedral34_rock import Q, cut, dish, f_, inside, only, rng, sm, smax, smin, tucked, unit  # noqa: E402

RING = (18.4, 19.6)
LINES = [1.26 + 2.86 * k for k in range(6)]
NOSE, HOLE = (-0.22, 0.0, 22.28), (-0.47, 22.33, 0.165)
FRONT = (-1.15, 1.35, -3.95, 3.95, -0.5, 25.2)


def face(y, z, P):
    """Where the front of the rib is: nearly plumb, in soft folds that run down it, leaning back over the top."""
    fold = 0.16 * np.abs(np.sin(1.9 * y + 0.9 * f_(P * [0, 1, 0.12], 3.0, 601, 2))) ** 0.7 - 0.10
    side = 0.75 * np.clip(np.abs(y + 0.12 * np.sin(0.4 * z)) - 1.75, 0, None) ** 1.6
    top = 0.55 * np.clip(z - 23.0, 0, None) ** 1.5
    foot = -0.55 * np.exp(-np.clip(z, 0, None) / 0.55)
    calm = sm(1.0, 0.45, np.abs(y))                                  # where he climbs nothing sticks out further than a hand
    big = 0.20 * f_(P, 2.4, 602, 3) + 0.10 * dish(P, 1.5, 603, (1, 1, 0.45)) - 0.05
    return side + top + foot + (1 - 0.55 * calm) * (fold + big)


def crust(y, z, P):
    """What the lake has put on it: the ring, thick and lumpy, and the lines, as thick as a finger."""
    w = 0.05 * f_(P * [0, 1, 0], 1.3, 604, 2)
    ring = 0.13 * sm(RING[0] - 0.05, RING[0] + 0.10, z + w) * sm(RING[1] + 0.04, RING[1] - 0.10, z + w)
    lumps = ring / 0.13 * (0.045 * np.clip(dish(P, 0.16, 605), 0, 1) + 0.02 * f_(P, 0.4, 606, 2))
    thin = np.zeros(len(z))
    for i, h in enumerate(LINES):
        thin = np.maximum(thin, np.exp(-((z + 0.35 * w - h) / 0.028) ** 2) * (0.75 + 0.5 * f_(P * [0, 1, 0], 0.7, 610 + i, 2)))
    return ring + lumps + 0.030 * thin, np.clip(ring / 0.13, 0, 1), np.clip(1.3 * thin, 0, 1)


def field(x, y, z, fine=0.0):
    """Positive in the open."""
    P = np.stack([x.ravel(), y.ravel(), z.ravel()], -1).astype(float)
    X, Y, Z = P.T
    f = face(Y, Z, P) - crust(Y, Z, P)[0]
    small = 0.05 * f_(P, 0.8, 621, 3) + 0.045 * dish(P, 0.42, 622) - 0.02
    if np.any(fine):
        small = small + (fine.ravel() if np.ndim(fine) else fine) * (0.014 * f_(P, 0.20, 623, 3) + 0.006 * f_(P, 0.08, 624, 2))
    rock = X - f - small                                             # positive in the rock
    behind = 4.2 - 0.18 * X - np.abs(Y)                              # as wide as seven metres, and it goes on into the column
    rock = smin(rock, behind + 0.3 * f_(P, 2.0, 625, 2), 0.8)
    rock = smin(rock, 25.0 + 0.10 * X - Z, 0.6)
    n = 1 - np.sqrt(((X - NOSE[0]) / 0.72) ** 2 + ((Y - NOSE[1]) / 0.36) ** 2 + ((Z - NOSE[2]) / (0.60 + 0.35 * sm(0.0, -0.8, Z - NOSE[2]))) ** 2)
    rock = smax(rock, 0.42 * n - 0.6 * small, 0.16)
    # both shelves have run together out of the wall like everything here: broad where they leave it, thin at the lip, no edge straight
    lump = 0.10 * f_(P, 0.62, 627, 3) + 0.045 * f_(P, 0.21, 628, 2)
    led = smin(smin(0.40 + 0.22 * (Z - 20.3) - np.abs(Y - 1.7 - 0.10 * np.sin(5.0 * X)), 0.55 + X + 0.35 * (Y - 1.7) ** 2, 0.16), smin(20.62 + 0.75 * X - Z, (Z - 19.15 + 1.95 * X) / 2.2, 0.10), 0.10)      # a ledge that slopes outwards
    rock = smax(rock, led - 0.7 * small - lump * sm(20.2, 19.9, Z), 0.16)
    step = smin(smin(0.66 + 0.25 * (Z - 20.0) - np.abs(Y + 1.75 + 0.12 * np.sin(4.0 * X)), 0.32 + X + 0.12 * (Y + 1.75) ** 2, 0.14), smin(20.30 - Z, (Z - 18.95 + 2.6 * X) / 2.8, 0.08), 0.08)                    # the step the flake stands on
    rock = smax(rock, step - 0.6 * small - lump * sm(20.1, 19.8, Z), 0.15)
    hole = HOLE[2] - np.hypot(X - HOLE[0] - 0.03 * np.sin(9 * Y), (Z - HOLE[1]) * 0.9) + 0.02 * f_(P, 0.2, 626, 2)
    rock = smin(rock, -hole, 0.05)
    return (-rock).reshape(x.shape)


def looks(V):
    P = V.astype(float)
    _, ring, thin = crust(P[:, 1], P[:, 2], P)
    front = sm(1.6, 0.6, P[:, 0])
    run = sm(0.15, 0.5, f_(P * [1, 1, 0.08], 0.9, 630, 4)) * sm(24.0, 20.0, P[:, 2]) * 0.8
    return ring * front, thin * front, run


def part(V, T):
    ring, thin, run = looks(V)
    n = R.normals(V, T)
    return Q.W.part(V, T, mat="Rock", smooth=62.0, kind=np.ones(len(V)), cav=Q.hollowness(V, T, n), wet=run * (1 - ring), worn=np.zeros(len(V)), pool=np.clip(np.maximum(0.85 * ring, 0.0 * thin), 0, 1))      # the thin lines are drawn by the material: the mesh is too coarse for a finger


def rib():
    fa = lambda x, y, z: sm(0.05, 0.6, inside(np.stack([x, y, z], -1), FRONT))      # noqa: E731
    V, T = cut(FRONT, 0.055, lambda x, y, z: field(x, y, z, fa(x, y, z)))
    c = V[T].mean(1)
    V, T = only(V, T, c[:, 0] < 1.30)
    v, t = cut((-1.4, 9.5, -4.6, 4.6, -0.7, 26.0), 0.24, field)
    v, t = tucked(v, t, [FRONT], 0.12, 0.5)
    R.write("Rib35", [part(V, T), part(v, t)], 6)


def flake():
    """A slab that broke off long ago and has stood there ever since. Its own frame, middle in the origin."""
    g = rng(640)
    r = np.array([0.18, 0.60, 0.70])
    cuts = [(unit(g.normal(size=3) * [0.35, 1, 1]), g.uniform(0.58, 0.86)) for _ in range(7)]

    def f(x, y, z):
        P = np.stack([x.ravel(), y.ravel(), z.ravel()], -1).astype(float)
        v = ((np.abs(P / r) ** 4.2).sum(-1) ** (1 / 4.2) - 1) * r.min()
        for m, h in cuts:
            v = smax(v, P @ m - h * float(np.sqrt((r ** 2 * m ** 2).sum())), 0.03)
        return (v + 0.065 * f_(P, 0.5, 641, 3) + 0.022 * dish(P, 0.23, 643) + 0.012 * f_(P, 0.12, 642, 3)).reshape(x.shape)
    V, T = cut((-0.34, 0.34, -0.72, 0.72, -0.86, 0.86), 0.022, f)
    n = R.normals(V, T)
    R.write("Flake35", [Q.W.part(V, T, mat="Rock", smooth=50.0, kind=np.ones(len(V)), cav=Q.hollowness(V, T, n), wet=np.zeros(len(V)), pool=sm(0.4, 0.95, n[:, 0]) * 0.18)])


if __name__ == "__main__":
    for name in sys.argv[1:] or ("Rib", "Flake"):
        dict(Rib=rib, Flake=flake)[name]()
