#!/usr/bin/env python3
"""Synthesize a small, license-free sound-effect kit (pure numpy, no downloads).

Writes WAVs into <project>/assets/sfx/:
  whoosh.wav  pop.wav  tick.wav  thud.wav  ding.wav  swipe.wav  type.wav  riser.wav

You can always swap these for your own licensed library (keep the same names).
Usage: python3 make_sfx.py PROJECT_DIR
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def env(n, attack=0.005, release=0.2):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.exp(-t / max(release, 1e-4))
    return a * r


def lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha[i] * (v - acc) if hasattr(alpha, "__len__") else alpha * (v - acc)
        y[i] = acc
    return y


def norm(x, peak=0.8):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def save(path, x):
    x = np.clip(x, -1, 1)
    data = (x * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


def whoosh(d=0.45):
    n = int(SR * d)
    noise = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    sweep = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    shape = np.sin(np.pi * t) ** 1.5
    return norm(lowpass(noise, sweep) * shape, 0.7)


def swipe(d=0.22):
    n = int(SR * d)
    noise = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    return norm(lowpass(noise, 0.05 + 0.4 * t) * np.sin(np.pi * t), 0.6)


def pop(d=0.12):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 300
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.03), 0.8)


def tick(d=0.05):
    n = int(SR * d)
    t = np.arange(n) / SR
    return norm(np.sin(2 * np.pi * 2400 * t) * env(n, 0.0005, 0.008), 0.6)


def thud(d=0.5):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 8) + 45
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.15)
    click = lowpass(rng.standard_normal(n), 0.3) * env(n, 0.0005, 0.01)
    return norm(body + 0.4 * click, 0.9)


def ding(d=1.0):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1318.5, 1), (2637, 0.35), (3951, 0.15)))
    return norm(x * env(n, 0.002, 0.35), 0.6)


def type_clicks(d=0.6):
    n = int(SR * d)
    x = np.zeros(n)
    for start in np.arange(0, d - 0.05, 0.085):
        i = int(start * SR)
        c = tick(0.03) * rng.uniform(0.5, 1.0)
        x[i:i + len(c)] += c
    return norm(x, 0.5)


def riser(d=1.2):
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 200 + 900 * (t / d) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    noise = lowpass(rng.standard_normal(n), 0.05 + 0.3 * t / d)
    return norm((0.6 * tone + noise) * (t / d) ** 2, 0.6)


def main():
    out = Path(sys.argv[1]) / "assets" / "sfx"
    out.mkdir(parents=True, exist_ok=True)
    kit = {"whoosh": whoosh, "swipe": swipe, "pop": pop, "tick": tick, "thud": thud,
           "ding": ding, "type": type_clicks, "riser": riser}
    for name, fn in kit.items():
        save(out / f"{name}.wav", fn())
        print("wrote", out / f"{name}.wav")


if __name__ == "__main__":
    main()
