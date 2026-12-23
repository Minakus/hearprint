# Contributing

New themes are the most welcome contribution.

## Set up

```
pip install -e ".[test]"
python -m pytest -q
python examples/make_sounds.py sounds
```

## Add a colouring: one JSON file

Copy a file in `soundposter/themes`, rename it and edit it. `draw` names the drawing it uses. Keep all three palettes, each with the same keys. The fonts are `serif`, `sans`, `heavy` and `geometric`. Check it with:

```
python -m soundposter sounds/song.wav --theme your-theme -o poster.png
```

## Add a drawing: one function and its JSON file

Create `soundposter/drawings/ladder.py`:

```python
# Author: you
"""A ladder with one rung for each note."""
from ..canvas import lines

NEEDS = {}  # palette entries besides paper and ink, such as {"inks": list, "accent": str}


def draw(page, song, theme, box):
    x0, y0, x1, y1 = box
    for time, length, pitch, strength in song["events"]:
        y = y0 + (y1 - y0) * time / song["duration"]
        half = (x1 - x0) / 2 * strength
        lines(page, [[(50 - half, y), (50 + half, y)]], theme["ink"], 0.1 + 0.3 * length)
```

Then add `soundposter/themes/ladder.json` with `"draw": "ladder"`. The tests pick it up by themselves.

The page is 100 units wide, y points up, and `box` is the area left free by the title. `canvas.py` has `shapes`, `lines`, `dots` and `arc`.

What is in `song`:

| Key | Meaning |
| --- | --- |
| `duration` | seconds |
| `loud` | loudness per frame, 0 to 1 |
| `relief` | the same, spread over the song's own range; use it for heights |
| `bands` | bass, middle and treble per frame, 0 to 1 |
| `notes` | strength of 60 semitones per frame, from C2 |
| `events` | single notes: time, length, MIDI pitch, strength |
| `beats` | beat times, empty when there is no steady beat |
| `sections` | dicts with `start`, `end`, `kind`, `loud`; similar sections share a `kind` |
| `energy` | 0 (calm) to 1 (intense) |

`timing.py` cuts a song into bar-aligned slices (`cuts`) and resamples curves (`curve`).

## What makes a theme fit

- Piano, techno and speech must be easy to tell apart, without the help of colour. A test checks this.
- No axes, grids or colour bars. It should look like something you would hang up, not a chart.
- Every shape should mean something in the sound. Say what in the docstring.
- Look at it at full size as well as small. Run `python examples/make_gallery.py` to rebuild the README pictures.
- Only synthetic or clearly licensed audio in the repository.
