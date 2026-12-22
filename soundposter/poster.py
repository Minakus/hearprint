# Author: Minakus
"""Put a song, a theme and a paper size together."""
import importlib
import io
import json
import re
from pathlib import Path

import numpy as np

from .audio import tags
from .canvas import new_page, save
from .lettering import caption
from .structure import listen

THEMES = Path(__file__).parent / "themes"
SIZES = {"A2": (420, 594), "A3": (297, 420), "A4": (210, 297)}
MOODS = ("calm", "restless", "driven")
MAX_PIXELS = 20000


def theme_names():
    return sorted(p.stem for p in THEMES.glob("*.json"))


def load_theme(name):
    """Load a theme by name, or from a path ending in .json."""
    path = Path(name) if str(name).endswith(".json") else THEMES / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"No theme called {name}. Choose from: {', '.join(theme_names())}")
    return json.loads(path.read_text("utf-8"))


def paper(size):
    """Turn A3 or 50x70 (cm) into millimetres."""
    if size.upper() in SIZES:
        return SIZES[size.upper()]
    match = re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", size.lower())
    if not match or not all(5 <= float(v) <= 200 for v in match.groups()):
        raise ValueError(f"Unknown size {size}. Use A2, A3, A4 or WIDTHxHEIGHT in cm, such as 50x70")
    width, height = (float(v) * 10 for v in match.groups())
    if not 1.2 <= height / width <= 1.8:
        raise ValueError(f"{size} is too wide or too narrow: posters are upright, 1.2 to 1.8 times as tall as wide")
    return width, height


def mood(song):
    """Which colouring suits the sound: a strong beat, long notes, or neither."""
    if len(song["beats"]) and song["energy"] > 0.55:
        return "driven"
    events = song["events"]
    held = np.average(events[:, 1], weights=events[:, 3]) if len(events) else 1.0
    return "calm" if held > 0.45 else "restless"


def hear(path, title=None, subtitle=None):
    """Analyse a file and settle its title and subtitle."""
    song = listen(path)
    stored = tags(path)
    song["title"] = stored.get("title") or Path(path).stem.replace("_", " ") if title is None else title
    song["subtitle"] = stored.get("artist", "") if subtitle is None else subtitle
    return song


def compose(song, theme_name, size="A3", chosen_mood=None):
    """Draw one poster and return its page."""
    theme = load_theme(theme_name)
    theme = {**theme, **theme["palettes"][chosen_mood or mood(song)]}
    page = new_page(*paper(size), theme["paper"])
    margin = theme["margin"]
    draw = importlib.import_module(f".drawings.{theme['draw']}", __package__).draw
    # Measure the title block first, so the drawing knows how much room is left.
    bottom = caption(page, theme, song["title"], song["subtitle"], song["duration"])
    words = list(page.patches)
    draw(page, song, theme, (margin, bottom + (margin * 0.6 if words else 0), 100 - margin, page.height - margin))
    for i, word in enumerate(words):
        word.set_zorder(page.layer + 1 + i)
    return page


def make(song, theme_name, output, size="A3", dpi=300, chosen_mood=None):
    """Draw one poster and save it."""
    kind = Path(output).suffix.lower()
    if kind not in (".png", ".svg", ".pdf"):
        raise ValueError(f"Cannot write {output}. Use a name ending in .png, .svg or .pdf")
    if kind == ".png" and not 20 <= dpi <= MAX_PIXELS / (max(paper(size)) / 25.4):
        raise ValueError(f"{dpi} dpi does not work for {size}. Use a lower --dpi, or write an SVG or PDF")
    save(compose(song, theme_name, size, chosen_mood), output, dpi)


def sheet(song, output, size="A3", chosen_mood=None, columns=4, width=900, gap=60):
    """Draw every theme side by side on one PNG."""
    from PIL import Image

    if Path(output).suffix.lower() != ".png":
        raise ValueError("The contact sheet is a PNG. Use a name ending in .png")
    pictures = []
    for name in theme_names():
        buffer = io.BytesIO()
        save(compose(song, name, size, chosen_mood), buffer, width / (paper(size)[0] / 25.4), "png")
        pictures.append(Image.open(buffer).convert("RGB"))
    w, h = pictures[0].size
    rows = -(-len(pictures) // columns)
    board = Image.new("RGB", (columns * (w + gap) + gap, rows * (h + gap) + gap), "#FFFFFF")
    for i, picture in enumerate(pictures):
        board.paste(picture, (gap + i % columns * (w + gap), gap + i // columns * (h + gap)))
    board.save(output)
