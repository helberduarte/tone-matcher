"""Wrapper de HTDemucs v4 — único ponto do sistema que fala com demucs.

Roda em modo econômico (overlap reduzido, device explícito) quando
hardware_check.py reporta ausência de GPU CUDA, para reduzir o tempo de
separação em CPU. Isolado aqui para que dsp/matching/mapping nunca
precisem conhecer a biblioteca de separação.
"""

from __future__ import annotations

from pathlib import Path

from tone_matcher.models.schemas import HardwareStatus, SeparationMode, StemSeparationResult
from tone_matcher.pipeline.hardware_check import check_gpu_availability

STEM_NAMES = ("vocals", "drums", "bass", "other")
_MODEL_NAME = "htdemucs"
_ECONOMIC_OVERLAP = "0.1"


def build_demucs_args(audio_path: Path, dest_dir: Path, *, cuda_available: bool) -> list[str]:
    device = "cuda" if cuda_available else "cpu"
    args = ["-o", str(dest_dir), "-n", _MODEL_NAME, "-d", device]
    if not cuda_available:
        args += ["--overlap", _ECONOMIC_OVERLAP]
    args.append(str(audio_path))
    return args


def separate_stems(
    audio_path: Path,
    dest_dir: Path,
    hardware_status: HardwareStatus | None = None,
) -> StemSeparationResult:
    if hardware_status is None:
        hardware_status = check_gpu_availability()

    dest_dir.mkdir(parents=True, exist_ok=True)
    args = build_demucs_args(audio_path, dest_dir, cuda_available=hardware_status.cuda_available)

    import demucs.separate

    demucs.separate.main(args)  # type: ignore[no-untyped-call]

    stem_dir = dest_dir / _MODEL_NAME / audio_path.stem
    stems: dict[str, Path] = {}
    missing: list[str] = []
    for name in STEM_NAMES:
        stem_path = stem_dir / f"{name}.wav"
        if not stem_path.is_file():
            missing.append(name)
        stems[name] = stem_path

    if missing:
        raise RuntimeError(
            f"Demucs não gerou os stems esperados em {stem_dir}: {', '.join(missing)}"
        )

    mode = SeparationMode.STANDARD if hardware_status.cuda_available else SeparationMode.ECONOMIC
    return StemSeparationResult(stems=stems, mode=mode, hardware_status=hardware_status)
