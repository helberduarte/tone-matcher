from mixing_engine.channel_compression import suggest_compression
from tone_matcher.models.schemas import AudioFeatures


def _features(crest_factor_db: float) -> AudioFeatures:
    return AudioFeatures(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1000.0,
        crest_factor_db=crest_factor_db,
        band_energy_ratio={"bass": 0.25, "mid": 0.25, "presence": 0.25, "brilliance": 0.25},
        attack_ms=5.0,
        sustain_decay_s=0.3,
        reverb_tail_s=0.2,
    )


def test_high_crest_factor_gets_lighter_compression():
    threshold_db, ratio = suggest_compression(_features(20.0))

    assert threshold_db > -10.0
    assert ratio < 2.0


def test_low_crest_factor_gets_heavier_compression():
    threshold_db, ratio = suggest_compression(_features(0.0))

    assert threshold_db < -30.0
    assert ratio > 5.0


def test_higher_crest_factor_always_yields_lighter_compression():
    threshold_low, ratio_low = suggest_compression(_features(2.0))
    threshold_high, ratio_high = suggest_compression(_features(15.0))

    assert threshold_high > threshold_low
    assert ratio_high < ratio_low
