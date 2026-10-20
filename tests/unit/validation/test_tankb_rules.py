from pathlib import Path

import pytest

from tone_matcher.mapping.base_mapper import load_hardware_spec
from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.models import Severity
from tone_matcher.validation.tankb_rules import check_tankb

SPECS_DIR = Path(__file__).resolve().parents[3] / "docs" / "hardware_specs"

_RANGE = {"range": [0, 100], "unit": "%"}

CHAIN = [
    "TUNER_MUTE",
    "COMPRESSOR",
    "BOOST_ATT",
    "PREAMP_EQ",
    "MODULATION",
    "SPACE",
    "IR_CAB",
]

SPEC = {
    "device": "M-VAVE Tank-B",
    "signal_chain": CHAIN,
    "compressor": {"params": {"sustain": _RANGE, "attack": _RANGE}},
    "preamp_slots": [
        {"slot": 1, "name": "Agula"},
        {"slot": 2, "name": "Ampg SVT"},
        {"slot": 3, "name": "DavEend"},
    ],
    "preamp_params": {"gain": _RANGE, "bass": _RANGE, "middle": _RANGE, "treble": _RANGE},
    "modulation": {
        "modes": [
            {"id": "chorus", "params": {"rate": _RANGE, "depth": _RANGE}},
            {"id": "phaser", "params": {"rate": _RANGE, "depth": _RANGE}},
            {"id": "pitch_shifter", "params": {"mix": _RANGE}},
        ]
    },
    "space": {
        "modes": [
            {"id": "delay", "params": {"time": _RANGE, "level": _RANGE}},
            {"id": "reverb", "params": {"decay": _RANGE, "level": _RANGE}},
        ]
    },
    "ir_cab_slots": [{"slot": number, "name": f"IR {number}"} for number in range(1, 9)],
}

DEFAULTS = {
    "TUNER_MUTE": (False, {}),
    "COMPRESSOR": (True, {"sustain": 50, "attack": 50}),
    "BOOST_ATT": (False, {"level": 50}),
    "PREAMP_EQ": (
        True,
        {"slot": 1, "model": "Agula", "gain": 50, "bass": 50, "middle": 50, "treble": 50},
    ),
    "MODULATION": (False, {}),
    "SPACE": (True, {"mode": "reverb", "decay": 40, "level": 20}),
    "IR_CAB": (True, {"slot": 1}),
}


def _patch(overrides=None, order=None):
    """Patch completo na cadeia fixa; 'overrides' troca (enabled, params) dos blocos por id."""
    merged = {**DEFAULTS, **(overrides or {})}
    ids = order if order is not None else CHAIN
    blocks = tuple(
        PedalBlock(block_id=block_id, enabled=merged[block_id][0], params=merged[block_id][1])
        for block_id in ids
    )
    return PedalPatch(device="M-VAVE Tank-B", blocks=blocks, confidence_score=0.8)


def _check(overrides=None, order=None, spec=SPEC):
    return check_tankb(_patch(overrides, order), spec)


def _summary(issues):
    return [(issue.rule, issue.severity, issue.path) for issue in issues]


def _errors(issues):
    return [issue for issue in issues if issue.severity is Severity.ERROR]


# ---------- baseline e especificação incompleta ----------


def test_default_patch_in_the_fixed_chain_is_valid_without_type_or_master():
    assert _check() == []


def test_spec_without_preamp_or_ir_slots_is_rejected():
    with pytest.raises(ValueError, match="slots"):
        check_tankb(_patch(), {**SPEC, "preamp_slots": []})


# ---------- TB-CHAIN: cadeia fixa de 7 blocos ----------


def test_missing_block_of_the_fixed_chain_is_an_error():
    order = [block_id for block_id in CHAIN if block_id != "SPACE"]

    assert _summary(_check(order=order)) == [("TB-CHAIN-01", Severity.ERROR, "blocks[SPACE]")]


def test_blocks_out_of_the_fixed_order_are_an_error():
    order = CHAIN[:5] + ["IR_CAB", "SPACE"]

    assert _summary(_check(order=order)) == [("TB-CHAIN-02", Severity.ERROR, "blocks")]


def test_extra_unknown_block_is_left_to_the_generic_chain_rule():
    issues = _check({"XYZ": (False, {})}, order=CHAIN + ["XYZ"])

    assert issues == []


# ---------- PREAMP_EQ ----------


def test_preamp_with_a_known_slot_and_its_name_is_valid():
    preamp = (True, {"slot": 2, "model": "Ampg SVT", "gain": 10, "bass": 20})

    assert _errors(_check({"PREAMP_EQ": preamp})) == []


@pytest.mark.parametrize("slot", [0, -1, 4, 99])
def test_preamp_slot_outside_the_spec_is_an_error(slot):
    issues = _check({"PREAMP_EQ": (True, {"slot": slot})})

    assert _summary(issues)[0] == ("TB-PRE-01", Severity.ERROR, "blocks[PREAMP_EQ].params.slot")


@pytest.mark.parametrize("slot", [2.0, "2"])
def test_preamp_slot_must_be_an_integer(slot):
    issues = _check({"PREAMP_EQ": (True, {"slot": slot})})

    assert _summary(issues) == [("TB-PRE-01", Severity.ERROR, "blocks[PREAMP_EQ].params.slot")]


def test_preamp_without_slot_is_an_error():
    issues = _check({"PREAMP_EQ": (True, {"gain": 50})})

    assert _summary(issues) == [("TB-PRE-01", Severity.ERROR, "blocks[PREAMP_EQ].params.slot")]


def test_preamp_model_that_does_not_match_the_slot_name_is_an_error():
    overrides = {"PREAMP_EQ": (True, {"slot": 3, "model": "Agula"}), "IR_CAB": (True, {"slot": 3})}

    issues = _check(overrides)

    assert _summary(issues) == [("TB-PRE-02", Severity.ERROR, "blocks[PREAMP_EQ].params.model")]


def test_preamp_model_is_optional_and_compared_ignoring_case():
    ir_in_slot_two = {"IR_CAB": (True, {"slot": 2})}

    assert _check({"PREAMP_EQ": (True, {"slot": 2}), **ir_in_slot_two}) == []
    assert _check({"PREAMP_EQ": (True, {"slot": 2, "model": " ampg  svt "}), **ir_in_slot_two}) == []


def test_preamp_unknown_key_is_an_error():
    issues = _check({"PREAMP_EQ": (True, {"slot": 1, "bogus": 10})})

    assert _summary(issues) == [("PARAM-01", Severity.ERROR, "blocks[PREAMP_EQ].params.bogus")]


def test_preamp_eq_value_out_of_range_is_an_error():
    issues = _check({"PREAMP_EQ": (True, {"slot": 1, "treble": 101})})

    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[PREAMP_EQ].params.treble")]


# ---------- COMPRESSOR ----------


def test_compressor_unknown_key_range_and_type_are_errors():
    issues = _check({"COMPRESSOR": (True, {"ratio": 3, "sustain": 150, "attack": "alto"})})

    assert _summary(issues) == [
        ("PARAM-01", Severity.ERROR, "blocks[COMPRESSOR].params.ratio"),
        ("RANGE-01", Severity.ERROR, "blocks[COMPRESSOR].params.sustain"),
        ("PARAM-02", Severity.ERROR, "blocks[COMPRESSOR].params.attack"),
    ]


# ---------- MODULATION: mode só é validado se estiver presente ----------


def test_modulation_with_a_valid_mode_and_its_params_is_valid():
    assert _check({"MODULATION": (True, {"mode": "chorus", "rate": 30, "depth": 40})}) == []


def test_modulation_with_an_unknown_mode_is_an_error():
    issues = _check({"MODULATION": (True, {"mode": "flanger", "rate": 30})})

    assert _summary(issues) == [("TB-MOD-01", Severity.ERROR, "blocks[MODULATION].params.mode")]


def test_modulation_param_of_another_mode_is_an_error():
    issues = _check({"MODULATION": (True, {"mode": "phaser", "mix": 30})})

    assert _summary(issues) == [("PARAM-01", Severity.ERROR, "blocks[MODULATION].params.mix")]


def test_modulation_without_mode_accepts_any_param_known_to_some_mode():
    assert _check({"MODULATION": (True, {"rate": 30, "depth": 40, "mix": 10})}) == []
    assert _check({"MODULATION": (True, {})}) == []


def test_modulation_without_mode_still_rejects_unknown_keys_and_bad_values():
    issues = _check({"MODULATION": (True, {"bogus": 1, "rate": 101})})

    assert _summary(issues) == [
        ("PARAM-01", Severity.ERROR, "blocks[MODULATION].params.bogus"),
        ("RANGE-01", Severity.ERROR, "blocks[MODULATION].params.rate"),
    ]


# ---------- SPACE: um modo por vez, 2 knobs ----------


def test_space_with_reverb_or_delay_params_is_valid():
    assert _check({"SPACE": (True, {"mode": "reverb", "decay": 40, "level": 20})}) == []
    assert _check({"SPACE": (True, {"mode": "delay", "time": 30, "level": 20})}) == []


def test_space_with_an_unknown_mode_is_an_error_and_skips_the_key_checks():
    issues = _check({"SPACE": (True, {"mode": "delay+reverb", "time": 30, "decay": 40})})

    assert _summary(issues) == [("TB-SPACE-01", Severity.ERROR, "blocks[SPACE].params.mode")]


def test_space_without_mode_is_an_error():
    issues = _check({"SPACE": (True, {"decay": 40, "level": 20})})

    assert _summary(issues) == [("TB-SPACE-01", Severity.ERROR, "blocks[SPACE].params.mode")]


def test_space_mixing_delay_and_reverb_params_is_an_error():
    spoiled = {"mode": "reverb", "time": 30, "decay": 40, "level": 20}

    issues = _check({"SPACE": (True, spoiled)})

    assert _summary(issues) == [("TB-SPACE-02", Severity.ERROR, "blocks[SPACE].params.time")]
    assert "delay" in issues[0].message


def test_space_with_a_key_that_belongs_to_no_mode_is_an_error():
    issues = _check({"SPACE": (True, {"mode": "reverb", "decay": 40, "mix": 30})})

    assert _summary(issues) == [("TB-SPACE-02", Severity.ERROR, "blocks[SPACE].params.mix")]
    assert "delay" not in issues[0].message


def test_space_value_out_of_range_is_an_error():
    issues = _check({"SPACE": (True, {"mode": "reverb", "decay": 101})})

    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[SPACE].params.decay")]


# ---------- IR_CAB ----------


@pytest.mark.parametrize("slot", [1, 5, 8])
def test_ir_slot_inside_the_spec_is_valid(slot):
    assert _errors(_check({"IR_CAB": (True, {"slot": slot})})) == []


@pytest.mark.parametrize("slot", [0, -1, 9, 100])
def test_ir_slot_outside_the_spec_is_an_error(slot):
    issues = _check({"IR_CAB": (True, {"slot": slot})})

    assert _summary(issues) == [("TB-IR-01", Severity.ERROR, "blocks[IR_CAB].params.slot")]


@pytest.mark.parametrize("slot", ["a", 3.0])
def test_ir_slot_must_be_an_integer(slot):
    issues = _check({"IR_CAB": (True, {"slot": slot})})

    assert _summary(issues) == [("TB-IR-01", Severity.ERROR, "blocks[IR_CAB].params.slot")]


def test_ir_without_slot_is_an_error():
    issues = _check({"IR_CAB": (True, {})})

    assert _summary(issues) == [("TB-IR-01", Severity.ERROR, "blocks[IR_CAB].params.slot")]


def test_ir_unknown_key_is_an_error():
    issues = _check({"IR_CAB": (True, {"slot": 2, "mic": 1})})

    assert _summary(issues) == [("PARAM-01", Severity.ERROR, "blocks[IR_CAB].params.mic")]


def test_ir_in_slot_one_with_another_preamp_is_a_fallback_warning():
    overrides = {"PREAMP_EQ": (True, {"slot": 2, "model": "Ampg SVT"}), "IR_CAB": (True, {"slot": 1})}

    issues = _check(overrides)

    assert _summary(issues) == [("TB-IR-02", Severity.WARNING, "blocks[IR_CAB].params.slot")]


def test_no_fallback_warning_when_ir_matches_the_first_slot_preamp_or_is_another_slot():
    assert _check({"IR_CAB": (True, {"slot": 1})}) == []
    assert _check({"PREAMP_EQ": (True, {"slot": 2}), "IR_CAB": (True, {"slot": 2})}) == []
    assert _check({"PREAMP_EQ": (False, {"slot": 2}), "IR_CAB": (True, {"slot": 1})}) == []


def test_user_ir_slots_six_to_eight_do_not_raise_a_warning():
    assert _check({"IR_CAB": (True, {"slot": 7})}) == []


# ---------- blocos desligados e blocos sem parâmetros no YAML ----------


def test_disabled_blocks_are_not_checked():
    overrides = {
        "SPACE": (False, {"mode": "delay+reverb", "bogus": 999}),
        "IR_CAB": (False, {"slot": 99}),
        "PREAMP_EQ": (False, {"slot": 99}),
    }

    assert _check(overrides) == []


def test_tuner_mute_and_boost_att_are_ignored_even_with_odd_params():
    overrides = {"TUNER_MUTE": (True, {"qualquer": "coisa"}), "BOOST_ATT": (True, {"level": 999})}

    assert _check(overrides) == []


# ---------- contra o YAML real da Tank-B ----------


@pytest.fixture(scope="module")
def real_spec():
    return load_hardware_spec(SPECS_DIR / "mvave_tankb_blocks.yaml")


def test_real_spec_accepts_the_default_patch(real_spec):
    assert _check(spec=real_spec) == []


def test_real_spec_accepts_every_preamp_slot_with_its_real_name(real_spec):
    assert len(real_spec["preamp_slots"]) == 9
    for entry in real_spec["preamp_slots"]:
        preamp = (True, {"slot": entry["slot"], "model": entry["name"]})

        assert _errors(_check({"PREAMP_EQ": preamp}, spec=real_spec)) == []


def test_real_spec_rejects_a_preamp_slot_above_nine(real_spec):
    issues = _check({"PREAMP_EQ": (True, {"slot": 10})}, spec=real_spec)

    assert _summary(issues) == [("TB-PRE-01", Severity.ERROR, "blocks[PREAMP_EQ].params.slot")]


def test_real_spec_accepts_ir_slot_eight_and_rejects_nine(real_spec):
    assert _errors(_check({"IR_CAB": (True, {"slot": 8})}, spec=real_spec)) == []

    issues = _check({"IR_CAB": (True, {"slot": 9})}, spec=real_spec)
    assert _summary(issues) == [("TB-IR-01", Severity.ERROR, "blocks[IR_CAB].params.slot")]


def test_real_spec_rejects_delay_plus_reverb_params_in_space(real_spec):
    mixed = {"mode": "reverb", "time": 30, "decay": 40, "level": 20}

    issues = _check({"SPACE": (True, mixed)}, spec=real_spec)

    assert _summary(issues) == [("TB-SPACE-02", Severity.ERROR, "blocks[SPACE].params.time")]
