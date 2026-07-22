"""Checagem de GPU/CUDA antes de qualquer separação local via Demucs.

Sem GPU, o HTDemucs pode levar 15-30min por música em CPU. Este módulo nunca
decide sozinho o que fazer — só relata o status para o input_router avisar
o usuário e sugerir a via MANUAL (stem já isolado pelo Moises) como
alternativa mais rápida.
"""

from __future__ import annotations

from tone_matcher.models.schemas import HardwareStatus

_NO_TORCH_MESSAGE = (
    "PyTorch não está instalado — não é possível verificar GPU. "
    "Assumindo CPU: considere usar a via MANUAL (stem já isolado pelo Moises)."
)
_NO_CUDA_MESSAGE = (
    "Nenhuma GPU CUDA detectada. Rodar o Demucs em CPU pode levar 15-30min por "
    "música. Considere usar a via MANUAL (stem já isolado pelo Moises) para esta "
    "sessão, ou prossiga em modo econômico."
)
_CUDA_AVAILABLE_MESSAGE = "GPU CUDA detectada — a separação local (Demucs) deve rodar em tempo razoável."


def check_gpu_availability() -> HardwareStatus:
    try:
        import torch
    except ImportError:
        return HardwareStatus(cuda_available=False, message=_NO_TORCH_MESSAGE)

    if torch.cuda.is_available():
        return HardwareStatus(cuda_available=True, message=_CUDA_AVAILABLE_MESSAGE)
    return HardwareStatus(cuda_available=False, message=_NO_CUDA_MESSAGE)
