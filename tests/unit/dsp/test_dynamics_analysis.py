import numpy as np
import pytest

from tone_matcher.dsp.dynamics_analysis import (
    attack_time_ms,
    crest_factor_db,
    rms_db,
    sustain_decay_s,
)

SR = 22050


def test_crest_factor_raises_on_empty_signal():
    with pytest.raises(ValueError):
        crest_factor_db(np.array([]))


def test_crest_factor_of_full_scale_sine_is_about_3db():
    t = np.linspace(0, 1.0, SR, endpoint=False)
    y = np.sin(2 * np.pi * 440.0 * t)

    result = crest_factor_db(y)

    assert result == pytest.approx(3.01, abs=0.05)


def test_crest_factor_of_silence_is_zero():
    assert crest_factor_db(np.zeros(1000)) == 0.0


def test_attack_time_ms_finds_the_peak_sample():
    y = np.zeros(SR)
    peak_sample = int(0.25 * SR)
    y[peak_sample] = 1.0

    result = attack_time_ms(y, SR)

    assert result == pytest.approx(250.0, abs=1.0)


def test_sustain_decay_s_measures_time_to_drop_20db():
    duration_s = 1.0
    t = np.linspace(0, duration_s, int(SR * duration_s), endpoint=False)
    tau = 0.1  # constante de tempo do decaimento exponencial
    y = np.exp(-t / tau)

    result = sustain_decay_s(y, SR, drop_db=20.0)

    # -20dB = queda para 10% da amplitude -> t = tau * ln(10) ~= 0.23s
    expected = tau * np.log(10)
    assert result == pytest.approx(expected, rel=0.1)


def test_sustain_decay_s_raises_on_empty_signal():
    with pytest.raises(ValueError):
        sustain_decay_s(np.array([]), SR)


def test_rms_db_raises_on_empty_signal():
    with pytest.raises(ValueError):
        rms_db(np.array([]))


def test_rms_db_of_silence_is_minus_infinity():
    assert rms_db(np.zeros(1000)) == float("-inf")


def test_rms_db_of_full_scale_sine_is_about_minus_3db():
    t = np.linspace(0, 1.0, SR, endpoint=False)
    y = np.sin(2 * np.pi * 440.0 * t)

    result = rms_db(y)

    assert result == pytest.approx(-3.01, abs=0.05)


def test_rms_db_louder_signal_has_higher_value():
    t = np.linspace(0, 1.0, SR, endpoint=False)
    quiet = 0.1 * np.sin(2 * np.pi * 440.0 * t)
    loud = 0.8 * np.sin(2 * np.pi * 440.0 * t)

    assert rms_db(loud) > rms_db(quiet)
