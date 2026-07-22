import numpy as np
import pytest
import soundfile as sf

from tone_matcher.dsp.feature_extraction import extract_features
from tone_matcher.models.schemas import AudioFeatures

SR = 22050


def _write_wav(tmp_path, y: np.ndarray, sr: int = SR):
    path = tmp_path / "stem.wav"
    sf.write(str(path), y, sr)
    return path


def test_extract_features_returns_consolidated_audio_features(tmp_path):
    t = np.linspace(0, 1.0, SR, endpoint=False)
    y = 0.8 * np.sin(2 * np.pi * 220.0 * t)
    path = _write_wav(tmp_path, y)

    features = extract_features(path)

    assert isinstance(features, AudioFeatures)
    assert features.sample_rate == SR
    assert features.duration_s == pytest.approx(1.0, abs=0.01)
    assert features.spectral_centroid_hz > 0
    assert features.crest_factor_db > 0
    assert set(features.band_energy_ratio) == {"bass", "mid", "presence", "brilliance"}
    assert features.attack_ms >= 0
    assert features.sustain_decay_s >= 0
    assert features.reverb_tail_s >= 0


def test_extract_features_mixes_down_stereo_to_mono(tmp_path):
    t = np.linspace(0, 0.5, int(SR * 0.5), endpoint=False)
    left = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    right = 0.5 * np.sin(2 * np.pi * 440.0 * t)
    stereo = np.column_stack([left, right])
    path = _write_wav(tmp_path, stereo)

    features = extract_features(path)

    assert features.sample_rate == SR


def test_extract_features_raises_on_empty_file(tmp_path):
    path = _write_wav(tmp_path, np.array([], dtype=np.float64))

    with pytest.raises(ValueError):
        extract_features(path)


def test_extract_features_raises_on_non_finite_samples(tmp_path, monkeypatch):
    path = _write_wav(tmp_path, np.zeros(1000))

    def fake_read(*args, **kwargs):
        return np.array([0.1, np.nan, 0.2]), SR

    monkeypatch.setattr("soundfile.read", fake_read)

    with pytest.raises(ValueError):
        extract_features(path)
