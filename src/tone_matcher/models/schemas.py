"""Modelos pydantic imutáveis compartilhados pelo pipeline de guitarra/baixo/teclado."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Instrument(str, Enum):
    GUITAR = "guitar"
    BASS = "bass"
    KEYBOARD = "keyboard"


class InputRoute(str, Enum):
    MANUAL = "manual"
    LOCAL = "local"


class HardwareStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    cuda_available: bool
    message: str


class RouteDecision(BaseModel):
    model_config = ConfigDict(frozen=True)

    instrument: Instrument
    route: InputRoute
    source: str
    warning: str | None = None


class SeparationMode(str, Enum):
    STANDARD = "standard"
    ECONOMIC = "economic"


class StemSeparationResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    stems: dict[str, Path]
    mode: SeparationMode
    hardware_status: HardwareStatus


class AudioFeatures(BaseModel):
    model_config = ConfigDict(frozen=True)

    sample_rate: int
    duration_s: float
    spectral_centroid_hz: float
    crest_factor_db: float
    band_energy_ratio: dict[str, float]
    attack_ms: float
    sustain_decay_s: float
    reverb_tail_s: float


class AmpMatch(BaseModel):
    """Resultado do matching espectral fino — só para a NUX MG-30."""

    model_config = ConfigDict(frozen=True)

    amp_id: str
    confidence_score: float
    warning: str | None = None


class StyleMatch(BaseModel):
    """Resultado da classificação macro de estilo — só para a M-VAVE Tank-B.

    Nunca tenta reproduzir uma curva espectral fina; o hardware (9 slots
    fixos, EQ de 3 bandas em 0-100%) não tem resolução para isso.
    """

    model_config = ConfigDict(frozen=True)

    style: str
    slot: int
    eq_percent: dict[str, int]
    confidence_score: float
    warning: str | None = None


class PedalBlock(BaseModel):
    model_config = ConfigDict(frozen=True)

    block_id: str
    enabled: bool
    params: dict[str, float | int | str]


class PedalPatch(BaseModel):
    """Parametrização final de uma pedaleira — saída de mapping/*.py."""

    model_config = ConfigDict(frozen=True)

    device: str
    blocks: tuple[PedalBlock, ...]
    confidence_score: float
    warning: str | None = None
