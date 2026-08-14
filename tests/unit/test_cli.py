import numpy as np
import pytest
from typer.testing import CliRunner

import tone_matcher.cli as cli
from keyboard_engine.models.schemas import SoundfontPreset
from mixing_engine.models import MixingReport
from tone_matcher.models.schemas import (
    AudioFeatures,
    HardwareStatus,
    InputRoute,
    Instrument,
    RouteDecision,
)

runner = CliRunner()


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


# ---------- resolve_stem_path ----------


def test_resolve_stem_path_manual_route_never_touches_demucs(tmp_path, monkeypatch):
    def _boom(*args, **kwargs):
        raise AssertionError("não deveria chamar separate_stems na via MANUAL")

    monkeypatch.setattr(
        "tone_matcher.pipeline.input_router.find_manual_stem",
        lambda base_dir, instrument: tmp_path / "faixa.wav",
    )
    monkeypatch.setattr("tone_matcher.cli.separate_stems", _boom)

    stem_path, warning = cli.resolve_stem_path(Instrument.BASS, base_dir=tmp_path)

    assert stem_path == tmp_path / "faixa.wav"
    assert warning is None


def test_resolve_stem_path_local_route_warns_for_guitar_and_keyboard(tmp_path, monkeypatch):
    from tone_matcher.models.schemas import SeparationMode, StemSeparationResult

    monkeypatch.setattr(
        "tone_matcher.cli.route_input",
        lambda instrument, base_dir, **kw: RouteDecision(
            instrument=instrument, route=InputRoute.LOCAL, source="https://youtu.be/x"
        ),
    )
    stems = {
        "vocals": tmp_path / "v.wav",
        "drums": tmp_path / "d.wav",
        "bass": tmp_path / "b.wav",
        "other": tmp_path / "o.wav",
    }
    monkeypatch.setattr(
        "tone_matcher.cli.download_audio", lambda url, dest_dir, **kw: tmp_path / "song.wav"
    )
    monkeypatch.setattr(
        "tone_matcher.cli.separate_stems",
        lambda audio_path, dest_dir: StemSeparationResult(
            stems=stems,
            mode=SeparationMode.STANDARD,
            hardware_status=HardwareStatus(cuda_available=True, message="ok"),
        ),
    )

    stem_path, warning = cli.resolve_stem_path(Instrument.GUITAR, youtube_url="https://youtu.be/x")

    assert stem_path == stems["other"]
    assert warning is not None
    assert "other" in warning


def test_resolve_stem_path_passes_start_end_to_download_audio(tmp_path, monkeypatch):
    from tone_matcher.models.schemas import SeparationMode, StemSeparationResult

    monkeypatch.setattr(
        "tone_matcher.cli.route_input",
        lambda instrument, base_dir, **kw: RouteDecision(
            instrument=instrument, route=InputRoute.LOCAL, source="https://youtu.be/x"
        ),
    )
    captured = {}

    def fake_download_audio(url, dest_dir, *, start=None, end=None):
        captured["start"] = start
        captured["end"] = end
        return tmp_path / "song.wav"

    stems = {
        "vocals": tmp_path / "v.wav",
        "drums": tmp_path / "d.wav",
        "bass": tmp_path / "b.wav",
        "other": tmp_path / "o.wav",
    }
    monkeypatch.setattr("tone_matcher.cli.download_audio", fake_download_audio)
    monkeypatch.setattr(
        "tone_matcher.cli.separate_stems",
        lambda audio_path, dest_dir: StemSeparationResult(
            stems=stems,
            mode=SeparationMode.STANDARD,
            hardware_status=HardwareStatus(cuda_available=True, message="ok"),
        ),
    )

    cli.resolve_stem_path(Instrument.BASS, youtube_url="https://youtu.be/x", start="01:15", end="02:33")

    assert captured == {"start": "01:15", "end": "02:33"}


def test_resolve_stem_path_local_route_bass_uses_bass_stem_no_warning(tmp_path, monkeypatch):
    from tone_matcher.models.schemas import SeparationMode, StemSeparationResult

    monkeypatch.setattr(
        "tone_matcher.cli.route_input",
        lambda instrument, base_dir, **kw: RouteDecision(
            instrument=instrument, route=InputRoute.LOCAL, source="https://youtu.be/x"
        ),
    )
    stems = {
        "vocals": tmp_path / "v.wav",
        "drums": tmp_path / "d.wav",
        "bass": tmp_path / "b.wav",
        "other": tmp_path / "o.wav",
    }
    monkeypatch.setattr(
        "tone_matcher.cli.download_audio", lambda url, dest_dir, **kw: tmp_path / "song.wav"
    )
    monkeypatch.setattr(
        "tone_matcher.cli.separate_stems",
        lambda audio_path, dest_dir: StemSeparationResult(
            stems=stems,
            mode=SeparationMode.STANDARD,
            hardware_status=HardwareStatus(cuda_available=True, message="ok"),
        ),
    )

    stem_path, warning = cli.resolve_stem_path(Instrument.BASS, youtube_url="https://youtu.be/x")

    assert stem_path == stems["bass"]
    assert warning is None


# ---------- run_*_pipeline (integração real com os YAMLs do repo) ----------


def test_run_guitar_pipeline_returns_patch_for_mg30():
    patch = cli.run_guitar_pipeline(_features())

    assert patch.device == "NUX MG-30"


def test_run_bass_pipeline_returns_patch_for_tankb():
    patch = cli.run_bass_pipeline(_features(crest_factor_db=7.0))

    assert patch.device == "M-VAVE Tank-B"


def test_run_keyboard_pipeline_raises_when_library_empty(tmp_path):
    with pytest.raises(ValueError):
        cli.run_keyboard_pipeline(
            _features(), library_dir=tmp_path, db_path=tmp_path / "index.sqlite3"
        )


def test_run_keyboard_pipeline_returns_best_match_and_guide(tmp_path, monkeypatch):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])

    best_match, guide = cli.run_keyboard_pipeline(
        _features(spectral_centroid_hz=4000.0, attack_ms=5.0),
        library_dir=tmp_path,
        db_path=tmp_path / "index.sqlite3",
    )

    assert best_match.preset_name == "Bright EPiano Fast"
    assert guide.reverb_decay_s >= 0


# ---------- CLI smoke test ----------


def test_cli_match_command_writes_guitar_patch(tmp_path, monkeypatch):
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path", lambda instrument, **kw: (tmp_path / "stem.wav", None)
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())

    result = runner.invoke(cli.app, ["match", "--instrument", "guitar"])

    assert result.exit_code == 0
    out_path = tmp_path / "patches" / "guitar.json"
    assert out_path.is_file()
    assert "Patch salvo" in result.stdout

    ficha_path = tmp_path / "patches" / "guitar_ficha.md"
    assert ficha_path.is_file()
    assert "NUX MG-30" in ficha_path.read_text(encoding="utf-8")
    assert "Ficha visual salva" in result.stdout


def test_cli_match_command_writes_bass_patch_and_prints_warning(tmp_path, monkeypatch):
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (tmp_path / "stem.wav", "aviso de teste"),
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())

    result = runner.invoke(cli.app, ["match", "--instrument", "bass"])

    assert result.exit_code == 0
    assert "[aviso] aviso de teste" in result.stdout
    assert (tmp_path / "patches" / "bass.json").is_file()
    ficha_path = tmp_path / "patches" / "bass_ficha.md"
    assert ficha_path.is_file()
    assert "M-VAVE Tank-B" in ficha_path.read_text(encoding="utf-8")


def test_cli_match_command_writes_keyboard_recommendation(tmp_path, monkeypatch):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path", lambda instrument, **kw: (tmp_path / "stem.wav", None)
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])

    result = runner.invoke(cli.app, ["match", "--instrument", "keyboard"])

    assert result.exit_code == 0
    out_path = tmp_path / "patches" / "keyboard" / "recommendation.json"
    assert out_path.is_file()
    assert "Recomendação salva" in result.stdout
    ficha_path = tmp_path / "patches" / "keyboard" / "recommendation_ficha.md"
    assert ficha_path.is_file()
    assert "Roland XPS-10" in ficha_path.read_text(encoding="utf-8")


# ---------- run_full_package (pacote completo) ----------


def test_run_full_package_all_succeed_generates_three_patches_and_mixing_report(tmp_path, monkeypatch):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)

    stem_paths = {
        Instrument.GUITAR: tmp_path / "guitar_stem.wav",
        Instrument.BASS: tmp_path / "bass_stem.wav",
        Instrument.KEYBOARD: tmp_path / "keyboard_stem.wav",
    }
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (stem_paths[instrument], None),
    )

    features_by_path = {
        stem_paths[Instrument.GUITAR]: _features(crest_factor_db=6.0),
        stem_paths[Instrument.BASS]: _features(crest_factor_db=7.0),
        stem_paths[Instrument.KEYBOARD]: _features(spectral_centroid_hz=4000.0, attack_ms=5.0),
    }
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: features_by_path[path])

    audio_by_path = {
        stem_paths[Instrument.GUITAR]: (np.full(1000, 0.5), 22050),
        stem_paths[Instrument.BASS]: (np.full(1000, 0.2), 22050),
        stem_paths[Instrument.KEYBOARD]: (np.full(1000, 0.1), 22050),
    }
    monkeypatch.setattr("tone_matcher.cli.load_mono_audio", lambda path: audio_by_path[path])
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])

    result = cli.run_full_package(youtube_url="https://youtu.be/x")

    assert len(result.outcomes) == 3
    assert all(outcome.error is None for outcome in result.outcomes)
    assert (tmp_path / "patches" / "guitar.json").is_file()
    assert (tmp_path / "patches" / "bass.json").is_file()
    assert (tmp_path / "patches" / "keyboard" / "recommendation.json").is_file()
    assert (tmp_path / "patches" / "guitar_ficha.md").is_file()
    assert (tmp_path / "patches" / "bass_ficha.md").is_file()
    assert (tmp_path / "patches" / "keyboard" / "recommendation_ficha.md").is_file()

    assert result.mixing_report is not None
    assert len(result.mixing_report.channels) == 3
    channels_by_instrument = {
        channel.instrument.split(" ", 1)[0]: channel for channel in result.mixing_report.channels
    }
    assert channels_by_instrument["Guitarra"].fader_db == 0.0
    assert channels_by_instrument["Baixo"].fader_db < 0.0
    assert channels_by_instrument["Teclado"].fader_db < channels_by_instrument["Baixo"].fader_db
    assert (tmp_path / "mixing_reports" / f"{result.mixing_report.session_id}.md").is_file()


def test_run_full_package_continues_when_one_instrument_fails(tmp_path, monkeypatch):
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)

    def fake_resolve(instrument, **kw):
        if instrument == Instrument.KEYBOARD:
            raise ValueError("via MANUAL/LOCAL indisponível para teclado neste teste")
        return tmp_path / f"{instrument.value}_stem.wav", None

    monkeypatch.setattr("tone_matcher.cli.resolve_stem_path", fake_resolve)
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())
    monkeypatch.setattr("tone_matcher.cli.load_mono_audio", lambda path: (np.full(1000, 0.3), 22050))

    result = cli.run_full_package(youtube_url="https://youtu.be/x")

    outcomes_by_instrument = {outcome.instrument: outcome for outcome in result.outcomes}
    assert outcomes_by_instrument[Instrument.KEYBOARD].error is not None
    assert outcomes_by_instrument[Instrument.GUITAR].error is None
    assert outcomes_by_instrument[Instrument.BASS].error is None

    assert (tmp_path / "patches" / "guitar.json").is_file()
    assert (tmp_path / "patches" / "bass.json").is_file()
    assert not (tmp_path / "patches" / "keyboard" / "recommendation.json").exists()

    assert result.mixing_report is not None
    assert len(result.mixing_report.channels) == 2


def test_run_full_package_returns_none_mixing_report_when_all_fail(tmp_path, monkeypatch):
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)

    def _boom(instrument, **kw):
        raise ValueError("sem stem disponível")

    monkeypatch.setattr("tone_matcher.cli.resolve_stem_path", _boom)

    result = cli.run_full_package(youtube_url="https://youtu.be/x")

    assert all(outcome.error is not None for outcome in result.outcomes)
    assert result.mixing_report is None


def test_cli_package_command_reports_outcomes_and_report_path(monkeypatch):
    fake_result = cli.PackageResult(
        outcomes=(
            cli.InstrumentOutcome(instrument=Instrument.GUITAR, warning=None, error=None),
            cli.InstrumentOutcome(instrument=Instrument.BASS, warning="aviso de teste", error=None),
            cli.InstrumentOutcome(instrument=Instrument.KEYBOARD, warning=None, error="biblioteca vazia"),
        ),
        mixing_report=MixingReport(session_id="sessao_teste", channels=()),
    )
    monkeypatch.setattr("tone_matcher.cli.run_full_package", lambda **kw: fake_result)

    result = runner.invoke(cli.app, ["package", "--youtube", "https://youtu.be/x"])

    assert result.exit_code == 0
    assert "[erro] keyboard: biblioteca vazia" in result.stdout
    assert "[aviso] aviso de teste" in result.stdout
    assert "sessao_teste.md" in result.stdout
