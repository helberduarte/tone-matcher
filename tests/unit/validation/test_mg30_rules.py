from pathlib import Path

import pytest

from tone_matcher.mapping.base_mapper import load_hardware_spec
from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.mg30_rules import check_mg30
from tone_matcher.validation.models import Severity

SPECS_DIR = Path(__file__).resolve().parents[3] / "docs" / "hardware_specs"

SPEC = {
    "device": "NUX MG-30",
    "param_scale": [0, 100],
    "amp_models": {
        "guitar_high_gain_vintage_rock": [{"id": "plexi_100w", "name": "Plexi 100W"}],
        "bass_amps": [{"id": "agl", "name": "Agl"}],
    },
    "amp_params": {
        "gain": {"range": [0, 100]},
        "bass": {"range": [0, 100]},
        "mid": {"range": [0, 100]},
        "treble": {"range": [0, 100]},
    },
    "gate_models": [{"id": "noise_reduction", "name": "Noise Reduction"}],
    "gate_params": {"threshold_db": {"range": [-96, 0]}, "decay": {"range": [0, 100]}},
    "cmp_models": [{"id": "k_comp", "name": "K Comp"}, {"id": "rose", "name": "Rose"}],
    "cmp_params": {"sustain": {"range": [0, 100]}, "level": {"range": [0, 100]}},
    "efx_models": [{"id": "touch_wah", "name": "Touch Wah"}, {"id": "st_singer", "name": "ST Singer"}],
    "rvb_models": [{"id": "room", "name": "Room"}, {"id": "damp", "name": "Damp Reverb"}],
    "wah_models": [{"id": "clyde", "name": "Clyde"}],
}

CATALOG = {
    "gate": [{"id": "noise_reduction", "name": "Noise Reduction", "knobs": ["threshold", "decay"]}],
    "cmp": [
        {"id": "k_comp", "name": "K Comp", "knobs": ["sustain", "level", "attack"]},
        {"id": "rose", "name": "Rose", "knobs": ["sustain", "level", "clipping"]},
    ],
    "efx": [{"id": "st_singer", "name": "ST Singer", "knobs": ["gain", "color", "volume"]}],
    "rvb": [
        {"id": "room", "name": "Room", "knobs": ["decay", "pre_delay", "mix", "hi_cut"]},
        {"id": "damp", "name": "Damp", "knobs": ["decay", "mix", "damp_amount"]},
    ],
}


def _block(block_id, params=None, enabled=True):
    return PedalBlock(block_id=block_id, enabled=enabled, params=params or {})


def _check(*blocks, spec=SPEC, catalog=CATALOG):
    patch = PedalPatch(device="NUX MG-30", blocks=tuple(blocks), confidence_score=0.9)
    return check_mg30(patch, spec, catalog)


def _summary(issues):
    return [(issue.rule, issue.severity, issue.path) for issue in issues]


# ---------- AMP: os 35 modelos de amp_models ----------


def test_amp_with_a_known_model_and_valid_knobs_has_no_issues():
    amp = _block("AMP", {"model": "Plexi 100W", "gain": 55, "bass": 20, "mid": 45, "treble": 25})

    assert _check(amp) == []


def test_amp_model_is_matched_ignoring_case_and_extra_spaces():
    assert _check(_block("AMP", {"model": "  plexi   100w "})) == []


def test_amp_from_any_category_is_accepted():
    assert _check(_block("AMP", {"model": "Agl"})) == []


def test_unknown_amp_is_an_error():
    issues = _check(_block("AMP", {"model": "unknown_amp"}))

    assert _summary(issues) == [("MODEL-01", Severity.ERROR, "blocks[AMP].params.model")]


def test_amp_without_model_is_an_error():
    issues = _check(_block("AMP", {"gain": 50}))

    assert _summary(issues) == [("MODEL-01", Severity.ERROR, "blocks[AMP].params.model")]


def test_amp_param_not_in_amp_params_is_an_error():
    issues = _check(_block("AMP", {"model": "Plexi 100W", "bogus": 10}))

    assert _summary(issues) == [("PARAM-01", Severity.ERROR, "blocks[AMP].params.bogus")]


# ---------- efeitos: catálogo primeiro, lista legada como fallback ----------


def test_effect_with_its_own_catalog_knobs_is_valid():
    cmp_block = _block("CMP", {"model": "K Comp", "sustain": 55, "level": 50, "attack": 50})

    assert _check(cmp_block) == []


def test_knob_that_belongs_to_another_effect_is_an_error():
    issues = _check(_block("CMP", {"model": "Rose", "sustain": 50, "attack": 50}))

    assert _summary(issues) == [("PARAM-01", Severity.ERROR, "blocks[CMP].params.attack")]


def test_unknown_effect_model_is_an_error_and_skips_the_knob_checks():
    issues = _check(_block("CMP", {"model": "Compressor X", "bogus": 10}))

    assert _summary(issues) == [("MODEL-02", Severity.ERROR, "blocks[CMP].params.model")]


def test_effect_block_without_model_is_an_error():
    issues = _check(_block("CMP", {"sustain": 50}))

    assert _summary(issues) == [("MODEL-02", Severity.ERROR, "blocks[CMP].params.model")]


def test_model_only_in_the_legacy_list_is_a_warning_and_skips_the_knob_checks():
    issues = _check(_block("EFX", {"model": "Touch Wah", "qualquer_coisa": 10}))

    assert _summary(issues) == [("MODEL-03", Severity.WARNING, "blocks[EFX].params.model")]


def test_catalog_name_wins_over_the_legacy_name():
    assert _check(_block("RVB", {"model": "Damp", "decay": 40, "mix": 40})) == []

    issues = _check(_block("RVB", {"model": "Damp Reverb", "decay": 40}))
    assert _summary(issues) == [("MODEL-03", Severity.WARNING, "blocks[RVB].params.model")]


def test_block_without_catalog_section_uses_the_model_list_as_authority():
    assert _check(_block("WAH", {"model": "Clyde"})) == []


# ---------- GATE: único modelo e união threshold/threshold_db ----------


def test_gate_without_model_uses_its_only_catalog_entry():
    assert _check(_block("GATE", {"threshold_db": -40, "decay": 50})) == []


def test_gate_accepts_the_catalog_spelling_of_the_knob_too():
    assert _check(_block("GATE", {"threshold": 30, "decay": 50})) == []


@pytest.mark.parametrize("value", [-97, 1])
def test_gate_threshold_db_uses_the_legacy_db_range(value):
    issues = _check(_block("GATE", {"threshold_db": value}))

    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[GATE].params.threshold_db")]


@pytest.mark.parametrize("value", [-96, 0])
def test_gate_threshold_db_accepts_the_range_limits(value):
    assert _check(_block("GATE", {"threshold_db": value})) == []


# ---------- valores ----------


def test_value_outside_the_legacy_range_is_an_error():
    issues = _check(_block("CMP", {"model": "K Comp", "sustain": 101}))

    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[CMP].params.sustain")]


def test_knob_without_a_legacy_range_falls_back_to_param_scale():
    assert _check(_block("CMP", {"model": "K Comp", "attack": 50})) == []

    issues = _check(_block("CMP", {"model": "K Comp", "attack": 150}))
    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[CMP].params.attack")]


def test_non_numeric_value_is_an_error():
    issues = _check(_block("CMP", {"model": "K Comp", "sustain": "alto"}))

    assert _summary(issues) == [("PARAM-02", Severity.ERROR, "blocks[CMP].params.sustain")]


# ---------- blocos desligados, desconhecidos e repetidos ----------


def test_disabled_blocks_are_not_checked():
    assert _check(_block("AMP", {"model": "inexistente", "bogus": 999}, enabled=False)) == []


def test_block_unknown_to_the_spec_is_left_to_the_chain_rule():
    assert _check(_block("XYZ", {"model": "qualquer", "x": 1})) == []


def test_block_with_no_model_list_in_the_spec_needs_no_model():
    assert _check(_block("IR", {"slot": 3})) == []


def test_duplicated_block_gets_its_numbered_path():
    first = _block("CMP", {"model": "K Comp"})
    second = _block("CMP", {"model": "Compressor X"})

    issues = _check(first, second)

    assert _summary(issues) == [("MODEL-02", Severity.ERROR, "blocks[CMP#2].params.model")]


# ---------- contra os YAMLs reais ----------


@pytest.fixture(scope="module")
def real_specs():
    spec = load_hardware_spec(SPECS_DIR / "nux_mg30_blocks.yaml")
    catalog = load_hardware_spec(SPECS_DIR / "nux_mg30_effects_catalog.yaml")
    return spec, catalog


def test_real_specs_accept_every_one_of_the_35_amps(real_specs):
    spec, catalog = real_specs
    names = [model["name"] for group in spec["amp_models"].values() for model in group]

    assert len(names) == 35
    for name in names:
        assert _check(_block("AMP", {"model": name}), spec=spec, catalog=catalog) == []


def test_real_specs_accept_st_singer_damp_and_a_standard_gate(real_specs):
    spec, catalog = real_specs
    blocks = (
        _block("GATE", {"threshold_db": -40, "decay": 50}),
        _block("EFX", {"model": "ST Singer", "gain": 50, "color": 30, "volume": 50}),
        _block("RVB", {"model": "Damp", "decay": 40, "mix": 40, "damp_amount": 50}),
    )

    assert _check(*blocks, spec=spec, catalog=catalog) == []


def test_real_specs_warn_for_a_v4_model_missing_from_the_catalog(real_specs):
    spec, catalog = real_specs

    issues = _check(_block("EFX", {"model": "Full-OD HP"}), spec=spec, catalog=catalog)

    assert _summary(issues) == [("MODEL-03", Severity.WARNING, "blocks[EFX].params.model")]


def test_real_specs_reject_an_amp_that_is_not_one_of_the_35(real_specs):
    spec, catalog = real_specs

    issues = _check(_block("AMP", {"model": "Amp Inventado 9000"}), spec=spec, catalog=catalog)

    assert _summary(issues) == [("MODEL-01", Severity.ERROR, "blocks[AMP].params.model")]
