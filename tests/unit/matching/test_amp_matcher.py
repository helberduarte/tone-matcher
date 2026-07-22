import pytest

from tone_matcher.matching.amp_matcher import match_amp
from tone_matcher.models.schemas import AudioFeatures

REFERENCE_CURVES = {
    "jazz_clean": {"bass": 0.22, "mid": 0.30, "presence": 0.28, "brilliance": 0.20},
    "plexi_100w": {"bass": 0.20, "mid": 0.45, "presence": 0.25, "brilliance": 0.10},
    "dual_rect": {"bass": 0.35, "mid": 0.15, "presence": 0.30, "brilliance": 0.20},
}


def _features(band_energy_ratio: dict[str, float]) -> AudioFeatures:
    return AudioFeatures(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1000.0,
        crest_factor_db=6.0,
        band_energy_ratio=band_energy_ratio,
        attack_ms=5.0,
        sustain_decay_s=0.3,
        reverb_tail_s=0.2,
    )


def test_match_amp_picks_the_closest_curve():
    features = _features({"bass": 0.21, "mid": 0.44, "presence": 0.26, "brilliance": 0.09})

    result = match_amp(features, REFERENCE_CURVES)

    assert result.amp_id == "plexi_100w"
    assert result.warning is None


def test_match_amp_flags_low_confidence():
    features = _features({"bass": 0.05, "mid": 0.05, "presence": 0.05, "brilliance": 0.85})

    result = match_amp(features, REFERENCE_CURVES, confidence_threshold=0.9)

    assert result.warning is not None
    assert "baixa" in result.warning.lower()


def test_match_amp_raises_when_no_reference_curves_given():
    features = _features({"bass": 0.3})

    with pytest.raises(ValueError):
        match_amp(features, {})
