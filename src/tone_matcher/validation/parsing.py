"""Leitura do JSON de um patch de pedaleira.

Erros de JSON ou de schema viram PatchIssue (regra FMT-01) em vez de exceção:
quem valida um arquivo recebe uma lista de problemas, nunca um traceback.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from tone_matcher.models.schemas import PedalPatch
from tone_matcher.validation.models import PatchIssue, Severity

_ROOT_PATH = "$"


def _loc_to_path(loc: tuple[int | str, ...]) -> str:
    if not loc:
        return _ROOT_PATH

    path = ""
    for part in loc:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += f".{part}" if path else part
    return path


def parse_patch_json(text: str) -> tuple[PedalPatch | None, list[PatchIssue]]:
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, [
            PatchIssue(
                path=_ROOT_PATH,
                rule="FMT-01",
                severity=Severity.ERROR,
                message=f"JSON inválido: {exc.msg} (linha {exc.lineno}, coluna {exc.colno}).",
            )
        ]

    try:
        return PedalPatch.model_validate(data), []
    except ValidationError as exc:
        issues = [
            PatchIssue(
                path=_loc_to_path(error["loc"]),
                rule="FMT-01",
                severity=Severity.ERROR,
                message=error["msg"],
            )
            for error in exc.errors()
        ]
        return None, issues
