"""Quais YAMLs de docs/hardware_specs/ descrevem cada equipamento.

O nome do equipamento é o mesmo gravado em PedalPatch.device pelos mappers e em
'device:' no YAML (um teste garante que os dois batem).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tone_matcher.mapping.base_mapper import load_hardware_spec

# equipamento -> (YAML de blocos, YAML do catálogo de efeitos ou None)
DEVICE_SPEC_FILES: dict[str, tuple[str, str | None]] = {
    "NUX MG-30": ("nux_mg30_blocks.yaml", "nux_mg30_effects_catalog.yaml"),
    "M-VAVE Tank-B": ("mvave_tankb_blocks.yaml", None),
}


def load_device_specs(
    device: str, specs_dir: Path
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    files = DEVICE_SPEC_FILES.get(device)
    if files is None:
        known = ", ".join(sorted(DEVICE_SPEC_FILES))
        raise ValueError(f"Equipamento desconhecido: '{device}'. Conhecidos: {known}.")

    blocks_file, catalog_file = files
    spec = load_hardware_spec(specs_dir / blocks_file)
    catalog = load_hardware_spec(specs_dir / catalog_file) if catalog_file else None
    return spec, catalog
