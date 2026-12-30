"""THE DROP - the sounds of mission 1.8 "Cordon", worked out in numpy: export/audio/cordon/S_TD_Cordon_*.wav, 48 kHz, mono, 16 bit.

    python tools/make_cordon_sounds.py [out folder]          (needs numpy and scipy; no recordings are used)

Made with the same tools as the bus's (make_bus_sounds.py). unreal/Python/td_ue_bus_sounds.py brings them in with TD_SOUNDS=cordon. Loops: S_TD_Cordon_Van,
S_TD_Cordon_Morning.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bus_sounds as B  # noqa: E402
from make_bus_sounds import SR, band, fade, high, jerks, loop, low, modes, noise, put, ring, room, sec, write  # noqa: E402


def env(n, *points):
    """Straight lines through (seconds, level)."""
    t = np.arange(n) / SR
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def click(rng, tones, hard=0.0015, grit=0.7):
    n = sec(max(t60 for _, t60, _ in tones) * 1.4 + 0.02)
    k = modes(n, tones, rng)
    k[: sec(hard)] += grit * noise(sec(hard), rng)
    return k


def kara(rng):
    """The gate of a karabiner: the sleeve is spun open, the gate pressed in, off the eye, and it snaps to."""
    out = np.zeros(sec(0.95))
    at = 0.02
    for i in range(7):
        put(out, click(rng, [(5200 + 260 * i, 0.012, 0.4), (3100, 0.010, 0.25)], 0.0006), at, 0.22 * rng.uniform(0.6, 1.1))
        at += 0.030 * rng.uniform(0.85, 1.2)
    steel = lambda f: [(f, 0.10, 1.0), (f * 1.83, 0.07, 0.6), (f * 2.91, 0.045, 0.4), (f * 4.3, 0.03, 0.2)]      # noqa: E731
    put(out, click(rng, steel(2350)), 0.30, 0.55)
    scrape = high(noise(sec(0.11), rng), 2500) * jerks(rng, sec(0.11), lambda t: 260) * 6
    put(out, fade(ring(scrape, [(2900, 0.05, 1.0), (4700, 0.03, 0.6)]) / 60, 0.01, 0.05), 0.36, 0.8)
    put(out, click(rng, steel(2780)), 0.50, 1.0)
    put(out, click(rng, steel(1900)), 0.525, 0.45)
    return fade(room(out, rng, 0.4, 0.10, 0.6, 5200), 0.001, 0.1)


def nut(seed):
    """A sixth of a turn on a tight nut: the spanner bites, the thread creaks, the spanner comes off and is set again."""
    rng = np.random.default_rng(seed)
    n = sec(0.62)
    out = np.zeros(n)
    put(out, click(rng, [(1550, 0.05, 1.0), (3320, 0.03, 0.6), (5100, 0.02, 0.35)], 0.002), 0.015, 0.7)
    m = sec(0.27)
    creak = jerks(rng, m, lambda t: 70 + 90 * t / 0.27, 0.7) * env(m, (0, 0.3), (0.06, 1.0), (0.20, 0.8), (0.27, 0.0))
    put(out, ring(creak, [(740 * rng.uniform(0.94, 1.06), 0.05, 1.0), (1480, 0.035, 0.7), (2610, 0.02, 0.5), (4350, 0.012, 0.25)]) / 8, 0.045, 1.0)
    put(out, click(rng, [(2100, 0.03, 0.8), (4080, 0.02, 0.4)], 0.001), 0.36, 0.35)
    put(out, click(rng, [(1720, 0.045, 0.9), (3500, 0.03, 0.5)], 0.0015), 0.47, 0.5)
    return fade(room(out, rng, 0.4, 0.08, 0.5, 4600), 0.001, 0.08)


def hanger(rng):
    """The last thread, the nut in his palm, the plate off the stud, and both into the bag on his hip."""
    out = np.zeros(sec(1.5))
    at = 0.02
    for i in range(6):
        put(out, click(rng, [(3600 * rng.uniform(0.9, 1.1), 0.014, 0.6), (6100, 0.01, 0.3)], 0.0006), at, 0.25)
        at += 0.045 + 0.01 * i
    plate = [(1180, 0.24, 1.0), (2230, 0.17, 0.8), (3470, 0.12, 0.55), (5320, 0.07, 0.3)]
    put(out, click(rng, plate, 0.0015), 0.50, 0.55)
    put(out, click(rng, plate), 0.54, 0.25)
    m = sec(0.20)
    put(out, fade(band(noise(m, rng), 500, 3800) * env(m, (0, 0), (0.05, 1), (0.2, 0)), 0.01, 0.05), 0.78, 0.16)
    for t, g in ((0.90, 0.8), (0.945, 0.45), (1.02, 0.25)):
        put(out, click(rng, [(f * rng.uniform(0.96, 1.05), d * 0.5, a) for f, d, a in plate]), t, g)
    return fade(room(out, rng, 0.4, 0.09, 0.6, 5000), 0.001, 0.15)


def mud(seed):
    """Dry mud that comes away under a glove: a rub, crumbs, a lump that breaks off and falls."""
    rng = np.random.default_rng(seed)
    out = np.zeros(sec(1.25))
    m = sec(0.42)
    rub = band(noise(m, rng), 420, 3400) * jerks(rng, m, lambda t: 420, 0.9) * env(m, (0, 0), (0.05, 1), (0.30, 0.7), (0.42, 0))
    put(out, low(rub, 3600), 0.02, 2.2)
    for _ in range(26):
        s = click(rng, [(rng.uniform(900, 3600), 0.010, 0.7)], 0.001, 0.8)
        put(out, s, 0.12 + 0.75 * rng.random() ** 1.3, 0.10 * rng.uniform(0.3, 1.0))
    lump = sec(0.06)
    put(out, low(noise(lump, rng) * np.exp(-np.arange(lump) / SR / 0.012), 1500), 0.60 + 0.15 * rng.random(), 0.7)
    return fade(out, 0.004, 0.2)


def knock(rng):
    """One knock from far below: steel or bone on rock, and what sixty metres of hole make of it."""
    out = np.zeros(sec(2.8))
    n = sec(0.5)
    k = modes(n, [(92, 0.30, 1.0), (148, 0.22, 0.7), (263, 0.12, 0.45), (610, 0.05, 0.2)], rng)
    k[: sec(0.004)] += 0.6 * low(noise(sec(0.004), rng), 900)
    put(out, k, 0.02, 1.0)
    return fade(low(room(out, rng, 1.0, 0.75, 2.4, 900), 1400), 0.002, 0.5)


def tug(rng):
    """The rope is pulled through its edge above him: a groan of the sheath, the harness takes it, the gear on it jingles."""
    n = sec(0.85)
    out = np.zeros(n)
    m = sec(0.38)
    drive = jerks(rng, m, lambda t: 130 + 160 * np.sin(np.pi * min(t / 0.38, 1.0)), 0.6) * env(m, (0, 0), (0.08, 1), (0.28, 0.8), (0.38, 0))
    put(out, ring(drive, [(210, 0.06, 1.0), (388, 0.045, 0.8), (830, 0.025, 0.5), (1650, 0.015, 0.25)]) / 10, 0.01, 1.0)
    put(out, band(noise(m, rng), 700, 5200) * env(m, (0, 0), (0.07, 1), (0.38, 0)), 0.01, 0.10)
    thud = sec(0.14)
    put(out, low(noise(thud, rng) * np.exp(-np.arange(thud) / SR / 0.03), 240) * 5, 0.05, 0.8)
    for t, f in ((0.30, 2600), (0.345, 3300), (0.41, 2950), (0.52, 3500)):
        put(out, click(rng, [(f, 0.05, 0.7), (f * 1.9, 0.03, 0.4)], 0.0008), t, 0.16)
    return fade(out, 0.004, 0.12)


def run(rng):
    """The rope runs through the anchor for nearly a metre and comes tight: a hiss that climbs, a blow, everything on the harness."""
    n = sec(1.6)
    out = np.zeros(n)
    m = sec(0.43)
    t = np.arange(m) / SR
    hiss = noise(m, rng)
    hiss = band(hiss, 900, 3200) * (1 - t / 0.43) + 1.4 * band(hiss, 2200, 9000) * (t / 0.43)
    put(out, hiss * env(m, (0, 0), (0.05, 0.6), (0.38, 1.0), (0.43, 0.3)), 0.0, 0.5)
    buzz = jerks(rng, m, lambda s: 300 + 900 * s / 0.43, 0.5)
    put(out, ring(buzz, [(640, 0.02, 1.0), (1900, 0.012, 0.6)]) / 12, 0.0, 0.5)
    b = sec(0.5)
    blow = modes(b, [(64, 0.22, 1.0), (118, 0.16, 0.8), (240, 0.08, 0.4)], rng) + 2.0 * low(noise(b, rng) * np.exp(-np.arange(b) / SR / 0.02), 700)
    put(out, blow, 0.43, 1.0)
    for i in range(9):
        f = rng.uniform(2100, 4200)
        put(out, click(rng, [(f, 0.06, 0.7), (f * 1.7, 0.04, 0.4)], 0.0008), 0.45 + 0.42 * rng.random() ** 1.5, 0.22 * rng.uniform(0.4, 1.0))
    return fade(room(out, rng, 0.6, 0.16, 1.0, 3400), 0.004, 0.25)


def lorry(rng):
    """Up above, a diesel comes up the road, reverses with its beeper, the air brake lets go, a door."""
    n = sec(9.0)
    t = np.arange(n) / SR
    rev = np.interp(t, [0, 2.6, 3.4, 5.6, 6.2, 9], [15.5, 13.0, 9.5, 11.0, 9.2, 9.0])      # firing pairs a second
    phase = np.cumsum(rev) / SR
    beat = np.exp(-((phase % 1.0) / 0.16) ** 1.0) + 0.7 * np.exp(-(((phase * 1.0 + 0.5) % 1.0) / 0.13))
    engine = low(beat * (1 + 0.25 * low(noise(n, rng), 40) / 0.02 * 0.2) + 0.12 * noise(n, rng), 420)
    engine = ring(engine - engine.mean(), [(74, 0.10, 1.0), (131, 0.07, 0.7), (212, 0.05, 0.5), (390, 0.03, 0.25)])
    out = 0.03 * engine * env(n, (0, 0.05), (2.4, 0.9), (6.3, 1.0), (7.4, 0.9), (7.6, 0.25), (7.9, 0.0), (9, 0))
    for i in range(4):
        m = sec(0.42)
        b = np.sin(2 * np.pi * 1190 * np.arange(m) / SR) + 0.3 * np.sin(2 * np.pi * 2380 * np.arange(m) / SR)
        put(out, fade(b, 0.01, 0.02), 3.5 + 0.86 * i, 0.10)
    m = sec(0.8)
    put(out, fade(high(noise(m, rng), 1400) * np.exp(-np.arange(m) / SR / 0.22), 0.004, 0.1), 7.15, 0.35)
    d = sec(0.4)
    put(out, modes(d, [(88, 0.14, 1.0), (170, 0.10, 0.7), (420, 0.05, 0.4)], rng) + 1.2 * low(noise(d, rng) * np.exp(-np.arange(d) / SR / 0.015), 1200), 8.2, 0.55)
    return fade(low(room(out, rng, 1.0, 0.45, 1.8, 1700), 2600), 0.2, 0.4)


def gate(rng):
    """Two leaves of new plywood on steel posts: wheels over gravel, they meet, a bolt goes down, a chain."""
    out = np.zeros(sec(4.6))
    m = sec(2.3)
    roll = band(noise(m, rng), 180, 2400) * (0.4 + jerks(rng, m, lambda t: 60, 0.9) * 3) * env(m, (0, 0), (0.4, 0.7), (1.9, 1.0), (2.3, 0.2))
    put(out, roll, 0.0, 0.35)
    for at, g in ((2.36, 1.0), (2.47, 0.55)):
        d = sec(0.6)
        put(out, modes(d, [(71, 0.25, 1.0), (133, 0.20, 0.9), (287, 0.12, 0.6), (640, 0.06, 0.35)], rng) + 1.5 * low(noise(d, rng) * np.exp(-np.arange(d) / SR / 0.02), 1600), at, g)
    put(out, click(rng, [(820, 0.20, 1.0), (1730, 0.14, 0.7), (2900, 0.09, 0.4)]), 2.95, 0.5)
    at = 3.15
    for i in range(16):
        f = rng.uniform(1900, 4300)
        put(out, click(rng, [(f, 0.05, 0.7), (f * 1.6, 0.03, 0.5)], 0.0008), at, 0.22 * rng.uniform(0.4, 1.0))
        at += 0.045 * rng.uniform(0.6, 1.5)
    put(out, click(rng, [(1450, 0.06, 1.0), (3100, 0.04, 0.6)]), 4.0, 0.6)
    return fade(room(out, rng, 0.8, 0.22, 1.2, 3000), 0.02, 0.4)


def phone(rng):
    """An old mobile on the dashboard: it buzzes on the plastic and plays two notes that somebody chose years ago."""
    n = sec(1.9)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for at, f in ((0.02, 1318.5), (0.20, 1046.5), (0.38, 1318.5), (0.56, 1568.0), (0.92, 1318.5), (1.10, 1046.5), (1.28, 784.0)):
        m = sec(0.17)
        s = np.sign(np.sin(2 * np.pi * f * np.arange(m) / SR)) * 0.5 + np.sin(2 * np.pi * f * np.arange(m) / SR)
        put(out, fade(s, 0.003, 0.03), at, 0.5)
    out = band(out, 620, 5200, 3)
    motor = np.sin(2 * np.pi * 172 * t) * env(n, (0, 0), (0.03, 1), (1.45, 1), (1.5, 0), (1.9, 0))
    rattle = ring(np.maximum(0, motor - 0.55) * (1 + 0.6 * noise(n, rng)), [(310, 0.02, 1.0), (980, 0.012, 0.5), (2150, 0.008, 0.3)])
    return fade(out + 0.10 * motor + 0.09 * rattle, 0.002, 0.05)


def answer(rng):
    """The button, his sleeve, and a line that opens on somebody else's quiet room."""
    out = np.zeros(sec(1.2))
    put(out, click(rng, [(2400, 0.012, 0.8), (4100, 0.008, 0.4)], 0.0012), 0.03, 0.8)
    m = sec(0.3)
    put(out, band(noise(m, rng), 300, 2600) * env(m, (0, 0), (0.1, 1), (0.3, 0)), 0.08, 0.12)
    m = sec(0.8)
    put(out, band(noise(m, rng), 320, 3300, 3) * env(m, (0, 0), (0.02, 1), (0.5, 0.7), (0.8, 0)), 0.38, 0.06)
    return fade(out, 0.002, 0.1)


def drops(rng, n, rate, lo, hi, t60):
    out = np.zeros(n)
    k = int(n / SR * rate)
    for i in rng.integers(0, n - sec(0.08), k):
        f = lo * (hi / lo) ** rng.random()
        m = sec(0.05)
        s = np.sin(2 * np.pi * f * np.arange(m) / SR) * np.exp(-6.91 * np.arange(m) / SR / t60)
        out[i:i + m] += s * rng.random() ** 3
    return out


def van(rng):
    """Rain on the roof of a parked van, from inside, and once a car on the wet road. A loop of 16 s."""
    n = sec(17.0)
    sheet = ring(drops(rng, n, 260, 300, 1500, 0.02), [(180, 0.05, 0.8), (330, 0.04, 0.6), (560, 0.03, 0.4)]) / 14
    hiss = band(noise(n, rng), 500, 3800) * 0.035 * (1 + 0.25 * np.clip(low(noise(n, rng), 0.6) * 60, -1, 1))
    t = np.arange(n) / SR
    car = band(noise(n, rng), 220, 1700) * np.exp(-((t - 9.0) / 1.7) ** 2) * 0.16
    return loop(low(0.5 * sheet + hiss + car, 4200), 1.0)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio", "cordon")
    os.makedirs(folder, exist_ok=True)
    r = lambda k: np.random.default_rng(1800 + k)      # noqa: E731
    for name, x, peak in (("Kara", kara(r(1)), -6), ("Nut_01", nut(1811), -7), ("Nut_02", nut(1812), -7), ("Nut_03", nut(1813), -7), ("Hanger", hanger(r(2)), -5),
                          ("Mud_01", mud(1821), -8), ("Mud_02", mud(1822), -8), ("Mud_03", mud(1823), -7), ("Knock", knock(r(3)), -3), ("Tug", tug(r(4)), -5), ("Run", run(r(5)), -2),
                          ("Lorry", lorry(r(6)), -4), ("Gate", gate(r(7)), -3), ("Ring", phone(r(8)), -6), ("Answer", answer(r(9)), -10), ("Van", van(r(10)), -12)):
        write(folder, "S_TD_Cordon_" + name, x, peak)
        print("%-10s %.2f s, rms %.1f dB" % (name, len(x) / SR, 20 * np.log10(np.sqrt((x ** 2).mean()) / np.abs(x).max())))


if __name__ == "__main__":
    main()
