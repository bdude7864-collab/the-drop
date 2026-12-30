"""The middle line of mission 2.5's drift, once for everybody (the rock, the level, the mission): unreal/Setup/M25_Drift.json.
points: every 0.25 m of t: [t, s, q, u, heading in degrees in the (s, q) plane], metres, in the frame of the old street. floor: metres over the deepest point."""
import json, math, sys
P = [(0, 16.65, -26.90, -4.6), (6, 10.65, -26.90, -4.6), (16, 2.46, -32.64, -5.7), (24, 0.39, -40.37, -7.2), (29, 1.26, -45.29, -7.2), (37, 7.39, -50.43, -5.9), (46, 16.08, -52.76, -5.6), (52, 21.88, -54.31, -5.6)]
R = 3.0
seg = []                      # pieces: line or arc, with the t they cover
n = len(P)
cut = [0.0] * n
for i in range(1, n - 1):
    a = math.atan2(P[i][2] - P[i - 1][2], P[i][1] - P[i - 1][1]); b = math.atan2(P[i + 1][2] - P[i][2], P[i + 1][1] - P[i][1])
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    cut[i] = R * abs(math.tan(d / 2))
def lerp(a, b, x): return a + (b - a) * x
def at(t):
    t = min(max(t, P[0][0]), P[-1][0])
    i = max(k for k in range(n - 1) if P[k][0] <= t + 1e-9)
    A, B = P[i], P[i + 1]
    L = math.hypot(B[1] - A[1], B[2] - A[2]); x = (t - A[0]) / (B[0] - A[0]); on = x * L
    for k, side in ((i, 1), (i + 1, -1)):
        away = on if side == 1 else L - on
        if 0 < k < n - 1 and away < cut[k]:
            O, Q, S = P[k - 1], P[k], P[k + 1]            # round the corner k: a parabola that touches both sides at the cut
            u = 0.5 + 0.5 * (away / cut[k]) * side        # 0 at the beginning of the bend, 1 at its end
            a = [lerp(Q[j], O[j], cut[k] / math.hypot(Q[1] - O[1], Q[2] - O[2])) for j in (1, 2)]
            b = [lerp(Q[j], S[j], cut[k] / math.hypot(Q[1] - S[1], Q[2] - S[2])) for j in (1, 2)]
            q = [(1 - u) ** 2 * a[j] + 2 * u * (1 - u) * Q[j + 1] + u * u * b[j] for j in (0, 1)]
            d = [2 * (1 - u) * (Q[j + 1] - a[j]) + 2 * u * (b[j] - Q[j + 1]) for j in (0, 1)]
            return q, math.degrees(math.atan2(d[1], d[0]))
    return [lerp(A[1], B[1], x), lerp(A[2], B[2], x)], math.degrees(math.atan2(B[2] - A[2], B[1] - A[1]))
def floor(t):
    def f(z):
        z = min(max(z, P[0][0]), P[-1][0])
        i = max(k for k in range(n - 1) if P[k][0] <= z + 1e-9)
        return lerp(P[i][3], P[i + 1][3], (z - P[i][0]) / (P[i + 1][0] - P[i][0]))
    return sum(f(t + d) for d in (-0.8, -0.4, 0.0, 0.4, 0.8)) / 5.0
pts = []
for k in range(int(P[-1][0] / 0.25) + 1):
    t = 0.25 * k
    (s, q), h = at(t)
    pts.append([t, round(s, 4), round(q, 4), round(floor(t), 4), round(h, 3)])
json.dump({"frame": "old street: s along the boards, q across, u up, metres; the pivot of SM_Under25_Drift is points[0]", "points": pts}, open(sys.argv[1], "w"), separators=(",", ":"))
step = [math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(pts, pts[1:])]
print(len(pts), "points, step %.3f to %.3f m, whole %.2f m" % (min(step), max(step), sum(step)), "deepest", min(p[3] for p in pts), [p for p in pts if p[0] in (15.0, 16.0, 24.0, 26.0, 40.0, 50.0)])
