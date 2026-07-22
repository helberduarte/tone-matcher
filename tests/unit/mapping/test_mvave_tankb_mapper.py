from tone_matcher.mapping.mvave_tankb_mapper import map_to_tankb
from tone_matcher.models.schemas import AudioFeatures, StyleMatch

HARDWARE_SPEC = {
    "preamp_slots": [
        {"slot": 1, "id": "clean_solid_state", "name": "AMP 1 — Clean/Solid State"},
        {"slot": 4, "id": "rock_classic", "name": "AMP 4 — Rock Classic"},
    ]
}


def _features(**overrides):
    defaults = dict(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=400.0,
        crest_factor_db=7.0,
        band_energy_ratio={"bass": 0.5, "mid": 0.3, "presence": 0.15, "brilliance": 0.05},
        attack_ms=5.0,
        sustain_decay_s=0.5,
        reverb_tail_s=0.3,
    )
    defaults.update(overrides)
    return AudioFeatures(**defaults)


def _style_match(**overrides):
    defaults = dict(
        style="rock_classic",
        slot=4,
        eq_percent={"bass": 50, "middle": 30, "treble": 20},
        confidence_score=0.8,
    )
    defaults.update(overrides)
    return StyleMatch(**defaults)


def test_map_to_tankb_names_preamp_from_hardware_spec():
    patch = map_to_tankb(_features(), _style_match(), HARDWARE_SPEC)

    assert patch.device == "M-VAVE Tank-B"
    preamp_block = next(b for b in patch.blocks if b.block_id == "PREAMP_EQ")
    assert preamp_block.params["model"] == "AMP 4 — Rock Classic"
    assert preamp_block.params["slot"] == 4


def test_map_to_tankb_never_selects_slot_nine_even_if_style_match_did():
    style_match = _style_match(style="custom_user", slot=9)

    patch = map_to_tankb(_features(), style_match, HARDWARE_SPEC)

    preamp_block = next(b for b in patch.blocks if b.block_id == "PREAMP_EQ")
    assert preamp_block.params["slot"] != 9


def test_map_to_tankb_propagates_eq_percent_from_style_match():
    style_match = _style_match(eq_percent={"bass": 70, "middle": 20, "treble": 10})

    patch = map_to_tankb(_features(), style_match, HARDWARE_SPEC)

    preamp_block = next(b for b in patch.blocks if b.block_id == "PREAMP_EQ")
    assert preamp_block.params["bass"] == 70
    assert preamp_block.params["middle"] == 20
    assert preamp_block.params["treble"] == 10


def test_map_to_tankb_propagates_confidence_and_warning():
    style_match = _style_match(confidence_score=0.4, warning="Confiança baixa")

    patch = map_to_tankb(_features(), style_match, HARDWARE_SPEC)

    assert patch.confidence_score == 0.4
    assert patch.warning == "Confiança baixa"


def test_map_to_tankb_disables_space_block_when_no_reverb_tail():
    dry_features = _features(reverb_tail_s=0.0)

    patch = map_to_tankb(dry_features, _style_match(), HARDWARE_SPEC)

    space_block = next(b for b in patch.blocks if b.block_id == "SPACE")
    assert space_block.enabled is False
