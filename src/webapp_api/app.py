"""FastAPI da camada de API read-only do frontend.

Isolamento total: só lê arquivos já escritos em outputs/ pelo pipeline
(tone_matcher/keyboard_engine/mixing_engine) via outputs_reader — nunca
importa ou reexecuta lógica de matching/mapping/pipeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from webapp_api.outputs_reader import is_valid_session_id, read_mixing_report, read_patch

Instrument = Literal["guitar", "bass", "keyboard"]


def create_app(outputs_dir: Path) -> FastAPI:
    app = FastAPI(title="Tone Matcher Webapp API")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/patches/{instrument}")
    def get_patch(instrument: Instrument) -> dict[str, object]:
        patch = read_patch(outputs_dir, instrument)
        if patch is None:
            raise HTTPException(
                status_code=404, detail=f"Patch não encontrado para '{instrument}'."
            )
        return patch

    @app.get("/mixing-reports/{session_id}", response_class=PlainTextResponse)
    def get_mixing_report(session_id: str) -> str:
        if not is_valid_session_id(session_id):
            raise HTTPException(status_code=400, detail="session_id inválido.")

        report = read_mixing_report(outputs_dir, session_id)
        if report is None:
            raise HTTPException(
                status_code=404, detail=f"Relatório não encontrado para '{session_id}'."
            )
        return report

    return app
