# Changelog

## 0.1.0 (unreleased)

First version.

- Reads any file ffmpeg can decode and measures loudness, bass/mid/treble, notes, beat and sections.
- Eight themes: blocks, city, groove, kiln, loom, meadow, ranges, stars. Each has three colourings, chosen by the sound.
- PNG at any resolution, SVG and PDF. A2, A3, A4, 50x70 cm and custom sizes.
- Titles and artists are read from Ogg and Opus files too, and chapter names are never taken for the title.
- Mistakes in a theme file, unusable sizes and files without sound each get a one-line explanation.
- A title in a script no installed font covers gives a warning instead of a crash on Python 3.10.
- PNG files have the exact pixel size with older Matplotlib too.
- `--all` draws every theme on one contact sheet.
- Long files keep their detail: `kiln`, `loom`, `meadow` and `stars` pick notes from every half minute instead of the loudest passage, and the glaze bands of `kiln` no longer shrink to hairlines.
- A file with damaged parts gives a warning.
- Very quiet recordings, as long as their loudest parts are above -85 dBFS, give the same poster as louder ones. The warning about a silent file now appears only when the poster really is nearly empty.
- A `--dpi` that is too low or too high is answered with the range that works. A missing output folder, a write-protected file and a folder given as input get a plain sentence.
- On Windows, a file name with characters outside the code page no longer ends in an error when the output goes to a pipe. Those characters are printed as escapes.
- Titles that need a font without a bold weight no longer print Matplotlib messages.
