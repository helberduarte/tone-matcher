"""Checagens de valor de parâmetro, compartilhadas pelas regras de cada equipamento."""

from __future__ import annotations

from typing import Any, TypeGuard

from tone_matcher.validation.models import PatchIssue, Severity


def normalize_name(name: object) -> str:
    """Normaliza um nome para comparação: sem espaços extras e sem diferença de maiúsculas."""
    return " ".join(str(name).split()).casefold()


def is_number(value: object) -> TypeGuard[int | float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def range_of(definition: Any) -> tuple[float, float] | None:
    """Lê a faixa [min, max] de uma definição de parâmetro ({range: [...]}) ou de uma lista pura."""
    raw = definition.get("range") if isinstance(definition, dict) else definition
    if isinstance(raw, (list, tuple)) and len(raw) == 2 and all(is_number(item) for item in raw):
        return float(raw[0]), float(raw[1])
    return None


def check_param_value(
    label: str, key: str, value: object, value_range: tuple[float, float] | None
) -> list[PatchIssue]:
    path = f"{label}.params.{key}"

    if not is_number(value):
        return [
            PatchIssue(
                path=path,
                rule="PARAM-02",
                severity=Severity.ERROR,
                message=f"O parâmetro '{key}' deve ser numérico (recebido {value!r}).",
            )
        ]

    if value_range is not None:
        low, high = value_range
        if not low <= value <= high:
            return [
                PatchIssue(
                    path=path,
                    rule="RANGE-01",
                    severity=Severity.ERROR,
                    message=f"O parâmetro '{key}' = {value} está fora da faixa {low:g} a {high:g}.",
                )
            ]

    return []
