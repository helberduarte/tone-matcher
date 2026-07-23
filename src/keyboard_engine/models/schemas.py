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
    """Guia de efeitos de ambiência para o Audio Evolution Mobile (aplicação manual)."""

    model_config = ConfigDict(frozen=True)

    reverb_decay_s: float
    reverb_mix_pct: int
    low_cut_hz: int
    high_cut_hz: int
    notes: str
