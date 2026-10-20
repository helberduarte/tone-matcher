"""Modelos imutáveis do validador de patches."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict


class Severity(str, Enum):
    """ERROR = impossível no aparelho; WARNING = possível, mas suspeito."""

    ERROR = "erro"
    WARNING = "aviso"


class PatchIssue(BaseModel):
    """Um problema encontrado: onde (path), qual regra, quão grave e por quê."""

    model_config = ConfigDict(frozen=True)

    path: str
    rule: str
    severity: Severity
    message: str
