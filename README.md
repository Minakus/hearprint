# hearprint

Turn any audio file into a print-ready poster, drawn from the sound itself.

![A 26 second tour: four sound files that look the same on disk, one of them drawn as a spiral poster, then in several themes](docs/images/tour.gif)

![One song drawn in six themes: mountain ranges, a woven rug, wild flowers, a spiral groove, a night sky and cut paper](docs/images/one-song.png)

```
python -m hearprint song.mp3 --theme ranges -o poster.png
```

One song, six themes. Nothing is looked up online: no cover art, no lyrics, no account. The shapes come from loudness, notes, beat and sections, so the same file always gives the same poster and another song gives another one.

## Install

You need Python 3.10 or newer and [ffmpeg](https://ffmpeg.org/download.html) on your PATH.

```
git clone https://github.com/Minakus/hearprint
cd hearprint
pip install -e .
```

No song at hand? Make the demo sounds, then draw one:

```
python examples/make_sounds.py sounds
python -m hearprint sounds/piano.wav --theme loom --title "Slow Water" -o poster.png
```

## Three sounds you can tell apart

A slow piano, a techno track and somebody talking, in three themes:

![A piano piece, a techno track and speech, each drawn as a groove, as pots on shelves and as mountain ranges](docs/images/three-sounds.png)

- **Piano:** each note is struck and fades, so ridges rise steeply and slope away, and pots swell and narrow.
- **Techno:** the kick lines up into spokes and even teeth. The breakdown is the smooth blue band, and the yellow pots.
- **Speech:** pauses cut everything into islands, thin necks and gaps.

A test keeps this true. It draws the three sounds in the same colours and fails if any two posters look alike. Another test checks that a quieter copy of a file gives the same poster.

## Themes

Every theme draws in its own way, and each has three colourings: *calm*, *restless* and *driven*. The sound picks one, or you can with `--mood`. Each row below is a pop song, the piano, the techno track and the speech.

**ranges**: one ridge for each stretch of the song, from the horizon towards you. Silence is a plain. The sun stands where the song is loudest.
![ranges](docs/images/theme-ranges.png)

**loom**: a woven rug, read from the bottom up. Each note ties a diamond, mirrored. Background bands are sections.
![loom](docs/images/theme-loom.png)

**meadow**: one flower for each section. Leaves are notes, high ones to the right. The twelve petals show how much each of the twelve pitches is used.
![meadow](docs/images/theme-meadow.png)

**groove**: one spiral line from the centre outwards. A turn is a whole number of bars, so a steady beat becomes spokes.
![groove](docs/images/theme-groove.png)

**stars**: the song is the milky way, as wide as it is loud. The strongest notes of each section form a constellation.
![stars](docs/images/theme-stars.png)

**blocks**: cut paper, read like a page. Bass is a quarter disc, treble is bars, melody is discs at the height of the pitch.
![blocks](docs/images/theme-blocks.png)

**city**: each tower is a moment, as tall as it is loud. Lit windows are notes, low ones near the street.
![city](docs/images/theme-city.png)

**kiln**: sixteen pots, each thrown to the loudness of one passage. Glaze bands are notes.
![kiln](docs/images/theme-kiln.png)

## Options

| Option | What it does |
| --- | --- |
| `-t`, `--theme` | A theme name, or the path of your own `.json` file. Default: `groove` |
| `-o`, `--output` | `.png`, `.svg` or `.pdf` |
| `-s`, `--size` | `A2`, `A3`, `A4`, or an upright width x height in cm such as `50x70`: each side 5 to 200 cm, 1.2 to 1.8 times as tall as wide. Default: `A3` |
| `--dpi` | PNG resolution: 20 or more, up to 20,000 pixels on the long side. Default: 300 |
| `--title`, `--subtitle` | Default: the title and artist stored in the file. Without a stored title, the file name. Chapter names and the labels of a video's audio tracks do not count. `""` leaves it out |
| `--mood` | `calm`, `restless` or `driven` |
| `--all` | Every theme on one contact sheet, handy for choosing |
| `--list` | Show the themes |

Long titles wrap onto two lines and then shrink. Text is saved as outlines, so a print shop does not need the fonts.

An A3 PNG of a two-minute song takes about 2 seconds on a desktop PC, and an hour-long file about 8.

## Your own theme

A new look is one JSON file. Copy one from [`hearprint/themes`](hearprint/themes), change the colours, font or title size, and pass its path:

```
python -m hearprint song.mp3 --theme my-theme.json -o poster.png
```

`font` and `small_font` can be `serif`, `sans`, `heavy` or `geometric`. `title_size` goes from 1 to 20 and `margin` from 0 to 20, on a page 100 units wide. A mistake in the file gets a one-line explanation.

A new way of drawing is one short Python function next to it. [CONTRIBUTING.md](CONTRIBUTING.md) shows a complete one.

## How it works

1. ffmpeg decodes the file to mono.
2. NumPy and SciPy measure loudness, bass, middle, treble and 60 semitones, 43 times a second.
3. From those come the beat (a dynamic-programming tracker, after Ellis 2007), the sections (where the sound changes character) and a list of single notes.
4. A theme turns these numbers into shapes. Matplotlib only writes them to PNG, SVG or PDF.

## Limits

- Notes are estimated from the mix. A solo instrument comes out close; in a dense mix you get the prominent pitches, not a transcription.
- Beat tracking expects a fairly steady tempo. Without one, themes fall back to equal slices of time.
- A page holds only so much. `kiln`, `loom`, `meadow` and `stars` draw the strongest notes of every half minute, not all of them. In an hour-long file one turn of `groove` lasts over two minutes, so a steady beat gives a fine texture instead of spokes.
- A long recording that stays much the same throughout counts as one section: a single flower in `meadow`, and one colour in most themes.
- Two songs with the same structure and similar loudness will look related, most of all in `ranges`. `loom`, `meadow` and `blocks` depend more on the notes.
- You get a warning when ffmpeg has to skip damaged parts of a file. A damaged WAV, or a file that was cut short, often gives no sign: check the length printed on the poster.
- Colours are RGB. A print shop may shift the brightest ones when it converts to CMYK. There is no bleed margin yet.
- The bundled fonts cover Latin, Greek and Cyrillic between them. Other scripts use a font from your system, so those titles can differ between computers, and you get a warning when no font has a character. Arabic and Indic scripts need Matplotlib 3.11 or newer, which needs Python 3.11.

## Similar projects

- [BeatPrints](https://github.com/TrueMyst/BeatPrints) makes music posters from cover art, track details and lyrics. Choose it if you want the album on your wall; hearprint draws the audio and knows nothing about the album.
- [songprint](https://github.com/dlrztrk00/songprint) also draws a poster from notes and loudness, in the browser with nothing to install. hearprint is a command line tool with several themes, vector output and paper sizes.
- [chromatune](https://github.com/vilaskr/chromatune) turns songs into palettes, gradients and wallpapers, also in the browser.
- [maptoposter](https://github.com/originalankur/maptoposter) does this for city maps. Its idea of one command and many small theme files inspired this project; no code is shared.

## Licence

MIT, by Minakus. The bundled fonts are under the SIL Open Font License, see [`hearprint/fonts`](hearprint/fonts/README.md).
