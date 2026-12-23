# Author: Minakus
"""Cut paper on a grid, read left to right. Bass, melody and treble each get their own shape."""
import numpy as np

from ..canvas import arc, dots, shapes
from ..timing import cuts, curve, events_between, section_at

NEEDS = {"grounds": list, "inks": list}  # palette entries besides paper and ink


SEAM = 0.03  # neighbouring shapes overlap by this much, or a hairline shows between them


def _square(x, y, side):
    return [(x, y), (x + side + SEAM, y), (x + side + SEAM, y + side + SEAM), (x, y + side + SEAM)]


def _tile(page, song, inks, start, end, x, y, side, span):
    low, mid, high = (float(curve(song["bands"][:, b], start, end, 1)[0]) for b in range(3))
    events = events_between(song, start, end)
    # Bass: a quarter disc from one corner.
    corner = int(events[np.argmax(events[:, 3]), 2]) % 4 if len(events) else 0
    if low > 0.12:
        cx, cy = x + side * (corner in (1, 2)), y + side * (corner in (2, 3))
        right, up = (1 if corner in (0, 3) else -1), (1 if corner in (0, 1) else -1)
        bow = arc(cx, cy, side * min(1, low**0.8 * 1.05), 90 * corner, 90 * corner + 90)
        first, last = bow[0] - [0, SEAM * up], bow[-1] - [SEAM * right, 0]
        if corner % 2:
            first, last = bow[0] - [SEAM * right, 0], bow[-1] - [0, SEAM * up]
        pie = np.vstack([first, bow, last, [cx - SEAM * right, cy - SEAM * up]])
        shapes(page, [pie], inks[0])
    # Treble: upright bars, one for each burst.
    level = curve(song["bands"][:, 2], start, end, 8)
    if high > 0.1:
        wide = side / 8
        bars = [[(x + i * wide, y), (x + (i + 0.5) * wide, y), (x + (i + 0.5) * wide, y + side * v), (x + i * wide, y + side * v)]
                for i, v in enumerate(level) if v > 0.12]
        shapes(page, bars, inks[1])
    # Melody: discs at the height of the pitch.
    if len(events):
        best = events[np.argsort(-events[:, 3] * np.sqrt(events[:, 1]))[:2]]
        for k, (time, length, pitch, strength) in enumerate(best):
            r = side * (0.06 + 0.30 * strength**1.5 * min(1, length / 1.5) ** 0.7)
            px = x + r + (side - 2 * r) * (time - start) / (end - start)
            py = y + r + (side - 2 * r) * np.clip((pitch - span[0]) / (span[1] - span[0]), 0, 1)
            dots(page, px, py, r, inks[2] if k == 0 else inks[3])


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    columns = 6
    side = (x1 - x0) / columns
    rows = max(1, int((y1 - y0) / side + 1e-6))
    edges = np.linspace(0, song["duration"], rows * columns + 1)
    beats = cuts(song, rows * columns)
    if len(beats) - 1 == rows * columns:
        edges = beats
    inks = [theme["inks"][i % len(theme["inks"])] for i in range(4)]
    grounds, pitches = theme["grounds"], song["events"][:, 2]
    low, high = np.percentile(pitches, [4, 96]) if len(pitches) else (48, 72)
    span = (low - 2, max(high + 2, low + 14))
    corners = [(x0 + (i % columns) * side, y1 - (i // columns + 1) * side) for i in range(rows * columns)]
    for (x, y), start, end in zip(corners, edges, edges[1:]):
        kind = section_at(song, (start + end) / 2)["kind"]
        shapes(page, [_square(x, y, side)], grounds[kind % len(grounds)])
    for (x, y), start, end in zip(corners, edges, edges[1:]):
        _tile(page, song, inks, start, end, x, y, side, span)
