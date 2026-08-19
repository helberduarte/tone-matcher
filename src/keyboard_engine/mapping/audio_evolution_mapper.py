"""Guia de efeitos reais do Audio Evolution Mobile (ToneBoosters V4 + nativos).

O app não expõe API/preset editável por script — a saída aqui é sempre um
guia para o usuário aplicar manualmente, nunca escrita automática. Delay
não é estimado nesta versão porque dsp/spatial_analysis.py só mede RT60
(cauda de reverb), não tempo de eco — melhor não medir do que inventar.

Tipo de reverb (TB Reverb v4) e recomendação de compressor (TB Compressor
v4) usam os mesmos sinais já medidos (reverb_tail_s, band_energy_ratio,
crest_factor_db) e a mesma lógica de tiers já usada em
tone_matcher.matching.nux_effect_classifier — reconciliado em 2026-08-19
contra os manuais reais fornecidos pelo usuário (ver
docs/hardware_specs/audio_evolution_effects.yaml).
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

_SPRING_TAIL_CAP_S = 0.15
_ROOM_TAIL_CAP_S = 0.5
_PLATE_TAIL_CAP_S = 1.0
_HALL_TAIL_CAP_S = 3.0

_COMP_THRESHOLD_DB_DEFAULT = -18.0  # ponto de partida — sem medição de pico/RMS absoluto
_HIGH_CREST_DB = 11.0  # dinâmico — preservar punch/transiente
_LOW_CREST_DB = 6.0  # já denso/sustentado — pouco transiente a proteger


def _select_reverb_type(features: AudioFeatures) -> str:
    tail = features.reverb_tail_s
    is_bright = features.band_energy_ratio.get("brilliance", 0.0) > _BRILLIANCE_PRESENCE_THRESHOLD

    if tail <= _SPRING_TAIL_CAP_S:
        return "Spring"
    if tail <= _ROOM_TAIL_CAP_S:
        return "Room"
    if tail <= _PLATE_TAIL_CAP_S:
        return "Plate" if is_bright else "Room"
    if tail <= _HALL_TAIL_CAP_S:
        return "Hall"
    return "Cathedral"


def _compressor_ratio(crest: float) -> float:
    if crest >= _HIGH_CREST_DB:
        return 2.5
    if crest <= _LOW_CREST_DB:
        return 4.0
    return 3.0


def _compressor_attack_ms(crest: float) -> int:
    if crest >= _HIGH_CREST_DB:
        return 30  # ataque lento — preserva o punch do transiente
    if crest <= _LOW_CREST_DB:
        return 8  # ataque rápido — controle, sem transiente a proteger
    return 15


def _compressor_release_ms(crest: float) -> int:
    if crest >= _HIGH_CREST_DB:
        return 120
    if crest <= _LOW_CREST_DB:
        return 80
    return 100


def _compressor_character(crest: float) -> str:
    if crest >= _HIGH_CREST_DB:
        return "Punch"
    if crest <= _LOW_CREST_DB:
        return "Smooth"
    return "Complex"


def build_effects_guide(features: AudioFeatures) -> EffectsGuide:
    reverb_ratio = min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S
    ratios = features.band_energy_ratio
    crest = features.crest_factor_db

    low_cut_hz = (
        _LOW_CUT_NARROW_HZ if ratios.get("bass", 0.0) > _BASS_PRESENCE_THRESHOLD else _LOW_CUT_WIDE_HZ
    )
    high_cut_hz = (
        _HIGH_CUT_BRIGHT_HZ
        if ratios.get("brilliance", 0.0) > _BRILLIANCE_PRESENCE_THRESHOLD
        else _HIGH_CUT_DARK_HZ
    )

    return EffectsGuide(
        reverb_type=_select_reverb_type(features),
        reverb_decay_s=round(features.reverb_tail_s, 2),
        reverb_mix_pct=clamp_percent(reverb_ratio * 100),
        low_cut_hz=low_cut_hz,
        high_cut_hz=high_cut_hz,
        comp_threshold_db=_COMP_THRESHOLD_DB_DEFAULT,
        comp_ratio=_compressor_ratio(crest),
        comp_attack_ms=_compressor_attack_ms(crest),
        comp_release_ms=_compressor_release_ms(crest),
        comp_character=_compressor_character(crest),
        notes=(
            "Delay não estimado nesta versão — sem detector de eco implementado "
            "em dsp/spatial_analysis.py. Ajuste manualmente se a faixa tiver eco perceptível. "
            "Threshold/Release do compressor não são medidos (sem pico/RMS absoluto ou BPM) — "
            "pontos de partida, ajustar ouvindo o resultado."
        ),
    )
