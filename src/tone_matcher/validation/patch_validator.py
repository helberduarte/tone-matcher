"""Ponto de entrada do validador: escolhe as regras pelo tipo de especificação de hardware."""

from __future__ import annotations

from typing import Any

from tone_matcher.models.schemas import PedalPatch
from tone_matcher.validation.mg30_rules import check_mg30
from tone_matcher.validation.models import PatchIssue
from tone_matcher.validation.structure_rules import (
    check_chain_ids,
    check_confidence,
    check_device,
)
from tone_matcher.validation.tankb_rules import check_tankb


def validate_patch(
    patch: PedalPatch,
    hardware_spec: dict[str, Any],
    effects_catalog: dict[str, Any] | None = None,
) -> list[PatchIssue]:
    """Valida o patch final contra o YAML do equipamento e devolve os problemas encontrados.

    O equipamento é reconhecido pela estrutura do spec ('preamp_slots' = Tank-B,
    'amp_models' = MG-30). A MG-30 exige o catálogo de efeitos; a Tank-B o ignora.
    Levanta ValueError para um spec não reconhecido ou para a MG-30 sem catálogo.
    """
    issues = [
        *check_confidence(patch),
        *check_device(patch, hardware_spec),
        *check_chain_ids(patch, hardware_spec),
    ]

    if "preamp_slots" in hardware_spec:
        issues.extend(check_tankb(patch, hardware_spec))
    elif "amp_models" in hardware_spec:
        if effects_catalog is None:
            raise ValueError(
                "A especificação da MG-30 exige o catálogo de efeitos (effects_catalog)."
            )
        issues.extend(check_mg30(patch, hardware_spec, effects_catalog))
    else:
        raise ValueError(
            "Especificação de hardware não reconhecida: "
            "faltam 'preamp_slots' (Tank-B) ou 'amp_models' (MG-30)."
        )

    return issues
