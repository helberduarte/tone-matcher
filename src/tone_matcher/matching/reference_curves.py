"""Carrega as curvas de referência de docs/amp_reference_curves/ para o amp_matcher.

Cada arquivo .yaml precisa ter `amp_id` e `band_energy_ratio` — nunca
hardcode essas curvas no Python.
"""

from __future__ import annotations

from pathlib import Path

import yaml


def load_reference_curves(curves_dir: Path) -> dict[str, dict[str, float]]:
    if not curves_dir.is_dir():
        raise FileNotFoundError(f"Diretório de curvas de referência não encontrado: {curves_dir}")

    curves: dict[str, dict[str, float]] = {}
    for yaml_path in sorted(curves_dir.glob("*.yaml")):
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
        amp_id = data.get("amp_id")
        band_energy_ratio = data.get("band_energy_ratio")
        if not amp_id or not band_energy_ratio:
            raise ValueError(
                f"{yaml_path} precisa definir 'amp_id' e 'band_energy_ratio'"
            )
        curves[amp_id] = dict(band_energy_ratio)
    return curves
