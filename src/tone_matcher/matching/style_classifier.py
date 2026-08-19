"""Classificação macro de estilo — só para a M-VAVE Tank-B.

A Tank-B tem 9 slots fixos de preamp e EQ de 3 bandas em 0-100%. Tentar
computar uma distância espectral fina contra ela (como fazemos para a
MG-30) é enganoso — o hardware não tem resolução para reproduzir isso.
Este módulo usa uma árvore de decisão determinística sobre crest factor
(dinâmica/saturação) e a forma do envelope espectral para escolher 1 dos
9 slots reais de preamp (ver docs/hardware_specs/mvave_tankb_blocks.yaml).

Os slots 3 (DavEend) e 6 (Marshall 50 Bass) nunca são escolhidos por esta
árvore — não há sinal em AudioFeatures que os distinga com confiança dos
demais. Os slots 7 (B-Clean) e 4 (DgD) cobrem "synth_bass"/"fuzz_bass"
como aproximações honestas — a Tank-B não tem modelo dedicado de
synth-bass/fuzz entre os 9 reais.

Resultado é sempre uma aproximação comercial, nunca um clone.
"""

from __future__ import annotations

from tone_matcher.models.schemas import AudioFeatures, StyleMatch

# (crest_factor_db mínimo, estilo, slot, confiança-base)
_CREST_FACTOR_TIERS: list[tuple[float, str, int, float]] = [
    (11.0, "clean_solid_state", 1, 0.85),
    (8.0, "vintage_tube", 5, 0.8),
    (6.0, "rock_classic", 2, 0.8),
    (4.0, "overdrive_bass", 8, 0.75),
    (2.5, "distortion_bass", 4, 0.7),
]

_MODERN_SLAP_PRESENCE_MIN = 0.35
_MODERN_SLAP_MID_MAX = 0.25
_FUZZ_BASS_RATIO_MIN = 0.5
_FUZZ_BRILLIANCE_MAX = 0.05

_STYLE_SLOTS = {
    "clean_solid_state": 1,
    "vintage_tube": 5,
    "modern_slap": 9,
    "rock_classic": 2,
    "overdrive_bass": 8,
    "distortion_bass": 4,
    "fuzz_bass": 4,
    "synth_bass": 7,
}

_CONFIDENCE_THRESHOLD = 0.6


def _round_to_step(value: float, step: int = 10) -> int:
    rounded = int(round(value / step) * step)
    return max(0, min(100, rounded))


def suggest_eq_percent(features: AudioFeatures) -> dict[str, int]:
    ratios = features.band_energy_ratio
    bass = ratios.get("bass", 0.0)
    mid = ratios.get("mid", 0.0)
    presence = ratios.get("presence", 0.0)
    brilliance = ratios.get("brilliance", 0.0)

    total = bass + mid + presence + brilliance
    if total <= 0:
        return {"bass": 50, "middle": 50, "treble": 50}

    return {
        "bass": _round_to_step(bass / total * 100),
        "middle": _round_to_step(mid / total * 100),
        "treble": _round_to_step((presence + brilliance) / total * 100),
    }


def classify_style(features: AudioFeatures) -> StyleMatch:
    ratios = features.band_energy_ratio
    presence = ratios.get("presence", 0.0)
    mid = ratios.get("mid", 0.0)
    bass = ratios.get("bass", 0.0)
    brilliance = ratios.get("brilliance", 0.0)
    crest = features.crest_factor_db

    style: str
    confidence: float

    if presence >= _MODERN_SLAP_PRESENCE_MIN and mid <= _MODERN_SLAP_MID_MAX:
        style, confidence = "modern_slap", 0.8
    else:
        style, confidence = "synth_bass", 0.5  # catch-all até checarmos os tiers abaixo
        for threshold, tier_style, _slot, tier_confidence in _CREST_FACTOR_TIERS:
            if crest >= threshold:
                style, confidence = tier_style, tier_confidence
                break
        else:
            if bass >= _FUZZ_BASS_RATIO_MIN and brilliance <= _FUZZ_BRILLIANCE_MAX:
                style, confidence = "fuzz_bass", 0.6

    slot = _STYLE_SLOTS[style]
    warning = None
    if confidence < _CONFIDENCE_THRESHOLD:
        warning = (
            f"Confiança baixa ({confidence:.0%}) para '{style}' — "
            "revisar manualmente antes de configurar a Tank-B."
        )

    return StyleMatch(
        style=style,
        slot=slot,
        eq_percent=suggest_eq_percent(features),
        confidence_score=confidence,
        warning=warning,
    )
