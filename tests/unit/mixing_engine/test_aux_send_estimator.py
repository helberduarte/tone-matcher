from mixing_engine.aux_send_estimator import suggest_aux_sends
from tone_matcher.models.schemas import AudioFeatures


def _features(reverb_tail_s: float) -> AudioFeatures:
    return AudioFeatures(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1000.0,
        crest_factor_db=6.0,
        band_energy_ratio={"bass": 0.25, "mid": 0.25, "presence": 0.25, "brilliance": 0.25},
        attack_ms=5.0,
        sustain_decay_s=0.3,
        reverb_tail_s=reverb_tail_s,
    )


def test_dry_signal_gets_zero_reverb_send():
    sends = suggest_aux_sends(_features(0.0))

    assert sends["reverb"] == 0


def test_long_tail_saturates_reverb_send_at_100():
    sends = suggest_aux_sends(_features(3.0))

    assert sends["reverb"] == 100


def test_delay_send_is_always_zero_no_echo_detector():
    sends = suggest_aux_sends(_features(0.8))

    assert sends["delay"] == 0
