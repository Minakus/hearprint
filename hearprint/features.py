# Author: Minakus
"""Measure a sound: loudness, bands, pitch, onsets. Everything is one value per 23 ms frame."""
import numpy as np
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter1d, median_filter

from .audio import SR, blocks

HOP = 512
DT = HOP / SR
N_LONG, N_SHORT = 4096, 1024
LOW_NOTE, N_NOTES = 36, 60  # MIDI C2 to B6
BAND_EDGES = (30, 200, 2000, 10000)
FLOOR_DB = -45.0  # this far under the loudest parts counts as silence
SILENT_DB = -85.0  # a file that never gets louder holds only the rounding noise of 16-bit audio


def _note_filters():
    freqs = np.fft.rfftfreq(N_LONG, 1 / SR)[1:]
    midi = 69 + 12 * np.log2(freqs / 440)
    notes = LOW_NOTE + np.arange(N_NOTES)[:, None]
    # Low notes are narrower than one FFT bin, so never let a filter fall between bins.
    width = np.maximum(0.6, 0.6 * (SR / N_LONG) / (440 * 2 ** ((notes - 69) / 12) * 0.0578))
    bank = np.exp(-0.5 * ((midi - notes) / width) ** 2)
    bank /= bank.sum(axis=1, keepdims=True)
    return np.hstack([np.zeros((N_NOTES, 1)), bank]).astype("f4")


def _frame_features(frames, bank, win_long, win_short):
    mid = (N_LONG - N_SHORT) // 2
    short = frames[:, mid : mid + N_SHORT]
    power = np.abs(rfft(short * win_short, axis=1)) ** 2 / (win_short.sum() ** 2 / 4)
    freqs = np.fft.rfftfreq(N_SHORT, 1 / SR)
    bands = [power[:, (freqs >= a) & (freqs < b)].sum(1) for a, b in zip(BAND_EDGES, BAND_EDGES[1:])]
    # 24 log-spaced bands are enough to see an onset
    cuts = np.unique(np.geomspace(1, power.shape[1] - 1, 25).astype(int))
    mel = np.log10(np.add.reduceat(power, cuts, axis=1) + 1e-14)
    spectrum = np.abs(rfft(frames * win_long, axis=1)) / (win_long.sum() / 2)
    return np.sqrt((short**2).mean(1)), np.stack(bands, 1), mel, spectrum @ bank.T


def _stream(path, report):
    bank = _note_filters()
    win_long, win_short = np.hanning(N_LONG).astype("f4"), np.hanning(N_SHORT).astype("f4")
    held = np.zeros(N_LONG // 2, "f4")
    parts, samples = [], 0

    def take(buffer):
        count = (len(buffer) - N_LONG) // HOP + 1
        if count < 1:
            return buffer
        view = np.lib.stride_tricks.sliding_window_view(buffer, N_LONG)[: count * HOP : HOP]
        for i in range(0, count, 2048):
            parts.append(_frame_features(view[i : i + 2048], bank, win_long, win_short))
        return buffer[count * HOP :]

    for block in blocks(path, report):
        samples += len(block)
        held = take(np.concatenate([held, block]))
    take(np.concatenate([held, np.zeros(N_LONG, "f4")]))
    return samples / SR, [np.concatenate(p).astype("f4") for p in zip(*parts)]


def _scaled_db(power, reference_db):
    return np.clip((10 * np.log10(power + 1e-18) - reference_db - FLOOR_DB) / -FLOOR_DB, 0, 1)


def _tonal(notes):
    """Keep what stands out as pitch: drop broadband noise and most overtones."""
    clear = np.clip(notes - 1.5 * median_filter(notes, size=(1, 13)), 0, None)
    under = np.zeros_like(clear)
    for steps in (12, 19, 24):
        under[:, steps:] = np.maximum(under[:, steps:], clear[:, :-steps])
    return np.clip(clear - 0.7 * under, 0, None)


def measure(path):
    """Return the raw per-frame description of a sound file as a dict of arrays."""
    report = {}
    duration, (rms, bands, mel, notes) = _stream(path, report)
    usual, top = 20 * np.log10(np.percentile(rms, [97, 99.5]) + 1e-9)
    silent = bool(top < SILENT_DB)
    if silent:
        hushed = rms < 10 ** (SILENT_DB / 20)
        rms[hushed] = bands[hushed] = notes[hushed] = 0
    # Where a few sounds break a long silence, the usual level is that of the silence.
    reference = max(usual, -65.0 if silent else min(top - 20, -65.0))
    tonal = _tonal(notes)
    peak = max(np.percentile(tonal.max(1), 97), 10 ** (reference / 20) * 0.02)
    # Measure from the song's own level, so a quieter copy gives the same poster.
    mel = np.maximum(mel - reference / 10, -5.0)
    flux = np.clip(np.diff(mel, axis=0, prepend=mel[:1]), 0, None).mean(1)
    flux *= rms > 10 ** ((reference + FLOOR_DB) / 20)
    return {
        "duration": duration,
        "loud": _scaled_db(rms**2, reference),
        "bands": _scaled_db(bands / 2, reference - 6),
        "notes": np.clip(tonal / peak, 0, 1),
        "mel": mel,
        "flux": flux - gaussian_filter1d(flux, 20),
        "silent": silent,
        "damaged": report["damaged"],
    }
