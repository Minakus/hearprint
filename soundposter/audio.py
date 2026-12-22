# Author: Minakus
"""Decode any audio file to mono float samples through ffmpeg."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR = 22050
BLOCK = SR * 20


class AudioError(Exception):
    """The file cannot be turned into a poster; the message says why."""


def _ffmpeg(path, *args):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise AudioError("ffmpeg was not found. Install it and make sure it is on your PATH.")
    source = Path(path).resolve()
    if not source.is_file():
        raise AudioError(f"No such file: {path}")
    return [exe, "-v", "error", "-nostdin", "-i", str(source), *args]


def blocks(path):
    """Yield float32 blocks of mono audio, so an hour of sound never sits in memory."""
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
        reason = message.splitlines()[-1] if message else "it has no audio in it"
        raise AudioError(f"Could not read any sound from {path}: {reason}")


def tags(path):
    """Return the title and artist stored in the file, if any."""
    out = subprocess.run(_ffmpeg(path, "-f", "ffmetadata", "-"), capture_output=True).stdout
    found = {}
    for line in out.decode("utf-8", "replace").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.lower() in ("title", "artist"):
            found.setdefault(key.lower(), value.replace("\\", "").strip())
    return found
