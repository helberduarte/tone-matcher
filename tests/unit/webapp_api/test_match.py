from keyboard_engine.models.schemas import SoundfontPreset
from tone_matcher.models.schemas import AudioFeatures


def _features(**overrides):
    defaults = dict(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1500.0,
        crest_factor_db=6.0,
        band_energy_ratio={"bass": 0.2, "mid": 0.45, "presence": 0.25, "brilliance": 0.10},
        attack_ms=5.0,
        sustain_decay_s=0.3,
        reverb_tail_s=0.3,
    )
    defaults.update(overrides)
    return AudioFeatures(**defaults)


def test_match_guitar_writes_patch_and_returns_result(client, outputs_dir, base_dir, monkeypatch):
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (base_dir / "stem.wav", None),
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())

    response = client.post(
        "/match", json={"instrument": "guitar", "youtube_url": "https://youtu.be/x"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["result"]["device"] == "NUX MG-30"
    assert body["warning"] is None
    assert (outputs_dir / "patches" / "guitar.json").is_file()


def test_match_bass_propagates_warning_from_pipeline(client, outputs_dir, base_dir, monkeypatch):
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (base_dir / "stem.wav", "aviso de teste"),
    )
    monkeypatch.setattr(
        "tone_matcher.cli.extract_features", lambda path: _features(crest_factor_db=7.0)
    )

    response = client.post(
        "/match", json={"instrument": "bass", "input_path": str(base_dir / "song.wav")}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["result"]["device"] == "M-VAVE Tank-B"
    assert body["warning"] == "aviso de teste"
    assert (outputs_dir / "patches" / "bass.json").is_file()


def test_match_keyboard_returns_match_and_effects_guide(client, outputs_dir, base_dir, monkeypatch):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (base_dir / "stem.wav", None),
    )
    monkeypatch.setattr(
        "tone_matcher.cli.extract_features",
        lambda path: _features(spectral_centroid_hz=4000.0, attack_ms=5.0),
    )
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])

    response = client.post(
        "/match", json={"instrument": "keyboard", "youtube_url": "https://youtu.be/x"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["result"]["match"]["preset_name"] == "Bright EPiano Fast"
    assert "effects_guide" in body["result"]
    assert (outputs_dir / "patches" / "keyboard" / "recommendation.json").is_file()


def test_match_keyboard_empty_library_returns_400(client, base_dir, monkeypatch):
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (base_dir / "stem.wav", None),
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 0)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [])

    response = client.post(
        "/match", json={"instrument": "keyboard", "youtube_url": "https://youtu.be/x"}
    )

    assert response.status_code == 400


def test_match_invalid_instrument_returns_422(client):
    response = client.post("/match", json={"instrument": "drums"})

    assert response.status_code == 422
