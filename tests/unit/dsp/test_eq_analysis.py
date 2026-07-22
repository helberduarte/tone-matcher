import numpy as np
import pytest

from tone_matcher.dsp.eq_analysis import BANDS, band_energy_ratio

SR = 22050


def _sine(freq: float, duration_s: float = 1.0, sr: int = SR) -> np.ndarray:
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False)
    return np.sin(2 * np.pi * freq * t)


def test_band_energy_ratio_raises_on_empty_signal():
    with pytest.raises(ValueError):
        band_energy_ratio(np.array([]), SR)


def test_bass_tone_concentrates_energy_in_bass_band():
    y = _sine(100.0)

    ratios = band_energy_ratio(y, SR)

    assert ratios["bass"] > ratios["mid"]
    assert ratios["bass"] > ratios["presence"]
    assert ratios["bass"] > ratios["brilliance"]


def test_presence_tone_concentrates_energy_in_presence_band():
    y = _sine(3000.0)

    ratios = band_energy_ratio(y, SR)

    assert ratios["presence"] > ratios["bass"]
    assert ratios["presence"] > ratios["mid"]


def test_ratios_are_bounded_between_zero_and_one():
    y = _sine(440.0)

    ratios = band_energy_ratio(y, SR)

    assert set(ratios) == set(BANDS)
    for value in ratios.values():
        assert 0.0 <= value <= 1.0
