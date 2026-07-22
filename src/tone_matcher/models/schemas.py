"""Modelos pydantic imutáveis compartilhados pelo pipeline de guitarra/baixo/teclado."""

from __future__ import annotations

from enum import Enum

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
