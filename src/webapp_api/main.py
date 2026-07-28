"""Entrypoint da API para uvicorn: `uvicorn webapp_api.main:app`.

Requer o extra opcional `webapp` (`pip install -e ".[webapp]"`) — FastAPI
e uvicorn ficam fora da instalação padrão do CLI.
"""

from __future__ import annotations

from pathlib import Path

from webapp_api.app import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
INPUTS_DIR = PROJECT_ROOT / "inputs"

app = create_app(OUTPUTS_DIR, base_dir=INPUTS_DIR)
