"""Threshold/ratio de compressão sugeridos a partir da dinâmica de cada canal.

Reaproveita crest_factor_db (dsp/dynamics_analysis.py, via AudioFeatures) —
mesma lógica de mapeamento inversa já usada em nux_mg30_mapper.py: crest
factor alto (sinal dinâmico) -> intervenção leve; crest factor baixo
(já denso/comprimido na fonte) -> compressão mais pesada.
"""

from __future__ import annotations

from tone_matcher.models.schemas import AudioFeatures

_MIN_CREST_DB = 0.0
_MAX_CREST_DB = 20.0
_THRESHOLD_MIN_DB = -40.0
_THRESHOLD_MAX_DB = -6.0
_RATIO_MIN = 1.5
_RATIO_MAX = 6.0


def suggest_compression(features: AudioFeatures) -> tuple[float, float]:
    crest = max(_MIN_CREST_DB, min(_MAX_CREST_DB, features.crest_factor_db))
    t = crest / _MAX_CREST_DB

    threshold_db = _THRESHOLD_MIN_DB + t * (_THRESHOLD_MAX_DB - _THRESHOLD_MIN_DB)
    ratio = _RATIO_MAX - t * (_RATIO_MAX - _RATIO_MIN)

    return round(threshold_db, 1), round(ratio, 1)
