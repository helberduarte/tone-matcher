import numpy as np
from typer.testing import CliRunner

import tone_matcher.cli as cli
from keyboard_engine.models.schemas import SoundfontPreset
from tone_matcher.models.schemas import AudioFeatures, Instrument, PedalBlock, PedalPatch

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


def _spoil_ir(patch):
    """Cópia do patch da Tank-B com o IR_CAB no slot 9 (inexistente: a Tank-B tem 8)."""
    return PedalPatch(
        device=patch.device,
        blocks=tuple(
            PedalBlock(block_id=b.block_id, enabled=b.enabled, params={"slot": 9})
            if b.block_id == "IR_CAB"
            else b
            for b in patch.blocks
        ),
        confidence_score=patch.confidence_score,
    )


def _prepare_match(monkeypatch, tmp_path):
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path", lambda instrument, **kw: (tmp_path / "stem.wav", None)
    )
    monkeypatch.setattr("tone_matcher.cli.extract_features", lambda path: _features())


def _prepare_package(monkeypatch, tmp_path):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    monkeypatch.setattr("tone_matcher.cli.OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(
        "tone_matcher.cli.resolve_stem_path",
        lambda instrument, **kw: (tmp_path / f"{instrument.value}.wav", None),
    )
    monkeypatch.setattr(
        "tone_matcher.cli.extract_features", lambda path: _features(crest_factor_db=7.0)
    )
    monkeypatch.setattr("tone_matcher.cli.load_mono_audio", lambda path: (np.full(1000, 0.3), 22050))
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])


def _outcomes(result):
    return {outcome.instrument: outcome for outcome in result.outcomes}


# ---------- match: sem --strict nada muda ----------


def test_match_without_strict_never_calls_the_validator(tmp_path, monkeypatch):
    _prepare_match(monkeypatch, tmp_path)

    def _boom(patch):
        raise AssertionError("não deveria validar sem --strict")

    monkeypatch.setattr("tone_matcher.cli._strict_issues", _boom)

    for instrument in ("guitar", "bass"):
        result = runner.invoke(cli.app, ["match", "--instrument", instrument])

        assert result.exit_code == 0


def test_match_without_strict_still_writes_an_invalid_patch(tmp_path, monkeypatch):
    _prepare_match(monkeypatch, tmp_path)
    spoiled = _spoil_ir(cli.run_bass_pipeline(_features()))
    monkeypatch.setattr("tone_matcher.cli.run_bass_pipeline", lambda features: spoiled)

    result = runner.invoke(cli.app, ["match", "--instrument", "bass"])

    assert result.exit_code == 0
    assert (tmp_path / "patches" / "bass.json").is_file()


# ---------- match --strict ----------


def test_match_strict_with_a_valid_guitar_patch_writes_it(tmp_path, monkeypatch):
    _prepare_match(monkeypatch, tmp_path)

    result = runner.invoke(cli.app, ["match", "--instrument", "guitar", "--strict"])

    assert result.exit_code == 0
    assert "Patch válido" in result.stdout
    assert (tmp_path / "patches" / "guitar.json").is_file()


def test_match_strict_with_an_error_aborts_before_writing_anything(tmp_path, monkeypatch):
    _prepare_match(monkeypatch, tmp_path)
    spoiled = _spoil_ir(cli.run_bass_pipeline(_features()))
    monkeypatch.setattr("tone_matcher.cli.run_bass_pipeline", lambda features: spoiled)

    result = runner.invoke(cli.app, ["match", "--instrument", "bass", "--strict"])

    assert result.exit_code == 1
    assert "[ERRO] blocks[IR_CAB].params.slot (TB-IR-01)" in result.stdout
    assert "nada foi gravado" in result.stdout
    assert not (tmp_path / "patches" / "bass.json").exists()
    assert not (tmp_path / "patches" / "bass_ficha.md").exists()


def test_match_strict_prints_warnings_but_still_writes_the_patch(tmp_path, monkeypatch):
    _prepare_match(monkeypatch, tmp_path)  # crest 6.0 -> preamp 2 com o IR fixo no slot 1

    result = runner.invoke(cli.app, ["match", "--instrument", "bass", "--strict"])

    assert result.exit_code == 0
    assert "[AVISO] blocks[IR_CAB].params.slot (TB-IR-02)" in result.stdout
    assert (tmp_path / "patches" / "bass.json").is_file()


def test_match_strict_on_keyboard_prints_a_note_and_still_writes(tmp_path, monkeypatch):
    preset = SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast")
    _prepare_match(monkeypatch, tmp_path)
    monkeypatch.setattr("tone_matcher.cli.build_index", lambda library_dir, db_path: 1)
    monkeypatch.setattr("tone_matcher.cli.query_index", lambda db_path: [preset])

    result = runner.invoke(cli.app, ["match", "--instrument", "keyboard", "--strict"])

    assert result.exit_code == 0
    assert "--strict não se aplica ao teclado" in result.stdout
    assert (tmp_path / "patches" / "keyboard" / "recommendation.json").is_file()


# ---------- package ----------


def test_package_command_forwards_the_strict_flag(monkeypatch):
    captured = {}
    fake_result = cli.PackageResult(outcomes=(), mixing_report=None)

    def _fake_run_full_package(**kw):
        captured.update(kw)
        return fake_result

    monkeypatch.setattr("tone_matcher.cli.run_full_package", _fake_run_full_package)

    runner.invoke(cli.app, ["package", "--youtube", "https://youtu.be/x", "--strict"])
    assert captured["strict"] is True

    runner.invoke(cli.app, ["package", "--youtube", "https://youtu.be/x"])
    assert captured["strict"] is False


def test_run_full_package_without_strict_keeps_an_invalid_patch(tmp_path, monkeypatch):
    _prepare_package(monkeypatch, tmp_path)
    spoiled = _spoil_ir(cli.run_bass_pipeline(_features(crest_factor_db=7.0)))
    monkeypatch.setattr("tone_matcher.cli.run_bass_pipeline", lambda features: spoiled)

    result = cli.run_full_package(youtube_url="https://youtu.be/x")

    assert _outcomes(result)[Instrument.BASS].error is None
    assert (tmp_path / "patches" / "bass.json").is_file()


def test_run_full_package_strict_turns_a_patch_error_into_an_outcome_error(tmp_path, monkeypatch):
    _prepare_package(monkeypatch, tmp_path)
    spoiled = _spoil_ir(cli.run_bass_pipeline(_features(crest_factor_db=7.0)))
    monkeypatch.setattr("tone_matcher.cli.run_bass_pipeline", lambda features: spoiled)

    result = cli.run_full_package(youtube_url="https://youtu.be/x", strict=True)

    outcomes = _outcomes(result)
    assert outcomes[Instrument.BASS].error is not None
    assert "--strict" in outcomes[Instrument.BASS].error
    assert "TB-IR-01" in outcomes[Instrument.BASS].error
    assert outcomes[Instrument.GUITAR].error is None
    assert outcomes[Instrument.KEYBOARD].error is None
    assert not (tmp_path / "patches" / "bass.json").exists()
    assert (tmp_path / "patches" / "guitar.json").is_file()
    assert result.mixing_report is not None
    assert len(result.mixing_report.channels) == 2


def test_run_full_package_strict_reports_warnings_in_the_outcomes(tmp_path, monkeypatch):
    _prepare_package(monkeypatch, tmp_path)

    result = cli.run_full_package(youtube_url="https://youtu.be/x", strict=True)

    outcomes = _outcomes(result)
    assert all(outcome.error is None for outcome in result.outcomes)
    assert outcomes[Instrument.GUITAR].warning is None
    assert "TB-IR-02" in outcomes[Instrument.BASS].warning
    assert "--strict não se aplica ao teclado" in outcomes[Instrument.KEYBOARD].warning
