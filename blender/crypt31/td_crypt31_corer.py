"""The drill of 3.1 with a core bit in its chuck, for the core that he takes out of the ring in 3.5: a tube of 32 mm with a crown of
diamond that leaves 26 mm of rock standing in it. Runs inside Blender and needs nothing else:

  tools\\td model blender/crypt31/td_crypt31_corer.py        (then unreal/Python/td_ue_crypt31.py)

It takes export/crypt31/SM_Crypt31_Drill.fbx, leaves out the 10 mm bit and writes SM_Crypt31_DrillCore.fbx beside it. The origin stays where the tip
of the bit was, and the crown stands 45 mm in front of it: hands that hold the one drill hold the other one too.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import td_fbx                                                          # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "export", "crypt31")
FRONT = 0.045                                                          # m in front of the origin
# along the axis and out from it: the shank, the nut, the tube, the crown, and back inside the tube to its floor
TURNED = [(-0.124, 0.0048), (-0.080, 0.0048), (-0.080, 0.0108), (-0.067, 0.0108), (-0.0645, 0.0150), (-0.0625, 0.0158), (0.0335, 0.0158), (0.0340, 0.0167), (FRONT - 0.0008, 0.0167),
          (FRONT, 0.0160), (FRONT, 0.0139), (FRONT - 0.0008, 0.0132), (0.012, 0.0132), (-0.058, 0.0132), (-0.058, 0.0)]
ROUND, SLOTS = 72, 6                                                   # corners round it; gaps in the crown for the dust


def corer(U0, U1):
    """Corners, normals and UVs of the core bit, three to a triangle."""
    P, N, W = [], [], []
    run = np.concatenate([[0.0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(TURNED, TURNED[1:])])])
    run /= run[-1]
    slot = [(i % (ROUND // SLOTS)) < 2 for i in range(ROUND + 1)]

    def x_of(k, i):
        x = TURNED[k][0]
        return min(x, FRONT - 0.0065) if slot[i % ROUND] and x > 0.040 else x
    for k, (a, b) in enumerate(zip(TURNED, TURNED[1:])):
        d = np.array([b[0] - a[0], b[1] - a[1]])
        d /= max(np.hypot(*d), 1e-9)
        for i in range(ROUND):
            t = [2 * np.pi * (i + e) / ROUND for e in (0, 1)]
            q, n, w = [], [], []
            for kk, e in ((k, 0), (k, 1), (k + 1, 1), (k + 1, 0)):
                c, s = np.cos(t[e]), np.sin(t[e])
                r = TURNED[kk][1]
                q.append((x_of(kk, i + e), r * c, r * s))
                n.append((-d[1], d[0] * c, d[0] * s))
                w.append((U0[0] + (U1[0] - U0[0]) * (i + e) / ROUND, U0[1] + (U1[1] - U0[1]) * run[kk]))
            for tri in ((0, 1, 2), (0, 2, 3)):
                p = np.array([q[j] for j in tri])
                if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-12:
                    continue
                P.append(p)
                N.append([n[j] for j in tri])
                W.append([w[j] for j in tri])
    P, N, W = np.array(P), np.array(N), np.array(W)
    turn = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N.sum(1)).sum(1) < 0
    for A in (P, N, W):
        A[turn] = A[turn][:, ::-1]
    return P, N, W


def main():
    root, version, g = td_fbx.read(os.path.join(OUT, "SM_Crypt31_Drill.fbx"))
    V, T = td_fbx.get(g, b"Vertices", 3).astype(float), td_fbx.triangles(g)
    n = td_fbx.get(g, b"Normals", 3, b"LayerElementNormal").astype(float)[td_fbx.get(g, b"NormalsIndex", 0, b"LayerElementNormal")].reshape(-1, 3, 3)
    w = td_fbx.get(g, b"UV", 2, b"LayerElementUV").astype(float)[td_fbx.get(g, b"UVIndex", 0, b"LayerElementUV")].reshape(-1, 3, 2)
    P = V[T]
    bit = (np.hypot(P[:, :, 1], P[:, :, 2]).max(1) < 0.0056) & (P[:, :, 0].min(1) > -0.1245)
    mid = bit & (P[:, :, 0].min(1) > -0.08) & (P[:, :, 0].max(1) < -0.02)
    c = w[mid].mean(1)
    steel = np.percentile(c, 12, axis=0), np.percentile(c, 88, axis=0)        # its bright steel on the texture
    P2, N2, W2 = corer(*steel)
    P, n, w = np.concatenate([P[~bit], P2]), np.concatenate([n[~bit], N2]), np.concatenate([w[~bit], W2])
    V, at = np.unique(P.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    T = at.reshape(-1, 3)
    p = T.copy()
    p[:, 2] = -p[:, 2] - 1
    count = np.arange(3 * len(T))
    td_fbx.put(g, b"Vertices", V)
    td_fbx.put(g, b"PolygonVertexIndex", p)
    g.elems[:] = [k for k in g.elems if k.id != b"Edges"]
    td_fbx.put(g, b"Normals", n, b"LayerElementNormal")
    td_fbx.put(g, b"NormalsIndex", count, b"LayerElementNormal")
    td_fbx.put(g, b"UV", w, b"LayerElementUV")
    td_fbx.put(g, b"UVIndex", count, b"LayerElementUV")
    td_fbx.put(g, b"Smoothing", np.ones(len(T), int), b"LayerElementSmoothing")
    path = os.path.join(OUT, "SM_Crypt31_DrillCore.fbx")
    td_fbx.write(path, root, version)
    print("[TD corer] %d triangles out, %d in, now %d; steel at %s to %s: %s" % (bit.sum(), len(P2), len(T), steel[0].round(3), steel[1].round(3), path))


main()
