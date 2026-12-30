"""THE DROP - paper and searching sounds, synthesised (export/audio/papers/*.wav, 48 kHz mono).

Paper is a stream of tiny buckling clicks: dense, bright and crisp for new paper, sparse and dull for damp 1890s paper,
glassy and high for a plastic sample bag. A steel plate is a scrape with a ring; an ammo can is a latch, a lid on its
hinge and a rummage.

    python tools/make_paper_sounds.py [out_dir]
"""
import os, sys, wave
import numpy as np
from scipy import signal

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "audio", "papers")
rng = np.random.default_rng(1894)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def env(n, attack, release):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.clip((t[-1] - t) / max(release, 1e-4), 0, 1)
    return a * r


def crinkle(dur, density, bright, dull=0.0, gusts=3):
    """Buckling clicks in bursts, the way a hand works a sheet."""
    n = int(dur * SR)
    x = np.zeros(n)
    t = np.arange(n) / SR
    burst = np.zeros(n)
    for _ in range(gusts):                              # where the hand squeezes
        c, w = rng.uniform(min(0.08, dur * 0.3), max(dur - 0.08, dur * 0.7)), rng.uniform(0.04, 0.16)
        burst += np.exp(-((t - c) / w) ** 2)
    burst = np.clip(burst, 0, 1)
    p = density / SR * (0.15 + 0.85 * burst)
    hits = rng.random(n) < p
    x[hits] = rng.uniform(-1, 1, hits.sum()) * (0.3 + 0.7 * rng.random(hits.sum()) ** 2)
    k = np.exp(-np.arange(int(0.0025 * SR)) / (0.0004 * SR))   # each click rings for a couple of ms
    x = np.convolve(x, k)[:n]
    x = bp(x, 900 if not dull else 400, bright)
    x += 0.05 * bp(rng.standard_normal(n), 2000, min(bright, 9000)) * burst   # rustle bed
    if dull:
        x = lp(x, 9000 * (1 - dull) + 1500)
    return x


def tear(dur):                                          # small tears in damp paper
    n = int(dur * SR)
    x = rng.standard_normal(n) * (rng.random(n) < 0.08)
    return bp(x, 600, 4000) * env(n, 0.005, dur * 0.6)


def thump(dur, f, decay):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / decay) + 0.3 * bp(rng.standard_normal(n), 200, 1200) * np.exp(-t / (decay * 0.3))


def ring(dur, freqs, decay):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / (decay * rng.uniform(0.6, 1.2))) / len(freqs) for f in freqs)


def place(dst, src, at):
    i = int(at * SR)
    m = min(len(src), len(dst) - i)
    dst[i:i + m] += src[:m]


def norm(x, peak_db=-3.0):
    x = x - np.mean(x)
    return x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)


def save(name, x, peak_db=-3.0):
    os.makedirs(OUT, exist_ok=True)
    x = norm(x, peak_db)
    n = int(0.004 * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    print("wrote", name, "%.2f s" % (len(x) / SR))


def main():
    x = crinkle(0.75, 2600, 9500, gusts=3) * env(int(0.75 * SR), 0.01, 0.25)
    save("S_TD_Paper_Pickup", x)

    x = crinkle(0.9, 900, 5000, dull=0.6, gusts=2) * env(int(0.9 * SR), 0.02, 0.3)
    x += 0.6 * tear(0.9)
    save("S_TD_Paper_Old", x, -5.0)

    n = int(1.0 * SR)                                   # sealed bag: glassy crinkle, then the zip seal
    x = crinkle(1.0, 3800, 14000, gusts=4) * env(n, 0.01, 0.2) * 0.8
    zip_ = np.zeros(n)
    teeth = np.arange(int(0.62 * SR), int(0.86 * SR), int(SR / 260))
    zip_[teeth] = rng.uniform(0.5, 1, len(teeth))
    zip_ = bp(np.convolve(zip_, np.exp(-np.arange(80) / 12.0))[:n], 1500, 7000)
    save("S_TD_Paper_Bag", x + zip_ * 0.9)

    n = int(0.9 * SR)                                   # plate: a scrape across steel, a ring, a tap
    t = np.arange(n) / SR
    scrape = bp(rng.standard_normal(n), 1800, 5200) * np.exp(-((t - 0.25) / 0.14) ** 2)
    x = scrape * 0.7 + 0.35 * ring(0.9, (1730, 2890, 4410), 0.35)
    place(x, ring(0.4, (2100, 3500), 0.12) * 0.6, 0.55)
    save("S_TD_Plate_Scrape", x, -6.0)

    x = crinkle(0.55, 1800, 8000, gusts=2) * env(int(0.55 * SR), 0.01, 0.2)
    place(x, 0.5 * thump(0.15, 140, 0.03), 0.42)        # into a chest pocket
    save("S_TD_Paper_PutAway", x, -5.0)

    n = int(0.42 * SR)                                  # journal page: a stiff sheet swept over
    t = np.arange(n) / SR
    whoosh = bp(rng.standard_normal(n), 400, 3000) * np.exp(-((t - 0.14) / 0.07) ** 2)
    x = whoosh * 0.6 + crinkle(0.42, 700, 7000, gusts=1) * 0.5
    place(x, 0.3 * thump(0.12, 110, 0.02), 0.26)
    save("S_TD_Journal_Page", x, -7.0)

    n = int(1.5 * SR)                                   # ammo can: latch, lid on its hinge, a rummage
    x = np.zeros(n)
    place(x, 0.9 * ring(0.25, (1200, 2650, 4100), 0.05), 0.05)
    place(x, 0.6 * thump(0.2, 180, 0.03), 0.05)
    hinge = bp(rng.standard_normal(int(0.3 * SR)), 300, 1600) * env(int(0.3 * SR), 0.05, 0.1) * 0.5
    place(x, hinge, 0.18)
    place(x, 0.7 * ring(0.4, (620, 1440, 2310), 0.09), 0.46)   # lid hits its stop
    place(x, thump(0.3, 95, 0.05), 0.46)
    for k in range(7):                                  # hand through cloth, tape rolls and loose parts
        a = 0.62 + k * 0.11 + rng.uniform(-0.03, 0.03)
        place(x, crinkle(0.12, 1500, 6000, gusts=1) * 0.5, a)
        if k % 2:
            place(x, 0.35 * ring(0.12, (2900 + rng.uniform(-400, 400), 5100), 0.03), a + 0.04)
    save("S_TD_Search_Can", x, -4.0)


if __name__ == "__main__":
    main()
