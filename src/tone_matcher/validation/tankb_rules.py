"""Regras da M-VAVE Tank-B: cadeia fixa, preamp, IR, compressor, modulação e SPACE.

Fonte de cada regra (tudo vem de mvave_tankb_blocks.yaml, nada é duplicado aqui):
- cadeia: 'signal_chain' (7 blocos, fixa, sem reordenar);
- preamp: 'preamp_slots' (slot e nome) e 'preamp_params' (parâmetros e faixas);
- IR: 'ir_cab_slots';
- COMPRESSOR, MODULATION e SPACE: 'compressor.params', 'modulation.modes' e
  'space.modes' (um modo por vez, cada modo com os seus próprios knobs).

TUNER_MUTE e BOOST_ATT não têm parâmetros definidos no YAML e são ignorados.
TYPE e MASTER não existem no YAML e não são exigidos. Blocos desligados não têm os
parâmetros validados.
"""

from __future__ import annotations

from typing import Any

from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.models import PatchIssue, Severity
from tone_matcher.validation.param_checks import (
    check_param_value,
    normalize_name,
    range_of,
)
from tone_matcher.validation.structure_rules import block_labels, signal_chain_ids

_COMPRESSOR = "COMPRESSOR"
_PREAMP = "PREAMP_EQ"
_MODULATION = "MODULATION"
_SPACE = "SPACE"
_IR_CAB = "IR_CAB"
_SLOT = "slot"
_MODEL = "model"
_MODE = "mode"


def _issue(path: str, rule: str, severity: Severity, message: str) -> PatchIssue:
    return PatchIssue(path=path, rule=rule, severity=severity, message=message)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _slots(spec: dict[str, Any], key: str) -> dict[int, dict[str, Any]]:
    entries = spec.get(key) or []
    return {
        entry[_SLOT]: entry
        for entry in entries
        if isinstance(entry, dict) and _is_int(entry.get(_SLOT))
    }


def _modes(section: Any) -> dict[str, dict[str, Any]]:
    raw_modes = _dict(section).get("modes") or []
    return {
        str(mode["id"]): mode for mode in raw_modes if isinstance(mode, dict) and "id" in mode
    }


def _mode_params(mode: dict[str, Any]) -> dict[str, Any]:
    return _dict(mode.get("params"))


def _check_fixed_chain(patch: PedalPatch, spec: dict[str, Any]) -> list[PatchIssue]:
    expected = signal_chain_ids(spec)
    present = [block.block_id for block in patch.blocks]

    issues = [
        _issue(
            f"blocks[{block_id}]",
            "TB-CHAIN-01",
            Severity.ERROR,
            f"O bloco '{block_id}' é obrigatório: a cadeia da Tank-B é fixa.",
        )
        for block_id in expected
        if block_id not in present
    ]
    if sorted(present) == sorted(expected) and present != expected:
        message = (
            f"Ordem fora da cadeia fixa. Esperado: {', '.join(expected)}; "
            f"recebido: {', '.join(present)}."
        )
        issues.append(_issue("blocks", "TB-CHAIN-02", Severity.ERROR, message))
    return issues


def _check_slot(
    block: PedalBlock, label: str, slots: dict[int, dict[str, Any]], rule: str, what: str
) -> tuple[int | None, list[PatchIssue]]:
    path = f"{label}.params.{_SLOT}"
    slot = block.params.get(_SLOT)

    if slot is None:
        message = f"O bloco {block.block_id} não informa '{_SLOT}' ({what})."
        return None, [_issue(path, rule, Severity.ERROR, message)]
    if not _is_int(slot):
        message = f"O slot deve ser um número inteiro (recebido {slot!r})."
        return None, [_issue(path, rule, Severity.ERROR, message)]
    if slot not in slots:
        message = f"O slot {slot} não existe: {what} vão de {min(slots)} a {max(slots)}."
        return None, [_issue(path, rule, Severity.ERROR, message)]
    return int(slot), []


def _check_values(
    label: str, params: dict[str, Any], definitions: dict[str, Any], owner: str, skip: tuple[str, ...]
) -> list[PatchIssue]:
    issues: list[PatchIssue] = []
    for key, value in params.items():
        if key in skip:
            continue
        if key not in definitions:
            message = f"O parâmetro '{key}' não existe em {owner}."
            issues.append(_issue(f"{label}.params.{key}", "PARAM-01", Severity.ERROR, message))
            continue
        issues.extend(check_param_value(label, key, value, range_of(definitions[key])))
    return issues


def _check_compressor(block: PedalBlock, label: str, spec: dict[str, Any]) -> list[PatchIssue]:
    definitions = _dict(_dict(spec.get("compressor")).get("params"))
    return _check_values(label, block.params, definitions, _COMPRESSOR, ())


def _check_preamp(
    block: PedalBlock, label: str, spec: dict[str, Any], slots: dict[int, dict[str, Any]]
) -> tuple[int | None, list[PatchIssue]]:
    slot, issues = _check_slot(block, label, slots, "TB-PRE-01", "os slots de preamp")

    model = block.params.get(_MODEL)
    if slot is not None and model is not None:
        expected = slots[slot].get("name")
        if normalize_name(model) != normalize_name(expected):
            message = f"O slot {slot} é '{expected}', mas o patch diz '{model}'."
            issues.append(_issue(f"{label}.params.{_MODEL}", "TB-PRE-02", Severity.ERROR, message))

    definitions = _dict(spec.get("preamp_params"))
    issues.extend(_check_values(label, block.params, definitions, _PREAMP, (_SLOT, _MODEL)))
    return slot, issues


def _check_modulation(block: PedalBlock, label: str, spec: dict[str, Any]) -> list[PatchIssue]:
    modes = _modes(spec.get("modulation"))
    mode = block.params.get(_MODE)

    if mode is None:  # sem assumir um modo: vale qualquer parâmetro conhecido de algum modo
        known: dict[str, Any] = {}
        for item in modes.values():
            for key, definition in _mode_params(item).items():
                known.setdefault(key, definition)
        return _check_values(label, block.params, known, _MODULATION, ())

    if str(mode) not in modes:
        message = f"O modo '{mode}' não existe em MODULATION; modos válidos: {', '.join(modes)}."
        return [_issue(f"{label}.params.{_MODE}", "TB-MOD-01", Severity.ERROR, message)]

    owner = f"o modo '{mode}' de MODULATION"
    return _check_values(label, block.params, _mode_params(modes[str(mode)]), owner, (_MODE,))


def _check_space(block: PedalBlock, label: str, spec: dict[str, Any]) -> list[PatchIssue]:
    modes = _modes(spec.get("space"))
    mode = block.params.get(_MODE)
    path = f"{label}.params.{_MODE}"
    choices = " ou ".join(modes)

    if mode is None:
        return [_issue(path, "TB-SPACE-01", Severity.ERROR, f"O SPACE precisa de 'mode' ({choices}).")]
    if str(mode) not in modes:
        message = f"O modo '{mode}' não existe em SPACE: só um modo por vez ({choices})."
        return [_issue(path, "TB-SPACE-01", Severity.ERROR, message)]

    active = _mode_params(modes[str(mode)])
    issues: list[PatchIssue] = []
    for key, value in block.params.items():
        if key == _MODE:
            continue
        if key in active:
            issues.extend(check_param_value(label, key, value, range_of(active[key])))
            continue
        other = next((mode_id for mode_id, item in modes.items() if key in _mode_params(item)), None)
        if other is not None:
            message = (
                f"'{key}' é parâmetro do modo '{other}', mas o SPACE está no modo '{mode}': "
                "um modo por vez, com 2 knobs."
            )
        else:
            message = f"O parâmetro '{key}' não existe no SPACE (modo '{mode}')."
        issues.append(_issue(f"{label}.params.{key}", "TB-SPACE-02", Severity.ERROR, message))
    return issues


def _check_ir(
    block: PedalBlock, label: str, slots: dict[int, dict[str, Any]]
) -> tuple[int | None, list[PatchIssue]]:
    slot, issues = _check_slot(block, label, slots, "TB-IR-01", "os slots de IR")
    for key in block.params:
        if key != _SLOT:
            message = f"O parâmetro '{key}' não existe em {_IR_CAB}: só '{_SLOT}'."
            issues.append(_issue(f"{label}.params.{key}", "PARAM-01", Severity.ERROR, message))
    return slot, issues


def _fallback_warnings(
    ir_choices: list[tuple[str, int]],
    preamp_slot: int | None,
    preamp_slots: dict[int, dict[str, Any]],
    ir_slots: dict[int, dict[str, Any]],
) -> list[PatchIssue]:
    """IR no primeiro slot com um preamp que não é o primeiro: assinatura do fallback do mapper."""
    if preamp_slot is None or preamp_slot == min(preamp_slots):
        return []

    first_ir = min(ir_slots)
    name = preamp_slots[preamp_slot].get("name", preamp_slot)
    return [
        _issue(
            f"{label}.params.{_SLOT}",
            "TB-IR-02",
            Severity.WARNING,
            f"IR no slot {slot} com o preamp do slot {preamp_slot} ('{name}'): "
            "possível fallback do mapper, não uma escolha de IR.",
        )
        for label, slot in ir_choices
        if slot == first_ir
    ]


def check_tankb(patch: PedalPatch, spec: dict[str, Any]) -> list[PatchIssue]:
    preamp_slots = _slots(spec, "preamp_slots")
    ir_slots = _slots(spec, "ir_cab_slots")
    if not preamp_slots or not ir_slots:
        raise ValueError("Especificação da Tank-B sem slots de preamp ou de IR.")

    issues = _check_fixed_chain(patch, spec)
    preamp_slot: int | None = None
    ir_choices: list[tuple[str, int]] = []

    for block, label in zip(patch.blocks, block_labels(patch), strict=True):
        if not block.enabled:
            continue
        if block.block_id == _COMPRESSOR:
            issues.extend(_check_compressor(block, label, spec))
        elif block.block_id == _PREAMP:
            slot, found = _check_preamp(block, label, spec, preamp_slots)
            issues.extend(found)
            preamp_slot = preamp_slot if preamp_slot is not None else slot
        elif block.block_id == _MODULATION:
            issues.extend(_check_modulation(block, label, spec))
        elif block.block_id == _SPACE:
            issues.extend(_check_space(block, label, spec))
        elif block.block_id == _IR_CAB:
            ir_slot, found = _check_ir(block, label, ir_slots)
            issues.extend(found)
            if ir_slot is not None:
                ir_choices.append((label, ir_slot))

    issues.extend(_fallback_warnings(ir_choices, preamp_slot, preamp_slots, ir_slots))
    return issues
