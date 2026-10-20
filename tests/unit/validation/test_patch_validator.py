from pathlib import Path

import pytest

import tone_matcher.cli as cli
from tone_matcher.mapping.base_mapper import load_hardware_spec
from tone_matcher.models.schemas import AudioFeatures, PedalBlock, PedalPatch
from tone_matcher.validation import PatchIssue, Severity, validate_patch

SPECS_DIR = Path(__file__).resolve().parents[3] / "docs" / "hardware_specs"

BAND_SHAPES = (
    {"bass": 0.2, "mid": 0.45, "presence": 0.25, "brilliance": 0.10},
    {"bass": 0.6, "mid": 0.25, "presence": 0.10, "brilliance": 0.05},
    {"bass": 0.1, "mid": 0.2, "presence": 0.45, "brilliance": 0.25},
)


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


def _grid():
    return [
        _features(
            crest_factor_db=crest, band_energy_ratio=bands, attack_ms=attack, reverb_tail_s=tail
        )
        for crest in (0.5, 2.0, 5.0, 9.0, 13.0, 19.0)
        for bands in BAND_SHAPES
        for attack in (2.0, 50.0)
        for tail in (0.0, 0.3, 1.0, 2.0)
    ]


def _errors(issues):
    return [issue for issue in issues if issue.severity is Severity.ERROR]


@pytest.fixture(scope="module")
def specs():
    mg30 = load_hardware_spec(SPECS_DIR / "nux_mg30_blocks.yaml")
    catalog = load_hardware_spec(SPECS_DIR / "nux_mg30_effects_catalog.yaml")
    tankb = load_hardware_spec(SPECS_DIR / "mvave_tankb_blocks.yaml")
    return mg30, catalog, tankb


# ---------- exportação pública ----------


def test_package_exports_the_public_api():
    assert PatchIssue.__name__ == "PatchIssue"
    assert Severity.ERROR.value == "erro"
    assert callable(validate_patch)


# ---------- dispatch por equipamento ----------


def test_valid_mg30_patch_has_no_issues(specs):
    mg30, catalog, _ = specs
    patch = PedalPatch(
        device="NUX MG-30",
        blocks=(
            PedalBlock(block_id="GATE", enabled=True, params={"threshold_db": -40, "decay": 50}),
            PedalBlock(
                block_id="AMP", enabled=True, params={"model": "Plexi 100W", "gain": 55, "mid": 45}
            ),
        ),
        confidence_score=0.9,
    )

    assert validate_patch(patch, mg30, catalog) == []


def test_mg30_spec_is_dispatched_to_the_mg30_rules(specs):
    mg30, catalog, _ = specs
    patch = PedalPatch(
        device="NUX MG-30",
        blocks=(PedalBlock(block_id="AMP", enabled=True, params={"model": "unknown_amp"}),),
        confidence_score=0.9,
    )

    issues = validate_patch(patch, mg30, catalog)

    assert [(issue.rule, issue.path) for issue in issues] == [
        ("MODEL-01", "blocks[AMP].params.model")
    ]


def test_tankb_spec_is_dispatched_to_the_tankb_rules(specs):
    _, _, tankb = specs
    patch = cli.run_bass_pipeline(_features(crest_factor_db=12.0))
    spoiled = PedalPatch(
        device=patch.device,
        blocks=tuple(
            PedalBlock(block_id=b.block_id, enabled=b.enabled, params={**b.params, "slot": 9})
            if b.block_id == "IR_CAB"
            else b
            for b in patch.blocks
        ),
        confidence_score=patch.confidence_score,
    )

    issues = validate_patch(spoiled, tankb)

    assert "TB-IR-01" in {issue.rule for issue in issues}


def test_tankb_validation_ignores_an_effects_catalog_if_one_is_given(specs):
    _, catalog, tankb = specs
    patch = cli.run_bass_pipeline(_features(crest_factor_db=12.0))

    assert _errors(validate_patch(patch, tankb, catalog)) == []


# ---------- agregação das regras ----------


def test_structure_rules_and_device_rules_are_reported_together(specs):
    mg30, catalog, _ = specs
    patch = PedalPatch(
        device="M-VAVE Tank-B",
        blocks=(
            PedalBlock(block_id="AMP", enabled=True, params={"model": "unknown_amp"}),
            PedalBlock(block_id="XYZ", enabled=True, params={}),
        ),
        confidence_score=1.5,
    )

    issues = validate_patch(patch, mg30, catalog)

    assert [issue.rule for issue in issues] == ["FMT-02", "DEV-01", "CHAIN-01", "MODEL-01"]
    assert all(isinstance(issue, PatchIssue) for issue in issues)


# ---------- especificações inválidas ----------


def test_mg30_spec_without_an_effects_catalog_is_rejected(specs):
    mg30, _, _ = specs
    patch = PedalPatch(device="NUX MG-30", blocks=(), confidence_score=0.5)

    with pytest.raises(ValueError, match="catálogo"):
        validate_patch(patch, mg30)


def test_unrecognised_spec_is_rejected():
    patch = PedalPatch(device="X", blocks=(), confidence_score=0.5)
    spec = {"device": "X", "signal_chain": ["A"]}

    with pytest.raises(ValueError, match="não reconhecida"):
        validate_patch(patch, spec)


# ---------- grade de regressão contra os mappers reais ----------
# ATENÇÃO — esta grade é CIRCULAR: o mapper e o validador leem os mesmos YAMLs, então ela só
# prova que os dois estão em sincronia. Não prova que o patch funciona no aparelho.


def test_regression_grid_mg30_patches_from_the_real_pipeline_are_clean(specs):
    mg30, catalog, _ = specs

    for features in _grid():
        patch = cli.run_guitar_pipeline(features)

        assert validate_patch(patch, mg30, catalog) == []


def test_regression_grid_tankb_patches_from_the_real_pipeline_only_warn_about_ir_fallback(specs):
    _, _, tankb = specs

    for features in _grid():
        patch = cli.run_bass_pipeline(features)
        issues = validate_patch(patch, tankb)

        assert _errors(issues) == []
        assert {issue.rule for issue in issues} <= {"TB-IR-02"}
