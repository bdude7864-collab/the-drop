"""THE DROP - what Lena draws on the table in mission 4.1 with a finger wet from Eli's tea: the river, the roof that comes down to it, the passage under it, and the lake with the pipe in it.

    python tools/make_supplies41_drawing.py [out_dir]      -> export/supplies41/T_Supplies41_Draw.png, 1024 x 512: R how wet, G when it is drawn (0 to 1), B how fast it dries
"""
import os
import sys

import cv2
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "supplies41")
os.makedirs(OUT, exist_ok=True)
R = np.random.default_rng(41)
W, H = 1024, 512


def spline(P, n=90):
    P = np.array(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [P[-1:]])


# the floor of the river, down under the roof and up into the lake; then the roof; then the pipe that comes in from above
strokes = [([(40, 330), (190, 322), (300, 352), (400, 430), (540, 446), (640, 405), (720, 372), (850, 392), (985, 360)], 0.00, 0.46),
           ([(46, 214), (170, 206), (262, 262), (356, 356), (470, 392), (590, 366), (668, 300), (736, 190), (846, 118), (986, 104)], 0.50, 0.90),
           ([(870, 40), (872, 150), (876, 262)], 0.93, 1.0)]
wet, when, dry = np.zeros((H, W), np.float32), np.ones((H, W), np.float32), np.zeros((H, W), np.float32)
for P, a, b in strokes:
    S = spline(P)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
    N = int(L[-1] / 1.6)
    at = np.linspace(0, L[-1], N)
    X, Y = np.interp(at, L, S[:, 0]), np.interp(at, L, S[:, 1])
    w1 = cv2.GaussianBlur(R.normal(size=(1, N)).astype(np.float32), (0, 0), 16)[0]
    w2 = cv2.GaussianBlur(R.normal(size=(1, N)).astype(np.float32), (0, 0), 40)[0]
    w3 = cv2.GaussianBlur(R.normal(size=(1, N)).astype(np.float32), (0, 0), 40)[0]
    for i in range(N):
        s = i / (N - 1)
        r = 11.0 * (1 + 2.0 * w1[i]) * (0.72 + 0.28 * np.exp(-((s - 0.02) / 0.10) ** 2)) * (1.0 - 0.42 * s)      # the finger runs dry towards the end of a stroke
        x, y = X[i] + 26 * w2[i], Y[i] + 20 * w3[i]
        x0, x1, y0, y1 = max(int(x - 26), 0), min(int(x + 27), W), max(int(y - 26), 0), min(int(y + 27), H)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(xx - x, yy - y)
        k = np.clip((r - d) / 2.2 + 0.5, 0, 1).astype(np.float32)
        new = k > wet[y0:y1, x0:x1]
        when[y0:y1, x0:x1][new] = a + (b - a) * s
        wet[y0:y1, x0:x1] = np.maximum(wet[y0:y1, x0:x1], k)
        dry[y0:y1, x0:x1] = np.maximum(dry[y0:y1, x0:x1], k * (0.25 + 0.6 * s))
    # a drop where the finger comes down
    cv2.circle(wet, (int(X[0]), int(Y[0])), 13, 1.0, -1, cv2.LINE_AA)
    cv2.circle(when, (int(X[0]), int(Y[0])), 14, float(a), -1)
for _ in range(16):                                                # and some beside it
    x, y, r = R.integers(60, W - 60), R.integers(90, H - 40), R.uniform(1.5, 4.5)
    cv2.circle(wet, (x, y), int(round(r)), 0.9, -1, cv2.LINE_AA)
    cv2.circle(when, (x, y), int(round(r)) + 1, float(np.clip(x / W, 0, 0.95)), -1)
grain = cv2.GaussianBlur(R.normal(size=(H, W)).astype(np.float32), (0, 0), sigmaX=5.0, sigmaY=1.2)
wet *= np.clip(0.93 + 0.9 * grain, 0.6, 1.0)
img = np.dstack([dry, when, wet])                                  # cv2 writes blue first
cv2.imwrite(os.path.join(OUT, "T_Supplies41_Draw.png"), np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8))
print("T_Supplies41_Draw.png")
