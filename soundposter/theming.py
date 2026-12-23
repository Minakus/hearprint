# Author: Minakus
"""Load theme files and explain what is wrong with a home-made one."""
import json
from pathlib import Path

from matplotlib.colors import is_color_like

from .lettering import FILES

HERE = Path(__file__).parent
THEMES = HERE / "themes"
MOODS = ("calm", "restless", "driven")


def theme_names():
    return sorted(p.stem for p in THEMES.glob("*.json"))


def _colour(value):
    return isinstance(value, str) and is_color_like(value)


def _model(drawing):
    """The palette of a built-in theme with the same drawing: which colours it needs."""
    for name in theme_names():
        theme = json.loads((THEMES / f"{name}.json").read_text("utf-8-sig"))
        if theme.get("draw") == drawing:
            return theme["palettes"]["calm"]
    return {"paper": "", "ink": ""}


def _problem(theme):
    """Say what is wrong with a theme, or return None."""
    if not isinstance(theme, dict):
        return "it must hold one JSON object"
    drawings = sorted(p.stem for p in (HERE / "drawings").glob("[!_]*.py"))
    choices = {"draw": drawings, "font": list(FILES), "small_font": list(FILES), "align": ["left", "center"]}
    for key, allowed in choices.items():
        if key in theme or key in ("draw", "font"):
            if theme.get(key) not in allowed:
                return f'"{key}" must be one of: {", ".join(allowed)}'
    for key, low, high in (("title_size", 1, 20), ("margin", 0, 20)):
        value = theme.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            return f'"{key}" must be a number from {low} to {high}'
    palettes = theme.get("palettes")
    if not isinstance(palettes, dict):
        return f'"palettes" must hold {", ".join(MOODS)}'
    model = _model(theme["draw"])
    for mood in MOODS:
        if not isinstance(palettes.get(mood), dict):
            return f'"palettes" needs "{mood}"'
        for key, example in model.items():
            value = palettes[mood].get(key)
            if isinstance(example, list):
                if not isinstance(value, list) or not value or not all(map(_colour, value)):
                    return f'"{key}" in "{mood}" must be a list of colours such as ["#1C3A54", "#B4623C"]'
            elif not _colour(value):
                return f'"{key}" in "{mood}" must be a colour such as "#1C3A54"'
    return None


def load_theme(name):
    """Load a theme by name, or from a path ending in .json."""
    path = Path(name) if str(name).lower().endswith(".json") else THEMES / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"No theme called {name}. Choose from: {', '.join(theme_names())}")
    try:
        theme = json.loads(path.read_text("utf-8-sig"))
    except (ValueError, RecursionError) as problem:
        raise ValueError(f"Theme file {path} is not valid JSON: {problem}") from None
    if problem := _problem(theme):
        raise ValueError(f"Theme file {path}: {problem}")
    return theme
