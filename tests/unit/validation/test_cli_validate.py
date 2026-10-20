import json

from typer.testing import CliRunner

import tone_matcher.cli as cli
from tone_matcher.models.schemas import AudioFeatures, PedalBlock, PedalPatch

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


def _write(tmp_path, patch):
    path = tmp_path / "patch.json"
    path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
    return path


def _invoke(path):
    return runner.invoke(cli.app, ["validate", str(path)])


def test_validate_accepts_a_patch_generated_by_the_guitar_pipeline(tmp_path):
    path = _write(tmp_path, cli.run_guitar_pipeline(_features()))

    result = _invoke(path)

    assert result.exit_code == 0
    assert "Patch válido" in result.stdout


def test_validate_reports_errors_with_path_and_rule_and_exits_with_one(tmp_path):
    patch = cli.run_bass_pipeline(_features(crest_factor_db=7.0))
    spoiled = PedalPatch(
        device=patch.device,
        blocks=tuple(
            PedalBlock(block_id=b.block_id, enabled=b.enabled, params={"slot": 9})
            if b.block_id == "IR_CAB"
            else b
            for b in patch.blocks
        ),
        confidence_score=patch.confidence_score,
    )

    result = _invoke(_write(tmp_path, spoiled))

    assert result.exit_code == 1
    assert "[ERRO] blocks[IR_CAB].params.slot (TB-IR-01)" in result.stdout
    assert "erro(s)" in result.stdout


def test_validate_prints_warnings_but_does_not_fail_on_them(tmp_path):
    patch = cli.run_bass_pipeline(_features(crest_factor_db=7.0))  # preamp != 1 e IR fixo em 1

    result = _invoke(_write(tmp_path, patch))

    assert result.exit_code == 0
    assert "[AVISO] blocks[IR_CAB].params.slot (TB-IR-02)" in result.stdout
    assert "0 erro(s), 1 aviso(s)" in result.stdout


def test_validate_exits_with_two_when_the_file_cannot_be_read(tmp_path):
    result = _invoke(tmp_path / "nao_existe.json")

    assert result.exit_code == 2
    assert "[erro]" in result.stdout


def test_validate_reports_malformed_json_as_a_format_error(tmp_path):
    path = tmp_path / "patch.json"
    path.write_text("{isto não é json", encoding="utf-8")

    result = _invoke(path)

    assert result.exit_code == 1
    assert "(FMT-01)" in result.stdout


def test_validate_flags_a_keyboard_recommendation_as_not_a_pedal_patch(tmp_path):
    path = tmp_path / "recommendation.json"
    path.write_text(json.dumps({"match": {}, "effects_guide": {}}), encoding="utf-8")

    result = _invoke(path)

    assert result.exit_code == 1
    assert "blocks (FMT-01)" in result.stdout


def test_validate_exits_with_two_for_an_unknown_device(tmp_path):
    patch = PedalPatch(device="Boss GT-1", blocks=(), confidence_score=0.5)

    result = _invoke(_write(tmp_path, patch))

    assert result.exit_code == 2
    assert "desconhecido" in result.stdout
