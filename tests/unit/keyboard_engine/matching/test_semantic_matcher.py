from keyboard_engine.matching.semantic_matcher import rank_presets
from keyboard_engine.models.schemas import SoundfontPreset

PRESETS = [
    SoundfontPreset(sf2_path="a.sf2", bank=0, program=4, preset_name="Bright EPiano Fast"),
    SoundfontPreset(sf2_path="a.sf2", bank=0, program=89, preset_name="Warm Pad Slow"),
    SoundfontPreset(sf2_path="b.sf2", bank=0, program=1, preset_name="Dark Organ Short"),
]


def test_rank_presets_picks_the_best_textual_match():
    matches = rank_presets(("bright", "fast", "short"), PRESETS)

    assert matches[0].preset_name == "Bright EPiano Fast"


def test_rank_presets_respects_top_n():
    matches = rank_presets(("bright", "fast", "short"), PRESETS, top_n=2)

    assert len(matches) == 2


def test_rank_presets_flags_low_confidence():
    matches = rank_presets(("xyz", "qwe", "asd"), PRESETS, confidence_threshold=0.9)

    assert matches[0].warning is not None


def test_rank_presets_raises_when_no_presets_given():
    import pytest

    with pytest.raises(ValueError):
        rank_presets(("bright", "fast", "short"), [])


def test_rank_presets_preserves_preset_identity():
    matches = rank_presets(("warm", "slow", "pad"), PRESETS, top_n=1)

    assert matches[0].sf2_path == "a.sf2"
    assert matches[0].bank == 0
    assert matches[0].program == 89
