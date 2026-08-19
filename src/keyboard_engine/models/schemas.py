"""Modelos pydantic imutáveis do keyboard_engine.

Reaproveita AudioFeatures de tone_matcher.models.schemas (mesma primitiva
de extração espectral) — nunca duplica lógica de DSP aqui.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SoundfontPreset(BaseModel):
    """Um preset dentro de um arquivo .sf2 — só metadados, sem áudio sintetizado."""

    model_config = ConfigDict(frozen=True)

    sf2_path: str
    bank: int
    program: int
    preset_name: str


class KeyboardPatchMatch(BaseModel):
    """Resultado do matching semântico — nunca falha silenciosamente."""

    model_config = ConfigDict(frozen=True)

    sf2_path: str
    bank: int
    program: int
    preset_name: str
    confidence_score: float
    warning: str | None = None


class EffectsGuide(BaseModel):
    """Guia de efeitos reais do Audio Evolution Mobile (ToneBoosters V4 + nativos),
    para aplicação manual — o app não expõe API de preset editável por script."""

    model_config = ConfigDict(frozen=True)

    reverb_type: str
    reverb_decay_s: float
    reverb_mix_pct: int
    low_cut_hz: int
    high_cut_hz: int
    comp_threshold_db: float
    comp_ratio: float
    comp_attack_ms: int
    comp_release_ms: int
    comp_character: str
    notes: str
