"""Único ponto que decide entre a via MANUAL e a via LOCAL, para os 3 instrumentos.

Todo o resto do pipeline (dsp/, matching/, mapping/, keyboard_engine/,
mixing_engine/) é agnóstico à origem do stem — só este módulo conhece as
duas vias.
"""

from __future__ import annotations

from pathlib import Path

from tone_matcher.models.schemas import InputRoute, Instrument, RouteDecision
from tone_matcher.pipeline.hardware_check import check_gpu_availability
from tone_matcher.pipeline.stem_watcher import find_manual_stem


def route_input(
    instrument: Instrument,
    base_dir: Path,
    *,
    youtube_url: str | None = None,
    upload_path: Path | None = None,
) -> RouteDecision:
    manual_stem = find_manual_stem(base_dir, instrument)
    if manual_stem is not None:
        return RouteDecision(
            instrument=instrument,
            route=InputRoute.MANUAL,
            source=str(manual_stem),
            warning=None,
        )

    if youtube_url is None and upload_path is None:
        raise ValueError(
            "Forneça um link do YouTube, um upload de áudio completo, ou coloque um "
            "stem manual em inputs/stems_manuais/<instrumento>/."
        )

    hardware_status = check_gpu_availability()
    warning = None if hardware_status.cuda_available else hardware_status.message
    source = youtube_url if youtube_url is not None else str(upload_path)

    return RouteDecision(
        instrument=instrument,
        route=InputRoute.LOCAL,
        source=source,
        warning=warning,
    )
