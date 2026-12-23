# Author: Minakus
"""A tiny drawing surface. The page is 100 units wide and y points up, whatever the paper size."""
import matplotlib
import numpy as np
from matplotlib.collections import EllipseCollection, LineCollection, PolyCollection
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch

WIDTH = 100.0


def new_page(width_mm, height_mm, paper):
    figure = Figure(figsize=(width_mm / 25.4, height_mm / 25.4), facecolor=paper)
    page = figure.add_axes([0, 0, 1, 1])
    page.set(xlim=(0, WIDTH), ylim=(0, WIDTH * height_mm / width_mm))
    page.axis("off")
    page.height = WIDTH * height_mm / width_mm
    page.points = width_mm / 25.4 * 72 / WIDTH  # typographic points per unit
    page.layer = 0
    return page


def _place(page, artist):
    page.layer += 1
    artist.set_zorder(page.layer)
    page.add_artist(artist)
    return artist


def shapes(page, outlines, fill, edge="none", width=0.0, alpha=None):
    """Fill closed outlines (each an (n, 2) array). `fill` is one colour or one per outline."""
    if len(outlines):
        _place(page, PolyCollection(outlines, facecolors=fill, edgecolors=edge, alpha=alpha,
                                    linewidths=width * page.points, joinstyle="round"))


def lines(page, paths, color, width, alpha=None):
    """Stroke open paths. `width` is in page units, one value or one per path."""
    if len(paths):
        _place(page, LineCollection(paths, colors=color, alpha=alpha, capstyle="round", joinstyle="round",
                                    linewidths=np.asarray(width, float) * page.points))


def dots(page, x, y, radius, color, alpha=None):
    """Draw filled circles."""
    x = np.atleast_1d(np.asarray(x, float))
    if len(x):
        size = np.broadcast_to(np.asarray(radius, float) * 2, x.shape)
        spots = np.column_stack([x, np.broadcast_to(y, x.shape)])
        _place(page, EllipseCollection(size, size, np.zeros(len(x)), units="xy", offsets=spots, alpha=alpha,
                                       offset_transform=page.transData, facecolors=color, edgecolors="none"))


def glyphs(page, path, color):
    """Fill a compound path, such as a line of text."""
    _place(page, PathPatch(path, facecolor=color, edgecolor="none", linewidth=0))


def arc(x, y, radius, start, stop, steps=48):
    """Points on a circle, angles in degrees."""
    a = np.radians(np.linspace(start, stop, steps))
    return np.column_stack([x + radius * np.cos(a), y + radius * np.sin(a)])


def save(page, path, dpi=300, kind=None):
    """Write PNG, SVG or PDF. The same page always gives the same bytes."""
    kind = kind or str(path).rsplit(".", 1)[-1].lower()
    figure = page.figure
    metadata = {"svg": {"Date": None}, "pdf": {"CreationDate": None}, "png": {"Software": "hearprint"}}[kind]
    with matplotlib.rc_context({"svg.hashsalt": "hearprint", "path.simplify": False}):
        if kind == "png":
            # Older Matplotlib cuts 119.9999 pixels down to 119, so aim just above the whole number.
            figure.set_size_inches((np.round(figure.get_size_inches() * dpi) + 1e-4) / dpi)
        figure.savefig(path, format=kind, dpi=dpi, metadata=metadata, facecolor=figure.get_facecolor())
