from tone_matcher.matching.nux_effect_classifier import select_compressor, select_drive, select_reverb
from tone_matcher.models.schemas import AudioFeatures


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


# ---------- select_compressor ----------


def test_select_compressor_picks_studio_comp_for_already_dense_signal():
    assert select_compressor(_features(crest_factor_db=4.0)) == "studio_comp"


def test_select_compressor_picks_rose_for_percussive_dynamic_signal():
    assert select_compressor(_features(crest_factor_db=15.0, attack_ms=2.0)) == "rose"


def test_select_compressor_falls_back_to_k_comp_transparent():
    assert select_compressor(_features(crest_factor_db=10.0, attack_ms=20.0)) == "k_comp"


# ---------- select_reverb ----------


def test_select_reverb_returns_none_when_no_tail_detected():
    assert select_reverb(_features(reverb_tail_s=0.0)) is None


def test_select_reverb_picks_spring_for_short_percussive_tail():
    assert select_reverb(_features(reverb_tail_s=0.1, crest_factor_db=15.0)) == "spring"


def test_select_reverb_picks_room_for_short_non_percussive_tail():
    assert select_reverb(_features(reverb_tail_s=0.1, crest_factor_db=5.0)) == "room"


def test_select_reverb_picks_plate_for_medium_bright_tail():
    bright = {"bass": 0.15, "mid": 0.35, "presence": 0.25, "brilliance": 0.25}
    assert select_reverb(_features(reverb_tail_s=0.6, band_energy_ratio=bright)) == "plate"


def test_select_reverb_picks_damp_for_medium_dark_tail():
    dark = {"bass": 0.4, "mid": 0.4, "presence": 0.15, "brilliance": 0.05}
    assert select_reverb(_features(reverb_tail_s=0.6, band_energy_ratio=dark)) == "damp"


def test_select_reverb_picks_shimmer_for_long_bright_tail():
    bright = {"bass": 0.15, "mid": 0.35, "presence": 0.25, "brilliance": 0.25}
    assert select_reverb(_features(reverb_tail_s=2.0, band_energy_ratio=bright)) == "shimmer"


def test_select_reverb_picks_hall_for_long_dark_tail():
    dark = {"bass": 0.4, "mid": 0.4, "presence": 0.15, "brilliance": 0.05}
    assert select_reverb(_features(reverb_tail_s=2.0, band_energy_ratio=dark)) == "hall"


# ---------- select_drive ----------


def test_select_drive_returns_none_below_enable_threshold():
    assert select_drive(_features(crest_factor_db=18.5)) is None


def test_select_drive_picks_low_intensity_pedal_for_light_drive():
    assert select_drive(_features(crest_factor_db=17.0)) == "katana_boost"


def test_select_drive_picks_high_intensity_pedal_for_heavy_drive():
    assert select_drive(_features(crest_factor_db=0.5)) == "muff_fuzz"


def test_select_drive_never_picks_red_fuzz_or_touch_wah():
    for crest in range(0, 20):
        assert select_drive(_features(crest_factor_db=float(crest))) not in ("red_fuzz", "touch_wah")
