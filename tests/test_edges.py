# Author: Minakus
"""Awkward input: tiny, silent, stereo, hour-long, broken, and titles in any script."""
import subprocess

import numpy as np
import pytest

from hearprint import lettering, poster
from hearprint.cli import main
from hearprint.lettering import _wrapped, clock, outline
from hearprint.structure import listen

RATE = 22050


@pytest.mark.parametrize("theme", poster.theme_names())
@pytest.mark.parametrize("samples", [
    pytest.param(np.zeros(RATE * 5), id="silent"),
    pytest.param(np.sin(np.arange(200) / 5) * 0.5, id="ten-milliseconds"),
    pytest.param(np.sin(np.arange(RATE * 2) / 8) * 0.5, id="two-seconds"),
    pytest.param(np.random.default_rng(0).uniform(-0.5, 0.5, RATE * 20), id="noise"),
])
def test_every_theme_survives(wav, tmp_path, theme, samples):
    song = poster.hear(wav("odd.wav", samples))
    poster.make(song, theme, tmp_path / "p.png", "A4", 30)


def test_a_damaged_file_still_gives_a_poster(sounds, tmp_path):
    good, bad = tmp_path / "good.mp3", tmp_path / "bad.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(sounds["techno"]), str(good)], check=True)
    data = np.frombuffer(good.read_bytes(), np.uint8).copy()
    rng = np.random.default_rng(0)
    data[rng.integers(5000, len(data), len(data) // 50)] = 255
    bad.write_bytes(np.tile(data, 10).tobytes())
    assert poster.hear(bad)["duration"] > 60


def test_silence_is_reported(wav, tmp_path, capsys):
    assert main([str(wav("quiet.wav", np.zeros(RATE))), "-o", str(tmp_path / "p.svg")]) == 0
    assert "silent" in capsys.readouterr().err


def test_stereo_matches_mono(wav):
    tone = np.sin(np.arange(RATE * 3) / 9) * 0.4
    mono, stereo = listen(wav("m.wav", tone)), listen(wav("s.wav", np.column_stack([tone, tone])))
    assert np.allclose(mono["loud"], stereo["loud"], atol=0.02)


def test_an_hour_stays_small(wav, tmp_path):
    rng = np.random.default_rng(0)
    beat = rng.uniform(-0.5, 0.5, 4000) * np.exp(-np.arange(4000) / 400)
    song = poster.hear(wav("hour.wav", np.tile(beat, 7200), 8000))
    assert song["duration"] == pytest.approx(3600, abs=1)
    for theme in poster.theme_names():
        poster.make(song, theme, tmp_path / "p.svg")
        assert (tmp_path / "p.svg").stat().st_size < 3_000_000


@pytest.mark.parametrize("title", ["Çığ düşerken", "夜の港", "Полночь", "ليل طويل", "Πέλαγος", "🎹 & $5 <b>", "\n\t", "a" * 300,
                                   "A very long title that goes on and on, for as long as the evening lasts, and then some"])
def test_any_title(wav, tmp_path, title):
    song = poster.hear(wav("ünïcode dosya 音.wav", np.sin(np.arange(RATE) / 9) * 0.4), title, title)
    for theme in ("groove", "stars"):
        poster.make(song, theme, tmp_path / f"p-{theme}.svg")


@pytest.mark.parametrize("title", ["夜の港", "\u2800", "a夜", "$5 $x$"])
@pytest.mark.parametrize("style", ["serif", "sans", "heavy", "geometric"])
def test_titles_no_font_can_draw(monkeypatch, title, style):
    """As on a computer without Japanese fonts."""
    monkeypatch.setattr("hearprint.lettering.FALLBACKS", ("DejaVu Sans",))
    lettering._font.cache_clear()
    outline(title, style, 7)
    lettering._font.cache_clear()


def test_missing_characters_are_reported(wav, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("hearprint.lettering.FALLBACKS", ("DejaVu Sans",))
    lettering._font.cache_clear()
    sound = str(wav("t.wav", np.ones(RATE) * 0.1))
    assert main([sound, "--title", "a 夜の夜", "-o", str(tmp_path / "p.svg")]) == 0
    assert "夜の" in capsys.readouterr().err
    assert main([sound, "--title", "Полночь, Çığ $5", "-o", str(tmp_path / "p.svg")]) == 0
    assert capsys.readouterr().err == ""
    lettering._font.cache_clear()


def test_long_titles_shrink_to_fit():
    for text in ("a" * 300, "many words " * 20):
        rows, size = _wrapped(text.strip(), "heavy", 7, 84)
        assert len(rows) <= 2 and all(outline(row, "heavy", size)[1] <= 84.1 for row in rows)


def test_title_defaults_to_the_file_name(wav):
    assert poster.hear(wav("late_train.wav", np.zeros(RATE)))["title"] == "late train"


def test_clock():
    assert [clock(s) for s in (0.2, 59.6, 222, 3725)] == ["0:00", "1:00", "3:42", "1:02:05"]


@pytest.mark.parametrize("arguments, message", [
    (["missing.mp3"], "No such file"),
    (["{text}"], "Could not read any sound"),
    (["{empty}"], "Could not read any sound"),
    (["{tone}", "-t", "nope"], "Choose from"),
    (["{tone}", "-s", "huge"], "Cannot use size"),
    (["{tone}", "-s", "70x50"], "upright"),
    (["{tone}", "-o", "poster.gif"], ".png, .svg or .pdf"),
    (["{tone}", "--dpi", "99999"], "dpi does not work"),
])
def test_mistakes_get_a_plain_answer(wav, tmp_path, capsys, arguments, message):
    (tmp_path / "text.mp3").write_text("this is not music")
    (tmp_path / "empty.mp3").write_bytes(b"")
    names = {"text": tmp_path / "text.mp3", "empty": tmp_path / "empty.mp3", "tone": wav("t.wav", np.ones(RATE) * 0.1)}
    assert main([a.format(**names) for a in arguments]) == 1
    assert message in capsys.readouterr().err
