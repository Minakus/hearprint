# Author: Minakus
"""Command line: python -m hearprint song.mp3 --theme groove -o poster.png"""
import argparse
import sys
from pathlib import Path

from . import poster
from .audio import AudioError
from .lettering import missing


def _arguments(argv):
    parser = argparse.ArgumentParser(prog="hearprint", description="Turn any audio file into a print-ready poster.")
    parser.add_argument("audio", nargs="?", help="any file ffmpeg can read: mp3, wav, flac, m4a, a video...")
    parser.add_argument("-t", "--theme", default="groove", help="theme name, or the path of a theme .json file")
    parser.add_argument("-o", "--output", help="poster.png, poster.svg or poster.pdf (default: <audio>-<theme>.png)")
    parser.add_argument("-s", "--size", default="A3", help=f"A2, A3, A4 or {poster.LIMITS} (default: A3)")
    parser.add_argument("--dpi", type=int, default=300, help="PNG resolution (default: 300)")
    parser.add_argument("--title", help='default: the title stored in the file, else its name. "" for none')
    parser.add_argument("--subtitle", help='default: the artist stored in the file. "" for none')
    parser.add_argument("--mood", choices=poster.MOODS, help="use another of the theme's colourings")
    parser.add_argument("--all", action="store_true", help="draw every theme on one contact sheet (PNG)")
    parser.add_argument("--list", action="store_true", help="show the themes and exit")
    args = parser.parse_args(argv)
    if not args.list and not args.audio:
        parser.error("give me an audio file, or --list to see the themes")
    return args


def main(argv=None):
    args = _arguments(argv)
    try:
        if args.list:
            for name in poster.theme_names():
                print(f"{name:10} {poster.load_theme(name).get('about', '')}")
            return 0
        song = poster.hear(args.audio, args.title, args.subtitle)
        if song["silent"]:
            print("This file is almost entirely silent, so the poster will be nearly empty.", file=sys.stderr)
        if song["damaged"]:
            print("Parts of this file are damaged and could not be read, so the poster may lack some of its sound.",
                  file=sys.stderr)
        if absent := missing(song["title"] + song["subtitle"]):
            print(f"No font on this computer has these characters, so they are not drawn properly: {absent}",
                  file=sys.stderr)
        name = "all" if args.all else Path(args.theme).stem
        output = Path(args.output or f"{Path(args.audio).stem}-{name}.png")
        if args.all:
            poster.sheet(song, output, args.size, args.mood)
        else:
            poster.make(song, args.theme, output, args.size, args.dpi, args.mood)
    except (AudioError, ValueError, OSError) as problem:
        print(f"hearprint: {problem}", file=sys.stderr)
        return 1
    print(output)
    return 0
