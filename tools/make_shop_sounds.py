"""THE DROP - the sounds of mission 1.7 "The Corner Shop", worked out in numpy: export/audio/shop/S_TD_Shop_*.wav, 48 kHz, mono, 16 bit.

    python tools/make_shop_sounds.py [out folder]          (needs numpy and scipy; no recordings are used)

Made with the same tools as the bus's (make_bus_sounds.py: modes, bands, stick and slip). unreal/Python/td_ue_bus_sounds.py brings them in with
TD_SOUNDS=shop. Loop: S_TD_Shop_Winch.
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


def ringtone(rng):
    """The ringing tone at the caller's end, through a long line: 400 and 450 Hz, twice 0.4 s."""
    n = sec(1.15)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 400 * t) + np.sin(2 * np.pi * 450 * t + 0.6)
    x *= env(n, (0, 0), (0.012, 1), (0.40, 1), (0.415, 0), (0.60, 0), (0.612, 1), (1.0, 1), (1.015, 0), (1.15, 0))
    x = np.tanh(0.55 * x) + 0.012 * noise(n, rng)
    return fade(band(x, 320, 3300, 3), 0.004, 0.02)


def receiver(rng):
    """Somebody lifts it: the hook goes up, the handset knocks on something, and the line opens."""
    out = np.zeros(sec(1.1))
    for at, g, base in ((0.04, 1.0, 620), (0.10, 0.5, 900), (0.31, 0.7, 480), (0.36, 0.3, 760)):
        n = sec(0.16)
        k = modes(n, [(base, 0.05, 1.0), (base * 2.3, 0.03, 0.6), (base * 4.1, 0.02, 0.35)], rng) + 0.7 * noise(n, rng) * np.exp(-np.arange(n) / SR / 0.004)
        put(out, k, at, g)
    out += 0.05 * noise(len(out), rng) * env(len(out), (0, 0), (0.05, 1), (0.9, 0.8), (1.1, 0))
    return fade(band(out, 300, 3400, 3), 0.002, 0.08)


def shop_bell(rng):
    """A brass bell on a curved spring: the clapper strikes as long as the spring swings."""
    out = np.zeros(sec(3.4))
    at, gap, g = 0.0, 0.085, 1.0
    while g > 0.05:
        n = sec(1.5)
        f = 2140 * (1 + 0.002 * rng.standard_normal())
        s = modes(n, [(f, 0.9, 1.0), (f * 1.006, 0.8, 0.5), (f * 2.41, 0.55, 0.65), (f * 3.93, 0.32, 0.45), (f * 5.62, 0.2, 0.25)], rng)
        s[: sec(0.002)] += 0.8 * noise(sec(0.002), rng)
        put(out, s, at, g * rng.uniform(0.6, 1.0))
        at += gap * rng.uniform(0.8, 1.3)
        gap *= 1.06
        g *= 0.80
    return fade(room(out, rng, 0.3, 0.18, 0.5, 5200), 0.001, 0.2)


def slat(rng, size=1.0):
    n = sec(0.22)
    f = rng.uniform(380, 620) / size
    return modes(n, [(f, 0.10, 1.0), (f * 1.83, 0.08, 0.8), (f * 2.76, 0.07, 0.6), (f * 4.4, 0.05, 0.5), (f * 7.1, 0.03, 0.35)], rng, 0.002) + 0.35 * high(noise(n, rng), 1800) * np.exp(-np.arange(n) / SR / 0.012)


def shutter(rng):
    """Up a little, stuck, a jerk that does nothing, and then the rest of it."""
    out = np.zeros(sec(4.4))
    level = lambda t: float(np.interp(t, [0, 0.1, 0.75, 0.85, 1.35, 1.40, 1.55, 1.65, 2.05, 2.2, 3.7, 3.9], [0.2, 0.8, 0.7, 0, 0, 0.5, 0.4, 0, 0, 0.9, 1.0, 0]))      # noqa: E731
    t = 0.0
    while t < 3.9:
        a = level(t)
        if a > 0.02:
            put(out, slat(rng, rng.uniform(0.8, 1.3)), t, a * rng.uniform(0.3, 1.0))
        t += 1 / (13 + 12 * a) * rng.uniform(0.5, 1.5)
    n = len(out)
    a = np.array([level(k / 200) for k in range(int(n / SR * 200) + 2)])
    a = np.interp(np.arange(n) / SR, np.arange(len(a)) / 200, a)
    out += 0.55 * ring(jerks(rng, n, lambda s: 70, 0.9) * a, [(210, 0.16, 1.0), (470, 0.12, 0.8), (1130, 0.07, 0.5)]) / 3
    out += 0.12 * band(noise(n, rng), 900, 6000) * a
    put(out, slat(rng, 1.6), 0.80, 1.5)
    put(out, slat(rng, 1.5), 1.60, 1.2)
    return fade(room(out, rng, 0.4, 0.25, 0.9, 4000), 0.002, 0.2)


def shutter_stop(rng):
    out = np.zeros(sec(1.6))
    for at, g in ((0.0, 1.0), (0.07, 0.6), (0.16, 0.35), (0.27, 0.2)):
        put(out, slat(rng, 1.8), at, g)
    n = sec(1.0)
    put(out, modes(n, [(96, 0.35, 1.0), (163, 0.28, 0.8), (241, 0.2, 0.5)], rng), 0.0, 0.8)
    return fade(room(out, rng, 0.4, 0.3, 1.0, 3500), 0.001, 0.2)


def lid(rng):
    """The seal lets go, the hinge complains."""
    n = sec(1.1)
    out = 0.7 * band(noise(n, rng), 140, 900) * env(n, (0, 0), (0.02, 1), (0.11, 0.3), (0.2, 0), (1.1, 0))
    k = ring(jerks(rng, n, lambda t: 95 + 70 * t, 0.35), [(860, 0.04, 1.0), (1420, 0.03, 0.8), (2310, 0.025, 0.6), (3150, 0.02, 0.35)])
    out += 0.5 * k / np.abs(k).max() * env(n, (0, 0), (0.24, 0), (0.3, 0.6), (0.50, 0.2), (0.64, 0.7), (0.78, 0), (1.1, 0))
    put(out, modes(sec(0.2), [(130, 0.12, 1.0), (310, 0.08, 0.5)], rng), 0.80, 0.7)
    return fade(out, 0.002, 0.1)


def bag(seed, kind):
    """0: peas in a bag, 1: a carton of fish fingers, 2: tubs, 3: wrapped joints that weigh something."""
    rng = np.random.default_rng(seed)
    n = sec(1.5)
    out = np.zeros(n)
    lift = env(n, (0, 0), (0.05, 1), (0.45, 0.6), (0.7, 0.1), (0.85, 0), (1.5, 0))
    out += (0.55, 0.15, 0.2, 0.4)[kind] * high(noise(n, rng), 2600) * np.abs(low(noise(n, rng), 26)) * 14 * lift
    for _ in range((240, 40, 30, 20)[kind]):      # what is loose in it, or the frost
        a = rng.uniform(0.03, 0.75)
        put(out, modes(sec(0.05), [(rng.uniform(1500, 4200), 0.02, 1.0), (rng.uniform(700, 1500), 0.02, 0.5)], rng), a, 0.10 * rng.uniform(0.2, 1.0))
    base, g = ((210, 0.7), (260, 0.9), (170, 1.0), (92, 1.5))[kind]
    for i in range((1, 2, 3, 2)[kind]):
        k = modes(sec(0.25), [(base * rng.uniform(0.9, 1.1), 0.07, 1.0), (base * 2.6, 0.04, 0.5), (base * 5.2, 0.03, 0.25)], rng)
        k[: sec(0.004)] += noise(sec(0.004), rng) * 0.6
        put(out, k, 0.92 + 0.14 * i, g * (1.0 - 0.25 * i))
    return fade(out, 0.003, 0.1)


def slide(rng):
    """Forty kilos of freezer over wet lino: it sticks, lets go, and gathers way."""
    n = sec(1.9)
    a = env(n, (0, 0.2), (0.18, 0.9), (0.26, 0.4), (0.4, 0.8), (1.55, 1.0), (1.62, 0.0), (1.9, 0))
    out = ring(jerks(rng, n, lambda t: 38 + 22 * t, 0.6) * a, [(74, 0.22, 1.0), (118, 0.2, 0.9), (205, 0.15, 0.6), (392, 0.1, 0.35)])
    out /= np.abs(out).max()
    grit = band(noise(n, rng), 180, 1300) * a * (0.6 + 0.4 * np.clip(low(noise(n, rng), 14) * 40, -1, 1))
    out += 0.28 * grit / np.abs(grit).max() + 0.035 * high(noise(n, rng), 2800) * a / 3
    return fade(out, 0.01, 0.1)


def crash(rng):
    """It meets the shelves at the water's edge: a bump, tins, and a wave that goes to the door and comes back."""
    out = np.zeros(sec(4.2))
    n = sec(0.9)
    b = modes(n, [(58, 0.4, 1.3), (83, 0.35, 1.0), (141, 0.25, 0.8), (236, 0.16, 0.5), (510, 0.08, 0.35)], rng)
    b[: sec(0.01)] += 1.2 * noise(sec(0.01), rng)
    put(out, b, 0.0, 1.0)
    for _ in range(17):
        at = 0.05 + abs(rng.normal(0, 0.5))
        f = rng.uniform(900, 2300)
        put(out, modes(sec(0.25), [(f, 0.09, 1.0), (f * 1.7, 0.07, 0.7), (f * 2.9, 0.05, 0.4)], rng), at, 0.16 * rng.uniform(0.3, 1.0))
    m = len(out)
    w = band(noise(m, rng), 260, 2400) * env(m, (0, 0), (0.04, 1.0), (0.35, 0.45), (1.0, 0.16), (1.9, 0.20), (2.6, 0.07), (4.2, 0))
    for _ in range(70):      # drops and bubbles
        at, f = rng.uniform(0.1, 3.2), rng.uniform(500, 1900)
        k = sec(0.05)
        t = np.arange(k) / SR
        put(w, np.sin(2 * np.pi * (f * t + 0.5 * f * 6 * t * t)) * np.exp(-t / 0.012), at, 0.35 * rng.uniform(0.2, 1.0) * np.exp(-at / 2))
    return fade(room(out + 0.9 * w, rng, 0.4, 0.22, 0.9, 3600), 0.001, 0.4)


def hatch(rng):
    """A ring that is lifted, a hinge that has not been asked for years, and the leaf that falls back."""
    out = np.zeros(sec(2.4))
    put(out, modes(sec(0.4), [(1240, 0.2, 1.0), (2890, 0.14, 0.7), (4700, 0.1, 0.4)], rng), 0.02, 0.35)
    n = sec(0.75)
    put(out, ring(jerks(rng, n, lambda s: 26 + 24 * s, 0.7) * env(n, (0, 0), (0.08, 1), (0.6, 0.8), (0.75, 0)), [(310, 0.06, 1.0), (640, 0.05, 0.8), (1180, 0.04, 0.5)]), 0.12, 1.6)
    k = modes(sec(0.8), [(88, 0.25, 1.2), (152, 0.18, 1.0), (268, 0.12, 0.6), (530, 0.07, 0.35)], rng)
    k[: sec(0.006)] += noise(sec(0.006), rng)
    put(out, k, 0.88, 1.1)
    put(out, k, 1.02, 0.35)
    return fade(room(out, rng, 0.4, 0.25, 0.8, 2600), 0.002, 0.2)


def buzz(rng):
    """A telephone that shivers on old wood."""
    n = sec(1.7)
    t = np.arange(n) / SR
    a = env(n, (0, 0), (0.03, 1), (0.52, 1), (0.56, 0), (0.86, 0), (0.89, 1), (1.40, 1), (1.45, 0), (1.7, 0))
    x = np.sign(np.sin(2 * np.pi * 172 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 11 * t))
    body = ring(x * a, [(172, 0.05, 1.0), (344, 0.04, 0.8), (688, 0.03, 0.7), (1200, 0.02, 0.5)])
    rattle = high(noise(n, rng), 2200) * (np.sin(2 * np.pi * 172 * t) > 0.72) * a
    return fade(body / np.abs(body).max() + 0.22 * rattle, 0.004, 0.1)


def rise(rng):
    """The water comes up: something far below gives, pipes knock, and it gurgles through the shop."""
    n = sec(8.5)
    out = 0.9 * low(noise(n, rng), 90) * 6 * env(n, (0, 0), (0.6, 1), (3.0, 0.6), (8.5, 0))
    out += 0.30 * band(noise(n, rng), 220, 900) * (0.5 + 0.5 * np.abs(low(noise(n, rng), 3)) * 60) * env(n, (0, 0), (1.5, 0.5), (4.0, 0.7), (8.5, 0))
    for _ in range(120):
        at, f = rng.uniform(0.8, 7.6), rng.uniform(180, 760)
        k = sec(0.12)
        t = np.arange(k) / SR
        put(out, np.sin(2 * np.pi * (f * t + 0.5 * f * 5 * t * t)) * np.exp(-t / 0.03) * np.minimum(t / 0.004, 1), at, 0.35 * rng.uniform(0.2, 1.0))
    for at in (0.3, 0.52, 1.9, 2.05, 4.6):
        put(out, modes(sec(0.7), [(147, 0.3, 1.0), (402, 0.2, 0.7), (893, 0.14, 0.4)], rng), at, 0.5 * rng.uniform(0.5, 1.0))
    return fade(room(out, rng, 0.6, 0.3, 1.4, 1800), 0.05, 1.2)


def swirl(seed):
    """Something turns under the water and does not come up."""
    rng = np.random.default_rng(seed)
    n = sec(2.6)
    a = env(n, (0, 0), (0.35, 0.8), (0.7, 1.0), (1.3, 0.35), (2.6, 0))
    out = 0.8 * band(noise(n, rng), 160, 700) * a * (0.6 + 0.4 * np.sin(2 * np.pi * 2.3 * np.arange(n) / SR + rng.uniform(0, 6)))
    out += 1.6 * low(noise(n, rng), 70) * 5 * env(n, (0, 0), (0.25, 1), (0.8, 0.5), (1.6, 0), (2.6, 0))
    for _ in range(26):
        at, f = 0.4 + abs(rng.normal(0, 0.55)), rng.uniform(260, 900)
        k = sec(0.09)
        t = np.arange(k) / SR
        put(out, np.sin(2 * np.pi * (f * t + 0.5 * f * 7 * t * t)) * np.exp(-t / 0.02) * np.minimum(t / 0.004, 1), at, 0.3 * rng.uniform(0.2, 1.0))
    return fade(room(out, rng, 1.0, 0.5, 2.2, 1500), 0.04, 0.6)


def winch(rng):
    """The engine's winch, 90 m further up, and the line that sings a little."""
    n = sec(5.0)
    t = np.arange(n) / SR
    w = 1 + 0.004 * np.sin(2 * np.pi * 0.4 * t)
    ph = 2 * np.pi * np.cumsum(94 * w) / SR
    x = np.sin(ph) + 0.6 * np.sin(2 * ph + 0.4) + 0.35 * np.sin(3 * ph + 1.0) + 0.25 * np.sin(5 * ph) + 0.12 * np.sin(11 * ph + 0.3)
    x *= 1 + 0.12 * np.sin(2 * np.pi * 7.8 * t)
    x = low(x, 900) + 0.25 * band(noise(n, rng), 300, 1200)
    x += 0.10 * ring(jerks(rng, n, lambda s: 9, 0.8), [(620, 0.5, 1.0), (1490, 0.3, 0.4)])
    return loop(room(x, rng, 1.0, 0.5, 1.5, 1500)[: n], 0.5)


def crate(rng):
    """An old crate full of umbrellas changes hands."""
    out = np.zeros(sec(1.3))
    for at, g, f in ((0.0, 1.0, 190), (0.09, 0.6, 240), (0.42, 0.8, 165), (0.50, 0.4, 310)):
        k = modes(sec(0.3), [(f, 0.10, 1.0), (f * 2.2, 0.07, 0.8), (f * 3.7, 0.05, 0.45), (f * 6.4, 0.03, 0.25)], rng)
        k[: sec(0.003)] += noise(sec(0.003), rng) * 0.8
        put(out, k, at, g)
    for _ in range(15):
        f = rng.uniform(1200, 3600)
        put(out, modes(sec(0.2), [(f, 0.08, 1.0), (f * 1.9, 0.05, 0.6)], rng), rng.uniform(0.02, 0.8), 0.12 * rng.uniform(0.2, 1.0))
    return fade(out, 0.002, 0.1)


def torch(rng):
    n = sec(0.25)
    out = np.zeros(n)
    for at, f, g in ((0.01, 1900, 1.0), (0.035, 2700, 0.7)):
        k = modes(sec(0.06), [(f, 0.015, 1.0), (f * 0.42, 0.02, 0.8)], rng)
        k[: sec(0.001)] += noise(sec(0.001), rng)
        put(out, k, at, g)
    return fade(out, 0.001, 0.05)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio", "shop")
    os.makedirs(folder, exist_ok=True)
    r = lambda k: np.random.default_rng(1700 + k)      # noqa: E731
    for name, x, peak in (("Ring", ringtone(r(1)), -8), ("Lift", receiver(r(2)), -6), ("Bell", shop_bell(r(3)), -5), ("Shutter", shutter(r(4)), -3), ("ShutterStop", shutter_stop(r(5)), -4), ("Lid", lid(r(6)), -6),
                          ("Bag_01", bag(11, 0), -6), ("Bag_02", bag(12, 1), -6), ("Bag_03", bag(13, 2), -5), ("Bag_04", bag(14, 3), -4), ("Slide", slide(r(7)), -3), ("Crash", crash(r(8)), -2), ("Hatch", hatch(r(9)), -3),
                          ("Buzz", buzz(r(10)), -8), ("Rise", rise(r(11)), -4), ("Swirl_01", swirl(21), -7), ("Swirl_02", swirl(22), -7), ("Winch", winch(r(12)), -9), ("Crate", crate(r(13)), -5), ("Torch", torch(r(14)), -8)):
        write(folder, "S_TD_Shop_" + name, x, peak)
        print("%-14s %.2f s, rms %.1f dB" % (name, len(x) / SR, 20 * np.log10(np.sqrt((x ** 2).mean()) / np.abs(x).max())))


if __name__ == "__main__":
    main()
