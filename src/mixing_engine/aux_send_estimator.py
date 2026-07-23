"""Envio sugerido de reverb/delay da mesa, a partir de dsp/spatial_analysis.py.

Delay é sempre 0% — não temos detector de tempo de eco implementado
(spatial_analysis.py só estima RT60/cauda de reverb). Melhor omitir do
que inventar um valor sem medição por trás.
"""

from __future__ import annotations

from tone_matcher.mapping.base_mapper import clamp_percent
from tone_matcher.models.schemas import AudioFeatures

_REVERB_TAIL_CAP_S = 1.5


def suggest_aux_sends(features: AudioFeatures) -> dict[str, int]:
    ratio = min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S
    return {
        "reverb": clamp_percent(ratio * 100),
        "delay": 0,
    }
