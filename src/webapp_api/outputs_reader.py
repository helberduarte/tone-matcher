"""Leitura pura de arquivos em outputs/ — nunca reimplementa lógica do
pipeline (tone_matcher/keyboard_engine/mixing_engine). Este módulo só
sabe ler bytes/JSON de disco; a interpretação de cada patch/relatório
já foi feita pelo pipeline que os escreveu.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

_SESSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")


def is_valid_session_id(session_id: str) -> bool:
    """Restringe session_id a um único segmento seguro — barra travessia de
    diretório (`..`, `/`, `\\`) antes de qualquer acesso ao disco."""
    return bool(_SESSION_ID_PATTERN.fullmatch(session_id))


def read_patch(outputs_dir: Path, instrument: str) -> dict[str, object] | None:
    if instrument == "keyboard":
        path = outputs_dir / "patches" / "keyboard" / "recommendation.json"
    else:
        path = outputs_dir / "patches" / f"{instrument}.json"

    if not path.is_file():
        return None
    return dict(json.loads(path.read_text(encoding="utf-8")))


def read_mixing_report(outputs_dir: Path, session_id: str) -> str | None:
    path = outputs_dir / "mixing_reports" / f"{session_id}.md"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")
