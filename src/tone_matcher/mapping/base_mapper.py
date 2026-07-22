"""Utilitários compartilhados por nux_mg30_mapper.py e mvave_tankb_mapper.py.

Ranges/modelos de hardware nunca são hardcoded no Python — sempre vêm de
docs/hardware_specs/*.yaml, carregados aqui.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_hardware_spec(yaml_path: Path) -> dict[str, Any]:
    if not yaml_path.is_file():
        raise FileNotFoundError(f"Especificação de hardware não encontrada: {yaml_path}")

    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Especificação de hardware inválida em {yaml_path}")
    return data


def clamp_percent(value: float) -> int:
    return max(0, min(100, int(round(value))))
