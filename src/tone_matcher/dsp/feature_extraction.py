"""Carrega um stem de áudio e consolida todas as features DSP num AudioFeatures imutável.

Fronteira do sistema com dados externos — valida sample rate/shape/valores
finitos antes de repassar para os módulos de análise (eq_analysis,
dynamics_analysis, spatial_analysis).
"""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from tone_matcher.dsp.dynamics_analysis import attack_time_ms, crest_factor_db, sustain_decay_s
from tone_matcher.dsp.eq_analysis import band_energy_ratio
from tone_matcher.dsp.spatial_analysis import estimate_reverb_tail_s
from tone_matcher.models.schemas import AudioFeatures


def load_mono_audio(path: Path) -> tuple[np.ndarray, int]:
    y, sr = sf.read(str(path), always_2d=False)
    y = np.asarray(y, dtype=np.float64)

    if y.size == 0:
        raise ValueError(f"Arquivo de áudio vazio: {path}")
    if not np.all(np.isfinite(y)):
        raise ValueError(f"Arquivo de áudio contém valores inválidos (NaN/Inf): {path}")

    if y.ndim > 1:
        y = np.mean(y, axis=1)
    return y, sr


def _spectral_centroid_hz(y: np.ndarray, sr: int) -> float:
    centroid_frames = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    return float(np.mean(centroid_frames))


def extract_features(path: Path) -> AudioFeatures:
    y, sr = load_mono_audio(path)

    return AudioFeatures(
        sample_rate=sr,
        duration_s=len(y) / sr,
        spectral_centroid_hz=_spectral_centroid_hz(y, sr),
        crest_factor_db=crest_factor_db(y),
        band_energy_ratio=band_energy_ratio(y, sr),
        attack_ms=attack_time_ms(y, sr),
        sustain_decay_s=sustain_decay_s(y, sr),
        reverb_tail_s=estimate_reverb_tail_s(y, sr),
    )
