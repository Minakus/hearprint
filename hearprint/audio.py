# Author: Minakus
"""Decode any audio file to mono float samples through ffmpeg."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR = 22050
BLOCK = SR * 20
# How ffmpeg, new or old, reports sound it had to skip. A broken cover picture has other lines.
SKIPPED = re.compile(r"^\[(aist|in)#|Error while decoding stream|CRC mismatch", re.MULTILINE)


class AudioError(Exception):
    """The file cannot be turned into a poster; the message says why."""


def _ffmpeg(path, *args):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise AudioError("ffmpeg was not found. Install it and make sure it is on your PATH.")
    source = Path(path).resolve()
    if not source.is_file():
        raise AudioError(f"{path} is not a file" if source.exists() else f"No such file: {path}")
    return [exe, "-v", "error", "-nostdin", "-i", str(source), *args]


def blocks(path, report=None):
    """Yield float32 blocks of mono audio, so an hour of sound never sits in memory.

    A dict given as `report` gets "damaged": whether parts of the file could not be read.
    """
    cmd = _ffmpeg(path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-")
    # A damaged file can print more errors than a pipe holds, which would block ffmpeg.
    errors = tempfile.TemporaryFile()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors)
    total = 0
    try:
        while raw := proc.stdout.read(BLOCK * 4):
            total += len(raw)
            samples = np.frombuffer(raw[: len(raw) // 4 * 4], dtype="<f4")
            yield np.nan_to_num(samples, posinf=0.0, neginf=0.0)
        proc.wait()
        errors.seek(0)
        message = errors.read().decode("utf-8", "replace").strip()
    finally:
        proc.stdout.close()
        proc.wait()
        errors.close()
    if total == 0:
        silent = not message or "matches no streams" in message
        reason = "it has no audio in it" if silent else message.splitlines()[-1]
        raise AudioError(f"Could not read any sound from {path}: {reason}")
    if report is not None:
        report["damaged"] = proc.returncode != 0 or bool(SKIPPED.search(message))


def _stored(text):
    """Read title and artist from ffmpeg's metadata format, stopping before chapters."""
    found = {}
    # A value may run over several lines; a backslash guards its line ends and special characters.
    for line in re.findall(r"(?:\\.|[^\\\n])+", text, re.DOTALL):
        if line.startswith("["):
            break
        key, _, value = line.partition("=")
        value = " ".join(re.sub(r"\\(.)", r"\1", value, flags=re.DOTALL).split("\n")).strip()
        if key.lower() in ("title", "artist") and value:
            found.setdefault(key.lower(), value)
    return found


def tags(path):
    """Return the title and artist stored in the file, if any."""
    def read(*options):
        command = _ffmpeg(path, *options, "-f", "ffmetadata", "-")
        command[command.index("error")] = "info"
        done = subprocess.run(command, capture_output=True)
        return _stored(done.stdout.decode("utf-8", "replace")), done.stderr

    found, log = read()
    # Ogg keeps its tags on the streams. Elsewhere, and on the sound of an Ogg video, a stream
    # title is a label like "English 5.1".
    if b"Input #0, ogg" in log:
        moving = [s for s in re.findall(rb"^ *Stream #0:.*: Video: .*", log, re.MULTILINE) if b"attached pic" not in s]
        found = {**read("-map_metadata", "0:s:v:0" if moving else "0:s:a:0")[0], **found}
    return found
