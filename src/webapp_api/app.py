"""FastAPI da camada de API read-only + wiring do frontend.

Isolamento: os endpoints GET (health/patches/mixing-reports) só leem
arquivos já escritos em outputs/ via outputs_reader — nunca importam
tone_matcher/keyboard_engine/mixing_engine. O POST /match (Sprint 11) é a
única exceção deliberada: chama tone_matcher.cli (já testado) via
match_service.run_match, nunca duplicando a lógica de matching/mapping/
pipeline — ver testes de isolamento em tests/unit/webapp_api/test_patches.py.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from webapp_api.match_service import run_match
from webapp_api.outputs_reader import is_valid_session_id, read_mixing_report, read_patch

Instrument = Literal["guitar", "bass", "keyboard"]

# Portas padrão do Vite (dev server 5173, preview 4173) — o frontend (Sprint
# 12) fala só com esta API via fetch, nunca com origens externas.
LOCAL_FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


class MatchRequest(BaseModel):
    instrument: Instrument
    youtube_url: str | None = None
    input_path: str | None = None
    start: str | None = None
    end: str | None = None


def create_app(outputs_dir: Path, base_dir: Path | None = None) -> FastAPI:
    effective_base_dir = base_dir if base_dir is not None else outputs_dir.parent / "inputs"

    app = FastAPI(title="Tone Matcher Webapp API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=LOCAL_FRONTEND_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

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

    @app.post("/match")
    def post_match(request: MatchRequest) -> dict[str, object]:
        try:
            result, warning = run_match(
                instrument=request.instrument,
                outputs_dir=outputs_dir,
                base_dir=effective_base_dir,
                youtube_url=request.youtube_url,
                input_path=Path(request.input_path) if request.input_path else None,
                start=request.start,
                end=request.end,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"result": result, "warning": warning}

    return app
