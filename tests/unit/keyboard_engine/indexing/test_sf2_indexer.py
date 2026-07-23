import sys
import types

import pytest

from keyboard_engine.indexing.sf2_indexer import build_index, index_soundfont_file, query_index


class _FakePreset:
    def __init__(self, name, bank, program):
        self.name = name
        self.bank = bank
        self.preset = program


def _install_fake_sf2utils(monkeypatch, presets_by_path):
    class FakeSf2File:
        def __init__(self, fileobj):
            path = fileobj.name
            self.presets = presets_by_path.get(path, [])

    fake_sf2parse = types.SimpleNamespace(Sf2File=FakeSf2File)
    fake_sf2utils = types.SimpleNamespace(sf2parse=fake_sf2parse)
    monkeypatch.setitem(sys.modules, "sf2utils", fake_sf2utils)
    monkeypatch.setitem(sys.modules, "sf2utils.sf2parse", fake_sf2parse)


def test_index_soundfont_file_skips_eop_sentinel(tmp_path, monkeypatch):
    sf2_path = tmp_path / "epiano.sf2"
    sf2_path.write_bytes(b"fake-sf2-bytes")
    _install_fake_sf2utils(
        monkeypatch,
        {
            str(sf2_path): [
                _FakePreset("Bright EPiano", 0, 4),
                _FakePreset("Warm Pad", 0, 89),
                _FakePreset("EOP", 0, 0),
            ]
        },
    )

    presets = index_soundfont_file(sf2_path)

    names = [p.preset_name for p in presets]
    assert names == ["Bright EPiano", "Warm Pad"]
    assert all(p.sf2_path == str(sf2_path) for p in presets)


def test_index_soundfont_file_raises_when_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        index_soundfont_file(tmp_path / "missing.sf2")


def test_build_index_writes_presets_to_sqlite(tmp_path, monkeypatch):
    sf2_path = tmp_path / "lib" / "epiano.sf2"
    sf2_path.parent.mkdir(parents=True)
    sf2_path.write_bytes(b"fake-sf2-bytes")
    db_path = tmp_path / "index.sqlite3"
    _install_fake_sf2utils(monkeypatch, {str(sf2_path): [_FakePreset("Bright EPiano", 0, 4)]})

    count = build_index(sf2_path.parent, db_path)

    assert count == 1
    presets = query_index(db_path)
    assert len(presets) == 1
    assert presets[0].preset_name == "Bright EPiano"


def test_build_index_is_incremental_and_skips_unchanged_files(tmp_path, monkeypatch):
    sf2_path = tmp_path / "lib" / "epiano.sf2"
    sf2_path.parent.mkdir(parents=True)
    sf2_path.write_bytes(b"fake-sf2-bytes")
    db_path = tmp_path / "index.sqlite3"
    _install_fake_sf2utils(monkeypatch, {str(sf2_path): [_FakePreset("Bright EPiano", 0, 4)]})

    first_count = build_index(sf2_path.parent, db_path)
    second_count = build_index(sf2_path.parent, db_path)

    assert first_count == 1
    assert second_count == 0
    assert len(query_index(db_path)) == 1


def test_build_index_raises_when_library_dir_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_index(tmp_path / "does-not-exist", tmp_path / "index.sqlite3")
