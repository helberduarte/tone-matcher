"""Regras estruturais, comuns a qualquer equipamento: confiança, dispositivo e ids dos blocos.

Tudo que é específico de um equipamento (modelos, parâmetros, faixas, slots)
fica nos módulos de regras de cada pedaleira.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from tone_matcher.models.schemas import PedalPatch
from tone_matcher.validation.models import PatchIssue, Severity


def _occurrence_numbers(patch: PedalPatch) -> tuple[int, ...]:
    """1 para a primeira ocorrência de cada block_id, 2 para a segunda, etc."""
    seen: Counter[str] = Counter()
    numbers = []
    for block in patch.blocks:
        seen[block.block_id] += 1
        numbers.append(seen[block.block_id])
    return tuple(numbers)


def block_labels(patch: PedalPatch) -> tuple[str, ...]:
    """Caminho legível de cada bloco: 'blocks[AMP]', ou 'blocks[GATE#2]' se repetido."""
    return tuple(
        f"blocks[{block.block_id}]" if number == 1 else f"blocks[{block.block_id}#{number}]"
        for block, number in zip(patch.blocks, _occurrence_numbers(patch), strict=True)
    )


def signal_chain_ids(spec: dict[str, Any]) -> list[str]:
    chain = spec.get("signal_chain")
    if not chain:
        raise ValueError("Especificação de hardware sem 'signal_chain'.")
    return [str(block_id) for block_id in chain]


def check_confidence(patch: PedalPatch) -> list[PatchIssue]:
    if 0.0 <= patch.confidence_score <= 1.0:
        return []
    return [
        PatchIssue(
            path="confidence_score",
            rule="FMT-02",
            severity=Severity.ERROR,
            message=f"confidence_score deve estar entre 0 e 1 (recebido {patch.confidence_score}).",
        )
    ]


def check_device(patch: PedalPatch, spec: dict[str, Any]) -> list[PatchIssue]:
    expected = spec.get("device")
    if patch.device == expected:
        return []
    return [
        PatchIssue(
            path="device",
            rule="DEV-01",
            severity=Severity.ERROR,
            message=f"O patch é de '{patch.device}', mas a especificação é de '{expected}'.",
        )
    ]


def check_chain_ids(patch: PedalPatch, spec: dict[str, Any]) -> list[PatchIssue]:
    known = set(signal_chain_ids(spec))
    issues: list[PatchIssue] = []

    labels = block_labels(patch)
    numbers = _occurrence_numbers(patch)
    for block, label, number in zip(patch.blocks, labels, numbers, strict=True):
        if block.block_id not in known:
            issues.append(
                PatchIssue(
                    path=label,
                    rule="CHAIN-01",
                    severity=Severity.ERROR,
                    message=f"O bloco '{block.block_id}' não existe na cadeia de sinal do equipamento.",
                )
            )
        elif number > 1:
            issues.append(
                PatchIssue(
                    path=label,
                    rule="CHAIN-02",
                    severity=Severity.ERROR,
                    message=f"O bloco '{block.block_id}' aparece mais de uma vez no patch.",
                )
            )
    return issues
