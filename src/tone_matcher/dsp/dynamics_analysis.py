"""Dinâmica do sinal: crest factor, tempo de ataque, tempo de decaimento (sustain), loudness RMS.

Usado pelo amp_matcher/style_classifier (ganho/compressão) e pelo
mixing_engine (channel_compression.py) para sugerir threshold/ratio por canal.
rms_db() é a medição "ad-hoc" de loudness que a orquestração de pacote
completo (cli.run_full_package) usa para alimentar
mixing_engine.gain_staging.suggest_fader_db() — nunca vira campo de
AudioFeatures (decisão do Sprint 7: não alterar retroativamente o schema
do Sprint 3 por causa disso).
"""

from __future__ import annotations

import numpy as np


def crest_factor_db(y: np.ndarray) -> float:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    peak = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y**2)))
    if rms == 0:
        return 0.0
    return float(20.0 * np.log10(peak / rms))


def rms_db(y: np.ndarray) -> float:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    rms = float(np.sqrt(np.mean(y**2)))
    if rms == 0:
        return float("-inf")
    return float(20.0 * np.log10(rms))


def attack_time_ms(y: np.ndarray, sr: int) -> float:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    envelope = np.abs(y)
    peak_index = int(np.argmax(envelope))
    return (peak_index / sr) * 1000.0


def sustain_decay_s(y: np.ndarray, sr: int, *, drop_db: float = 20.0) -> float:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    envelope = np.abs(y)
    peak_index = int(np.argmax(envelope))
    peak = envelope[peak_index]
    if peak == 0:
        return 0.0

    threshold = peak * (10.0 ** (-drop_db / 20.0))
    tail = envelope[peak_index:]
    below_threshold = np.where(tail <= threshold)[0]
    if below_threshold.size == 0:
        return (len(tail) - 1) / sr
    return float(below_threshold[0] / sr)
