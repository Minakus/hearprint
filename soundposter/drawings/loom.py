# Author: Minakus
"""A flat-woven rug. Time runs up the warp; every note ties a stepped diamond, mirrored."""
import numpy as np
from matplotlib.colors import to_hex, to_rgb

from ..canvas import lines, shapes
from ..timing import cuts, curve, events_between, section_at

HALF = 25  # stitches from the edge to the mirror line

NEEDS = {"grounds": list, "inks": list}  # palette entries besides paper and ink


def _pattern(song, rows):
    """Colour index for each stitch of the left half: 0 is ground, 1 to 3 are motif yarns."""
    cloth = np.zeros((rows, HALF), int)
    per_row = song["duration"] / rows
    for time, length, pitch, strength in events_between(song, 0, song["duration"], 130):
        row, column = time / per_row, 1.5 + (pitch % 12) * 2
        reach = 1 + 4.5 * strength * min(1.0, (length / 0.9) ** 0.5)
        r, c = np.mgrid[0:rows, 0:HALF]
        away = np.abs(np.floor(r - row)) + np.abs(c - column)
        cloth[(away <= reach)] = 1
        cloth[(away <= reach - 1.8)] = 2
        cloth[(away <= reach - 3.4)] = 3
    return cloth


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    fringe = 3.0
    stitch = (x1 - x0) / (2 * HALF)
    rows = int((y1 - y0 - 2 * fringe) / (stitch * 0.62))
    tall = (y1 - y0 - 2 * fringe) / rows
    cloth = _pattern(song, rows)
    cloth = np.hstack([cloth, cloth[:, ::-1]])
    loud = curve(song["loud"], 0, song["duration"], rows)
    grounds, yarns = theme["grounds"], theme["inks"]
    warp_x = x0 + stitch * (np.arange(2 * HALF) + 0.5)
    lines(page, [[(x, y0), (x, y1)] for x in warp_x], theme["ink"], 0.22)
    batches, shade = {}, {}
    for r in range(rows):
        kind = section_at(song, (r + 0.5) / rows * song["duration"])["kind"]
        ground = grounds[kind % len(grounds)]
        others = [yarn for yarn in yarns if yarn != ground] or yarns
        colours = [ground, *(others[(kind + k) % len(others)] for k in range(3))]
        thick = tall * (0.38 + 0.56 * loud[r])
        y = y0 + fringe + (r + 0.5) * tall
        dark = to_hex(np.array(to_rgb(colours[0])) * 0.62)
        below, above = y - tall / 2 - 0.06 * (r > 0), y + tall / 2  # overlap hides hairlines between rows
        shade.setdefault(dark, []).append([(x0, below), (x1, below), (x1, above), (x0, above)])
        breaks = np.flatnonzero(np.diff(cloth[r])) + 1
        for a, b in zip(np.r_[0, breaks], np.r_[breaks, 2 * HALF]):
            left, right = x0 + a * stitch + 0.05, x0 + b * stitch - 0.05
            low, high = y - thick / 2, y + thick / 2
            batches.setdefault(colours[cloth[r, a]], []).append([(left, low), (right, low), (right, high), (left, high)])
    for layer in (shade, batches):
        for colour, outlines in layer.items():
            shapes(page, outlines, colour)
