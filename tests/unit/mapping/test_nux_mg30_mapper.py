from tone_matcher.mapping.nux_mg30_mapper import map_to_mg30
from tone_matcher.models.schemas import AmpMatch, AudioFeatures

HARDWARE_SPEC = {
    "amp_models": {
        "guitar_high_gain_vintage_rock": [
            {"id": "plexi_100w", "name": "Plexi 100W", "based_on": "Marshall JTM45/100"},
        ]
    }
}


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


def test_map_to_mg30_names_the_amp_block_from_hardware_spec():
    features = _features()
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    assert patch.device == "NUX MG-30"
    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["model"] == "Plexi 100W"
    assert amp_block.enabled is True


def test_map_to_mg30_eq_block_reflects_band_energy_ratio():
    features = _features(band_energy_ratio={"bass": 0.6, "mid": 0.2, "presence": 0.15, "brilliance": 0.05})
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["bass"] > amp_block.params["mid"]


def test_map_to_mg30_propagates_confidence_and_warning():
    features = _features()
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.4, warning="Confiança baixa")

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    assert patch.confidence_score == 0.4
    assert patch.warning == "Confiança baixa"


def test_map_to_mg30_enables_reverb_only_when_tail_detected():
    dry_features = _features(reverb_tail_s=0.0)
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(dry_features, amp_match, HARDWARE_SPEC)

    rvb_block = next(b for b in patch.blocks if b.block_id == "RVB")
    assert rvb_block.enabled is False


def test_map_to_mg30_falls_back_to_amp_id_when_not_found_in_spec():
    features = _features()
    amp_match = AmpMatch(amp_id="unknown_amp", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["model"] == "unknown_amp"
