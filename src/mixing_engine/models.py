"""Modelos pydantic imutáveis do mixing_engine."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ChannelMixSuggestion(BaseModel):
    model_config = ConfigDict(frozen=True)

    channel_label: str
    instrument: str
    fader_db: float
    threshold_db: float
    ratio: float
    aux_reverb_pct: int
    aux_delay_pct: int


class MixingReport(BaseModel):
    """Nunca escrita como arquivo .show/.snapshot — sempre relatório Markdown."""

    model_config = ConfigDict(frozen=True)

    session_id: str
    channels: tuple[ChannelMixSuggestion, ...]
