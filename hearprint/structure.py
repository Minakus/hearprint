# Author: Minakus
"""Find the musical structure in raw measurements: pulse, sections and single notes."""
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from .features import DT, LOW_NOTE, measure


def pulse(flux):
    """Return (beat times, clarity 0..1). Clarity is low for speech and free playing."""
    env = np.clip(flux, 0, None)
    n = len(env)
    if n < 6 / DT or env.max() <= 0:
        return np.zeros(0), 0.0
    env = gaussian_filter1d(env / env.std(), 1)
    centred = env - env.mean()
    size = 2 * n
    corr = np.fft.irfft(np.abs(np.fft.rfft(centred, size)) ** 2, size)[: int(4 / DT)]
    corr /= corr[0]
    lags = np.arange(int(0.33 / DT), int(0.95 / DT))
    # A true beat also repeats at two and four times its length.
    comb = np.array([corr[k - 1 : k + 2].max() + corr[2 * k - 1 : 2 * k + 2].max()
                     + corr[4 * k - 2 : 4 * k + 3].max() for k in lags]) / 3
    prior = np.exp(-0.5 * (np.log2(lags * DT / 0.5) / 0.6) ** 2)
    period = int(lags[np.argmax(comb * prior)])
    clarity = float(np.clip(comb[period - lags[0]] * 1.6, 0, 1))
    return _track(env, period) * DT, clarity


def _track(env, period):
    """Dynamic-programming beat tracker (Ellis 2007)."""
    steps = np.arange(-2 * period, -period // 2)
    cost = -100 * np.log(-steps / period) ** 2
    score, back = env.copy(), np.full(len(env), -1)
    for i in range(2 * period, len(env)):
        options = score[i + steps] + cost
        best = int(np.argmax(options))
        score[i] += options[best]
        back[i] = i + steps[best]
    at = len(env) - period + int(np.argmax(score[-period:]))
    beats = []
    while at >= 0:
        beats.append(at)
        at = back[at]
    return np.array(beats[::-1], float)


def sections(raw, most=10):
    """Split where the sound changes character. Similar sections share a label."""
    total = len(raw["loud"])
    cells = int(np.clip(total * DT / 0.5, 1, 400))
    edges = np.linspace(0, total, cells + 1).astype(int)
    rows = np.hstack([raw["bands"], raw["loud"][:, None], raw["mel"][:, ::3] / 7, raw["notes"]])
    means = np.add.reduceat(rows, edges[:-1], axis=0) / np.maximum(np.diff(edges), 1)[:, None]
    notes = means[:, -raw["notes"].shape[1] :]
    chroma = notes.reshape(len(notes), -1, 12).sum(1)
    chroma /= chroma.max() + 1e-6
    look = gaussian_filter1d(np.hstack([means[:, : -notes.shape[1]], chroma * 0.3]), 1.5, axis=0)
    cuts = [0, cells]
    if cells >= 24:
        reach = max(4, cells // 24)
        sums = np.vstack([np.zeros(look.shape[1]), np.cumsum(look, axis=0)])
        at = np.arange(reach, cells - reach)
        change = np.linalg.norm(sums[at + reach] - 2 * sums[at] + sums[at - reach], axis=1) / reach
        peaks, info = find_peaks(change, distance=reach * 1.5, height=max(0.12, change.max() * 0.3))
        keep = peaks[np.argsort(-info["peak_heights"])[: most - 1]]
        cuts = [0, *sorted(at[keep]), cells]
    centres = np.array([look[a:b].mean(0) for a, b in zip(cuts, cuts[1:])])
    labels = [1]
    if len(centres) > 1:
        labels = fcluster(linkage(centres, "average"), 0.3, "distance")
    order = {name: i for i, name in enumerate(dict.fromkeys(labels))}
    scale = total / cells * DT
    return [{"start": a * scale, "end": b * scale, "kind": order[name], "loud": float(c[3])}
            for a, b, name, c in zip(cuts, cuts[1:], labels, centres)]


def notes(raw):
    """List single notes as rows of (time, length, MIDI pitch, strength), in time order."""
    grid = gaussian_filter1d(raw["notes"], 1.0, axis=0)
    padded = np.pad(grid, ((0, 0), (1, 1)))
    ridge = (grid >= padded[:, :-2]) & (grid > padded[:, 2:]) & (grid > 0.1)
    found = []
    for pitch in range(grid.shape[1]):
        on = np.flatnonzero(np.diff(np.r_[0, ridge[:, pitch].astype(int), 0]))
        for a, b in zip(on[::2], on[1::2]):
            # The same key struck again shows as a dip followed by a clear rise.
            line = grid[a:b, pitch]
            rise = line[3:] - line[:-3]
            hits, _ = find_peaks(rise, height=0.25, distance=5)
            marks = [a, *(a + 1 + hits[hits > 4]), b]
            for s, e in zip(marks, marks[1:]):
                if (e - s) * DT >= 0.09:
                    found.append((s * DT, (e - s) * DT, pitch + LOW_NOTE, grid[s:e, pitch].max()))
    return np.array(sorted(found), float).reshape(-1, 4)


def stretch(values):
    """Spread a curve over its own range, so dense and gentle music both show relief."""
    heard = values[values > 0.05]
    if not len(heard):
        return values
    low, high = np.percentile(heard, [5, 99])
    low = min(low * 0.85, high - 0.2)
    return np.clip((values - low) / (high - low), 0, 1)


def listen(path):
    """Turn a sound file into the `song` dict that every drawing works from."""
    raw = measure(path)
    beats, clarity = pulse(raw["flux"])
    song = {k: raw[k] for k in ("duration", "loud", "bands", "notes", "silent", "damaged")}
    song["duration"] = max(raw["duration"], DT)
    song["beats"] = beats if clarity >= 0.35 else np.zeros(0)
    song["pulse"] = clarity
    song["sections"] = sections(raw)
    song["events"] = notes(raw)
    # Calm (0) to intense (1): how full, how busy and how driven the sound is.
    full = float(np.mean(raw["loud"]))
    busy = float(np.mean(raw["bands"][:, 2]))
    song["energy"] = float(np.clip(0.45 * full + 0.35 * busy + 0.35 * clarity, 0, 1))
    song["relief"] = stretch(raw["loud"])
    song["bands"] = np.stack([stretch(raw["bands"][:, b]) for b in range(3)], axis=1)
    return song
