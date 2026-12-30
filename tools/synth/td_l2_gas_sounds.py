# THE DROP - Layer 2: the H2S detector's alarm (Body/TDGasMonitorComponent plays it once a second at A1, fast at A2).
#   python tools/synth/td_l2_gas_sounds.py <out dir>  ->  S_TD_GasAlarm.wav (0.12 s, 48 kHz, mono, 16 bit)
# One beep of a small piezo sounder behind a plastic grille: a hard, slightly buzzy 3.1 kHz tone, 85 ms, that starts
# clean and stops dead, with the case's little resonance under it.
import os
import sys
import wave

import numpy as np

SR = 48000


def beep():
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    f = 3100.0
    on = (t < 0.085).astype(np.float64)
    env = on * np.clip(t / 0.0015, 0.0, 1.0) * np.clip((0.085 - t) / 0.002, 0.0, 1.0)
    # a piezo driven with a square wave: odd harmonics, rolled off by the grille
    x = sum(np.sin(2.0 * np.pi * f * k * t) / k * (0.6 ** ((k - 1) / 2)) for k in (1, 3, 5, 7))
    x += 0.08 * np.sin(2.0 * np.pi * 1210.0 * t) * np.exp(-t / 0.03)      # the case
    x *= env
    x = x / np.max(np.abs(x)) * 0.5                                         # -6 dBFS peak
    return x


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    x = beep()
    p = os.path.join(out, "S_TD_GasAlarm.wav")
    with wave.open(p, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767.0).astype("<i2").tobytes())
    print("%s  peak %.2f" % (p, np.max(np.abs(x))))


if __name__ == "__main__":
    main()
