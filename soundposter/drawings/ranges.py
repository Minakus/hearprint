# Author: Minakus
"""Mountain ranges. The song starts at the horizon and walks towards you, one ridge per slice."""
import numpy as np
from matplotlib.colors import to_rgb
from scipy.ndimage import gaussian_filter1d

from ..canvas import dots, shapes
from ..features import DT
from ..timing import cuts, curve

NEEDS = {"accent": str, "inks": list}  # palette entries besides paper and ink


def _blend(colours, t):
    stops = np.array([to_rgb(c) for c in colours])
    at = np.linspace(0, 1, len(stops))
    return tuple(np.interp(t, at, stops[:, i]) for i in range(3))


def draw(page, song, theme, box):
    top = page.height
    edges = cuts(song, 9)
    count = len(edges) - 1
    smooth = gaussian_filter1d(song["relief"], 0.12 / DT)
    peak = float(np.argmax(gaussian_filter1d(song["loud"], 2 / DT))) * DT
    horizon, front = top * 0.63, box[1] + 3
    radius = 7 + 9 * float(np.mean(song["loud"]))
    dots(page, 14 + 72 * peak / song["duration"], horizon + top * 0.17, radius, theme["accent"])
    x = np.linspace(0, 100, 900)
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        depth = i / max(1, count - 1)
        base = horizon + (front - horizon) * depth**1.15
        height = top * (0.10 + 0.13 * depth)
        level = curve(smooth, start, end, len(x))
        slow = gaussian_filter1d(level, 40)
        ridge = base + height * (0.75 * level**1.3 + 0.40 * slow)
        outline = np.vstack([np.column_stack([x, ridge]), [[100, 0], [0, 0]]])
        shapes(page, [outline], _blend(theme["inks"], depth))
