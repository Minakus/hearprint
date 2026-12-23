# Author: Minakus
"""Thrown pots on shelves. Each slice of the song is turned on the wheel; loudness is the profile."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from ..canvas import lines, shapes
from ..timing import cuts, curve, events_between, section_at

NEEDS = {"glaze": list, "inks": list}  # palette entries besides paper and ink


def _pot(page, song, theme, start, end, cx, foot, wide, tall):
    steps = 280
    t = np.linspace(0, 1, steps)
    level = curve(song["relief"], start, end, steps)
    fine, body = gaussian_filter1d(level, 2.8), gaussian_filter1d(level, 24)
    neck = 1 - 0.45 * np.clip((t - 0.72) / 0.28, 0, 1) ** 1.5
    half = wide / 2 * (0.14 + 0.62 * body**1.2 + 0.24 * fine) * neck
    y = foot + tall * t
    outline = np.column_stack([np.r_[cx - half, (cx + half)[::-1]], np.r_[y, y[::-1]]])
    kind = section_at(song, (start + end) / 2)["kind"]
    inks = theme["inks"]
    shapes(page, [outline], inks[kind % len(inks)])
    glaze = theme["glaze"]
    # In a long file a pot spans minutes, where a note to scale would be a hairline.
    scale = min(end - start, 10.0)
    for time, length, pitch, strength in events_between(song, start, end, 7):
        a = (time - start) / (end - start)
        b = min(0.985, a + max(0.012, length / scale * 0.5))
        pick = (t >= a) & (t <= b)
        if pick.sum() > 1:
            band = np.column_stack([np.r_[(cx - half)[pick], (cx + half)[pick][::-1]], np.r_[y[pick], y[pick][::-1]]])
            shapes(page, [band], glaze[int(pitch) % len(glaze)])


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    columns, rows = 4, 4
    edges = cuts(song, columns * rows)
    if len(edges) != columns * rows + 1:
        edges = np.linspace(0, song["duration"], columns * rows + 1)
    wide, high = (x1 - x0) / columns, (y1 - y0) / rows
    for r in range(rows):
        shelf = y1 - (r + 1) * high
        lines(page, [[(x0, shelf), (x1, shelf)]], theme["ink"], 0.35)
        for c in range(columns):
            i = r * columns + c
            _pot(page, song, theme, edges[i], edges[i + 1], x0 + (c + 0.5) * wide, shelf + 0.2, wide * 0.86, high * 0.82)
