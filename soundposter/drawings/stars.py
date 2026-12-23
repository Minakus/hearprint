# Author: Minakus
"""A night sky. The song is the milky way, as wide as it is loud; the strongest notes of each section form a constellation."""
import numpy as np
from matplotlib.colors import to_rgb
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.csgraph import minimum_spanning_tree

from ..canvas import dots, lines, shapes
from ..timing import curve, events_between

NEEDS = {"accent": str, "dust": str, "line": str}  # palette entries besides paper and ink


def _river(box, height, t):
    """Centre line of the milky way and its unit normal, for t in 0..1."""
    foot = box[1] + 6
    y = foot + (height - foot) * t
    x = 50 + 24 * np.sin(2 * np.pi * (t * 0.95 + 0.52))
    slope_x, slope_y = 24 * 1.9 * np.pi * np.cos(2 * np.pi * (t * 0.95 + 0.52)), height - foot
    size = np.hypot(slope_x, slope_y)
    return x, y, slope_y / size, -slope_x / size


def _glint(x, y, size):
    a = np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 2
    r = np.where(np.arange(8) % 2 == 0, size, size * 0.17)
    return np.column_stack([x + r * np.cos(a), y + r * np.sin(a)])


def _constellation(x, y):
    """Join stars into one figure with the shortest possible lines."""
    apart = np.hypot(x[:, None] - x, y[:, None] - y) + 1e-3
    tree = minimum_spanning_tree(apart).tocoo()
    return [[(x[a], y[a]), (x[b], y[b])] for a, b, d in zip(tree.row, tree.col, tree.data) if d < 22]


def draw(page, song, theme, box):
    rng = np.random.default_rng(1)
    end, high = song["duration"], page.height
    t = np.linspace(0, 1, 700)
    x, y, nx, ny = _river(box, high, t)
    loud = gaussian_filter1d(curve(song["relief"], 0, end, 700), 3)
    treble = gaussian_filter1d(curve(song["bands"][:, 2], 0, end, 700), 3)
    night, glow = np.array(to_rgb(theme["paper"])), np.array(to_rgb(theme["dust"]))
    for share, tone in ((1.0, 0.16), (0.68, 0.32), (0.40, 0.52), (0.17, 0.80)):
        left, right = share * (0.6 + 17 * loud**1.4), share * (0.6 + 6 * loud + 13 * loud * treble)
        bank = np.r_[np.column_stack([x - nx * left, y - ny * left]), np.column_stack([x + nx * right, y + ny * right])[::-1]]
        shapes(page, [bank], tuple(night + (glow - night) * tone))
    count = 2600
    at = rng.random(count)
    px, py, sx, sy = _river(box, high, at)
    off = rng.normal(0, 1, count) * (4 + 14 * np.interp(at, t, loud))
    dots(page, px + sx * off, py + sy * off, 0.04 + 0.13 * rng.random(count) ** 4, theme["ink"], alpha=0.75)
    events = events_between(song, 0, end, 320)
    if not len(events):
        return
    low, top = np.percentile(song["events"][:, 2], [3, 97])
    lift = np.clip((events[:, 2] - low) / max(8, top - low), 0, 1) - 0.5
    px, py, sx, sy = _river(box, high, events[:, 0] / end)
    px, py = px - sx * lift * 46, py - sy * lift * 46
    size = 0.22 + 0.75 * events[:, 3] ** 1.5 * np.clip(events[:, 1] / 1.2, 0.1, 1) ** 0.5
    named = []
    for part in song["sections"]:
        inside = np.flatnonzero((events[:, 0] >= part["start"]) & (events[:, 0] < part["end"]))
        chosen = inside[np.argsort(-size[inside], kind="stable")[:11]]
        named.extend(chosen)
        if len(chosen) > 2:
            lines(page, _constellation(px[chosen], py[chosen]), theme["line"], 0.14)
    named = np.array(named, int)
    rest = np.setdiff1d(np.arange(len(events)), named)
    dots(page, px[rest], py[rest], size[rest] * 0.42, theme["ink"])
    bright = named[size[named] >= np.percentile(size[named], 65)] if len(named) else named
    plain = np.setdiff1d(named, bright)
    dots(page, px[plain], py[plain], size[plain] * 0.75, theme["ink"])
    shapes(page, [_glint(*p) for p in zip(px[bright], py[bright], size[bright] * 2.7)], theme["accent"])
