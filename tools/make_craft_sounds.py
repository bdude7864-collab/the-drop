"""THE DROP - crafting, lamp and thrown-light sounds, synthesised (no recordings, nothing downloaded).

    python tools/make_craft_sounds.py     -> export/audio/S_TD_*.wav (48 kHz, 16-bit mono)

What each one is, physically:
  Craft_Tape      duct tape pulled off the roll: the adhesive lets go in stick-slip bursts (a crackle whose rate rises
                  with the pull), then the cloth backing tears across with a short snap
  Craft_Cloth     a rag torn into strips: woven fibres parting, a fibrous crackle in a band-passed noise swell, twice
  Treat_Wrapper   a dressing's sterile wrapper torn open (crinkly film) and a strip of tape smoothed down
  Craft_Stow      the finished thing pushed into the pack: canvas rustle and a dull knock against what's inside
  Flare_Strike    the striker cap scraped across the flare's head, a sputter, then the burn catching with a soft whoomph
  Flare_Loop      a flare burning: a fierce rushing hiss with crackles and sputters; a seamless 3 s loop
  Lure_Click      the lure's relay ticking over: a sharp small click with a tinny ring
  Lamp_Switch     the head lamp's push switch: press and release, two small plastic clicks
  Lamp_Swap       the battery cap unscrewed (a gritty thread), the old cell out, a new one rattling in, the cap snugged
  Bench_Work      working at the bench: a file rasping on steel in strokes and a ratchet turning a few clicks
Replace with field recordings when there are some; the names and the Unreal hooks stay.
"""
import os
import wave

import numpy as np

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
RNG = np.random.default_rng(20261210)


def bandpass(x, lo, hi):
    """Zero-phase band-pass by FFT masking with soft edges (fine for synthesis, not for real-time)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    X = np.fft.rfft(x)
    edge = lambda f0, w: 0.5 * (1 + np.tanh((f - f0) / w))
    X *= edge(lo, lo * 0.15 + 1) * (1 - edge(hi, hi * 0.15 + 1))
    return np.fft.irfft(X, n)


def noise(sec):
    return RNG.standard_normal(int(sec * RATE))


def env(n, attack, release, hold=None):
    t = np.arange(n) / RATE
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    end = n / RATE
    r = np.clip((end - t) / max(release, 1e-4), 0, 1)
    return a * r


def ring(sec, freqs, decay, amp=1.0):
    t = np.arange(int(sec * RATE)) / RATE
    out = np.zeros_like(t)
    for i, f in enumerate(freqs):
        out += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6.28)) * np.exp(-t / (decay / (1 + 0.4 * i))) / (1 + i)
    return out * amp


def click(sec, lo, hi, decay):
    n = int(sec * RATE)
    x = bandpass(noise(sec), lo, hi)
    return x * np.exp(-np.arange(n) / RATE / decay)


def mix(*parts):
    """Sum sounds of different lengths, from their starts."""
    out = np.zeros(max(len(p) for p in parts))
    for p in parts:
        out[: len(p)] += p
    return out


def place(dst, src, at):
    i = int(at * RATE)
    j = min(len(dst), i + len(src))
    if i < len(dst):
        dst[i:j] += src[: j - i]


def crackle(sec, rate_from, rate_to, lo, hi, depth=1.0):
    """Stick-slip: a train of tiny impulses whose rate sweeps, filtered into a dry crackle."""
    n = int(sec * RATE)
    rate = np.linspace(rate_from, rate_to, n)
    p = rate / RATE * RNG.uniform(0.6, 1.4, n)
    imp = (RNG.random(n) < p).astype(float) * RNG.uniform(0.3, 1.0, n)
    return bandpass(imp, lo, hi) * depth


def norm(x, peak_db=-3.0):
    peak = np.max(np.abs(x)) + 1e-9
    return x / peak * (10 ** (peak_db / 20.0))


def save(name, x, peak_db=-3.0, fade=0.004):
    x = norm(x, peak_db)
    k = int(fade * RATE)
    if k > 0 and len(x) > 2 * k:
        x[:k] *= np.linspace(0, 1, k)
        x[-k:] *= np.linspace(1, 0, k)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return name


def tape():
    x = np.zeros(int(1.0 * RATE))
    pull = crackle(0.62, 300, 2600, 900, 9000) * env(int(0.62 * RATE), 0.03, 0.08)
    pull += 0.25 * bandpass(noise(0.62), 2500, 9000) * env(int(0.62 * RATE), 0.05, 0.1)   # the film peeling
    place(x, pull, 0.02)
    snap = mix(click(0.12, 1200, 7000, 0.02), 0.6 * crackle(0.12, 4000, 1500, 1500, 8000))    # backing torn across
    place(x, snap, 0.70)
    return x


def cloth():
    x = np.zeros(int(1.2 * RATE))
    for at, dur in ((0.02, 0.38), (0.55, 0.5)):
        n = int(dur * RATE)
        body = bandpass(noise(dur), 700, 6000) * env(n, 0.04, 0.12) * 0.5
        fibres = crackle(dur, 600, 1800, 800, 7000, 0.9) * env(n, 0.02, 0.1)
        place(x, body + fibres, at)
    return x


def wrapper():
    x = np.zeros(int(1.4 * RATE))
    film = crackle(0.45, 900, 300, 2000, 12000) * env(int(0.45 * RATE), 0.01, 0.2)
    place(x, film, 0.0)
    place(x, 0.6 * tape()[: int(0.8 * RATE)], 0.55)
    return x


def stow():
    x = np.zeros(int(0.7 * RATE))
    rustle = bandpass(noise(0.4), 300, 4000) * env(int(0.4 * RATE), 0.05, 0.2) * 0.5
    rustle += crackle(0.4, 200, 500, 500, 5000, 0.5)
    place(x, rustle, 0.0)
    knock = bandpass(noise(0.08), 90, 700) * np.exp(-np.arange(int(0.08 * RATE)) / RATE / 0.018)
    place(x, knock * 1.6, 0.32)
    return x


def flare_burn(sec):
    n = int(sec * RATE)
    rush = bandpass(noise(sec), 900, 9000) * 0.6 + bandpass(noise(sec), 120, 900) * 0.35
    mod = 1 + 0.25 * bandpass(noise(sec), 2, 14)                 # the flame breathing
    pops = crackle(sec, 25, 25, 600, 7000, 2.5)                  # sputters and crackles
    return rush * mod + pops


def flare_strike():
    x = np.zeros(int(1.6 * RATE))
    scrape = mix(bandpass(noise(0.22), 1500, 9000) * env(int(0.22 * RATE), 0.01, 0.06), crackle(0.22, 900, 900, 1500, 9000))
    place(x, scrape, 0.0)
    place(x, 0.7 * crackle(0.25, 60, 200, 800, 8000), 0.22)            # sputter
    n = int(1.1 * RATE)
    whoomph = bandpass(noise(1.1), 80, 1500) * env(n, 0.06, 0.6) * 1.2
    catch = flare_burn(1.1) * np.clip(np.arange(n) / RATE / 0.5, 0, 1) * env(n, 0.01, 0.4)
    place(x, whoomph + catch, 0.4)
    return x


def flare_loop(sec=3.0):
    """Seamless: synthesise a little longer and crossfade the tail into the head."""
    over = 0.25
    x = flare_burn(sec + over)
    n, k = int(sec * RATE), int(over * RATE)
    fade = np.linspace(0, 1, k)
    head = x[:k] * fade + x[n:n + k] * (1 - fade)
    return np.concatenate([head, x[k:n]])


def lure_click():
    x = np.zeros(int(0.12 * RATE))
    place(x, click(0.02, 2000, 12000, 0.003), 0.0)
    place(x, 0.25 * ring(0.1, [3200, 5150, 7400], 0.02), 0.002)
    return x


def lamp_switch():
    x = np.zeros(int(0.25 * RATE))
    for at, amp in ((0.0, 1.0), (0.11, 0.6)):
        place(x, amp * mix(click(0.015, 1500, 9000, 0.0025), 0.2 * ring(0.04, [2700, 4300], 0.008)), at)
    return x


def lamp_swap():
    x = np.zeros(int(3.2 * RATE))
    for i in range(5):                                              # the cap unscrewed: gritty thread, a few turns
        place(x, 0.5 * crackle(0.18, 400, 700, 1500, 8000) * env(int(0.18 * RATE), 0.02, 0.05), 0.05 + i * 0.22)
    place(x, 0.8 * click(0.03, 600, 5000, 0.01), 1.2)               # the old cell slides out
    for i, at in enumerate((1.75, 1.83, 1.95)):                     # the new one rattles in
        place(x, (0.9 - 0.2 * i) * mix(click(0.02, 800, 6000, 0.006), 0.3 * ring(0.05, [1900, 3100], 0.01)), at)
    for i in range(4):                                              # cap back on
        place(x, 0.45 * crackle(0.15, 400, 700, 1500, 8000) * env(int(0.15 * RATE), 0.02, 0.05), 2.2 + i * 0.2)
    place(x, 0.7 * click(0.02, 1000, 7000, 0.004), 3.0)
    return x


def bench_work():
    x = np.zeros(int(2.6 * RATE))
    for i in range(4):                                              # file strokes on steel
        n = int(0.38 * RATE)
        stroke = bandpass(noise(0.38), 2500, 11000) * env(n, 0.06, 0.1) * 0.5 + crackle(0.38, 1800, 2400, 3000, 11000)
        place(x, stroke, 0.05 + i * 0.45)
    for i in range(5):                                              # a ratchet, a few clicks
        place(x, 0.8 * mix(click(0.012, 1500, 9000, 0.002), 0.25 * ring(0.03, [3300, 5600], 0.006)), 1.95 + i * 0.11)
    return x


def main():
    made = [
        save("S_TD_Craft_Tape", tape()),
        save("S_TD_Craft_Cloth", cloth()),
        save("S_TD_Treat_Wrapper", wrapper()),
        save("S_TD_Craft_Stow", stow(), -6.0),
        save("S_TD_Flare_Strike", flare_strike()),
        save("S_TD_Flare_Loop", flare_loop(), -6.0, fade=0.0),
        save("S_TD_Lure_Click", lure_click(), -6.0, fade=0.0003),
        save("S_TD_Lamp_Switch", lamp_switch(), -9.0, fade=0.0003),
        save("S_TD_Lamp_Swap", lamp_swap(), -6.0),
        save("S_TD_Bench_Work", bench_work()),
    ]
    print("[craft sounds] " + ", ".join(made) + " -> " + OUT)


if __name__ == "__main__":
    main()
