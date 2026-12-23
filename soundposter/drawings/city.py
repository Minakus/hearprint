# Author: Minakus
"""A city at night. Each tower is a moment, as tall as it is loud; lit windows are its notes."""
import numpy as np
from matplotlib.colors import to_rgb

from ..canvas import arc, shapes
from ..timing import cuts, curve, events_between

ROWS, TOWERS, PANES = 4, 9, 5

NEEDS = {"accent": str, "inks": list}  # palette entries besides paper and ink


def _box(x, y, wide, tall):
    return [(x, y), (x + wide, y), (x + wide, y + tall), (x, y + tall)]


def _roof(style, x, y, wide):
    """What stands on top of a tower: a stair, a mast, a slope, or nothing."""
    if style == 1:
        return [_box(x + wide * 0.18, y, wide * 0.64, wide * 0.16), _box(x + wide * 0.36, y, wide * 0.28, wide * 0.34)]
    if style == 2:
        return [_box(x + wide * 0.3, y, wide * 0.4, wide * 0.12), _box(x + wide * 0.48, y, wide * 0.04, wide * 0.75)]
    if style == 3:
        return [[(x, y), (x + wide, y), (x, y + wide * 0.45)]]
    return []


def _windows(song, start, end, x, y, wide, tall):
    pane = wide / (PANES + 0.8)
    floors = int((tall - pane * 0.6) / (pane * 1.3))
    lit = set()
    if floors > 0:
        for time, length, pitch, _ in events_between(song, start, end):
            first = (time - start) / (end - start) * PANES
            last = min(PANES - 1, int(first + length / (end - start) * PANES))
            floor = int(np.clip((pitch - 38) / 50, 0, 0.999) * floors)
            lit.update((column, floor) for column in range(int(first), last + 1))
    return [_box(x + pane * (0.55 + c), y + tall - pane * 1.3 * (floors - f) + pane * 0.2, pane * 0.7, pane * 0.9)
            for c, f in sorted(lit)]


def draw(page, song, theme, box):
    edges = cuts(song, ROWS * TOWERS)
    spans = list(zip(edges, edges[1:]))
    across = int(np.ceil(len(spans) / ROWS))
    far, near = np.array(to_rgb(theme["inks"][0])), np.array(to_rgb(theme["inks"][-1]))
    level = np.array([curve(song["relief"], a, b, 1)[0] for a, b in spans])
    level = (level / (level.max() + 1e-9)) ** 1.3
    moon_x, moon_y = 14 + 72 * edges[int(np.argmax(level))] / song["duration"], page.height * 0.90
    crescent = np.vstack([arc(moon_x, moon_y, 5, 60, 300), arc(moon_x + 2.5, moon_y, 4.33, 270, 90)])
    shapes(page, [crescent], theme["accent"])
    foot, horizon = box[1], page.height * 0.52
    wide = 100 / (across - 0.5)
    for row in range(ROWS):
        ground = horizon + (foot - horizon) * row / (ROWS - 1)
        tone = tuple(far + (near - far) * row / (ROWS - 1))
        walls, lit = [_box(0, 0, 100, ground)], []
        for i, (start, end) in enumerate(spans[row * across : (row + 1) * across]):
            tall = page.height * (0.015 + 0.30 * level[row * across + i])
            treble = curve(song["bands"][:, 2], start, end, 1)[0]
            body = wide * (0.98 - 0.34 * treble)
            x = (i - 0.5 * (row % 2)) * wide + (wide - body) / 2
            notes = events_between(song, start, end)
            style = int(notes[np.argmax(notes[:, 3]), 2]) % 4 if len(notes) else 0
            walls += [_box(x, ground - 1, body, tall + 1), *_roof(style, x, ground + tall - 0.15, body)]
            lit += _windows(song, start, end, x, ground, body, tall)
        shapes(page, walls, tone)
        shapes(page, lit, theme["accent"])
