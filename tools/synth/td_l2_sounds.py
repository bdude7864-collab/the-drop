"""THE DROP - synthesized stand-ins for Layer 2: the looters' generator, left running.

    python tools/synth/td_l2_sounds.py export/audio
Writes S_TD_L2_Generator.wav: 6 s that loop seamlessly, 48 kHz mono 16-bit. A small single-cylinder petrol
generator at 3000 rpm: the exhaust's beat at 25 Hz through a little muffler, the valve gear's tick, the alternator's
hum, a rattle in the frame. Stand-in until recorded.
"""
import sys
import wave

import numpy as np

SR = 48000
SECS = 6.0                       # 150 firing strokes: a whole number, so the loop has no seam


def main(out):
    n = int(SR * SECS)
    t = np.arange(n) / SR
    rng = np.random.default_rng(3)
    fire = 25.0
    x = np.zeros(n)
    period = int(SR / fire)
    # each stroke: a thump that rings in the muffler (two damped modes), a little different each time
    k = np.arange(int(0.035 * SR)) / SR
    for i in range(int(SECS * fire)):
        a = 1.0 + 0.12 * rng.standard_normal()
        pulse = a * (np.sin(2 * np.pi * 95.0 * k) * np.exp(-k / 0.009) + 0.5 * np.sin(2 * np.pi * 210.0 * k) * np.exp(-k / 0.005))
        j = i * period + int(rng.integers(-40, 40))
        j = j % n
        end = min(n, j + pulse.size)
        x[j:end] += pulse[:end - j]
        if end - j < pulse.size:                       # wrap the tail round so the loop is seamless
            x[:pulse.size - (end - j)] += pulse[end - j:]
    # valve tick: a short click on every other revolution, high and hard
    tick = rng.standard_normal(int(0.002 * SR)) * np.hanning(int(0.002 * SR))
    for i in range(int(SECS * fire)):
        j = (i * period + period // 2) % n
        x[j:j + tick.size] += 0.25 * tick[:max(0, min(tick.size, n - j))]
    # the alternator's hum and the frame's rattle
    x += 0.10 * np.sin(2 * np.pi * 50.0 * t) + 0.04 * np.sin(2 * np.pi * 150.0 * t)
    noise = rng.standard_normal(n)
    noise = np.convolve(noise, np.ones(6) / 6.0, mode="same")
    x += 0.05 * noise * (0.6 + 0.4 * np.sin(2 * np.pi * fire * t) ** 2)
    x = x / np.abs(x).max() * 0.6
    with wave.open(out + "/S_TD_L2_Generator.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
