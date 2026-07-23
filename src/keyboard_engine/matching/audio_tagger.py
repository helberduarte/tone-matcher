"""Deriva uma descrição textual curta do timbre-alvo a partir de AudioFeatures.

Regras determinísticas de bucket — sem chamada a LLM externo (mantém custo
e dependências baixas). As tags usam palavras em inglês porque é a
convenção predominante nos nomes de preset de bibliotecas .sf2 (ex.:
"Bright EPiano", "Warm Pad", "Fast Pluck") — o objetivo é maximizar a
chance de correspondência textual em semantic_matcher.py, não descrever o
áudio para um humano.
"""

from __future__ import annotations

from tone_matcher.models.schemas import AudioFeatures


def _brightness_tag(spectral_centroid_hz: float) -> str:
    if spectral_centroid_hz < 800.0:
        return "dark"
    if spectral_centroid_hz < 2500.0:
        return "balanced"
    return "bright"


def _attack_tag(attack_ms: float) -> str:
    if attack_ms < 20.0:
        return "fast"
    if attack_ms < 150.0:
        return "medium"
    return "slow"


def _sustain_tag(sustain_decay_s: float) -> str:
    if sustain_decay_s < 0.3:
        return "short"
    if sustain_decay_s < 1.2:
        return "medium"
    return "pad"


def derive_tags(features: AudioFeatures) -> tuple[str, str, str]:
    return (
        _brightness_tag(features.spectral_centroid_hz),
        _attack_tag(features.attack_ms),
        _sustain_tag(features.sustain_decay_s),
    )
