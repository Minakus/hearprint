# Good first issues

Each should take about an hour.

1. **Add a colouring.** One JSON file using an existing drawing, such as a black and white `ranges`. See CONTRIBUTING.md.
2. **More paper sizes.** Add 18x24 in and 24x36 in to `SIZES` in `poster.py`, with a line in the README and a case in `test_print_sizes_at_300_dpi`.
3. **`--bleed 3`.** Add a margin in millimetres around the page for print shops. Start in `canvas.new_page`.
4. **Trim silence.** Many files end with seconds of silence, which leaves empty rows in `kiln` and `blocks`. Add `--trim` and cut the ends in `features.measure`.
5. **`--start` and `--end`.** Draw only part of a file. ffmpeg's `-ss` and `-to` in `audio.py` do the work.
6. **A folder at once.** Accept several audio files and write one poster for each.
7. **Hide the duration.** Add `--no-duration`. See `lettering.caption`.
8. **A theme preview page.** A script that writes one HTML page showing all themes in all three moods.
