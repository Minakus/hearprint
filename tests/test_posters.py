# Author: Minakus
"""What the posters promise: same sound, same poster; different sound, different poster."""
import io
import itertools
import json
import subprocess

import numpy as np
import pytest
from PIL import Image

from hearprint import poster
from hearprint.canvas import new_page, save
from hearprint.features import DT
from hearprint.timing import events_between

THEMES = poster.theme_names()


def picture(song, theme, mood="calm"):
    """A small grey picture. One mood for all, so colour cannot be what tells posters apart."""
    buffer = io.BytesIO()
    save(poster.compose(song, theme, "A3", mood), buffer, 40, "png")
    return np.asarray(Image.open(buffer).convert("L"), int)


def changed(a, b):
    """Of the pixels either poster draws on, the share that clearly differ."""
    paper = a[0, 0]
    drawn = (abs(a - paper) > 16) | (abs(b - paper) > 16)
    return float((abs(a - b) > 16)[drawn].mean())


@pytest.fixture(scope="session")
def songs(sounds):
    return {name: poster.hear(path, title="", subtitle="") for name, path in sounds.items()}


@pytest.mark.parametrize("theme", THEMES)
def test_different_sounds_give_clearly_different_posters(songs, theme):
    pictures = {name: picture(song, theme) for name, song in songs.items()}
    for a, b in itertools.combinations(pictures, 2):
        assert changed(pictures[a], pictures[b]) > 0.15, f"{theme}: {a} looks like {b}"


@pytest.mark.parametrize("theme", THEMES)
def test_volume_does_not_change_the_poster(sounds, songs, theme, tmp_path):
    quiet = tmp_path / "quiet.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(sounds["piano"]), "-af", "volume=0.5", str(quiet)], check=True)
    assert changed(picture(songs["piano"], theme), picture(poster.hear(quiet, "", ""), theme)) < 0.005


def test_each_kind_of_sound_gets_its_own_mood(songs):
    assert {name: poster.mood(song) for name, song in songs.items()} == {
        "piano": "calm", "techno": "driven", "voice": "restless"}


@pytest.mark.parametrize("minutes", [2, 10, 60])
def test_glaze_bands_show_however_long_the_file_is(minutes):
    """Half-second notes, one every two seconds, on a steady sound."""
    end, frames = minutes * 60.0, int(minutes * 60 / DT)
    events = np.array([(t, 0.5, 60, 0.9) for t in np.arange(1, end - 1, 2)])
    song = {"duration": end, "beats": np.zeros(0), "relief": np.full(frames, 0.8), "events": events,
            "sections": [{"start": 0, "end": end, "kind": 0, "loud": 0.8}], "title": "", "subtitle": "", "energy": 0.5}
    grey = picture(song, "kiln")
    pots = abs(grey - grey[0, 0]) > 16
    assert (grey[pots] < 150).mean() > 0.12


@pytest.mark.parametrize("most", [7, 46, 130, 320])
@pytest.mark.parametrize("seconds, reach", [(10, 0), (600, 510), (3600, 3080)])
def test_a_long_window_is_not_summed_up_by_its_loudest_minute(seconds, reach, most):
    times = np.arange(0, seconds, 0.25)
    events = np.column_stack([times, np.full((len(times), 2), 0.5), np.where(times < 60, 0.9, 0.5)])
    found = events_between({"events": events}, 0, seconds, most)
    assert len(found) == min(most, len(times)) and (np.diff(found[:, 0]) > 0).all()
    assert found[-1, 0] >= reach


@pytest.mark.parametrize("kind", ["png", "svg", "pdf"])
def test_same_input_gives_the_same_bytes(sounds, tmp_path, kind):
    files = [tmp_path / f"{i}.{kind}" for i in (1, 2)]
    for file in files:
        poster.make(poster.hear(sounds["voice"]), "stars", file, "A4", 60)
    assert files[0].read_bytes() == files[1].read_bytes()


@pytest.mark.parametrize("size, pixels", [("A3", (3508, 4961)), ("A2", (4961, 7016)), ("50x70", (5906, 8268))])
def test_print_sizes_at_300_dpi(songs, tmp_path, size, pixels):
    Image.MAX_IMAGE_PIXELS = None
    poster.make(songs["piano"], "ranges", tmp_path / "p.png", size)
    with Image.open(tmp_path / "p.png") as image:
        assert image.size == pixels
        assert round(image.info["dpi"][0]) == 300


@pytest.mark.parametrize("theme", THEMES)
def test_vector_files_stay_small(songs, tmp_path, theme):
    poster.make(songs["techno"], theme, tmp_path / "p.svg")
    assert (tmp_path / "p.svg").stat().st_size < 3_000_000
    assert b"<image" not in (tmp_path / "p.svg").read_bytes()


@pytest.mark.parametrize("theme", THEMES)
def test_themes_are_complete(theme):
    data = poster.load_theme(theme)
    assert set(data["palettes"]) == set(poster.MOODS)
    keys = [set(p) for p in data["palettes"].values()]
    assert keys[0] == keys[1] == keys[2] and {"paper", "ink"} <= keys[0]


def test_a_theme_can_be_one_json_file_anywhere(songs, tmp_path):
    mine = poster.load_theme("groove")
    mine["palettes"]["calm"]["paper"] = "#00FF00"
    (tmp_path / "mine.json").write_text(json.dumps(mine), "utf-8")
    page = poster.compose(songs["piano"], str(tmp_path / "mine.json"))
    assert page.figure.get_facecolor()[:3] == (0, 1, 0)


def test_contact_sheet(songs, tmp_path):
    poster.sheet(songs["voice"], tmp_path / "all.png", width=120)
    assert Image.open(tmp_path / "all.png").width == 4 * (120 + 60) + 60


@pytest.mark.parametrize("size", ["A3", "A4", "50x70", "33.3x47.7"])
def test_no_pixel_is_lost_to_rounding(songs, size):
    for dpi in (*range(20, 60), 72, 96):
        buffer = io.BytesIO()
        save(new_page(*poster.paper(size), "white"), buffer, dpi, "png")
        assert Image.open(buffer).size == tuple(round(mm / 25.4 * dpi) for mm in poster.paper(size))
