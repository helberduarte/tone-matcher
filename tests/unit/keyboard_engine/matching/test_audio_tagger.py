import pytest

from keyboard_engine.matching.audio_tagger import derive_tags
from tone_matcher.models.schemas import AudioFeatures


def _features(**overrides):
    defaults = dict(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1000.0,
        crest_factor_db=6.0,
        band_energy_ratio={"bass": 0.25, "mid": 0.25, "presence": 0.25, "brilliance": 0.25},
        attack_ms=10.0,
        sustain_decay_s=0.5,
        reverb_tail_s=0.2,
    )
    defaults.update(overrides)
    return AudioFeatures(**defaults)


@pytest.mark.parametrize(
    ("spectral_centroid_hz", "expected_tag"),
    [(500.0, "dark"), (1500.0, "balanced"), (4000.0, "bright")],
)
def test_derive_tags_brightness_bucket(spectral_centroid_hz, expected_tag):
    tags = derive_tags(_features(spectral_centroid_hz=spectral_centroid_hz))

    assert expected_tag in tags


@pytest.mark.parametrize(
    ("attack_ms", "expected_tag"),
    [(5.0, "fast"), (80.0, "medium"), (400.0, "slow")],
)
def test_derive_tags_attack_bucket(attack_ms, expected_tag):
    tags = derive_tags(_features(attack_ms=attack_ms))

    assert expected_tag in tags


@pytest.mark.parametrize(
    ("sustain_decay_s", "expected_tag"),
    [(0.1, "short"), (0.6, "medium"), (2.0, "pad")],
)
def test_derive_tags_sustain_bucket(sustain_decay_s, expected_tag):
    tags = derive_tags(_features(sustain_decay_s=sustain_decay_s))

    assert expected_tag in tags


def test_derive_tags_returns_exactly_three_tags():
    tags = derive_tags(_features())

    assert len(tags) == 3
