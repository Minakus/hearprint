# Author: Minakus
"""Wild flowers, one for each section. Leaves are notes; the twelve petals are the twelve pitches."""
import numpy as np

from ..canvas import dots, lines, shapes
from ..timing import curve, events_between

NEEDS = {"accent": str, "inks": list, "leaf": str, "stem": str}  # palette entries besides paper and ink


def _leaf(x, y, angle, length, width):
    t = np.linspace(0, 1, 14)
    half = width * np.sin(np.pi * t**0.8)
    bend = 0.12 * length * np.sin(np.pi * t)
    along = np.r_[t, t[::-1]] * length
    across = np.r_[half + bend, (-half + bend)[::-1]]
    if np.cos(angle) < 0:
        across = -across
    return np.column_stack([x + along * np.cos(angle) - across * np.sin(angle),
                            y + along * np.sin(angle) + across * np.cos(angle)])


def _flower(page, song, theme, part, foot, x, tall, slot):
    start, end, kind = part["start"], part["end"], part["kind"]
    inks = theme["inks"]
    ink = inks[kind % len(inks)]
    lean = (x - 50) / 50 * slot * 0.3
    t = np.linspace(0, 1, 60)
    sway = np.cumsum(curve(song["loud"], start, end, 60) - 0.5) / 60
    stem_x = x + lean * t**1.6 + slot * 0.8 * (sway - sway[0]) * np.sin(np.pi * t * 0.5)
    stem_y = foot + tall * t
    head = slot * (0.26 + 0.46 * part["loud"])
    edge = head + 3
    stem_x += (np.clip(stem_x[-1], edge, 100 - edge) - stem_x[-1]) * t**1.6
    lines(page, [np.column_stack([stem_x, stem_y])], theme["stem"], 0.35)
    events = events_between(song, start, end, 46)
    middle = np.median(song["events"][:, 2]) if len(song["events"]) else 60
    leaves = []
    for time, length, pitch, strength in events:
        at = 0.06 + 0.80 * (time - start) / (end - start)
        px, py = np.interp(at, t, stem_x), np.interp(at, t, stem_y)
        long = slot * (0.16 + 0.66 * strength * min(1.3, length / 1.3) ** 0.6) * (1.15 - 0.6 * at)
        rise = np.radians(38)
        angle = rise if pitch >= middle else np.pi - rise
        leaves.append(_leaf(px, py, angle, long, long * 0.15))
    shapes(page, leaves, theme["leaf"])
    a, b = int(start / song["duration"] * len(song["notes"])), int(np.ceil(end / song["duration"] * len(song["notes"])))
    chroma = song["notes"][a:b].mean(0).reshape(-1, 12).sum(0)
    chroma = (chroma / (chroma.max() + 1e-9)) ** 0.6
    hx, hy = stem_x[-1], stem_y[-1]
    petals = [_leaf(hx, hy, np.pi / 2 - i * np.pi / 6, head * (0.25 + 0.75 * v), head * 0.20 * (0.5 + 0.5 * v))
              for i, v in enumerate(chroma)]
    shapes(page, petals, ink)
    dots(page, hx, hy, head * 0.2, theme["accent"])


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    parts = song["sections"]
    slot = min((x1 - x0) / len(parts), 26)
    full = max(slot, 13)
    longest = max(p["end"] - p["start"] for p in parts)
    start_x = 50 - slot * (len(parts) - 1) / 2
    for i, part in enumerate(parts):
        share = ((part["end"] - part["start"]) / longest) ** 0.5
        tall = (y1 - y0 - full * 0.6) * (0.32 + 0.68 * share)
        _flower(page, song, theme, part, y0, start_x + i * slot, tall, full)
