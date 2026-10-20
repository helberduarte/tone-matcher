import math

import pytest

from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.models import Severity
from tone_matcher.validation.structure_rules import (
    block_labels,
    check_chain_ids,
    check_confidence,
    check_device,
)

SPEC = {"device": "NUX MG-30", "signal_chain": ["WAH", "CMP", "GATE", "EFX", "AMP"]}


def _patch(*block_ids, device="NUX MG-30", confidence=0.8):
    blocks = tuple(PedalBlock(block_id=block_id, enabled=True, params={}) for block_id in block_ids)
    return PedalPatch(device=device, blocks=blocks, confidence_score=confidence)


def _summary(issues):
    return [(issue.rule, issue.severity, issue.path) for issue in issues]


# ---------- block_labels ----------


def test_block_labels_use_the_block_id_and_number_repeated_ids():
    patch = _patch("GATE", "AMP", "GATE", "GATE")

    assert block_labels(patch) == (
        "blocks[GATE]",
        "blocks[AMP]",
        "blocks[GATE#2]",
        "blocks[GATE#3]",
    )


# ---------- FMT-02: confidence_score ----------


@pytest.mark.parametrize("value", [0.0, 0.5, 1.0])
def test_check_confidence_accepts_values_between_zero_and_one(value):
    assert check_confidence(_patch("AMP", confidence=value)) == []


@pytest.mark.parametrize("value", [-0.1, 1.5, math.nan])
def test_check_confidence_rejects_values_outside_zero_one(value):
    issues = check_confidence(_patch("AMP", confidence=value))

    assert _summary(issues) == [("FMT-02", Severity.ERROR, "confidence_score")]


# ---------- DEV-01: device ----------


def test_check_device_accepts_the_device_named_in_the_spec():
    assert check_device(_patch("AMP"), SPEC) == []


def test_check_device_flags_a_patch_made_for_another_equipment():
    issues = check_device(_patch("AMP", device="M-VAVE Tank-B"), SPEC)

    assert _summary(issues) == [("DEV-01", Severity.ERROR, "device")]
    assert "NUX MG-30" in issues[0].message
    assert "M-VAVE Tank-B" in issues[0].message


# ---------- CHAIN-01/02: ids dos blocos ----------


def test_check_chain_ids_accepts_known_unique_blocks_in_any_order():
    assert check_chain_ids(_patch("GATE", "CMP", "AMP"), SPEC) == []


def test_check_chain_ids_flags_a_block_that_is_not_in_the_signal_chain():
    issues = check_chain_ids(_patch("AMP", "REVERB_XYZ"), SPEC)

    assert _summary(issues) == [("CHAIN-01", Severity.ERROR, "blocks[REVERB_XYZ]")]


def test_check_chain_ids_flags_a_duplicated_block_on_its_second_occurrence():
    issues = check_chain_ids(_patch("AMP", "GATE", "AMP"), SPEC)

    assert _summary(issues) == [("CHAIN-02", Severity.ERROR, "blocks[AMP#2]")]


def test_check_chain_ids_reports_an_unknown_block_only_as_unknown_even_when_repeated():
    issues = check_chain_ids(_patch("XYZ", "XYZ"), SPEC)

    assert [issue.rule for issue in issues] == ["CHAIN-01", "CHAIN-01"]


def test_check_chain_ids_requires_a_signal_chain_in_the_spec():
    with pytest.raises(ValueError, match="signal_chain"):
        check_chain_ids(_patch("AMP"), {"device": "NUX MG-30"})
