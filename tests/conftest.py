# Author: Minakus
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "examples"))
import make_sounds  # noqa: E402


@pytest.fixture(scope="session")
def sounds(tmp_path_factory):
    """The demo sounds as files: {'piano': path, 'techno': path, 'voice': path}."""
    folder = tmp_path_factory.mktemp("my sounds")
    paths = {}
    for make in (make_sounds.piano, make_sounds.techno, make_sounds.voice):
        paths[make.__name__] = folder / f"{make.__name__}.wav"
        make_sounds.write(paths[make.__name__], make())
    return paths


@pytest.fixture
def wav(tmp_path):
    """Write samples in -1..1 to a WAV file. Two-dimensional input becomes stereo."""
    def write(name, samples, rate=22050):
        samples = np.asarray(samples)
        path = tmp_path / name
        with wave.open(str(path), "wb") as f:
            f.setnchannels(1 if samples.ndim == 1 else samples.shape[1])
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes((samples * 32767).astype("<i2").tobytes())
        return path
    return write
