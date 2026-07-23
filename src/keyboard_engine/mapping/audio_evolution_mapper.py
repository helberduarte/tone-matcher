"""Guia de efeitos de ambiência para o Audio Evolution Mobile.

O app não expõe API/preset editável por script — a saída aqui é sempre um
guia para o usuário aplicar manualmente, nunca escrita automática. Delay
não é estimado nesta versão porque dsp/spatial_analysis.py só mede RT60
(cauda de reverb), não tempo de eco — melhor não medir do que inventar.
"""

from __future__ import annotations

from tone_matcher.mapping.base_mapper import clamp_percent
from tone_matcher.models.schemas import AudioFeatures

from keyboard_engine.models.schemas import EffectsGuide

_REVERB_TAIL_CAP_S = 1.5
_LOW_CUT_NARROW_HZ = 40
_LOW_CUT_WIDE_HZ = 120
_HIGH_CUT_BRIGHT_HZ = 12000
_HIGH_CUT_DARK_HZ = 7000
_BASS_PRESENCE_THRESHOLD = 0.25
_BRILLIANCE_PRESENCE_THRESHOLD = 0.2


def build_effects_guide(features: AudioFeatures) -> EffectsGuide:
    reverb_ratio = min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S
    ratios = features.band_energy_ratio

    low_cut_hz = (
        _LOW_CUT_NARROW_HZ if ratios.get("bass", 0.0) > _BASS_PRESENCE_THRESHOLD else _LOW_CUT_WIDE_HZ
    )
    high_cut_hz = (
        _HIGH_CUT_BRIGHT_HZ
        if ratios.get("brilliance", 0.0) > _BRILLIANCE_PRESENCE_THRESHOLD
        else _HIGH_CUT_DARK_HZ
    )

    return EffectsGuide(
        reverb_decay_s=round(features.reverb_tail_s, 2),
        reverb_mix_pct=clamp_percent(reverb_ratio * 100),
        low_cut_hz=low_cut_hz,
        high_cut_hz=high_cut_hz,
        notes=(
            "Delay não estimado nesta versão — sem detector de eco implementado "
            "em dsp/spatial_analysis.py. Ajuste manualmente se a faixa tiver eco perceptível."
        ),
    )
