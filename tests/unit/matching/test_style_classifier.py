import pytest

from tone_matcher.matching.style_classifier import classify_style
from tone_matcher.models.schemas import AudioFeatures


def _features(*, crest_factor_db: float, bass=0.25, mid=0.25, presence=0.25, brilliance=0.25):
    return AudioFeatures(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=500.0,
        crest_factor_db=crest_factor_db,
        band_energy_ratio={"bass": bass, "mid": mid, "presence": presence, "brilliance": brilliance},
        attack_ms=5.0,
        sustain_decay_s=0.5,
        reverb_tail_s=0.1,
    )


@pytest.mark.parametrize(
    ("crest_factor_db", "expected_style", "expected_slot"),
    [
        (14.0, "clean_solid_state", 1),
        (9.5, "vintage_tube", 2),
        (7.0, "rock_classic", 4),
        (5.0, "overdrive_bass", 5),
        (3.0, "distortion_bass", 6),
    ],
)
def test_classify_style_by_crest_factor(crest_factor_db, expected_style, expected_slot):
    features = _features(crest_factor_db=crest_factor_db)

    result = classify_style(features)

    assert result.style == expected_style
    assert result.slot == expected_slot


def test_classify_style_detects_modern_slap_from_spectral_shape():
    features = _features(crest_factor_db=8.0, bass=0.2, mid=0.15, presence=0.45, brilliance=0.2)

    result = classify_style(features)

    assert result.style == "modern_slap"
    assert result.slot == 3


def test_classify_style_detects_fuzz_from_bass_heavy_low_crest():
    features = _features(crest_factor_db=1.5, bass=0.6, mid=0.25, presence=0.1, brilliance=0.02)

    result = classify_style(features)

    assert result.style == "fuzz_bass"
    assert result.slot == 7


def test_classify_style_falls_back_to_synth_bass():
    features = _features(crest_factor_db=1.5, bass=0.2, mid=0.2, presence=0.3, brilliance=0.3)

    result = classify_style(features)

    assert result.style == "synth_bass"
    assert result.slot == 8


def test_eq_percent_is_quantized_in_steps_of_ten_and_bounded():
    features = _features(crest_factor_db=7.0, bass=0.5, mid=0.3, presence=0.15, brilliance=0.05)

    result = classify_style(features)

    for value in result.eq_percent.values():
        assert 0 <= value <= 100
        assert value % 10 == 0
    assert set(result.eq_percent) == {"bass", "middle", "treble"}


def test_classify_style_never_auto_selects_the_custom_user_slot():
    for crest_factor_db in (14.0, 9.5, 7.0, 5.0, 3.0, 1.5):
        result = classify_style(_features(crest_factor_db=crest_factor_db))
        assert result.slot != 9
