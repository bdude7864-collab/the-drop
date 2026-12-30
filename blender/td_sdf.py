# ==========================================================================
#  THE DROP  -  signed-distance sculpting for organic assets (numpy)
#
#  Shapes are combined with smooth union / smooth subtraction (Inigo Quilez's
#  polynomial smin), so muscles flow into each other and hollows (temples,
#  eye sockets, flanks) are carved with soft edges, the way a sculptor works.
#  Each primitive only touches the voxels inside its own bounds, so hundreds
#  of shapes on a 2.5 mm grid stay fast. Meshing: scikit-image marching cubes.
# ==========================================================================
import numpy as np


class RoundCone:
    """Capsule with different end radii (exact distance)."""
    def __init__(self, a, b, r1, r2):
        self.a, self.b, self.r1, self.r2 = np.array(a, float), np.array(b, float), float(r1), float(r2)

    def bbox(self):
        return np.minimum(self.a - self.r1, self.b - self.r2), np.maximum(self.a + self.r1, self.b + self.r2)

    def dist(self, P):
        a, b, r1, r2 = self.a, self.b, self.r1, self.r2
        ba = b - a
        l2 = float(ba @ ba)
        rr = r1 - r2
        a2 = l2 - rr * rr
        il2 = 1.0 / l2
        pa = P - a
        y = pa @ ba
        z = y - l2
        q = pa * l2 - y[..., None] * ba
        x2 = np.einsum('...i,...i->...', q, q)
        y2, z2 = y * y * l2, z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - r1
        return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2,
                        np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1, d3))


class Ellipsoid:
    """Ellipsoid (bound-corrected approximate distance). R: 3x3, columns are its local axes."""
    def __init__(self, c, r, R=None):
        self.c, self.r = np.array(c, float), np.maximum(np.array(r, float), 1e-5)
        self.R = np.eye(3) if R is None else np.array(R, float)

    def bbox(self):
        h = np.abs(self.R) @ self.r
        return self.c - h, self.c + h

    def dist(self, P):
        q = (P - self.c) @ self.R
        k0 = np.linalg.norm(q / self.r, axis=-1)
        k1 = np.linalg.norm(q / (self.r * self.r), axis=-1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


class Grid:
    def __init__(self, lo, hi, h, far=0.05):
        self.lo, self.h = np.array(lo, float), float(h)
        self.shape = tuple(int(np.ceil((hi[i] - lo[i]) / h)) + 1 for i in range(3))
        self.F = np.full(self.shape, far, np.float32)
        self.ops = 0

    def _region(self, bmin, bmax):
        i0 = np.maximum(np.floor((bmin - self.lo) / self.h).astype(int), 0)
        i1 = np.minimum(np.ceil((bmax - self.lo) / self.h).astype(int) + 1, self.shape)
        if np.any(i1 <= i0):
            return None, None
        axes = [self.lo[j] + self.h * np.arange(i0[j], i1[j]) for j in range(3)]
        P = np.stack(np.meshgrid(*axes, indexing='ij'), -1)
        return tuple(slice(i0[j], i1[j]) for j in range(3)), P

    def add(self, prim, k=0.0, sub=False):
        lo, hi = prim.bbox()
        pad = k + 2.5 * self.h
        sl, P = self._region(lo - pad, hi + pad)
        if sl is None:
            return
        d = prim.dist(P).astype(np.float32)
        F = self.F[sl]
        if sub:
            self.F[sl] = -smin(-F, d, k) if k > 0 else np.maximum(F, -d)
        else:
            self.F[sl] = smin(F, d, k) if k > 0 else np.minimum(F, d)
        self.ops += 1

    def mesh(self):
        from skimage.measure import marching_cubes
        v, f, _, _ = marching_cubes(self.F, level=0.0, spacing=(self.h,) * 3, allow_degenerate=False)
        return v + self.lo, f


def _sample(g, P):
    P = np.atleast_2d(np.asarray(P, float))
    u = (P - g.lo) / g.h
    i = np.clip(np.floor(u).astype(int), 0, np.array(g.shape) - 2)
    f = np.clip(u - i, 0.0, 1.0)
    out = np.zeros(len(P))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out += w * g.F[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
    return out


def ray_surface(g, p0, d, max_dist=0.12):
    """First crossing from inside (F<0) to outside along d; None if it never leaves solid."""
    p0, d = np.asarray(p0, float), np.asarray(d, float) / np.linalg.norm(d)
    ts = np.arange(0.0, max_dist, g.h * 0.5)
    vals = _sample(g, p0[None, :] + ts[:, None] * d[None, :])
    inside = np.where(vals < 0)[0]
    if len(inside) == 0:
        return None
    out = np.where((vals[:-1] < 0) & (vals[1:] >= 0))[0]
    out = out[out >= inside[0]]
    if len(out) == 0:
        return None
    k = out[0]
    t = ts[k] + (ts[k + 1] - ts[k]) * vals[k] / (vals[k] - vals[k + 1])
    return p0 + d * t


def normal_at(g, p):
    e = g.h
    p = np.asarray(p, float)
    n = np.array([_sample(g, [p + np.eye(3)[j] * e])[0] - _sample(g, [p - np.eye(3)[j] * e])[0] for j in range(3)])
    return n / max(np.linalg.norm(n), 1e-9)


Grid.sample = _sample
Grid.ray_surface = ray_surface
Grid.normal_at = normal_at
