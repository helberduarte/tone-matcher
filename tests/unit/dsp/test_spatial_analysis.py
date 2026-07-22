import numpy as np
import pytest

from tone_matcher.dsp.spatial_analysis import estimate_reverb_tail_s

SR = 22050


def test_estimate_reverb_tail_s_raises_on_empty_signal():
    with pytest.raises(ValueError):
        estimate_reverb_tail_s(np.array([]), SR)


def test_short_decay_signal_gives_shorter_tail_than_long_decay_signal():
    duration_s = 2.0
    t = np.linspace(0, duration_s, int(SR * duration_s), endpoint=False)

    fast_decay = np.exp(-t / 0.05)
    slow_decay = np.exp(-t / 0.5)

    fast_tail = estimate_reverb_tail_s(fast_decay, SR)
    slow_tail = estimate_reverb_tail_s(slow_decay, SR)

    assert fast_tail < slow_tail


def test_estimate_reverb_tail_s_is_non_negative():
    y = np.zeros(SR)
    y[0] = 1.0

    assert estimate_reverb_tail_s(y, SR) >= 0.0
