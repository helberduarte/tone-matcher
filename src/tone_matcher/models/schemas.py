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
