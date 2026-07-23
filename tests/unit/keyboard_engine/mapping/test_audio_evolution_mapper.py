from keyboard_engine.mapping.audio_evolution_mapper import build_effects_guide
from tone_matcher.models.schemas import AudioFeatures


def _features(**overrides):
    defaults = dict(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1200.0,
        crest_factor_db=6.0,
        band_energy_ratio={"bass": 0.25, "mid": 0.25, "presence": 0.25, "brilliance": 0.25},
        attack_ms=10.0,
        sustain_decay_s=0.5,
        reverb_tail_s=0.75,
    )
    defaults.update(overrides)
    return AudioFeatures(**defaults)


def test_build_effects_guide_scales_reverb_mix_with_tail_length():
    dry = build_effects_guide(_features(reverb_tail_s=0.0))
    wet = build_effects_guide(_features(reverb_tail_s=1.5))

    assert dry.reverb_mix_pct < wet.reverb_mix_pct
    assert wet.reverb_mix_pct == 100


def test_build_effects_guide_reverb_decay_matches_measured_tail():
    features = _features(reverb_tail_s=0.42)

    guide = build_effects_guide(features)

    assert guide.reverb_decay_s == 0.42


def test_build_effects_guide_widens_low_cut_when_little_bass_energy():
    thin = build_effects_guide(
        _features(band_energy_ratio={"bass": 0.05, "mid": 0.5, "presence": 0.3, "brilliance": 0.15})
    )
    full = build_effects_guide(
        _features(band_energy_ratio={"bass": 0.5, "mid": 0.3, "presence": 0.15, "brilliance": 0.05})
    )

    assert thin.low_cut_hz > full.low_cut_hz


def test_build_effects_guide_notes_that_delay_is_not_estimated():
    guide = build_effects_guide(_features())

    assert "delay" in guide.notes.lower()
