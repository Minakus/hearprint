# Author: Minakus
"""Synthesise the demo sounds from scratch. No samples, no copyrighted music.

    python examples/make_sounds.py [output folder]
"""
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 22050


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def add(mix, at, sound, gain=1.0):
    i = int(at * SR)
    part = sound[: max(0, len(mix) - i)]
    mix[i : i + len(part)] += part * gain


def struck(midi, seconds, bright=1.0, decay=1.0):
    """A piano-like string: slightly stretched partials, high ones fading first."""
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros_like(t)
    for k in range(1, 9):
        f = hz(midi) * k * (1 + 0.0004 * k * k)
        if f < SR / 2.2:
            out += np.sin(2 * np.pi * f * t) * bright ** (k - 1) / k**1.4 * np.exp(-t * decay * (0.7 + 0.5 * k))
    fade = np.minimum(1, np.minimum(t / 0.004, (seconds - t) / 0.05))
    return out * fade


def saw(midi, seconds, cutoff, attack=0.005):
    t = np.arange(int(seconds * SR)) / SR
    tone = sum(2 * ((hz(midi + d) * t) % 1) - 1 for d in (-0.06, 0, 0.07)) / 3
    env = np.minimum(1, np.minimum(t / attack, (seconds - t) / 0.03))
    return sosfilt(butter(2, cutoff, fs=SR, output="sos"), tone) * env


def noise(rng, seconds, low, high, decay):
    t = np.arange(int(seconds * SR)) / SR
    band = butter(2, [low, high], "band", fs=SR, output="sos")
    return sosfilt(band, rng.standard_normal(len(t))) * np.exp(-t * decay)


def kick():
    t = np.arange(int(0.32 * SR)) / SR
    return np.sin(2 * np.pi * (48 * t + 14 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11)


def piano():
    """Slow, sparse and rubato: a nocturne that swells once and fades."""
    rng = np.random.default_rng(3)
    mix = np.zeros(SR * 96)
    chords = [(38, 57, 62, 65), (43, 58, 62, 67), (36, 55, 60, 64), (41, 57, 60, 65),
              (46, 58, 62, 65), (43, 55, 58, 62), (45, 57, 61, 64), (38, 57, 62, 65)]
    tune = [81, 77, 76, 74, 79, 77, 74, 72, 76, 79, 84, 81, 77, 74, 73, 74]
    swell = [0.35, 0.4, 0.45, 0.5, 0.6, 0.7, 0.6, 0.45, 0.5, 0.65, 0.85, 1.0, 1.0, 0.7, 0.45, 0.3]
    at = 0.6
    for bar, force in enumerate(swell):
        chord = chords[bar % 8]
        length = rng.uniform(5.2, 6.0) * (1.25 if bar == 15 else 0.95)
        add(mix, at, struck(chord[0], 7, 0.8, 0.5), force * 0.9)
        for i, n in enumerate((1, 2, 3, 2) if bar % 4 != 3 else (1, 3)):
            add(mix, at + length * (0.16 + 0.19 * i) + rng.normal(0, 0.05), struck(chord[n], 5, 0.6, 0.8), force * 0.45)
        for i in range(2 if force > 0.4 else 1):
            add(mix, at + length * (0.02 + 0.5 * i) + rng.normal(0, 0.04), struck(tune[(bar * 2 + i) % 16], 6, 0.5, 0.7), force)
        at += length
    return mix


def techno():
    """128 bpm: builds up, breaks down, drops."""
    rng = np.random.default_rng(5)
    beat = 60 / 128
    bars = 60
    mix = np.zeros(int(SR * beat * 4 * bars))
    drum, hat, clap = kick(), noise(rng, 0.07, 6000, 10000, 60), noise(rng, 0.18, 900, 5000, 24)
    for bar in range(bars):
        breakdown, drop = 28 <= bar < 36, 36 <= bar < 52
        for b in range(4):
            at = (bar * 4 + b) * beat
            if not breakdown:
                add(mix, at, drum, 1.0)
            if bar >= 4 and not breakdown:
                add(mix, at + beat / 2, hat, 0.5)
            if drop:
                add(mix, at + beat / 4, hat, 0.25)
                add(mix, at + 3 * beat / 4, hat, 0.25)
            if b % 2 and (12 <= bar < 28 or drop):
                add(mix, at, clap, 0.5)
            if 8 <= bar < 28 or drop:
                for s in (1, 2, 3):
                    add(mix, at + s * beat / 4, saw((41, 41, 44, 39)[bar % 4], beat / 4.5, 500), 0.4)
            if 20 <= bar < 28 or drop:
                for n in (65, 68, 72):
                    add(mix, at + beat * 0.75 * (b % 2), saw(n, 0.16, 2600), 0.2)
        if breakdown:
            for n in (53, 60, 68, 72 + (bar % 4)):
                add(mix, bar * 4 * beat, saw(n, 4 * beat, 500 + 350 * (bar - 28), 0.3), 0.18)
    return np.tanh(mix * 1.1)


def voice():
    """Speech-like babble: gliding pitch, vowels, hiss, and pauses between sentences."""
    rng = np.random.default_rng(8)
    mix = np.zeros(SR * 64)
    vowels = [(730, 1090, 2440), (270, 2290, 3010), (300, 870, 2240), (530, 1840, 2480), (570, 840, 2410)]
    at = 0.4
    while at < 62:
        count = int(rng.integers(4, 15))
        for i in range(count):
            seconds = rng.uniform(0.09, 0.24) * (1.5 if i == count - 1 else 1)
            t = np.arange(int(seconds * SR)) / SR
            f0 = (150 - 45 * i / count) * (1 + rng.uniform(0, 0.25)) * (1 + rng.uniform(-0.6, 0.5) * t)
            buzz = 2 * ((np.cumsum(f0) / SR) % 1) - 1
            sound = np.zeros_like(t)
            for f, g in zip(vowels[rng.integers(5)], (1.0, 0.6, 0.25)):
                r = np.exp(-np.pi * 90 / SR)
                sound += g * lfilter([1 - r], [1, -2 * r * np.cos(2 * np.pi * f / SR), r * r], buzz)
            add(mix, at, sound * np.sin(np.pi * t / seconds) ** 0.6, rng.uniform(0.5, 1))
            if rng.random() < 0.4:
                add(mix, at + seconds * 0.9, noise(rng, 0.09, 3500, 9000, 20), 0.12)
                seconds += 0.07
            at += seconds + 0.015
        at += rng.choice([0.25, 0.4, 0.7, 1.3])
    return mix


def song():
    """A small pop tune at 104 bpm: intro, verse, chorus, verse, chorus, bridge, last chorus."""
    rng = np.random.default_rng(11)
    beat = 60 / 104
    plan = "iivvvvccccvvvvccccbbbbcccccco"
    verse, chorus = [(45, 60, 64, 69), (41, 60, 65, 69)], [(48, 60, 64, 67), (43, 59, 62, 67), (45, 60, 64, 69), (41, 57, 60, 65)]
    hook = [76, 79, 81, 79, 76, 74, 72, 74]
    mix = np.zeros(int(SR * beat * 8 * len(plan) + SR * 3))
    drum, hat, snare = kick(), noise(rng, 0.06, 6000, 10000, 70), noise(rng, 0.2, 700, 6000, 20)
    for step, part in enumerate(plan * 1):
        for half in range(2):
            chord = (chorus if part == "c" else verse)[(step * 2 + half) % (4 if part == "c" else 2)]
            start = (step * 2 + half) * 4 * beat
            add(mix, start, saw(chord[0], 4 * beat, 300 if part != "c" else 600), 0.0 if part in "i" else 0.4)
            for i in range(8):
                add(mix, start + i * beat / 2, struck(chord[1 + (i * 2) % 3] + (12 if i % 4 == 3 else 0), 1.6, 0.6, 1.6), 0.35)
            if part == "c":
                for n in chord[1:]:
                    add(mix, start, saw(n, 4 * beat, 2200, 0.05), 0.16)
            for i in range(4):
                sung = rng.random() < {"i": 0, "v": 0.7, "c": 1, "b": 0.35, "o": 0.2}[part]
                if sung:
                    n = hook[(half * 4 + i) % 8] - (0 if part == "c" else 7)
                    add(mix, start + i * beat, struck(n, 1.4 * beat, 0.9, 0.9), 0.75 if part == "c" else 0.5)
                if part in "vc":
                    add(mix, start + i * beat, drum if i % 2 == 0 else snare, 0.8 if part == "c" else 0.5)
                    add(mix, start + (i + 0.5) * beat, hat, 0.3)
    return np.tanh(mix * 0.8)


def write(path, mix):
    pcm = (mix / np.abs(mix).max() * 0.89 * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "sounds")
    folder.mkdir(parents=True, exist_ok=True)
    for make in (piano, techno, voice, song):
        write(folder / f"{make.__name__}.wav", make())
        print("wrote", folder / f"{make.__name__}.wav")
