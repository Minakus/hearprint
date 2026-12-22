# Author: Minakus
"""Rebuild the pictures in docs/images from the demo sounds.

    python examples/make_gallery.py
"""
import io
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1]))
import make_sounds  # noqa: E402
from soundposter import poster  # noqa: E402
from soundposter.canvas import save  # noqa: E402

IMAGES = Path(__file__).parents[1] / "docs" / "images"
TITLES = {"song": "Paper Boats", "piano": "Slow Water", "techno": "Warehouse at Four", "voice": "Field Notes"}
GAP = 24


def picture(song, theme, width):
    buffer = io.BytesIO()
    # Draw at twice the size and shrink, which keeps thin lines clean.
    save(poster.compose(song, theme), buffer, 2 * width / (297 / 25.4), "png")
    big = Image.open(buffer).convert("RGB")
    return big.resize((width, round(width * big.height / big.width)), Image.LANCZOS)


def board(rows, name):
    wide, tall = rows[0][0].size
    canvas = Image.new("RGB", (len(rows[0]) * (wide + GAP) - GAP, len(rows) * (tall + GAP) - GAP), "white")
    for r, row in enumerate(rows):
        for c, item in enumerate(row):
            canvas.paste(item, (c * (wide + GAP), r * (tall + GAP)))
    canvas.save(IMAGES / name, optimize=True)
    print("wrote", IMAGES / name, (IMAGES / name).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    IMAGES.mkdir(parents=True, exist_ok=True)
    songs = {}
    with tempfile.TemporaryDirectory() as folder:
        for name, title in TITLES.items():
            file = Path(folder) / f"{name}.wav"
            make_sounds.write(file, getattr(make_sounds, name)())
            songs[name] = poster.hear(file, title, "")
    board([[picture(songs["song"], t, 300) for t in ("ranges", "loom", "meadow", "groove", "stars", "blocks")]], "one-song.png")
    board([[picture(songs[n], t, 420) for n in ("piano", "techno", "voice")] for t in ("groove", "kiln", "ranges")], "three-sounds.png")
    for theme in poster.theme_names():
        board([[picture(songs[n], theme, 300) for n in ("song", "piano", "techno", "voice")]], f"theme-{theme}.png")
