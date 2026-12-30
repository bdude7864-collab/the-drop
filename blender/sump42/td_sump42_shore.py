"""THE DROP - mission 4.2 "The Sump": the end. The passage comes out under a cliff that stands in the lake.

  python3 blender/sump42/td_sump42_shore.py            writes export/sump42/SM_Sump42_Shore.fbx

A wall of the same rock, 16 m wide, from 4 m under the water to 9 m above it, leaning out a little; the mouth, whose roof ends where the top of the free room is 0.35 m under the water; a slope of boulders
that falls away into the black. Towards its sides, its top and its depth everything goes dark (colour red to 0), so that no edge of it can be seen. The mission's frame, metres; it begins in just the points
in which Rock_11 ends.
"""
import math

import numpy as np
from scipy import ndimage as ndi

import td_sump42_rock as X
from td_sump42_rock import F, f_, flat3, ledges, notch, rng, sm, smax, unit

SEAM, STEP = 12 * X.BORDER, X.FINE
A0, T0, R0, U0 = (a[0] for a in X.frame(np.array([SEAM])))


def mouth():
    """The place where the roof ends: s, and the top of the free room there."""
    s = np.linspace(SEAM, X.END, 2000)
    a, t, r, p = X.frame(s)
    top = a[:, 2] + p[:, 2] * X.along(X.HIGH, s)
    k = int(np.argmax(top > -0.35))
    return s[k], a[k] + p[k] * float(X.along(X.HIGH, s[k])), unit(t[k] * [1, 1, 0])


ROOF_S, LIP, OUTWARD = mouth()
ASIDE = np.array([-OUTWARD[1], OUTWARD[0], 0.0])


def bottom():
    """The bottom of the free room: how far out from the face of the cliff, how high."""
    s = np.linspace(SEAM - 2.0, X.END, 2000)
    a, _, _, p = X.frame(s)
    low = a - p * X.along(X.HIGH, s)[:, None]
    return (low - LIP) @ OUTWARD, low[:, 2]


LOW_D, LOW_Z = bottom()
BOTTOM = float(np.interp(0.0, LOW_D, LOW_Z))


def into(W):
    """Places in the world as the passage sees them: s, u, v."""
    s = SEAM + (W - A0) @ T0
    for _ in range(5):
        a, t, r, p = X.frame(s)
        s = s + ((W - a) * t).sum(1)
    a, t, r, p = X.frame(s)
    return s, ((W - a) * r).sum(1), ((W - a) * p).sum(1)


def world(s, u, v):
    return A0 + np.asarray(s)[..., None] * T0 + np.asarray(u)[..., None] * R0 + np.asarray(v)[..., None] * U0


KU, KV = np.arange(-212, 213), np.arange(-112, 312)                  # the face over u and v, in whole steps


def face():
    """How far along the direction of the last ring the cliff's face stands, over u and v."""
    u, v = np.meshgrid(KU * STEP, KV * STEP, indexing="ij")
    c, kt, kr, ku = (A0 - LIP) @ OUTWARD, T0 @ OUTWARD, R0 @ OUTWARD, U0 @ OUTWARD
    s = -(c + u * kr + v * ku) / kt
    for _ in range(4):                                               # it leans out over the water
        z = A0[2] + s * T0[2] + v * U0[2]
        s = -(c + u * kr + v * ku - 0.085 * np.maximum(z, 0)) / kt
    z = A0[2] + s * T0[2] + v * U0[2]
    P = (A0 + s[:, 120, None] * T0 + u[:, 120, None] * R0)[:, :2]
    q = v + X.look(X.rel()["lift"], np.full(u.shape, SEAM), u, X.U[0], X.UT)
    U3 = np.stack([u, z, 0 * u], -1)
    # what a cliff does: beds that stand out here and there only, broad hollows and noses that go through many of them, upright clefts where the joints are
    show = 0.25 + 0.75 * sm(-0.25, 0.35, f_(U3 * [1, 0.8, 1], 3.6, 4605, 2))
    e = (ledges(P, KU * STEP, q, 7, STEP, STEP, 0.02, 0.16) - 0.20) * show * 0.95
    e = ndi.gaussian_filter(e, (0.03 / STEP, 0.02 / STEP))
    e = e + 0.95 * f_(U3 * [1, 0.55, 1], 5.6, 4601, 3) + 0.26 * f_(U3 * [1, 0.7, 1], 1.7, 4602, 3) + 1.30 * notch(P, 4240)[:, None] * (0.60 + 0.7 * f_(U3 * [1, 0.5, 1], 3.0, 4603, 2))
    e = e + 0.13 * np.maximum(np.abs(((u - 1.3 * f_(U3 * [0, 1, 0], 4.0, 4606, 2)) / 2.7 + 0.3) % 1 - 0.5) * 2 - 0.55, 0) * sm(0.3, 2.5, z)      # flutes where water comes down
    water = 0.05 * X.dish(U3 * [0.7, 1, 1], 0.42, 4604) * sm(1.6, 0.2, z)      # only where the lake reaches it the rock is hollowed
    e = e + water
    near = np.exp(-(np.maximum(np.hypot(u / 3.4, (z + 2.2) / 2.6) - 1, 0) / 0.40) ** 2)                 # round the mouth it stays where the rules want it
    e = e * (1 - 0.80 * near) + 0.10 * sm(-0.9, -0.3, z) * sm(0.6, 0.0, z)                                # and at the water's line it is eaten a little
    e = e + 0.45 * sm(5.6, 8.6, np.abs(u)) ** 1.5                       # both ends turn back into the dark
    return ndi.gaussian_filter((s - e).astype(F), 0.55)


FACE = None


def face_at(u, v):
    return ndi.map_coordinates(FACE, [np.ravel(u) / STEP - KU[0], np.ravel(v) / STEP - KV[0]], order=1, mode="nearest").reshape(np.shape(u))


BU, BV = 105, (-86, 92)                                              # the box in which the mouth is cut out of the field, in steps


def field(s, u, v):
    out = (s - SEAM - face_at(u, v)) * 0.93
    k = np.flatnonzero((np.abs(u) < BU * STEP - 0.25) & (v > BV[0] * STEP + 0.25) & (v < BV[1] * STEP - 0.25) & (out < 0.35))
    if len(k):
        a, b, c = into(world(s[k] - SEAM, u[k], v[k]))
        f = X.field(a, b, c)
        roof = np.minimum(0.030 + 0.17 * np.maximum(ROOF_S - a, 0), 1.0)       # towards its edge the roof comes down to where the rules have it
        w, h = X.along(X.WIDE, a), X.along(X.HIGH, a)
        top = h * np.cbrt(np.clip(1 - (np.abs(b) / w) ** 3, 0, 1)) + roof
        f = np.where((c > 0) & (np.abs(b) < 0.97 * w), np.minimum(f, np.maximum(top - c, 0.008 - X.outside(a, b, c))), f)
        out[k] = smax(out[k], f, 0.09)
    return out


def ties():
    """The noses that stand out here (behind the last piece of the passage): (box in this frame, how far a place is from the nose)."""
    out = []
    for n in X.noses():
        if n.at[0] < SEAM:
            continue
        c = np.array([[a, b, c] for a in n.box[:, 0] for b in n.box[:, 1] for c in n.box[:, 2]])
        r = X.world(c) - A0
        q = np.stack([r @ T0 + SEAM, r @ R0, r @ U0], 1)
        out.append((np.stack([q.min(0), q.max(0)]), lambda s, u, v, n=n: n(*into(world(s - SEAM, u, v)))))
    return out


def ground(d, l):
    """The slope before the cliff: d metres out from its face, l metres along it."""
    P = flat3(d, l)
    z = BOTTOM - 0.07 - 0.05 * np.maximum(d, 0) - 0.62 * np.maximum(d - 0.8, 0) + 0.10 * np.maximum(d - 1.0, 0) * sm(3.0, 9.0, d)
    side = sm(2.6, 4.6, np.abs(l))
    z = np.minimum(z, np.interp(d, LOW_D, LOW_Z) - 0.07 - 0.40 * sm(-0.05, -0.55, d) + 9.0 * (d > 0.4))      # inside the mouth it goes down under the floor of the passage
    z = z + side * (0.55 * sm(2.4, -0.2, d) + 0.10) + side * 0.34 * f_(P, 2.8, 4611, 3) + 0.07 * f_(P, 0.9, 4612, 3) * sm(0.2, 1.8, d + 2 * side)
    return z


def skirt(V, dim):
    """uv and colour: everything is read as if the last ring's frame went on straight."""
    r = V - A0
    return r @ T0, r @ R0, r @ U0


def known(p, dim=True):
    V, N = p["V"], p["N"]
    s, u, v = skirt(V, dim)
    q = v + X.look(X.rel()["lift"], np.full(len(V), SEAM), np.clip(u, X.U[0], X.U[-1]), X.U[0], X.UT) if "own" not in p else v + 0.37 * p["own"]
    d, l = (V - LIP) @ OUTWARD, (V - LIP) @ ASIDE
    light = sm(8.2, 6.4, np.abs(l)) * sm(9.0, 6.8, V[:, 2]) * sm(8.6, 5.2, d) if dim else 1.0
    n = len(V)
    wrap = X.WRAP * round(SEAM / X.WRAP)
    o = np.zeros(n)
    uv = [np.stack([s + SEAM - wrap, u], 1), np.stack([q, p.get("code", o)], 1), np.tile([math.atan2(T0[1], T0[0]), math.asin(T0[2])], (n, 1))]
    return dict(V=V, T=p["T"], N=N, uv=uv, col=np.stack([p["cav"] * light, p.get("silt", o), p.get("gravel", o), p.get("black", o)], 1))


def boulders():
    g = rng(4621)
    out = []
    for n, lo, hi, step, share in ((13, 0.8, 1.7, 0.045, 0.30), (30, 0.38, 0.8, 0.028, 0.24), (74, 0.14, 0.36, 0.016, 0.16)):
        k = 0
        for _ in range(900):
            if k >= n:
                break
            d, l = g.uniform(-0.1, 8.6), g.uniform(-7.6, 7.6)
            if g.random() > 0.35 + 0.65 * sm(1.8, 3.6, abs(l)) + 0.4 * sm(2.0, 4.0, d):
                continue
            L = g.uniform(lo, hi)
            B, H = L * g.uniform(0.60, 0.92), L * g.uniform(0.38, 0.70)
            p = X.solid(X.block(L, B, H, int(4700 + 13 * k + 1000 * lo), sides=(5, 8), worn=0.10 * H, rough=min(1.0, 0.5 + L)), (L * 1.55, B * 1.55, H * 1.45), step * L / hi, share)
            M = X.turned(g, (0.35 * OUTWARD[0], 0.35 * OUTWARD[1], 1.0), 0.30)
            z = float(ground(np.array([d]), np.array([l]))[0])
            c = LIP * [1, 1, 0] + OUTWARD * d + ASIDE * l + [0, 0, z + H * g.uniform(-0.05, 0.32)]
            V = p["V"] @ M.T + c
            s, u, v = into(V)
            in_ = s < X.END + 0.25                                     # none of them lies in the free room
            if in_.any():
                e = X.outside(s[in_], u[in_], v[in_]).min()
                if e < 0.02:
                    V = V - [0, 0, 0.03 - e]
                    s, u, v = into(V)
                    if X.outside(s[in_], u[in_], v[in_]).min() < 0.01:
                        continue
            y, x = (V - LIP) @ OUTWARD, (V - LIP) @ ASIDE
            bury = V[:, 2] - ground(y, x)
            if (bury > 0).mean() < 0.35:
                continue
            out.append(dict(V=V, T=p["T"], N=p["N"] @ M.T, cav=np.clip(p["cav"] * (0.30 + 0.7 * sm(-0.05, 0.30, bury)), 0.12, 1), silt=0.45 * sm(0.75, 0.95, (p["N"] @ M.T)[:, 2]), own=float(g.uniform(1, 9))))
            k += 1
    return out


def sheet(P, keep=None):
    """The triangles of a lattice of points; they look along the cross product of its two directions."""
    n, m = P.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + j).ravel()
    T = np.stack([np.concatenate([a, a]), np.concatenate([a + m, a + m + 1]), np.concatenate([a + m + 1, a + 1])], 1)
    if keep is not None:
        k = keep.ravel()
        T = T[np.concatenate([k, k])]
    return P.reshape(-1, 3), T


def build():
    global FACE
    FACE = face()
    # the mouth, cut out of the field
    noses = ties()
    top = int(math.ceil(max([FACE[(np.abs(KU) <= BU)][:, (KV >= BV[0]) & (KV <= BV[1])].max() + 0.25] + [b[1, 0] - SEAM + 0.15 for b, _ in noses]) / STEP))
    k0 = int(round(SEAM / STEP))
    ax = [np.arange(k0 - 5, k0 + top + 3) * STEP, np.arange(-BU - 5, BU + 6) * STEP, np.arange(BV[0] - 5, BV[1] + 6) * STEP]
    g = X.stout(X.grid(ax, field, None), STEP)
    V, T, cell = X.cut(g, ax)
    ok = np.all([(cell[:, 0] >= 5), (cell[:, 1] >= 5) & (cell[:, 1] < len(ax[1]) - 6), (cell[:, 2] >= 5) & (cell[:, 2] < len(ax[2]) - 6)], axis=0)
    fine = []
    for box, nose in noses:                                          # cut out of the same field, three times as fine
        lo = [max(6, int(math.floor((box[0, j] - ax[j][0]) / STEP))) for j in range(3)]
        hi = [min(len(ax[j]) - 7, int(math.ceil((box[1, j] - ax[j][0]) / STEP))) for j in range(3)]
        ok &= ~np.all([(cell[:, j] >= lo[j]) & (cell[:, j] < hi[j]) for j in range(3)], axis=0)
        fine.append((lo, hi, nose))
    V, T, _ = X.tidy(V, T, ok)
    V, T = X.one_skin(V, T, 3000)
    inlays = []
    for lo, hi, nose in fine:
        bx = [ax[j][0] + np.arange(lo[j] * 3 - 6, hi[j] * 3 + 7) * (STEP / 3) for j in range(3)]
        gf = X.grid(bx, lambda s, u, v, n=nose: X.smin(field(s, u, v), n(s, u, v), 0.11), None)
        w, t, c = X.cut(gf, bx)
        w, t, _ = X.tidy(w, t, np.all([(c[:, j] >= 6) & (c[:, j] < len(bx[j]) - 7) for j in range(3)], axis=0))
        w, t = X.one_skin(w, t, 300)
        for j in range(3):
            for m in (lo[j], hi[j]):
                X.onto(w, t, (j, ax[j][0] + m * STEP), V, T)
        w, t = X.thinner(w, t, np.unique(X.rim(t)), 0.42)
        inlays.append((w, t, *X.Skin(bx, gf).learn(w)))
    # the rest of the face: a relief, in steps of the same size; its lines run along the edges of the box
    u, v = np.meshgrid(KU * STEP, KV * STEP, indexing="ij")
    Q = np.stack([SEAM + FACE, u, v], -1)
    iu, iv = np.meshgrid(KU[:-1], KV[:-1], indexing="ij")
    hole = (iu >= -BU) & (iu < BU) & (iv >= BV[0]) & (iv < BV[1])
    V2, T2 = sheet(Q, ~hole)
    V2, T2, _ = X.tidy(V2, T2)
    gap, moved = 0.0, []
    for at in ((1, -BU * STEP), (1, BU * STEP), (2, BV[0] * STEP), (2, BV[1] * STEP)):
        k, off = X.onto(V, T, at, V2, T2)
        moved.append(k)
        gap = max(gap, off)
    n0 = len(T) + len(T2)
    V, T = X.thinner(V, T, np.unique(X.rim(T)), 0.40)
    n, cav, open_ = X.Skin(ax, g).learn(V)
    # normals and hollows of the relief: off a grid too shallow to need one
    fu, fv = np.gradient(FACE.astype(float), STEP)
    V3, T3 = X.thinner(V2, T2, np.unique(X.rim(T2)), 0.34)
    at = lambda a, W: ndi.map_coordinates(a, [W[:, 1] / STEP - KU[0], W[:, 2] / STEP - KV[0]], order=1, mode="nearest")      # noqa: E731
    n3 = unit(np.stack([np.ones(len(V3)), -at(fu, V3), -at(fv, V3)], 1))
    soft, broad = ndi.gaussian_filter(FACE, 0.05 / STEP), ndi.gaussian_filter(FACE, 0.16 / STEP)
    cav3 = np.clip(0.5 + 9.0 * at(FACE - soft, V3) + 5.0 * at(FACE - broad, V3), 0, 1)
    far = ndi.gaussian_filter(FACE, 0.45 / STEP)
    open3 = np.clip(1.0 + 1.6 * np.minimum(at(FACE - far, V3), 0), 0.25, 1)
    ax3 = np.stack([T0, R0, U0])
    parts = []
    for W, t, m, c, o in [(V, T, n, cav, open_), (V3, T3, n3, cav3, open3)] + inlays:
        P = world(W[:, 0] - SEAM, W[:, 1], W[:, 2])
        N = m @ ax3
        s, a, b = into(P)
        inner = (s < ROOF_S + 0.3) & (X.outside(s, a, b) < 0.7)
        silt = np.where(inner & (b < 0), X.look(X.rel()["silt"], np.clip(s, 0, X.END), a, X.U[0], X.UT), 0.0)
        black = np.where(inner & (b > 0), X.look(X.rel()["black"], np.clip(s, 0, X.END), a, X.U[0], X.UT), np.clip(0.36 + 1.2 * f_(P, 3.5, 4641, 3), 0, 1) * 0.8)
        parts.append(dict(V=P, T=t, N=N, cav=np.maximum(c * (0.25 + 0.75 * o), X.DIM), silt=silt, black=black))
    s, a, b = into(parts[0]["V"])
    k = (s >= SEAM) & (s <= X.END)
    print("   shore: %d noses; %d triangles, %d when thinned; the two parts of the wall were at most %.0f mm apart; nearest to the free room %.0f mm outside of it; the roof ends at s %.2f, its edge at z %.2f" % (
        len(inlays), n0, len(T) + len(T3), gap * 1000, X.outside(s[k], a[k], b[k]).min() * 1000, ROOF_S, LIP[2]), flush=True)
    # the slope
    d, l = np.meshgrid(np.arange(-1.3, 9.41, 0.07), np.arange(-8.4, 8.41, 0.07), indexing="ij")
    z = ground(d, l)
    P = LIP * [1, 1, 0] + OUTWARD * d[..., None] + ASIDE * l[..., None] + [0, 0, 1] * z[..., None]
    W, t = sheet(P)
    zd, zl = np.gradient(z, 0.07)
    N = unit(-OUTWARD * zd[..., None] - ASIDE * zl[..., None] + np.array([0, 0, 1.0])).reshape(-1, 3)
    f = np.cross(W[t[:, 1]] - W[t[:, 0]], W[t[:, 2]] - W[t[:, 0]])
    if f[:, 2].sum() < 0:
        t = t[:, ::-1]
    foot = sm(-0.1, 0.9, d).ravel()
    grav = np.clip(0.35 + 1.4 * f_(W, 1.6, 4642, 3), 0, 1)
    slope = dict(V=W, T=t, N=N, cav=0.62 * (0.35 + 0.65 * foot), silt=np.clip(1 - grav, 0, 1), gravel=grav)
    st = boulders()
    X.write("Shore", [known(p) for p in parts + [slope] + st])
    return V, T, V3, T3


if __name__ == "__main__":
    build()
