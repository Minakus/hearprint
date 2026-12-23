# Author: Minakus
"""Titles stored in files, files without sound, theme files with mistakes, and paper sizes."""
import json
import subprocess

import pytest

from soundposter import poster
from soundposter.audio import AudioError, blocks, tags
from soundposter.cli import main

CHAPTERS = """;FFMETADATA1
{head}[CHAPTER]
TIMEBASE=1/1000
START=0
END=500
title=Chapter one
artist=Narrator
[CHAPTER]
TIMEBASE=1/1000
START=500
END=1000
title=Chapter two
"""
CODECS = {"ogg": "libvorbis", "oga": "flac", "opus": "libopus", "mp3": "libmp3lame", "flac": "flac",
          "m4a": "aac", "wav": "pcm_s16le", "mka": "libopus"}


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def tagged(path, *options):
    ffmpeg("-f", "lavfi", "-i", "sine=440:d=1", *options, "-c:a", CODECS[path.suffix[1:]], path)
    return path


@pytest.mark.parametrize("kind", CODECS)
def test_stored_title_and_artist(tmp_path, kind):
    file = tagged(tmp_path / f"t.{kind}", "-metadata", "title=Gece Treni", "-metadata", "artist=Ada")
    assert tags(file) == {"title": "Gece Treni", "artist": "Ada"}


@pytest.mark.parametrize("kind", ["mp3", "ogg", "opus"])
@pytest.mark.parametrize("title", [r"AC\DC", "a=b; c #1", "[Intro]", "one\u2028two", "tail\\"])
def test_odd_characters_in_titles(tmp_path, kind, title):
    assert tags(tagged(tmp_path / f"t.{kind}", "-metadata", f"title={title}"))["title"] == title


def test_other_tags_cannot_pose_as_the_title(tmp_path):
    file = tagged(tmp_path / "t.flac", "-metadata", "comment=notes\ntitle=Not this\n[x]", "-metadata", "title=This")
    assert tags(file) == {"title": "This"}


@pytest.mark.parametrize("kind", ["mp3", "m4a", "mka", "ogg", "opus"])
@pytest.mark.parametrize("head, expected", [("", {}), ("title=Episode 2\nartist=Ada\n", {"title": "Episode 2", "artist": "Ada"})])
def test_chapter_names_are_not_the_title(tmp_path, kind, head, expected):
    (tmp_path / "ch.txt").write_text(CHAPTERS.format(head=head), "utf-8")
    file = tagged(tmp_path / f"podcast_ep2.{kind}", "-i", tmp_path / "ch.txt", "-map", "0:a", "-map_metadata", 1, "-map_chapters", 1)
    assert tags(file) == expected


def test_a_track_label_in_a_video_is_not_the_title(tmp_path):
    file = tagged(tmp_path / "film.mka", "-metadata:s:a:0", "title=English 5.1")
    assert tags(file) == {}


@pytest.mark.parametrize("name, source", [("v.mp4", "testsrc=d=1"), ("v.mkv", "testsrc=d=1"), ("p.png", "color=s=64x64:d=0.04"), ("g.gif", "testsrc=d=1")])
def test_files_without_sound_say_so(tmp_path, name, source):
    ffmpeg("-f", "lavfi", "-i", source, tmp_path / name)
    with pytest.raises(AudioError, match="it has no audio in it"):
        list(blocks(tmp_path / name))


def edit(**changes):
    def change(theme):
        theme.update(changes)
        return theme
    return change


def without(key):
    return lambda theme: {k: v for k, v in theme.items() if k != key}


def palette(**changes):
    def change(theme):
        theme["palettes"]["calm"].update(changes)
        return theme
    return change


def no_inks(theme):
    del theme["palettes"]["calm"]["inks"]
    return theme


@pytest.mark.parametrize("change, message", [
    (edit(font="Arial"), "serif, sans, heavy, geometric"),
    (edit(small_font=["sans"]), "serif, sans, heavy, geometric"),
    (without("font"), "font"),
    (without("margin"), "margin"),
    (without("palettes"), "palettes"),
    (without("draw"), "draw"),
    (edit(draw="nope"), "ranges"),
    (edit(draw="../poster"), "ranges"),
    (edit(draw="__init__"), "ranges"),
    (edit(title_size="8"), "title_size"),
    (edit(title_size=0), "title_size"),
    (edit(margin=60), "margin"),
    (edit(margin=float("nan")), "margin"),
    (edit(margin=True), "margin"),
    (edit(align="right"), "align"),
    (edit(palettes=[]), "palettes"),
    (lambda t: edit(palettes={"calm": t["palettes"]["calm"]})(t), "restless"),
    (no_inks, "inks"),
    (palette(paper="#12"), "paper"),
    (palette(paper=5), "paper"),
    (palette(inks="#123456"), "inks"),
    (palette(inks=[]), "inks"),
    (palette(inks=["red", "nocolour"]), "inks"),
    (lambda t: [t], "object"),
    (lambda t: "text", "object"),
])
def test_theme_mistakes_get_one_line(wav, tmp_path, capsys, change, message):
    file = tmp_path / "mine.json"
    file.write_text(json.dumps(change(poster.load_theme("ranges"))), "utf-8")
    assert main([str(wav("t.wav", [0.1] * 22050)), "-t", str(file), "-o", str(tmp_path / "p.svg")]) == 1
    error = capsys.readouterr().err
    assert message in error and "mine.json" in error and error.count("\n") == 1


@pytest.mark.parametrize("data", [b"{", b"", b"\xff\xfe\x00", b'{"draw": "ranges",}'])
def test_unreadable_theme_files_are_named(tmp_path, data):
    (tmp_path / "mine.json").write_bytes(data)
    with pytest.raises(ValueError, match="mine.json"):
        poster.load_theme(str(tmp_path / "mine.json"))


def test_a_theme_saved_by_notepad_works(tmp_path):
    file = tmp_path / "Mine.JSON"
    file.write_text(json.dumps(poster.load_theme("loom")), "utf-8-sig")
    assert poster.load_theme(str(file)) == poster.load_theme("loom")


@pytest.mark.parametrize("theme", poster.theme_names())
def test_one_colour_per_list_is_enough(sounds, theme, tmp_path):
    mine = poster.load_theme(theme)
    for colours in mine["palettes"].values():
        colours.update({k: ["#123456"] for k, v in colours.items() if isinstance(v, list)})
    (tmp_path / "mine.json").write_text(json.dumps(mine), "utf-8")
    poster.make(poster.hear(sounds["techno"]), str(tmp_path / "mine.json"), tmp_path / "p.svg")


@pytest.mark.parametrize("size", ["40x40", "60x40", "100x200", "4x6", "250x300"])
def test_refused_sizes_name_the_limits(size):
    with pytest.raises(ValueError, match="5 to 200 cm.*1.2 to 1.8 times"):
        poster.paper(size)
