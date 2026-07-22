"""Energia por banda de frequência (graves/médios/presença/brilho).

Usado pelo matching de guitarra (amp_matcher, comparação fina) e pelo
style_classifier do baixo (bucket grosseiro grave/médio/agudo).
"""

from __future__ import annotations

import numpy as np

BANDS: dict[str, tuple[float, float]] = {
    "bass": (60.0, 250.0),
    "mid": (250.0, 2000.0),
    "presence": (2000.0, 6000.0),
    "brilliance": (6000.0, 8000.0),
}


def band_energy_ratio(y: np.ndarray, sr: int) -> dict[str, float]:
    if y.size == 0:
        raise ValueError("Sinal de áudio vazio")

    spectrum = np.abs(np.fft.rfft(y))
    freqs = np.fft.rfftfreq(len(y), d=1.0 / sr)
    total_energy = float(np.sum(spectrum**2)) or 1.0

    ratios: dict[str, float] = {}
    for name, (low, high) in BANDS.items():
        mask = (freqs >= low) & (freqs < high)
        band_energy = float(np.sum(spectrum[mask] ** 2))
        ratios[name] = band_energy / total_energy
    return ratios
