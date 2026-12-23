# Author: Minakus
"""One groove winding outwards. Bass swells its outer edge, voices and treble its inner edge.

A turn lasts a whole number of bars, so a steady beat lines up into spokes.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d

from ..canvas import shapes
from ..features import DT
from ..timing import cuts, curve

STEPS = 1080  # points in one turn

NEEDS = {"inks": list}  # palette entries besides paper and ink


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    outer = min(x1 - x0, y1 - y0) / 2
    edges = cuts(song, 26)
    turns = len(edges) - 1
    hole = outer * 0.13
    gap = (outer - hole) / (turns + 1)

    def wound(values):
        line = np.concatenate([curve(values, a, b, STEPS) for a, b in zip(edges, edges[1:])])
        # Round off the corners left by the 23 ms frames; they show at print size.
        return gaussian_filter1d(line, max(1.0, 0.9 * STEPS * turns * DT / song["duration"]))

    low, mid, high = (wound(song["bands"][:, b]) for b in range(3))
    loud = wound(song["loud"])
    turn = np.arange(STEPS * turns) / STEPS
    radius = hole + gap * (turn + 0.5)
    up = radius + gap * (0.03 + 0.66 * low**1.4 * loud)
    down = radius - gap * (0.03 + 0.32 * mid**1.3 * loud + 0.12 * high)
    angle = np.pi / 2 - 2 * np.pi * turn
    seconds = np.interp(turn, np.arange(turns + 1), edges)
    for part in song["sections"]:
        a, b = np.searchsorted(seconds, [part["start"], part["end"]])
        ink = theme["inks"][part["kind"] % len(theme["inks"])]
        # Half a turn at a time, with a little overlap so the line stays unbroken.
        for i in range(a, b, STEPS // 2):
            piece = slice(i, min(b, i + STEPS // 2) + 3)
            ring = np.r_[up[piece], down[piece][::-1]]
            around = np.r_[angle[piece], angle[piece][::-1]]
            shapes(page, [np.column_stack([cx + ring * np.cos(around), cy + ring * np.sin(around)])], ink)
