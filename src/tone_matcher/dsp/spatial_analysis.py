"""Estimativa de ambiência (RT60 aproximado) via integração de Schroeder.

Método clássico (Schroeder, 1965) de estimar o tempo de decaimento
reverberante a partir da curva de energia acumulada reversa — usado tanto
pelo matching de guitarra/baixo (Reverb.Mix) quanto pelo aux_send_estimator
do mixing_engine (Ui24R).
"""

from __future__ import annotations

import numpy as np

_START_DB = -5.0
_END_DB = -25.0
_T20_TO_RT60_FACTOR = 3.0  # RT60 = 3x T20 (extrapolação linear padrão)


def estimate_reverb_tail_s(y: np.ndarray, sr: int) -> float:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    energy = y.astype(np.float64) ** 2
    schroeder = np.cumsum(energy[::-1])[::-1]
    reference = schroeder[0] if schroeder[0] > 0 else 1.0
    schroeder_normalized = schroeder / reference

    with np.errstate(divide="ignore"):
        db_curve = 10.0 * np.log10(np.maximum(schroeder_normalized, 1e-12))

    start_candidates = np.where(db_curve <= _START_DB)[0]
    end_candidates = np.where(db_curve <= _END_DB)[0]
    if start_candidates.size == 0 or end_candidates.size == 0:
        return 0.0

    start_idx = int(start_candidates[0])
    end_idx = int(end_candidates[0])
    if end_idx <= start_idx:
        return 0.0

    t20 = (end_idx - start_idx) / sr
    return float(t20 * _T20_TO_RT60_FACTOR)
