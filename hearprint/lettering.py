# Author: Minakus
"""Set the title block. Text becomes outlines, so posters never depend on installed fonts."""
from functools import lru_cache
from pathlib import Path

from matplotlib.font_manager import FontProperties, fontManager, get_font
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

from .canvas import glyphs

FONTS = Path(__file__).parent / "fonts"
FILES = {
    "serif": "LinLibertine_DR_G.ttf",
    "sans": "Rubik-Regular.ttf",
    "heavy": "Rubik-Bold.ttf",
    "geometric": "ReemKufi.ttf",
}
# Used only for characters the bundled fonts lack, in this order, when installed.
FALLBACKS = ("Noto Sans", "Noto Sans CJK JP", "Yu Gothic", "Hiragino Sans", "Microsoft YaHei", "PingFang SC",
             "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans Arabic", "Noto Sans Hebrew", "Segoe UI",
             "Nirmala UI", "Arial Unicode MS", "Segoe UI Symbol", "Segoe UI Emoji", "DejaVu Sans")


@lru_cache
def _font(style, text):
    path = FONTS / FILES[style]
    face = get_font(str(path))
    if all(face.get_char_index(ord(c)) for c in text if not c.isspace()):
        return FontProperties(fname=str(path))
    if str(path) not in {f.fname for f in fontManager.ttflist}:
        fontManager.addfont(str(path))
    installed = {f.name for f in fontManager.ttflist}
    families = [face.family_name, *(f for f in FALLBACKS if f in installed)]
    return FontProperties(family=families, weight="bold" if style == "heavy" else "regular")


def outline(text, style, size):
    """Return the outline of one line of text, its left edge at x = 0, and its width."""
    if style == "geometric":
        text = text.replace(" ", "  ")  # its own word space is too narrow at title size
    path = TextPath((0, 0), text, size=size, prop=_font(style, text), usetex=False)
    if not len(path.vertices):
        return None, 0.0
    box = path.get_extents()
    return path.transformed(Affine2D().translate(-box.x0, 0)), box.width


def _clean(text):
    # A dollar sign would switch matplotlib to maths, and control characters have no shape.
    return " ".join("".join(c if c.isprintable() else " " for c in text or "").split()).replace("$", r"\$")


def _wrapped(text, style, size, room):
    """One line if it fits, two if it is long, and smaller type if that is still too wide."""
    options = [[text]]
    words = text.split(" ")
    if outline(text, style, size)[1] > room and len(words) > 1:
        halves = [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
        # Outlining is slow, so only the most even splits compete.
        halves = sorted(halves, key=lambda h: abs(len(h[0]) - len(h[1])))[:3]
        options.append(min(halves, key=lambda h: max(outline(t, style, size)[1] for t in h)))
    best = options[-1]
    widest = max(outline(t, style, size)[1] for t in best)
    return best, size * min(1.0, room / max(widest, 1e-6))


def clock(seconds):
    minutes, rest = divmod(int(round(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{rest:02}" if hours else f"{minutes}:{rest:02}"


def caption(page, theme, title, subtitle, duration):
    """Draw the title block and return the height it takes up, measured from the page bottom."""
    title, subtitle = _clean(title), _clean(subtitle)
    left = theme["margin"]
    if not title and not subtitle:
        return left
    room = 100 - 2 * left
    style, small = theme["font"], theme.get("small_font", theme["font"])
    centred = theme.get("align") == "center"
    note = clock(duration)
    y = left

    def put(text, face, size, colour, right=False):
        path, width = outline(text, face, size)
        if path is not None:
            x = 50 - width / 2 if centred else 100 - left - width if right else left
            glyphs(page, path.transformed(Affine2D().translate(x, y)), colour)

    minor = 2.7 if small == "serif" else 2.3
    note_width = outline(note, small, minor)[1]
    if centred:
        put(note, small, minor, theme["ink"])
        y += minor * 1.55
    else:
        put(note, small, minor, theme["ink"], right=True)
    if subtitle:
        limit = room if centred else room - note_width - 4
        _, size = _wrapped(subtitle.replace(" ", "\u00a0"), small, minor, limit)
        put(subtitle, small, size, theme["ink"])
        y += minor * 1.75
    elif not centred and title:
        room -= note_width + 4
    if title:
        rows, size = _wrapped(title, style, theme["title_size"], room)
        for row in reversed(rows):
            put(row, style, size, theme["ink"])
            y += size * 1.08
    return y
