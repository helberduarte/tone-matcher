import time
from pathlib import Path

import pytest

from tone_matcher.models.schemas import Instrument
from tone_matcher.pipeline.stem_watcher import (
    MANUAL_STEM_FOLDERS,
    find_manual_stem,
    resolve_instrument_from_path,
    start_watching,
)


@pytest.mark.parametrize(
    ("folder_name", "expected"),
    [
        ("guitarra", Instrument.GUITAR),
        ("baixo", Instrument.BASS),
        ("teclado", Instrument.KEYBOARD),
    ],
)
def test_resolve_instrument_from_path(tmp_path, folder_name, expected):
    stem_path = tmp_path / folder_name / "faixa.wav"

    assert resolve_instrument_from_path(stem_path) == expected


def test_resolve_instrument_from_path_raises_for_unknown_folder(tmp_path):
    stem_path = tmp_path / "bateria" / "faixa.wav"

    with pytest.raises(ValueError):
        resolve_instrument_from_path(stem_path)


def test_find_manual_stem_returns_none_when_folder_empty(tmp_path):
    folder = tmp_path / MANUAL_STEM_FOLDERS[Instrument.BASS]
    folder.mkdir(parents=True)
    (folder / ".gitkeep").touch()

    assert find_manual_stem(tmp_path, Instrument.BASS) is None


def test_find_manual_stem_returns_none_when_folder_missing(tmp_path):
    assert find_manual_stem(tmp_path, Instrument.GUITAR) is None


def test_find_manual_stem_finds_the_uploaded_file(tmp_path):
    folder = tmp_path / MANUAL_STEM_FOLDERS[Instrument.KEYBOARD]
    folder.mkdir(parents=True)
    (folder / ".gitkeep").touch()
    stem_file = folder / "faixa.wav"
    stem_file.write_bytes(b"fake-audio")

    found = find_manual_stem(tmp_path, Instrument.KEYBOARD)

    assert found == stem_file


def test_start_watching_invokes_callback_on_new_file(tmp_path):
    for folder_name in MANUAL_STEM_FOLDERS.values():
        (tmp_path / folder_name).mkdir(parents=True)

    detected: list[tuple[Instrument, Path]] = []
    observer = start_watching(tmp_path, lambda instrument, path: detected.append((instrument, path)))
    try:
        stem_file = tmp_path / MANUAL_STEM_FOLDERS[Instrument.BASS] / "faixa.wav"
        stem_file.write_bytes(b"fake-audio")

        deadline = time.time() + 2.0
        while not detected and time.time() < deadline:
            time.sleep(0.05)
    finally:
        observer.stop()
        observer.join(timeout=2.0)

    assert detected == [(Instrument.BASS, stem_file)]


def test_start_watching_ignores_directories_and_hidden_files(tmp_path):
    for folder_name in MANUAL_STEM_FOLDERS.values():
        (tmp_path / folder_name).mkdir(parents=True)

    detected: list[tuple[Instrument, Path]] = []
    observer = start_watching(tmp_path, lambda instrument, path: detected.append((instrument, path)))
    try:
        (tmp_path / MANUAL_STEM_FOLDERS[Instrument.GUITAR] / "subpasta").mkdir()
        (tmp_path / MANUAL_STEM_FOLDERS[Instrument.GUITAR] / ".DS_Store").write_bytes(b"")
        stem_file = tmp_path / MANUAL_STEM_FOLDERS[Instrument.GUITAR] / "faixa.wav"
        stem_file.write_bytes(b"fake-audio")

        deadline = time.time() + 2.0
        while not detected and time.time() < deadline:
            time.sleep(0.05)
    finally:
        observer.stop()
        observer.join(timeout=2.0)

    assert detected == [(Instrument.GUITAR, stem_file)]
