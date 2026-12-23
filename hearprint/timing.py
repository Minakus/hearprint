# Author: Minakus
"""Cut a song into equal, bar-aligned slices and resample its curves."""
import numpy as np

from .features import DT


def cuts(song, about):
    """Return slice edges in seconds, close to `about` slices. Lands on bars when there is a beat."""
    end, beats = song["duration"], song["beats"]
    if len(beats) < 16:
        return np.linspace(0, end, about + 1)
    bar = np.median(np.diff(beats)) * 4
    beats = np.r_[np.arange(beats[0] - bar / 4, -bar / 4, -bar / 4)[::-1], beats]
    beats = np.r_[beats, np.arange(beats[-1] + bar / 4, end + bar / 4, bar / 4)]
    each = 4 * 2 ** max(0, round(np.log2(end / bar / about)))
    edges = beats[::each]
    edges = edges[(edges > bar) & (edges < end - bar)]
    return np.r_[0, edges, end]


def curve(values, start, end, count):
    """Resample one per-frame curve between two times. Averages, so nothing aliases."""
    values = np.asarray(values, float)
    edges = np.linspace(start / DT, max(end / DT, start / DT + 1e-6), count + 1)
    total = np.r_[0, np.cumsum(values)]
    at = np.interp(edges, np.arange(len(total)), total)
    # Below one frame per step, plain interpolation is smoother than a staircase.
    if edges[1] - edges[0] < 1:
        middles = (edges[1:] + edges[:-1]) / 2 - 0.5
        return np.interp(middles, np.arange(len(values)), values)
    return np.diff(at) / np.diff(edges)


def section_at(song, seconds):
    """The section playing at a given time."""
    for part in song["sections"]:
        if seconds < part["end"]:
            return part
    return song["sections"][-1]


def events_between(song, start, end, most=None):
    """Notes that begin in a window. `most` keeps that many: the prominent ones of every half minute."""
    events = song["events"]
    found = events[(events[:, 0] >= start) & (events[:, 0] < end)]
    if most is not None and len(found) > most:
        weight = found[:, 3] * np.sqrt(found[:, 1])
        # The strongest notes of a long window sit close together, so each part of it takes turns.
        parts = np.clip((end - start) / 30, 1, most)
        part = (found[:, 0] - start) / (end - start) * parts // 1
        order = np.lexsort((-weight, part))
        turn = np.empty(len(found))
        turn[order] = np.arange(len(found)) - np.searchsorted(part, part)
        found = found[np.sort(np.lexsort((-weight, turn))[:most])]
    return found
