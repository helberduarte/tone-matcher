"""Regras da NUX MG-30: modelos, parâmetros e faixas dos blocos ligados.

Fonte de cada regra (nada é duplicado aqui, tudo vem dos YAMLs):
- amp: 'amp_models' de nux_mg30_blocks.yaml (todas as categorias);
- demais blocos: o catálogo de efeitos (nome e knobs de cada efeito) vale primeiro;
  as listas '<bloco>_models' do blocks.yaml entram como fallback de existência
  (AVISO), porque o catálogo ainda não traz todos os modelos do firmware v4;
- chaves aceitas: knobs do efeito no catálogo OU chaves de '<bloco>_params' (união,
  o que resolve threshold x threshold_db sem uma tabela de apelidos em código);
- faixa: a de '<bloco>_params' quando a chave existe lá; senão 'param_scale'.

Blocos desligados não têm os parâmetros validados.
"""

from __future__ import annotations

from typing import Any

from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.models import PatchIssue, Severity
from tone_matcher.validation.param_checks import check_param_value, range_of
from tone_matcher.validation.structure_rules import block_labels

_AMP_BLOCK_ID = "AMP"
_MODEL_KEY = "model"


def _entries(section: Any) -> list[dict[str, Any]]:
    """Achata uma seção do YAML: lista de modelos, ou dict de categorias com listas."""
    if isinstance(section, dict):
        return [entry for value in section.values() for entry in _entries(value)]
    if isinstance(section, list):
        return [entry for entry in section if isinstance(entry, dict)]
    return []


def _normalize(name: object) -> str:
    return " ".join(str(name).split()).casefold()


def _find_by_name(entries: list[dict[str, Any]], model: object) -> dict[str, Any] | None:
    wanted = _normalize(model)
    return next((entry for entry in entries if _normalize(entry.get("name", "")) == wanted), None)


def _issue(path: str, rule: str, severity: Severity, message: str) -> PatchIssue:
    return PatchIssue(path=path, rule=rule, severity=severity, message=message)


def _resolve_model(
    block: PedalBlock,
    label: str,
    catalog_entries: list[dict[str, Any]],
    listed_entries: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, list[PatchIssue]]:
    """Devolve (entrada do catálogo, problemas). Entrada None = knobs desconhecidos."""
    path = f"{label}.params.{_MODEL_KEY}"
    rule = "MODEL-01" if block.block_id == _AMP_BLOCK_ID else "MODEL-02"
    model = block.params.get(_MODEL_KEY)

    if model is None:
        if len(catalog_entries) == 1:
            return catalog_entries[0], []  # bloco com um único modelo (ex.: GATE)
        if catalog_entries or listed_entries:
            message = f"O bloco {block.block_id} não informa 'model'."
            return None, [_issue(path, rule, Severity.ERROR, message)]
        return None, []

    if not catalog_entries and not listed_entries:
        return None, []  # bloco sem lista de modelos no YAML (ex.: IR, S/R): nada a comparar

    entry = _find_by_name(catalog_entries, model)
    if entry is not None:
        return entry, []

    if _find_by_name(listed_entries, model) is not None:
        if catalog_entries:
            message = (
                f"O modelo '{model}' só consta na lista legada do bloco {block.block_id}; "
                "os knobs dele não estão no catálogo e não foram validados."
            )
            return None, [_issue(path, "MODEL-03", Severity.WARNING, message)]
        return None, []

    message = f"O modelo '{model}' não existe entre os modelos do bloco {block.block_id}."
    return None, [_issue(path, rule, Severity.ERROR, message)]


def _allowed_keys(
    entry: dict[str, Any] | None, has_catalog: bool, legacy_params: dict[str, Any]
) -> set[str] | None:
    """Chaves aceitas, ou None quando não há como saber (nesse caso não se checa)."""
    if entry is not None:
        return {str(knob) for knob in entry.get("knobs", [])} | {str(key) for key in legacy_params}
    if not has_catalog and legacy_params:
        return {str(key) for key in legacy_params}
    return None


def _check_block(
    block: PedalBlock,
    label: str,
    spec: dict[str, Any],
    catalog: dict[str, Any],
    default_range: tuple[float, float] | None,
) -> list[PatchIssue]:
    section = block.block_id.lower()
    catalog_entries = _entries(catalog.get(section))
    listed_entries = _entries(spec.get(f"{section}_models"))
    raw_params = spec.get(f"{section}_params")
    legacy_params: dict[str, Any] = raw_params if isinstance(raw_params, dict) else {}

    entry, issues = _resolve_model(block, label, catalog_entries, listed_entries)
    allowed = _allowed_keys(entry, bool(catalog_entries), legacy_params)
    owner = str(entry["name"]) if entry is not None and "name" in entry else block.block_id

    for key, value in block.params.items():
        if key == _MODEL_KEY:
            continue
        if allowed is not None and key not in allowed:
            message = f"O parâmetro '{key}' não existe em '{owner}'."
            issues.append(_issue(f"{label}.params.{key}", "PARAM-01", Severity.ERROR, message))
            continue
        value_range = range_of(legacy_params.get(key)) or default_range
        issues.extend(check_param_value(label, key, value, value_range))

    return issues


def check_mg30(
    patch: PedalPatch, spec: dict[str, Any], effects_catalog: dict[str, Any]
) -> list[PatchIssue]:
    default_range = range_of(spec.get("param_scale"))
    issues: list[PatchIssue] = []

    for block, label in zip(patch.blocks, block_labels(patch), strict=True):
        if block.enabled:
            issues.extend(_check_block(block, label, spec, effects_catalog, default_range))
    return issues
